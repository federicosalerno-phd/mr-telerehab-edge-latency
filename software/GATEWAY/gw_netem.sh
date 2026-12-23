#!/usr/bin/env bash
# GW_NETEM.SH - Prepara e richiude il gateway per le misure con netem (strada degli alias 10.66.x)
# =================================================================================================
# Va lanciato SUL GATEWAY, nella cartella ~/plp:
#
#   ZBOOK 10.66.1.1 --> eno1 10.66.1.2 --> ens1 10.66.2.1 --> SERVER IA 10.66.2.2
#
# Uso:
#   bash gw_netem.sh prepara       mette i due alias 10.66, toglie un netem PLP rimasto, poi fa i controlli
#   bash gw_netem.sh stato         solo i controlli: non cambia niente
#   bash gw_netem.sh prova         dal GW apre 5 volte una connessione TCP al server IA sulla porta 8765 (app,
#                                  dentro netem) e sulla 8766 (orologi, fuori da netem), misura i tempi e dà un
#                                  verdetto. Con "02G-netem-plp.sh 10ms" la 8765 cresce di circa 10 ms, cioè UNA
#                                  volta il ritardo (la prova parte dal GW: passa solo dal netem di ens1); la 8766
#                                  non cresce
#   bash gw_netem.sh togli-netem   toglie solo il netem PLP (scenario "normale")
#   bash gw_netem.sh chiudi        toglie il netem PLP e i due alias
#   bash gw_netem.sh schede        elenca le schede di rete del GW (per scrivere plp_gw.conf): non cambia niente
#
# Un GW diverso da quello di Torino (per esempio in un altro laboratorio) si descrive in plp_gw.conf, accanto a questo script
# (modello e spiegazioni in plp_gw.conf.esempio): nomi delle due schede, MODO alias (server IA su un cavo del GW,
# 10.66.2.2) oppure nat (server IA lontano, raggiunto via Internet con il suo IP pubblico), GW_NOSTRO=1 (il GW è
# solo nostro: "prepara" accende l'inoltro, spegne gli offload e, in modo nat, mette il NAT; "chiudi" rimette tutto
# com'era). Senza plp_gw.conf valgono i valori di Torino e lo script si comporta come sempre.
#
# Il ritardo lo mette 02G-netem-plp.sh, solo sui flussi dell'app: TCP 8765 e UDP 1234 (SRT, dal 10/11). "Nostro"
# è solo il netem con i NOSTRI filtri u32: i due di oggi (10.66.x + TCP 8765, 10.66.x + UDP 1234), oppure quelli
# più vecchi, che "togli-netem" toglie ancora: TCP 8765 + UDP 8767 (SRT dal 05/11 al 09/11), il solo TCP 8765
# (04/11) o il solo indirizzo 10.66.x (03/11).
# 02G-netem-vr.sh (di un altro utente) crea la stessa coda (prio 1: + netem 30:) con un altro filtro, e questo script non la
# tocca mai. Le impostazioni di 01G
# (inoltro, ARP, rp_filter, offload, iptables) qui si controllano soltanto: 01G svuota iptables, quindi lo
# lanci tu dopo aver chiesto al responsabile del GW.
#
# Uscita: 0 = tutto a posto, 2 = c'è qualcosa da guardare (righe ATTENZIONE), 1 = uso sbagliato.
set -uo pipefail
export PATH="$PATH:/usr/sbin:/sbin"     # sysctl, ethtool, iptables: su Debian non sono nel PATH di un utente normale

# --- valori di Torino; un plp_gw.conf accanto allo script (o PLP_GW_CONF) li cambia ---
SCHEDA_PAZIENTE=eno1; SCHEDA_SERVER=ens1; MODO=alias; IP_SERVER=10.66.2.2; GW_NOSTRO=0; RTT_BASE_MS=2
MAC_PAZIENTE=02:00:00:00:00:06; MAC_SERVER=02:00:00:00:00:01
CARTELLA_GW="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF_GW="${PLP_GW_CONF:-$CARTELLA_GW/plp_gw.conf}"
CON_CONF=0
errore_conf() { echo "[!] $CONF_GW: $*" >&2; exit 1; }
if [[ -f "$CONF_GW" ]]; then
    CON_CONF=1
    # con un plp_gw.conf le schede vanno scritte (niente ricaduta silenziosa su eno1/ens1) e i MAC di Torino non valgono
    SCHEDA_PAZIENTE=""; SCHEDA_SERVER=""; MAC_PAZIENTE=""; MAC_SERVER=""
    if grep -qU $'\r' "$CONF_GW"; then      # -U: grep per Windows altrimenti toglie \r da solo
        errore_conf "ha gli a capo di Windows. Correggi con: sed -i 's/\r\$//' $CONF_GW"
    fi
    riga_sbagliata="$(grep -nvE '^[[:space:]]*(#.*)?$|^[A-Z_][A-Z0-9_]*=[^[:space:]]*([[:space:]]+#.*)?$' "$CONF_GW" | head -n1)"
    [[ -z "$riga_sbagliata" ]] || errore_conf "riga $riga_sbagliata: si scrive NOME=valore, senza spazi (es. SCHEDA_PAZIENTE=enp3s0)"
    # shellcheck source=/dev/null
    source "$CONF_GW" || errore_conf "contiene un errore: correggilo e rilancia"
