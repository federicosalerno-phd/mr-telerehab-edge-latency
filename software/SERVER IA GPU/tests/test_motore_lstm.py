"""motore_lstm.py: scelta del motore della LSTM, ricadute con avviso, riconversione e controllo d'avvio."""

from __future__ import annotations

import importlib.util
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import motore_lstm as ml
from converti_lstm_onnx import (
    H5_PREDEFINITO, ONNX_PREDEFINITO, converti, impronta_file, impronta_onnx, leggi_modello_h5, predici_numpy,
)
from lstm_finta import scrivi_h5_finto

_ORT = importlib.util.find_spec("onnxruntime") is not None
_CONVERSIONE = _ORT and all(importlib.util.find_spec(p) for p in ("h5py", "onnx"))


def _provider_disponibili() -> list[str]:
    if not _ORT:
        return []
    import onnxruntime as ort

    return ort.get_available_providers()


class TestScelte(unittest.TestCase):
    def test_provider_gpu_in_ordine(self) -> None:
        cpu = "CPUExecutionProvider"
        self.assertEqual(ml.scegli_provider_gpu(["CUDAExecutionProvider", cpu]), "CUDAExecutionProvider")
        self.assertEqual(ml.scegli_provider_gpu(["DmlExecutionProvider", cpu]), "DmlExecutionProvider")
        self.assertEqual(ml.scegli_provider_gpu(["CUDAExecutionProvider", "DmlExecutionProvider"]),
                         "DmlExecutionProvider")           # solo DirectML fa la LSTM relu sulla GPU
        self.assertIsNone(ml.scegli_provider_gpu([cpu]))

    def test_nodi_dal_profilo(self) -> None:
        cpu, cuda = "CPUExecutionProvider", "CUDAExecutionProvider"
        eventi = [
            {"cat": "Session", "name": "model_loading"},
            {"cat": "Node", "name": "lstm_5_kernel_time", "args": {"provider": cpu, "op_name": "LSTM"}},
            {"cat": "Node", "name": "lstm_5_kernel_time", "args": {"provider": cpu, "op_name": "LSTM"}},
            {"cat": "Node", "name": "lstm_5_fence_before", "args": {"provider": cpu, "op_name": "LSTM"}},
            {"cat": "Node", "name": "Softmax_22_kernel_time", "args": {"provider": cuda, "op_name": "Softmax"}},
        ]
        nodi = ml.nodi_dal_profilo(eventi)
        self.assertEqual(nodi, [("lstm_5", "LSTM", cpu), ("Softmax_22", "Softmax", cuda)])
        self.assertEqual(ml.nodi_per_provider(nodi), {cpu: ["lstm_5"], cuda: ["Softmax_22"]})
        self.assertFalse(ml.lstm_sulla_gpu(nodi))

    def test_lstm_sulla_gpu(self) -> None:
        dml = "DmlExecutionProvider"
        self.assertTrue(ml.lstm_sulla_gpu([("strato_a", "LSTM", dml), ("x", "Softmax", "CPUExecutionProvider")]))
        self.assertTrue(ml.lstm_sulla_gpu([("lstm_9", "DmlFusedNode", dml)]))       # riconosciuto dal nome
        self.assertFalse(ml.lstm_sulla_gpu([("a", "LSTM", dml), ("b", "LSTM", "CPUExecutionProvider")]))
        self.assertFalse(ml.lstm_sulla_gpu([("x", "Softmax", dml)]))                # nessuna LSTM vista

    def test_motore_sconosciuto(self) -> None:
        with self.assertRaises(ValueError):
            ml.crea_modello_gesti("cuda", H5_PREDEFINITO, Path("x.onnx"))

    @unittest.skipIf(importlib.util.find_spec("tensorflow") is not None, "qui TensorFlow c'è: la ricaduta funzionerebbe")
    def test_senza_onnxruntime_ne_tensorflow_errore_chiaro(self) -> None:
        with mock.patch.dict(sys.modules, {"onnxruntime": None}), self.assertLogs("motore_lstm", "WARNING"), \
                self.assertRaises(ml.ErroreMotoreLstm):
            ml.crea_modello_gesti("onnx-cpu", H5_PREDEFINITO, Path("x.onnx"))


