// MANOVIRTUALE.CS - Muove la mano protesica (MODEL) con le ossa del messaggio MANO
// ================================================================================
// La mano protesica della scena è fatta di 15 pezzi rigidi ("...Empty"): palmo e
// 14 falangi (avambraccio e gomito sono figli del palmo e lo seguono). Ognuno
// corrisponde a un osso del messaggio MANO (tabella nel README del SERVER IA);
// le 5 ossa metacarpali non hanno un pezzo, perché stanno dentro il palmo.
//
// Il server manda per ogni osso posizione e rotazione negli assi del paziente
// (x = destra, y = su, z = avanti), relative al centro della mano. Qui:
//   - l'ANCORA è il POLSO della mano virtuale (PostoMano.cs): dal 10/11 di solito sta
//     nel punto specchiato della mano sana vista dal visore (Specchio); in alternativa
//     è figlia della camera e segue la testa, oppure resta ferma nella stanza;
//   - posizione locale = p − polso dei dati (ricavato come in ManoRealistica),
//     rotazione locale = q * correzione del pezzo.
// La correzione è fissa: dita e palmo hanno l'asse Z dalla parte opposta a
// quella del server (mezzo giro attorno all'osso), il pollice ha un quarto di
// giro (stima dalla posa di riposo della scena, da verificare a occhio).
//
// Il modello è una mano DESTRA. Per la mano sinistra lo si specchia (scala
// x = -1) e si trasformano i dati come in uno specchio:
//   p -> (-x, y, z),   q -> (qx, -qy, -qz, qw) * mezzo giro attorno a Y.
// I conti sono verificati in Python (VISORE\tests\test_formule_mano.py).