fi
ip_valido() { [[ "$1" =~ ^([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})$ ]] \
              && (( 10#${BASH_REMATCH[1]} <= 255 && 10#${BASH_REMATCH[2]} <= 255 && 10#${BASH_REMATCH[3]} <= 255 \
                    && 10#${BASH_REMATCH[4]} <= 255 )); }
[[ "$SCHEDA_PAZIENTE" =~ ^[A-Za-z0-9._@-]+$ && "$SCHEDA_SERVER" =~ ^[A-Za-z0-9._@-]+$ ]] \
    || errore_conf "SCHEDA_PAZIENTE e SCHEDA_SERVER devono essere nomi di schede (es. enp3s0)"
[[ "$SCHEDA_PAZIENTE" != "$SCHEDA_SERVER" ]] || errore_conf "SCHEDA_PAZIENTE e SCHEDA_SERVER devono essere due schede diverse"
[[ "$MODO" == alias || "$MODO" == nat ]] || errore_conf "MODO deve essere alias oppure nat, non '$MODO'"
[[ "$GW_NOSTRO" == 0 || "$GW_NOSTRO" == 1 ]] || errore_conf "GW_NOSTRO deve essere 0 oppure 1, non '$GW_NOSTRO'"
ip_valido "$IP_SERVER" || errore_conf "IP_SERVER '$IP_SERVER' non è un indirizzo IPv4"
IP_SERVER="$((10#${BASH_REMATCH[1]})).$((10#${BASH_REMATCH[2]})).$((10#${BASH_REMATCH[3]})).$((10#${BASH_REMATCH[4]}))"   # 047 -> 47
[[ "$RTT_BASE_MS" =~ ^[0-9]+(\.[0-9]+)?$ ]] || errore_conf "RTT_BASE_MS deve essere un numero di millisecondi"
if [[ "$MODO" == alias && "$IP_SERVER" != 10.66.2.2 ]]; then
    errore_conf "con MODO=alias il server IA è 10.66.2.2 (IP_SERVER=$IP_SERVER: volevi MODO=nat?)"
fi
if [[ "$MODO" == nat ]]; then
    [[ "$IP_SERVER" != 10.66.* ]] || errore_conf "con MODO=nat IP_SERVER è l'indirizzo pubblico del server (es. 192.0.2.117)"
    [[ "$GW_NOSTRO" == 1 ]] || errore_conf "MODO=nat vuole GW_NOSTRO=1 (il NAT lo mette e lo toglie questo script)"
fi

LATO_PAZIENTE=$SCHEDA_PAZIENTE;  ALIAS_PAZIENTE=10.66.1.2;  ZBOOK=10.66.1.1;     MAC_ZBOOK=$MAC_PAZIENTE
LATO_SERVER=$SCHEDA_SERVER;      ALIAS_SERVER=10.66.2.1;    SERVER=$IP_SERVER
RETE_PAZIENTE=10.66.1.0/30
PORTA=8765            # app (FRAME, MANO, GIUDIZIO), TCP: passa da netem
PORTA_SRT=1234        # video su SRT, UDP: passa da netem (dal 10/11; come i ponti senza GW dal 09/11)
PORTA_SRT_VECCHIA=8767   # la porta SRT con il GW dal 05/11 al 09/11: il suo filtro è ancora "nostro"
PORTA_OROLOGIO=8766   # PING degli orologi: connessione a parte, fuori da netem
TC=${TC:-/usr/sbin/tc}
STATO_NOSTRO="$(dirname "$CONF_GW")/.stato_gw_nostro"   # GW_NOSTRO=1: com'era il GW prima di "prepara" (accanto a plp_gw.conf)
codice=0

ok()         { echo "OK          $*"; }
attenzione() { echo "ATTENZIONE  $*"; codice=2; }
info()       { echo "            $*"; }

rimedio() {   # cosa fare se un'impostazione dell'inoltro non va: a Torino la mette 01G, su un GW nostro "prepara"
    if [[ "$GW_NOSTRO" == 1 ]]; then echo "bash gw_netem.sh prepara"; else echo "bash 01G-firewallSetup.sh (chiedi prima al responsabile del GW)"; fi
}

esadecimale() {   # $1 = IPv4: le 8 cifre esadecimali come le stampa u32 (10.66.2.2 -> 0a420202)
    local a b c d
    IFS=. read -r a b c d <<< "$1"
    printf '%02x%02x%02x%02x' "$((10#$a))" "$((10#$b))" "$((10#$c))" "$((10#$d))"   # 10#: "047" non è ottale
}

ha_alias() {   # $1 = scheda, $2 = indirizzo
    ip -4 addr show dev "$1" 2> /dev/null | grep -q " $2/"
}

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
        "$LATO_PAZIENTE") printf '%s\n' "match $(esadecimale "$ZBOOK")/ffffffff at 16" "match 00${q}0000/00ff0000 at 8" \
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
netem_plp() {   # vero solo se sulla scheda $1 c'è il netem di 02G-netem-plp.sh con il nostro filtro (di oggi o vecchio)
    $TC qdisc show dev "$1" 2> /dev/null | grep -q "^qdisc netem 30: parent 1:3" \
        && [[ "$(tipo_filtro "$1")" != altro ]]
}

parametri_netem() {   # $1 = scheda: i parametri del netem 30: (senza "limit" e "seed"), per confrontare le due schede
    $TC qdisc show dev "$1" 2> /dev/null | grep '^qdisc netem 30:' | sed -E 's/[[:space:]]+/ /g; s/.*limit [0-9]+ ?//; s/ seed [0-9]+//'
}

coda_normale() {   # vero se sulla scheda $1 c'è la coda di sempre (niente netem, prio, tbf, htb)
    [[ "$($TC qdisc show dev "$1" 2> /dev/null | head -n1)" =~ ^qdisc\ (fq_codel|mq|pfifo_fast|noqueue|fq|pfifo)\  ]]
}

togli_netem_plp() {   # solo il nostro: un'altra configurazione tc (di un altro utente?) resta dov'è
    local scheda
    for scheda in "$LATO_SERVER" "$LATO_PAZIENTE"; do
        if netem_plp "$scheda"; then
            sudo $TC qdisc del dev "$scheda" root && ok "netem PLP tolto da $scheda" \
                || attenzione "netem PLP su $scheda NON tolto: sudo $TC qdisc del dev $scheda root"
        fi
    done
}

controlla_coda() {   # $1 = scheda
    local radice parametri
    radice="$($TC qdisc show dev "$1" 2> /dev/null | head -n1)"
    if netem_plp "$1"; then
        parametri="$($TC qdisc show dev "$1" | grep '^qdisc netem 30:' | sed 's/.*limit [0-9]* *//')"
        case "$(tipo_filtro "$1")" in
            app) ok "$1: netem PLP attivo solo sull'app: TCP $PORTA e UDP $PORTA_SRT -> $parametri" ;;
            app8767) attenzione "$1: netem PLP con il filtro del 05/11-09/11, SRT su UDP $PORTA_SRT_VECCHIA: manca UDP" \
                                "$PORTA_SRT (SRT di oggi) -> $parametri. Rilancia 02G-netem-plp.sh, oppure: bash gw_netem.sh togli-netem" ;;
            tcp) attenzione "$1: netem PLP con il filtro del 04/11, solo TCP $PORTA: manca UDP $PORTA_SRT (SRT) ->" \
                            "$parametri. Rilancia 02G-netem-plp.sh, oppure: bash gw_netem.sh togli-netem" ;;
            *)   attenzione "$1: netem PLP con il filtro VECCHIO (rallenta tutto, anche i PING degli orologi) -> $parametri." \
                            "Rilancia 02G-netem-plp.sh, oppure: bash gw_netem.sh togli-netem" ;;
        esac
    elif [[ "$radice" =~ ^qdisc\ (fq_codel|mq|pfifo_fast|noqueue|fq|pfifo)\  ]]; then
        ok "$1: nessun netem (coda normale ${BASH_REMATCH[1]})"
    else
        attenzione "$1: c'è un'altra configurazione tc (di un altro utente?): '$radice'. Non la tocco: chiedi prima"
    fi
}

