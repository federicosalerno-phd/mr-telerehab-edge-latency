"""
CONFIG.PY - Parametri del programma del PC paziente
===================================================
Tutti i parametri regolabili stanno qui, in una struttura immutabile
(dataclass "frozen"): una volta avviata la prova non cambiano più. Così ogni
prova è descritta per intero da questi valori, che vengono anche salvati in
run_info.json insieme alle misure.

Ogni parametro si cambia da riga di comando, ad esempio:
    python pc_paziente.py --camera 1 --visore 169.254.58.146 --nome-prova lab_cavo
"""

from __future__ import annotations

import argparse
import ipaddress
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
from urllib.parse import urlsplit

from protocollo import MAX_PIXEL_IMMAGINE

CARTELLA_BASE = Path(__file__).resolve().parent
SERVER_PREDEFINITO = "ws://192.0.2.117:8765/paziente"
PERCORSO_OROLOGIO = "/orologio"
_PORTE_PREDEFINITE = {"ws": 80, "wss": 443}
SORGENTI_SPECIALI = ("webcam", "sintetica")
BACKEND_WEBCAM = ("auto", "dshow", "msmf")
_NOME_VALIDO = re.compile(r"[A-Za-z0-9_-]{1,64}")
_RISOLUZIONE = re.compile(r"(\d{1,4})x(\d{1,4})")


