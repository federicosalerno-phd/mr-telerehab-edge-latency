// OROLOGIOVISORE.CS - Orologio preciso del visore per le RICEVUTE
// ===============================================================
// Gli orari della RICEVUTA (t_arrivo, t_mostrato, t_invio) servono solo per le
// loro differenze, quindi basta un cronometro preciso: Stopwatch usa il contatore
// ad alta risoluzione di Windows (QueryPerformanceCounter, anche su HoloLens).
// Non si usano DateTime (scatti di ~1–16 ms) né il tempo dei fotogrammi di
// Unity (avanza a passi di un fotogramma).

using System.Diagnostics;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Cronometro in nanosecondi; lo zero è arbitrario (contano le differenze).</summary>
    public static class OrologioVisore
    {
        private const long NsAlSecondo = 1_000_000_000L;
        private static readonly long Frequenza = Stopwatch.Frequency;

        /// <summary>Vero se il cronometro è ad alta risoluzione (sotto il microsecondo).</summary>
        public static bool AltaRisoluzione => Stopwatch.IsHighResolution;

        /// <summary>Scatti al secondo del cronometro.</summary>
        public static long ScattiAlSecondo => Frequenza;

        /// <summary>Ora attuale in nanosecondi.</summary>
        public static long OraNs()
        {
            return DaScatti(Stopwatch.GetTimestamp());
        }

        /// <summary>Converte gli scatti del cronometro in nanosecondi senza perdere precisione.</summary>
        public static long DaScatti(long scatti)
        {
            long secondi = scatti / Frequenza;
            long resto = scatti % Frequenza;
            return secondi * NsAlSecondo + resto * NsAlSecondo / Frequenza;
        }
    }
}