controlla_vicino() {   # $1 = indirizzo, $2 = scheda, $3 = MAC atteso (vuoto = non controllare), $4 = nome del PC
    local mac
    # Via la voce ARP vecchia (una voce STALE può restare per giorni): così il MAC letto è quello di adesso
    sudo ip neigh del "$1" dev "$2" > /dev/null 2>&1 || true
    ping -c 1 -W 1 "$1" > /dev/null 2>&1 || true   # il server non risponde al ping, ma all'ARP sì
    mac="$(ip neigh show "$1" dev "$2" 2> /dev/null | awk '{for (i = 1; i < NF; i++) if ($i == "lladdr") print tolower($(i + 1))}')"
    if [[ -z "$mac" ]]; then
        info "$1 ($4): non risponde ancora (normale se sul $4 l'alias non è ancora messo)"
    elif [[ -z "$3" ]]; then
        ok "$1 risponde ($4, MAC $mac: in plp_gw.conf non c'è un MAC da confrontare)"
    elif [[ "$mac" == "$3" ]]; then
        ok "$1 risponde il $4 giusto ($mac)"
    else
        attenzione "$1 lo usa un ALTRO PC (MAC $mac, il $4 è $3): fermati e avvisa"
    fi
}

# --- GW nostro (GW_NOSTRO=1): inoltro, offload, iptables. Le regole nostre hanno il commento "plp" ---
REGOLE_FORWARD=("-i $LATO_PAZIENTE -o $LATO_SERVER" "-i $LATO_SERVER -o $LATO_PAZIENTE")
REGOLA_NAT="-s $RETE_PAZIENTE -o $LATO_SERVER"
OFFLOAD=(gro gso tso)
nome_offload() {   # gro -> generic-receive-offload (come lo scrive "ethtool -k")
    case "$1" in gro) echo generic-receive-offload ;; gso) echo generic-segmentation-offload ;;
                 tso) echo tcp-segmentation-offload ;; esac
}
offload_acceso() {   # $1 = scheda, $2 = gro | gso | tso: vero se acceso
    ethtool -k "$1" 2> /dev/null | grep -E "^$(nome_offload "$2"):" | grep -q ": on"
}
ha_forward_plp() { local r; for r in "${REGOLE_FORWARD[@]}"; do sudo iptables -C FORWARD $r -m comment --comment plp -j ACCEPT 2> /dev/null || return 1; done; }
ha_nat_plp() { sudo iptables -t nat -C POSTROUTING $REGOLA_NAT -m comment --comment plp -j MASQUERADE 2> /dev/null; }
forward_libero() {   # vero se iptables non blocca l'inoltro (politica ACCEPT e niente DROP/REJECT)
    sudo iptables -S FORWARD 2> /dev/null | grep -qx -- "-P FORWARD ACCEPT" \
        && ! sudo iptables -S FORWARD 2> /dev/null | grep -qE -- "-j (DROP|REJECT)"
}

