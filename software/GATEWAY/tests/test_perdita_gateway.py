"""Controlli di perdita_gateway.py: pacchetti buttati da netem contati dalle catture, esiti, TCP."""

from __future__ import annotations

import ipaddress
import struct
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from pacchetti_tcp import FLAG_ACK
from perdita_gateway import (
    ESITO_CODA, ESITO_COME, ESITO_MENO, ESITO_NESSUNO, ESITO_PIU, ESITO_TCP, ESITO_TCP_ATTESE, ESITO_VUOTO, conta_perdita,
    esito_perdita, massimo_tcp_mbit, perdita_scenario, somma_conti, spiega_controlli, testo_pct,
)
from scrivi_pcap import ScrittoreCattura, pacchetto_tcp

PC, SERVER = ("10.66.1.1", 40000), ("10.66.2.2", 8765)
PC_PING, SERVER_PING = ("10.66.1.1", 40001), ("10.66.2.2", 8766)
S = 1_000_000_000
# (istante d'ingresso in ns, da, a, IP id, seq, byte di dati, uscito?)
Pacchetto = Tuple[int, Tuple[str, int], Tuple[str, int], int, int, int, bool]


def scrivi_catture(cartella: Path, pacchetti: Sequence[Pacchetto], attraversamento_ns: int = 50_000,
                   coda_ns: int = 3 * S, inizio_ens1_ns: Optional[int] = None) -> None:
    """lato_paziente_eno1.pcap e lato_server_ens1.pcap: ogni pacchetto entra da una scheda e, se `uscito`,
    esce dall'altra dopo attraversamento_ns. Un pacchetto "di testa" (10 ms prima del primo) e uno "di coda"
    (coda_ns dopo l'ultimo) su tutte e due le schede: le catture partono prima del traffico e finiscono dopo.
    inizio_ens1_ns: la cattura di ens1 parte solo a quell'istante (senza pacchetto di testa)."""
    cartella.mkdir(parents=True, exist_ok=True)
    eno1: List[Tuple[int, bytes]] = []
    ens1: List[Tuple[int, bytes]] = []
    for tempo, da, a, ip_id, seq, lunghezza, uscito in pacchetti:
        byte = pacchetto_tcp(*da, *a, seq, b"x" * lunghezza, flag=FLAG_ACK, ip_id=ip_id)
        verso_server = a[1] in (SERVER[1], SERVER_PING[1])
        ingresso, uscita = (eno1, ens1) if verso_server else (ens1, eno1)
        ingresso.append((tempo, byte))
        if uscito:
            uscita.append((tempo + attraversamento_ns, byte))
    fine = max(t for t, *_ in pacchetti) + coda_ns
    testa = min(t for t, *_ in pacchetti) - 10_000_000
    for lista in (eno1, ens1):
        lista.append((fine, pacchetto_tcp(*PC, *SERVER, 999_999, flag=FLAG_ACK, ip_id=65000)))
        lista.append((testa, pacchetto_tcp(*PC, *SERVER, 999_998, flag=FLAG_ACK, ip_id=64999)))
    if inizio_ens1_ns is not None:
        ens1 = [(tempo, byte) for tempo, byte in ens1 if tempo >= inizio_ens1_ns]
    for nome, lista in (("lato_paziente_eno1.pcap", eno1), ("lato_server_ens1.pcap", ens1)):
        with ScrittoreCattura(cartella / nome) as scrittore:
            for tempo, byte in sorted(lista, key=lambda e: e[0]):
                scrittore.scrivi(tempo, byte)


def prova_tipica(buttati_server: Sequence[int] = (5, 17, 60), buttati_pc: Sequence[int] = (3,)) -> List[Pacchetto]:
    """100 pezzi di dati verso il server, 40 ACK verso il PC, 4 PING (8766) per verso; alcuni non escono."""
    pacchetti: List[Pacchetto] = []
    for k in range(100):
        pacchetti.append((S + k * 1_000_000, PC, SERVER, 100 + k, 1000 + 1460 * k, 1460, k not in buttati_server))
    for k in range(40):
        pacchetti.append((S + k * 2_000_000 + 500, SERVER, PC, 7000 + k, 5000, 0, k not in buttati_pc))
    for k in range(4):
        pacchetti.append((S + k * 10_000_000 + 700, PC_PING, SERVER_PING, 300 + k, 77 + 20 * k, 20, True))
        pacchetti.append((S + k * 10_000_000 + 900, SERVER_PING, PC_PING, 400 + k, 88 + 30 * k, 30, True))
    return pacchetti


