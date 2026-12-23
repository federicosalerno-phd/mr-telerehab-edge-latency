#!/usr/bin/env python3
"""Il GW che obbedisce al PC paziente durante le prove automatiche del punto 3.

Si avvia una volta nella finestra GW (ssh), dalla cartella ~/plp:

    python3 ~/plp/gw_segue.py

Chiede una volta la password di sudo (la scrivi tu, non viene salvata) e poi aspetta i "biglietti"
del PC paziente: pacchetti UDP da 10.66.1.1 verso 10.66.1.2:8799, fuori da netem (che rallenta solo
TCP 8765 e UDP 1234) e fuori dalle catture. Li legge con tcpdump, che li vede anche se il firewall
del GW li scarta: il firewall non si tocca. Risponde da 10.66.1.2:8799, così il firewall del PC
paziente lascia passare la risposta (è la risposta a un pacchetto partito dal PC paziente).

Conosce solo questi ordini, e lancia gli stessi programmi che si usano a mano:

    STATO                 risponde "pronto"
    RETE togli            bash gw_netem.sh togli-netem
    RETE <argomenti>      bash 02G-netem-plp.sh <argomenti>      (es. RETE 25ms 0ms 1%)
    VERIFICA              bash gw_netem.sh prova                 (la riga VERDETTO)
    CATTURA <nome> <s>    bash cattura_gateway.sh <nome> eno1 ens1 8765 <s>   (in sottofondo)
    FINE <nome>           aspetta che quella cattura finisca da sola e dice com'è andata

Su un GW diverso da quello di Torino (per esempio a Remoto) le due schede si leggono da plp_gw.conf, accanto a
questo programma (SCHEDA_PAZIENTE e SCHEDA_SERVER, come per gw_netem.sh): senza quel file valgono eno1 ed ens1.

Biglietto:  PLP1 <sessione> <numero> <ORDINE> [argomenti]
Risposta:   PLP1 <sessione> <numero> OK|ERRORE <testo>
Ogni biglietto ha un numero: se arriva due volte (la risposta si era persa) non si rifà niente, si
rimanda la stessa risposta. Non cambia nessuna configurazione del GW e non salva password.
Funziona con Python 3.6 o più recente. Ctrl+C per uscire.
"""
import argparse
import io
import os
import queue
import re
import socket
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional, Tuple

PORTA = 8799
PC = "10.66.1.1"
GW = "10.66.1.2"
SCHEDA = "eno1"
SCHEDE_TORINO = ("eno1", "ens1")         # verso il PC paziente, verso il server IA
_NOME_SCHEDA = re.compile(r"^[A-Za-z0-9._@-]{1,15}$")
DURATA_MINIMA_S, DURATA_MASSIMA_S = 60, 300
ATTESA_AVVIO_CATTURA_S = 25
MARGINE_FINE_CATTURA_S = 45
TESTO_MASSIMO = 900                      # byte della risposta: un pacchetto UDP piccolo
INTERVALLO_SUDO_S = 60
ORDINI = ("STATO", "RETE", "VERIFICA", "CATTURA", "FINE")
_SESSIONE = re.compile(r"^[0-9a-f]{8}$")
_NOME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,80}$")
_ARGOMENTO_RETE = re.compile(r"^[0-9a-z.:%,]{1,40}$")
_VERDETTO = re.compile(r"^(OK|ATTENZIONE)\s+(VERDETTO:.*)$")


class Biglietto(NamedTuple):
    """Un ordine del PC paziente."""

    sessione: str
    numero: int
    ordine: str
    argomenti: Tuple[str, ...]


class Esito(NamedTuple):
    """Come è andato un ordine: diventa la risposta al PC paziente."""

    ok: bool
    testo: str


# --------------------------------------------------------------------------- biglietti

def leggi_biglietto(dati: bytes) -> Optional[Biglietto]:
    """Il biglietto contenuto in un pacchetto, oppure None se non è un biglietto valido."""
    try:
        parti = dati.decode("ascii").strip().split()
    except UnicodeDecodeError:
        return None
    if len(parti) < 4 or parti[0] != "PLP1" or not _SESSIONE.match(parti[1]) or not parti[2].isdigit():
        return None
    numero, ordine, argomenti = int(parti[2]), parti[3], tuple(parti[4:])
    if not 0 < numero < 10 ** 9 or ordine not in ORDINI:
        return None
    return Biglietto(parti[1], numero, ordine, argomenti)


