"""
FINTO_VISORE.PY - Un visore finto, per provare il PC paziente senza HoloLens
============================================================================
Fa quello che dovrà fare l'app del visore passivo:
1. ascolta in UDP: MANO sulla porta 5053, GIUDIZIO sulla 5054;
2. controlla che ogni messaggio sia valido (è lo stesso formato che leggerà Unity);
3. rimanda una RICEVUTA all'indirizzo da cui il messaggio è arrivato, dalla
   stessa porta, con tre orari del visore: arrivo, "mostrato" e invio.

Il "mostrato" qui è finto: --ritardo-mostrato-ms simula il tempo che il visore
impiega a disegnare la mano. L'attesa si fa in un thread a parte con
time.sleep, che è preciso (le attese di select su Windows scattano invece a
passi di ~15,6 ms). Il programma serve anche da esempio per scrivere il
ricevitore in Unity (C#).

Sullo stesso PC del programma paziente l'orologio è uno solo: confrontando
visore_messaggi.csv con paziente_messaggi.csv si misura direttamente il tratto
PC → visore, e si controlla la stima "metà dell'andata e ritorno".

Esempio (prima questo, poi pc_paziente.py con --visore 127.0.0.1):
    python finto_visore.py --secondi 0
"""

from __future__ import annotations

import argparse
import logging
import math
import queue
import selectors
import socket
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from config import CARTELLA_BASE, nome_valido
from orologio import OrologioPreciso
from protocollo import (
    ErroreProtocollo, MessaggioGiudizio, MessaggioMano, MessaggioRicevuta, Tipo, codifica_ricevuta,
    decodifica,
)
from registro_misure import RegistroMisure, info_ambiente

logger = logging.getLogger("finto_visore")

FILE_VISORE = "visore_messaggi.csv"
COLONNE_VISORE = ("tipo", "frame_id", "t1_ns", "t_arrivo_ns", "t_mostrato_ns", "t_invio_ricevuta_ns", "byte")
_ATTESA_MAX_S = 0.2              # ogni quanto si controlla se bisogna fermarsi
_MAX_BYTE = 65535                # su Windows un pacchetto più grande del buffer dà errore invece di troncarsi
_INTERVALLO_GIL_S = 0.0005
_NOMI = {Tipo.MANO: "mano", Tipo.GIUDIZIO: "giudizio"}


@dataclass(frozen=True)
class _Arrivato:
    """Un messaggio arrivato, in attesa di essere "mostrato"."""

    scadenza_s: float            # quando sarà "mostrato" (perf_counter)
    tipo: Tipo
    frame_id: int
    t1_ns: int
    t_arrivo_ns: int
    mittente: tuple[str, int]
    byte: int


