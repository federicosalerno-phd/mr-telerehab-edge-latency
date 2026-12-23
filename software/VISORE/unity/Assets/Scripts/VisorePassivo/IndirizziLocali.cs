// INDIRIZZILOCALI.CS - Gli indirizzi IP del visore, da mostrare sul pannello
// =========================================================================
// Al PC paziente serve l'IP del visore (pc_paziente.py --visore <IP>):
//   - 169.254.x.x  = collegamento diretto con il cavo USB-C (l'indirizzo se lo
//                    dà il visore da solo, perché nessuno glielo assegna);
//   - altri        = rete Wi-Fi (o rete del laboratorio).
// Sul visore (UWP) si usa l'elenco di Windows; nell'Editor quello di .NET.

using System.Collections.Generic;
using System.Net;
using System.Net.Sockets;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Elenco degli indirizzi IPv4 di questo dispositivo.</summary>
    public static class IndirizziLocali
    {
        /// <summary>Gli IPv4 diversi da 127.x, con i 169.254.x.x (cavo) per primi.</summary>
        /// <param name="problema">Perché l'elenco è vuoto (null se tutto bene).</param>
        public static List<string> Ipv4(out string problema)
        {
            var indirizzi = new List<string>();
            problema = null;
#if ENABLE_WINMD_SUPPORT
            try
            {
                foreach (Windows.Networking.HostName nome in Windows.Networking.Connectivity.NetworkInformation.GetHostNames())
                {
                    if (nome.Type == Windows.Networking.HostNameType.Ipv4)
                    {
                        Aggiungi(indirizzi, nome.CanonicalName);
                    }
                }
            }
            catch (System.Exception errore)    // confine con le API di Windows: qualsiasi errore si riporta e basta
            {
                problema = errore.Message;
            }
#else
            try
            {
                foreach (IPAddress indirizzo in Dns.GetHostAddresses(Dns.GetHostName()))
                {
                    if (indirizzo.AddressFamily == AddressFamily.InterNetwork)
                    {
                        Aggiungi(indirizzi, indirizzo.ToString());
                    }
                }
            }
            catch (SocketException errore)
            {
                problema = errore.Message;
            }
#endif
            indirizzi.Sort((a, b) => Priorita(a).CompareTo(Priorita(b)));
            if (indirizzi.Count == 0 && problema == null)
            {
                problema = "no active network";     // si vede sul pannello: in inglese
            }
            return indirizzi;
        }

        /// <summary>Gli indirizzi in una riga, con il tipo di collegamento (in inglese: si vede sul pannello).</summary>
        public static string Descrizione(List<string> indirizzi)
        {
            var parti = new List<string>();
            foreach (string indirizzo in indirizzi)
            {
                parti.Add(indirizzo.StartsWith("169.254.") ? indirizzo + " (cable)" : indirizzo);
            }
            return string.Join(", ", parti);
        }

        private static void Aggiungi(List<string> indirizzi, string indirizzo)
        {
            if (!indirizzo.StartsWith("127.") && !indirizzi.Contains(indirizzo))
            {
                indirizzi.Add(indirizzo);
            }
        }

        private static int Priorita(string indirizzo) => indirizzo.StartsWith("169.254.") ? 0 : 1;
    }
}
