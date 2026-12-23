"""sicurezza_misure.py, benchmark_lstm.py, benchmark_server.py e controllo_lstm.py: le parti che si provano senza GPU."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import benchmark_lstm as bl
import benchmark_server as bs
import controllo_lstm as cl
import sicurezza_misure as sm

class TestSicurezza(unittest.TestCase):
    _COPIA = r'C:\x\python.exe -B "C:\Users\user\Desktop\PLP-XR\SERVER IA GPU\server_ia.py" --porta 8775'

    def test_processi_dal_json(self) -> None:
        self.assertEqual(sm.leggi_processi_json('{"ProcessId": 7, "ParentProcessId": 3, "CommandLine": "python x.py"}'),
                         [(7, 3, "python x.py")])                          # un oggetto solo, non una lista
        self.assertEqual(sm.leggi_processi_json('[{"ProcessId": 7, "CommandLine": null}]'), [(7, 0, None)])
        self.assertEqual(sm.leggi_processi_json("  "), [])
        with self.assertRaises(ValueError):
            sm.leggi_processi_json("Get-CimInstance: errore")

    def test_server_vero_riconosciuto(self) -> None:
        processi = [(10, 1, r'"..\rete6g\venv\Scripts\python.exe" server_ia.py --nome-prova lab_30fps'),
                    (11, 1, self._COPIA), (12, 1, r"python.exe genera_video_mano.py")]
        motivi = sm.motivi_per_non_misurare(sm.Lettura(processi, {8775}))
        self.assertEqual(len(motivi), 1)                 # la copia GPU (porte di prova) non conta
        self.assertIn("PID 10", motivi[0])
        self.assertEqual(len(sm.motivi_per_non_misurare(sm.Lettura([], {8765, 8766}))), 2)
        self.assertEqual(sm.motivi_per_non_misurare(sm.Lettura(processi[1:], {135, 8775, 8776})), [])

    def test_nel_dubbio_si_sta_fermi(self) -> None:
        casi = {"processi illeggibili": sm.Lettura(None, set()), "porte illeggibili": sm.Lettura([], None),
                "riga di comando nascosta": sm.Lettura([(5, 1, None)], set()),
                "maiuscole": sm.Lettura([(5, 1, r"python C:\SERVER IA\Server_IA.py")], set()),
                "come modulo": sm.Lettura([(5, 1, "python -m server_ia --porta 9000")], set()),
                "altra misura": sm.Lettura([(5, 1, "python client_prova.py --secondi 60")], set())}
        for nome, lettura in casi.items():
            with self.subTest(caso=nome):
                self.assertEqual(len(sm.motivi_per_non_misurare(lettura)), 1)

    def test_il_benchmark_non_si_ferma_da_solo(self) -> None:
        processi = [(20, 19, "python benchmark_lstm.py --motori tf"), (19, 1, "python benchmark_lstm.py --motori tf")]
        self.assertEqual(sm.motivi_per_non_misurare(sm.Lettura(processi, set()), pid_propri=(20, 19)), [])
        self.assertEqual(len(sm.motivi_per_non_misurare(sm.Lettura(processi, set()))), 2)

    def test_via_libera(self) -> None:
        with mock.patch.object(sm, "processi_python", return_value=[]), \
                mock.patch.object(sm, "porte_in_ascolto", return_value={8765}):
            with self.assertLogs("sicurezza_misure", "ERROR"):
                self.assertFalse(sm.via_libera())
            with self.assertLogs("sicurezza_misure", "WARNING"):
                self.assertTrue(sm.via_libera(forza=True))
        with mock.patch.object(sm, "processi_python", return_value=[]), \
                mock.patch.object(sm, "porte_in_ascolto", return_value=set()):
            self.assertTrue(sm.via_libera())
        with mock.patch.object(sm, "processi_python", return_value=None), \
                mock.patch.object(sm, "porte_in_ascolto", return_value=set()), \
                self.assertLogs("sicurezza_misure", "ERROR"):
            self.assertFalse(sm.via_libera())

    def test_lettura_vera_di_questo_pc(self) -> None:
        processi, porte = sm.processi_python(), sm.porte_in_ascolto()
        self.assertIsNotNone(processi)
        self.assertIsNotNone(porte)
        self.assertTrue(any(pid == os.getpid() for pid, _, _ in processi or []))   # questo test è un Python


class _LstmFinta:
    def __init__(self) -> None:
        self.chiamate = 0

    def predici(self, batch: np.ndarray) -> np.ndarray:
        self.chiamate += 1
        assert batch.shape == (1, 60, 63)
        return np.full(7, 1 / 7, dtype=np.float32)


class TestBenchmarkLstm(unittest.TestCase):
    def test_misura_conta_le_chiamate(self) -> None:
        modello = _LstmFinta()
        tempi, cpu_ms = bl.misura(modello, cl.finestre_casuali(0, 3), ripetizioni=20, riscaldamento=5, ritmo_hz=0)
        self.assertEqual((len(tempi), modello.chiamate), (20, 25))
        self.assertGreaterEqual(cpu_ms, 0.0)

    def test_ritmo_rispettato(self) -> None:
        inizio = time.perf_counter()
        bl.misura(_LstmFinta(), cl.finestre_casuali(0, 2), ripetizioni=10, riscaldamento=1, ritmo_hz=100)
        self.assertGreaterEqual(time.perf_counter() - inizio, 0.08)    # 10 chiamate a 100 Hz: almeno 9 pause

    def test_statistiche(self) -> None:
        s = bl.statistiche_ms([1000.0] * 99 + [5000.0])
        self.assertEqual((s["n"], s["mediana"], s["massimo"]), (100, 1.0, 5.0))

    def test_argomenti_sbagliati(self) -> None:
        for argomenti in (["--motori", "cuda"], ["--thread", "a"], ["--ripetizioni", "3"]):
            with self.subTest(argomenti=argomenti), contextlib.redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit):
                bl._argomenti(argomenti)


class TestBenchmarkServer(unittest.TestCase):
    def setUp(self) -> None:
        self._cartella = tempfile.TemporaryDirectory()
        self.cartella = Path(self._cartella.name)

    def tearDown(self) -> None:
        self._cartella.cleanup()

    def test_ordine_alternato(self) -> None:
        self.assertEqual(bs.ordine_giri(["a", "b", "c"], 2), [("a", 0), ("b", 0), ("c", 0), ("c", 1), ("b", 1), ("a", 1)])

    def test_cartella_giusta_non_quella_del_client(self) -> None:
        for nome in ("bench_tf_0_20261104_150000", "bench_tf_0_client_20261104_150001", "bench_tf_01_20261104_150002"):
            (self.cartella / nome).mkdir()
            (self.cartella / nome / "run_info.json").write_text("{}", encoding="utf-8")
        self.assertEqual(bs._cartella_di(self.cartella, "bench_tf_0").name, "bench_tf_0_20261104_150000")
        self.assertEqual(bs._cartella_di(self.cartella, "bench_tf_0_client").name, "bench_tf_0_client_20261104_150001")
        with self.assertRaises(RuntimeError):
            bs._cartella_di(self.cartella, "bench_onnx-cpu_0")

    def _scrivi_csv(self, nome: str, colonne: list[str], righe: list[list[object]]) -> None:
        with open(self.cartella / nome, "w", newline="", encoding="utf-8") as f:
            scrittore = csv.writer(f)
            scrittore.writerow(colonne)
            scrittore.writerows(righe)

    def test_lettura_dei_csv_salta_il_riscaldamento(self) -> None:
        self._scrivi_csv("server_frame.csv", ["frame_id", "attesa_us", "decodifica_us", "mediapipe_us", "scena_us",
                                              "t4_ns", "t5_ns"],
                         [[0, 1, 2, 3, 4, 0, 99_000], [1, 10, 20, 30, 40, 1_000_000, 1_025_000]])
        self._scrivi_csv("server_giudizi.csv", ["frame_id", "lstm_us", "t4_ns", "t6_ns"],
                         [[0, 5, 0, 1], [1, 3000.5, 1_000_000, 1_030_000]])
        self._scrivi_csv("client_messaggi.csv", ["tipo", "frame_id", "totale_us"],
                         [["mano", 0, 1], ["mano", 1, 26000], ["giudizio", 1, 31000]])
        frame = bs.leggi_frame(self.cartella, riscaldamento=1)
        self.assertEqual((frame["mediapipe_us"], frame["t5_meno_t4_us"]), ([30.0], [25.0]))
        self.assertEqual((frame["lstm_us"], frame["t6_meno_t4_us"]), ([3000.5], [30.0]))
        self.assertEqual(bs.leggi_client(self.cartella, riscaldamento=1),
                         {"t11_meno_t1_us": [26000.0], "t12_meno_t1_us": [31000.0]})

    def test_riassunto_con_motore_effettivo_e_giri_falliti(self) -> None:
        server, client = self.cartella / "bench_onnx-gpu_0_20261104_150000", self.cartella / "c"
        server.mkdir()
        client.mkdir()
        (server / "server_frame.csv").write_text("frame_id,attesa_us,decodifica_us,mediapipe_us,scena_us,t4_ns,t5_ns\n"
                                                 "5,1,2,3000,4,0,4000000\n", encoding="utf-8")
        (server / "server_giudizi.csv").write_text("frame_id,lstm_us,t4_ns,t6_ns\n5,3000,0,8000000\n", encoding="utf-8")
        (client / "client_messaggi.csv").write_text("tipo,frame_id,totale_us\nmano,5,4500\n", encoding="utf-8")
        info = {"motore_lstm": {"motore_effettivo": "onnx-gpu", "provider": ["CUDAExecutionProvider"],
                                "dispositivo_lstm": "cpu"}, "riepilogo": {"lstm_saltate": 2, "mani_trovate_percento": 100}}
        (server / "run_info.json").write_text(json.dumps(info), encoding="utf-8")
        esiti = [{"giro": "g0", "motore": "onnx-gpu", "server": str(server), "client": str(client)},
                 {"giro": "g1", "motore": "onnx-gpu", "errore": "server non pronto"}]
        sintesi = bs.riassumi(esiti, riscaldamento=0)["onnx-gpu"]
        self.assertEqual(sintesi["motore_effettivo"], ["onnx-gpu, CUDAExecutionProvider, LSTM su CPU"])
        self.assertEqual((sintesi["lstm_saltate"], sintesi["errori"]), (2, ["g1: server non pronto"]))
        self.assertEqual(sintesi["fasi"]["t6_meno_t4_us"]["mediana"], 8.0)
        args = bs._argomenti(["--video", str(self._video())])
        testo = bs.testo_riepilogo({"onnx-gpu": sintesi}, args)
        self.assertIn("LSTM su CPU", testo)
        self.assertIn("Giri non riusciti", testo)
        self.assertEqual(bs.descrivi_motore({"motore_effettivo": "onnx-cpu", "dispositivo_lstm": "cpu",
                                             "provider": ["CPUExecutionProvider"], "ricaduta": "GPU non disponibile: CPU"}),
                         "onnx-cpu, CPUExecutionProvider, LSTM su CPU (RICADUTA: GPU non disponibile: CPU)")

    def _video(self) -> Path:
        video = self.cartella / "v.avi"
        video.write_bytes(b"x")
        return video

    def test_porte_del_server_vero_rifiutate(self) -> None:
        video = self.cartella / "v.avi"
        video.write_bytes(b"x")
        for porta in ("8765", "8764"):
            with self.subTest(porta=porta), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                bs._argomenti(["--video", str(video), "--porta", porta])
        self.assertEqual(bs._argomenti(["--video", str(video)]).porta, 8775)


class TestControlloLstm(unittest.TestCase):
    def test_finestre_scorrevoli(self) -> None:
        punti = np.arange(100 * 63, dtype=np.float32).reshape(100, 63)
        finestre = cl.finestre_scorrevoli(punti, passo=15)
        self.assertEqual(finestre.shape, (3, 60, 63))                    # inizi 0, 15, 30
        np.testing.assert_array_equal(finestre[1, 0], punti[15])
        self.assertEqual(cl.finestre_scorrevoli(punti[:30], passo=1).shape, (0, 60, 63))
        with self.assertRaises(ValueError):
            cl.finestre_scorrevoli(np.zeros((70, 21)), passo=1)

    def test_gruppi_della_mano_disegnata(self) -> None:
        sequenza = cl.sequenza_mano_disegnata(lambda immagine: np.full(63, 0.5, dtype=np.float32), frame=76)
        self.assertEqual(sequenza.shape, (76, 63))
        gruppi = cl.gruppi_mano_disegnata(sequenza, seme=0)
        self.assertEqual(gruppi["mano_disegnata"].shape, (3, 60, 63))   # inizi 0, 8, 16
        self.assertTrue(np.all(gruppi["mano_compare"][:, :20] == 0))
        self.assertFalse(np.array_equal(gruppi["mano_disegnata_rumore"], gruppi["mano_disegnata"]))

    def test_confronto_delle_probabilita(self) -> None:
        a = np.array([[0.7, 0.3], [0.55, 0.45], [0.2, 0.8]])
        self.assertEqual(cl.confronta_probabilita(a, a)["diff_max"], 0.0)
        b = np.array([[0.7, 0.3], [0.65, 0.35], [0.6, 0.4]])
        r = cl.confronta_probabilita(b, a)
        self.assertAlmostEqual(r["diff_max"], 0.4)
        self.assertEqual(r["gesto_uguale_percento"], round(200 / 3, 2))        # il terzo cambia gesto
        self.assertEqual(r["decisione_uguale_percento"], round(100 / 3, 2))    # il secondo passa la soglia 0,6

    def test_superato(self) -> None:
        esito = {"tolleranza": 1e-4, "risultati": {"x": {"tutte": {"diff_max": 5e-5}}}}
        self.assertTrue(cl.superato(esito))
        esito["risultati"]["y"] = {"tutte": {"diff_max": 2e-4}}
        self.assertFalse(cl.superato(esito))


if __name__ == "__main__":
    unittest.main()
