"""L'elenco automatico ha le stesse prove, nello stesso ordine e con la stessa rete, della guida a mano."""
import csv
import re
import sys
import unittest
from pathlib import Path

CARTELLA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CARTELLA))

import genera_elenco  # noqa: E402

GUIDA = CARTELLA.parent / "plan" / "guida_punto3_passo_passo.md"


class TestElenco(unittest.TestCase):
    def setUp(self):
        self.righe = genera_elenco.righe()

    def test_settantadue_prove_numerate(self):
        self.assertEqual(len(self.righe), 72)
        self.assertEqual([int(r["numero"]) for r in self.righe], list(range(1, 73)))
        self.assertEqual(len({r["nome"] for r in self.righe}), 72)
        self.assertEqual(len({r["blocco"] for r in self.righe}), 19)

    def test_stessi_nomi_e_ordine_della_guida(self):
        guida = GUIDA.read_text(encoding="utf-8")
        nomi = re.findall(r"`Prova(?:Tcp|Srt) ([a-z0-9_.-]+)`", guida)
        self.assertEqual(nomi, [r["nome"] for r in self.righe])

    def test_stessa_rete_della_guida_per_ogni_blocco(self):
        guida = GUIDA.read_text(encoding="utf-8")
        blocchi = re.split(r"^### Blocco \d+ di 19", guida, flags=re.M)[1:]
        reti = []
        for testo in blocchi:
            comando = re.search(r"\*\*GW\*\* → `bash (02G-netem-plp\.sh ([^`]+)|gw_netem\.sh togli-netem)`", testo)
            reti.append(comando.group(2) or "togli")
        per_blocco = {}
        for r in self.righe:
            per_blocco.setdefault(int(r["blocco"]), r["rete"])
        self.assertEqual(reti, [per_blocco[i] for i in range(1, 20)])

    def test_tcp_e_srt_alternati_e_soglie(self):
        self.assertEqual([r["tipo"] for r in self.righe[:4]], ["TCP", "SRT", "TCP", "SRT"])
        for r in self.righe:
            if r["tipo"] == "SRT" or r["profilo"] in {"01", "02", "03", "04", "05", "06", "07", "08"}:
                self.assertEqual(r["soglia_frame"], "2650", r["nome"])
            else:
                self.assertEqual(r["soglia_frame"], "0", r["nome"])
            if r["rete"] != "togli":
                ritardo = float(r["rete"].split()[0].rstrip("ms"))
                jitter = float(r["rete"].split()[1].rstrip("ms")) if len(r["rete"].split()) > 1 else 0.0
                self.assertLessEqual(float(r["rtt_min_ms"]), 2 * (ritardo - jitter), r["nome"])

    def test_file_su_disco_aggiornato(self):
        with (CARTELLA / "prove_punto3.csv").open(encoding="utf-8-sig", newline="") as file:
            self.assertEqual(list(csv.DictReader(file)), self.righe)


if __name__ == "__main__":
    unittest.main()
