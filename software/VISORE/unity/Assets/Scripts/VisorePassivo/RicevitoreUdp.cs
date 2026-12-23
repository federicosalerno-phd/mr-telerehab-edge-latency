// RICEVITOREUDP.CS - Riceve MANO e GIUDIZIO in UDP e rimanda le RICEVUTE
// ======================================================================
// Una porta per flusso, come nel PC paziente: MANO sulla 5053 (verde),
// GIUDIZIO sulla 5054 (viola). Ogni porta ha il suo thread di ricezione:
//   1. t_arrivo si prende appena il pacchetto arriva (non dentro Update,
//      altrimenti l'attesa del fotogramma finirebbe nel tempo di rete);
//   2. il messaggio va in una "casella" che tiene solo il più recente;
//      Update lo prende, lo applica alla scena (t_mostrato) e rimanda la RICEVUTA.
// Se arriva un messaggio nuovo prima che Update abbia preso il precedente, il
// precedente non verrà mai mostrato: la sua ricevuta parte subito con
// t_mostrato = 0, che il PC conta come "non mostrato".
// Con la mano fluida (FilaMano) i MANO invece si mettono in fila, fino a 64:
// Update li prende tutti e li passa alla riproduzione (RiproduzioneFluida).
// La ricevuta parte dallo stesso socket e va all'indirizzo da cui è arrivato il
// messaggio: così il firewall del PC la riconosce come risposta.
// Nessun riferimento a Unity: il file si prova anche fuori dall'Editor.

