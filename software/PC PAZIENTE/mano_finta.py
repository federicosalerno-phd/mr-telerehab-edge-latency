"""
MANO_FINTA.PY - Una mano finta che si muove, per provare il visore senza server e senza webcam
==============================================================================================
Fa le veci del PC paziente collegato al server: manda al visore, 30 volte al
secondo, un MANO con una mano che si apre e si chiude a pugno (e gira un poco il
polso) e un GIUDIZIO con un esercizio che cambia ogni 10 s. Poi raccoglie le
RICEVUTE del visore e misura il tratto PC → visore con le stesse formule di
pc_paziente.py (stesso file paziente_ricevute.csv).

Serve per:
  - vedere se il visore riceve (prima prova con il cavo o il Wi-Fi);
  - controllare a occhio la mano virtuale: palmo, dita e pollice dal lato giusto;
  - provare l'app nell'Editor di Unity (Play) con --visore 127.0.0.1.

La mano è costruita come la manderebbe il server: la mano SANA (--mano-sana)
viene specchiata, quindi la mano sana sinistra diventa la virtuale destra.
I conti delle ossa sono quelli del server (scena_mano.py, copia identica).

Esempi:
    python mano_finta.py --visore 127.0.0.1 --secondi 30
    python mano_finta.py --visore 169.254.58.146 --mano-sana destra --movimento fermo --secondi 60
"""

from __future__ import annotations

import argparse
import ipaddress
import logging
import math
import sys
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from config import CARTELLA_BASE, nome_valido
from inoltro_visore import IndirizziVisore, InoltroVisore
from misure_paziente import FILE_RICEVUTE, TABELLE, RegistroInoltri, StatoPaziente, riga_ricevuta, tempi_ricevuta
from orologio import OrologioPreciso
from protocollo import (
    ESITO_NESSUNO, ErroreProtocollo, MessaggioGiudizio, MessaggioMano, MessaggioRicevuta, Tipo, codifica_giudizio,
    codifica_mano, decodifica,
)
from registro_misure import RegistroMisure, info_ambiente, statistiche
from scena_mano import calcola_ossa

logger = logging.getLogger("mano_finta")

MOVIMENTI = ("pugno", "fermo")
_SPECCHIO = np.array([-1.0, 1.0, 1.0])
_PERIODO_PUGNO_S = 3.0              # la mano si apre e si chiude in 3 s
_PERIODO_POLSO_S = 8.0              # il polso gira avanti e indietro in 8 s
_GIRO_POLSO_GRADI = 25.0
_PIEGA_MASSIMA_GRADI = (75.0, 95.0, 60.0)    # a pugno chiuso: nocca, articolazione centrale, punta
_PAUSA_DOPO_CAMBIO_S = 2.0          # come il server: niente giudizio subito dopo il cambio di esercizio
_ALTERNANZA_ESITO_S = 2.0
_ATTESA_ULTIME_RICEVUTE_S = 0.5
_STATO_OGNI_S = 5.0
_INTERVALLO_GIL_S = 0.0005

# lunghezza delle falangi in metri (prossimale, intermedia, distale) e posizione x della nocca, per la mano sinistra
_DITA = {5: ((0.040, 0.025, 0.020), 0.020), 9: ((0.045, 0.028, 0.022), 0.0),
         13: ((0.042, 0.026, 0.020), -0.020), 17: ((0.032, 0.020, 0.018), -0.038)}
_POLLICE_APERTO = np.array([[0.025, -0.005, -0.065], [0.045, -0.005, -0.045], [0.060, -0.005, -0.025],
                            [0.070, -0.005, -0.008]])
_POLLICE_CHIUSO = np.array([[0.025, -0.005, -0.065], [0.040, -0.015, -0.045], [0.035, -0.030, -0.020],
                            [0.015, -0.035, -0.005]])


