#!/bin/bash
# =================================================================
# 02G-netem-plp.sh  —  nodo GW (z420)
# Come 02G-netem-vr.sh del laboratorio di Torino, ma per la catena del visore che passa
# dai NOSTRI alias sul GW (10.66.x; 10.0.2.2 è già usato da un altro PC):
#
#   ZBOOK 10.66.1.1 --> eno1 10.66.1.2 --> ens1 10.66.2.1 --[netem]--> server 10.66.2.2   (andata)
#   ZBOOK 10.66.1.1 <--[netem]-- eno1 10.66.1.2 <-- ens1 10.66.2.1 <-- server 10.66.2.2   (ritorno)
#
# netem agisce SOLO sui flussi dell'app, con due filtri u32 per scheda (tutti e due verso la banda 1:3):
#   - TCP 8765 del server IA (FRAME, MANO, GIUDIZIO):
#       uscita ens1: verso 10.66.2.2, TCP, porta di destinazione 8765   (PC -> server)
#       uscita eno1: verso 10.66.1.1, TCP, porta di provenienza 8765    (server -> PC)
#   - UDP 1234 del server IA (video su SRT; fino al 09/11 era la 8767):
#       uscita ens1: verso 10.66.2.2, UDP, porta di destinazione 1234
#       uscita eno1: verso 10.66.1.1, UDP, porta di provenienza 1234
# Restano FUORI da netem: i PING degli orologi (connessione a parte, porta 8766), il ping ICMP,
# chrony/NTP, SSH e il resto. RTT aggiunto all'app = 2 x RITARDO.
#
# Uso:        bash 02G-netem-plp.sh <ritardo> [jitter] [perdita] [banda]
# Esempi:     bash 02G-netem-plp.sh 10ms
#             bash 02G-netem-plp.sh 50ms 5ms
#             bash 02G-netem-plp.sh 50ms 5ms 1%
#             bash 02G-netem-plp.sh 0ms 0ms 1%       solo perdita (ritardo 0 e jitter 0 = niente)
#             bash 02G-netem-plp.sh 10ms 0ms 1%      ritardo e perdita, senza jitter
#             bash 02G-netem-plp.sh 50ms 5ms 0.1%
#             bash 02G-netem-plp.sh 25ms 0ms ge:1%,30%,70%,0.1%   perdite a raffica (Gilbert-Elliott, "gemodel")
#             bash 02G-netem-plp.sh 25ms 0ms 0% 20mbit            banda di 20 Mbit/s (anche kbit; da 8kbit a
#                                                                 meno di 1gbit, l'unità anche maiuscola)
# Senza niente da applicare (es. 0ms) si rifiuta: per lo scenario normale c'è "bash gw_netem.sh togli-netem".
#
# Perdite a raffica, "ge:p,r,1-h,1-k" (tutti in %): a ogni pacchetto si passa dallo stato buono al cattivo con
# probabilità p e dal cattivo al buono con r; nel cattivo si perde con probabilità 1-h, nel buono con 1-k. Diventa
# "loss gemodel p r 1-h 1-k" di netem. Rifiutato r = 0 con p > 0 (dallo stato cattivo non si esce più); p = 0 e
# 1-k = 0 vuol dire "nessuna perdita".
# Banda: "rate <banda>" al posto di "rate 10gbit" (anche lui tiene i pacchetti in ordine). La coda di netem (limit)
# la calcola lo script con la formula del gruppo (calcolo-limit-coda-netem.md, deciso il 10/11):
#     limit = ⌈ banda · (buffer + ritardo + 4 · jitter) / (1374 byte · 8) ⌉,  buffer = 2,5 × RTT,
#     RTT = 2 × ritardo + 2 ms (il laboratorio senza netem)
# Il ritardo e il jitter entrano perché la coda di netem contiene anche i pacchetti che stanno aspettando il loro
# ritardo. 1374 byte = un pacchetto SRT sul filo (1316 di dati + 16 SRT + 8 UDP + 20 IP + 14 Ethernet).
# Se tc rifiuta un comando a metà (o arriva Ctrl+C), toglie le code da tutte e due le schede: mai netem a metà.
# Rimozione:  bash gw_netem.sh togli-netem   (toglie solo il nostro; 03G-netem-reset.sh toglie tutto)
# Prerequisito: 01G-firewallSetup.sh + alias 10.66.1.2/30 su eno1 e 10.66.2.1/30 su ens1.
# Un GW diverso da quello di Torino (per esempio in un altro laboratorio): schede, MODO (alias/nat), IP del server e RTT di base
# in plp_gw.conf accanto allo script, come per gw_netem.sh (modello: plp_gw.conf.esempio). Prerequisito allora:
# "bash gw_netem.sh prepara". Senza plp_gw.conf valgono i valori di Torino qui sotto.
# =================================================================