prepara_gw_nostro() {
    local scheda o
    if [[ ! -f "$STATO_NOSTRO" ]]; then          # solo la prima volta: rilanciare "prepara" non perde com'era prima
        echo "ip_forward=$(sysctl -n net.ipv4.ip_forward 2> /dev/null)" > "$STATO_NOSTRO" \
            || { attenzione "non riesco a scrivere $STATO_NOSTRO: non cambio niente"; return; }
        info "com'era il GW prima: salvato in $STATO_NOSTRO (lo usa \"chiudi\")"
    fi
    if command -v ethtool > /dev/null 2>&1; then
        for scheda in "$LATO_PAZIENTE" "$LATO_SERVER"; do   # anche una scheda nuova (plp_gw.conf cambiato fra due "prepara")
            grep -q "^offload $scheda " "$STATO_NOSTRO" && continue
            for o in "${OFFLOAD[@]}"; do
                if offload_acceso "$scheda" "$o"; then echo "offload $scheda $o on"; else echo "offload $scheda $o off"; fi
            done >> "$STATO_NOSTRO"
        done
    else
        info "ethtool assente: gli offload restano come sono (le catture possono essere meno fedeli)"
    fi
    [[ "$(sysctl -n net.ipv4.ip_forward 2> /dev/null)" == 1 ]] || sudo sysctl -q -w net.ipv4.ip_forward=1 > /dev/null \
        || attenzione "inoltro non acceso: sudo sysctl -w net.ipv4.ip_forward=1"
    if command -v ethtool > /dev/null 2>&1; then
        for scheda in "$LATO_PAZIENTE" "$LATO_SERVER"; do
            sudo ethtool -K "$scheda" gro off gso off tso off > /dev/null 2>&1 || true   # alcune schede non lo permettono
        done
    fi
    if ! forward_libero && ! ha_forward_plp; then
        local r
        for r in "${REGOLE_FORWARD[@]}"; do
            sudo iptables -I FORWARD 1 $r -m comment --comment plp -j ACCEPT \
                || attenzione "regola iptables non messa: sudo iptables -I FORWARD 1 $r -j ACCEPT"
        done
    fi
    if [[ "$MODO" == nat ]] && ! ha_nat_plp; then
        sudo iptables -t nat -A POSTROUTING $REGOLA_NAT -m comment --comment plp -j MASQUERADE \
            || attenzione "NAT non messo: sudo iptables -t nat -A POSTROUTING $REGOLA_NAT -j MASQUERADE"
    fi
}

togli_regole_plp() {   # $1 = tabella, $2 = catena: tutte le regole con il commento "plp", anche se le schede sono cambiate
    local regola
    sudo iptables -t "$1" -S "$2" 2> /dev/null | grep -- '--comment plp' | sed 's/^-A /-D /' | while read -r regola; do
        sudo iptables -t "$1" $regola || attenzione "regola non tolta: sudo iptables -t $1 $regola"
    done
}

chiudi_gw_nostro() {
    local chiave scheda o valore
    togli_regole_plp filter FORWARD
    togli_regole_plp nat POSTROUTING
    if sudo iptables -t filter -S FORWARD 2> /dev/null | grep -q -- '--comment plp' \
       || sudo iptables -t nat -S POSTROUTING 2> /dev/null | grep -q -- '--comment plp'; then
        attenzione "restano regole iptables plp: sudo iptables -S FORWARD; sudo iptables -t nat -S POSTROUTING"
    fi
    if [[ ! -f "$STATO_NOSTRO" ]]; then
        info "nessun $STATO_NOSTRO: inoltro e offload restano come sono"
        return
    fi
    while read -r chiave scheda o valore; do
        case "$chiave" in
            ip_forward=0) sudo sysctl -q -w net.ipv4.ip_forward=0 > /dev/null && ok "inoltro rimesso spento, com'era" ;;
            offload) [[ "$valore" == on ]] && sudo ethtool -K "$scheda" "$o" on > /dev/null 2>&1 ;;
        esac
    done < "$STATO_NOSTRO"
    rm -f "$STATO_NOSTRO" && ok "GW rimesso com'era prima di \"prepara\" (inoltro, offload, regole iptables plp)"
}