@dataclass(frozen=True)
class ConfigManoFinta:
    """Parametri della prova (salvati in run_info.json).

    Attributes:
        visore: IP del visore.
        porta_mano: porta UDP di MANO sul visore.
        porta_giudizio: porta UDP di GIUDIZIO sul visore.
        porta_locale: porta UDP del PC per inoltri e ricevute (0 = una libera).
        fps: messaggi MANO (e GIUDIZIO) al secondo.
        secondi: durata della prova.
        mano_sana: "sinistra" (→ virtuale destra) o "destra" (→ virtuale sinistra).
        movimento: "pugno" (si apre e si chiude) o "fermo" (aperta, palmo in giù).
        durata_esercizio_s: ogni quanto cambia l'esercizio nel GIUDIZIO.
        nome_prova: etichetta della cartella delle misure.
        cartella_misure: dove salvare le misure.
    """

    visore: str
    porta_mano: int = 5053
    porta_giudizio: int = 5054
    porta_locale: int = 0
    fps: float = 30.0
    secondi: float = 30.0
    mano_sana: str = "sinistra"
    movimento: str = "pugno"
    durata_esercizio_s: float = 10.0
    nome_prova: str = "prova"
    cartella_misure: Path = CARTELLA_BASE / "misure"

    def __post_init__(self) -> None:
        """Controlla i valori prima di partire."""
        try:
            ipaddress.IPv4Address(self.visore)
        except ValueError as errore:
            raise ValueError(f"visore: '{self.visore}' non è un indirizzo IPv4 (es. 169.254.58.146)") from errore
        for nome in ("porta_mano", "porta_giudizio"):
            if not 1 <= getattr(self, nome) <= 65535:
                raise ValueError(f"{nome} non valida")
        if self.porta_mano == self.porta_giudizio:
            raise ValueError("MANO e GIUDIZIO devono andare su due porte diverse")
        if not 0 <= self.porta_locale <= 65535:
            raise ValueError("porta_locale non valida")
        if not math.isfinite(self.fps) or not 1 <= self.fps <= 120:
            raise ValueError("fps deve essere tra 1 e 120")
        if not math.isfinite(self.secondi) or self.secondi <= 0:
            raise ValueError("secondi deve essere positivo")
        if self.mano_sana not in ("sinistra", "destra"):
            raise ValueError("mano_sana: 'sinistra' o 'destra'")
        if self.movimento not in MOVIMENTI:
            raise ValueError(f"movimento: uno tra {MOVIMENTI}")
        if not math.isfinite(self.durata_esercizio_s) or self.durata_esercizio_s <= _PAUSA_DOPO_CAMBIO_S:
            raise ValueError(f"durata_esercizio_s deve superare {_PAUSA_DOPO_CAMBIO_S} s")
        if not nome_valido(self.nome_prova):
            raise ValueError("nome_prova: lettere, numeri, '_' e '-'")


def mano_sana(lato: str, chiusura: float, giro_polso_gradi: float) -> np.ndarray:
    """I 21 punti MediaPipe della mano SANA, in metri, negli assi del corpo usati da Unity.

    Assi: x = destra del paziente, y = su, z = avanti. Mano con il palmo in giù e le
    dita in avanti; i punti sono centrati sul centro della mano, come i world
    landmark di MediaPipe.

    Args:
        lato: "sinistra" o "destra".
        chiusura: 0 = mano aperta, 1 = pugno.
        giro_polso_gradi: rotazione attorno all'avambraccio (asse z).

    Returns:
        (21, 3) float64.
    """
    segno = 1.0 if lato == "sinistra" else -1.0     # la mano sinistra ha il pollice a destra (+x)
    punti = np.zeros((21, 3))
    punti[0] = [0.0, 0.0, -0.085]
    for base, (lunghezze, x) in _DITA.items():
        punti[base] = [x, 0.0, 0.0]
        angolo = 0.0
        for k, (lunghezza, piega_massima) in enumerate(zip(lunghezze, _PIEGA_MASSIMA_GRADI), start=1):
            angolo += math.radians(piega_massima) * chiusura          # le dita si piegano verso il palmo (-y)
            punti[base + k] = punti[base + k - 1] + lunghezza * np.array([0.0, -math.sin(angolo), math.cos(angolo)])
    punti[1:5] = (1.0 - chiusura) * _POLLICE_APERTO + chiusura * _POLLICE_CHIUSO
    punti[:, 0] *= segno
    giro = math.radians(giro_polso_gradi)
    coseno, seno = math.cos(giro), math.sin(giro)
    relativi = punti - punti[0]
    punti[:, 0] = punti[0, 0] + relativi[:, 0] * coseno - relativi[:, 1] * seno
    punti[:, 1] = punti[0, 1] + relativi[:, 0] * seno + relativi[:, 1] * coseno
    return punti - punti.mean(axis=0)


def ossa_al_tempo(t_s: float, lato_sano: str, movimento: str) -> np.ndarray:
    """Le 20 ossa (come le manda il server, mano già specchiata) all'istante t_s della prova."""
    if movimento == "fermo":
        chiusura, giro = 0.0, 0.0
    else:
        chiusura = 0.5 * (1.0 - math.cos(2.0 * math.pi * t_s / _PERIODO_PUGNO_S))
        giro = _GIRO_POLSO_GRADI * math.sin(2.0 * math.pi * t_s / _PERIODO_POLSO_S)
    return calcola_ossa(mano_sana(lato_sano, chiusura, giro) * _SPECCHIO)


