"""
FLUSSI_TCP.PY - I byte di ogni connessione TCP, rimessi in fila con il loro orario
=================================================================================
Un FRAME (il JPEG) viaggia spezzato in decine di pacchetti TCP; più messaggi
piccoli possono invece stare in un solo pacchetto. Per sapere quando un
messaggio è passato da una scheda bisogna rimettere in fila i byte.

Per ogni verso di ogni connessione si ricorda la PRIMA volta che ogni byte è
passato. In pratica a pezzi: "i byte da 1000 a 2447 sono passati alle
10:00:00,012345678".
- I pacchetti si elaborano in ordine di orario: così "prima volta" vuol dire
  davvero la prima, anche se TCP rimanda pezzi già spediti.
- Un pacchetto ripetuto (ritrasmissione TCP) non cambia quegli orari, ma
  viene contato: è il segno di una perdita.
- Un pezzo che manca nella cattura resta un buco: i messaggi che lo toccano
  risultano incompleti.

Le posizioni contano i byte di dati dall'inizio della connessione (il byte
dopo il SYN). Se la cattura è partita a connessione già aperta, si conta dal
primo byte visto.
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple

from pacchetti_tcp import FLAG_SYN, SegmentoTcp

_MODULO_SEQ = 1 << 32
_META_SEQ = 1 << 31


@dataclass(frozen=True)
class Verso:
    """Un verso di una connessione: da (ip, porta) a (ip, porta)."""

    ip_sorgente: str
    porta_sorgente: int
    ip_destinazione: str
    porta_destinazione: int

    def __str__(self) -> str:
        return f"{self.ip_sorgente}:{self.porta_sorgente} > {self.ip_destinazione}:{self.porta_destinazione}"


@dataclass(frozen=True)
class _Pezzo:
    """Byte consecutivi passati nello stesso istante (posizioni in numeri di sequenza "srotolati")."""

    inizio: int
    fine: int
    tempo_ns: int
    dati: memoryview


class FlussoTcp:
    """I dati di un verso di una connessione, con l'orario di prima vista di ogni byte."""

    def __init__(self, verso: Verso, numero: int) -> None:
        """Flusso vuoto.

        Args:
            verso: chi parla con chi.
            numero: numero progressivo della connessione nella cattura (per distinguere
                connessioni diverse con gli stessi indirizzi e porte).
        """
        self.verso = verso
        self.numero = numero
        self.segmenti = 0
        self.troncati = 0
        self._riferimento: Optional[int] = None
        self._syn: Optional[int] = None            # numero di sequenza del SYN, se visto
        self._inizi: List[int] = []
        self._pezzi: List[_Pezzo] = []
        self._ripetuti: List[Tuple[int, int, int]] = []    # (inizio, fine, tempo) dei pacchetti ripetuti
        self._ripetuti_ordinati = True
        self._ripetuto_piu_lungo = 0

    @property
    def syn_visto(self) -> Optional[int]:
        """Numero di sequenza (a 32 bit) del SYN che ha aperto il verso, se catturato."""
        return None if self._syn is None else self._syn % _MODULO_SEQ

    @property
    def vuoto(self) -> bool:
        """Vero se nel verso non è ancora passato nessun byte di dati."""
        return not self._pezzi

    @property
    def lunghezza(self) -> int:
        """Posizione subito dopo l'ultimo byte visto."""
        return self._pezzi[-1].fine - self._origine() if self._pezzi else 0

    @property
    def ripetuti(self) -> int:
        """Quanti pacchetti contenevano byte già visti (ritrasmissioni TCP)."""
        return len(self._ripetuti)

    def aggiungi(self, segmento: SegmentoTcp) -> None:
        """Aggiunge un segmento. I segmenti vanno dati in ordine di orario."""
        seq = self._srotola(segmento.seq)
        if segmento.flag & FLAG_SYN:
            self._syn = seq
            seq += 1                                 # il SYN occupa un numero di sequenza
        if len(segmento.dati) == 0:
            return
        self.segmenti += 1
        if len(segmento.dati) < segmento.lunghezza_dati:
            self.troncati += 1
        self._inserisci(seq, seq + len(segmento.dati), segmento.tempo_ns, segmento.dati)

    def byte(self, posizione: int, quanti: int) -> Optional[bytes]:
        """I byte da `posizione` in poi, o None se ne manca anche uno solo."""
        parti = self._parti(posizione, quanti)
        if parti is None or sum(len(parte) for parte in parti) < quanti:
            return None
        return b"".join(parti)

    def contiguo(self, posizione: int, massimo: int) -> bytes:
        """I byte disponibili senza buchi da `posizione` in poi (al massimo `massimo`)."""
        return b"".join(self._parti(posizione, massimo) or [])

    def prossimo_coperto(self, posizione: int) -> Optional[int]:
        """La prima posizione >= `posizione` di cui si conosce il byte (None se non ce ne sono)."""
        assoluta = self._origine() + posizione
        if self._indice_che_copre(assoluta) is not None:
            return posizione
        indice = bisect.bisect_right(self._inizi, assoluta)
        return self._pezzi[indice].inizio - self._origine() if indice < len(self._pezzi) else None

    def tempo_byte(self, posizione: int) -> Optional[int]:
        """Quando è passato per la prima volta il byte in `posizione` (None se non si sa)."""
        indice = self._indice_che_copre(self._origine() + posizione)
        return None if indice is None else self._pezzi[indice].tempo_ns

    def tempo_completo(self, inizio: int, fine: int) -> Optional[int]:
        """Quando sono passati TUTTI i byte da `inizio` a `fine` − 1 (None se c'è un buco)."""
        assoluta, limite = self._origine() + inizio, self._origine() + fine
        indice = self._indice_che_copre(assoluta)
        if indice is None:
            return None
        massimo = 0
        while assoluta < limite:
            if indice >= len(self._pezzi) or self._pezzi[indice].inizio > assoluta:
                return None
            pezzo = self._pezzi[indice]
            massimo = max(massimo, pezzo.tempo_ns)
            assoluta = pezzo.fine
            indice += 1
        return massimo

    def ripetizioni(self, inizio: int, fine: int) -> int:
        """Quanti pacchetti ripetuti toccano i byte da `inizio` a `fine` − 1."""
        if not self._ripetuti_ordinati:
            self._ripetuti.sort()
            self._ripetuti_ordinati = True
        assoluta, limite = self._origine() + inizio, self._origine() + fine
        da = bisect.bisect_left(self._ripetuti, (assoluta - self._ripetuto_piu_lungo,))
        a = bisect.bisect_left(self._ripetuti, (limite,))
        return sum(1 for r_inizio, r_fine, _ in self._ripetuti[da:a] if r_fine > assoluta)

    def _origine(self) -> int:
        """Numero di sequenza srotolato del byte in posizione 0."""
        if self._syn is not None:
            return self._syn + 1
        return self._inizi[0] if self._inizi else 0

    def _srotola(self, seq: int) -> int:
        """Numero di sequenza a 32 bit → intero che continua a crescere dopo 2^32."""
        if self._riferimento is None:
            self._riferimento = seq
            return seq
        differenza = (seq - self._riferimento) % _MODULO_SEQ
        if differenza >= _META_SEQ:
            differenza -= _MODULO_SEQ
        valore = self._riferimento + differenza
        self._riferimento = max(self._riferimento, valore)
        return valore

    def _indice_che_copre(self, assoluta: int) -> Optional[int]:
        indice = bisect.bisect_right(self._inizi, assoluta) - 1
        if indice >= 0 and self._pezzi[indice].fine > assoluta:
            return indice
        return None

    def _parti(self, posizione: int, quanti: int) -> Optional[List[memoryview]]:
        """Pezzi consecutivi da `posizione`, fino a `quanti` byte o al primo buco."""
        assoluta = self._origine() + posizione
        indice = self._indice_che_copre(assoluta)
        if indice is None:
            return None
        parti: List[memoryview] = []
        limite = assoluta + quanti
        while assoluta < limite and indice < len(self._pezzi):
            pezzo = self._pezzi[indice]
            if pezzo.inizio > assoluta:
                break
            fino = min(pezzo.fine, limite)
            parti.append(pezzo.dati[assoluta - pezzo.inizio:fino - pezzo.inizio])
            assoluta = fino
            indice += 1
        return parti

    def _inserisci(self, inizio: int, fine: int, tempo_ns: int, dati: memoryview) -> None:
        """Registra i byte [inizio, fine): solo le parti mai viste prendono questo orario."""
        indice = max(bisect.bisect_right(self._inizi, inizio) - 1, 0)
        cursore = inizio
        nuovi: List[_Pezzo] = []
        ripetuto = False
        while indice < len(self._pezzi) and cursore < fine:
            pezzo = self._pezzi[indice]
            if pezzo.inizio >= fine:
                break
            if pezzo.fine > cursore:
                if pezzo.inizio > cursore:
                    nuovi.append(_Pezzo(cursore, pezzo.inizio, tempo_ns,
                                        dati[cursore - inizio:pezzo.inizio - inizio]))
                ripetuto = True
                cursore = pezzo.fine
            indice += 1
        if cursore < fine:
            nuovi.append(_Pezzo(cursore, fine, tempo_ns, dati[cursore - inizio:]))
        if ripetuto:
            self._ripetuti.append((inizio, fine, tempo_ns))
            self._ripetuti_ordinati = False
            self._ripetuto_piu_lungo = max(self._ripetuto_piu_lungo, fine - inizio)
        for pezzo in nuovi:
            posto = bisect.bisect_left(self._inizi, pezzo.inizio)
            self._inizi.insert(posto, pezzo.inizio)
            self._pezzi.insert(posto, pezzo)


