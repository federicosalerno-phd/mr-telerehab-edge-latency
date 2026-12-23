"""Controlli di scena_mano.py: specchiatura, assi e rotazioni delle ossa."""

from __future__ import annotations

import unittest

import numpy as np

from scena_mano import (
    DA_CAMERA_A_CORPO, NOMI_OSSA, OSSA_DITA, calcola_ossa, calcola_scena, from_to_rotation,
    in_coordinate_unity, look_rotation, quaternione_da_matrice, ruota_vettore,
)


def mano_sintetica() -> np.ndarray:
    """21 punti di una mano aperta, dita verso l'alto (assi camera, metri)."""
    punti = np.zeros((21, 3))
    for base, x in {5: -0.02, 9: 0.0, 13: 0.02, 17: 0.04}.items():
        for k in range(4):
            punti[base + k] = [x, -0.08 - 0.025 * k, 0.005 * k]
    punti[1:5] = [[-0.03, -0.02, 0.0], [-0.045, -0.04, 0.0], [-0.055, -0.06, 0.0], [-0.06, -0.08, 0.0]]
    return punti


class TestQuaternioni(unittest.TestCase):
    def test_look_rotation_identita(self) -> None:
        np.testing.assert_allclose(look_rotation([0, 0, 1], [0, 1, 0]), [0, 0, 0, 1], atol=1e-12)

    def test_look_rotation_come_unity(self) -> None:
        # In Unity: Quaternion.LookRotation(Vector3.right) == Quaternion.Euler(0, 90, 0)
        atteso = [0.0, np.sqrt(0.5), 0.0, np.sqrt(0.5)]
        np.testing.assert_allclose(look_rotation([1, 0, 0], [0, 1, 0]), atteso, atol=1e-12)

    def test_from_to_rotation_porta_a_in_b(self) -> None:
        generatore = np.random.default_rng(0)
        for _ in range(200):
            a, b = generatore.normal(size=3), generatore.normal(size=3)
            q = from_to_rotation(a, b)
            np.testing.assert_allclose(ruota_vettore(q, a / np.linalg.norm(a)),
                                       b / np.linalg.norm(b), atol=1e-9)

    def test_from_to_rotation_vettori_opposti(self) -> None:
        q = from_to_rotation([0, 1, 0], [0, -1, 0])
        np.testing.assert_allclose(ruota_vettore(q, [0, 1, 0]), [0, -1, 0], atol=1e-9)

    def test_matrice_quaternione_andata_e_ritorno(self) -> None:
        generatore = np.random.default_rng(1)
        for _ in range(200):
            matrice, _ = np.linalg.qr(generatore.normal(size=(3, 3)))
            if np.linalg.det(matrice) < 0:
                matrice[:, 0] = -matrice[:, 0]
            q = quaternione_da_matrice(matrice)
            self.assertAlmostEqual(float(np.linalg.norm(q)), 1.0, places=12)
            self.assertGreaterEqual(q[3], 0.0)
            for colonna in range(3):
                np.testing.assert_allclose(ruota_vettore(q, np.eye(3)[colonna]), matrice[:, colonna], atol=1e-9)


