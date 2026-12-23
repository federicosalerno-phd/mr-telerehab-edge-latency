#!/usr/bin/env bash
# CATTURA_GATEWAY.SH - Registra il traffico di una prova sulle due schede del gateway
# ===================================================================================
# Va lanciato SUL GATEWAY (Linux). Avvia due tcpdump, uno per
# scheda, e scrive tutto in ~/catture/<prova>_gateway_<data_ora>/:
#
#   lato_paziente_<scheda>.pcap   pacchetti visti dalla scheda verso il PC paziente
#   lato_server_<scheda>.pcap     pacchetti visti dalla scheda verso il server IA
#   stato_gateway.txt             indirizzi, rotte, netem (code e filtri di tc), ARP, orologio e schede, prima e dopo
#   tcpdump_lato_*.txt            messaggi di tcpdump (pacchetti catturati e persi)
#   cattura.log                   i messaggi di questo script
#
# Uso:
#   bash cattura_gateway.sh <nome_prova> [scheda_lato_paziente] [scheda_lato_server] [porte] [durata_massima_s]
#   bash cattura_gateway.sh lab_rete_normale eno1 ens1 8765 7200
#
# Porte: le porte TCP, quella dell'app (8765) o più porte separate da virgole (es. 8765,8766). Si catturano
# SEMPRE, anche con "8765" da sola, la porta TCP 8766 dei PING degli orologi (connessione a parte, fuori da
# netem) e la porta UDP 1234 del video su SRT (dal 10/11; fino al 09/11 era la 8767): il filtro di tcpdump diventa
# "tcp port 8765 or tcp port 8766 or udp port 1234".
#
# Ordine di una prova: 1) server IA acceso; 2) questo script; 3) programma del
# PC paziente, con lo stesso nome di prova; 4) a prova finita, Ctrl+C qui.
# Così la cattura contiene anche l'apertura della connessione.
#
# Se la sessione ssh cade, lo script ferma comunque le catture; in ogni caso
# tcpdump si ferma da solo dopo la durata massima (predefinita: 2 ore). Con
# netem sulla scheda dell'ssh conviene lanciarlo dentro "tmux" o dalla console.
#
# Chiede una volta la password di sudo: la scrivi tu, non viene salvata da nessuna parte.
set -euo pipefail

nome="${1:-}"
lato_paziente="${2:-eno1}"
lato_server="${3:-ens1}"
porte="${4:-8765}"
durata_massima="${5:-7200}"
PORTA_OROLOGIO=8766                     # PING degli orologi (TCP): si cattura sempre
PORTA_SRT=1234                          # video su SRT (UDP): si cattura sempre (dal 10/11; prima 8767)
SCHEDE_SYS="${SCHEDE_SYS:-/sys/class/net}"   # da cambiare solo nei controlli automatici

if [[ ! "$nome" =~ ^[A-Za-z0-9_-]{1,64}$ ]]; then
    echo "Uso: bash $0 <nome_prova> [scheda_lato_paziente] [scheda_lato_server] [porte] [durata_massima_s]" >&2
    echo "Il nome della prova: da 1 a 64 caratteri tra lettere, numeri, '_' e '-'." >&2
    exit 1
fi
if [[ ! "$porte" =~ ^[0-9]{1,5}(,[0-9]{1,5})*$ || ! "$durata_massima" =~ ^[0-9]{2,6}$ ]]; then
    echo "Porte ($porte: una porta o più porte separate da virgole) o durata massima in secondi ($durata_massima) non valide" >&2
    exit 1
