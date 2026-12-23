// PROTOCOLLOPL.CS - Formato dei messaggi binari tra PC paziente e visore
// =====================================================================
// Copia in C# di una parte di SERVER IA\protocollo.py, che resta la fonte di
// verità: se il formato cambia lì, va cambiato anche qui (un test lo controlla).
//
// Tutti i messaggi sono little-endian e iniziano con 12 byte:
//     "PL" (2) | versione = 1 (1) | tipo (1) | frame_id (uint64, 8)
// Il visore riceve MANO (tipo 2) e GIUDIZIO (tipo 3) e risponde con una
// RICEVUTA (tipo 6, 37 byte) per ogni messaggio.

using System;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Tipo di messaggio: il quarto byte dell'intestazione (come Tipo in protocollo.py).</summary>
    public enum TipoMessaggio : byte
    {
        Frame = 1,
        Mano = 2,
        Giudizio = 3,
        Ping = 4,
        Pong = 5,
        Ricevuta = 6,
    }

    /// <summary>Parte comune dei messaggi che il visore riceve.</summary>
    public abstract class MessaggioVisore
    {
        /// <summary>Numero del frame della webcam a cui il messaggio si riferisce.</summary>
        public ulong FrameId;

        /// <summary>Istante in cui il PC paziente ha spedito il frame (ns, orologio del PC).</summary>
        public long T1Ns;

        /// <summary>Istante in cui il server ha ricevuto il frame (ns, orologio del server).</summary>
        public long T4Ns;

        /// <summary>Tipo del messaggio (Mano o Giudizio).</summary>
        public abstract TipoMessaggio Tipo { get; }
    }

    /// <summary>Messaggio MANO: posizione e rotazione di ogni osso della mano già specchiata.</summary>
    public sealed class MessaggioMano : MessaggioVisore
    {
        /// <summary>Istante in cui il server ha spedito la mano (ns, orologio del server).</summary>
        public long T5Ns;

        /// <summary>Falso se il server non ha trovato la mano nell'immagine: la mano va nascosta.</summary>
        public bool Presente;

        /// <summary>Vero se il server ha già specchiato la mano sana.</summary>
        public bool Specchiata;

        /// <summary>Quante ossa ci sono in <see cref="Ossa"/> (20 con una mano, 0 senza).</summary>
        public int NumeroOssa;

        /// <summary>NumeroOssa × 7 valori: x, y, z (metri) e qx, qy, qz, qw, già negli assi di Unity.</summary>
        public float[] Ossa;

        /// <inheritdoc />
        public override TipoMessaggio Tipo => TipoMessaggio.Mano;
    }

    /// <summary>Messaggio GIUDIZIO: esercizio scelto dal server, gesto riconosciuto ed esito.</summary>
    public sealed class MessaggioGiudizio : MessaggioVisore
    {
        /// <summary>Istante in cui il server ha spedito il giudizio (ns, orologio del server).</summary>
        public long T6Ns;

        /// <summary>Esercizio proposto (0–5, numerazione della LSTM).</summary>
        public int Esercizio;

        /// <summary>Gesto riconosciuto (0–6; 6 = nessun gesto).</summary>
        public int Gesto;

        /// <summary>1 = corretto, 0 = sbagliato, −1 = nessun giudizio.</summary>
        public int Esito;

        /// <summary>Vero se il gesto è stato riconosciuto uguale più volte di fila.</summary>
        public bool Stabile;

        /// <summary>Sicurezza della LSTM, da 0 a 1.</summary>
        public float Confidenza;

        /// <inheritdoc />
        public override TipoMessaggio Tipo => TipoMessaggio.Giudizio;
    }

    /// <summary>Lettura dei messaggi MANO e GIUDIZIO e scrittura delle RICEVUTE.</summary>
    public static class ProtocolloPL
    {
        /// <summary>Versione del formato (terzo byte).</summary>
        public const byte Versione = 1;

        /// <summary>Byte dell'intestazione comune.</summary>
        public const int ByteIntestazione = 12;

        /// <summary>Byte fissi del corpo di MANO: t1, t4, t5, flag, n_ossa.</summary>
        public const int ByteCorpoMano = 26;

        /// <summary>Valori per osso: posizione x, y, z + rotazione qx, qy, qz, qw.</summary>
        public const int ValoriPerOsso = 7;

        /// <summary>Byte per osso (7 float32).</summary>
        public const int ByteOsso = 28;

        /// <summary>Massimo numero di ossa accettato (come MAX_OSSA in protocollo.py).</summary>
        public const int MaxOssa = 64;

        /// <summary>Lunghezza esatta di un GIUDIZIO.</summary>
        public const int ByteGiudizio = 44;

        /// <summary>Lunghezza esatta di una RICEVUTA.</summary>
        public const int ByteRicevuta = 37;

        /// <summary>Posizione di t_invio dentro la RICEVUTA (si scrive per ultimo, subito prima dell'invio).</summary>
        public const int PosizioneTInvio = 29;

        /// <summary>Esito "nessun giudizio".</summary>
        public const int EsitoNessuno = -1;

        /// <summary>Esito "gesto sbagliato".</summary>
        public const int EsitoSbagliato = 0;

        /// <summary>Esito "gesto corretto".</summary>
        public const int EsitoCorretto = 1;

        private const byte FlagManoPresente = 0x01;
        private const byte FlagManoSpecchiata = 0x02;
        private const byte FlagGiudizioStabile = 0x01;
        private const byte MagiaP = (byte)'P';
        private const byte MagiaL = (byte)'L';

        /// <summary>Legge l'intestazione comune.</summary>
        /// <param name="dati">Byte ricevuti.</param>
        /// <param name="lunghezza">Quanti byte di <paramref name="dati"/> sono validi.</param>
        /// <param name="tipo">Tipo del messaggio.</param>
        /// <param name="frameId">Numero del frame.</param>
        /// <param name="errore">Perché il messaggio non è valido (null se lo è).</param>
        /// <returns>Vero se l'intestazione è valida.</returns>
        public static bool LeggiIntestazione(byte[] dati, int lunghezza, out TipoMessaggio tipo, out ulong frameId,
                                             out string errore)
        {
            tipo = 0;
            frameId = 0;
            if (dati == null || lunghezza < ByteIntestazione || lunghezza > dati.Length)
            {
                errore = $"messaggio troppo corto ({lunghezza} byte)";
                return false;
            }
            if (dati[0] != MagiaP || dati[1] != MagiaL)
            {
                errore = "magia errata (non è un messaggio PL)";
                return false;
            }
            if (dati[2] != Versione)
            {
                errore = $"versione {dati[2]} non supportata (attesa {Versione})";
                return false;
            }
            if (dati[3] < (byte)TipoMessaggio.Frame || dati[3] > (byte)TipoMessaggio.Ricevuta)
            {
                errore = $"tipo di messaggio sconosciuto: {dati[3]}";
                return false;
            }
            tipo = (TipoMessaggio)dati[3];
            frameId = (ulong)LeggiInt64(dati, 4);
            errore = null;
            return true;
        }

        /// <summary>Legge un messaggio MANO.</summary>
        /// <returns>Il messaggio, oppure null se non è un MANO valido (il motivo è in <paramref name="errore"/>).</returns>
        public static MessaggioMano LeggiMano(byte[] dati, int lunghezza, out string errore)
        {
            if (!LeggiIntestazione(dati, lunghezza, out TipoMessaggio tipo, out ulong frameId, out errore))
            {
                return null;
            }
            if (tipo != TipoMessaggio.Mano)
            {
                errore = $"arrivato un messaggio di tipo {tipo} invece di MANO";
                return null;
            }
            int corpo = lunghezza - ByteIntestazione;
            if (corpo < ByteCorpoMano)
            {
                errore = "MANO troppo corto";
                return null;
            }
            int o = ByteIntestazione;
            int numeroOssa = dati[o + 25];
            int attesi = ByteCorpoMano + numeroOssa * ByteOsso;
            if (numeroOssa > MaxOssa || corpo != attesi)
            {
                errore = $"MANO: attesi {attesi} byte di corpo per {numeroOssa} ossa, ricevuti {corpo}";
                return null;
            }
            byte flag = dati[o + 24];
            var ossa = new float[numeroOssa * ValoriPerOsso];
            int posizione = o + ByteCorpoMano;
            for (int i = 0; i < ossa.Length; i++, posizione += 4)
            {
                ossa[i] = LeggiFloat(dati, posizione);
            }
            errore = null;
            return new MessaggioMano
            {
                FrameId = frameId,
                T1Ns = LeggiInt64(dati, o),
                T4Ns = LeggiInt64(dati, o + 8),
                T5Ns = LeggiInt64(dati, o + 16),
                Presente = (flag & FlagManoPresente) != 0,
                Specchiata = (flag & FlagManoSpecchiata) != 0,
                NumeroOssa = numeroOssa,
                Ossa = ossa,
            };
        }

        /// <summary>Legge un messaggio GIUDIZIO.</summary>
        /// <returns>Il messaggio, oppure null se non è un GIUDIZIO valido (il motivo è in <paramref name="errore"/>).</returns>
        public static MessaggioGiudizio LeggiGiudizio(byte[] dati, int lunghezza, out string errore)
        {
            if (!LeggiIntestazione(dati, lunghezza, out TipoMessaggio tipo, out ulong frameId, out errore))
            {
                return null;
            }
            if (tipo != TipoMessaggio.Giudizio)
            {
                errore = $"arrivato un messaggio di tipo {tipo} invece di GIUDIZIO";
                return null;
            }
            if (lunghezza != ByteGiudizio)
            {
                errore = $"GIUDIZIO: attesi {ByteGiudizio} byte, ricevuti {lunghezza}";
                return null;
            }
            int o = ByteIntestazione;
            errore = null;
            return new MessaggioGiudizio
            {
                FrameId = frameId,
                T1Ns = LeggiInt64(dati, o),
                T4Ns = LeggiInt64(dati, o + 8),
                T6Ns = LeggiInt64(dati, o + 16),
                Esercizio = unchecked((sbyte)dati[o + 24]),
                Gesto = unchecked((sbyte)dati[o + 25]),
                Esito = unchecked((sbyte)dati[o + 26]),
                Stabile = (dati[o + 27] & FlagGiudizioStabile) != 0,
                Confidenza = LeggiFloat(dati, o + 28),
            };
        }

        /// <summary>Scrive una RICEVUTA (37 byte) con t_invio = 0: va poi scritto con <see cref="ScriviTInvio"/>.</summary>
        /// <param name="destinazione">Almeno <see cref="ByteRicevuta"/> byte.</param>
        /// <param name="frameId">frame_id del messaggio ricevuto.</param>
        /// <param name="tipoRicevuto">Mano o Giudizio.</param>
        /// <param name="tArrivoNs">Arrivo del messaggio (orologio del visore).</param>
        /// <param name="tMostratoNs">Messaggio applicato alla scena; 0 = non mostrato.</param>
        public static void ScriviRicevuta(byte[] destinazione, ulong frameId, TipoMessaggio tipoRicevuto,
                                          long tArrivoNs, long tMostratoNs)
        {
            if (tipoRicevuto != TipoMessaggio.Mano && tipoRicevuto != TipoMessaggio.Giudizio)
            {
                throw new ArgumentException($"ricevuta per un tipo che non la prevede: {tipoRicevuto}");
            }
            destinazione[0] = MagiaP;
            destinazione[1] = MagiaL;
            destinazione[2] = Versione;
            destinazione[3] = (byte)TipoMessaggio.Ricevuta;
            ScriviInt64(destinazione, 4, unchecked((long)frameId));
            destinazione[12] = (byte)tipoRicevuto;
            ScriviInt64(destinazione, 13, tArrivoNs);
            ScriviInt64(destinazione, 21, tMostratoNs);
            ScriviInt64(destinazione, PosizioneTInvio, 0);
        }

        /// <summary>Scrive t_invio dentro una RICEVUTA già preparata.</summary>
        public static void ScriviTInvio(byte[] ricevuta, long tInvioNs)
        {
            ScriviInt64(ricevuta, PosizioneTInvio, tInvioNs);
        }

        private static long LeggiInt64(byte[] dati, int posizione)
        {
            ulong valore = 0;
            for (int i = 7; i >= 0; i--)
            {
                valore = (valore << 8) | dati[posizione + i];
            }
            return unchecked((long)valore);
        }

        private static void ScriviInt64(byte[] dati, int posizione, long valore)
        {
            ulong v = unchecked((ulong)valore);
            for (int i = 0; i < 8; i++)
            {
                dati[posizione + i] = (byte)(v >> (8 * i));
            }
        }

        private static float LeggiFloat(byte[] dati, int posizione)
        {
            if (BitConverter.IsLittleEndian)
            {
                return BitConverter.ToSingle(dati, posizione);
            }
            var rovesciati = new[] { dati[posizione + 3], dati[posizione + 2], dati[posizione + 1], dati[posizione] };
            return BitConverter.ToSingle(rovesciati, 0);
        }
    }
}