@dataclass(frozen=True)
class ConfigPaziente:
    """Parametri del PC paziente.

    Attributes:
        server: indirizzo WebSocket del SERVER IA.
        sorgente: "webcam", "sintetica" (immagini senza mano, solo per provare
            la catena) oppure il percorso di un file video.
        camera: numero della webcam (0 = la prima). Su un portatile la webcam
            esterna è spesso la 1: controlla_webcam.py --elenca lo dice.
        backend: come Windows legge la webcam: "auto" (sceglie OpenCV),
            "dshow" (DirectShow) o "msmf" (Media Foundation).
        larghezza: larghezza delle immagini mandate al server, in pixel.
        altezza: altezza delle immagini mandate al server, in pixel.
        fps: immagini al secondo (la LSTM del server è addestrata a 30).
        qualita: qualità JPEG da 1 a 100.
        secondi: durata della prova (0 = fino a Ctrl+C).
        visore: indirizzo IP del visore; None = nessun inoltro (solo misure).
        porta_mano: porta UDP del visore che riceve MANO (flusso verde).
        porta_giudizio: porta UDP del visore che riceve GIUDIZIO (flusso viola).
        porta_locale: porta UDP del PC da cui partono gli inoltri e su cui
            arrivano le ricevute (0 = una qualsiasi libera).
        porta_tcp_locale: porta TCP del PC per la connessione al server
            (0 = la sceglie Windows, diversa a ogni prova). Fissarla serve a
            riconoscere o filtrare il flusso sul gateway.
        porta_orologio: porta del server per i PING su una connessione a parte
            (ws://<server>:<porta_orologio>/orologio, stesso indirizzo di "server"),
            così il netem del gateway sulla porta delle immagini non li tocca.
            0 = PING sulla connessione principale, come prima del 03/11. La porta
            del PC per questa connessione la sceglie sempre Windows.
        host_orologio: indirizzo IPv4 del server per i PING, se diverso da quello di
            "server" (None = lo stesso). Serve con il ponte SRT: "server" è il ponte
            locale (127.0.0.1), ma i PING vanno diretti al server vero, fuori da netem.
        nome_prova: etichetta della prova (finisce nel nome della cartella).
        cartella_misure: dove salvare i file delle misure.
        attesa_connessione_s: per quanti secondi riprovare se il server non è
            ancora pronto.
    """

    server: str = SERVER_PREDEFINITO
    sorgente: str = "webcam"
    camera: int = 0
    backend: str = "auto"
    larghezza: int = 640
    altezza: int = 480
    fps: float = 30.0
    qualita: int = 70
    secondi: float = 60.0
    visore: str | None = None
    porta_mano: int = 5053
    porta_giudizio: int = 5054
    porta_locale: int = 5055
    porta_tcp_locale: int = 0
    porta_orologio: int = 8766
    host_orologio: str | None = None
    nome_prova: str = "prova"
    cartella_misure: Path = CARTELLA_BASE / "misure"
    attesa_connessione_s: float = 60.0

    def __post_init__(self) -> None:
        """Controlla che i valori abbiano senso prima di avviare la prova."""
        if not self.server.startswith(("ws://", "wss://")):
            raise ValueError(f"server deve iniziare con ws:// o wss://, non '{self.server}'")
        if self.sorgente not in SORGENTI_SPECIALI and not Path(self.sorgente).is_file():
            raise ValueError(f"sorgente: né {SORGENTI_SPECIALI} né un file video esistente: '{self.sorgente}'")
        if self.camera < 0:
            raise ValueError("camera deve essere 0 o più")
        if self.backend not in BACKEND_WEBCAM:
            raise ValueError(f"backend deve essere uno tra {BACKEND_WEBCAM}, non '{self.backend}'")
        if self.larghezza < 16 or self.altezza < 16 or self.larghezza * self.altezza > MAX_PIXEL_IMMAGINE:
            raise ValueError(f"risoluzione {self.larghezza}x{self.altezza} fuori dai limiti "
                             f"(il server scarta immagini oltre {MAX_PIXEL_IMMAGINE} pixel)")
        if not math.isfinite(self.fps) or not 1 <= self.fps <= 120:
            raise ValueError("fps deve essere tra 1 e 120")
        if not 1 <= self.qualita <= 100:
            raise ValueError("qualita deve essere tra 1 e 100")
        if not math.isfinite(self.secondi) or self.secondi < 0:
            raise ValueError("secondi deve essere un numero finito, zero o positivo")
        if self.visore is not None:
            _controlla_ip(self.visore)
        for nome in ("porta_mano", "porta_giudizio"):
            if not 1 <= getattr(self, nome) <= 65535:
                raise ValueError(f"{nome} non valida: {getattr(self, nome)}")
        if self.porta_mano == self.porta_giudizio:
            raise ValueError("MANO e GIUDIZIO devono andare su due porte diverse")
        if not 0 <= self.porta_locale <= 65535:
            raise ValueError(f"porta_locale non valida: {self.porta_locale}")
        if not 0 <= self.porta_tcp_locale <= 65535:
            raise ValueError(f"porta_tcp_locale non valida: {self.porta_tcp_locale}")
        if not 0 <= self.porta_orologio <= 65535:
            raise ValueError(f"porta_orologio non valida: {self.porta_orologio}")
        if self.host_orologio is not None:
            try:
                ipaddress.IPv4Address(self.host_orologio)
            except ValueError as errore:
                raise ValueError(f"host_orologio: '{self.host_orologio}' non è un indirizzo IPv4") from errore
        if not nome_valido(self.nome_prova):
            raise ValueError("nome_prova: da 1 a 64 caratteri tra lettere, numeri, '_' e '-'")
        if not math.isfinite(self.attesa_connessione_s) or self.attesa_connessione_s < 0:
            raise ValueError("attesa_connessione_s deve essere un numero finito, zero o positivo")

    @property
    def usa_webcam(self) -> bool:
        """Vero se le immagini arrivano da una webcam."""
        return self.sorgente == "webcam"

    @property
    def url_orologio(self) -> str | None:
        """Indirizzo della connessione dell'orologio: host_orologio (o il server di "server"), porta_orologio, /orologio.

        None se porta_orologio è 0, oppure se è lo stesso indirizzo e la stessa porta di "server"
        (lì il server risponde solo su /paziente): in quei casi i PING vanno sulla connessione principale.
        """
        if self.porta_orologio == 0:
            return None
        parti = urlsplit(self.server)
        try:
            porta_server = parti.port or _PORTE_PREDEFINITE.get(parti.scheme)
        except ValueError:                     # porta scritta male in "server": lo dirà la connessione principale
            return None
        if self.host_orologio is not None and self.host_orologio != parti.hostname:
            return f"{parti.scheme}://{self.host_orologio}:{self.porta_orologio}{PERCORSO_OROLOGIO}"
        if parti.hostname is None or porta_server == self.porta_orologio:
            return None
        host = f"[{parti.hostname}]" if ":" in parti.hostname else parti.hostname
        return f"{parti.scheme}://{host}:{self.porta_orologio}{PERCORSO_OROLOGIO}"


def nome_valido(nome: str) -> bool:
    """Vero se il nome è sicuro come pezzo di nome di cartella (ASCII, max 64 caratteri)."""
    return _NOME_VALIDO.fullmatch(nome) is not None


def _controlla_ip(testo: str) -> None:
    """Accetta solo un indirizzo IPv4 scritto con i numeri (es. 169.254.58.146)."""
    try:
        ipaddress.IPv4Address(testo)
    except ValueError as errore:
        raise ValueError(f"visore: '{testo}' non è un indirizzo IPv4 (es. 169.254.58.146)") from errore


