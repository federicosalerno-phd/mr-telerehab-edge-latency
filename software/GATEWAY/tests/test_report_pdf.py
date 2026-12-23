"""Controlli di report_pdf.py: lettura del Markdown, testi del PDF, lancio con un altro Python."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from report_pdf import (
    PYTHON_PDF, Blocco, blocchi, crea_pdf, crea_pdf_esterno, inline, ordina_scenari, senza_sezione, testi_del_report,
)

_REPORTLAB = importlib.util.find_spec("reportlab") is not None
_MD = """# Titolo che sparisce
## 1. Sezione

Un paragrafo
su due righe.

| A | B \\| C |
|---|---|
| 1 | **2** |

![Didascalia del grafico](grafico.png)

- prima voce
  che continua
  - sotto-voce
- seconda voce

1. numero uno
2. numero due

```
FRAME ──► GW
```
### Sotto-sezione
"""


class TestMarkdown(unittest.TestCase):
    def test_blocchi(self) -> None:
        risultato = blocchi(_MD)
        self.assertEqual([b.tipo for b in risultato], ["titolo", "titolo", "paragrafo", "tabella", "immagine",
                                                        "elenco", "elenco", "codice", "titolo"])
        self.assertEqual((risultato[1].testo, risultato[1].livello), ("1. Sezione", 2))
        self.assertEqual(risultato[2].testo, "Un paragrafo su due righe.")
        self.assertEqual(risultato[3].righe, (("A", "B | C"), ("1", "**2**")))
        self.assertEqual(risultato[4], Blocco("immagine", "grafico.png", righe=(("Didascalia del grafico",),)))
        self.assertEqual(risultato[5].righe, (("prima voce che continua", "sotto-voce"), ("seconda voce",)))
        self.assertTrue(risultato[6].numerato and not risultato[5].numerato)
        self.assertEqual(risultato[7].testo, "FRAME ──► GW")

    def test_inline(self) -> None:
        self.assertEqual(inline("**forte** e `report_netem.json` e _corsivo_"),
                         '<b>forte</b> e <font name="Mono">report_netem.json</font> e <i>corsivo</i>')
        self.assertEqual(inline("a < b & [testo](file.md) grafico_barre_tempi.png"),
                         "a &lt; b &amp; testo grafico_barre_tempi.png")

    def test_grassetto_con_codice_e_formule_rientrate(self) -> None:
        self.assertEqual(inline("- **`delay 50ms`:** ogni pacchetto, `a_b_c` e **forte**"),
                         '- <b><font name="Mono">delay 50ms</font>:</b> ogni pacchetto, <font name="Mono">a_b_c</font> e '
                         '<b>forte</b>')
        self.assertEqual(inline("2σ/√π ≈ 1,13 × 5 ± 0,2 → −3"), "2σ/√π ≈ 1,13 × 5 ± 0,2 → −3")
        [formula] = blocchi("    J(i) = J(i−1) + ( |D(i)| − J(i−1) ) / 16\n")
        self.assertEqual((formula.tipo, formula.livello), ("paragrafo", 4))
        self.assertIn("|D(i)|", formula.testo)

    def test_elenco_rientrato_stesso_livello(self) -> None:
        # due voci rientrate dello stesso livello restano sorelle, non una sotto l'altra
        [elenco] = blocchi("  - **IPDV medio**: la media di |D|.\n  - **Jitter RFC 3550**: media mobile, aggiornata a\n"
                           "    ogni pacchetto\n")
        self.assertEqual(elenco.righe, (("**IPDV medio**: la media di |D|.",),
                                        ("**Jitter RFC 3550**: media mobile, aggiornata a ogni pacchetto",)))

    def test_sezioni_e_ordine(self) -> None:
        testo = "# T\n\n## 9. Note\n\nx\n\n## 10. File\n\n- a\n- b\n"
        self.assertEqual(senza_sezione(testo, "10. File"), "# T\n\n## 9. Note\n\nx\n\n")
        tabella = "intro\n## Scenario `normale`\n\nA\n## Scenario `perdita1`\n\nB\n## Scenario `ritardo10`\n\nC\n"
        ordinata = ordina_scenari(tabella, ["normale", "ritardo10", "perdita1"])
        self.assertLess(ordinata.index("ritardo10"), ordinata.index("perdita1"))
        self.assertTrue(ordinata.startswith("intro"))


class TestTesti(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name)
        giornata = self.base / "giornata_20261104_190000"
        giornata.mkdir()
        (giornata / "tabella_risultati.md").write_text(
            "# Tabella\n\nintro\n## Scenario `b`\n\nB\n## Scenario `a`\n\nA\n", encoding="utf-8")
        (self.base / "report_netem.md").write_text("# Report\n\n## 1. Uno\n\ntesto\n\n## 10. File\n\n- x\n",
                                                   encoding="utf-8")
        (self.base / "report_netem.json").write_text(json.dumps(
            {"data": "20261104", "cartelle": {"giornata": giornata.name}, "scenari": [{"nome": "a"}, {"nome": "b"}]}),
            encoding="utf-8")

    def test_testi_del_report(self) -> None:
        testi = testi_del_report(self.base)
        self.assertEqual(testi["data"], "20261104")
        self.assertNotIn("10. File", testi["report"])
        self.assertNotIn("# Report", testi["report"])
        self.assertLess(testi["tabella"].index("`a`"), testi["tabella"].index("`b`"))
        self.assertIsNone(testi["sintesi"])
        (self.base / "sintesi.md").write_text("# Sintesi\n\nTutto bene.\n", encoding="utf-8")
        self.assertEqual(testi_del_report(self.base)["sintesi"], "\nTutto bene.\n")
        self.assertIsNone(testi["latenza"])
        self.assertEqual(testi["appendici"], [])
        for nome, testo in (("appendice_b.md", "# B\n"), ("appendice_a.md", "# A\n"), ("altro.md", "# no\n")):
            (self.base / nome).write_text(testo, encoding="utf-8")
        self.assertEqual(testi_del_report(self.base)["appendici"], ["# A\n", "# B\n"])     # in ordine di nome

    def test_titolo_dal_json(self) -> None:
        """Senza campi nel JSON il titolo è quello delle giornate con netem; con i campi (06/11, senza GW) cambia."""
        testi = testi_del_report(self.base)
        self.assertIn("netem", testi["titolo"])
        self.assertIn("gateway con netem", testi["sottotitolo"])
        dati = json.loads((self.base / "report_netem.json").read_text(encoding="utf-8"))
        dati.update(titolo_pdf="Misure senza GW", sottotitolo_pdf="ZBOOK → Tailscale → server", piede_pdf="senza GW")
        (self.base / "report_netem.json").write_text(json.dumps(dati), encoding="utf-8")
        testi = testi_del_report(self.base)
        self.assertEqual((testi["titolo"], testi["sottotitolo"], testi["piede"]),
                         ("Misure senza GW", "ZBOOK → Tailscale → server", "senza GW"))

    def test_latenza_in_testa(self) -> None:
        (self.base / "report_netem.md").write_text(
            "# Report\n\nIntro.\n\n## Latenza percepita (punto 5 del prof)\n\n| a |\n|---|\n| 1 |\n\n## 1. Uno\n\ntesto\n",
            encoding="utf-8")
        testi = testi_del_report(self.base)
        self.assertTrue(testi["latenza"].startswith("## Latenza percepita") and "| 1 |" in testi["latenza"])
        self.assertNotIn("Latenza percepita", testi["report"])
        self.assertIn("## 1. Uno", testi["report"])

    def test_python_esterno(self) -> None:
        uscita = self.base / "r.pdf"
        python = self.base / "python.exe"
        python.write_text("finto", encoding="utf-8")
        with mock.patch("report_pdf.importlib.util.find_spec", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "reportlab non c'è"):
                crea_pdf_esterno(self.base, uscita, None)

            def scrive(comando: list, **_: object) -> subprocess.CompletedProcess:
                Path(comando[-1]).write_bytes(b"%PDF")
                return subprocess.CompletedProcess(comando, 0, "", "")

            with mock.patch("report_pdf.subprocess.run", side_effect=scrive) as lancio:
                self.assertEqual(crea_pdf_esterno(self.base, uscita, python), uscita)
            comando = lancio.call_args[0][0]
            self.assertEqual((comando[0], Path(comando[1]).name, comando[3]), (str(python), "report_pdf.py", "--uscita"))
            uscita.unlink()
            fallito = subprocess.CompletedProcess([], 1, "", "riga 1\nModuleNotFoundError: reportlab")
            with mock.patch("report_pdf.subprocess.run", return_value=fallito):
                with self.assertRaisesRegex(RuntimeError, "uscita 1.*ModuleNotFoundError"):
                    crea_pdf_esterno(self.base, uscita, python)

    @unittest.skipUnless(_REPORTLAB or PYTHON_PDF.is_file(),
                         f"reportlab non c'è in questo Python e nemmeno il Python per il PDF ({PYTHON_PDF})")
    def test_pdf_vero(self) -> None:
        # con reportlab qui, oppure lanciando report_pdf.py con il Python di anaconda (come fa report_netem.py)
        (self.base / "report_netem.md").write_text("# R\n\n## Latenza percepita (punto 5 del prof)\n\nx\n\n" + _MD,
                                                   encoding="utf-8")
        (self.base / "appendice_jitter.md").write_text(
            "# Appendice: jitter\n\n## 1. Formula\n\n    J(i) = J(i−1) + ( |D(i)| − J(i−1) ) / 16\n\n"
            "| | Atteso (σ = 5 ms) | Misurato |\n|---|---|---|\n| media \\|D\\| | 2σ/√π ≈ 5,6 ms | 5,72 ms |\n\n"
            "- **`delay 50ms`:** ± 5 ms → circa\n", encoding="utf-8")
        percorso = (crea_pdf(self.base, self.base / "r.pdf") if _REPORTLAB
                    else crea_pdf_esterno(self.base, self.base / "r.pdf", PYTHON_PDF))
        self.assertTrue(percorso.read_bytes().startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
