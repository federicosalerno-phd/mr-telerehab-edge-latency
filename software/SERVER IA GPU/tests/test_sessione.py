"""sessione.StatoSessione: quali frame entrano nella finestra, quando gira la LSTM, avviso sul ritmo.

Senza MediaPipe né LSTM: si controlla solo la decisione presa per ogni frame.
"""

from __future__ import annotations

import unittest

import numpy as np

from config import ConfigServer
from sessione import StatoSessione
from valutazione_gesto import DIM_PUNTI, LUNGHEZZA_FINESTRA

_PUNTI = np.zeros(DIM_PUNTI, dtype=np.float32)
_PERIODO_60_FPS_NS = 16_666_667
_PERIODO_30_FPS_NS = 33_333_333


class _LstmOccupata:
    """Al posto del compito asyncio della LSTM: sempre in corso."""

    def done(self) -> bool:
        return False


def _stato(**valori: int) -> StatoSessione:
    return StatoSessione(ConfigServer(**valori), 0)


def _avvii(stato: StatoSessione, frame_id: range) -> list[int]:
    """I frame_id su cui la LSTM partirebbe (la LSTM finisce sempre prima del frame dopo)."""
    return [indice for indice in frame_id if stato.aggiorna_finestra(indice, _PUNTI)]


class TestRitmoLstm(unittest.TestCase):
    def test_predefinito_come_prima(self) -> None:
        """K = M = 1: ogni frame entra e, a finestra piena, la LSTM parte a ogni frame."""
        stato = _stato()
        self.assertEqual(_avvii(stato, range(100)), list(range(LUNGHEZZA_FINESTRA - 1, 100)))
        self.assertEqual((stato.finestra_aggiornamenti, stato.lstm_fuori_turno, stato.lstm_saltate), (100, 0, 0))

    def test_predefinito_lstm_occupata_si_salta(self) -> None:
        stato = _stato()
        _avvii(stato, range(LUNGHEZZA_FINESTRA))
        stato.lstm_in_corso = _LstmOccupata()            # type: ignore[assignment]
        self.assertEqual(_avvii(stato, range(LUNGHEZZA_FINESTRA, LUNGHEZZA_FINESTRA + 5)), [])
        self.assertEqual(stato.lstm_saltate, 5)

    def test_passo_finestra_2_un_frame_su_due(self) -> None:
        """Camera a 60 fps, K = 2: entrano solo i frame pari, la finestra è piena dopo 120 frame (2 s)."""
        stato = _stato(passo_finestra=2)
        avvii = _avvii(stato, range(130))
        self.assertEqual(avvii, list(range(2 * (LUNGHEZZA_FINESTRA - 1), 130, 2)))      # 118, 120, ... 128
        self.assertEqual(stato.finestra_aggiornamenti, 65)
        batch = stato.finestra.come_batch()
        self.assertEqual(batch.shape, (1, LUNGHEZZA_FINESTRA, DIM_PUNTI))

    def test_nella_finestra_solo_i_frame_giusti(self) -> None:
        stato = StatoSessione(ConfigServer(passo_finestra=2), 0)
        for indice in range(2 * LUNGHEZZA_FINESTRA):
            stato.aggiorna_finestra(indice, np.full(DIM_PUNTI, indice, dtype=np.float32))
        self.assertEqual(stato.finestra.come_batch()[0, :, 0].tolist(), list(range(0, 2 * LUNGHEZZA_FINESTRA, 2)))

    def test_passo_lstm_3(self) -> None:
        stato = _stato(passo_lstm=3)
        avvii = _avvii(stato, range(LUNGHEZZA_FINESTRA + 9))
        primo = LUNGHEZZA_FINESTRA - 1                          # la finestra si riempie qui
        self.assertEqual(avvii, [primo, primo + 3, primo + 6, primo + 9])
        self.assertEqual(stato.lstm_fuori_turno, 6)
        self.assertEqual(stato.lstm_saltate, 0)

    def test_passo_finestra_e_lstm_insieme(self) -> None:
        """60 fps, K = 2, M = 2: un GIUDIZIO ogni 4 frame, cioè 15 al secondo."""
        stato = _stato(passo_finestra=2, passo_lstm=2)
        avvii = _avvii(stato, range(240))
        self.assertEqual(avvii[:3], [118, 122, 126])
        self.assertEqual(set(b - a for a, b in zip(avvii, avvii[1:])), {4})

    def test_turno_con_lstm_occupata_si_salta_e_non_si_recupera(self) -> None:
        stato = _stato(passo_lstm=2)
        _avvii(stato, range(LUNGHEZZA_FINESTRA))                 # primo giro al frame 59
        stato.lstm_in_corso = _LstmOccupata()                    # type: ignore[assignment]
        self.assertEqual(_avvii(stato, range(60, 62)), [])       # 60 fuori turno, 61 in turno ma occupata
        stato.lstm_in_corso = None
        self.assertEqual(_avvii(stato, range(62, 64)), [63])     # si riprende al turno dopo
        self.assertEqual((stato.lstm_saltate, stato.lstm_fuori_turno), (1, 2))

    def test_conferme_adattate_al_passo(self) -> None:
        self.assertEqual(_stato(conferme_giudizio=3).conferme, 3)
        self.assertEqual(_stato(conferme_giudizio=3, passo_lstm=2).conferme, 2)
        self.assertEqual(_stato(conferme_giudizio=1, passo_lstm=4).conferme, 1)

    def test_riepilogo_con_i_passi(self) -> None:
        stato = _stato(passo_finestra=2, passo_lstm=3)
        for indice in range(4):
            stato.nuovo_frame(indice * _PERIODO_60_FPS_NS)
        riepilogo = stato.riepilogo(0)
        self.assertEqual((riepilogo["passo_finestra"], riepilogo["passo_lstm"]), (2, 3))
        self.assertAlmostEqual(riepilogo["ritmo_finestra_hz"], 30.0, places=1)
        self.assertIn("lstm_fuori_turno", riepilogo)
        self.assertIn("conferme_effettive", riepilogo)

    def test_ritmo_vero_della_finestra(self) -> None:
        """Con frame persi proprio tra quelli pari, il ritmo della finestra si misura sui frame entrati."""
        stato = _stato(passo_finestra=2)
        for indice in range(120):
            if indice % 8 == 4:                                    # persi per strada (tutti pari)
                continue
            stato.nuovo_frame(indice * _PERIODO_60_FPS_NS)
            stato.aggiorna_finestra(indice, _PUNTI, indice * _PERIODO_60_FPS_NS)
        ritmo = stato.ritmo_finestra()
        assert ritmo is not None
        self.assertAlmostEqual(ritmo, 44 / (118 * _PERIODO_60_FPS_NS / 1e9), places=3)     # 45 frame entrati
        self.assertLess(ritmo, (stato.fps_ingresso() or 0.0) / 2)                          # la stima sbaglierebbe


