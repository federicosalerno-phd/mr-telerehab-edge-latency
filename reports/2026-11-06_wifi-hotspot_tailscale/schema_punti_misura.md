# Schema dei punti di misura (t1–t12)

Dove si prendono gli istanti t1–t12, dove agisce netem e dove passa la connessione dei PING degli orologi.
È la versione in Markdown di `schema_punti_misura.png`.

Ogni tempo esatto usa un solo orologio:

| Macchina | Istanti |
|---|---|
| PC paziente | t1, t11, t12 |
| GATEWAY | t2, t3, t7–t10 |
| SERVER IA | t4–t6 |

Il diagramma è scritto in Mermaid: lo disegnano GitHub, GitLab, Obsidian e VS Code. Più sotto c'è la stessa figura
in solo testo, per i programmi che non leggono Mermaid.

## 1. Con il gateway

```mermaid
sequenceDiagram
    participant V as VISORE<br/>HoloLens 2
    participant P as PC paziente<br/>10.66.1.1, videocamera USB
    box GATEWAY Linux, tcpdump su eno1 ed ens1
        participant E1 as eno1<br/>10.66.1.2
        participant E2 as ens1<br/>10.66.2.1
    end
    participant S as SERVER IA<br/>10.66.2.2

    Note over P: cattura dalla videocamera,<br/>compressione e coda di invio
    P->>E1: t1 → t2 · FRAME (video JPEG), TCP 8765
    E1->>E2: t2 → t3 · netem su ens1, solo porta 8765
    E2->>S: t3 → t4
    Note over S: t4 → t5 MediaPipe (21 giunti) → MANO<br/>t4 → t6 + LSTM (60 immagini) → GIUDIZIO
    S->>E2: t5 / t6 → t7 / t8 · MANO e GIUDIZIO, TCP 8765
    E2->>E1: t7 / t8 → t9 / t10 · netem su eno1, solo porta 8765
    E1->>P: t9 / t10 → t11 / t12
    P->>V: MANO, cavo USB-C
    Note over V: mano applicata<br/>(stima)
    P-->>S: PING degli orologi, TCP 8766: passa dal GW, fuori da netem
    S-->>P: risposta al PING
```

<details>
<summary>Stessa figura in solo testo</summary>

```text
VISORE          PC paziente           GATEWAY (Linux)                     SERVER IA
HoloLens 2      10.66.1.1             eno1                ens1            10.66.2.2
                videocamera         10.66.1.2           10.66.2.1
                USB

                   t1                  t2                  t3                t4
                    o------------------>o-[netem su ens1]-->o---------------->o
                      FRAME (video JPEG), TCP 8765                            | t5: MediaPipe -> MANO
                                                                              | t6: + LSTM -> GIUDIZIO
        o<--USB-C---o<------------------o<-[netem su eno1]--o<----------------o
    applicata    t11/t12             t9/t10               t7/t8             t5/t6
     (stima)          MANO e GIUDIZIO, TCP 8765

                    < - - - - - - - - - - - - - - - - - - - - - - - - - - - - >
                    PING degli orologi, TCP 8766: passa dal GW, fuori da netem
```

</details>

### Gli istanti

| Istante | Dove | Orologio | Cosa succede |
|---|---|---|---|
| t1 | PC paziente | PC | parte il FRAME (dopo cattura, compressione e coda di invio) |
| t2 | GATEWAY, eno1 | GW | il FRAME entra nel gateway |
| t3 | GATEWAY, ens1 | GW | il FRAME esce verso il server, dopo netem |
| t4 | SERVER IA | server | il FRAME arriva |
| t5 | SERVER IA | server | parte la MANO (MediaPipe, 21 giunti) |
| t6 | SERVER IA | server | parte il GIUDIZIO (in più la LSTM, su 60 immagini) |
| t7 / t8 | GATEWAY, ens1 | GW | MANO / GIUDIZIO entrano nel gateway |
| t9 / t10 | GATEWAY, eno1 | GW | MANO / GIUDIZIO escono verso il PC, dopo netem |
| t11 / t12 | PC paziente | PC | MANO / GIUDIZIO arrivano al PC |
| applicata | VISORE | stima | la mano compare nella scena (metà del giro PC ↔ visore) |

Le due misure finali:
- **anello GRAFICA**: dall'immagine alla MANO al PC (t1 → t11), più il tratto PC → visore;
- **anello RETE NEURALE**: dall'immagine al GIUDIZIO al PC (t1 → t12).

tcpdump vede i pacchetti in uscita **dopo** netem. Quindi:
- il ritardo di netem cade dentro t2 → t3 (verso il server) e dentro t7 → t9 (verso il PC);
- i pacchetti buttati da netem non escono e non compaiono nelle catture.

I tratti tra due macchine (t1 → t2, t3 → t4, ...) sono stime: metà del giro di andata e ritorno, perché gli orologi
dei PC non sono sincronizzati.

## 2. Senza gateway (prove del 06/11 e successive)

Il PC paziente arriva al server attraverso Tailscale:
- su **Wi-Fi eduroam** passa dal ripetitore DERP di Norimberga, cioè dentro TCP;
- sull'**hotspot del telefono** va diretto.

Senza gateway si misurano solo t1, t4–t6 e t11/t12.

```mermaid
sequenceDiagram
    participant V as VISORE<br/>HoloLens 2
    participant P as PC paziente<br/>videocamera USB
    participant PP as ponte SRT del PC<br/>127.0.0.1:8865
    participant PS as ponte SRT del server
    participant S as SERVER IA<br/>Tailscale 100.64.0.1

    alt TCP
        P->>S: t1 → t4 · FRAME (video JPEG), TCP 8765 dentro Tailscale
        Note over S: t4 → t5 MANO<br/>t4 → t6 GIUDIZIO
        S->>P: t5 / t6 → t11 / t12 · MANO e GIUDIZIO, TCP 8765
    else SRT
        P->>PP: t1 · FRAME, TCP locale
        PP->>PS: SRT su UDP, buffer di andata 2,5 × RTT
        PS->>S: t4 · TCP 8765 locale
        Note over S: t4 → t5 MANO<br/>t4 → t6 GIUDIZIO
        S->>PS: t5 / t6
        PS->>PP: stessa sessione SRT, buffer di ritorno 20 ms
        PP->>P: t11 / t12
    end
    P->>V: MANO, cavo USB-C
    Note over V: mano applicata<br/>(stima)
    P-->>S: PING degli orologi, TCP 8766 dentro Tailscale
    S-->>P: risposta al PING
```

Note sulla variante SRT:
- **Porta SRT:** UDP 8767 il 06/11, UDP 1234 dalle prove successive.
- **Una sola sessione:** la apre il ponte del PC (caller); il ponte del server resta in ascolto (listener). La stessa
  sessione porta il FRAME all'andata e MANO e GIUDIZIO al ritorno, con un buffer diverso in ciascun verso.