class _ConCartella(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name)


class TestContaPerdita(_ConCartella):
    def test_buttati_per_verso_e_porta(self) -> None:
        scrivi_catture(self.base / "p1", prova_tipica())
        conti = conta_perdita(self.base / "p1", [8765, 8766])
        verso_server, verso_pc = conti[8765]["ens1"].riassunto(), conti[8765]["eno1"].riassunto()
        self.assertEqual((verso_server["dati_entrati"], verso_server["dati_buttati"], verso_server["dati_pct"]),
                         (100, 3, 3.0))
        self.assertEqual((verso_pc["ack_entrati"], verso_pc["ack_buttati"], verso_pc["dati_entrati"]), (40, 1, 0))
        self.assertEqual((verso_server["attraversamento_dati_us"], verso_pc["attraversamento_ack_us"]), (50.0, 50.0))
        self.assertEqual([(c.entrati, c.buttati) for c in conti[8766].values()], [(4, 0), (4, 0)])

    def test_pacchetto_rimandato_conta_a_parte(self) -> None:
        pacchetti = prova_tipica(buttati_server=(), buttati_pc=())
        pacchetti.append((S + 500_000, PC, SERVER, 900, 1000 + 1460 * 3, 1460, False))     # perso...
        pacchetti.append((S + 900_000, PC, SERVER, 901, 1000 + 1460 * 3, 1460, True))      # ...e rimandato
        scrivi_catture(self.base / "p2", pacchetti)
        conto = conta_perdita(self.base / "p2", [8765])[8765]["ens1"]
        self.assertEqual((conto.dati_entrati, conto.dati_buttati), (102, 1))

    def test_bordi_delle_catture_non_contano(self) -> None:
        # l'ultimo pezzo entra 5 ms prima che la cattura d'uscita si fermi: forse è ancora nella coda di netem
        scrivi_catture(self.base / "p3", prova_tipica(buttati_server=(99,), buttati_pc=()), coda_ns=5_000_000)
        conto = conta_perdita(self.base / "p3", [8765])[8765]["ens1"]
        # margine = attraversamento più lungo (50 µs) + 10 ms: non contano i pezzi entrati dopo S + 93,95 ms
        self.assertEqual((conto.dati_entrati, conto.dati_buttati), (94, 0))

    def test_cattura_d_uscita_partita_tardi(self) -> None:
        # ens1 registra solo da S + 30 ms: i pezzi entrati prima non si sa se sono usciti, quindi non contano
        scrivi_catture(self.base / "p4", prova_tipica(buttati_server=(), buttati_pc=()), inizio_ens1_ns=S + 30_000_000)
        conto = conta_perdita(self.base / "p4", [8765])[8765]["ens1"]
        # il primo pacchetto registrato su ens1 è un ACK entrato a S + 30,0005 ms: contano i pezzi 31-99
        self.assertEqual((conto.dati_buttati, conto.dati_entrati), (0, 69))

    def test_cattura_vuota(self) -> None:
        scrivi_catture(self.base / "p5", prova_tipica())
        with ScrittoreCattura(self.base / "p5" / "lato_server_ens1.pcap"):
            pass                                                    # solo l'intestazione, nessun pacchetto
        with self.assertRaisesRegex(ValueError, "lato_server_ens1.pcap: nessun pacchetto"):
            conta_perdita(self.base / "p5", [8765])
        scenario, avvisi = perdita_scenario([self.base / "p5"], 8765, None, {"ens1": 1.0, "eno1": 1.0})
        self.assertEqual((scenario["app"], scenario["prove_contate"]), ({}, []))
        self.assertTrue(any("perdita non contata" in a for a in avvisi), avvisi)

    def test_somma_e_scenario(self) -> None:
        scrivi_catture(self.base / "a", prova_tipica())
        scrivi_catture(self.base / "b", prova_tipica(buttati_server=(1,), buttati_pc=()))
        (self.base / "rotta").mkdir()
        (self.base / "rotta" / "lato_paziente_eno1.pcap").write_bytes(b"non una cattura")
        somma = somma_conti([conta_perdita(self.base / c, [8765]) for c in ("a", "b")])
        self.assertEqual((somma[8765]["ens1"].dati_entrati, somma[8765]["ens1"].dati_buttati), (200, 4))
        scenario, avvisi = perdita_scenario([self.base / c for c in ("a", "b", "rotta")], 8765, 8766,
                                            {"ens1": 2.0, "eno1": 2.0})
        self.assertEqual(scenario["prove_contate"], ["a", "b"])
        self.assertEqual(scenario["app"]["ens1"]["esito"], ESITO_COME)       # 4 su 200 con il 2 %
        self.assertEqual(scenario["ping"]["ens1"]["esito"], ESITO_NESSUNO)
        self.assertTrue(any(a.startswith("rotta: perdita non contata") for a in avvisi), avvisi)
        senza, avvisi = perdita_scenario([self.base / "a"], 8765, None, {"ens1": 0.0, "eno1": 0.0})
        self.assertEqual((senza["app"]["ens1"]["esito"], senza["ping"]), (ESITO_PIU, {}))
        self.assertTrue(any("netem ha buttato" in a and "verso il server" in a for a in avvisi), avvisi)
        ignoto, _ = perdita_scenario([self.base / "a"], 8765, 8766, None)
        self.assertEqual(ignoto["app"]["ens1"]["esito"], "netem non noto")

    def test_raffiche_allargano_la_tolleranza(self) -> None:
        scrivi_catture(self.base / "a", prova_tipica())
        conto = conta_perdita(self.base / "a", [8765])[8765]["ens1"]
        self.assertLessEqual(conto.dati_buttati, 5)               # pochi buttati su 100: con il 20 % ne attende 20
        indipendenti, _ = perdita_scenario([self.base / "a"], 8765, None, {"ens1": 20.0, "eno1": 0.0})
        self.assertEqual(indipendenti["app"]["ens1"]["esito"], ESITO_MENO)
        a_raffica, avvisi = perdita_scenario([self.base / "a"], 8765, 8766, {"ens1": 20.0, "eno1": 0.0},
                                             fattori_varianza={"ens1": 10.0, "eno1": 10.0})
        self.assertEqual(a_raffica["app"]["ens1"]["esito"], ESITO_COME)
        self.assertEqual(a_raffica["app"]["ens1"]["fattore_varianza"], 10.0)    # nel JSON, per poterlo ricontrollare
        self.assertEqual(a_raffica["ping"]["ens1"]["esito"], ESITO_NESSUNO)    # i PING restano senza tolleranza
        self.assertNotIn("fattore_varianza", a_raffica["ping"]["ens1"])
        self.assertTrue(a_raffica["a_raffica"])
        self.assertFalse(any("verso il server" in a for a in avvisi), avvisi)

    def test_con_la_banda_la_coda_piena_non_e_un_errore(self) -> None:
        # con la banda limitata netem butta anche i pacchetti che trovano la coda piena: sembrano perdita
        scrivi_catture(self.base / "a", prova_tipica())
        senza, _ = perdita_scenario([self.base / "a"], 8765, 8766, {"ens1": 0.0, "eno1": 0.0})
        self.assertEqual(senza["app"]["ens1"]["esito"], ESITO_PIU)
        con, avvisi = perdita_scenario([self.base / "a"], 8765, 8766, {"ens1": 0.0, "eno1": 0.0}, banda_mbit=8.0)
        self.assertEqual((con["app"]["ens1"]["esito"], con["banda_mbit"], con["a_raffica"]), (ESITO_CODA, 8.0, False))
        self.assertTrue(any("con la banda limitata a 8 Mbit/s butta anche i pacchetti che trovano la coda piena" in a
                            for a in avvisi), avvisi)
        self.assertFalse(any("(più del previsto)" in a and "verso il server" in a for a in avvisi), avvisi)
        self.assertEqual(con["ping"]["ens1"]["esito"], ESITO_NESSUNO)            # i PING sono fuori da netem
        meno, _ = perdita_scenario([self.base / "a"], 8765, None, {"ens1": 20.0, "eno1": 0.0}, banda_mbit=8.0)
        self.assertEqual(meno["app"]["ens1"]["esito"], ESITO_MENO)               # "meno" resta un errore


