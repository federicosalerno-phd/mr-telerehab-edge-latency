// RIPRODUZIONEFLUIDA.CS - Mano fluida: i MANO si riproducono a ritmo costante, con le pose di mezzo
// ===============================================================================================
// Il problema. Il server manda la mano 30 volte al secondo e il visore disegna 60 immagini al
// secondo: applicando ogni MANO appena arriva, la mano cambia posa solo ogni 2 immagini (a scatti).
// In più i MANO arrivano a intervalli irregolari (calcolo del server, rete), quindi la mano a tratti
// accelera e a tratti si ferma.
//
// La soluzione, come nei video in streaming: i MANO non si applicano subito, si mettono in fila e si
// riproducono con un piccolo ritardo costante.
//   1. Ogni MANO porta t1, l'istante in cui il PC ha spedito il frame. I frame partono a ritmo
//      regolare, quindi t1 dice QUANDO va mostrata ogni posa, comunque arrivi il MANO.
//   2. A ogni immagine si mostra la posa dell'istante  r = adesso - ritardo  (r è in orario del PC).
//      Se r cade tra due MANO si mostra la posa a metà strada: posizioni in linea retta, rotazioni
//      lungo l'arco più corto. Così la mano cambia a ogni immagine, a velocità costante.
//   3. Il ritardo è il minimo che basta, ricalcolato sugli ultimi 3 s a ogni MANO:
//        passaggio più rapido osservato (differenza tra i due orologi + viaggio più veloce)
//      + un intervallo tra due MANO (per mostrare la posa di mezzo serve già quella dopo)
//      + il 95° percentile delle irregolarità di arrivo
//      + un piccolo margine.
//      Quando la stima cambia, il ritardo si sposta piano (al massimo del 5% del tempo che passa):
//      la mano non accelera né frena di colpo. Un MANO più lento del solito di oltre 100 ms è
//      un'interruzione (un blocco della rete), non irregolarità: resta fuori dalle stime.
//   4. Se il MANO dopo non è ancora arrivato, la mano si ferma sull'ultima posa (niente previsioni) e
//      la riproduzione aspetta con lei: quando il MANO arriva, la mano riparte da lì senza saltare.
//      Il ritardo cresce di quanto è durata la fermata, poi torna piano al valore calcolato. Oltre
//      100 ms in più è un'interruzione: non si aspetta più, e quando i MANO tornano la mano salta
//      alla posa giusta.
//
// RICEVUTE. t_mostrato = l'immagine in cui la riproduzione arriva alla posa di quel MANO (prima ci
// stava andando). Ricevuta con t_mostrato = 0, come gli "scavalcati" della mano diretta, per i MANO
// mai disegnati:
//   - più vecchi dell'ultima posa raggiunta quando arrivano;
//   - superati nella stessa immagine da uno più nuovo (dopo un blocco o un'immagine lunga): si
//     disegna solo l'ultimo.
// Nessun riferimento a Unity: il file si prova anche fuori dall'Editor (VISORE\tests).

