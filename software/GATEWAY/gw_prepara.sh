#!/usr/bin/env bash
# GW_PREPARA.SH - Fa passare dal gateway il traffico ZBook <-> server ("piano B")
# ===============================================================================
# Va lanciato SUL GATEWAY (Linux, utente gwuser), dopo gw_controllo.sh. Cambia, in modo
# TEMPORANEO (niente file di configurazione: tutto sparisce con un riavvio):
#   - net.ipv4.ip_forward = 1               inoltro tra le due schede acceso
#   - arp_ignore = 1, arp_announce = 2      ogni scheda risponde solo per il suo indirizzo
#   - send_redirects = 0                    niente "scorciatoie" suggerite a ZBook e server
#   - rotta <ip_zbook>/32 su <scheda_lato_paziente>, rotta <ip_server>/32 su <scheda_lato_server>
#   - solo se il firewall può bloccare l'inoltro: due regole ACCEPT, solo ZBook <-> server
# Prima salva lo stato di partenza in ~/stato_iniziale_<data_ora>.txt: gw_ripristina.sh
# rimette tutto esattamente com'era. Si può lanciare più volte: rifà solo quello che
# manca e tiene lo stato di partenza della prima volta.
#
# Uso:
#   bash gw_prepara.sh [scheda_lato_paziente] [scheda_lato_server] [ip_zbook] [ip_server]
#   bash gw_prepara.sh eno1 ens1 192.0.2.90 192.0.2.117
#
# Codice di uscita: 0 = fatto e controllato; 1 = errore (lo stato di partenza, se già
# salvato, resta: per tornare indietro, bash gw_ripristina.sh).
# Chiede una volta la password di sudo: la scrivi tu, non viene salvata da nessuna parte.
set -euo pipefail

lato_paziente="${1:-eno1}"
lato_server="${2:-ens1}"
ip_zbook="${3:-192.0.2.90}"
ip_server="${4:-192.0.2.117}"
reti="${GW_SYS_NET:-/sys/class/net}"          # cambia solo nei controlli automatici
puntatore="$HOME/.gw_preparazione_attiva"     # quale file di stato è quello attivo
export PATH="$PATH:/usr/sbin:/sbin"

for scheda in "$lato_paziente" "$lato_server"; do
    if [[ ! "$scheda" =~ ^[A-Za-z0-9_-]{1,15}$ || ! -e "$reti/$scheda" ]]; then
        echo "La scheda '$scheda' non esiste. Schede presenti: $(ls "$reti" 2> /dev/null | tr '\n' ' ')" >&2
        exit 1
    fi