class TabellaFlussi:
    """Tutti i flussi di una cattura, uno per verso di ogni connessione."""

    def __init__(self) -> None:
        self._attuali: Dict[Verso, FlussoTcp] = {}
        self._ttl: Dict[Verso, Set[int]] = {}
        self.flussi: List[FlussoTcp] = []

    def aggiungi_tutti(self, segmenti: Iterable[SegmentoTcp]) -> None:
        """Aggiunge i segmenti in ordine di orario (a parità di orario, nell'ordine del file)."""
        for segmento in sorted(segmenti, key=lambda s: s.tempo_ns):
            self._aggiungi(segmento)

    def versi_a_u(self) -> List[str]:
        """Versi visti con più di un TTL: lo stesso traffico entra ed esce da questa scheda.

        Una scheda vede ogni verso una volta sola: in entrata (con il TTL di chi lo
        manda) o in uscita (con il TTL già scalato dal gateway). Due TTL nello stesso
        verso vogliono dire che il gateway rimanda il traffico dalla scheda da cui è
        entrato: l'altra scheda non lo vede e i tempi non valgono.
        """
        return [f"{verso} (TTL {', '.join(str(ttl) for ttl in sorted(valori))})"
                for verso, valori in self._ttl.items() if len(valori) > 1]

    def _aggiungi(self, segmento: SegmentoTcp) -> None:
        verso = Verso(segmento.ip_sorgente, segmento.porta_sorgente,
                      segmento.ip_destinazione, segmento.porta_destinazione)
        self._ttl.setdefault(verso, set()).add(segmento.ttl)
        flusso = self._attuali.get(verso)
        if flusso is None or (segmento.flag & FLAG_SYN and _nuova_connessione(flusso, segmento.seq)):
            flusso = FlussoTcp(verso, len(self.flussi))
            self._attuali[verso] = flusso
            self.flussi.append(flusso)
        flusso.aggiungi(segmento)


def _nuova_connessione(flusso: FlussoTcp, seq_syn: int) -> bool:
    """Un SYN su un verso già usato apre una connessione nuova (se non è un SYN ripetuto)."""
    if flusso.syn_visto is not None:
        return flusso.syn_visto != seq_syn
    return not flusso.vuoto