fi
IFS=, read -r -a elenco_porte <<< "$porte"
[[ ",$porte," == *",$PORTA_OROLOGIO,"* ]] || elenco_porte+=("$PORTA_OROLOGIO")
filtro=""
for porta in "${elenco_porte[@]}"; do
    if (( 10#$porta < 1 || 10#$porta > 65535 )); then
        echo "Porta $porta non valida (da 1 a 65535)" >&2
        exit 1
    fi
    filtro="${filtro:+$filtro or }tcp port $((10#$porta))"
done
filtro="$filtro or udp port $PORTA_SRT"
for scheda in "$lato_paziente" "$lato_server"; do
    if [[ ! "$scheda" =~ ^[A-Za-z0-9_.-]{1,15}$ || ! -e "$SCHEDE_SYS/$scheda" ]]; then
        echo "La scheda '$scheda' non esiste. Schede presenti: $(ls "$SCHEDE_SYS" | tr '\n' ' ')" >&2
        exit 1
    fi
    if [[ "$(cat "$SCHEDE_SYS/$scheda/operstate")" != "up" ]]; then
        echo "ATTENZIONE: la scheda $scheda non è attiva (ens1 si accende solo dopo il login sul gateway?)" >&2
    fi
done
export PATH="$PATH:/usr/sbin:/sbin"
for programma in tcpdump timeout; do
    if ! command -v "$programma" > /dev/null; then
        echo "$programma non è installato su questo computer" >&2
        exit 1
    fi
done

cartella="$HOME/catture/${nome}_gateway_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$cartella"
utente="$(id -un)"
pid_paziente=""
pid_server=""

di() {   # scrive sul terminale (se c'è ancora) e nel registro della prova
    echo "$*" 2> /dev/null || true
    echo "$(date +%H:%M:%S) $*" >> "$cartella/cattura.log" 2> /dev/null || true
}

# Orari in nanosecondi, se questo tcpdump li sa chiedere (altrimenti in microsecondi)
aiuto="$(tcpdump --help 2>&1 || true)"
precisione=()
if [[ "$aiuto" == *--time-stamp-precision* ]]; then
    precisione=(--time-stamp-precision=nano)
fi

foto_stato() {   # $1 = "prima" o "dopo" la prova
    {
        echo "### $1: $(date --iso-8601=ns)"
        echo "### uname -a";            uname -a || true
        echo "### ip -br addr";         ip -br addr || true
        echo "### ip route";            ip route || true
        echo "### ip neigh (chi il gateway crede di trovare dietro ogni scheda)"; ip neigh || true
        echo "### filtro di tcpdump: $filtro"
        echo "### tc -s qdisc show";    tc -s qdisc show || true
        for scheda in "$lato_server" "$lato_paziente"; do
            # le code di nuovo, scheda per scheda, e i filtri: quali pacchetti finiscono in netem (solo TCP 8765 e UDP 1234?)
            echo "### tc qdisc show dev $scheda";   tc qdisc show dev "$scheda" || true
            echo "### tc filter show dev $scheda";  tc filter show dev "$scheda" || true
        done
        echo "### sysctl";              sysctl net.ipv4.ip_forward net.ipv4.conf.all.send_redirects \
                                               net.ipv4.conf.all.arp_ignore net.ipv4.conf.all.arp_announce \
                                               net.ipv4.conf.all.rp_filter || true
        echo "### timedatectl";         timedatectl || true
        echo "### chronyc tracking";    chronyc tracking || true
        for scheda in "$lato_paziente" "$lato_server"; do
            echo "### ethtool -k $scheda (pacchetti uniti dalla scheda: GRO, TSO)"
            ethtool -k "$scheda" | grep -E "segmentation-offload|receive-offload" || true
            echo "### ethtool -T $scheda (orari presi dalla scheda)"
            ethtool -T "$scheda" || true
        done
    } >> "$cartella/stato_gateway.txt" 2>&1
}

ferma() {   # $1 = codice di uscita
    local codice="${1:-0}"
    trap - INT TERM HUP
    di ""
    di "Fermo le catture..."
    # TERM e non INT: i programmi lanciati in sottofondo da uno script ignorano INT (il Ctrl+C).
    # tcpdump tratta TERM come Ctrl+C: salva il file, scrive i conteggi e si chiude.
    for pid in $pid_paziente $pid_server; do
        sudo -n kill -TERM "$pid" 2> /dev/null || true
    done
    # Sul gateway vero (26/10) il TERM al processo sudo non arrivava a tcpdump e "wait"
    # restava fermo: fermiamo direttamente i tcpdump di questa prova, riconosciuti dal file che scrivono.
    sudo -n pkill -TERM -f "^tcpdump .*$cartella/lato_" 2> /dev/null || true
    wait 2> /dev/null || true
    foto_stato dopo
    di "Lato paziente: $(grep -hE "captured|dropped" "$cartella/tcpdump_lato_paziente.txt" 2> /dev/null | tr '\n' ' ')"
    di "Lato server:   $(grep -hE "captured|dropped" "$cartella/tcpdump_lato_server.txt" 2> /dev/null | tr '\n' ' ')"
    if grep -qE "^[1-9][0-9]* packets? dropped by kernel" "$cartella"/tcpdump_lato_*.txt 2> /dev/null; then
        di "ATTENZIONE: tcpdump ha perso dei pacchetti. Conviene ripetere la prova."
    fi
    di "Catture salvate in: $cartella"
    di "Per copiarle sul server, in PowerShell sul server:"
    di "  scp -r ${utente}@<indirizzo del gateway>:$cartella ."
    exit "$codice"
}

avvia_tcpdump() {   # $1 = scheda, $2 = "paziente" o "server"
    # timeout: se nessuno la ferma, la cattura si chiude da sola dopo la durata massima.
    # -s 0: pacchetti interi; -B: 32 MB di memoria per non perderne; -Z: i file restano dell'utente
    sudo -n timeout --signal=TERM "$durata_massima" \
        tcpdump -i "$1" -n -s 0 -B 32768 ${precisione[@]+"${precisione[@]}"} -Z "$utente" \
        -w "$cartella/lato_$2_$1.pcap" "$filtro" 2> "$cartella/tcpdump_lato_$2.txt" &
}

di "Serve la password di sudo per tcpdump (la scrivi tu, non viene salvata)."
sudo -v
foto_stato prima
trap 'ferma 0' INT TERM HUP

avvia_tcpdump "$lato_paziente" paziente
pid_paziente=$!
avvia_tcpdump "$lato_server" server
pid_server=$!
inizio=$SECONDS

sleep 1
for pid in "$pid_paziente" "$pid_server"; do
    if [[ ! -d "/proc/$pid" ]]; then
        di "Una cattura non è partita: ecco i messaggi di tcpdump"
        cat "$cartella"/tcpdump_lato_*.txt >&2 || true
        ferma 1
    fi
done
di "Catture avviate in $cartella (filtro \"$filtro\"; si fermano da sole dopo $durata_massima s)"
di "Ora avvia il programma del PC paziente. A prova finita premi Ctrl+C qui."
while [[ -d "/proc/$pid_paziente" && -d "/proc/$pid_server" ]]; do
    sleep 5 &
    wait $! || true                       # con "wait" un Ctrl+C viene servito subito
    sudo -n -v 2> /dev/null || true       # tiene valida la password per fermare le catture alla fine
done
if (( SECONDS - inizio >= durata_massima - 2 )); then
    di "Durata massima raggiunta ($durata_massima s): le catture si sono fermate."
    ferma 0
fi
di "ATTENZIONE: una cattura si è fermata da sola prima del Ctrl+C: vedi $cartella/tcpdump_lato_*.txt"
ferma 1