_RIGA_CONF = re.compile(r"^([A-Z_][A-Z0-9_]*)=(\S*)(\s+#.*)?$")
FILE_CONF = "_FILE"                      # chiave aggiunta da leggi_conf_gw: il file c'era


def leggi_conf_gw(cartella: Path) -> Dict[str, str]:
    """Le impostazioni di plp_gw.conf, con le stesse regole di gw_netem.sh; {} se il file non c'è.

    Una riga per impostazione, NOME=valore senza spazi (# = commento). Il file si cerca in PLP_GW_CONF oppure
    accanto a questo programma, come fanno gw_netem.sh e 02G-netem-plp.sh.

    Raises:
        ValueError: a capo di Windows o una riga scritta male (gli script bash la rifiutano allo stesso modo).
    """
    percorso = Path(os.environ.get("PLP_GW_CONF") or cartella / "plp_gw.conf")
    if not percorso.is_file():
        return {}
    dati = percorso.read_bytes()
    if b"\r" in dati:
        raise ValueError(f"{percorso} ha gli a capo di Windows (sed -i 's/\\r$//' {percorso})")
    valori: Dict[str, str] = {FILE_CONF: str(percorso)}
    for numero, riga in enumerate(dati.decode("utf-8", errors="replace").split("\n"), start=1):
        if not riga.strip() or riga.lstrip().startswith("#"):
            continue
        uguale = _RIGA_CONF.match(riga)
        if not uguale:
            raise ValueError(f"{percorso}, riga {numero}: si scrive NOME=valore, senza spazi ('{riga.strip()}')")
        valori[uguale.group(1)] = uguale.group(2).strip("\"'")
    return valori


def schede_da_conf(conf: Dict[str, str]) -> Tuple[str, str]:
    """(scheda verso il PC paziente, scheda verso il server IA): da plp_gw.conf, altrimenti quelle di Torino.

    Con un plp_gw.conf le due schede vanno scritte (come per gw_netem.sh): niente ricaduta su eno1/ens1.

    Raises:
        ValueError: schede mancanti in plp_gw.conf, nomi impossibili o due schede uguali.
    """
    if FILE_CONF in conf:
        schede = (conf.get("SCHEDA_PAZIENTE", ""), conf.get("SCHEDA_SERVER", ""))
    else:
        schede = (conf.get("SCHEDA_PAZIENTE") or SCHEDE_TORINO[0], conf.get("SCHEDA_SERVER") or SCHEDE_TORINO[1])
    if not all(_NOME_SCHEDA.match(s) for s in schede) or schede[0] == schede[1]:
        raise ValueError(f"plp_gw.conf: schede sbagliate {schede} (servono due nomi diversi, es. enp3s0 enp4s0)")
    return schede


def scrivi_risposta(biglietto: Biglietto, esito: Esito) -> bytes:
    """La risposta da rimandare al PC paziente, su una riga e corta."""
    testo = " ".join(esito.testo.split())
    dati = f"PLP1 {biglietto.sessione} {biglietto.numero} {'OK' if esito.ok else 'ERRORE'} {testo}".encode("utf-8")
    return dati[:TESTO_MASSIMO]


# --------------------------------------------------------------------------- pcap (uscita di tcpdump -w -)

def leggi_intestazione_pcap(intestazione: bytes) -> Tuple[str, int]:
    """Ordine dei byte ("<" o ">") e tipo di collegamento dall'intestazione di un file pcap."""
    if len(intestazione) != 24:
        raise ValueError("intestazione pcap troppo corta")
    for ordine in ("<", ">"):
        magico = struct.unpack(ordine + "I", intestazione[:4])[0]
        if magico in (0xA1B2C3D4, 0xA1B23C4D):
            return ordine, struct.unpack(ordine + "I", intestazione[20:24])[0]
    raise ValueError("non è un flusso pcap")


