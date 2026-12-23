"""Avvia ponte_srt.py esattamente come a mano e lo ferma con un Ctrl+C simulato.

giornata_automatica.ps1 non può premere Ctrl+C nella finestra del ponte, quindi lo lancia così:

    python ponte_automatico.py --ponte "C:\\PLP\\PONTE SRT\\ponte_srt.py" --file-stop <file> -- zbook --server ...

Tutto quello che segue "--" arriva a ponte_srt.py senza cambiamenti. Quando compare <file> (o dopo
--max-secondi) arriva un SIGINT, lo stesso segnale del Ctrl+C: ponte_srt.py scrive "Ponte fermato
(Ctrl+C)" e chiude SRT come quando lo fermi a mano; poi si aspetta che la prova in corso finisca di
salvare le statistiche (ponte_info.json). ponte_srt.py non viene modificato.
"""
from __future__ import annotations

import argparse
import runpy
import signal
import sys
import threading
import time
from pathlib import Path


def sorveglia(file_stop: Path, max_secondi: float, intervallo_s: float = 0.2) -> None:
    """Aspetta il file di stop (o il tempo massimo), poi manda il Ctrl+C al programma."""
    inizio = time.monotonic()
    while not file_stop.exists() and time.monotonic() - inizio < max_secondi:
        time.sleep(intervallo_s)
    signal.raise_signal(signal.SIGINT)


def aspetta_salvataggio(attesa_s: float) -> None:
    """Dopo il Ctrl+C la prova in corso (filo "ponte-zbook") scrive ancora ponte_info.json: aspettala.

    I fili del ponte sono "daemon": senza questa attesa Python li chiuderebbe a metà salvataggio.
    """
    limite = time.monotonic() + attesa_s
    for filo in threading.enumerate():
        if filo.name.startswith("ponte-zbook") and filo is not threading.current_thread():
            filo.join(timeout=max(0.0, limite - time.monotonic()))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ponte", type=Path, required=True, help="percorso di ponte_srt.py")
    parser.add_argument("--file-stop", type=Path, required=True, help="quando compare, il ponte si ferma")
    parser.add_argument("--max-secondi", type=float, default=600.0, help="fermo comunque dopo (default: 600)")
    parser.add_argument("--attesa-salvataggio-s", type=float, default=10.0,
                        help="dopo il Ctrl+C, quanto aspettare che la prova in corso salvi le statistiche")
    parser.add_argument("argomenti", nargs=argparse.REMAINDER, help="-- e gli argomenti di ponte_srt.py")
    args = parser.parse_args(argv)
    argomenti = args.argomenti[1:] if args.argomenti[:1] == ["--"] else args.argomenti
    ponte = args.ponte.resolve()
    if not ponte.is_file():
        parser.error(f"non trovo {ponte}")
    if args.file_stop.exists():
        args.file_stop.unlink()
    threading.Thread(target=sorveglia, args=(args.file_stop, args.max_secondi), daemon=True).start()
    sys.argv = [str(ponte), *argomenti]
    sys.path.insert(0, str(ponte.parent))
    runpy.run_path(str(ponte), run_name="__main__")
    aspetta_salvataggio(args.attesa_salvataggio_s)


if __name__ == "__main__":
    main()