class FintoVisore:
    """Riceve MANO e GIUDIZIO in UDP, li controlla e rimanda le ricevute."""

    def __init__(self, host: str, porta_mano: int, porta_giudizio: int, ritardo_mostrato_s: float,
                 manda_ricevute: bool, orologio: OrologioPreciso, registro: RegistroMisure | None = None) -> None:
        """Apre le due porte UDP.

        Args:
            host: indirizzo su cui ascoltare (127.0.0.1 = solo da questo PC).
            porta_mano: porta per MANO (0 = una qualsiasi libera, per i test).
            porta_giudizio: porta per GIUDIZIO (0 = una qualsiasi libera).
            ritardo_mostrato_s: tempo finto tra arrivo e "mano mostrata".
            manda_ricevute: se falso riceve soltanto.
            orologio: orologio preciso per gli orari del visore.
            registro: dove salvare una riga per messaggio (None = non salvare).

        Raises:
            OSError: se una porta è già occupata.
        """
        self._orologio = orologio
        self.registro = registro            # si può assegnare anche dopo (vedi main)
        self._ritardo_s = ritardo_mostrato_s
        self._manda_ricevute = manda_ricevute
        self._selettore = selectors.DefaultSelector()
        self._socket: dict[Tipo, socket.socket] = {}
        try:
            for tipo, porta in ((Tipo.MANO, porta_mano), (Tipo.GIUDIZIO, porta_giudizio)):
                presa = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                self._socket[tipo] = presa
                presa.bind((host, porta))
                presa.setblocking(False)
                self._selettore.register(presa, selectors.EVENT_READ, tipo)
        except OSError:
            self.chiudi()
            raise
        self._da_mostrare: queue.Queue[_Arrivato | None] = queue.Queue()
        self.ricevuti = {Tipo.MANO: 0, Tipo.GIUDIZIO: 0}
        self.ricevute_inviate = 0
        self.errori_invio = 0
        self.non_validi = 0
        self._frame_mano: set[int] = set()

    @property
    def porte(self) -> tuple[int, int]:
        """(porta MANO, porta GIUDIZIO) davvero in uso."""
        return (int(self._socket[Tipo.MANO].getsockname()[1]),
                int(self._socket[Tipo.GIUDIZIO].getsockname()[1]))

    def gira(self, fermo: threading.Event, secondi: float = 0.0) -> None:
        """Riceve e risponde finché 'fermo' non viene impostato o passano 'secondi' (0 = senza limite)."""
        schermo: threading.Thread | None = None
        if self._ritardo_s > 0:
            schermo = threading.Thread(target=self._schermo, name="schermo", daemon=True)
            schermo.start()
        fine = time.perf_counter() + secondi if secondi > 0 else math.inf
        try:
            while not fermo.is_set() and time.perf_counter() < fine:
                for chiave, _ in self._selettore.select(_ATTESA_MAX_S):
                    self._leggi(chiave.fileobj, chiave.data)
        finally:
            if schermo is not None:
                self._da_mostrare.put(None)
                schermo.join(timeout=2.0)

    def chiudi(self) -> None:
        """Chiude le porte."""
        self._selettore.close()
        for presa in self._socket.values():
            presa.close()

    def riepilogo(self) -> dict[str, Any]:
        """Quanti messaggi sono arrivati, quanti ne mancano, quante ricevute sono partite."""
        buchi = 0
        if self._frame_mano:
            buchi = max(self._frame_mano) - min(self._frame_mano) + 1 - len(self._frame_mano)
        return {"mano_ricevute": self.ricevuti[Tipo.MANO], "giudizi_ricevuti": self.ricevuti[Tipo.GIUDIZIO],
                "buchi_nei_frame_id_mano": buchi, "messaggi_non_validi": self.non_validi,
                "ricevute_inviate": self.ricevute_inviate, "errori_invio_ricevute": self.errori_invio}

    def _leggi(self, presa: Any, tipo_atteso: Tipo) -> None:
        """Legge tutti i pacchetti in arrivo su una porta (t_arrivo appena arrivano)."""
        while True:
            try:
                dati, mittente = presa.recvfrom(_MAX_BYTE)
            except BlockingIOError:
                return
            except ConnectionResetError:
                continue        # Windows: una ricevuta precedente ha trovato chiusa la porta del PC
            except OSError as errore:
                self.non_validi += 1
                logger.warning("Errore di ricezione sulla porta %s: %s", _NOMI[tipo_atteso], errore)
                return
            t_arrivo_ns = self._orologio.ora_ns()
            try:
                messaggio = decodifica(dati)
            except ErroreProtocollo as errore:
                self.non_validi += 1
                logger.warning("Messaggio non valido sulla porta %s: %s", _NOMI[tipo_atteso], errore)
                continue
            if not isinstance(messaggio, (MessaggioMano, MessaggioGiudizio)):
                self.non_validi += 1
                continue
            tipo = Tipo.MANO if isinstance(messaggio, MessaggioMano) else Tipo.GIUDIZIO
            if tipo is not tipo_atteso:
                self.non_validi += 1
                logger.warning("%s arrivato sulla porta di %s", _NOMI[tipo], _NOMI[tipo_atteso])
                continue
            self.ricevuti[tipo] += 1
            if tipo is Tipo.MANO:
                self._frame_mano.add(messaggio.frame_id)
            arrivato = _Arrivato(time.perf_counter() + self._ritardo_s, tipo, messaggio.frame_id,
                                 messaggio.t1_ns, t_arrivo_ns, mittente, len(dati))
            if self._ritardo_s > 0:
                self._da_mostrare.put(arrivato)
            else:
                self._mostra_e_rispondi(arrivato)

    def _schermo(self) -> None:
        """Thread del "disegno" finto: aspetta il ritardo con time.sleep (preciso), poi risponde."""
        while True:
            arrivato = self._da_mostrare.get()
            if arrivato is None:
                return
            attesa_s = arrivato.scadenza_s - time.perf_counter()
            if attesa_s > 0:
                time.sleep(attesa_s)
            self._mostra_e_rispondi(arrivato)

    def _mostra_e_rispondi(self, arrivato: _Arrivato) -> None:
        """Orario del "mostrato", poi la ricevuta allo stesso indirizzo e dalla stessa porta."""
        t_mostrato_ns = self._orologio.ora_ns()            # qui il visore vero muoverebbe la mano
        t_invio_ns: int | str = ""
        if self._manda_ricevute:
            t_invio_ns = self._orologio.ora_ns()
            ricevuta = MessaggioRicevuta(arrivato.frame_id, arrivato.tipo, arrivato.t_arrivo_ns,
                                         t_mostrato_ns, t_invio_ns)
            try:
                self._socket[arrivato.tipo].sendto(codifica_ricevuta(ricevuta), arrivato.mittente)
                self.ricevute_inviate += 1
            except OSError as errore:
                self.errori_invio += 1
                if self.errori_invio == 1:
                    logger.warning("Ricevuta non inviata a %s: %s", arrivato.mittente, errore)
        if self.registro is not None:
            self.registro.scrivi(FILE_VISORE, {
                "tipo": _NOMI[arrivato.tipo], "frame_id": arrivato.frame_id, "t1_ns": arrivato.t1_ns,
                "t_arrivo_ns": arrivato.t_arrivo_ns, "t_mostrato_ns": t_mostrato_ns,
                "t_invio_ricevuta_ns": t_invio_ns, "byte": arrivato.byte})