def pacchetto_udp(tipo_collegamento: int, trama: bytes) -> Optional[Tuple[str, int, bytes]]:
    """(IP sorgente, porta sorgente, dati) di un pacchetto UDP su IPv4, oppure None."""
    if tipo_collegamento == 1:                       # Ethernet, con al massimo due etichette VLAN
        inizio, tipo = 14, trama[12:14]
        while tipo in (b"\x81\x00", b"\x88\xa8") and len(trama) >= inizio + 4:
            tipo, inizio = trama[inizio + 2:inizio + 4], inizio + 4
        if tipo != b"\x08\x00":
            return None
    elif tipo_collegamento == 113:                   # Linux "cooked" (-i any)
        inizio = 16
        if trama[14:16] != b"\x08\x00":
            return None
    elif tipo_collegamento == 276:                   # Linux "cooked" v2
        inizio = 20
        if trama[0:2] != b"\x08\x00":
            return None
    elif tipo_collegamento in (12, 101, 228):        # IP grezzo
        inizio = 0
    else:
        return None
    ip = trama[inizio:]
    if len(ip) < 20 or ip[0] >> 4 != 4 or ip[9] != 17:
        return None
    lunghezza_ip = (ip[0] & 0x0F) * 4
    totale = struct.unpack("!H", ip[2:4])[0]
    udp = ip[lunghezza_ip:totale] if totale >= lunghezza_ip + 8 else b""
    if len(udp) < 8:
        return None
    porta = struct.unpack("!H", udp[0:2])[0]
    return socket.inet_ntoa(ip[12:16]), porta, udp[8:]


def leggi_pacchetti_pcap(flusso, consegna: Callable[[str, int, bytes], None]) -> None:
    """Legge un flusso pcap (stdout di tcpdump) e consegna ogni pacchetto UDP trovato."""
    ordine, tipo = leggi_intestazione_pcap(_leggi_esatti(flusso, 24))
    while True:
        testa = _leggi_esatti(flusso, 16)
        catturati = struct.unpack(ordine + "IIII", testa)[2]
        trovato = pacchetto_udp(tipo, _leggi_esatti(flusso, catturati))
        if trovato is not None:
            consegna(*trovato)


def _leggi_esatti(flusso, quanti: int) -> bytes:
    dati = b""
    while len(dati) < quanti:
        pezzo = flusso.read(quanti - len(dati))
        if not pezzo:
            raise EOFError("flusso finito")
        dati += pezzo
    return dati


# --------------------------------------------------------------------------- ascolto

class Ascolto:
    """Riceve i biglietti del PC paziente e manda le risposte da GW:PORTA."""

    def __init__(self, gw: str, pc: str, porta: int) -> None:
        self.gw, self.pc, self.porta = gw, pc, porta
        self.coda: "queue.Queue[Tuple[str, int, bytes]]" = queue.Queue()
        self.presa = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.presa.bind((gw, porta))         # senza SO_REUSEADDR: un secondo gw_segue.py non parte
        except OSError:
            self.presa.close()
            raise
        self.errore: Optional[str] = None

    def avvia(self) -> None:
        threading.Thread(target=self._leggi_presa, daemon=True).start()

    def _leggi_presa(self) -> None:
        while True:
            try:
                dati, (ip, porta) = self.presa.recvfrom(4096)
            except OSError:
                return
            self.ricevuto_dalla_presa(ip, porta, dati)

    def ricevuto_dalla_presa(self, ip: str, porta: int, dati: bytes) -> None:
        if ip == self.pc:
            self.coda.put((ip, porta, dati))

    def rispondi(self, ip: str, porta: int, dati: bytes) -> None:
        self.presa.sendto(dati, (ip, porta))

    def chiudi(self) -> None:
        self.presa.close()