using System;
using System.Collections.Generic;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Una posa della mano da applicare al modello (la stessa, riusata a ogni immagine).</summary>
    public sealed class PosaMano
    {
        /// <summary>NumeroOssa × 7 valori, come in <see cref="MessaggioMano.Ossa"/>.</summary>
        public readonly float[] Ossa = new float[ProtocolloPL.MaxOssa * ProtocolloPL.ValoriPerOsso];

        /// <summary>Quante ossa sono valide in <see cref="Ossa"/>.</summary>
        public int NumeroOssa;

        /// <summary>Falso = la mano va nascosta.</summary>
        public bool Presente;
    }

    /// <summary>Contatori e stime della riproduzione (una copia, per il registro).</summary>
    public struct StatoRiproduzione
    {
        /// <summary>MANO messi in fila.</summary>
        public long Ricevuti;

        /// <summary>MANO a cui la riproduzione è arrivata (ricevuta con t_mostrato).</summary>
        public long Mostrati;

        /// <summary>MANO più vecchi dell'ultima posa raggiunta quando sono arrivati: non mostrati.</summary>
        public long InRitardo;

        /// <summary>MANO superati nella stessa immagine da uno più nuovo (dopo un blocco): mai disegnati.</summary>
        public long Saltati;

        /// <summary>MANO più lenti del solito di oltre 100 ms: interruzioni, tenute fuori dalle stime.</summary>
        public long Interruzioni;

        /// <summary>MANO tolti perché la fila era piena: non mostrati.</summary>
        public long Traboccati;

        /// <summary>Immagini, con i MANO in arrivo, senza il MANO successivo: mano ferma sull'ultima posa.</summary>
        public long ImmaginiFerme;

        /// <summary>Stime azzerate: nuova prova, pausa lunga, orologio del PC cambiato.</summary>
        public long Ripartenze;

        /// <summary>Ritardo di riproduzione in uso, oltre il passaggio più rapido (ms).</summary>
        public double RitardoMs;

        /// <summary>Intervallo tipico tra due MANO, mediana (ms).</summary>
        public double IntervalloMs;

        /// <summary>95° percentile delle irregolarità di arrivo (ms).</summary>
        public double IrregolaritaMs;
    }

    /// <summary>Riproduce i MANO a ritmo costante, con un piccolo ritardo e le pose di mezzo.</summary>
    public sealed class RiproduzioneFluida
    {
        private const int Capienza = 64;                            // MANO in fila: circa 2 s a 30 al secondo
        private const int Finestra = 90;                            // stime sugli ultimi 90 MANO: circa 3 s
        private const long IntervalloPredefinitoNs = 33_333_333L;   // 30 al secondo, finché non si misura
        private const long IntervalloMinimoNs = 5_000_000L;
        private const long IntervalloMassimoNs = 200_000_000L;
        private const long SaltoMassimoNs = 1_000_000_000L;         // oltre: nuova prova, pausa o orologio cambiato
        private const long DatiRecentiNs = 500_000_000L;            // "MANO in arrivo" per contare le immagini ferme
        private const long AttesaMassimaNs = 100_000_000L;          // oltre il ritardo voluto: poi è un'interruzione
        private const int LentiPerRipartire = 10;                   // MANO lenti di fila, con lo stesso scarto: orologio cambiato
        private const long ScartoCostanteNs = 20_000_000L;
        private const double Inseguimento = 0.05;                   // il ritardo cambia al massimo del 5% del tempo

        private readonly long margineNs;
        private readonly Campione[] fila = new Campione[Capienza];  // in ordine di t1
        private readonly long[] passaggi = new long[Finestra];      // arrivo - t1: orologi + viaggio
        private readonly long[] intervalli = new long[Finestra];    // t1 - t1 del MANO prima
        private readonly long[] appoggio = new long[Finestra];      // per mediana e percentile, senza memoria nuova
        private int conta;
        private int quantiPassaggi;
        private int prossimoPassaggio;
        private int quantiIntervalli;
        private int prossimoIntervallo;
        private bool haUltimoT1;
        private long ultimoT1Ns;
        private long ultimoArrivoNs;
        private long passaggioMinimoNs;
        private long obiettivoNs;          // ritardo voluto
        private long ritardoNs;            // ritardo in uso: insegue l'obiettivo
        private bool avviata;              // ritardoNs valido
        private bool haOra;
        private long ultimaOraNs;
        private int lentiDiFila;
        private long primoScartoLentoNs;
        private StatoRiproduzione stato;

        private struct Campione
        {
            public long T1Ns;
            public Arrivo Arrivo;
            public MessaggioMano Mano;
            public bool Raggiunto;
        }

        /// <summary>Prepara una riproduzione vuota.</summary>
        /// <param name="margineMs">Margine aggiunto al ritardo calcolato (ms).</param>
        public RiproduzioneFluida(double margineMs)
        {
            margineNs = (long)(Math.Max(0.0, margineMs) * 1e6);
        }

        /// <summary>Contatori e stime attuali.</summary>
        public StatoRiproduzione Stato => stato;

        /// <summary>Mette in fila un MANO appena preso dal ricevitore.</summary>
        /// <param name="arrivo">Il MANO con il suo orario di arrivo.</param>
        /// <param name="nonMostrati">Qui finiscono i MANO che non verranno mai mostrati (ricevuta con t_mostrato = 0).</param>
        public void Aggiungi(Arrivo arrivo, List<Arrivo> nonMostrati)
        {
            var mano = (MessaggioMano)arrivo.Messaggio;
            long t1 = mano.T1Ns;
            long passaggio = arrivo.TArrivoNs - t1;
            if (quantiPassaggi > 0 && DaRipartire(arrivo.TArrivoNs, passaggio))
            {
                Riparti(nonMostrati);
            }
            stato.Ricevuti++;
            ultimoArrivoNs = arrivo.TArrivoNs;
            if (haUltimoT1 && t1 > ultimoT1Ns)
            {
                Registra(intervalli, ref quantiIntervalli, ref prossimoIntervallo, t1 - ultimoT1Ns);
            }
            if (!haUltimoT1 || t1 > ultimoT1Ns)
            {
                ultimoT1Ns = t1;
                haUltimoT1 = true;
            }
            if (quantiPassaggi > 0 && passaggio - passaggioMinimoNs > AttesaMassimaNs)
            {
                // oltre 100 ms più lento del solito: un blocco della rete, non irregolarità. Fuori dalle stime,
                // altrimenti un solo blocco alzerebbe il ritardo per i 3 s della finestra
                stato.Interruzioni++;
            }
            else
            {
                Registra(passaggi, ref quantiPassaggi, ref prossimoPassaggio, passaggio);
            }
            AggiornaObiettivo();
            if (conta > 0 && fila[0].Raggiunto && t1 <= fila[0].T1Ns)
            {
                // più vecchio della posa da cui la riproduzione sta partendo: mostrarlo vorrebbe dire tornare indietro
                stato.InRitardo++;
                nonMostrati.Add(arrivo);
                return;
            }
            if (conta == Capienza)
            {
                if (!fila[0].Raggiunto)
                {
                    stato.Traboccati++;
                    nonMostrati.Add(fila[0].Arrivo);
                }
                TogliPrimi(1);
            }
            int i = conta;
            while (i > 0 && fila[i - 1].T1Ns > t1)
            {
                fila[i] = fila[i - 1];
                i--;
            }
            fila[i] = new Campione { T1Ns = t1, Arrivo = arrivo, Mano = mano, Raggiunto = false };
            conta++;
        }

        /// <summary>Calcola la posa da mostrare in questa immagine.</summary>
        /// <param name="oraNs">Adesso (<see cref="OrologioVisore.OraNs"/>).</param>
        /// <param name="posa">Dove scrivere la posa.</param>
        /// <param name="raggiunti">Qui finisce il MANO a cui la riproduzione arriva in questa immagine (disegnato).</param>
        /// <param name="nonMostrati">Qui finiscono i MANO superati nella stessa immagine da uno più nuovo: mai disegnati.</param>
        /// <returns>Vero se c'è una posa da applicare; falso finché la riproduzione non arriva al primo MANO.</returns>
        public bool Avanza(long oraNs, PosaMano posa, List<Arrivo> raggiunti, List<Arrivo> nonMostrati)
        {
            if (conta == 0 || !avviata)
            {
                return false;
            }
            InsegueObiettivo(oraNs);
            long r = oraNs - ritardoNs;
            int ultimo = -1;
            while (ultimo + 1 < conta && fila[ultimo + 1].T1Ns <= r)
            {
                ultimo++;
            }
            if (ultimo < 0)
            {
                return false;
            }
            // dopo un blocco (o un'immagine lunga) la riproduzione può passare più MANO in una volta: si
            // disegna solo l'ultimo, gli altri non sono mai comparsi e la loro ricevuta dice 0
            for (int i = 0; i < ultimo; i++)
            {
                if (!fila[i].Raggiunto)
                {
                    stato.Saltati++;
                    nonMostrati.Add(fila[i].Arrivo);
                }
            }
            if (!fila[ultimo].Raggiunto)
            {
                fila[ultimo].Raggiunto = true;
                stato.Mostrati++;
                raggiunti.Add(fila[ultimo].Arrivo);
            }
            TogliPrimi(ultimo);         // resta in testa l'ultima posa raggiunta: è il punto di partenza
            if (conta == 1)
            {
                // nessun MANO dopo: la riproduzione si ferma su questa posa, così quando arriva il prossimo
                // la mano riparte da qui invece di saltare in avanti
                long oltre = r - fila[0].T1Ns;
                if (oltre > 0 && ritardoNs + oltre <= obiettivoNs + AttesaMassimaNs)
                {
                    ritardoNs += oltre;
                }
                if (oraNs - ultimoArrivoNs < DatiRecentiNs)
                {
                    stato.ImmaginiFerme++;
                }
                Copia(fila[0].Mano, posa);
                return true;
            }
            Interpola(fila[0], fila[1], r, posa);
            return true;
        }

        /// <summary>Svuota la fila (app in pausa): i MANO non ancora raggiunti non verranno mostrati.</summary>
        /// <param name="nonMostrati">Qui finiscono i MANO tolti.</param>
        public void Svuota(List<Arrivo> nonMostrati)
        {
            Riparti(nonMostrati);
        }

        // Le stime non valgono più: nuova prova o lunga pausa (silenzio oltre 1 s), oppure l'orologio del PC
        // è saltato. Avanti: un MANO arriva più di 100 ms "prima" del passaggio più rapido visto. Indietro (o
        // la rete è davvero più lenta): 10 MANO di fila più lenti di oltre 100 ms, tutti dello stesso scarto
        // (±20 ms). Un blocco della rete invece dà scarti diversi, che calano man mano che i MANO si sbloccano.
        private bool DaRipartire(long arrivoNs, long passaggio)
        {
            long scarto = passaggio - passaggioMinimoNs;
            if (arrivoNs - ultimoArrivoNs > SaltoMassimoNs || scarto > SaltoMassimoNs || scarto < -AttesaMassimaNs)
            {
                return true;
            }
            if (scarto <= AttesaMassimaNs)
            {
                lentiDiFila = 0;
                return false;
            }
            if (lentiDiFila == 0 || Math.Abs(scarto - primoScartoLentoNs) > ScartoCostanteNs)
            {
                primoScartoLentoNs = scarto;
                lentiDiFila = 0;
            }
            lentiDiFila++;
            return lentiDiFila >= LentiPerRipartire;
        }

        private void Riparti(List<Arrivo> nonMostrati)
        {
            lentiDiFila = 0;
            for (int i = 0; i < conta; i++)
            {
                if (!fila[i].Raggiunto)
                {
                    nonMostrati.Add(fila[i].Arrivo);
                }
            }
            Array.Clear(fila, 0, conta);
            conta = 0;
            quantiPassaggi = 0;
            prossimoPassaggio = 0;
            quantiIntervalli = 0;
            prossimoIntervallo = 0;
            haUltimoT1 = false;
            avviata = false;
            haOra = false;
            stato.Ripartenze++;
        }

        private static void Registra(long[] anello, ref int quanti, ref int prossimo, long valore)
        {
            anello[prossimo] = valore;
            prossimo = (prossimo + 1) % anello.Length;
            if (quanti < anello.Length)
            {
                quanti++;
            }
        }

        private void AggiornaObiettivo()
        {
            long minimo = long.MaxValue;
            for (int i = 0; i < quantiPassaggi; i++)
            {
                minimo = Math.Min(minimo, passaggi[i]);
            }
            passaggioMinimoNs = minimo;
            for (int i = 0; i < quantiPassaggi; i++)
            {
                appoggio[i] = passaggi[i] - minimo;
            }
            long irregolarita = Percentile(appoggio, quantiPassaggi, 0.95);
            long intervallo = IntervalloPredefinitoNs;
            if (quantiIntervalli > 0)
            {
                Array.Copy(intervalli, appoggio, quantiIntervalli);
                intervallo = Math.Min(Math.Max(Percentile(appoggio, quantiIntervalli, 0.5), IntervalloMinimoNs),
                                      IntervalloMassimoNs);
            }
            obiettivoNs = minimo + intervallo + irregolarita + margineNs;
            stato.IntervalloMs = intervallo / 1e6;
            stato.IrregolaritaMs = irregolarita / 1e6;
            if (!avviata)
            {
                ritardoNs = obiettivoNs;
                avviata = true;
            }
        }

        // percentile "al rango più vicino" dei primi n valori (li riordina)
        private static long Percentile(long[] valori, int n, double quota)
        {
            Array.Sort(valori, 0, n);
            int indice = (int)Math.Ceiling(quota * n) - 1;
            return valori[Math.Min(Math.Max(indice, 0), n - 1)];
        }

        private void InsegueObiettivo(long oraNs)
        {
            long passo = haOra ? (long)(Math.Max(0L, oraNs - ultimaOraNs) * Inseguimento) : 0L;
            ultimaOraNs = oraNs;
            haOra = true;
            long differenza = Math.Min(Math.Max(obiettivoNs - ritardoNs, -passo), passo);
            ritardoNs += differenza;
            stato.RitardoMs = (ritardoNs - passaggioMinimoNs) / 1e6;
        }

        private void TogliPrimi(int quanti)
        {
            if (quanti <= 0)
            {
                return;
            }
            Array.Copy(fila, quanti, fila, 0, conta - quanti);
            Array.Clear(fila, conta - quanti, quanti);
            conta -= quanti;
        }

        private static void Copia(MessaggioMano mano, PosaMano posa)
        {
            int n = mano.Presente ? mano.NumeroOssa : 0;
            Array.Copy(mano.Ossa, posa.Ossa, n * ProtocolloPL.ValoriPerOsso);
            posa.NumeroOssa = n;
            posa.Presente = n > 0;
        }

        private static void Interpola(Campione da, Campione a, long r, PosaMano posa)
        {
            MessaggioMano m0 = da.Mano;
            MessaggioMano m1 = a.Mano;
            if (!m0.Presente || m0.NumeroOssa == 0 || !m1.Presente || m1.NumeroOssa != m0.NumeroOssa)
            {
                Copia(m0, posa);       // mano che sparisce o ricompare: niente pose di mezzo
                return;
            }
            long durata = a.T1Ns - da.T1Ns;
            float alfa = durata > 0 ? (float)Math.Min(Math.Max((double)(r - da.T1Ns) / durata, 0.0), 1.0) : 1f;
            float[] o0 = m0.Ossa;
            float[] o1 = m1.Ossa;
            float[] o = posa.Ossa;
            int fine = m0.NumeroOssa * ProtocolloPL.ValoriPerOsso;
            for (int k = 0; k < fine; k += ProtocolloPL.ValoriPerOsso)
            {
                o[k] = o0[k] + (o1[k] - o0[k]) * alfa;
                o[k + 1] = o0[k + 1] + (o1[k + 1] - o0[k + 1]) * alfa;
                o[k + 2] = o0[k + 2] + (o1[k + 2] - o0[k + 2]) * alfa;
                // q e -q sono la stessa rotazione: si prende il verso più vicino, poi si rinormalizza
                float punto = o0[k + 3] * o1[k + 3] + o0[k + 4] * o1[k + 4] + o0[k + 5] * o1[k + 5] + o0[k + 6] * o1[k + 6];
                float segno = punto < 0f ? -1f : 1f;
                float qx = o0[k + 3] + (segno * o1[k + 3] - o0[k + 3]) * alfa;
                float qy = o0[k + 4] + (segno * o1[k + 4] - o0[k + 4]) * alfa;
                float qz = o0[k + 5] + (segno * o1[k + 5] - o0[k + 5]) * alfa;
                float qw = o0[k + 6] + (segno * o1[k + 6] - o0[k + 6]) * alfa;
                float norma = (float)Math.Sqrt(qx * qx + qy * qy + qz * qz + qw * qw);
                if (norma > 1e-6f)
                {
                    qx /= norma;
                    qy /= norma;
                    qz /= norma;
                    qw /= norma;
                }
                o[k + 3] = qx;
                o[k + 4] = qy;
                o[k + 5] = qz;
                o[k + 6] = qw;
            }
            posa.NumeroOssa = m0.NumeroOssa;
            posa.Presente = true;
        }
    }
}