# --- valori di Torino; un plp_gw.conf accanto allo script (o PLP_GW_CONF) li cambia (stesse regole di gw_netem.sh) ---
export PATH="$PATH:/usr/sbin:/sbin"     # su Debian tc non è nel PATH di un utente normale
SCHEDA_PAZIENTE=eno1; SCHEDA_SERVER=ens1; MODO=alias; IP_SERVER=10.66.2.2; GW_NOSTRO=0; RTT_BASE_MS=2
CONF_GW="${PLP_GW_CONF:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/plp_gw.conf}"
if [ -f "$CONF_GW" ]; then
    SCHEDA_PAZIENTE=""; SCHEDA_SERVER=""      # con un plp_gw.conf le schede vanno scritte: niente ricaduta su eno1/ens1
    grep -qU $'\r' "$CONF_GW" && { echo "[!] $CONF_GW ha gli a capo di Windows: sed -i 's/\r\$//' $CONF_GW"; exit 1; }
    if grep -qvE '^[[:space:]]*(#.*)?$|^[A-Z_][A-Z0-9_]*=[^[:space:]]*([[:space:]]+#.*)?$' "$CONF_GW"; then
        echo "[!] $CONF_GW: righe scritte male (si scrive NOME=valore, senza spazi): bash gw_netem.sh stato le mostra"; exit 1
    fi
    # shellcheck source=/dev/null
    source "$CONF_GW" || { echo "[!] $CONF_GW contiene un errore: correggilo e rilancia"; exit 1; }
    [[ "$SCHEDA_PAZIENTE" =~ ^[A-Za-z0-9._@-]+$ && "$SCHEDA_SERVER" =~ ^[A-Za-z0-9._@-]+$ \
       && "$SCHEDA_PAZIENTE" != "$SCHEDA_SERVER" ]] || { echo "[!] $CONF_GW: SCHEDA_PAZIENTE e SCHEDA_SERVER sbagliate"; exit 1; }
    [[ "$MODO" == alias || "$MODO" == nat ]] || { echo "[!] $CONF_GW: MODO deve essere alias oppure nat"; exit 1; }
    [[ "$IP_SERVER" =~ ^([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})$ ]] \
        && (( 10#${BASH_REMATCH[1]} <= 255 && 10#${BASH_REMATCH[2]} <= 255 && 10#${BASH_REMATCH[3]} <= 255 \
              && 10#${BASH_REMATCH[4]} <= 255 )) || { echo "[!] $CONF_GW: IP_SERVER non è un indirizzo IPv4"; exit 1; }
    IP_SERVER="$((10#${BASH_REMATCH[1]})).$((10#${BASH_REMATCH[2]})).$((10#${BASH_REMATCH[3]})).$((10#${BASH_REMATCH[4]}))"
    [[ "$RTT_BASE_MS" =~ ^[0-9]+(\.[0-9]+)?$ ]] || { echo "[!] $CONF_GW: RTT_BASE_MS deve essere un numero"; exit 1; }
    if [[ "$MODO" == alias && "$IP_SERVER" != 10.66.2.2 ]] || [[ "$MODO" == nat && "$IP_SERVER" == 10.66.* ]]; then
        echo "[!] $CONF_GW: con MODO=alias IP_SERVER è 10.66.2.2, con MODO=nat è l'IP pubblico del server"; exit 1
    fi
fi

PAZIENTE=10.66.1.1   # ZBOOK, alias sulla sua scheda di rete
SERVER=$IP_SERVER    # server IA: alias 10.66.2.2 sulla sua scheda di rete (MODO=nat: il suo IP pubblico)
PORTA=8765           # porta TCP dell'app sul server IA
PORTA_SRT=1234       # porta UDP del video su SRT sul server IA (dal 10/11; come i ponti senza GW dal 09/11)
PORTA_SRT_VECCHIA=8767   # la porta SRT con il GW dal 05/11 al 09/11: un netem con quel filtro è ancora nostro
LATO_SERVER=$SCHEDA_SERVER     # uscita verso il server IA (Torino: ens1)
LATO_PAZIENTE=$SCHEDA_PAZIENTE # uscita verso lo ZBOOK (Torino: eno1)
DELAY="${1:-}"
JITTER="${2:-}"
LOSS="${3:-}"
BANDA="${4:-}"
FIFO=1              # 1 = il jitter non riordina i pacchetti (come 02G-netem-vr.sh)
LIMIT=100000        # coda netem in pacchetti senza banda: non abbassarla con ritardi alti
PACCHETTO_BYTE=1374 # con la banda: pacchetto SRT sul filo, per calcolare la coda
MULTIPLO_RTT=2.5    # con la banda: buffer = 2,5 × RTT (deciso il 10/11)
RTT_LAB_MS=$RTT_BASE_MS   # RTT senza netem (laboratorio di Torino 05/11: 2,0-2,2 ms; via Internet: da plp_gw.conf)
TC=${TC:-/usr/sbin/tc}

tempo='^[0-9]+(\.[0-9]+)?(us|ms|s)$'
zero='^0+(\.0+)?(us|ms|s)$'
pct='[0-9]+(\.[0-9]+)?%'
zero_pct='^0+(\.0+)?%$'
perdita_re="^${pct}\$"
raffica_re="^ge:${pct},${pct},${pct},${pct}\$"
banda_re='^[0-9]+(\.[0-9]+)?(kbit|mbit|gbit)$'
BANDA="${BANDA,,}"   # tc accetta anche "20Mbit": qui si usa la forma minuscola
if [[ ! "$DELAY" =~ $tempo ]] || { [ -n "$JITTER" ] && [[ ! "$JITTER" =~ $tempo ]]; } \
   || { [ -n "$LOSS" ] && [[ ! "$LOSS" =~ $perdita_re ]] && [[ ! "$LOSS" =~ $raffica_re ]]; } \
   || { [ -n "$BANDA" ] && [[ ! "$BANDA" =~ $banda_re ]]; }; then
    echo "Uso: bash $0 <ritardo> [jitter] [perdita] [banda]   es.: bash $0 50ms 5ms 1%   oppure   bash $0 0ms 0ms 1%"
    echo "     perdite a raffica: bash $0 25ms 0ms ge:1%,30%,70%,0.1%   banda: bash $0 25ms 0ms 0% 20mbit (kbit, mbit)"
    exit 1
fi
oltre_cento() {   # $1 = una percentuale ("150%", "100.5%"): vero se supera 100%
    local intero decimali cifre
    intero="${1%%[.%]*}"
    decimali="${1#"$intero"}"; decimali="${decimali#.}"; decimali="${decimali%\%}"
    cifre="${intero#"${intero%%[!0]*}"}"         # senza gli zeri davanti
    (( ${#cifre} > 3 )) && return 0             # tante cifre: oltre 100, e l'aritmetica di bash traboccherebbe
    (( 10#${cifre:-0} > 100 )) || { (( 10#${cifre:-0} == 100 )) && [[ "$decimali" =~ [1-9] ]]; }
}
RAFFICA=()   # le quattro percentuali di "ge:" (vuoto = perdita semplice o niente)
if [[ "$LOSS" == ge:* ]]; then   # tc accetta al massimo 100%: meglio dirlo prima di toccare le code
    IFS=, read -r -a RAFFICA <<< "${LOSS#ge:}"
    for valore in "${RAFFICA[@]}"; do
        if oltre_cento "$valore"; then
            echo "[!] Perdita a raffica $LOSS: ogni valore deve essere al massimo 100%"
            exit 1
        fi
    done
    if [[ ! "${RAFFICA[0]}" =~ $zero_pct && "${RAFFICA[1]}" =~ $zero_pct ]]; then
        echo "[!] Perdita a raffica $LOSS: con r = 0% dallo stato cattivo non si esce più (la rete si spegne)"
        exit 1
    fi
    if [[ "${RAFFICA[0]}" =~ $zero_pct && "${RAFFICA[3]}" =~ $zero_pct ]]; then
        RAFFICA=(); LOSS=""                     # p = 0 e 1-k = 0: si resta nello stato buono senza perdere niente
    fi
elif [ -n "$LOSS" ] && oltre_cento "$LOSS"; then
    echo "[!] Perdita $LOSS: deve essere al massimo 100%"
    exit 1
fi
# Un valore 0 vuol dire "niente": tc rifiuta "distribution normal" con jitter 0, e non stampa "delay 0ms"
[[ "$JITTER" =~ $zero ]] && JITTER=""
[[ "$LOSS" =~ $zero_pct ]] && LOSS=""
if [[ "$DELAY" =~ $zero ]]; then
    DELAY=""
    if [ -n "$JITTER" ]; then
        echo "[!] Jitter senza ritardo: tc lo rifiuta. Dai anche un ritardo, es.: bash $0 50ms $JITTER"
        exit 1
    fi
fi
if [ -z "$DELAY$JITTER$LOSS$BANDA" ]; then
    echo "[!] Niente da applicare: per lo scenario normale usa bash gw_netem.sh togli-netem"
    exit 1
fi

# --- con la banda: la coda di netem (limit) dalla formula del gruppo ---
in_ms() {   # $1 = un tempo come lo accetta tc ("25ms", "500us", "1s"; vuoto = 0): millisecondi
    local t="${1:-0ms}"
    LC_ALL=C awk -v n="${t%%[a-z]*}" -v u="${t##*[0-9.]}" 'BEGIN { f = (u == "us") ? 0.001 : (u == "s") ? 1000 : 1; printf "%.6f", n * f }'
}
in_bit_s() {   # $1 = una banda come la accetta tc ("20mbit", "500kbit", "1gbit"): bit al secondo
    LC_ALL=C awk -v n="${1%%[a-z]*}" -v u="${1##*[0-9.]}" 'BEGIN { f = (u == "kbit") ? 1e3 : (u == "mbit") ? 1e6 : 1e9; printf "%.0f", n * f }'
}
if [ -n "$BANDA" ]; then
    BIT_S="$(in_bit_s "$BANDA")"
    if [[ ! "$BIT_S" =~ ^[0-9]+$ ]]; then
        echo "[!] Banda $BANDA: non riesco a convertirla (awk?). Non tocco niente: manda uno screenshot"
        exit 1
    fi
    if (( ${#BIT_S} > 9 )); then                 # prima della lunghezza: niente aritmetica su numeri enormi
        echo "[!] Banda $BANDA: da 1gbit in su netem non limita il video (circa 9 Mbit/s) e il report la tratta come" \
             "banda non limitata. Togli il quarto argomento"
        exit 1
    fi
    if (( BIT_S < 8000 )); then
        echo "[!] Banda $BANDA: troppo piccola, almeno 8kbit (tc la arrotonda a byte al secondo)"
        exit 1
    fi
    read -r RTT_MS BUFFER_MS LIMIT < <(LC_ALL=C awk -v r="$BIT_S" -v d="$(in_ms "$DELAY")" \
        -v j="$(in_ms "$JITTER")" -v k="$MULTIPLO_RTT" -v base="$RTT_LAB_MS" -v pkt="$PACCHETTO_BYTE" 'BEGIN {
            rtt = 2 * d + base; buffer = k * rtt
            x = r * (buffer + d + 4 * j) / 1000 / (pkt * 8); n = int(x); if (x - n > 1e-9) n++; if (n < 1) n = 1
            printf "%g %g %d\n", rtt, buffer, n }')
    if [[ "$LIMIT" =~ ^[1-9][0-9]{9,}$ ]]; then      # limit di tc: un intero a 32 bit
        echo "[!] Coda di netem troppo grande ($LIMIT pacchetti): ritardo o banda troppo alti. Non tocco niente"
        exit 1
    elif [[ ! "$LIMIT" =~ ^[1-9][0-9]{0,8}$ ]]; then
        echo "[!] Coda di netem non calcolata ('$LIMIT'): non tocco niente, manda uno screenshot"
        exit 1
    elif (( LIMIT < 10 )); then
        echo "[i] Coda di netem di soli $LIMIT pacchetti (banda $BANDA): netem butterà quasi tutto quello che arriva" \
             "a raffica. Va bene solo se è quello che vuoi provare"
    fi
fi

# --- costruzione parametri netem ---
PARTI=()
[ -n "$DELAY" ] && PARTI+=(delay "$DELAY")
[ -n "$JITTER" ] && PARTI+=("$JITTER" distribution normal)
if [ "${#RAFFICA[@]}" -gt 0 ]; then
    PARTI+=(loss gemodel "${RAFFICA[@]}")
elif [ -n "$LOSS" ]; then
    PARTI+=(loss "$LOSS")
fi
if [ -n "$BANDA" ]; then
    PARTI+=(rate "$BANDA")      # anche lui mette i pacchetti in fila: niente sorpassi
elif [ "$FIFO" = "1" ]; then
    PARTI+=(rate 10gbit)
fi
PARTI+=(limit "$LIMIT")
ARGS="${PARTI[*]}"

# --- controllo prerequisito ---
ip -4 addr show dev "$LATO_PAZIENTE" | grep -q " 10.66.1.2/" \
    || { echo "[!] Alias assente: sudo ip addr add 10.66.1.2/30 dev $LATO_PAZIENTE"; exit 1; }
if [ "$MODO" = alias ]; then
    ip -4 addr show dev "$LATO_SERVER" | grep -q " 10.66.2.1/" \
        || { echo "[!] Alias assente: sudo ip addr add 10.66.2.1/30 dev $LATO_SERVER"; exit 1; }
fi
esadecimale() {   # $1 = IPv4: le 8 cifre esadecimali come le stampa u32 (10.66.2.2 -> 0a420202)
    local a b c d
    IFS=. read -r a b c d <<< "$1"
    printf '%02x%02x%02x%02x' "$((10#$a))" "$((10#$b))" "$((10#$c))" "$((10#$d))"   # 10#: "047" non è ottale
}

# --- protezione: si cambia solo una coda normale o il NOSTRO netem (02G-netem-vr.sh (di un altro utente) crea la
#     stessa prio 1: + netem 30:, ma con un filtro "fw": quella non va cancellata). Stesse regole di gw_netem.sh ---
righe_filtro_plp() {   # $1 = scheda, $2 = protocollo (6 = TCP, 17 = UDP), $3 = porta: le righe "match" di un nostro
    # filtro come le stampa "tc filter show". u32 di iproute2: ogni condizione diventa una parola di 32 bit
    # dell'intestazione IP (posizione multipla di 4): dst x.x.x.x/32 -> parola a 16; protocol (byte 9) -> parola
    # a 8, spostato di 16 bit (TCP 00060000, UDP 00110000); dport (byte 22-23) -> parola a 20, metà bassa;
    # sport (byte 20-21) -> parola a 20, metà alta.
    local p q
    printf -v p '%04x' "$3"
    printf -v q '%02x' "$2"
    case "$1" in
        "$LATO_SERVER")   printf '%s\n' "match $(esadecimale "$SERVER")/ffffffff at 16" "match 00${q}0000/00ff0000 at 8" \
                                        "match 0000$p/0000ffff at 20" ;;    # verso il server IA, porta di destinazione
        "$LATO_PAZIENTE") printf '%s\n' "match $(esadecimale "$PAZIENTE")/ffffffff at 16" "match 00${q}0000/00ff0000 at 8" \
                                        "match ${p}0000/ffff0000 at 20" ;;  # verso 10.66.1.1, porta di provenienza
    esac
}

firma_plp() {   # $1 = scheda, $2 = tcp | udp | udp8767 | vecchio: la firma di un nostro filtro, come la scrive firme_filtri
    local righe
    case "$2" in
        tcp)     righe="$(righe_filtro_plp "$1" 6 "$PORTA")" ;;
        udp)     righe="$(righe_filtro_plp "$1" 17 "$PORTA_SRT")" ;;
        udp8767) righe="$(righe_filtro_plp "$1" 17 "$PORTA_SRT_VECCHIA")" ;;  # dal 05/11 al 09/11
        vecchio) righe="$(righe_filtro_plp "$1" 6 "$PORTA" | head -n1)" ;;     # fino al 03/11: solo l'indirizzo
    esac
    echo "1:3|$(sort <<< "$righe" | paste -sd ';' -)"
}

firme_filtri() {   # $1 = scheda: una riga per filtro, "flowid|righe match in ordine, separate da ;" ("?" = non u32)
    local riga flowid="" righe="" re_u32=' u32( |$)' re_flowid='^filter .* \*?flowid ([^ ]+)'
    while IFS= read -r riga; do
        if [[ "$riga" == filter\ * && ! "$riga" =~ $re_u32 ]]; then
            echo "?|$riga"                                  # un filtro che non è u32 (per esempio "fw" di un altro utente)
        elif [[ "$riga" =~ $re_flowid ]]; then
            [[ -n "$flowid" ]] && echo "$flowid|$(printf '%s' "$righe" | sort | paste -sd ';' -)"
            flowid="${BASH_REMATCH[1]}"
            righe=""
        elif [[ "$riga" == match\ * ]]; then
            [[ -n "$flowid" ]] || flowid="?"                # una riga "match" senza filtro: strano
            righe+="$riga"$'\n'
        fi
    done < <($TC filter show dev "$1" 2> /dev/null | sed -E 's/[[:space:]]+/ /g; s/^ //; s/ $//')
    [[ -n "$flowid" ]] && echo "$flowid|$(printf '%s' "$righe" | sort | paste -sd ';' -)"
    return 0
}

tipo_filtro() {   # $1 = scheda: "app" (TCP 8765 + UDP 1234, dal 10/11), "app8767" (TCP 8765 + UDP 8767, dal 05/11
                  # al 09/11), "tcp" (solo TCP 8765, 04/11), "vecchio" (solo l'indirizzo, fino al 03/11), "altro"
                  # (non è nostro: non si tocca mai)
    # Nostro = esattamente i nostri filtri u32, ognuno con flowid 1:3 e le sue righe "match", niente di più
    local firme
    firme="$(firme_filtri "$1" | sort)"
    if [[ "$firme" == "$(printf '%s\n' "$(firma_plp "$1" tcp)" "$(firma_plp "$1" udp)" | sort)" ]]; then echo app
    elif [[ "$firme" == "$(printf '%s\n' "$(firma_plp "$1" tcp)" "$(firma_plp "$1" udp8767)" | sort)" ]]; then echo app8767
    elif [[ "$firme" == "$(firma_plp "$1" tcp)" ]]; then echo tcp
    elif [[ "$firme" == "$(firma_plp "$1" vecchio)" ]]; then echo vecchio
    else echo altro; fi
}
nostra_o_normale() {
    local radice
    radice="$($TC qdisc show dev "$1" 2> /dev/null | head -n1)"
    [[ "$radice" =~ ^qdisc\ (fq_codel|mq|pfifo_fast|noqueue|fq|pfifo)\  ]] && return 0
    $TC qdisc show dev "$1" 2> /dev/null | grep -q "^qdisc netem 30: parent 1:3" \
        && [[ "$(tipo_filtro "$1")" != altro ]]
}
for scheda in "$LATO_SERVER" "$LATO_PAZIENTE"; do
    if ! nostra_o_normale "$scheda"; then
        echo "[!] Su $scheda c'è un'altra configurazione tc (di un altro utente?): $($TC qdisc show dev "$scheda" 2> /dev/null | head -n1)"
        echo "    Non la tocco. Chiedi prima; se è libera: bash 03G-netem-reset.sh, poi rilancia."
        exit 1
    fi
done

# --- annullamento: se tc rifiuta un comando (o arriva Ctrl+C) a metà, si tolgono le code da TUTTE e due le
#     schede. Si può: qui sopra erano tutte e due normali o con il NOSTRO netem, quindi non si tocca niente di altri ---
annulla() {   # $1 = che cosa è successo
    trap - INT TERM HUP
    echo "[!] $1: tolgo il netem PLP appena messo."
    sudo $TC qdisc del dev "$LATO_SERVER" root 2> /dev/null
    sudo $TC qdisc del dev "$LATO_PAZIENTE" root 2> /dev/null
    echo "    netem NON attivo: NON misurare, manda uno screenshot."
    exit 1
}

# --- applicazione: $1 = scheda, $2 = destinazione, $3 = dport (verso il server) o sport (verso il PC) ---
applica() {
    sudo $TC qdisc del dev $1 root 2>/dev/null
    # banda 1:2 = traffico normale, 1:3 = netem (solo i flussi dell'app verso $2: TCP 8765 e UDP 1234)
    sudo $TC qdisc add dev $1 root handle 1: prio bands 3 priomap 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 \
        || annulla "tc ha rifiutato un comando su $1"
    sudo $TC qdisc add dev $1 parent 1:3 handle 30: netem $ARGS || annulla "tc ha rifiutato un comando su $1"
    sudo $TC filter add dev $1 parent 1: protocol ip prio 2 u32 match ip dst $2/32 \
        match ip protocol 6 0xff match ip $3 $PORTA 0xffff flowid 1:3 || annulla "tc ha rifiutato un comando su $1"
    sudo $TC filter add dev $1 parent 1: protocol ip prio 2 u32 match ip dst $2/32 \
        match ip protocol 17 0xff match ip $3 $PORTA_SRT 0xffff flowid 1:3 || annulla "tc ha rifiutato un comando su $1"
}
trap 'annulla "Interrotto mentre mettevo netem"' INT TERM HUP
applica "$LATO_SERVER" $SERVER dport
applica "$LATO_PAZIENTE" $PAZIENTE sport
trap - INT TERM HUP

# --- output a video ---
echo "netem PLP: $ARGS  (solo l'app, TCP $PORTA e UDP $PORTA_SRT: verso $SERVER su $LATO_SERVER, verso $PAZIENTE su $LATO_PAZIENTE)"
if [ -n "$BANDA" ]; then
    echo "banda $BANDA: coda di netem $LIMIT pacchetti = buffer $MULTIPLO_RTT × RTT $RTT_MS ms = $BUFFER_MS ms, più i" \
         "pacchetti che aspettano il ritardo (ritardo + 4 × jitter), da $PACCHETTO_BYTE byte"
fi
for i in "$LATO_SERVER" "$LATO_PAZIENTE"; do
    echo
    echo "=== $i ==="
    $TC qdisc show dev $i
    $TC filter show dev $i
done
# --- controllo: il filtro stampato da tc deve essere quello che gw_netem.sh riconosce ---
for i in "$LATO_SERVER" "$LATO_PAZIENTE"; do
    if [[ "$(tipo_filtro "$i")" != app ]]; then
        echo
        echo "[!] su $i i filtri stampati da tc (qui sopra) non sono quelli attesi: due filtri u32 con flowid 1:3, con"
        { righe_filtro_plp "$i" 6 "$PORTA"; echo "e"; righe_filtro_plp "$i" 17 "$PORTA_SRT"; } | sed 's/^/      /'
        # netem appena messo da noi su tutte e due le schede: si toglie, così gw_netem.sh non lo scambia per un altro
        annulla "filtri non riconosciuti su $i"
    fi
done
echo
echo "OK: netem solo sull'app, TCP $PORTA e UDP $PORTA_SRT (PING degli orologi sulla 8766, ICMP e NTP fuori da netem)"