class AscoltoTcpdump(Ascolto):
    """Come Ascolto, ma i biglietti li legge tcpdump: li vede anche se il firewall del GW li scarta."""

    def __init__(self, gw: str, pc: str, porta: int, scheda: str) -> None:
        super().__init__(gw, pc, porta)
        self.scheda = scheda
        self.processo: Optional[subprocess.Popen] = None

    def avvia(self) -> None:
        super().avvia()                              # svuota la presa: i biglietti veri arrivano da tcpdump
        filtro = f"udp and src host {self.pc} and dst host {self.gw} and dst port {self.porta}"
        comando = ["sudo", "-n", "tcpdump", "-i", self.scheda, "-n", "-U", "-s", "2048", "-w", "-", filtro]
        self.processo = subprocess.Popen(comando, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                         stdin=subprocess.DEVNULL)
        threading.Thread(target=self._leggi_tcpdump, daemon=True).start()

    def ricevuto_dalla_presa(self, ip: str, porta: int, dati: bytes) -> None:
        return                                       # li ha già visti tcpdump

    def _leggi_tcpdump(self) -> None:
        try:
            leggi_pacchetti_pcap(self.processo.stdout, lambda ip, porta, dati: self.coda.put((ip, porta, dati)))
        except (EOFError, ValueError, OSError) as errore:
            self.errore = f"tcpdump si è fermato ({errore})"

    def chiudi(self) -> None:
        if self.processo is not None and self.processo.poll() is None:
            self.processo.terminate()
            try:
                self.processo.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.processo.kill()
        super().chiudi()


# --------------------------------------------------------------------------- esecuzione degli ordini