def _argomenti() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Finto visore: riceve MANO e GIUDIZIO e rimanda le ricevute")
    parser.add_argument("--host", default="127.0.0.1",
                        help="dove ascoltare: 127.0.0.1 = solo questo PC, 0.0.0.0 = tutta la rete "
                             "(default: %(default)s)")
    parser.add_argument("--porta-mano", type=int, default=5053)
    parser.add_argument("--porta-giudizio", type=int, default=5054)
    parser.add_argument("--ritardo-mostrato-ms", type=float, default=0.0,
                        help="tempo finto per \"disegnare\" la mano (default: %(default)s)")
    parser.add_argument("--senza-ricevute", action="store_true", help="riceve soltanto")
    parser.add_argument("--secondi", type=float, default=0.0, help="durata, 0 = fino a Ctrl+C (default: %(default)s)")
    parser.add_argument("--nome-prova", default="prova")
    parser.add_argument("--cartella-misure", type=Path, default=CARTELLA_BASE / "misure")
    args = parser.parse_args()
    if not math.isfinite(args.ritardo_mostrato_ms) or not 0 <= args.ritardo_mostrato_ms <= 1000:
        parser.error("--ritardo-mostrato-ms deve essere tra 0 e 1000")
    if not math.isfinite(args.secondi) or args.secondi < 0:
        parser.error("--secondi deve essere zero o positivo")
    if not nome_valido(args.nome_prova):
        parser.error("--nome-prova: usare solo lettere, numeri, '_' e '-'")
    return args


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    sys.setswitchinterval(_INTERVALLO_GIL_S)
    args = _argomenti()
    orologio = OrologioPreciso()
    try:
        visore = FintoVisore(args.host, args.porta_mano, args.porta_giudizio, args.ritardo_mostrato_ms / 1000,
                             not args.senza_ricevute, orologio)
    except OSError as errore:
        logger.error("Porte %d/%d non disponibili: %s", args.porta_mano, args.porta_giudizio, errore)
        sys.exit(1)
    registro = RegistroMisure(
        args.cartella_misure, f"{args.nome_prova}_finto_visore", {FILE_VISORE: COLONNE_VISORE},
        info={"ruolo": "finto_visore", "parametri": vars(args), "ambiente": info_ambiente(),
              "orologio": orologio.info()})
    visore.registro = registro
    logger.info("Finto visore in ascolto su %s: MANO porta %d, GIUDIZIO porta %d (Ctrl+C per finire)",
                args.host, *visore.porte)
    try:
        visore.gira(threading.Event(), args.secondi)
    except KeyboardInterrupt:
        logger.info("Fermato dall'utente (Ctrl+C)")
    finally:
        visore.chiudi()
        riepilogo = visore.riepilogo()
        registro.chiudi(riepilogo)
        logger.info("Riepilogo: %s", riepilogo)
        logger.info("Misure salvate in %s", registro.cartella)


if __name__ == "__main__":
    main()