using System.Collections.Generic;
using UnityEngine;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Quale mano mostrare (la mano mancante del paziente).</summary>
    public enum LatoMano
    {
        Destra,
        Sinistra,
    }

    /// <summary>A cosa resta legata la mano virtuale.</summary>
    public enum RiferimentoMano
    {
        /// <summary>Segue la testa: resta sempre nello stesso punto del campo visivo.</summary>
        Testa,

        /// <summary>Resta ferma nella stanza, dove è comparsa al momento della scelta.</summary>
        Stanza,

        /// <summary>
        /// Come la versione attiva: il polso sta nel punto specchiato del polso della mano sana, che il visore vede
        /// con il suo hand tracking (PostoMano.cs); dita e forma dalla rete. Ferma nella stanza.
        /// </summary>
        Specchio,
    }

    /// <summary>La mano virtuale: 15 pezzi del modello mossi con i dati del server.</summary>
    public sealed class ManoVirtuale : IManoVisore
    {
        // (osso nel messaggio MANO, pezzo del modello, è del pollice?)
        private static readonly (int osso, string pezzo, bool pollice)[] Mappa =
        {
            (0, "PalmEmpty", false),
            (2, "Thumb2Empty", true), (3, "Thumb1Empty", true),
            (5, "Index3Empty", false), (6, "Index2Empty", false), (7, "Index1Empty", false),
            (9, "Middle3Empty", false), (10, "Middle2Empty", false), (11, "Middle1Empty", false),
            (13, "Ring3Empty", false), (14, "Ring2Empty", false), (15, "Ring1Empty", false),
            (17, "Pinky3Empty", false), (18, "Pinky2Empty", false), (19, "Pinky1Empty", false),
        };

        private static readonly Quaternion MezzoGiroY = new Quaternion(0f, 1f, 0f, 0f);

        private readonly struct Pezzo
        {
            public Pezzo(int osso, Transform transform, bool pollice)
            {
                Osso = osso;
                Transform = transform;
                Pollice = pollice;
            }

            public int Osso { get; }

            public Transform Transform { get; }

            public bool Pollice { get; }
        }

        private readonly Transform modello;
        private readonly Transform ancora;
        private readonly Transform avambraccio;     // avambraccio e gomito, figli del palmo
        private readonly Pezzo[] pezzi;
        private readonly Quaternion correzioneDita;
        private readonly Quaternion correzionePollice;
        private bool sinistra;
        private bool visibile = true;
        private Vector3 polso;                      // il polso dell'ultimo MANO che lo aveva, negli assi dei dati
        private readonly Vector3[] medi = new Vector3[5];   // punti medi di palmo e metacarpi (niente allocazioni a ogni MANO)

        /// <summary>Trova i 15 pezzi dentro il modello e lo nasconde fino al primo MANO con la mano.</summary>
        /// <param name="modello">La radice della mano protesica (MODEL).</param>
        /// <param name="correzioneDitaGradi">Correzione fissa di dita e palmo (angoli di Eulero, gradi).</param>
        /// <param name="correzionePolliceGradi">Correzione fissa dei pezzi del pollice.</param>
        /// <param name="mancanti">Nomi dei pezzi non trovati (vuoto se ci sono tutti).</param>
        public ManoVirtuale(Transform modello, Vector3 correzioneDitaGradi, Vector3 correzionePolliceGradi,
                            out string mancanti)
        {
            this.modello = modello;
            correzioneDita = Quaternion.Euler(correzioneDitaGradi);
            correzionePollice = Quaternion.Euler(correzionePolliceGradi);
            ancora = new GameObject("Ancora mano virtuale").transform;
            var trovati = new List<Pezzo>();
            var assenti = new List<string>();
            foreach ((int osso, string nome, bool pollice) in Mappa)
            {
                Transform pezzo = modello.Find(nome);
                if (pezzo == null)
                {
                    assenti.Add(nome);
                }
                else
                {
                    trovati.Add(new Pezzo(osso, pezzo, pollice));
                }
            }
            pezzi = trovati.ToArray();
            mancanti = string.Join(", ", assenti);
            avambraccio = modello.Find("PalmEmpty/BraccioInfEmpty");
            // i pallini della mano hanno un collider: qui non servono, e con la mano sempre davanti
            // agli occhi il cursore dello sguardo e i raggi delle mani di MRTK ci si fermerebbero sopra
            foreach (Collider collider in modello.GetComponentsInChildren<Collider>(true))
            {
                collider.enabled = false;
            }
            Mostra(false);
        }

        /// <summary>Pezzi trovati nel modello (15 se il modello è completo).</summary>
        public int NumeroPezzi => pezzi.Length;

        /// <summary>La mano è visibile adesso.</summary>
        public bool Visibile => visibile;

        /// <summary>Lega l'ancora alla testa (o la fissa nella stanza) e prepara il modello per la mano scelta.</summary>
        /// <param name="testa">La camera (la testa del paziente).</param>
        /// <param name="lato">La mano da mostrare.</param>
        /// <param name="posto">Dove sta il polso e a cosa resta legato (vedi PostoMano.cs).</param>
        public void Posiziona(Transform testa, LatoMano lato, PostoMano posto)
        {
            sinistra = lato == LatoMano.Sinistra;
            AncoraMano.Metti(ancora, testa, sinistra, posto);
            if (avambraccio != null)
            {
                // l'avambraccio (circa 30 cm, con il gomito) segue il palmo, non il corpo: va dalla parte opposta alle
                // dita e, con certe pose della mano legata alla testa, finirebbe verso gli occhi. Si mostra solo con la
                // mano ferma nella stanza (Stanza e Specchio)
                avambraccio.gameObject.SetActive(posto.Riferimento != RiferimentoMano.Testa);
            }
            modello.SetParent(ancora, false);
            modello.localPosition = Vector3.zero;
            modello.localRotation = Quaternion.identity;
            modello.localScale = new Vector3(sinistra ? -1f : 1f, 1f, 1f);
        }

        /// <summary>Sposta il polso (l'ancora) in un punto del mondo, assi invariati: per Riferimento = Specchio.</summary>
        /// <param name="posizione">Il polso negli assi del mondo (metri).</param>
        public void SpostaPolso(Vector3 posizione)
        {
            if (ancora.parent == null)                  // solo con l'ancora nella stanza
            {
                ancora.position = posizione;
            }
        }

        /// <summary>Applica un MANO: muove i pezzi, oppure nasconde la mano se il server non l'ha trovata.</summary>
        /// <returns>Vero se dopo la chiamata la mano è visibile.</returns>
        public bool Applica(MessaggioMano mano) => Applica(mano.Presente, mano.Ossa, mano.NumeroOssa);

        /// <summary>Applica una posa della mano fluida, con le stesse regole di un MANO.</summary>
        /// <returns>Vero se dopo la chiamata la mano è visibile.</returns>
        public bool Applica(PosaMano posa) => Applica(posa.Presente, posa.Ossa, posa.NumeroOssa);

        private bool Applica(bool presente, float[] o, int numeroOssa)
        {
            if (!presente || numeroOssa == 0)
            {
                Mostra(false);
                return false;
            }
            AggiornaPolso(o, numeroOssa);
            foreach (Pezzo pezzo in pezzi)
            {
                if (pezzo.Osso >= numeroOssa)
                {
                    continue;
                }
                int i = pezzo.Osso * ProtocolloPL.ValoriPerOsso;
                var p = new Vector3(o[i], o[i + 1], o[i + 2]);
                var q = new Quaternion(o[i + 3], o[i + 4], o[i + 5], o[i + 6]);
                if (!Valido(p, q))
                {
                    continue;
                }
                p -= polso;                     // il polso dei dati finisce nell'ancora
                q.Normalize();
                if (sinistra)
                {
                    p.x = -p.x;
                    q = new Quaternion(q.x, -q.y, -q.z, q.w) * MezzoGiroY;
                }
                pezzo.Transform.localPosition = p;
                pezzo.Transform.localRotation = q * (pezzo.Pollice ? correzionePollice : correzioneDita);
            }
            Mostra(true);
            return true;
        }

        /// <summary>Nasconde la mano (per esempio prima della scelta).</summary>
        public void Nascondi() => Mostra(false);

        // Il polso dai punti medi del palmo e dei 4 metacarpi (ossa 0, 4, 8, 12, 16). Se in questo MANO non ci sono
        // tutti, resta quello di prima: la mano non salta di qualche centimetro
        private void AggiornaPolso(float[] o, int numeroOssa)
        {
            if (numeroOssa <= 16)
            {
                return;
            }
            for (int j = 0; j < 5; j++)
            {
                int i = 4 * j * ProtocolloPL.ValoriPerOsso;
                medi[j] = new Vector3(o[i], o[i + 1], o[i + 2]);
                if (!Valido(medi[j], new Quaternion(o[i + 3], o[i + 4], o[i + 5], o[i + 6])))
                {
                    return;
                }
            }
            polso = ManoRealistica.PosizionePolso(medi[0], medi[1], medi[2], medi[3], medi[4]);
        }

        private void Mostra(bool si)
        {
            if (visibile == si)
            {
                return;
            }
            visibile = si;
            modello.gameObject.SetActive(si);
        }

        private static bool Valido(Vector3 p, Quaternion q)
        {
            float norma = q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w;
            return Finito(p.x) && Finito(p.y) && Finito(p.z) && Finito(norma) && norma > 0.5f && norma < 2f;
        }

        // float.IsFinite non c'è nel profilo .NET 4.x usato dalla build UWP
        private static bool Finito(float valore) => !float.IsNaN(valore) && !float.IsInfinity(valore);
    }
}
