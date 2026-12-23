"""tflite_a_onnx.py (prototipo): le reti di MediaPipe in ONNX danno le stesse uscite dell'interprete TFLite."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np

import tflite_a_onnx as t2o

_PRONTO = (t2o.SCHEMA_PREDEFINITO.is_file()
           and all(importlib.util.find_spec(p) for p in ("onnx", "onnxruntime", "flatbuffers")))
_RIFERIMENTO = t2o.CARTELLA_BASE / "modelli" / "riferimento_mediapipe.npz"


class TestBordi(unittest.TestCase):
    def test_padding_same_di_tensorflow(self) -> None:
        self.assertEqual(t2o._bordi_same(192, 3, 1), (1, 1))
        self.assertEqual(t2o._bordi_same(192, 3, 2), (0, 1))      # passo 2: il bordo in più va in fondo
        self.assertEqual(t2o._bordi_same(224, 5, 2), (1, 2))
        self.assertEqual(t2o._bordi_same(12, 2, 2), (0, 0))       # max pool 2x2 su misura pari
        self.assertEqual(t2o._bordi_same(7, 1, 1), (0, 0))


@unittest.skipUnless(_PRONTO, "servono lo schema TFLite (venv rete6g), onnx, onnxruntime e flatbuffers")
class TestConversione(unittest.TestCase):
    def test_converte_e_uguale_a_tflite(self) -> None:
        import onnxruntime as ort

        with tempfile.TemporaryDirectory() as cartella:
            scritti = t2o.converti_task(t2o.CARTELLA_BASE / "modelli" / "hand_landmarker.task",
                                        t2o.SCHEMA_PREDEFINITO, Path(cartella))
            self.assertEqual(sorted(p.name for p in scritti.values()), ["mano_punti.onnx", "mano_rilevatore.onnx"])
            if not _RIFERIMENTO.is_file():
                self.skipTest("manca riferimento_mediapipe.npz (prova_mediapipe_onnx.py riferimento)")
            dati = np.load(_RIFERIMENTO)
            for chiave, nome in (("rilevatore", "mano_rilevatore.onnx"), ("punti", "mano_punti.onnx")):
                sessione = ort.InferenceSession(str(Path(cartella) / nome), providers=["CPUExecutionProvider"])
                ingressi = dati[f"{chiave}_ingressi"]
                uscite = [sessione.run(None, {sessione.get_inputs()[0].name: ingressi[i:i + 1]})
                          for i in range(len(ingressi))]
                for j, chiave_attesa in enumerate(sorted(k for k in dati.files if k.startswith(f"{chiave}_uscita"))):
                    with self.subTest(rete=chiave, uscita=j):
                        # uscite in pixel (fino a ~200): 1e-3 px è molto meno di quanto conta
                        np.testing.assert_allclose(np.concatenate([u[j] for u in uscite]), dati[chiave_attesa],
                                                   atol=1e-3)


if __name__ == "__main__":
    unittest.main()
