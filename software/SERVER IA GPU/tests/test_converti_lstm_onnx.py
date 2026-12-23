"""converti_lstm_onnx.py: dalla LSTM di Keras (.h5) a ONNX, con il calcolo in numpy come arbitro."""

from __future__ import annotations

import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

import converti_lstm_onnx as clo
from lstm_finta import scrivi_h5_finto

_CI_SONO = all(importlib.util.find_spec(p) for p in ("h5py", "onnx", "onnxruntime"))
_RIFERIMENTO = clo.CARTELLA_BASE / "modelli" / "riferimento_keras.npz"


def _ort_cpu(percorso: Path, finestre: np.ndarray) -> np.ndarray:
    import onnxruntime as ort

    sessione = ort.InferenceSession(str(percorso), providers=["CPUExecutionProvider"])
    return sessione.run(None, {clo.NOME_INGRESSO: finestre.astype(np.float32)})[0]


class TestPorte(unittest.TestCase):
    def test_keras_ifco_diventa_onnx_iofc(self) -> None:
        # due unità: Keras i=[0,1] f=[2,3] c=[4,5] o=[6,7]  →  ONNX i, o, f, c
        riordinato = clo._porte_keras_a_onnx(np.arange(8).reshape(1, 8))
        np.testing.assert_array_equal(riordinato, [[0, 1, 6, 7, 2, 3, 4, 5]])


@unittest.skipUnless(_CI_SONO, "servono h5py, onnx e onnxruntime (venv GPU)")
class TestConversione(unittest.TestCase):
    def setUp(self) -> None:
        self._cartella = tempfile.TemporaryDirectory()
        self.cartella = Path(self._cartella.name)

    def tearDown(self) -> None:
        self._cartella.cleanup()

    def test_modello_vero_letto(self) -> None:
        struttura = clo.leggi_modello_h5(clo.H5_PREDEFINITO)
        self.assertEqual([s.unita for s in struttura.lstm], [64, 128, 256, 256, 128])
        self.assertEqual([d.kernel.shape[1] for d in struttura.densi], [128, 64, 32, 7])   # i Dropout sono saltati
        self.assertEqual((struttura.lunghezza, struttura.dim_ingresso), (60, 63))
        self.assertTrue(all(s.attivazione == "relu" and s.attivazione_ricorrente == "sigmoid" for s in struttura.lstm))
        self.assertEqual(len(struttura.impronta_h5), 64)

    def test_modello_finto_onnx_uguale_a_numpy(self) -> None:
        h5 = scrivi_h5_finto(self.cartella / "finto.h5")
        onnx_file = self.cartella / "finto.onnx"
        struttura = clo.converti(h5, onnx_file)
        finestre = np.random.default_rng(1).uniform(0, 1, (9, 6, 5)).astype(np.float32)
        uscita = _ort_cpu(onnx_file, finestre)
        self.assertEqual(uscita.shape, (9, 7))
        np.testing.assert_allclose(uscita.sum(axis=1), 1.0, atol=1e-5)
        np.testing.assert_allclose(uscita, clo.predici_numpy(struttura, finestre), atol=1e-5)

    def test_modello_vero_onnx_uguale_a_numpy(self) -> None:
        onnx_file = self.cartella / "vero.onnx"
        struttura = clo.converti(clo.H5_PREDEFINITO, onnx_file)
        finestre = np.random.default_rng(2).uniform(0, 1, (4, 60, 63)).astype(np.float32)
        np.testing.assert_allclose(_ort_cpu(onnx_file, finestre), clo.predici_numpy(struttura, finestre), atol=1e-5)

    @unittest.skipUnless(_RIFERIMENTO.is_file(), "manca modelli/riferimento_keras.npz (controllo_lstm.py riferimento)")
    def test_uguale_a_keras(self) -> None:
        onnx_file = self.cartella / "vero.onnx"
        clo.converti(clo.H5_PREDEFINITO, onnx_file)
        dati = np.load(_RIFERIMENTO)
        uscita = _ort_cpu(onnx_file, dati["finestre"])
        np.testing.assert_allclose(uscita, dati["probabilita_keras"], atol=1e-4)
        np.testing.assert_array_equal(uscita.argmax(axis=1), dati["probabilita_keras"].argmax(axis=1))

    def test_impronta_e_aggiornamento(self) -> None:
        h5 = scrivi_h5_finto(self.cartella / "a.h5", seme=1)
        onnx_file = self.cartella / "a.onnx"
        self.assertFalse(clo.onnx_aggiornato(h5, onnx_file))           # non esiste ancora
        clo.converti(h5, onnx_file)
        self.assertTrue(clo.onnx_aggiornato(h5, onnx_file))
        self.assertEqual(clo.impronta_onnx(onnx_file), clo.impronta_file(h5))
        scrivi_h5_finto(h5, seme=2)                                   # stesso nome, pesi diversi
        self.assertFalse(clo.onnx_aggiornato(h5, onnx_file))

    def test_strutture_non_previste_rifiutate(self) -> None:
        casi = {
            "gru": {"strato_extra": {"class_name": "GRU", "config": {"name": "gru"}}},
            "al_contrario": {"modifica": {"go_backwards": True}},
            "attivazione": {"modifica": {"activation": "elu"}},
            "sequenza_finale": {"unita": (4,), "modifica": {"return_sequences": True}},
        }
        for nome, opzioni in casi.items():
            with self.subTest(caso=nome), self.assertRaises(ValueError):
                clo.leggi_modello_h5(scrivi_h5_finto(self.cartella / f"{nome}.h5", **opzioni))

    def test_file_mancante(self) -> None:
        with self.assertRaises(FileNotFoundError):
            clo.leggi_modello_h5(self.cartella / "non_esiste.h5")

    def test_conversione_non_lascia_file_temporanei(self) -> None:
        h5 = shutil.copy(clo.H5_PREDEFINITO, self.cartella / "m.h5")
        clo.converti(Path(h5), self.cartella / "m.onnx")
        self.assertEqual(sorted(p.name for p in self.cartella.iterdir()), ["m.h5", "m.onnx"])


if __name__ == "__main__":
    unittest.main()