using System;
using System.Collections.Generic;
using System.Net;
using System.Net.Sockets;
using System.Threading;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Un messaggio arrivato, in attesa di essere mostrato.</summary>
    public sealed class Arrivo
    {
        internal Arrivo(MessaggioVisore messaggio, long tArrivoNs, IPEndPoint mittente, CanaleUdp canale)
        {
            Messaggio = messaggio;
            TArrivoNs = tArrivoNs;
            Mittente = mittente;
            Canale = canale;
        }

        /// <summary>Il messaggio già controllato.</summary>
        public MessaggioVisore Messaggio { get; }

        /// <summary>Arrivo del pacchetto (ns, <see cref="OrologioVisore"/>).</summary>
        public long TArrivoNs { get; }

        /// <summary>Da dove è arrivato: lì va la ricevuta.</summary>
        public IPEndPoint Mittente { get; }

        internal CanaleUdp Canale { get; }
    }

    /// <summary>Contatori di una porta (una copia, per il registro e per il pannello).</summary>
    public struct ContatoriCanale
    {
        /// <summary>Messaggi validi arrivati.</summary>
        public long Ricevuti;

        /// <summary>Pacchetti scartati: formato sbagliato, tipo sbagliato per la porta, troppo grandi.</summary>
        public long NonValidi;

        /// <summary>Messaggi superati da uno più nuovo prima di essere mostrati.</summary>
        public long Sostituiti;

        /// <summary>Ricevute partite.</summary>
        public long RicevuteInviate;

        /// <summary>Ricevute non partite per un errore di rete.</summary>
        public long ErroriInvio;

        /// <summary>Errori di ricezione diversi dai pacchetti non validi.</summary>
        public long ErroriRicezione;

        /// <summary>Arrivo dell'ultimo messaggio valido (ns, 0 = mai).</summary>
        public long UltimoArrivoNs;

        /// <summary>Chi ha mandato l'ultimo messaggio valido (null = nessuno).</summary>
        public string UltimoMittente;

        /// <summary>Ultimo problema incontrato (null = nessuno).</summary>
        public string UltimoProblema;
    }

    internal delegate MessaggioVisore Decodificatore(byte[] dati, int lunghezza, out string errore);

    /// <summary>Una porta UDP con il suo thread di ricezione e la sua casella.</summary>
    internal sealed class CanaleUdp : IDisposable
    {
        private const int MaxBytePacchetto = 65535;
        private const int AttesaPollMicrosecondi = 200_000;     // ogni quanto il thread controlla se fermarsi
        private const int PausaDopoErroreMs = 10;               // evita un ciclo stretto se un errore si ripete
        private const int SioUdpConnReset = -1744830452;        // Windows: SIO_UDP_CONNRESET
        private const int CapienzaFila = 64;                    // con la fila: circa 2 s di MANO

        private readonly Socket socket;
        private readonly Thread thread;
        private readonly Decodificatore decodifica;
        private readonly TipoMessaggio tipo;
        private readonly object bloccoCasella = new object();
        private readonly object bloccoInvio = new object();
        private readonly Queue<Arrivo> fila = new Queue<Arrivo>(CapienzaFila);    // protetta da bloccoCasella
        private Arrivo casella;
        private bool modoFila;                                  // protetto da bloccoCasella
        private volatile bool attivo;
        private long ricevuti;
        private long nonValidi;
        private long sostituiti;
        private long ricevuteInviate;
        private long erroriInvio;
        private long erroriRicezione;
        private long ultimoArrivoNs;
        private volatile string ultimoMittente;
        private volatile string ultimoProblema;
        private IPEndPoint mittenteNoto;                 // solo nel thread di ricezione
        private readonly byte[] pacchettoRicevuta = new byte[ProtocolloPL.ByteRicevuta];   // protetto da bloccoInvio

        public CanaleUdp(string nome, TipoMessaggio tipo, IPAddress indirizzo, int porta, Decodificatore decodifica)
        {
            this.tipo = tipo;
            this.decodifica = decodifica;
            socket = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, ProtocolType.Udp);
            try
            {
                socket.Bind(new IPEndPoint(indirizzo, porta));
            }
            catch (SocketException)
            {
                socket.Close();
                throw;
            }
            DisattivaResetUdp(socket);
            thread = new Thread(Ricevi) { IsBackground = true, Name = "ricezione " + nome };
        }

        /// <summary>La porta davvero in uso (utile se si è chiesta la 0).</summary>
        public int Porta => ((IPEndPoint)socket.LocalEndPoint).Port;

        public void Avvia()
        {
            attivo = true;
            thread.Start();
        }

        /// <summary>Prende il messaggio più recente (null se non ne è arrivato uno nuovo).</summary>
        public Arrivo Prendi()
        {
            lock (bloccoCasella)
            {
                Arrivo arrivo = casella;
                casella = null;
                return arrivo;
            }
        }

        /// <summary>Vero se i messaggi si mettono in fila invece di tenere solo il più recente.</summary>
        public bool ModoFila
        {
            get
            {
                lock (bloccoCasella)
                {
                    return modoFila;
                }
            }
        }

        /// <summary>Accende o spegne la fila. Spegnendola, il più recente torna nella casella e gli altri sono scavalcati.</summary>
        public void ImpostaModoFila(bool si)
        {
            var scavalcati = new List<Arrivo>();
            lock (bloccoCasella)
            {
                modoFila = si;
                while (!si && fila.Count > 0)
                {
                    if (casella != null)
                    {
                        scavalcati.Add(casella);
                    }
                    casella = fila.Dequeue();
                }
            }
            foreach (Arrivo arrivo in scavalcati)
            {
                Interlocked.Increment(ref sostituiti);
                MandaRicevuta(arrivo, 0);
            }
        }

        /// <summary>Prende tutti i messaggi in attesa, dal più vecchio (anche quello nella casella).</summary>
        public void PrendiTutti(List<Arrivo> destinazione)
        {
            lock (bloccoCasella)
            {
                if (casella != null)
                {
                    destinazione.Add(casella);      // arrivato prima che si accendesse la fila
                    casella = null;
                }
                while (fila.Count > 0)
                {
                    destinazione.Add(fila.Dequeue());
                }
            }
        }

        /// <summary>Rimanda la RICEVUTA di un messaggio; t_invio si prende subito prima dell'invio.</summary>
        /// <param name="arrivo">Il messaggio a cui rispondere.</param>
        /// <param name="tMostratoNs">Quando è stato applicato alla scena; 0 = non mostrato.</param>
        public void MandaRicevuta(Arrivo arrivo, long tMostratoNs)
        {
            lock (bloccoInvio)
            {
                try
                {
                    // un solo pacchetto riusato (niente memoria nuova a ogni messaggio: meno pause del GC)
                    ProtocolloPL.ScriviRicevuta(pacchettoRicevuta, arrivo.Messaggio.FrameId, tipo, arrivo.TArrivoNs,
                                                tMostratoNs);
                    ProtocolloPL.ScriviTInvio(pacchettoRicevuta, OrologioVisore.OraNs());
                    socket.SendTo(pacchettoRicevuta, arrivo.Mittente);
                    Interlocked.Increment(ref ricevuteInviate);
                }
                catch (SocketException errore)
                {
                    Interlocked.Increment(ref erroriInvio);
                    ultimoProblema = "ricevuta non inviata: " + errore.Message;
                }
                catch (ObjectDisposedException)
                {
                    // socket già chiuso: l'app si sta chiudendo
                }
            }
        }

        public ContatoriCanale Contatori()
        {
            return new ContatoriCanale
            {
                Ricevuti = Interlocked.Read(ref ricevuti),
                NonValidi = Interlocked.Read(ref nonValidi),
                Sostituiti = Interlocked.Read(ref sostituiti),
                RicevuteInviate = Interlocked.Read(ref ricevuteInviate),
                ErroriInvio = Interlocked.Read(ref erroriInvio),
                ErroriRicezione = Interlocked.Read(ref erroriRicezione),
                UltimoArrivoNs = Interlocked.Read(ref ultimoArrivoNs),
                UltimoMittente = ultimoMittente,
                UltimoProblema = ultimoProblema,
            };
        }

        public void Dispose()
        {
            attivo = false;
            socket.Close();
            if (thread.IsAlive)
            {
                thread.Join(1000);
            }
        }

        private void Ricevi()
        {
            var buffer = new byte[MaxBytePacchetto];
            EndPoint da = new IPEndPoint(IPAddress.Any, 0);
            while (attivo)
            {
                int lunghezza;
                try
                {
                    if (!socket.Poll(AttesaPollMicrosecondi, SelectMode.SelectRead))
                    {
                        continue;
                    }
                    lunghezza = socket.ReceiveFrom(buffer, 0, buffer.Length, SocketFlags.None, ref da);
                }
                catch (ObjectDisposedException)
                {
                    return;
                }
                catch (SocketException errore)
                {
                    if (!attivo)
                    {
                        return;
                    }
                    if (errore.SocketErrorCode == SocketError.ConnectionReset)
                    {
                        continue;   // Windows: una ricevuta precedente ha trovato chiusa la porta del PC
                    }
                    if (errore.SocketErrorCode == SocketError.MessageSize)
                    {
                        Interlocked.Increment(ref nonValidi);
                        ultimoProblema = "pacchetto troppo grande";
                        continue;
                    }
                    Interlocked.Increment(ref erroriRicezione);
                    ultimoProblema = "errore di ricezione: " + errore.Message;
                    Thread.Sleep(PausaDopoErroreMs);
                    continue;
                }
                catch (Exception errore)    // confine del thread: un errore inatteso non deve fermare la ricezione
                {
                    if (!attivo)
                    {
                        return;
                    }
                    Interlocked.Increment(ref erroriRicezione);
                    ultimoProblema = "errore inatteso di ricezione: " + errore.Message;
                    Thread.Sleep(PausaDopoErroreMs);
                    continue;
                }
                long tArrivoNs = OrologioVisore.OraNs();
                try
                {
                    Accogli(buffer, lunghezza, tArrivoNs, (IPEndPoint)da);
                }
                catch (Exception errore)    // confine del thread: un errore inatteso non deve fermare la ricezione
                {
                    Interlocked.Increment(ref erroriRicezione);
                    ultimoProblema = "errore inatteso: " + errore.Message;
                    Thread.Sleep(PausaDopoErroreMs);
                }
            }
        }

        private void Accogli(byte[] buffer, int lunghezza, long tArrivoNs, IPEndPoint mittente)
        {
            MessaggioVisore messaggio = decodifica(buffer, lunghezza, out string errore);
            if (messaggio == null)
            {
                Interlocked.Increment(ref nonValidi);
                ultimoProblema = $"pacchetto non valido da {mittente}: {errore}";
                return;
            }
            if (mittenteNoto == null || !mittenteNoto.Equals(mittente))
            {
                // copia nuova solo quando cambia chi manda (di solito mai): meno memoria nuova per pacchetto
                mittenteNoto = new IPEndPoint(mittente.Address, mittente.Port);
                ultimoMittente = mittenteNoto.ToString();
            }
            var arrivo = new Arrivo(messaggio, tArrivoNs, mittenteNoto, this);
            Interlocked.Increment(ref ricevuti);
            Interlocked.Exchange(ref ultimoArrivoNs, tArrivoNs);
            Arrivo superato = null;
            lock (bloccoCasella)
            {
                if (modoFila)
                {
                    if (fila.Count >= CapienzaFila)
                    {
                        superato = fila.Dequeue();      // fila piena: Update fermo da 2 s, si perde il più vecchio
                    }
                    fila.Enqueue(arrivo);
                }
                else
                {
                    superato = casella;
                    casella = arrivo;
                }
            }
            if (superato != null)
            {
                Interlocked.Increment(ref sostituiti);
                MandaRicevuta(superato, 0);
            }
        }

        /// <summary>Su Windows, dopo un invio verso una porta chiusa la ricezione darebbe errore: si spegne.</summary>
        private static void DisattivaResetUdp(Socket presa)
        {
            try
            {
                presa.IOControl(SioUdpConnReset, new byte[] { 0, 0, 0, 0 }, null);
            }
            catch (SocketException)
            {
                // non supportato: l'errore viene comunque ignorato nel thread di ricezione
            }
            catch (NotSupportedException)
            {
                // idem (comprende PlatformNotSupportedException: piattaforme senza IOControl)
            }
        }
    }

    /// <summary>Le due porte del visore passivo: MANO e GIUDIZIO.</summary>
    public sealed class RicevitoreUdp : IDisposable
    {
        private readonly CanaleUdp mano;
        private readonly CanaleUdp giudizio;
        private bool chiuso;

        /// <summary>Apre le due porte (0 = una porta libera qualsiasi, per le prove).</summary>
        /// <param name="portaMano">Porta UDP di MANO.</param>
        /// <param name="portaGiudizio">Porta UDP di GIUDIZIO.</param>
        /// <param name="indirizzo">Dove ascoltare: null = tutte le reti (uso normale); IPAddress.Loopback per le prove.</param>
        /// <exception cref="SocketException">Se una porta è già occupata.</exception>
        public RicevitoreUdp(int portaMano, int portaGiudizio, IPAddress indirizzo = null)
        {
            IPAddress dove = indirizzo ?? IPAddress.Any;
            mano = new CanaleUdp("MANO", TipoMessaggio.Mano, dove, portaMano, ProtocolloPL.LeggiMano);
            try
            {
                giudizio = new CanaleUdp("GIUDIZIO", TipoMessaggio.Giudizio, dove, portaGiudizio,
                                         ProtocolloPL.LeggiGiudizio);
            }
            catch (SocketException)
            {
                mano.Dispose();
                throw;
            }
        }

        /// <summary>Porta UDP di MANO.</summary>
        public int PortaMano => mano.Porta;

        /// <summary>Porta UDP di GIUDIZIO.</summary>
        public int PortaGiudizio => giudizio.Porta;

        /// <summary>Contatori della porta MANO.</summary>
        public ContatoriCanale ContatoriMano => mano.Contatori();

        /// <summary>Contatori della porta GIUDIZIO.</summary>
        public ContatoriCanale ContatoriGiudizio => giudizio.Contatori();

        /// <summary>Avvia i due thread di ricezione.</summary>
        public void Avvia()
        {
            mano.Avvia();
            giudizio.Avvia();
        }

        /// <summary>Vero = i MANO si mettono in fila (mano fluida); falso = si tiene solo il più recente.</summary>
        public bool FilaMano
        {
            get => mano.ModoFila;
            set => mano.ImpostaModoFila(value);
        }

        /// <summary>L'ultimo MANO arrivato dall'ultima chiamata (null = nessuno nuovo).</summary>
        public Arrivo PrendiMano() => mano.Prendi();

        /// <summary>Tutti i MANO arrivati dall'ultima chiamata, dal più vecchio (con <see cref="FilaMano"/>).</summary>
        public void PrendiTuttiMano(List<Arrivo> destinazione) => mano.PrendiTutti(destinazione);

        /// <summary>L'ultimo GIUDIZIO arrivato dall'ultima chiamata (null = nessuno nuovo).</summary>
        public Arrivo PrendiGiudizio() => giudizio.Prendi();

        /// <summary>Rimanda la RICEVUTA di un messaggio preso con PrendiMano o PrendiGiudizio.</summary>
        /// <param name="arrivo">Il messaggio.</param>
        /// <param name="tMostratoNs">Quando è stato applicato alla scena (<see cref="OrologioVisore.OraNs"/>); 0 = non mostrato.</param>
        public void MandaRicevuta(Arrivo arrivo, long tMostratoNs)
        {
            arrivo.Canale.MandaRicevuta(arrivo, tMostratoNs);
        }

        /// <summary>Toglie dalle caselle i messaggi in attesa e rimanda le loro ricevute come "non mostrati".</summary>
        /// <returns>Quanti messaggi sono stati tolti.</returns>
        public int SvuotaSenzaMostrare()
        {
            var tolti = new List<Arrivo>();
            mano.PrendiTutti(tolti);
            Arrivo giudizioInAttesa = giudizio.Prendi();
            if (giudizioInAttesa != null)
            {
                tolti.Add(giudizioInAttesa);
            }
            foreach (Arrivo arrivo in tolti)
            {
                MandaRicevuta(arrivo, 0);
            }
            return tolti.Count;
        }

        /// <summary>Chiude le porte e ferma i thread.</summary>
        public void Dispose()
        {
            if (chiuso)
            {
                return;
            }
            chiuso = true;
            mano.Dispose();
            giudizio.Dispose();
        }
    }
}