class TestAvvisoRitmo(unittest.TestCase):
    def _arrivi(self, stato: StatoSessione, periodo_ns: int) -> None:
        for indice in range(90):
            stato.nuovo_frame(indice * periodo_ns)

    def test_60_fps_con_passo_2_nessun_avviso(self) -> None:
        with self.assertNoLogs("server_ia", "WARNING"):
            self._arrivi(_stato(passo_finestra=2), _PERIODO_60_FPS_NS)

    def test_30_fps_predefinito_nessun_avviso(self) -> None:
        with self.assertNoLogs("server_ia", "WARNING"):
            self._arrivi(_stato(), _PERIODO_30_FPS_NS)

    def test_60_fps_senza_passo_avvisa_e_suggerisce(self) -> None:
        with self.assertLogs("server_ia", "WARNING") as registro:
            self._arrivi(_stato(), _PERIODO_60_FPS_NS)
        testo = "\n".join(registro.output)
        self.assertIn("addestrata a 30", testo)
        self.assertIn("--passo-finestra 2", testo)

    def test_30_fps_con_passo_2_avvisa(self) -> None:
        with self.assertLogs("server_ia", "WARNING") as registro:
            self._arrivi(_stato(passo_finestra=2), _PERIODO_30_FPS_NS)
        self.assertIn("15.0 Hz", "\n".join(registro.output))


if __name__ == "__main__":
    unittest.main()