controlla() {
    local scheda opzione valore tutte una peggiore usa_ethtool=1 uscita
    [[ "$CON_CONF" == 1 ]] && info "impostazioni da $CONF_GW: schede $LATO_PAZIENTE (PC paziente) e $LATO_SERVER" \
                                   "(server), MODO=$MODO, server IA $SERVER, GW_NOSTRO=$GW_NOSTRO"
    ha_alias "$LATO_PAZIENTE" "$ALIAS_PAZIENTE" && ok "alias $ALIAS_PAZIENTE su $LATO_PAZIENTE" \
        || attenzione "manca l'alias $ALIAS_PAZIENTE su $LATO_PAZIENTE: bash gw_netem.sh prepara"
    if [[ "$MODO" == alias ]]; then
        ha_alias "$LATO_SERVER" "$ALIAS_SERVER" && ok "alias $ALIAS_SERVER su $LATO_SERVER" \
            || attenzione "manca l'alias $ALIAS_SERVER su $LATO_SERVER: bash gw_netem.sh prepara"
    else
        uscita="$(ip -4 route get "$SERVER" 2> /dev/null | grep -oE ' dev [^ ]+' | head -n1 | sed 's/ dev //')"
        [[ "$uscita" == "$LATO_SERVER" ]] && ok "verso il server $SERVER il GW esce da $LATO_SERVER" \
            || attenzione "verso il server $SERVER il GW esce da '${uscita:-?}' e non da $LATO_SERVER: correggi SCHEDA_SERVER in plp_gw.conf"
    fi
    for opzione in net.ipv4.ip_forward=1 net.ipv4.conf.all.arp_ignore=1 net.ipv4.conf.all.arp_announce=2; do
        if [[ "$GW_NOSTRO" == 1 && "$opzione" == *arp_* ]]; then continue; fi   # servono solo a Torino (due schede sulla stessa LAN)
        valore="$(sysctl -n "${opzione%=*}" 2> /dev/null)"
        [[ "$valore" == "${opzione#*=}" ]] && ok "${opzione%=*} = $valore" \
            || attenzione "${opzione%=*} = ${valore:-?} invece di ${opzione#*=}: GW riavviato? -> $(rimedio)"
    done
    # rp_filter rigido (1) su una scheda scarta le richieste che arrivano da .117/.90: il kernel usa il più alto tra "all" e la scheda
    tutte="$(sysctl -n net.ipv4.conf.all.rp_filter 2> /dev/null)"
    for scheda in "$LATO_PAZIENTE" "$LATO_SERVER"; do
        una="$(sysctl -n "net.ipv4.conf.$scheda.rp_filter" 2> /dev/null)"
        [[ "$tutte" =~ ^[0-9]+$ ]] || tutte=0
        [[ "$una" =~ ^[0-9]+$ ]] || una=0
        peggiore=$(( tutte > una ? tutte : una ))
        if [[ $peggiore -eq 1 && "$GW_NOSTRO" == 1 ]]; then
            ok "$scheda: rp_filter = 1 (su cavi dedicati non blocca: ogni lato ha la sua scheda)"
        elif [[ $peggiore -eq 1 ]]; then attenzione "rp_filter rigido su $scheda: -> bash 01G-firewallSetup.sh (chiedi prima al responsabile del GW)"
        else ok "$scheda: rp_filter = $peggiore (non blocca)"; fi
    done
    if forward_libero; then
        ok "iptables lascia passare l'inoltro"
    elif [[ "$GW_NOSTRO" == 1 ]] && ha_forward_plp; then
        ok "iptables: le nostre regole (plp) lasciano passare l'inoltro fra $LATO_PAZIENTE e $LATO_SERVER"
    elif [[ "$GW_NOSTRO" == 1 ]]; then
        attenzione "iptables può bloccare l'inoltro: bash gw_netem.sh prepara (mette due regole ACCEPT \"plp\")"
    else
        attenzione "iptables può bloccare l'inoltro: sudo iptables -S FORWARD (01G lo svuota)"
    fi
    if [[ "$MODO" == nat ]]; then
        ha_nat_plp && ok "NAT: 10.66.1.1 esce su $LATO_SERVER con l'indirizzo del GW" \
            || attenzione "manca il NAT verso $LATO_SERVER: bash gw_netem.sh prepara"
    fi
    command -v ethtool > /dev/null 2>&1 || { info "ethtool assente: offload non controllati"; usa_ethtool=0; }
    for scheda in "$LATO_PAZIENTE" "$LATO_SERVER"; do
        if [[ $usa_ethtool -eq 1 ]]; then
            if ethtool -k "$scheda" 2> /dev/null \
               | grep -E "^(generic-receive-offload|tcp-segmentation-offload|generic-segmentation-offload):" | grep -q ": on"; then
                attenzione "$scheda: offload accesi (catture meno fedeli): GW riavviato? -> $(rimedio)"
            else
                ok "$scheda: offload spenti"
            fi
        fi
        controlla_coda "$scheda"
    done
    if [[ "$MODO" == alias ]]; then
        controlla_vicino "$SERVER" "$LATO_SERVER" "$MAC_SERVER" "server"
    else
        info "server IA lontano ($SERVER, via Internet): si controlla con \"bash gw_netem.sh prova\""
    fi
    controlla_vicino "$ZBOOK" "$LATO_PAZIENTE" "$MAC_ZBOOK" "ZBOOK"
}

