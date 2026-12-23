"""pc_paziente.py finto per i collaudi: stessi argomenti, stesse righe di riepilogo, nessuna videocamera."""
import argparse
import logging
import os
import sys
import time

logger = logging.getLogger("misure_paziente")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", required=True)
    parser.add_argument("--nome-prova", required=True)
    parser.add_argument("--secondi", type=float, default=90)
    args, _ = parser.parse_known_args()
    frame = int(os.environ.get("FINTO_FRAME", "2690"))
    if args.nome_prova == os.environ.get("FINTO_PROVA_CON_POCHI_FRAME"):
        frame = 100
    logger.info("Collegato a %s, prova %s", args.server, args.nome_prova)
    cartella_finta = os.environ.get("FINTO_CARTELLA")
    if cartella_finta:                               # per i collaudi: con quali argomenti è partito
        with open(os.path.join(cartella_finta, f"argomenti_paziente_{args.nome_prova}.txt"), "w") as file:
            file.write(" ".join(sys.argv[1:]))
    time.sleep(args.secondi + float(os.environ.get("FINTO_RITARDO_S", "0")))
    cartella = os.environ.get("FINTO_CARTELLA")
    if cartella:                                     # per il ponte finto: pc_paziente ha chiuso
        with open(os.path.join(cartella, f"fine_{args.nome_prova}.txt"), "w") as file:
            file.write("ok")
    logger.info("Prova finita per: completa, dopo %.1f s", args.secondi)
    logger.info("Frame inviati %d a 29.9 img/s (buttati in coda 0) | MANO %d (mano trovata nel 98%%) "
                "| GIUDIZI 85 | ricevute del visore %d + 85", frame, frame, frame - 5)
    logger.info("PING: 900 sulla connessione separata (--porta-orologio 8766), ricadute sulla principale 0")
    logger.info("Misure salvate in misure\\%s_paziente_finto", args.nome_prova)
    sys.exit(0)


if __name__ == "__main__":
    main()