@unittest.skipUnless(_CONVERSIONE, "servono onnxruntime, onnx e h5py (venv GPU)")
class TestMotoriOnnx(unittest.TestCase):
    def setUp(self) -> None:
        self._cartella = tempfile.TemporaryDirectory()
        self.cartella = Path(self._cartella.name)
        self.h5 = Path(shutil.copy(H5_PREDEFINITO, self.cartella / "lstm.h5"))
        self.onnx = self.cartella / "lstm.onnx"
        self.finestra = np.random.default_rng(3).uniform(0, 1, (1, 60, 63)).astype(np.float32)

    def tearDown(self) -> None:
        self._cartella.cleanup()

    def _attese(self, h5: Path | None = None) -> np.ndarray:
        return predici_numpy(leggi_modello_h5(h5 or self.h5), self.finestra)[0]

    def test_onnx_cpu_converte_da_solo_e_calcola_giusto(self) -> None:
        profili_prima = set(Path(tempfile.gettempdir()).glob("lstm_onnx_*"))
        modello, info = ml.crea_modello_gesti("onnx-cpu", self.h5, self.onnx)
        self.assertTrue(self.onnx.is_file())                       # convertito all'avvio
        probabilita = modello.predici(self.finestra)
        self.assertEqual(probabilita.shape, (7,))
        np.testing.assert_allclose(probabilita, self._attese(), atol=1e-5)
        self.assertEqual((info["motore_chiesto"], info["motore_effettivo"], info["dispositivo_lstm"]),
                         ("onnx-cpu", "onnx-cpu", "cpu"))
        self.assertLess(info["differenza_avvio"], ml.TOLLERANZA_AVVIO)
        self.assertIn("lstm_5", info["nodi_per_provider"]["CPUExecutionProvider"])
        self.assertEqual(set(Path(tempfile.gettempdir()).glob("lstm_onnx_*")), profili_prima)   # profilo cancellato

    def test_onnx_gpu_senza_gpu_ricade_sulla_cpu_con_avviso(self) -> None:
        with mock.patch("onnxruntime.get_available_providers", return_value=["CPUExecutionProvider"]), \
                self.assertLogs("motore_lstm", "WARNING") as log:
            modello, info = ml.crea_modello_gesti("onnx-gpu", self.h5, self.onnx)
        self.assertTrue(any("GPU chiesta" in riga for riga in log.output))
        self.assertEqual((info["motore_chiesto"], info["motore_effettivo"], info["ricaduta"]),
                         ("onnx-gpu", "onnx-cpu", "GPU non disponibile: CPU"))
        np.testing.assert_allclose(modello.predici(self.finestra), self._attese(), atol=1e-5)

    def test_ricadute_vietate_nei_benchmark(self) -> None:
        with mock.patch("onnxruntime.get_available_providers", return_value=["CPUExecutionProvider"]), \
                self.assertLogs("motore_lstm", "WARNING"), self.assertRaises(ml.ErroreMotoreLstm):
            ml.crea_modello_gesti("onnx-gpu", self.h5, self.onnx, consenti_ricadute=False)

    def test_onnx_rovinato_viene_riconvertito(self) -> None:
        self.onnx.write_bytes(b"non sono un modello onnx")
        with self.assertLogs("motore_lstm", "WARNING") as log:
            modello, _ = ml.crea_modello_gesti("onnx-cpu", self.h5, self.onnx)
        self.assertTrue(any("non si apre" in riga for riga in log.output))
        np.testing.assert_allclose(modello.predici(self.finestra), self._attese(), atol=1e-5)

    def test_onnx_con_un_altra_forma_viene_riconvertito(self) -> None:
        converti(scrivi_h5_finto(self.cartella / "piccolo.h5"), self.onnx)     # ingresso (6, 5), non (60, 63)
        with self.assertLogs("motore_lstm", "WARNING"):
            modello, _ = ml.crea_modello_gesti("onnx-cpu", self.h5, self.onnx)
        np.testing.assert_allclose(modello.predici(self.finestra), self._attese(), atol=1e-5)

    def test_onnx_di_un_altro_h5_viene_riconvertito(self) -> None:
        altro = scrivi_h5_finto(self.cartella / "altro.h5", unita=(8, 8), lunghezza=60, dim=63)
        converti(altro, self.onnx)                                 # .onnx nato da un altro .h5
        with self.assertLogs("motore_lstm", "WARNING") as log:
            modello, _ = ml.crea_modello_gesti("onnx-cpu", self.h5, self.onnx)
        self.assertTrue(any("riconverto" in riga for riga in log.output))
        self.assertEqual(impronta_onnx(self.onnx), impronta_file(self.h5))
        np.testing.assert_allclose(modello.predici(self.finestra), self._attese(), atol=1e-5)

    def test_controllo_d_avvio_ferma_una_rete_sbagliata(self) -> None:
        converti(self.h5, self.onnx)                     # file già pronto: se il controllo fallisce, riconverte una volta
        with mock.patch("motore_lstm.predici_numpy", return_value=np.full((2, 7), 1 / 7)), \
                mock.patch("motore_lstm.converti", wraps=converti) as conversioni, \
                self.assertLogs("motore_lstm", "WARNING"), self.assertRaises(ml.ErroreMotoreLstm):
            ml.crea_modello_gesti("onnx-cpu", self.h5, self.onnx)
        self.assertEqual(conversioni.call_count, 1)

    def test_due_thread(self) -> None:
        modello, info = ml.crea_modello_gesti("onnx-cpu", self.h5, self.onnx, thread_cpu=2)
        self.assertEqual(info["thread_cpu"], 2)
        np.testing.assert_allclose(modello.predici(self.finestra), self._attese(), atol=1e-5)

    @unittest.skipUnless("CUDAExecutionProvider" in _provider_disponibili(), "serve onnxruntime-gpu (CUDA)")
    def test_cuda_lstm_resta_sulla_cpu_ma_il_risultato_e_giusto(self) -> None:
        with self.assertLogs("motore_lstm", "WARNING") as log:
            modello, info = ml.crea_modello_gesti("onnx-gpu", self.h5, self.onnx)
        self.assertEqual((info["provider"][0], info["motore_effettivo"], info["dispositivo_lstm"]),
                         ("CUDAExecutionProvider", "onnx-gpu", "cpu"))
        self.assertTrue(any("restano sulla CPU" in riga for riga in log.output))
        self.assertIn("lstm_9", info["nodi_per_provider"]["CPUExecutionProvider"])
        np.testing.assert_allclose(modello.predici(self.finestra), self._attese(), atol=1e-5)