def _udp(da: Tuple[str, int], a: Tuple[str, int], ip_id: int, dati: bytes) -> bytes:
    """Un pacchetto Ethernet + IPv4 + UDP (checksum a zero, come in scrivi_pcap)."""
    udp = struct.pack("!HHHH", da[1], a[1], 8 + len(dati), 0) + dati
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(udp), ip_id, 0x4000, 64, 17, 0,
                     ipaddress.ip_address(da[0]).packed, ipaddress.ip_address(a[0]).packed) + udp
    return bytes.fromhex("020000000002020000000001") + struct.pack("!H", 0x0800) + ip


class TestUdp(_ConCartella):
    def test_video_su_srt(self) -> None:
        # 100 datagrammi da 1316 byte verso il server (porta 8767), uno ogni 1 ms; il 7 e il 40 buttati.
        # Lo stesso contenuto con un altro IP id (ritrasmissione di SRT) conta a parte.
        pc, server = ("10.66.1.1", 50000), ("10.66.2.2", 8767)
        eno1, ens1 = [], []
        for k in range(100):
            pacchetto = _udp(pc, server, 500 + k, b"v" * 1316)
            eno1.append((S + k * 1_000_000, pacchetto))
            if k not in (7, 40):
                ens1.append((S + k * 1_000_000 + 50_000, pacchetto))
        eno1.append((S + 3 * S, _udp(pc, server, 9999, b"fine")))                 # le catture vanno avanti
        ens1 += [(S - 10_000_000, _udp(server, pc, 1, b"ack")), (S + 3 * S, _udp(server, pc, 2, b"fine"))]
        cartella = self.base / "srt"
        cartella.mkdir()
        for nome, lista in (("lato_paziente_eno1.pcap", eno1), ("lato_server_ens1.pcap", ens1)):
            with ScrittoreCattura(cartella / nome) as scrittore:
                for tempo, byte in sorted(lista, key=lambda e: e[0]):
                    scrittore.scrivi(tempo, byte)
        verso_server = conta_perdita(cartella, [8767], protocollo=17)[8767]["ens1"]
        self.assertEqual((verso_server.dati_entrati, verso_server.dati_buttati), (100, 2))
        # 1316 byte × 8 × 100 / 99 ms = 10,63 Mbit/s
        self.assertEqual(verso_server.riassunto()["mbit_s"], 10.634)
        self.assertEqual(conta_perdita(cartella, [8767])[8767]["ens1"].entrati, 0)     # in TCP non c'è niente
        scenario, _ = perdita_scenario([cartella], 8767, None, {"ens1": 1.0, "eno1": 1.0}, protocollo_app=17)
        self.assertEqual((scenario["protocollo"], scenario["app"]["ens1"]["esito"]), ("UDP", ESITO_COME))

    def test_ip_id_che_ricomincia(self) -> None:
        # 05/11: più di 65 536 datagrammi in una prova, l'IP id ricomincia da capo. Con lo stesso IP id e la
        # stessa lunghezza, due pacchetti SRT diversi si distinguono dal numero di sequenza nei dati.
        pc, server = ("10.66.1.1", 50000), ("10.66.2.2", 8767)
        eno1, ens1 = [], []
        for k in range(60):
            pacchetto = _udp(pc, server, 7, struct.pack("!II", k, 0) + b"v" * 1308)   # sempre IP id 7
            eno1.append((S + k * 1_000_000, pacchetto))
            if k != 30:
                ens1.append((S + k * 1_000_000 + 50_000, pacchetto))
        eno1.append((S + 3 * S, _udp(pc, server, 9999, b"fine")))
        ens1 += [(S - 10_000_000, _udp(server, pc, 1, b"ack")), (S + 3 * S, _udp(server, pc, 2, b"fine"))]
        cartella = self.base / "giro"
        cartella.mkdir()
        for nome, lista in (("lato_paziente_eno1.pcap", eno1), ("lato_server_ens1.pcap", ens1)):
            with ScrittoreCattura(cartella / nome) as scrittore:
                for tempo, byte in sorted(lista, key=lambda e: e[0]):
                    scrittore.scrivi(tempo, byte)
        verso_server = conta_perdita(cartella, [8767], protocollo=17)[8767]["ens1"]
        self.assertEqual((verso_server.dati_entrati, verso_server.dati_buttati), (60, 1))

    def test_rinvio_srt(self) -> None:
        # Il pacchetto 10 è buttato; SRT lo rimanda (stesso numero di sequenza, flag R = 0x04000000 nel secondo
        # campo) e il rinvio passa. Conta come un pacchetto nuovo, l'originale resta buttato: 21 entrati, 1
        # buttato. Il flag R basta anche se l'IP id fosse lo stesso.
        for stesso_ip_id in (False, True):
            with self.subTest(stesso_ip_id=stesso_ip_id):
                pc, server = ("10.66.1.1", 50000), ("10.66.2.2", 8767)
                eno1, ens1 = [], []
                for k in range(20):
                    pacchetto = _udp(pc, server, 100 + k, struct.pack("!II", k, 0) + b"v" * 1308)
                    eno1.append((S + k * 1_000_000, pacchetto))
                    if k != 10:
                        ens1.append((S + k * 1_000_000 + 50_000, pacchetto))
                rinvio = _udp(pc, server, 110 if stesso_ip_id else 500, struct.pack("!II", 10, 0x04000000) + b"v" * 1308)
                eno1.append((S + 25_000_000, rinvio))
                ens1.append((S + 25_050_000, rinvio))
                eno1.append((S + 3 * S, _udp(pc, server, 9999, b"fine")))
                ens1 += [(S - 10_000_000, _udp(server, pc, 1, b"ack")), (S + 3 * S, _udp(server, pc, 2, b"fine"))]
                cartella = self.base / f"rinvio_{stesso_ip_id}"
                cartella.mkdir()
                for nome, lista in (("lato_paziente_eno1.pcap", eno1), ("lato_server_ens1.pcap", ens1)):
                    with ScrittoreCattura(cartella / nome) as scrittore:
                        for tempo, byte in sorted(lista, key=lambda e: e[0]):
                            scrittore.scrivi(tempo, byte)
                verso_server = conta_perdita(cartella, [8767], protocollo=17)[8767]["ens1"]
                self.assertEqual((verso_server.dati_entrati, verso_server.dati_buttati), (21, 1))

    def test_firme_doppie_nel_log(self) -> None:
        # Due pacchetti identici (stessi IP id e dati) nella stessa cattura: il log lo dice.
        pc, server = ("10.66.1.1", 50000), ("10.66.2.2", 8767)
        uguale = _udp(pc, server, 7, b"\x80\x06\x00\x00" + b"\x00" * 12)            # due NAK identici
        eno1 = [(S, uguale), (S + 1_000_000, uguale), (S + 3 * S, _udp(pc, server, 9999, b"fine"))]
        ens1 = [(S + 50_000, uguale), (S + 3 * S, _udp(server, pc, 2, b"fine"))]
        cartella = self.base / "doppie"
        cartella.mkdir()
        for nome, lista in (("lato_paziente_eno1.pcap", eno1), ("lato_server_ens1.pcap", ens1)):
            with ScrittoreCattura(cartella / nome) as scrittore:
                for tempo, byte in lista:
                    scrittore.scrivi(tempo, byte)
        with self.assertLogs("perdita", level="WARNING") as log:
            conta_perdita(cartella, [8767], protocollo=17)
        self.assertTrue(any("stessa firma" in riga for riga in log.output), log.output)

    def test_dati_corti_senza_riempimento(self) -> None:
        # Un datagramma con 4 byte di dati: sul lato d'ingresso il frame Ethernet ha il riempimento fino a 60
        # byte, sul lato d'uscita no. La firma usa solo i byte entro la lunghezza IP: è lo stesso pacchetto.
        pc, server = ("10.66.1.1", 50000), ("10.66.2.2", 8767)
        corto = _udp(pc, server, 42, b"abcd")
        eno1 = [(S, corto + b"\x00" * (60 - len(corto))), (S + 3 * S, _udp(pc, server, 9999, b"fine"))]
        ens1 = [(S - 10_000_000, _udp(server, pc, 1, b"ack")), (S + 50_000, corto),
                (S + 3 * S, _udp(server, pc, 2, b"fine"))]                          # la cattura d'uscita già registra
        cartella = self.base / "corto"
        cartella.mkdir()
        for nome, lista in (("lato_paziente_eno1.pcap", eno1), ("lato_server_ens1.pcap", ens1)):
            with ScrittoreCattura(cartella / nome) as scrittore:
                for tempo, byte in lista:
                    scrittore.scrivi(tempo, byte)
        verso_server = conta_perdita(cartella, [8767], protocollo=17)[8767]["ens1"]
        self.assertEqual((verso_server.dati_entrati, verso_server.dati_buttati), (1, 0))


