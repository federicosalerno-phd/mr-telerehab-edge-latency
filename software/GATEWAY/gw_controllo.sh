#!/usr/bin/env bash
# GW_CONTROLLO.SH - Controllo del gateway prima delle misure (SOLA LETTURA)
# ========================================================================
# Va lanciato SUL GATEWAY (Linux, utente gwuser), prima di gw_prepara.sh. Non cambia
# niente: legge schede, rotte, impostazioni del kernel, firewall, code di rete (tc),
# programmi, disco e orologio, e alla fine scrive un elenco OK / ATTENZIONE.
# Per ogni ATTENZIONE: plan/rischi_gateway_20261026.md.
#
# Uso:
#   bash gw_controllo.sh [scheda_lato_paziente] [scheda_lato_server] [ip_zbook] [ip_server]
#   bash gw_controllo.sh eno1 ens1 192.0.2.90 192.0.2.117
#
# Codice di uscita: 0 = tutto OK; 2 = almeno un ATTENZIONE; 1 = parametri sbagliati.
# Chiede una volta la password di sudo (serve per leggere il firewall): la scrivi tu,
# non viene salvata da nessuna parte. Senza sudo salta solo quei controlli.
set -euo pipefail

lato_paziente="${1:-eno1}"
lato_server="${2:-ens1}"
ip_zbook="${3:-192.0.2.90}"
ip_server="${4:-192.0.2.117}"
reti="${GW_SYS_NET:-/sys/class/net}"          # cambia solo nei controlli automatici
puntatore="$HOME/.gw_preparazione_attiva"     # scritto da gw_prepara.sh
export PATH="$PATH:/usr/sbin:/sbin"

for scheda in "$lato_paziente" "$lato_server"; do
    if [[ ! "$scheda" =~ ^[A-Za-z0-9_-]{1,15}$ ]]; then
        echo "Nome di scheda non valido: '$scheda'" >&2
        exit 1
    fi