class Esecutore:
    """Esegue gli ordini con i programmi di ~/plp, gli stessi che si lanciano a mano."""

    durata_minima_s = DURATA_MINIMA_S

    def __init__(self, cartella: Path, cartella_registri: Path, scrivi: Callable[[str], None],
                 schede: Tuple[str, str] = SCHEDE_TORINO) -> None:
        self.cartella = cartella
        self.registri = cartella_registri
        self.scrivi = scrivi
        self.schede = schede
        self.cattura: Optional[subprocess.Popen] = None
        self.nome_cattura = ""
        self.registro_cattura: Optional[Path] = None
        self.fine_massima = 0.0

    # comandi (sostituiti nei collaudi senza GW)
    def comando_togli(self) -> List[str]:
        return ["bash", str(self.cartella / "gw_netem.sh"), "togli-netem"]

    def comando_netem(self, argomenti: Tuple[str, ...]) -> List[str]:
        return ["bash", str(self.cartella / "02G-netem-plp.sh")] + list(argomenti)

    def comando_verifica(self) -> List[str]:
        return ["bash", str(self.cartella / "gw_netem.sh"), "prova"]

    def comando_cattura(self, nome: str, durata_s: int) -> List[str]:
        return ["bash", str(self.cartella / "cattura_gateway.sh"), nome, self.schede[0], self.schede[1], "8765",
                str(durata_s)]

    def esegui(self, biglietto: Biglietto) -> Esito:
        ordine, argomenti = biglietto.ordine, biglietto.argomenti
        if ordine == "STATO":
            occupato = f", cattura {self.nome_cattura} in corso" if self._cattura_viva() else ""
            return Esito(True, f"pronto (Python {sys.version.split()[0]}{occupato})")
        if ordine == "RETE":
            return self.rete(argomenti)
        if ordine == "VERIFICA" and not argomenti:
            return self.verifica()
        if ordine == "CATTURA" and len(argomenti) == 2:
            return self.avvia_cattura(argomenti[0], argomenti[1])
        if ordine == "FINE" and len(argomenti) == 1:
            return self.fine_cattura(argomenti[0])
        return Esito(False, f"ordine {ordine} con argomenti sbagliati: {' '.join(argomenti)}")

    def _lancia(self, comando: List[str]) -> Tuple[int, List[str]]:
        """Lancia un programma, ne mostra le righe sul terminale e le restituisce."""
        righe = []
        with subprocess.Popen(comando, cwd=str(self.cartella), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              universal_newlines=True, errors="replace") as processo:
            for riga in processo.stdout:
                riga = riga.rstrip("\n")
                righe.append(riga)
                self.scrivi("    | " + riga)
        return processo.returncode, righe

    def rete(self, argomenti: Tuple[str, ...]) -> Esito:
        if self._cattura_viva():
            return Esito(False, f"c'è ancora la cattura {self.nome_cattura}: netem non si cambia adesso")
        if argomenti == ("togli",):
            codice, righe = self._lancia(self.comando_togli())
            attenzioni = [r for r in righe if r.startswith("ATTENZIONE")]
            if codice == 0 and not attenzioni:
                return Esito(True, "netem tolto")
            return Esito(False, (attenzioni or righe or ["nessuna uscita"])[-1] + f" (codice {codice})")
        if not 1 <= len(argomenti) <= 4 or not all(_ARGOMENTO_RETE.match(a) for a in argomenti):
            return Esito(False, f"argomenti di netem non validi: {' '.join(argomenti)}")
        codice, righe = self._lancia(self.comando_netem(argomenti))
        finali = [r for r in righe if r.startswith("OK: netem solo sull'app")]
        if codice == 0 and finali:
            return Esito(True, finali[-1])
        brutte = [r for r in righe if "NON misurare" in r or r.startswith("[!]") or "ERRORE" in r.upper()]
        return Esito(False, (brutte or righe or ["nessuna uscita"])[-1] + f" (codice {codice})")

    def verifica(self) -> Esito:
        codice, righe = self._lancia(self.comando_verifica())
        for riga in reversed(righe):
            trovato = _VERDETTO.match(riga.strip())
            if trovato:
                return Esito(trovato.group(1) == "OK", trovato.group(2))
        return Esito(False, f"nessuna riga VERDETTO (codice {codice})")

    def _cattura_viva(self) -> bool:
        return self.cattura is not None and self.cattura.poll() is None

    def avvia_cattura(self, nome: str, durata: str) -> Esito:
        if not _NOME.match(nome):
            return Esito(False, f"nome della prova non valido: {nome}")
        if not durata.isdigit() or not self.durata_minima_s <= int(durata) <= DURATA_MASSIMA_S:
            return Esito(False, f"durata della cattura non valida: {durata}")
        if self._cattura_viva():
            return Esito(False, f"c'è ancora la cattura {self.nome_cattura}")
        self.registri.mkdir(parents=True, exist_ok=True)
        self.registro_cattura = self.registri / f"{nome}_{time.strftime('%Y%m%d_%H%M%S')}.txt"
        with self.registro_cattura.open("w") as registro:
            self.cattura = subprocess.Popen(self.comando_cattura(nome, int(durata)), cwd=str(self.cartella),
                                            stdout=registro, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        self.nome_cattura = nome
        self.fine_massima = time.monotonic() + int(durata) + MARGINE_FINE_CATTURA_S
        limite = time.monotonic() + ATTESA_AVVIO_CATTURA_S
        while time.monotonic() < limite:
            testo = self._testo_cattura()
            avviate = [r for r in testo.splitlines() if r.startswith("Catture avviate")]
            if avviate:
                return Esito(True, avviate[-1])
            if self.cattura.poll() is not None:
                return Esito(False, "cattura non partita: " + self._ultime_righe(testo))
            time.sleep(0.1)
        return Esito(False, f"la cattura non dice 'Catture avviate' dopo {ATTESA_AVVIO_CATTURA_S} s")

    def fine_cattura(self, nome: str) -> Esito:
        if self.cattura is None or nome != self.nome_cattura:
            return Esito(False, f"nessuna cattura {nome} in corso")
        while self._cattura_viva() and time.monotonic() < self.fine_massima:
            time.sleep(0.2)
        if self._cattura_viva():
            return Esito(False, f"la cattura {nome} non si è fermata da sola: in GW-2 "
                                f"sudo pkill -TERM -f '^tcpdump .*/catture/{nome}_gateway_'")
        codice, testo = self.cattura.returncode, self._testo_cattura()
        self.cattura = None
        _sistema_terminale()
        if "tcpdump ha perso dei pacchetti" in testo:
            return Esito(False, "tcpdump ha perso dei pacchetti: conviene ripetere la prova")
        if codice == 0 and "Durata massima raggiunta" in testo:
            salvate = [r for r in testo.splitlines() if r.startswith("Catture salvate in")]
            return Esito(True, (salvate or ["cattura finita"])[-1])
        return Esito(False, f"cattura finita male (codice {codice}): " + self._ultime_righe(testo))

    def _testo_cattura(self) -> str:
        try:
            return self.registro_cattura.read_text(errors="replace") if self.registro_cattura else ""
        except OSError:
            return ""

    @staticmethod
    def _ultime_righe(testo: str) -> str:
        return " / ".join(r.strip() for r in testo.splitlines()[-3:] if r.strip()) or "nessuna uscita"


class EsecutoreFinto(Esecutore):
    """Per i collaudi senza GW: stessi controlli, programmi finti che scrivono le stesse righe."""

    durata_minima_s = 1

    def _python(self, codice: str) -> List[str]:
        return [sys.executable, "-c", codice]

    def comando_togli(self) -> List[str]:
        return self._python("print('OK          netem PLP tolto da eno1 (finto)')")

    def comando_netem(self, argomenti: Tuple[str, ...]) -> List[str]:
        return self._python(f"print(\"OK: netem solo sull'app (finto: {' '.join(argomenti)})\")")

    def comando_verifica(self) -> List[str]:
        return self._python("print('OK          VERDETTO: netem finto attivo')")

    def comando_cattura(self, nome: str, durata_s: int) -> List[str]:
        return self._python(
            "import time, sys\n"
            f"print('Catture avviate in /finto/{nome} (si fermano da sole dopo {durata_s} s)', flush=True)\n"
            f"time.sleep({durata_s})\n"
            f"print('Durata massima raggiunta ({durata_s} s): le catture si sono fermate.')\n"
            f"print('Catture salvate in /finto/{nome}')\n")


def _sistema_terminale() -> None:
    """Come la scorciatoia "cattura" a mano: dopo tcpdump il terminale può restare storto."""
    if os.name == "posix" and sys.stdin.isatty():
        subprocess.call(["stty", "sane"])


# --------------------------------------------------------------------------- il ciclo principale

class Segue:
    """Riceve i biglietti, esegue un ordine alla volta, rimanda la risposta; i doppioni non si rifanno."""

    def __init__(self, ascolto: Ascolto, esecutore: Esecutore, scrivi: Callable[[str], None]) -> None:
        self.ascolto, self.esecutore, self.scrivi = ascolto, esecutore, scrivi
        self.ultimi: Dict[str, Tuple[int, bytes]] = {}

    def gestisci(self, ip: str, porta: int, dati: bytes) -> Optional[bytes]:
        """Gestisce un pacchetto e restituisce la risposta mandata (None se ignorato)."""
        biglietto = leggi_biglietto(dati)
        if biglietto is None:
            return None
        ultimo = self.ultimi.get(biglietto.sessione)
        if ultimo is not None and biglietto.numero <= ultimo[0]:
            if biglietto.numero == ultimo[0]:
                self.ascolto.rispondi(ip, porta, ultimo[1])      # la risposta di prima si era persa
                return ultimo[1]
            return None                                          # biglietto vecchio: niente
        self.scrivi(f"{time.strftime('%H:%M:%S')}  <- {biglietto.ordine} {' '.join(biglietto.argomenti)}")
        try:
            esito = self.esecutore.esegui(biglietto)
        except (OSError, ValueError, subprocess.SubprocessError) as errore:
            esito = Esito(False, f"errore del GW: {errore}")
        risposta = scrivi_risposta(biglietto, esito)
        self.ultimi[biglietto.sessione] = (biglietto.numero, risposta)
        self.ascolto.rispondi(ip, porta, risposta)
        self.scrivi(f"{time.strftime('%H:%M:%S')}  -> {'OK' if esito.ok else 'ERRORE'}: {esito.testo}")
        return risposta

    def gira(self, rinnova_sudo: Callable[[], None], fermati: Optional[threading.Event] = None) -> None:
        prossimo_sudo = time.monotonic() + INTERVALLO_SUDO_S
        while fermati is None or not fermati.is_set():
            if self.ascolto.errore:
                raise RuntimeError(self.ascolto.errore)
            try:
                ip, porta, dati = self.ascolto.coda.get(timeout=1)
            except queue.Empty:
                pass
            else:
                self.gestisci(ip, porta, dati)
            if time.monotonic() >= prossimo_sudo:
                rinnova_sudo()
                prossimo_sudo = time.monotonic() + INTERVALLO_SUDO_S


def _scrivi(testo: str) -> None:
    print(testo, flush=True)


def _uscita_senza_errori_di_lettere() -> None:
    """Con un terminale senza UTF-8 una lettera accentata non deve fermare il programma."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    else:                                            # Python 3.6
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding=sys.stdout.encoding, errors="replace",
                                      line_buffering=True)


def main(argv: Optional[List[str]] = None) -> int:
    cartella = Path(__file__).resolve().parent
    try:
        schede = schede_da_conf(leggi_conf_gw(cartella))
    except ValueError as errore:
        _scrivi(f"{errore}: correggi plp_gw.conf")
        return 1
    parser = argparse.ArgumentParser(description="GW che obbedisce al PC paziente (prove automatiche del punto 3)")
    parser.add_argument("--pc", default=PC, help="indirizzo del PC paziente (default: %(default)s)")
    parser.add_argument("--gw", default=GW, help="indirizzo del GW verso il PC paziente (default: %(default)s)")
    parser.add_argument("--porta", type=int, default=PORTA, help="porta UDP dei biglietti (default: %(default)s)")
    parser.add_argument("--scheda", default=schede[0],
                        help="scheda verso il PC paziente (default: %(default)s, da plp_gw.conf se c'è)")
    parser.add_argument("--ascolto", choices=("tcpdump", "presa"), default="tcpdump",
                        help="tcpdump (default: funziona anche col firewall) o presa UDP normale")
    parser.add_argument("--finto", action="store_true", help="collaudo senza GW: programmi finti, niente sudo")
    parser.add_argument("--cartella-registri", type=Path, default=None,
                        help="dove scrivere i registri delle catture (default: ~/plp/automatico)")
    args = parser.parse_args(argv)
    _uscita_senza_errori_di_lettere()
    esecutore_classe = EsecutoreFinto if args.finto else Esecutore
    esecutore = esecutore_classe(cartella, args.cartella_registri or cartella / "automatico", _scrivi,
                                 (args.scheda, schede[1]))
    if not args.finto:
        for programma in ("02G-netem-plp.sh", "gw_netem.sh", "cattura_gateway.sh"):
            if not (cartella / programma).is_file():
                _scrivi(f"Manca {cartella / programma}: copia prima gli script nel GW (passo 4 della guida)")
                return 1
    usa_sudo = not args.finto
    if usa_sudo:
        _scrivi("Serve la password di sudo (per netem e tcpdump): la scrivi tu, non viene salvata.")
        if subprocess.call(["sudo", "-v"]) != 0:
            return 1
    try:
        if args.ascolto == "tcpdump" and not args.finto:
            ascolto: Ascolto = AscoltoTcpdump(args.gw, args.pc, args.porta, args.scheda)
        else:
            ascolto = Ascolto(args.gw, args.pc, args.porta)
    except OSError as errore:
        _scrivi(f"Non riesco ad aprire {args.gw}:{args.porta} ({errore}): l'alias {args.gw} c'è? "
                f"gw_segue.py è già acceso in un'altra finestra?")
        return 1
    ascolto.avvia()
    _scrivi(f"Pronto: aspetto il PC paziente ({args.pc} -> {args.gw}:{args.porta}, ascolto {args.ascolto}"
            f"{', FINTO' if args.finto else ''}). Lascia aperta questa finestra; Ctrl+C per uscire.")

    def rinnova_sudo() -> None:
        if usa_sudo:
            subprocess.call(["sudo", "-n", "-v"], stderr=subprocess.DEVNULL)

    try:
        Segue(ascolto, esecutore, _scrivi).gira(rinnova_sudo)
    except KeyboardInterrupt:
        _scrivi("Uscita (Ctrl+C).")
    except RuntimeError as errore:
        _scrivi(f"FERMO: {errore}. Rilancia: python3 ~/plp/gw_segue.py")
        return 1
    finally:
        if esecutore._cattura_viva():
            _scrivi(f"La cattura {esecutore.nome_cattura} è ancora accesa: si ferma da sola entro due minuti.")
        ascolto.chiudi()
    return 0


if __name__ == "__main__":
    sys.exit(main())