class TestScena(unittest.TestCase):
    def test_preset_sono_rotazioni(self) -> None:
        for nome, matrice in DA_CAMERA_A_CORPO.items():
            with self.subTest(nome):
                np.testing.assert_allclose(matrice @ matrice.T, np.eye(3), atol=1e-12)
                self.assertAlmostEqual(float(np.linalg.det(matrice)), 1.0)

    def test_specchiatura_inverte_solo_x(self) -> None:
        mano = mano_sintetica()
        specchiata = in_coordinate_unity(mano, "frontale", specchia=True)
        normale = in_coordinate_unity(mano, "frontale", specchia=False)
        np.testing.assert_allclose(specchiata[:, 0], -normale[:, 0])
        np.testing.assert_allclose(specchiata[:, 1:], normale[:, 1:])

    def test_frontale_dita_verso_l_alto(self) -> None:
        punti = in_coordinate_unity(mano_sintetica(), "frontale")
        self.assertGreater(punti[12, 1], punti[0, 1])  # punta del medio più in alto del polso

    def test_ossa_forma_e_quaternioni_unitari(self) -> None:
        ossa = calcola_scena(mano_sintetica(), "frontale")
        self.assertEqual(ossa.shape, (len(NOMI_OSSA), 7))
        self.assertEqual(ossa.dtype, np.float32)
        np.testing.assert_allclose(np.linalg.norm(ossa[:, 3:], axis=1), 1.0, atol=1e-6)
        self.assertTrue(np.all(ossa[:, 6] >= 0.0))

    def test_asse_y_lungo_l_osso_e_posizione_al_centro(self) -> None:
        punti = in_coordinate_unity(mano_sintetica(), "frontale")
        ossa = calcola_ossa(punti)
        for indice, (nome, inizio, fine) in enumerate(OSSA_DITA, start=1):
            with self.subTest(nome):
                direzione = (punti[fine] - punti[inizio]) / np.linalg.norm(punti[fine] - punti[inizio])
                np.testing.assert_allclose(ruota_vettore(ossa[indice, 3:], [0, 1, 0]), direzione, atol=1e-5)
                np.testing.assert_allclose(ossa[indice, :3], (punti[inizio] + punti[fine]) / 2, atol=1e-6)

    def test_asse_z_perpendicolare_all_osso(self) -> None:
        ossa = calcola_ossa(in_coordinate_unity(mano_sintetica(), "dall_alto"))
        for indice in range(len(NOMI_OSSA)):
            asse_y = ruota_vettore(ossa[indice, 3:], [0, 1, 0])
            asse_z = ruota_vettore(ossa[indice, 3:], [0, 0, 1])
            self.assertAlmostEqual(float(np.dot(asse_y, asse_z)), 0.0, places=5)

    def test_inverti_normale_gira_l_asse_z(self) -> None:
        punti = in_coordinate_unity(mano_sintetica(), "frontale")
        normale, invertita = calcola_ossa(punti), calcola_ossa(punti, inverti_normale=True)
        z_normale = ruota_vettore(normale[4, 3:], [0, 0, 1])
        z_invertita = ruota_vettore(invertita[4, 3:], [0, 0, 1])
        np.testing.assert_allclose(z_normale, -z_invertita, atol=1e-5)

    def test_mano_degenere_non_si_rompe(self) -> None:
        ossa = calcola_ossa(np.zeros((21, 3)))
        np.testing.assert_allclose(ossa[:, 3:], np.tile([0, 0, 0, 1], (len(NOMI_OSSA), 1)))

    def test_mano_piatta_assi_z_sulla_normale(self) -> None:
        # con la mano aperta, dita e pollice devono avere l'asse Z sulla normale del palmo
        punti = in_coordinate_unity(mano_sintetica(), "frontale")
        normale = np.cross(punti[5] - punti[0], punti[17] - punti[0])
        normale /= np.linalg.norm(normale)
        for indice, osso in enumerate(calcola_ossa(punti)):
            with self.subTest(NOMI_OSSA[indice]):
                self.assertGreater(float(np.dot(ruota_vettore(osso[3:], [0, 0, 1]), normale)), 0.9)

    def test_dito_piegato_non_si_capovolge(self) -> None:
        # Indice che si piega verso il palmo fino a 170°: l'asse Z della falange deve
        # seguire la flessione (prima si capovolgeva oltre ~87°, es. nel pugno)
        for gradi in (0, 30, 60, 87, 90, 120, 150, 170):
            with self.subTest(gradi=gradi):
                angolo = np.radians(gradi)
                punti = np.zeros((21, 3))
                for base, x in {5: -0.02, 9: 0.0, 13: 0.02, 17: 0.04}.items():
                    punti[base] = [x, 0.08, 0.0]
                    punti[base + 1:base + 4] = punti[base] + np.outer([1, 2, 3], [0, 0.025, 0])
                punti[1:5] = [[-0.03, 0.02, 0], [-0.045, 0.04, 0], [-0.055, 0.06, 0], [-0.06, 0.08, 0]]
                piegato = np.array([0.0, np.cos(angolo), -np.sin(angolo)])   # verso il palmo (-z)
                punti[6] = punti[5] + [0, 0.03, 0]
                punti[7] = punti[6] + 0.025 * piegato
                punti[8] = punti[7] + 0.02 * piegato
                ossa = calcola_ossa(punti)
                asse_z = ruota_vettore(ossa[NOMI_OSSA.index("indice_intermedia"), 3:], [0, 0, 1])
                normale_trascinata = np.array([0.0, -np.sin(angolo), -np.cos(angolo)])
                self.assertGreater(float(np.dot(asse_z, normale_trascinata)), 0.9)


if __name__ == "__main__":
    unittest.main()