done
for indirizzo in "$ip_zbook" "$ip_server"; do
    if [[ ! "$indirizzo" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]; then
        echo "Indirizzo non valido: '$indirizzo'" >&2
        exit 1
    fi
done

esiti=()
ok()         { esiti+=("OK          $*"); }
attenzione() { esiti+=("ATTENZIONE  $*"); }
titolo()     { echo; echo "=== $* ==="; }

titolo "Chi e dove"
echo "utente: $(id -un)   computer: $(hostname)"
grep -m1 '^PRETTY_NAME=' /etc/os-release 2> /dev/null | cut -d= -f2- | tr -d '"' || uname -sr
echo "acceso da: $(uptime -p 2> /dev/null || echo '?')"
echo "collegati adesso (serve almeno un login sul PC stesso, se no ens1 resta spenta):"
who 2> /dev/null || true

titolo "Schede di rete"
ip -br addr 2> /dev/null || true
ip -br link 2> /dev/null || true
for scheda in "$lato_paziente" "$lato_server"; do
    if [[ ! -e "$reti/$scheda" ]]; then
        attenzione "la scheda $scheda non esiste (schede presenti: $(ls "$reti" 2> /dev/null | tr '\n' ' '))"
        continue
    fi
    stato="$(cat "$reti/$scheda/operstate" 2> /dev/null || echo '?')"
    velocita="$(cat "$reti/$scheda/speed" 2> /dev/null || echo '?')"
    duplex="$(cat "$reti/$scheda/duplex" 2> /dev/null || echo '?')"
    indirizzo="$(ip -br -4 addr show dev "$scheda" 2> /dev/null | awk '{print $3}' || true)"
    echo "$scheda: stato $stato, MAC $(cat "$reti/$scheda/address" 2> /dev/null || echo '?'), $velocita Mbit/s, duplex $duplex"
    if [[ "$stato" != "up" ]]; then
        attenzione "$scheda non è attiva ($stato): cavo staccato o, per ens1, manca il login sul PC gateway"
        continue
    fi
    if [[ -z "$indirizzo" ]]; then
        attenzione "$scheda è attiva ma non ha un indirizzo IPv4"
    else
        ok "$scheda attiva con $indirizzo"
    fi
    if [[ "$velocita" =~ ^[0-9]+$ ]] && (( velocita < 1000 )); then
        attenzione "$scheda va a $velocita Mbit/s invece di 1000: ogni immagine impiega di più a passare (annotalo)"
    fi
    if [[ "$duplex" == "half" ]]; then
        attenzione "$scheda è in half duplex: cavo o presa difettosi, cambiali"
    fi
done

titolo "Ponte (bridge)"
ip -br link show type bridge 2> /dev/null || true
for scheda in "$lato_paziente" "$lato_server"; do
    if ip -o link show dev "$scheda" 2> /dev/null | grep -q " master "; then
        attenzione "$scheda fa parte di un ponte: il gateway è un 'pezzo di cavo', le rotte /32 non servono (vedi i rischi, B4)"
    fi
done

titolo "Rotte"
ip route 2> /dev/null || true
predefinita="$(ip route show default 2> /dev/null | head -n1 || true)"
if [[ " $predefinita " == *" dev $lato_paziente "* ]]; then
    attenzione "la strada verso Internet passa da $lato_paziente: nel caso A (ZBook dritto in $lato_paziente) il gateway perde Internet e chrony l'ora di INRiM"
fi
controlla_rotta() {   # $1 = indirizzo, $2 = scheda da cui deve uscire
    local riga
    riga="$(ip route show exact "$1/32" 2> /dev/null || true)"
    if [[ -z "$riga" ]]; then
        ok "nessuna rotta /32 verso $1 (la mette gw_prepara.sh)"
    elif [[ " $riga " == *" dev $2 "* ]]; then
        ok "rotta /32 verso $1 già presente su $2"
    else
        attenzione "c'è già una rotta /32 verso $1 che non esce da $2: $riga"
    fi
}
controlla_rotta "$ip_zbook" "$lato_paziente"
controlla_rotta "$ip_server" "$lato_server"

titolo "Impostazioni del kernel (sysctl)"
for chiave in net.ipv4.ip_forward net.ipv4.conf.all.arp_ignore net.ipv4.conf.all.arp_announce \
              net.ipv4.conf.all.send_redirects "net.ipv4.conf.$lato_paziente.send_redirects" \
              "net.ipv4.conf.$lato_server.send_redirects" net.ipv4.conf.all.rp_filter \
              "net.ipv4.conf.$lato_paziente.rp_filter" "net.ipv4.conf.$lato_server.rp_filter" \
              net.ipv4.conf.all.proxy_arp; do
    printf '  %-45s %s\n' "$chiave" "$(sysctl -n "$chiave" 2> /dev/null || echo '?')"
done
if [[ "$(sysctl -n net.ipv4.conf.all.proxy_arp 2> /dev/null || echo 0)" == "1" ]]; then
    attenzione "proxy_arp è acceso: qualcuno usa già il gateway in un altro modo, chiedi al prof"
fi

titolo "Permessi (sudo)"
sudo_ok=0
if sudo -n true 2> /dev/null; then
    sudo_ok=1
else
    echo "Serve la password di sudo per leggere il firewall (la scrivi tu, non viene salvata)."
    if sudo -v; then
        sudo_ok=1
    fi
fi
if (( sudo_ok )); then
    ok "sudo funziona"
else
    attenzione "niente sudo: niente rotte né catture. Chiedi al prof, oppure piano senza gateway"
fi

titolo "Firewall e NAT"
if (( ! sudo_ok )); then
    echo "(saltato: serve sudo)"
else
    if command -v iptables > /dev/null; then
        catena="$(sudo -n iptables -S FORWARD 2> /dev/null || true)"
        nat="$(sudo -n iptables -t nat -S POSTROUTING 2> /dev/null || true)"
        echo "$catena"
        echo "$nat"
        politica="$(awk '$1 == "-P" {print $3; exit}' <<< "$catena")"
        # regole che possono bloccare: DROP, REJECT o salti in altre catene (ufw, docker, firewalld)
        altre="$(grep -E -- "^-A FORWARD .*-j " <<< "$catena" | grep -vE -- "-j (ACCEPT|LOG|RETURN)( |$)" || true)"
        if [[ "$politica" != "ACCEPT" ]]; then
            attenzione "il firewall blocca l'inoltro (FORWARD ${politica:-?}): gw_prepara.sh apre solo ZBook <-> server"
        elif [[ -n "$altre" ]]; then
            attenzione "la catena FORWARD ha regole che possono bloccare: gw_prepara.sh apre solo ZBook <-> server"
        else
            ok "il firewall (iptables) non blocca l'inoltro"
        fi
        if grep -q "MASQUERADE" <<< "$nat"; then
            attenzione "c'è il NAT (MASQUERADE): funziona lo stesso, ma il server vede il gateway come mittente (annotalo)"
        fi
    fi
    if command -v nft > /dev/null; then
        regole="$(sudo -n nft list ruleset 2> /dev/null || true)"
        if grep -q "hook forward" <<< "$regole" && grep -qi "policy drop" <<< "$regole"; then
            attenzione "nftables ha una catena forward con 'policy drop': le regole vanno messe a mano (rischi, F3)"
        fi
    fi
    if ! command -v iptables > /dev/null && ! command -v nft > /dev/null; then
        ok "nessun firewall trovato (né iptables né nft)"
    fi
fi
for servizio in ufw firewalld docker; do
    if systemctl is-active --quiet "$servizio" 2> /dev/null; then
        attenzione "il servizio $servizio è attivo: può cambiare il firewall da solo (rischi, F2)"
    fi
done

titolo "Code di rete (tc: netem, tbf, htb)"
for scheda in "$lato_paziente" "$lato_server"; do
    code="$(tc qdisc show dev "$scheda" 2> /dev/null || true)"
    echo "$scheda:"
    echo "${code:-  ?}"
    regola="$(grep -E "^qdisc (netem|tbf|htb) " <<< "$code" | head -n1 || true)"
    if [[ -n "$regola" ]]; then
        attenzione "su $scheda c'è già una regola che cambia la rete ($regola): chi l'ha messa?"
    else
        ok "$scheda senza netem"
    fi
done

titolo "Programmi"
mancano=()
for programma in tcpdump timeout tmux ethtool chronyc; do
    command -v "$programma" > /dev/null || mancano+=("$programma")
done
if (( ${#mancano[@]} == 0 )); then
    ok "programmi presenti: tcpdump timeout tmux ethtool chronyc"
fi
for programma in ${mancano[@]+"${mancano[@]}"}; do
    case "$programma" in
        tcpdump) attenzione "manca tcpdump: niente catture (installarlo è una modifica permanente: solo con l'ok del prof)" ;;
        tmux)    attenzione "manca tmux: lavora senza, ma non chiudere la finestra ssh durante le prove" ;;
        *)       attenzione "manca $programma" ;;
    esac
done

titolo "Spazio su disco (le catture vanno in ~/catture)"
df -h "$HOME" 2> /dev/null || true
libero_kb="$(df -Pk "$HOME" 2> /dev/null | awk 'NR == 2 {print $4}' || true)"
if [[ "$libero_kb" =~ ^[0-9]+$ ]]; then
    if (( libero_kb < 5 * 1024 * 1024 )); then
        attenzione "solo $(( libero_kb / 1024 )) MB liberi: le catture fanno circa 1-1,5 MB/s (10 prove da 2 minuti = 2 GB)"
    else
        ok "$(( libero_kb / 1024 / 1024 )) GB liberi"
    fi
fi

titolo "Orologio (chrony)"
if command -v chronyc > /dev/null; then
    tracciamento="$(chronyc tracking 2> /dev/null || true)"
    echo "$tracciamento"
    if grep -qE "Leap status *: *Normal" <<< "$tracciamento"; then
        ok "chrony sincronizzato ($(grep -m1 'Reference ID' <<< "$tracciamento" | cut -d: -f2- | xargs || true))"
    else
        attenzione "chrony NON sincronizzato: i tempi a un orologio valgono lo stesso, gli orologi dei PC seguono un'ora sbagliata (rischi, H1)"
    fi
    echo "Chi può chiedere l'ora (righe allow) e da dove la prende (server/pool):"
    grep -hE '^(allow|server|pool)' /etc/chrony/chrony.conf /etc/chrony.conf 2> /dev/null || echo "  (file di chrony non leggibile)"
fi

titolo "Preparazioni precedenti"
if [[ -f "$puntatore" ]]; then
    attenzione "c'è una preparazione di gw_prepara.sh ancora attiva ($(head -n1 "$puntatore")): per toglierla, bash gw_ripristina.sh"
else
    ok "nessuna preparazione di gw_prepara.sh attiva"
fi

titolo "Riepilogo"
quanti=0
for esito in ${esiti[@]+"${esiti[@]}"}; do
    echo "  $esito"
    if [[ "$esito" == ATTENZIONE* ]]; then
        quanti=$(( quanti + 1 ))
    fi
done
echo
if (( quanti == 1 )); then
    echo "1 cosa da guardare: plan/rischi_gateway_20261026.md dice cosa fare."
    exit 2
elif (( quanti > 1 )); then
    echo "$quanti cose da guardare: per ognuna, plan/rischi_gateway_20261026.md dice cosa fare."
    exit 2
fi
echo "Tutto OK: puoi lanciare gw_prepara.sh."