@unittest.skipUnless("DmlExecutionProvider" in _provider_disponibili() and importlib.util.find_spec("h5py")
                     and ONNX_PREDEFINITO.is_file(), "serve onnxruntime-directml (venv .venv_dml) e il .onnx già convertito")
class TestDirectML(unittest.TestCase):
    """Nel venv DirectML non c'è il pacchetto onnx: si usa il .onnx già convertito (copiato)."""

    def test_directml_tutta_sulla_gpu(self) -> None:
        with tempfile.TemporaryDirectory() as cartella:
            h5 = Path(shutil.copy(H5_PREDEFINITO, Path(cartella) / "lstm.h5"))
            onnx_file = Path(shutil.copy(ONNX_PREDEFINITO, Path(cartella) / "lstm.onnx"))
            finestra = np.random.default_rng(3).uniform(0, 1, (1, 60, 63)).astype(np.float32)
            modello, info = ml.crea_modello_gesti("onnx-gpu", h5, onnx_file)
            self.assertEqual((info["provider"][0], info["dispositivo_lstm"]), ("DmlExecutionProvider", "gpu"))
            attese = predici_numpy(leggi_modello_h5(h5), finestra)[0]
            np.testing.assert_allclose(modello.predici(finestra), attese, atol=1e-4)
            del modello


if __name__ == "__main__":
    unittest.main()