schede() {   # le schede del GW, per scegliere SCHEDA_PAZIENTE e SCHEDA_SERVER
    local percorso nome stato cavo mac indirizzi
    echo "Schede di rete di questo GW (cavo: 1 = collegato). Stacca e riattacca un cavo e rilancia: la scheda che"
    echo "cambia è quella del cavo."
    printf '  %-16s %-6s %-5s %-19s %s\n' scheda stato cavo MAC "indirizzi IPv4"
    for percorso in /sys/class/net/*; do
        nome="$(basename "$percorso")"
        [[ "$nome" == lo ]] && continue
        stato="$(cat "$percorso/operstate" 2> /dev/null || echo ?)"
        cavo="$(cat "$percorso/carrier" 2> /dev/null || echo ?)"
        mac="$(cat "$percorso/address" 2> /dev/null || echo ?)"
        indirizzi="$(ip -4 -o addr show dev "$nome" 2> /dev/null | awk '{print $4}' | paste -sd ' ' -)"
        printf '  %-16s %-6s %-5s %-19s %s\n' "$nome" "$stato" "$cavo" "$mac" "${indirizzi:--}"
    done
    echo "Strada di default (Internet): $(ip -4 route show default 2> /dev/null | head -n1)"
    echo "Verso il server di Torino:    $(ip -4 route get 192.0.2.117 2> /dev/null | head -n1)"
    if [[ "$CON_CONF" == 1 ]]; then echo "Oggi in $CONF_GW: SCHEDA_PAZIENTE=$LATO_PAZIENTE SCHEDA_SERVER=$LATO_SERVER MODO=$MODO IP_SERVER=$SERVER GW_NOSTRO=$GW_NOSTRO"
    else echo "Nessun plp_gw.conf in $CARTELLA_GW: valgono le schede di Torino (eno1 verso il PC paziente, ens1 verso il server)"; fi
}

in_us() {   # $1 = numero come lo scrive tc (10, 10.5), $2 = unità (ns, us, ms, s): microsecondi interi
    local intero="${1%%.*}" decimali="" fattore
    [[ "$1" == *.* ]] && decimali="${1#*.}"
    case "$2" in us) fattore=1 ;; ms) fattore=1000 ;; s) fattore=1000000 ;; *) echo 0; return ;; esac
    decimali="${decimali}000000"
    echo $(( 10#${intero:-0} * fattore + 10#${decimali:0:6} * fattore / 1000000 ))
}

in_ms() {   # microsecondi -> "12,3" (con il segno se negativo)
    local us=$1 segno=""
    if (( us < 0 )); then segno="-"; us=$(( -us )); fi
    printf '%s%d,%d' "$segno" $((us / 1000)) $((us % 1000 / 100))
}

mediana() {   # numeri interi -> quello di mezzo (niente se non ce ne sono)
    local ordinati
    [[ $# -eq 0 ]] && return
    mapfile -t ordinati < <(printf '%s\n' "$@" | sort -n)
    echo "${ordinati[$(( ($# - 1) / 2 ))]}"
}

testo_ms() {   # microsecondi (anche vuoto) -> "1,2 ms" oppure "-"
    if [[ -n "${1:-}" ]]; then echo "$(in_ms "$1") ms"; else echo "-"; fi
}

apri_tcp_us() {   # $1 = porta: µs per aprire una connessione TCP verso il server IA (niente se non si apre in 3 s)
    # EPOCHREALTIME = secondi con 6 decimali; il separatore (punto o virgola) dipende dalla lingua
    timeout 3 bash -c 's=$EPOCHREALTIME; exec 3<>/dev/tcp/'"$SERVER/$1"' || exit 1; e=$EPOCHREALTIME
                       echo $(( 10#${e//[.,]/} - 10#${s//[.,]/} ))' 2> /dev/null
}

netem_ens1() {   # "ritardo jitter" in µs del netem sul lato server ("0 0" se non c'è ritardo, per esempio solo perdita)
    local riga re='delay ([0-9.]+)(ns|us|ms|s)( ([0-9.]+)(ns|us|ms|s))?'
    riga="$($TC qdisc show dev "$LATO_SERVER" 2> /dev/null | grep '^qdisc netem 30:' | sed -E 's/[[:space:]]+/ /g')"
    if [[ "$riga" =~ $re ]]; then
        echo "$(in_us "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}") $(in_us "${BASH_REMATCH[4]:-0}" "${BASH_REMATCH[5]:-us}")"
    else
        echo "0 0"
    fi
}

margine_base_us() {   # tolleranza minima del confronto fra le due porte: 1 ms, oppure il 10 % dell'RTT di base se è
    # più grande (MODO nat via Internet: il jitter vero della rete; a Torino RTT_BASE_MS=2 -> resta 1 ms)
    local base
    base=$(( $(in_us "$RTT_BASE_MS" ms) / 10 ))
    (( base > 1000 )) && echo "$base" || echo 1000
}

verdetto() {   # $1, $2 = mediana (µs) della porta dell'app e di quella degli orologi; vuota = la porta non si apre
    local differenza ritardo jitter margine minimo
    minimo="$(margine_base_us)"
    if [[ -z "$1" ]]; then
        if [[ "$MODO" == alias ]]; then
            attenzione "VERDETTO: la porta $PORTA non si apre: server IA acceso? alias $SERVER sul server?"
        else
            attenzione "VERDETTO: la porta $PORTA di $SERVER non si apre: server IA acceso? La rete di qui lascia uscire la porta $PORTA?"
        fi
        return
    fi
    if [[ -z "$2" ]]; then
        attenzione "VERDETTO: la porta $PORTA_OROLOGIO (orologi) è chiusa: il server IA non è partito con il codice" \
                   "nuovo, o un firewall la blocca. Non posso confrontare le due porte"; return
    fi
    differenza=$(( $1 - $2 ))
    if ! netem_plp "$LATO_SERVER"; then
        if ! coda_normale "$LATO_SERVER"; then
            attenzione "VERDETTO: su $LATO_SERVER c'è un'altra configurazione tc (di un altro utente?): il confronto non vale"
        elif (( differenza >= -minimo && differenza <= minimo )); then
            ok "VERDETTO: nessun netem, le due porte rispondono uguali (differenza $(in_ms "$differenza") ms)"
        else
            attenzione "VERDETTO: nessun netem, ma le due porte differiscono di $(in_ms "$differenza") ms: ripeti la prova"
        fi
        return
    fi
    case "$(tipo_filtro "$LATO_SERVER")" in
        vecchio) attenzione "VERDETTO: netem con il filtro VECCHIO: rallenta anche la $PORTA_OROLOGIO e i PING." \
                            "Rilancia 02G-netem-plp.sh"
                 return ;;
        tcp)     attenzione "VERDETTO: netem senza la parte UDP $PORTA_SRT (SRT): rilancia 02G-netem-plp.sh"
                 return ;;
        app8767) attenzione "VERDETTO: netem con SRT ancora su UDP $PORTA_SRT_VECCHIA (filtro del 05/11-09/11), non su" \
                            "$PORTA_SRT: rilancia 02G-netem-plp.sh"
                 return ;;
    esac
    read -r ritardo jitter < <(netem_ens1)
    margine=$(( ritardo / 10 ))
    (( margine < minimo )) && margine=$minimo
    (( 2 * jitter > margine )) && margine=$(( 2 * jitter ))
    info "netem su $LATO_SERVER: la $PORTA deve essere circa $(in_ms "$ritardo") ms più lenta della $PORTA_OROLOGIO" \
         "(± $(in_ms "$margine") ms)"
    if (( differenza < ritardo - margine || differenza > ritardo + margine )); then
        attenzione "VERDETTO: la $PORTA è $(in_ms "$differenza") ms più lenta della $PORTA_OROLOGIO invece di circa" \
                   "$(in_ms "$ritardo") ms: NON misurare, manda uno screenshot"
    elif ! netem_plp "$LATO_PAZIENTE" || [[ "$(tipo_filtro "$LATO_PAZIENTE")" != app ]] \
         || [[ "$(parametri_netem "$LATO_PAZIENTE")" != "$(parametri_netem "$LATO_SERVER")" ]]; then
        # la prova dal GW passa solo dal lato server: il lato del PC si controlla dalle impostazioni
        attenzione "VERDETTO: su $LATO_SERVER va bene, ma su $LATO_PAZIENTE (verso il PC) netem non è messo come su" \
                   "$LATO_SERVER (filtro o parametri diversi): rilancia 02G-netem-plp.sh"
    elif (( ritardo == 0 )); then
        ok "VERDETTO: netem senza ritardo (solo perdita), solo sulla porta $PORTA: le due porte rispondono uguali"
    else
        ok "VERDETTO: netem rallenta solo l'app: la $PORTA è $(in_ms "$differenza") ms più lenta," \
           "la $PORTA_OROLOGIO (orologi) no"
    fi
}

prova() {
    local i us app=() orologio=() testo_app testo_orologio chiusa=0
    if [[ -z "${EPOCHREALTIME:-}" ]]; then attenzione "serve bash 5 per misurare i tempi: bash --version"; return; fi
    echo "Apertura TCP dal GW verso il server IA $SERVER, 5 volte per porta" \
         "(il server IA scrive un innocuo 'opening handshake failed'):"
    printf '          %-24s %s\n' "porta $PORTA (app)" "porta $PORTA_OROLOGIO (orologi)"
    for i in 1 2 3 4 5; do
        us="$(apri_tcp_us "$PORTA")"
        if [[ "$us" =~ ^[0-9]+$ ]]; then app+=("$us"); testo_app="$(in_ms "$us") ms"; else testo_app="non si apre"; fi
        testo_orologio="-"
        if [[ $chiusa -eq 0 ]]; then
            us="$(apri_tcp_us "$PORTA_OROLOGIO")"
            if [[ "$us" =~ ^[0-9]+$ ]]; then
                orologio+=("$us"); testo_orologio="$(in_ms "$us") ms"
            else
                testo_orologio="non si apre"
                [[ ${#orologio[@]} -eq 0 ]] && chiusa=1     # chiusa al primo tentativo: inutile riprovare
            fi
        fi
        printf '  %d)      %-24s %s\n' "$i" "$testo_app" "$testo_orologio"
        sleep 0.2
    done
    printf '  mediana %-24s %s\n' "$(testo_ms "$(mediana "${app[@]}")")" "$(testo_ms "$(mediana "${orologio[@]}")")"
    if (( ${#app[@]} > 0 && ${#app[@]} < 5 )); then
        attenzione "porta $PORTA: $(( 5 - ${#app[@]} )) aperture su 5 non riuscite"
    fi
    if (( ${#orologio[@]} > 0 && ${#orologio[@]} < 5 )); then
        attenzione "porta $PORTA_OROLOGIO: $(( 5 - ${#orologio[@]} )) aperture su 5 non riuscite"
    fi
    verdetto "$(mediana "${app[@]}")" "$(mediana "${orologio[@]}")"
}

case "${1:-}" in
    prepara)
        sudo -v || exit 1
        [[ "$GW_NOSTRO" == 1 ]] && prepara_gw_nostro
        ha_alias "$LATO_PAZIENTE" "$ALIAS_PAZIENTE" || sudo ip addr add "$ALIAS_PAZIENTE/30" dev "$LATO_PAZIENTE"
        if [[ "$MODO" == alias ]]; then
            ha_alias "$LATO_SERVER" "$ALIAS_SERVER" || sudo ip addr add "$ALIAS_SERVER/30" dev "$LATO_SERVER"
        fi
        togli_netem_plp
        controlla ;;
    stato)
        controlla ;;
    prova)
        prova ;;
    schede)
        schede
        exit 0 ;;
    togli-netem)
        sudo -v || exit 1
        togli_netem_plp
        controlla_coda "$LATO_PAZIENTE"
        controlla_coda "$LATO_SERVER" ;;
    chiudi)
        sudo -v || exit 1
        togli_netem_plp
        # Collegati con ssh proprio su 10.66.1.2 (quando il PC paziente comanda il GW dal cavo)? Togliere quell'alias
        # adesso taglierebbe questa finestra prima del riepilogo: si toglie per ultimo, 3 secondi dopo.
        alias_dopo=0
        [[ " ${SSH_CONNECTION:-} " == *" $ALIAS_PAZIENTE "* ]] && ha_alias "$LATO_PAZIENTE" "$ALIAS_PAZIENTE" && alias_dopo=1
        if [[ $alias_dopo -eq 0 ]] && ha_alias "$LATO_PAZIENTE" "$ALIAS_PAZIENTE"; then
            sudo ip addr del "$ALIAS_PAZIENTE/30" dev "$LATO_PAZIENTE" && ok "alias $ALIAS_PAZIENTE tolto"
        fi
        if ha_alias "$LATO_SERVER" "$ALIAS_SERVER"; then
            sudo ip addr del "$ALIAS_SERVER/30" dev "$LATO_SERVER" && ok "alias $ALIAS_SERVER tolto"
        fi
        [[ "$GW_NOSTRO" == 1 ]] && chiudi_gw_nostro
        controlla_coda "$LATO_PAZIENTE"
        controlla_coda "$LATO_SERVER"
        if [[ $alias_dopo -eq 1 ]]; then
            nohup bash -c "sleep 3; sudo -n ip addr del $ALIAS_PAZIENTE/30 dev $LATO_PAZIENTE" > /dev/null 2>&1 &
            ok "alias $ALIAS_PAZIENTE: si toglie fra 3 secondi; questa finestra ssh si blocca, è normale: chiudetela"
        fi
        if { [[ $alias_dopo -eq 0 ]] && ha_alias "$LATO_PAZIENTE" "$ALIAS_PAZIENTE"; } || ha_alias "$LATO_SERVER" "$ALIAS_SERVER"; then
            attenzione "un alias 10.66 è rimasto: ip -br -4 addr"
        elif [[ "$GW_NOSTRO" == 1 ]]; then
            ok "GW richiuso"
        else
            ok "GW richiuso (le impostazioni di 01G restano com'erano)"
        fi ;;
    *)
        echo "Uso: bash $0 prepara | stato | prova | togli-netem | chiudi | schede" >&2
        exit 1 ;;
esac
if [[ $codice -eq 0 ]]; then echo "=== TUTTO A POSTO ==="; else echo "=== C'È QUALCOSA DA GUARDARE (righe ATTENZIONE) ==="; fi
exit $codice
