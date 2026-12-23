#!/usr/bin/env bash
# GW_RIPRISTINA.SH - Rimette il gateway com'era prima di gw_prepara.sh
# ====================================================================
# Va lanciato SUL GATEWAY (Linux, utente gwuser), a fine giornata. Legge lo stato di
# partenza salvato da gw_prepara.sh (~/stato_iniziale_<data_ora>.txt) e:
#   - toglie solo ciò che aveva aggiunto gw_prepara.sh (rotte /32, regole del firewall);
#   - toglie netem, tbf, htb o prio da una scheda che all'inizio non li aveva;
#   - rimette i valori di sysctl di partenza (anche quelli cambiati a mano durante il giorno).
# Non tocca niente che c'era già prima. Si può lanciare più volte.
#
# Uso:
#   bash gw_ripristina.sh                 usa la preparazione attiva (~/.gw_preparazione_attiva)
#   bash gw_ripristina.sh <file_stato>    usa quel file
#
# Codice di uscita: 0 = tutto com'era; 1 = qualcosa non è tornato com'era (vedi i messaggi).
# Chiede una volta la password di sudo: la scrivi tu, non viene salvata da nessuna parte.
set -euo pipefail

puntatore="$HOME/.gw_preparazione_attiva"
export PATH="$PATH:/usr/sbin:/sbin"
ip_ok='^([0-9]{1,3}\.){3}[0-9]{1,3}$'
scheda_ok='^[A-Za-z0-9_-]{1,15}$'

stato="${1:-}"
if [[ -z "$stato" ]]; then
    if [[ ! -f "$puntatore" ]]; then
        echo "Nessuna preparazione attiva ($puntatore non c'è): niente da rimettere." >&2
        echo "Se vuoi usare un file di stato preciso: bash $0 <file_stato>. Quelli presenti:" >&2
        ls -1 "$HOME"/stato_iniziale_*.txt >&2 2> /dev/null || echo "  nessuno" >&2
        exit 1
    fi
    stato="$(head -n1 "$puntatore")"
fi
if [[ ! -f "$stato" || "$(head -n1 "$stato")" != "# GW_STATO 1" ]]; then
    echo "'$stato' non è un file di stato di gw_prepara.sh" >&2
    exit 1
fi

# Lettura del file, riga per riga, con un controllo su ogni valore (niente viene eseguito così com'è)
chiavi=(); valori=(); code_schede=(); code_tipi=(); aggiunti=(); ip_zbook="?"; ip_server="?"
non_valida() {
    echo "Riga non valida in $stato: '$1'. Non ho cambiato niente." >&2
    exit 1
}
while IFS= read -r riga || [[ -n "$riga" ]]; do
    [[ -z "$riga" || "$riga" == "#"* ]] && continue
    read -r tipo a b c d resto <<< "$riga"
    case "$tipo" in
        PARAMETRI)
            [[ "$a" =~ $scheda_ok && "$b" =~ $scheda_ok && "$c" =~ $ip_ok && "$d" =~ $ip_ok && -z "$resto" ]] \
                || non_valida "$riga"
            ip_zbook="$c"
            ip_server="$d" ;;
        SYSCTL)
            [[ "$a" =~ ^net\.ipv4\.[A-Za-z0-9_.-]+$ && "$b" =~ ^[0-9]+$ && -z "$c" ]] || non_valida "$riga"
            chiavi+=("$a")
            valori+=("$b") ;;
        QDISC)
            [[ "$a" =~ $scheda_ok && "$b" =~ ^[A-Za-z0-9_?-]+$ && -z "$c" ]] || non_valida "$riga"
            code_schede+=("$a")
            code_tipi+=("$b") ;;
        AGGIUNTO)
            case "$a" in
                ROTTA)   [[ "${b%/32}" =~ $ip_ok && "$b" == */32 && "$c" =~ $scheda_ok && -z "$d" ]] || non_valida "$riga" ;;
                FORWARD) [[ "$b" =~ $ip_ok && "$c" =~ $ip_ok && -z "$d" ]] || non_valida "$riga" ;;
                *)       non_valida "$riga" ;;
            esac
            aggiunti+=("$a $b $c") ;;
        POLITICA_FORWARD|ROTTA_PRIMA|RIPRISTINATO) ;;     # solo da leggere
        *)  non_valida "$riga" ;;
    esac