class TestEsiti(unittest.TestCase):
    def test_spiegazione_con_il_giro_non_applicabile(self) -> None:
        # con la banda limitata il giro PC ↔ GW non si giudica: non va scritto "manca lo scenario di riferimento"
        controlli = [{"scenario": "A", "chiave": "giro_pc_gateway", "esito": "non applicabile", "crescita_ms": None,
                      "nota": "con la banda limitata da netem a 8 Mbit/s ..."}]
        perdite = {"A": {"impostata_pct": {"ens1": 1.0}, "app": {"ens1": {"esito": ESITO_COME}}}}
        nuovi, spiegazioni = spiega_controlli(controlli, perdite)
        self.assertEqual(spiegazioni["A"], "il giro PC ↔ GW non si giudica: con la banda limitata da netem a 8 Mbit/s "
                                           ".... Quindi qui non si può dire se TCP regge la perdita")
        self.assertEqual(nuovi[0]["esito"], "non applicabile")

    def test_esito_perdita(self) -> None:
        # 10000 pacchetti all'1 %: attesi 100, deviazione standard 9,95 → va bene da 70 a 130
        self.assertEqual(esito_perdita(100, 10_000, 1.0), ESITO_COME)
        self.assertEqual(esito_perdita(130, 10_000, 1.0), ESITO_COME)
        self.assertEqual(esito_perdita(131, 10_000, 1.0), ESITO_PIU)
        self.assertEqual(esito_perdita(150, 10_000, 1.0), ESITO_PIU)
        self.assertEqual(esito_perdita(0, 10_000, 1.0), ESITO_MENO)
        self.assertEqual(esito_perdita(0, 5000, 0.0), ESITO_NESSUNO)
        self.assertEqual(esito_perdita(1, 5000, 0.0), ESITO_PIU)
        self.assertEqual(esito_perdita(0, 0, 1.0), ESITO_VUOTO)
        # 0,01 % (perdita001): su 60000 pacchetti ne attende 6, deviazione standard 2,45 → va bene fino a 14
        self.assertEqual(esito_perdita(0, 60_000, 0.01), ESITO_COME)
        self.assertEqual(esito_perdita(6, 60_000, 0.01), ESITO_COME)
        self.assertEqual(esito_perdita(14, 60_000, 0.01), ESITO_COME)
        self.assertEqual(esito_perdita(15, 60_000, 0.01), ESITO_PIU)
        # a raffica (profilo 13, media 2,35 %, varianza × 3,95): su 10000 attesi 235, va bene circa da 144 a 326
        self.assertEqual(esito_perdita(300, 10_000, 2.35), ESITO_PIU)
        self.assertEqual(esito_perdita(300, 10_000, 2.35, 3.95), ESITO_COME)
        self.assertEqual(esito_perdita(330, 10_000, 2.35, 3.95), ESITO_PIU)
        self.assertEqual(esito_perdita(131, 10_000, 1.0, 0.5), ESITO_PIU)       # mai più stretta delle indipendenti

    def test_percentuali_piccole(self) -> None:
        self.assertEqual([testo_pct(v) for v in (1.188, 1.0, 0.01, 0.0017, 0.0, None)],
                         ["1,19 %", "1 %", "0,01 %", "0,0017 %", "0 %", "—"])

    def test_massimo_di_tcp(self) -> None:
        # 1460 byte × 8 / 0,1 s × 1,2247 / √0,01 = 1,43 Mbit/s
        self.assertEqual(massimo_tcp_mbit(100.0, 1.0), 1.43)
        self.assertEqual(massimo_tcp_mbit(2.35, 1.0), 60.87)
        self.assertIsNone(massimo_tcp_mbit(100.0, 0.0))
        self.assertIsNone(massimo_tcp_mbit(0.0, 1.0))

    def test_spiega_controlli(self) -> None:
        def riga(scenario: str, chiave: str, esito: str, crescita: Optional[float]) -> dict:
            return {"scenario": scenario, "chiave": chiave, "esito": esito, "crescita_ms": crescita}

        controlli = [riga("perdita1", "giro_pc_gateway", "da controllare", 580.0),
                     riga("perdita1", "rete_gateway", "da controllare", 719.0),
                     riga("perdita1", "gateway_andata", "OK", 50.0),
                     riga("perdita01", "giro_pc_gateway", "da controllare", 300.0),
                     riga("perdita01", "rete_gateway", "da controllare", 400.0),
                     riga("solo_perdita1", "giro_pc_gateway", "OK", 0.2),
                     riga("solo_perdita1", "giro_ping", "OK", 0.0),
                     riga("senza_riferimento", "giro_pc_gateway", "senza riferimento", None),
                     riga("banda_basta", "giro_pc_gateway", "da controllare", 4.0),
                     riga("ritardo10", "giro_pc_gateway", "da controllare", 5.0)]
        perdite = {
            "perdita1": {"impostata_pct": {"ens1": 1.0, "eno1": 1.0},
                         "app": {"ens1": {"esito": ESITO_COME}, "eno1": {"esito": ESITO_COME}}},
            "perdita01": {"impostata_pct": {"ens1": 0.1, "eno1": 0.1},
                          "app": {"ens1": {"esito": ESITO_PIU}, "eno1": {"esito": ESITO_COME}}},
            "solo_perdita1": {"impostata_pct": {"ens1": 1.0, "eno1": 1.0}, "app": {}},
            "senza_riferimento": {"impostata_pct": {"ens1": 1.0, "eno1": 1.0}, "app": {}},
            "banda_basta": {"impostata_pct": {"ens1": 1.0, "eno1": 1.0}, "tcp": {"regge": True},
                            "app": {"ens1": {"esito": ESITO_COME}, "eno1": {"esito": ESITO_COME}}},
            "ritardo10": {"impostata_pct": {"ens1": 0.0, "eno1": 0.0}, "app": {}},
        }
        nuovi, spiegazioni = spiega_controlli(controlli, perdite)
        self.assertEqual([c["esito"] for c in nuovi], [ESITO_TCP, ESITO_TCP, "OK", "da controllare", "da controllare",
                                                       "OK", "OK", "senza riferimento", ESITO_TCP_ATTESE,
                                                       "da controllare"])
        self.assertEqual(controlli[0]["esito"], "da controllare")            # l'originale non cambia
        self.assertIn("cresciuto di 580 ms", spiegazioni["perdita1"])
        self.assertIn("non è verificata", spiegazioni["perdita01"])
        self.assertTrue(spiegazioni["solo_perdita1"].startswith("TCP regge"))
        self.assertIn("non si confronta", spiegazioni["senza_riferimento"])
        self.assertIn("la banda basterebbe", spiegazioni["banda_basta"])
        self.assertNotIn("ritardo10", spiegazioni)


if __name__ == "__main__":
    unittest.main()
