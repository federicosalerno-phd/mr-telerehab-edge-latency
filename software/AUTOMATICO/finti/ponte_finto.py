"""Ponte finto per i collaudi: scrive le stesse righe di ponte_srt.py e si comporta come lui.

Come il vero, la prova gira in un filo "daemon" chiamato "ponte-zbook": quando pc_paziente finisce
(qui: compare fine_<nome>.txt, scritto dal pc_paziente finto) salva le statistiche dopo un attimo
(FINTO_SALVATAGGIO_S) e scrive "Prova finita (...). Statistiche SRT in ...". Ctrl+C ferma il ciclo
principale; se la prova non aveva finito di salvare, salvato_<nome>.txt non compare.
"""
import argparse
import logging
import os
import threading
import time
from pathlib import Path

logger = logging.getLogger("ponte_srt")
CARTELLA = Path(os.environ.get("FINTO_CARTELLA", "."))


def prova(nome: str) -> None:
    while not (CARTELLA / f"fine_{nome}.txt").exists():
        time.sleep(0.05)
    time.sleep(float(os.environ.get("FINTO_SALVATAGGIO_S", "1.0")))      # ponte_info.json, ultima riga CSV
    (CARTELLA / f"salvato_{nome}.txt").write_text("ok")
    logger.info("Prova finita (chiusa da pc_paziente.py). Statistiche SRT in misure\\%s_ponte_zbook", nome)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("lato")
    parser.add_argument("--server", default="10.66.2.2")
    parser.add_argument("--porta-srt", type=int, default=1234)
    parser.add_argument("--nome-prova", default="srt")
    args, altri = parser.parse_known_args()       # --pacchetto-byte, --latenza-ms...: scritti per i collaudi
    (CARTELLA / f"argomenti_ponte_{args.nome_prova}.txt").write_text(" ".join([f"--server {args.server}"] + altri))
    rtt = os.environ.get("FINTO_RTT_MS", "52.3")
    logger.info("Ponte ZBOOK pronto su 127.0.0.1:8865 -> SRT udp://%s:%d, pacchetti da 1316 byte. Ora: python "
                "pc_paziente.py --server ws://127.0.0.1:8865/paziente --host-orologio %s ...", args.server,
                args.porta_srt, args.server)
    time.sleep(0.5)
    logger.info("SRT collegato a %s:%d: RTT misurato %s ms (sonde [%s, %s, %s]) -> latenza andata %d ms, "
                "ritorno 20 ms", args.server, args.porta_srt, rtt, rtt, rtt, rtt, max(20, int(2.5 * float(rtt))))
    threading.Thread(target=prova, args=(args.nome_prova,), name="ponte-zbook", daemon=True).start()
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        logger.info("Ponte fermato (Ctrl+C)")
        (CARTELLA / f"fermato_{args.nome_prova}.txt").write_text("ok")


if __name__ == "__main__":
    main()