done < "$stato"

tipo_coda() {   # la coda principale (root) di una scheda: fq_codel, mq, noqueue, netem...
    local tipo
    tipo="$(tc qdisc show dev "$1" 2> /dev/null | awk '/ root / {print $2; exit}' || true)"
    echo "${tipo:-?}"
}

echo "Rimetto il gateway com'era, secondo $stato"
echo "Serve la password di sudo (la scrivi tu, non viene salvata)."
sudo -v
problemi=0

echo "Rotte e firewall (solo ciò che aveva aggiunto gw_prepara.sh):"
for (( i = ${#aggiunti[@]} - 1; i >= 0; i-- )); do
    read -r cosa x y <<< "${aggiunti[$i]}"
    if [[ "$cosa" == "ROTTA" ]]; then
        if [[ " $(ip route show exact "$x" 2> /dev/null || true) " != *" dev $y "* ]]; then
            echo "  rotta $x su $y: non c'era più"
        elif sudo -n ip route del "$x" dev "$y"; then
            echo "  rotta $x su $y: tolta"
        else
            echo "  rotta $x su $y: NON tolta" >&2
            problemi=1
        fi
    else
        if ! sudo -n iptables -C FORWARD -s "$x" -d "$y" -j ACCEPT 2> /dev/null; then
            echo "  firewall: regola $x -> $y non c'era più"
        elif sudo -n iptables -D FORWARD -s "$x" -d "$y" -j ACCEPT; then
            echo "  firewall: regola $x -> $y tolta"
        else
            echo "  firewall: regola $x -> $y NON tolta" >&2
            problemi=1
        fi
    fi
done
if (( ${#aggiunti[@]} == 0 )); then
    echo "  niente da togliere"
fi

echo "Code di rete (netem e simili):"
for (( i = 0; i < ${#code_schede[@]}; i++ )); do
    scheda="${code_schede[$i]}"
    prima="${code_tipi[$i]}"
    adesso="$(tipo_coda "$scheda")"
    if [[ "$adesso" == "$prima" ]]; then
        echo "  $scheda: coda '$adesso', com'era"
    elif [[ "$prima" =~ ^(netem|tbf|htb|prio|\?)$ || ! "$adesso" =~ ^(netem|tbf|htb|prio)$ ]]; then
        echo "  $scheda: all'inizio '$prima', adesso '$adesso': non tocco niente, decidi con il prof" >&2
        problemi=1
    elif sudo -n tc qdisc del dev "$scheda" root; then
        dopo="$(tipo_coda "$scheda")"
        if [[ "$dopo" == "$prima" ]]; then
            echo "  $scheda: tolta la coda '$adesso', ora '$dopo' com'era"
        else
            echo "  $scheda: tolta la coda '$adesso', ora '$dopo' (all'inizio '$prima')" >&2
            problemi=1
        fi
    else
        echo "  $scheda: non riesco a togliere la coda '$adesso'" >&2
        problemi=1
    fi
done

echo "Impostazioni del kernel:"
for (( i = 0; i < ${#chiavi[@]}; i++ )); do
    chiave="${chiavi[$i]}"
    voluto="${valori[$i]}"
    adesso="$(sysctl -n "$chiave" 2> /dev/null || echo '?')"
    if [[ "$adesso" == "$voluto" ]]; then
        echo "  $chiave = $voluto (com'era)"
    elif sudo -n sysctl -w "$chiave=$voluto" > /dev/null; then
        echo "  $chiave: $adesso -> $voluto"
    else
        echo "  $chiave: NON rimesso a $voluto (adesso $adesso)" >&2
        problemi=1
    fi
done

if (( problemi )); then
    echo "ATTENZIONE: qualcosa non è tornato com'era (vedi sopra). Lo stato di partenza resta in $stato." >&2
    exit 1
fi
if ! grep -q '^RIPRISTINATO ' "$stato"; then
    echo "RIPRISTINATO $(date --iso-8601=seconds)" >> "$stato"
fi
if [[ -f "$puntatore" && "$(head -n1 "$puntatore")" == "$stato" ]]; then
    rm -f "$puntatore"
fi
echo
echo "Gateway com'era prima di gw_prepara.sh."
echo "Ora, in PowerShell come amministratore:"
echo "  ZBook:   route delete $ip_server"
echo "  server:  route delete $ip_zbook"