def giudizio_al_tempo(t_s: float, durata_esercizio_s: float) -> tuple[int, int, int]:
    """(esercizio, gesto, esito) finti: l'esercizio cambia ogni durata_esercizio_s, poi esito 1 e 0 a turno."""
    turno = int(t_s // durata_esercizio_s)
    esercizio = turno % 6
    dentro = t_s - turno * durata_esercizio_s
    if dentro < _PAUSA_DOPO_CAMBIO_S:
        return esercizio, 6, ESITO_NESSUNO
    if int((dentro - _PAUSA_DOPO_CAMBIO_S) // _ALTERNANZA_ESITO_S) % 2 == 0:
        return esercizio, esercizio, 1
    return esercizio, (esercizio + 1) % 6, 0


class ProvaManoFinta:
    """Spedisce MANO e GIUDIZIO finti e raccoglie le ricevute (thread delle ricevute + ciclo principale)."""

    def __init__(self, cfg: ConfigManoFinta, orologio: OrologioPreciso, registro: RegistroMisure,
                 inoltro: InoltroVisore) -> None:
        self._cfg = cfg
        self._orologio = orologio
        self._registro = registro
        self._inoltro = inoltro
        self._blocco = threading.Lock()
        self._inoltri = RegistroInoltri()
        self.stato = StatoPaziente()
        self.spediti = {"mano": 0, "giudizio": 0}
        self.non_mostrati = {"mano": 0, "giudizio": 0}
        self.turni_saltati = 0

    def ricevuta_arrivata(self, t_ricevuta_ns: int, dati: bytes) -> None:
        """Chiamata dal thread delle ricevute."""
        try:
            ricevuta = decodifica(dati)
        except ErroreProtocollo:
            ricevuta = None
        with self._blocco:
            if not isinstance(ricevuta, MessaggioRicevuta):
                self.stato.ricevute_non_valide += 1
                return
            inoltro = self._inoltri.trova(ricevuta.tipo_ricevuto, ricevuta.frame_id)
            if inoltro is None:
                self.stato.ricevute_non_abbinate += 1
                return
            tempi = tempi_ricevuta(ricevuta, inoltro, t_ricevuta_ns)
            self._registro.scrivi(FILE_RICEVUTE, riga_ricevuta(ricevuta, inoltro, t_ricevuta_ns, tempi))
            self.stato.registra_ricevuta(ricevuta.tipo_ricevuto, tempi)
            if ricevuta.t_mostrato_ns == 0:
                self.non_mostrati["mano" if ricevuta.tipo_ricevuto is Tipo.MANO else "giudizio"] += 1

    def gira(self, fermo: threading.Event) -> None:
        """Ciclo principale: un MANO e un GIUDIZIO ogni 1/fps secondi, finché dura la prova.

        Come una webcam: se il programma resta indietro (PC occupato), i turni persi si
        saltano e si contano, invece di spedirli tutti di fila (che creerebbe raffiche finte).
        """
        passo_s = 1.0 / self._cfg.fps
        inizio_s = time.perf_counter()
        prossimo_stato_s = inizio_s + _STATO_OGNI_S
        frame_id = 0
        while not fermo.is_set():
            adesso_s = time.perf_counter()
            t_s = adesso_s - inizio_s
            if t_s >= self._cfg.secondi:
                return
            turno = int(t_s / passo_s) + 1
            self.turni_saltati += max(0, turno - frame_id - 1)
            frame_id = max(turno, frame_id + 1)
            self._manda(frame_id, t_s)
            if adesso_s >= prossimo_stato_s:
                prossimo_stato_s += _STATO_OGNI_S
                logger.info(self.riga_stato())
            attesa_s = inizio_s + frame_id * passo_s - time.perf_counter()
            if attesa_s > 0:
                time.sleep(attesa_s)       # nel thread principale time.sleep è preciso (timer ad alta risoluzione)

    def _manda(self, frame_id: int, t_s: float) -> None:
        ora_ns = self._orologio.ora_ns()
        ossa = ossa_al_tempo(t_s, self._cfg.mano_sana, self._cfg.movimento)
        mano = codifica_mano(MessaggioMano(frame_id, ora_ns, ora_ns, ora_ns, True, True, ossa))
        esercizio, gesto, esito = giudizio_al_tempo(t_s, self._cfg.durata_esercizio_s)
        giudizio = codifica_giudizio(MessaggioGiudizio(frame_id, ora_ns, ora_ns, ora_ns, esercizio, gesto, esito,
                                                       0.9, True))
        for tipo, dati, nome in ((Tipo.MANO, mano, "mano"), (Tipo.GIUDIZIO, giudizio, "giudizio")):
            with self._blocco:     # ricorda l'inoltro prima che possa arrivare la sua ricevuta
                t_inoltro_ns = self._inoltro.inoltra(tipo, dati)
                if t_inoltro_ns is not None:
                    self._inoltri.ricorda(tipo, frame_id, ora_ns, t_inoltro_ns)
                    self.spediti[nome] += 1

    def riga_stato(self) -> str:
        """Una riga per il terminale."""
        with self._blocco:
            ricevute = self.stato.ricevute
            rete = self.stato.tempi["visore_rete_mano_us"][-150:]
        rete_ms = float(np.median(rete)) / 1000 if rete else float("nan")
        return (f"spediti MANO {self.spediti['mano']}, GIUDIZIO {self.spediti['giudizio']} | ricevute "
                f"{ricevute['mano']} + {ricevute['giudizio']} | rete PC-visore (andata+ritorno) {rete_ms:.2f} ms")

    def riepilogo(self) -> dict[str, Any]:
        """Riepilogo della prova (anche in run_info.json)."""
        with self._blocco:
            tempi = {nome: statistiche(valori) for nome, valori in self.stato.tempi.items()
                     if nome.startswith(("visore_", "stima_"))}
            return {"spediti": dict(self.spediti), "turni_saltati": self.turni_saltati,
                    "ricevute": dict(self.stato.ricevute),
                    "ricevute_non_mostrate": dict(self.non_mostrati),
                    "ricevute_non_abbinate": self.stato.ricevute_non_abbinate,
                    "ricevute_non_valide": self.stato.ricevute_non_valide,
                    "ricevute_anomale": self.stato.ricevute_anomale,
                    "inoltri": self._inoltro.contatori(), "tempi_us": tempi}


def _ms(statistica: dict[str, Any]) -> str:
    if statistica.get("mediana") is None:
        return "     n/d"
    return f"{statistica['mediana'] / 1000:8.2f} {statistica['p95'] / 1000:8.2f}"


def stampa_riepilogo(riepilogo: dict[str, Any], cartella: Path) -> None:
    """I numeri principali nel terminale (ms)."""
    tempi = riepilogo["tempi_us"]
    logger.info("Spediti MANO %d e GIUDIZIO %d (turni saltati %d) | ricevute %d + %d | non mostrati (scavalcati o "
                "prima della scelta della mano) %d + %d | non abbinate %d | con tempi negativi %d",
                riepilogo["spediti"]["mano"], riepilogo["spediti"]["giudizio"], riepilogo["turni_saltati"],
                riepilogo["ricevute"]["mano"], riepilogo["ricevute"]["giudizio"],
                riepilogo["ricevute_non_mostrate"]["mano"], riepilogo["ricevute_non_mostrate"]["giudizio"],
                riepilogo["ricevute_non_abbinate"], riepilogo["ricevute_anomale"])
    logger.info("%-46s %8s %8s   (ms)", "", "mediana", "p95")
    for etichetta, chiave in (("mano: rete PC-visore andata+ritorno", "visore_rete_mano_us"),
                              ("mano: dentro il visore (arrivo -> ricevuta)", "visore_dentro_mano_us"),
                              ("mano: arrivo -> applicata alla scena", "visore_mostrato_mano_us"),
                              ("giudizio: rete PC-visore andata+ritorno", "visore_rete_giudizio_us"),
                              ("giudizio: arrivo -> applicato alla scena", "visore_mostrato_giudizio_us")):
        logger.info("%-46s %s", etichetta, _ms(tempi.get(chiave, {})))
    logger.info("('applicata alla scena' = il visore ha mosso la mano; il disegno e il display aggiungono "
                "almeno un fotogramma, qui non misurato)")
    logger.info("Misure salvate in %s", cartella)


def _argomenti(argv: list[str] | None) -> ConfigManoFinta:
    base = ConfigManoFinta(visore="127.0.0.1")
    parser = argparse.ArgumentParser(description="Mano finta per provare il visore senza server e senza webcam")
    parser.add_argument("--visore", required=True, help="IP del visore (127.0.0.1 = Unity sullo stesso PC)")
    parser.add_argument("--porta-mano", type=int, default=base.porta_mano)
    parser.add_argument("--porta-giudizio", type=int, default=base.porta_giudizio)
    parser.add_argument("--porta-locale", type=int, default=base.porta_locale,
                        help="porta UDP del PC per le ricevute (default: una libera)")
    parser.add_argument("--fps", type=float, default=base.fps, help="messaggi al secondo (default: %(default)s)")
    parser.add_argument("--secondi", type=float, default=base.secondi, help="durata (default: %(default)s)")
    parser.add_argument("--mano-sana", choices=("sinistra", "destra"), default=base.mano_sana,
                        help="mano sana simulata: sinistra -> nel visore la destra (default: %(default)s)")
    parser.add_argument("--movimento", choices=MOVIMENTI, default=base.movimento,
                        help="pugno = si apre e si chiude; fermo = aperta, palmo in giù (default: %(default)s)")
    parser.add_argument("--durata-esercizio", type=float, default=base.durata_esercizio_s)
    parser.add_argument("--nome-prova", default=base.nome_prova)
    parser.add_argument("--cartella-misure", type=Path, default=base.cartella_misure)
    args = parser.parse_args(argv)
    try:
        return ConfigManoFinta(visore=args.visore, porta_mano=args.porta_mano, porta_giudizio=args.porta_giudizio,
                               porta_locale=args.porta_locale, fps=args.fps, secondi=args.secondi,
                               mano_sana=args.mano_sana, movimento=args.movimento,
                               durata_esercizio_s=args.durata_esercizio, nome_prova=args.nome_prova,
                               cartella_misure=args.cartella_misure)
    except ValueError as errore:
        parser.error(str(errore))
        raise


def esegui(cfg: ConfigManoFinta, fermo: threading.Event | None = None) -> dict[str, Any]:
    """Una prova completa; restituisce il riepilogo (lo stesso di run_info.json).

    Raises:
        OSError: se la porta UDP locale è occupata.
    """
    orologio = OrologioPreciso()
    inoltro = InoltroVisore(IndirizziVisore(cfg.visore, cfg.porta_mano, cfg.porta_giudizio, cfg.porta_locale),
                            orologio)
    try:
        registro = RegistroMisure(cfg.cartella_misure, f"{cfg.nome_prova}_mano_finta",
                                  {FILE_RICEVUTE: TABELLE[FILE_RICEVUTE]},
                                  info={"ruolo": "mano_finta", "config": asdict(cfg), "ambiente": info_ambiente(),
                                        "orologio": orologio.info()})
        prova = ProvaManoFinta(cfg, orologio, registro, inoltro)
        inoltro.avvia(prova.ricevuta_arrivata)
        logger.info("Mano finta (mano sana %s, movimento %s) verso %s: MANO porta %d, GIUDIZIO porta %d, "
                    "ricevute sulla porta %d", cfg.mano_sana, cfg.movimento, cfg.visore, cfg.porta_mano,
                    cfg.porta_giudizio, inoltro.porta_locale)
        # dal 23/11 il pannello del visore è in inglese (prima: DESTRA / SINISTRA) e si arriva dal menu con PASSIVE
        logger.info("Sul pannello del visore (menu: PASSIVE) va scelto: %s (la mano sana %s, specchiata)",
                    "RIGHT (DESTRA)" if cfg.mano_sana == "sinistra" else "LEFT (SINISTRA)", cfg.mano_sana)
        try:
            prova.gira(fermo or threading.Event())
        finally:
            time.sleep(_ATTESA_ULTIME_RICEVUTE_S)      # le ultime ricevute sono ancora in viaggio
            inoltro.chiudi()
            riepilogo = prova.riepilogo()
            registro.chiudi(riepilogo)
            stampa_riepilogo(riepilogo, registro.cartella)
        return riepilogo
    finally:
        inoltro.chiudi()


def main(argv: list[str] | None = None) -> None:
    """Punto di ingresso da riga di comando. Esce con 2 se dal visore non torna nessuna ricevuta."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    sys.setswitchinterval(_INTERVALLO_GIL_S)
    cfg = _argomenti(argv)
    try:
        riepilogo = esegui(cfg)
    except KeyboardInterrupt:
        logger.info("Prova interrotta (Ctrl+C)")
        return
    except OSError as errore:
        logger.error("Prova non partita: %s", errore)
        sys.exit(1)
    if riepilogo["ricevute"]["mano"] + riepilogo["ricevute"]["giudizio"] == 0:
        logger.error("Nessuna ricevuta dal visore: app spenta, IP sbagliato, porte chiuse o permessi di rete mancanti")
        sys.exit(2)


if __name__ == "__main__":
    main()