done
for indirizzo in "$ip_zbook" "$ip_server"; do
    if [[ ! "$indirizzo" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]; then
        echo "Indirizzo non valido: '$indirizzo'" >&2
        exit 1
    fi
done
if [[ "$lato_paziente" == "$lato_server" || "$ip_zbook" == "$ip_server" ]]; then
    echo "Le due schede e i due indirizzi devono essere diversi" >&2
    exit 1
fi
for programma in ip sysctl; do
    if ! command -v "$programma" > /dev/null; then
        echo "$programma non è installato su questo computer" >&2
        exit 1
    fi
done

chiavi=(net.ipv4.ip_forward net.ipv4.conf.all.arp_ignore net.ipv4.conf.all.arp_announce
        net.ipv4.conf.all.send_redirects "net.ipv4.conf.$lato_paziente.send_redirects"
        "net.ipv4.conf.$lato_server.send_redirects" net.ipv4.conf.all.rp_filter
        "net.ipv4.conf.$lato_paziente.rp_filter" "net.ipv4.conf.$lato_server.rp_filter")
parametri="PARAMETRI $lato_paziente $lato_server $ip_zbook $ip_server"

tipo_coda() {   # la coda principale (root) di una scheda: fq_codel, mq, noqueue, netem...
    local tipo
    tipo="$(tc qdisc show dev "$1" 2> /dev/null | awk '/ root / {print $2; exit}' || true)"
    echo "${tipo:-?}"
}

regole_forward() {   # la catena FORWARD come la scrive iptables -S ("" senza iptables)
    if command -v iptables > /dev/null; then
        sudo -n iptables -S FORWARD 2> /dev/null || true
    fi
}

politica_forward() {   # ACCEPT, DROP...; "assente" senza iptables
    if ! command -v iptables > /dev/null; then
        echo assente
        return
    fi
    local politica
    politica="$(regole_forward | awk '$1 == "-P" {print $3; exit}')"
    echo "${politica:-sconosciuta}"
}

rotta() {   # la rotta /32 verso $1, se c'è ("" se no)
    ip route show exact "$1/32" 2> /dev/null || true
}

salva_stato() {   # stampa lo stato di partenza, una riga per valore (lo legge gw_ripristina.sh)
    local chiave valore scheda indirizzo
    echo "# GW_STATO 1"
    echo "# Stato del gateway prima di gw_prepara.sh: lo legge gw_ripristina.sh. Non modificarlo a mano."
    echo "# creato $(date --iso-8601=seconds) da $(id -un) su $(hostname)"
    echo "$parametri"
    for chiave in "${chiavi[@]}"; do
        valore="$(sysctl -n "$chiave")" || return 1
        if [[ ! "$valore" =~ ^[0-9]+$ ]]; then
            echo "Valore inatteso per $chiave: '$valore'" >&2
            return 1
        fi
        echo "SYSCTL $chiave $valore"
    done
    for scheda in "$lato_paziente" "$lato_server"; do
        echo "QDISC $scheda $(tipo_coda "$scheda")"
    done
    echo "POLITICA_FORWARD $(politica_forward)"
    for indirizzo in "$ip_zbook" "$ip_server"; do
        if [[ -n "$(rotta "$indirizzo")" ]]; then
            echo "ROTTA_PRIMA $indirizzo/32 presente"
        else
            echo "ROTTA_PRIMA $indirizzo/32 assente"
        fi
    done
}

aggiunto() {   # annota nello stato ciò che questo script ha aggiunto (una volta sola)
    grep -qxF "AGGIUNTO $*" "$stato" || echo "AGGIUNTO $*" >> "$stato"
}

imposta() {   # $1 = chiave, $2 = valore voluto
    local adesso
    adesso="$(sysctl -n "$1")"
    if [[ "$adesso" == "$2" ]]; then
        echo "  $1 = $2 (era già così)"
        return
    fi
    if ! sudo -n sysctl -w "$1=$2" > /dev/null; then
        echo "Non riesco a mettere $1 a $2" >&2
        exit 1
    fi
    echo "  $1: $adesso -> $2"
}

metti_rotta() {   # $1 = indirizzo, $2 = scheda da cui deve uscire
    local riga
    riga="$(rotta "$1")"
    if [[ -z "$riga" ]]; then
        if ! sudo -n ip route add "$1/32" dev "$2"; then
            echo "Non riesco ad aggiungere la rotta $1/32 su $2" >&2
            exit 1
        fi
        aggiunto ROTTA "$1/32" "$2"
        echo "  rotta $1/32 su $2: aggiunta"
    elif [[ " $riga " == *" dev $2 "* ]]; then
        echo "  rotta $1/32 su $2: c'era già"
    else
        echo "C'è già una rotta verso $1 che non esce da $2: $riga" >&2
        echo "Non la tocco: guardala con il prof." >&2
        exit 1
    fi
}

apri_forward() {   # $1 = da, $2 = a
    if sudo -n iptables -C FORWARD -s "$1" -d "$2" -j ACCEPT 2> /dev/null; then
        echo "  firewall: inoltro $1 -> $2 già permesso"
        return
    fi
    if ! sudo -n iptables -I FORWARD 1 -s "$1" -d "$2" -j ACCEPT; then
        echo "Non riesco ad aprire il firewall per $1 -> $2" >&2
        exit 1
    fi
    aggiunto FORWARD "$1" "$2"
    echo "  firewall: inoltro $1 -> $2 permesso"
}

echo "Serve la password di sudo (la scrivi tu, non viene salvata)."
sudo -v

# Lo stato di partenza: quello della preparazione ancora attiva, oppure uno nuovo
stato=""
if [[ -f "$puntatore" ]]; then
    precedente="$(head -n1 "$puntatore")"
    if [[ -f "$precedente" ]] && ! grep -q '^RIPRISTINATO ' "$precedente"; then
        stato="$precedente"
    fi
fi
if [[ -n "$stato" ]]; then
    if ! grep -qxF "$parametri" "$stato"; then
        echo "C'è già una preparazione attiva con altri parametri ($stato)." >&2
        echo "Prima rimetti tutto com'era: bash gw_ripristina.sh" >&2
        exit 1
    fi
    echo "Preparazione già fatta: tengo lo stato di partenza di allora ($stato) e rifaccio solo quello che manca."
else
    stato="$HOME/stato_iniziale_$(date +%Y%m%d_%H%M%S).txt"
    if ! salva_stato > "$stato.tmp"; then
        rm -f "$stato.tmp"
        echo "Non riesco a leggere lo stato del gateway: non ho cambiato niente." >&2
        exit 1
    fi
    mv "$stato.tmp" "$stato"
    echo "$stato" > "$puntatore"
    echo "Stato di partenza salvato in $stato"
fi
finito=0
trap '(( finito )) || echo "Preparazione rimasta a metà. Per tornare indietro: bash gw_ripristina.sh" >&2' EXIT

echo "Impostazioni del kernel (temporanee):"
imposta net.ipv4.ip_forward 1
imposta net.ipv4.conf.all.arp_ignore 1
imposta net.ipv4.conf.all.arp_announce 2
imposta net.ipv4.conf.all.send_redirects 0
imposta "net.ipv4.conf.$lato_paziente.send_redirects" 0
imposta "net.ipv4.conf.$lato_server.send_redirects" 0

echo "Rotte:"
metti_rotta "$ip_zbook" "$lato_paziente"
metti_rotta "$ip_server" "$lato_server"

echo "Firewall:"
politica="$(politica_forward)"
if [[ "$politica" == "assente" ]]; then
    echo "  iptables non c'è"
    if command -v nft > /dev/null; then
        echo "  ATTENZIONE: c'è nftables. Se l'inoltro resta bloccato servono regole a mano (rischi, F3)."
    fi
else
    # regole che possono bloccare: DROP, REJECT o salti in altre catene (ufw, docker, firewalld)
    altre="$(regole_forward | grep -E -- "^-A FORWARD .*-j " | grep -vE -- "-j (ACCEPT|LOG|RETURN)( |$)" || true)"
    if [[ "$politica" != "ACCEPT" || -n "$altre" ]]; then
        apri_forward "$ip_zbook" "$ip_server"
        apri_forward "$ip_server" "$ip_zbook"
    else
        echo "  l'inoltro non è bloccato (FORWARD ACCEPT, nessuna regola che blocca): non aggiungo niente"
    fi
fi

echo "Controllo:"
errori=0
for coppia in "$ip_zbook $lato_paziente" "$ip_server $lato_server"; do
    read -r indirizzo scheda <<< "$coppia"
    strada="$(ip route get "$indirizzo" 2> /dev/null | head -n1 || true)"
    if [[ " $strada " == *" dev $scheda "* ]]; then
        echo "  OK  $strada"
    else
        echo "  NO  verso $indirizzo: '$strada' (doveva uscire da $scheda)" >&2
        errori=1
    fi
done
if [[ "$(sysctl -n net.ipv4.ip_forward)" == "1" ]]; then
    echo "  OK  inoltro acceso"
else
    echo "  NO  inoltro spento" >&2
    errori=1
fi
if (( errori )); then
    echo "Qualcosa non va (vedi sopra)." >&2
    exit 1
fi

indirizzo_di() {   # l'indirizzo IPv4 di una scheda, senza /26
    ip -br -4 addr show dev "$1" 2> /dev/null | awk '{print $3}' | cut -d/ -f1 || true
}
via_paziente="$(indirizzo_di "$lato_paziente")"
via_server="$(indirizzo_di "$lato_server")"
echo
echo "Fatto: il gateway inoltra tra $lato_paziente e $lato_server."
echo "Ora, in PowerShell come amministratore:"
echo "  ZBook:   netsh interface ip delete arpcache"
echo "           route add $ip_server mask 255.255.255.255 ${via_paziente:-<indirizzo di $lato_paziente>}"
echo "  server:  netsh interface ip delete arpcache"
echo "           route add $ip_zbook mask 255.255.255.255 ${via_server:-<indirizzo di $lato_server>}"
echo "Per rimettere tutto com'era (a fine giornata):  bash gw_ripristina.sh"
echo "(stato di partenza in $stato)"
finito=1