def risoluzione_da_testo(testo: str) -> tuple[int, int]:
    """Converte "640x480" in (640, 480)."""
    trovato = _RISOLUZIONE.fullmatch(testo.strip().lower())
    if trovato is None:
        raise argparse.ArgumentTypeError(f"Risoluzione non valida: '{testo}' (esempio: 640x480)")
    return int(trovato.group(1)), int(trovato.group(2))


def da_riga_di_comando(argv: Sequence[str] | None = None) -> ConfigPaziente:
    """Legge i parametri dalla riga di comando.

    Args:
        argv: argomenti da leggere (None = quelli passati al programma).

    Returns:
        La configurazione della prova.
    """
    base = ConfigPaziente()
    parser = argparse.ArgumentParser(
        description="PC paziente: webcam -> SERVER IA, poi MANO e GIUDIZIO -> visore, con le misure dei tempi"
    )
    parser.add_argument("--server", default=base.server, help="indirizzo del server (default: %(default)s)")
    parser.add_argument("--sorgente", default=base.sorgente,
                        help="webcam | sintetica | percorso di un video (default: %(default)s)")
    parser.add_argument("--camera", type=int, default=base.camera, help="numero della webcam (default: %(default)s)")
    parser.add_argument("--backend", choices=BACKEND_WEBCAM, default=base.backend,
                        help="come leggere la webcam (default: %(default)s)")
    parser.add_argument("--risoluzione", type=risoluzione_da_testo, default=(base.larghezza, base.altezza),
                        help="dimensioni delle immagini, es. 640x480 (default: 640x480)")
    parser.add_argument("--fps", type=float, default=base.fps,
                        help="massimo di immagini al secondo, da 1 a 120 (default: %(default)s)")
    parser.add_argument("--qualita", type=int, default=base.qualita, help="qualità JPEG 1-100 (default: %(default)s)")
    parser.add_argument("--secondi", type=float, default=base.secondi,
                        help="durata della prova, 0 = fino a Ctrl+C (default: %(default)s)")
    parser.add_argument("--visore", default=None,
                        help="IP del visore a cui girare MANO e GIUDIZIO (senza = nessun inoltro)")
    parser.add_argument("--porta-mano", type=int, default=base.porta_mano)
    parser.add_argument("--porta-giudizio", type=int, default=base.porta_giudizio)
    parser.add_argument("--porta-locale", type=int, default=base.porta_locale,
                        help="porta UDP del PC per inoltri e ricevute (default: %(default)s)")
    parser.add_argument("--porta-tcp-locale", type=int, default=base.porta_tcp_locale,
                        help="porta TCP fissa del PC verso il server, 0 = la sceglie Windows (default: %(default)s)")
    parser.add_argument("--porta-orologio", type=int, default=base.porta_orologio,
                        help="porta del server per i PING su una connessione a parte (ws://<server>:<porta>/orologio); "
                             "0 = PING sulla connessione principale, come prima (default: %(default)s)")
    parser.add_argument("--host-orologio", default=None,
                        help="IPv4 del server per i PING, se diverso da --server (es. con il ponte SRT su 127.0.0.1)")
    parser.add_argument("--nome-prova", default=base.nome_prova)
    parser.add_argument("--cartella-misure", type=Path, default=base.cartella_misure)
    parser.add_argument("--attesa-connessione", type=float, default=base.attesa_connessione_s,
                        help="secondi di attesa se il server non è ancora pronto (default: %(default)s)")
    args = parser.parse_args(argv)
    try:
        return ConfigPaziente(
            server=args.server,
            sorgente=args.sorgente,
            camera=args.camera,
            backend=args.backend,
            larghezza=args.risoluzione[0],
            altezza=args.risoluzione[1],
            fps=args.fps,
            qualita=args.qualita,
            secondi=args.secondi,
            visore=args.visore,
            porta_mano=args.porta_mano,
            porta_giudizio=args.porta_giudizio,
            porta_locale=args.porta_locale,
            porta_tcp_locale=args.porta_tcp_locale,
            porta_orologio=args.porta_orologio,
            host_orologio=args.host_orologio,
            nome_prova=args.nome_prova,
            cartella_misure=args.cartella_misure,
            attesa_connessione_s=args.attesa_connessione,
        )
    except ValueError as errore:
        parser.error(str(errore))
        raise  # parser.error esce dal programma: qui non si arriva mai
