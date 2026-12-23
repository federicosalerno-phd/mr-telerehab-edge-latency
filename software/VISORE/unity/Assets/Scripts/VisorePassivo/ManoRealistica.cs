// MANOREALISTICA.CS - La mano virtuale "vera": una sola pelle che si piega alle nocche
// ===================================================================================
// Al posto dei 15 pezzi rigidi della mano protesica (MODEL) mostra una mano umana fatta
// di una sola pelle (skinned mesh), che si piega alle articolazioni come una mano vera.
// I modelli sono quelli del pacchetto XR Hands di Unity, una mano destra e una sinistra
// (Assets/XR Hands/.../HandVisualizer/Models), con le articolazioni di OpenXR: polso,
// metacarpi, falangi e punte, che corrispondono una per una ai 21 punti di MediaPipe.
// La scena li prepara con il menu PLP > Visore passivo > 1 - Configura la scena.
//
// Per ogni osso il server (scena_mano.py) manda il PUNTO MEDIO tra le due articolazioni
// e una rotazione con l'asse Y lungo l'osso (verso la punta) e l'asse Z verso il palmo.
// Qui:
//   - le correzioni tra gli assi del server e quelli del modello non si tarano a occhio:
//     all'avvio si applicano le regole del server alle articolazioni del modello fermo
//     (RotazioniComeIlServer) e la differenza con le ossa del modello è la correzione;
//   - il polso resta fermo nell'ancora, come attaccato all'avambraccio (PostoMano.cs), e
//     la mano gira attorno a lui. Dai punti medi del palmo e dei 4 metacarpi si ricava il
//     punto esatto del polso dei dati (PosizionePolso): da lì si misurano nocche e palmo;
//   - le dita prendono le rotazioni dei dati e le lunghezze del modello, ingrandito o
//     rimpicciolito alla grandezza della mano del paziente (mediana delle prime pose);
//   - i 4 metacarpi in più puntano esattamente sulla nocca dei dati (PuntaAllaNocca): nel
//     modello girano attorno a un perno diverso dal polso da cui li misura il server.
// La mano sinistra ha il suo modello, quindi non serve specchiare niente: i dati della
// mano sinistra (la destra sana, specchiata dal server) vanno dritti sul modello sinistro.
//
// Nell'app con il visore attivo (ManoRealisticaAttiva.cs) i dati non arrivano dal server ma
// dall'hand tracking del visore: ApplicaNelMondo riceve i 21 punti già specchiati, nel mondo,
// ne ricava le ossa con le stesse regole del server e mette il polso nel polso specchiato.

using System;
using System.Collections.Generic;
using UnityEngine;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Mano umana con la pelle (modelli XR Hands), mossa con le 20 ossa del messaggio MANO.</summary>
    public sealed class ManoRealistica : IManoVisore
    {
        /// <summary>Ossa nel messaggio MANO (scena_mano.NOMI_OSSA).</summary>
        public const int OssaServer = 20;

        private const int PuntiMediaPipe = 21;
        private const int CampioniGrandezza = 60;       // pose valide per stimare la grandezza della mano (~2 s)
        private const float SecondiTraCampioni = 0.03f; // come i MANO: con la mano fluida le immagini sono 60 al secondo
        private const float GrandezzaMinima = 0.75f;
        private const float GrandezzaMassima = 1.33f;
        private const float MinimoRiferimento = 0.05f;  // come _MIN_RIFERIMENTO in scena_mano.py

        // articolazione del modello (senza "R_"/"L_") di ogni osso del server, nell'ordine del messaggio MANO
        private static readonly string[] NomiOssa =
        {
            "Wrist",
            "ThumbMetacarpal", "ThumbProximal", "ThumbDistal",
            "IndexMetacarpal", "IndexProximal", "IndexIntermediate", "IndexDistal",
            "MiddleMetacarpal", "MiddleProximal", "MiddleIntermediate", "MiddleDistal",
            "RingMetacarpal", "RingProximal", "RingIntermediate", "RingDistal",
            "LittleMetacarpal", "LittleProximal", "LittleIntermediate", "LittleDistal",
        };

        // articolazione del modello che sta nel punto MediaPipe 0..20
        private static readonly string[] NomiPunti =
        {
            "Wrist",
            "ThumbMetacarpal", "ThumbProximal", "ThumbDistal", "ThumbTip",
            "IndexProximal", "IndexIntermediate", "IndexDistal", "IndexTip",
            "MiddleProximal", "MiddleIntermediate", "MiddleDistal", "MiddleTip",
            "RingProximal", "RingIntermediate", "RingDistal", "RingTip",
            "LittleProximal", "LittleIntermediate", "LittleDistal", "LittleTip",
        };

        // punti di inizio e di fine di ogni osso, come scena_mano.OSSA_DITA; -1 = centro del palmo
        private static readonly int[] Inizio = { 0, 1, 2, 3, 0, 5, 6, 7, 0, 9, 10, 11, 0, 13, 14, 15, 0, 17, 18, 19 };
        private static readonly int[] Fine = { -1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20 };
        private static readonly int[] Metacarpi = { 4, 8, 12, 16 };

        /// <summary>Un modello (destro o sinistro) pronto da muovere.</summary>
        private sealed class Modello
        {
            public Transform Radice;
            public readonly Transform[] Ossa = new Transform[OssaServer];
            public readonly int[] Genitore = new int[OssaServer];              // osso del server genitore, -1 = nessuno
            public readonly Quaternion[] GenitoreFermo = new Quaternion[OssaServer];
            public readonly Quaternion[] Correzione = new Quaternion[OssaServer];
            public readonly Quaternion[] Rotazione = new Quaternion[OssaServer];  // nel modello, ultima posa
            public Matrix4x4 DalModelloAlGenitoreDelPolso;
            public Matrix4x4 GenitoreDelPolsoNelModello;
            public Vector3 PolsoNellAncora;                                      // posizione locale del polso: l'origine della radice
            public float LunghezzaPalmo;                                         // 4 metacarpi, modello fermo
            public readonly Vector3[] PernoNelPolso = new Vector3[OssaServer];  // perno del metacarpo, assi del polso
            public readonly Vector3[] NoccaLocale = new Vector3[OssaServer];    // nocca (base del dito), assi del metacarpo
            public readonly float[] ScalaOsso = new float[OssaServer];          // scala dell'osso nel modello
        }

        private readonly Modello[] modelli = new Modello[2];    // 0 = destra, 1 = sinistra
        private readonly Transform ancora;
        private readonly bool normaleInvertita;
        private readonly Vector3[] puntiDalPolso = new Vector3[PuntiMediaPipe];             // ApplicaNelMondo
        private readonly Quaternion[] rotazioniDaiPunti = new Quaternion[OssaServer];
        private readonly float[] ossaDaiPunti = new float[OssaServer * ProtocolloPL.ValoriPerOsso];
        private readonly bool[] valido = new bool[OssaServer];
        private readonly Vector3[] medi = new Vector3[OssaServer];
        private readonly Quaternion[] dati = new Quaternion[OssaServer];
        private Vector3 polsoDati;                              // il polso ricavato dall'ultimo MANO, negli assi dei dati
        private readonly float[] campioni = new float[CampioniGrandezza];
        private int numeroCampioni;
        private float ultimoCampione = float.NegativeInfinity;
        private float grandezza = 1f;
        private Modello attivo;
        private bool visibile;

        /// <summary>Trova le ossa dei due modelli, calcola le correzioni e li nasconde fino al primo MANO.</summary>
        /// <param name="destra">Radice del modello della mano destra (XR Hands RightHand).</param>
        /// <param name="sinistra">Radice del modello della mano sinistra (XR Hands LeftHand).</param>
        /// <param name="normaleInvertita">Vero se il server gira con --inverti-normale-palmo.</param>
        /// <param name="problemi">Cosa manca (vuoto se è tutto a posto).</param>
        public ManoRealistica(Transform destra, Transform sinistra, bool normaleInvertita, out string problemi)
        {
            this.normaleInvertita = normaleInvertita;
            var elenco = new List<string>();
            modelli[0] = Prepara(destra, "R_", normaleInvertita, elenco);
            modelli[1] = Prepara(sinistra, "L_", normaleInvertita, elenco);
            ancora = new GameObject("Ancora mano realistica").transform;
            foreach (Transform radice in new[] { destra, sinistra })
            {
                if (radice != null)
                {
                    radice.gameObject.SetActive(false);
                }
            }
            problemi = string.Join("; ", elenco);
        }

        /// <summary>Vero se tutti e due i modelli hanno tutte le ossa.</summary>
        public bool Completa => modelli[0] != null && modelli[1] != null;

        /// <inheritdoc/>
        public int NumeroPezzi => attivo != null || Completa ? OssaServer : 0;

        /// <inheritdoc/>
        public bool Visibile => visibile;

        /// <summary>Grandezza del modello rispetto a quella originale (1 = come il modello).</summary>
        public float Grandezza => grandezza;

        /// <inheritdoc/>
        public void Posiziona(Transform testa, LatoMano lato, PostoMano posto)
        {
            bool sinistra = lato == LatoMano.Sinistra;
            AncoraMano.Metti(ancora, testa, sinistra, posto);
            PreparaModello(sinistra);
        }

        /// <inheritdoc/>
        public void SpostaPolso(Vector3 posizione)
        {
            if (ancora.parent == null)                  // solo con l'ancora nella stanza (Stanza, Specchio, versione attiva)
            {
                ancora.position = posizione;
            }
        }

        /// <summary>Per l'app con il visore attivo: la mano sta nel mondo, con il polso dove lo mette ApplicaNelMondo.</summary>
        /// <param name="lato">La mano da mostrare (la mancante, opposta a quella sana).</param>
        public void PreparaNelMondo(LatoMano lato)
        {
            ancora.SetParent(null, false);
            ancora.SetPositionAndRotation(Vector3.zero, Quaternion.identity);   // assi del mondo: i punti sono nel mondo
            PreparaModello(lato == LatoMano.Sinistra);
        }

        /// <summary>Applica una mano data dai 21 punti MediaPipe nel mondo (già specchiati): ossa come le farebbe il server.</summary>
        /// <param name="punti">I 21 punti (polso, pollice, indice, medio, anulare, mignolo), in metri, negli assi del mondo.</param>
        /// <returns>Vero se dopo la chiamata la mano è visibile.</returns>
        public bool ApplicaNelMondo(Vector3[] punti)
        {
            if (attivo == null)
            {
                return false;
            }
            if (punti == null || punti.Length < PuntiMediaPipe)
            {
                Mostra(false);
                return false;
            }
            Vector3 polso = punti[0];
            for (int i = 0; i < PuntiMediaPipe; i++)
            {
                puntiDalPolso[i] = punti[i] - polso;
            }
            // le 20 ossa come scena_mano.calcola_ossa: punto medio dei due estremi e rotazione con le regole del server
            RotazioniComeIlServer(puntiDalPolso, normaleInvertita, rotazioniDaiPunti);
            Vector3 centro = (puntiDalPolso[0] + puntiDalPolso[5] + puntiDalPolso[9] + puntiDalPolso[13]
                              + puntiDalPolso[17]) / 5f;
            for (int k = 0; k < OssaServer; k++)
            {
                Vector3 medio = 0.5f * (puntiDalPolso[Inizio[k]] + (Fine[k] < 0 ? centro : puntiDalPolso[Fine[k]]));
                Quaternion q = rotazioniDaiPunti[k];
                int i = k * ProtocolloPL.ValoriPerOsso;
                ossaDaiPunti[i] = medio.x;
                ossaDaiPunti[i + 1] = medio.y;
                ossaDaiPunti[i + 2] = medio.z;
                ossaDaiPunti[i + 3] = q.x;
                ossaDaiPunti[i + 4] = q.y;
                ossaDaiPunti[i + 5] = q.z;
                ossaDaiPunti[i + 6] = q.w;
            }
            ancora.position = polso;            // il polso resta nell'ancora: l'ancora va nel polso specchiato
            return Applica(true, ossaDaiPunti, OssaServer);
        }

        // Il modello del lato scelto sotto l'ancora, con il polso nell'origine; l'altro spento. Nascosto fino ai dati
        private void PreparaModello(bool sinistra)
        {
            Modello altro = modelli[sinistra ? 0 : 1];
            if (altro != null)
            {
                altro.Radice.gameObject.SetActive(false);
            }
            attivo = modelli[sinistra ? 1 : 0];
            if (attivo == null)
            {
                return;
            }
            attivo.Radice.SetParent(ancora, false);
            attivo.Radice.localPosition = Vector3.zero;
            attivo.Radice.localRotation = Quaternion.identity;
            attivo.Radice.localScale = Vector3.one * grandezza;
            attivo.Ossa[0].localPosition = attivo.PolsoNellAncora;
            attivo.Radice.gameObject.SetActive(false);      // compare con il primo MANO che ha la mano
            visibile = false;
        }

        /// <inheritdoc/>
        public bool Applica(MessaggioMano mano) => Applica(mano.Presente, mano.Ossa, mano.NumeroOssa);

        /// <inheritdoc/>
        public bool Applica(PosaMano posa) => Applica(posa.Presente, posa.Ossa, posa.NumeroOssa);

        /// <inheritdoc/>
        public void Nascondi() => Mostra(false);

        /// <summary>Gli assi che il server darebbe alle 20 ossa di una mano con questi 21 punti (scena_mano.calcola_ossa).</summary>
        /// <param name="punti">I 21 punti MediaPipe, negli assi di Unity.</param>
        /// <param name="normaleInvertita">Come --inverti-normale-palmo del server.</param>
        /// <param name="rotazioni">Uscita: 20 rotazioni, nell'ordine del messaggio MANO.</param>
        public static void RotazioniComeIlServer(Vector3[] punti, bool normaleInvertita, Quaternion[] rotazioni)
        {
            Vector3 centro = (punti[0] + punti[5] + punti[9] + punti[13] + punti[17]) / 5f;
            Vector3 normale = Vector3.Cross(punti[5] - punti[0], punti[17] - punti[0]);
            Vector3 trasversale = punti[17] - punti[5];
            bool conRiferimento = normale.magnitude >= 1e-9f && trasversale.magnitude >= 1e-9f;
            normale = normale.normalized;
            trasversale = trasversale.normalized;
            for (int k = 0; k < OssaServer; k++)
            {
                Vector3 su = (Fine[k] < 0 ? centro : punti[Fine[k]]) - punti[Inizio[k]];
                if (su.magnitude < 1e-9f)
                {
                    rotazioni[k] = Quaternion.identity;
                    continue;
                }
                su = su.normalized;
                Vector3 riferimento = Vector3.zero;
                if (conRiferimento)
                {
                    bool pollice = k >= 1 && k <= 3;
                    riferimento = pollice ? normale - Vector3.Dot(su, normale) * su : Vector3.Cross(su, trasversale);
                    if (normaleInvertita)
                    {
                        riferimento = -riferimento;
                    }
                }
                rotazioni[k] = riferimento.magnitude >= MinimoRiferimento
                    ? Quaternion.LookRotation(riferimento.normalized, su)
                    : Quaternion.FromToRotation(Vector3.up, su);
            }
        }

        /// <summary>Il polso (punto MediaPipe 0) ricavato dai punti medi del palmo e dei 4 metacarpi.</summary>
        /// <remarks>
        /// Palmo: m0 = (P0 + C) / 2 con C = (P0 + P5 + P9 + P13 + P17) / 5; metacarpi: m = (P0 + Pbase) / 2.
        /// Mettendo insieme: P0 = 5·m0 − (m4 + m8 + m12 + m16).
        /// </remarks>
        public static Vector3 PosizionePolso(Vector3 palmo, Vector3 indice, Vector3 medio, Vector3 anulare, Vector3 mignolo)
        {
            return 5f * palmo - (indice + medio + anulare + mignolo);
        }

        private bool Applica(bool presente, float[] o, int numeroOssa)
        {
            if (attivo == null)
            {
                return false;
            }
            if (!presente || numeroOssa < OssaServer)
            {
                Mostra(false);
                return false;
            }
            for (int k = 0; k < OssaServer; k++)
            {
                int i = k * ProtocolloPL.ValoriPerOsso;
                var p = new Vector3(o[i], o[i + 1], o[i + 2]);
                var q = new Quaternion(o[i + 3], o[i + 4], o[i + 5], o[i + 6]);
                valido[k] = Valido(p, q);
                if (valido[k])
                {
                    q.Normalize();
                    medi[k] = p;
                    dati[k] = q;
                }
            }
            Modello m = attivo;
            bool polsoValido = valido[0] && valido[4] && valido[8] && valido[12] && valido[16];
            if (polsoValido)
            {
                polsoDati = PosizionePolso(medi[0], medi[4], medi[8], medi[12], medi[16]);
                float palmo = 0f;
                foreach (int k in Metacarpi)
                {
                    palmo += 2f * Vector3.Distance(medi[k], polsoDati);
                }
                AggiornaGrandezza(palmo / m.LunghezzaPalmo);
                m.Radice.localScale = Vector3.one * grandezza;
            }
            m.Ossa[0].localPosition = m.PolsoNellAncora;    // il polso resta nell'ancora: la mano gira attorno a lui
            for (int k = 0; k < OssaServer; k++)
            {
                if (valido[k])
                {
                    m.Rotazione[k] = dati[k] * m.Correzione[k];
                    if (polsoValido && k > 0 && Array.IndexOf(Metacarpi, k) >= 0)
                    {
                        PuntaAllaNocca(m, k);
                    }
                }
                Quaternion genitore = m.Genitore[k] >= 0 ? m.Rotazione[m.Genitore[k]] : m.GenitoreFermo[k];
                m.Ossa[k].localRotation = Quaternion.Inverse(genitore) * m.Rotazione[k];
            }
            Mostra(true);
            return true;
        }

        // Il server misura il metacarpo dal polso alla nocca, ma nel modello il metacarpo gira attorno al suo perno,
        // qualche centimetro più avanti del polso: con il palmo che si incurva (pugno) la nocca finirebbe a qualche
        // millimetro dal suo posto. Si aggiunge la rotazione più piccola che punta il metacarpo sulla nocca dei dati
        // (P_base = 2·m − P0); il rollio resta quello dato dagli assi del server.
        // Negli assi della radice il polso è nell'origine, quindi la nocca è P_base − P0 = 2·(m − P0).
        private void PuntaAllaNocca(Modello m, int k)
        {
            Transform polso = m.Ossa[0];
            Matrix4x4 polsoNelModello = m.GenitoreDelPolsoNelModello
                                        * Matrix4x4.TRS(polso.localPosition, polso.localRotation, polso.localScale);
            Vector3 perno = polsoNelModello.MultiplyPoint3x4(m.PernoNelPolso[k]);
            Vector3 nocca = 2f * (medi[k] - polsoDati) / grandezza;
            Vector3 adesso = m.Rotazione[k] * (m.ScalaOsso[k] * m.NoccaLocale[k]);
            Vector3 voluta = nocca - perno;
            if (adesso.sqrMagnitude > 1e-12f && voluta.sqrMagnitude > 1e-12f)
            {
                m.Rotazione[k] = Quaternion.FromToRotation(adesso, voluta) * m.Rotazione[k];
            }
        }

        // La grandezza è la mediana dei rapporti "palmo dei dati / palmo del modello" delle prime pose valide,
        // poi resta ferma: una mano che cambia grandezza mentre si muove sembrerebbe "respirare".
        // Al massimo un campione ogni 30 ms: con la mano fluida le pose sono 60 al secondo (anche ripetute).
        private void AggiornaGrandezza(float rapporto)
        {
            float adesso = Time.unscaledTime;
            if (numeroCampioni >= CampioniGrandezza || adesso - ultimoCampione < SecondiTraCampioni
                || !Finito(rapporto) || rapporto < 0.5f || rapporto > 2f)
            {
                return;
            }
            ultimoCampione = adesso;
            int i = numeroCampioni++;
            while (i > 0 && campioni[i - 1] > rapporto)      // inserimento ordinato: la mediana è a metà
            {
                campioni[i] = campioni[i - 1];
                i--;
            }
            campioni[i] = rapporto;
            int n = numeroCampioni;
            float mediana = n % 2 == 1 ? campioni[n / 2] : 0.5f * (campioni[n / 2 - 1] + campioni[n / 2]);
            grandezza = Mathf.Clamp(mediana, GrandezzaMinima, GrandezzaMassima);
        }

        private void Mostra(bool si)
        {
            if (attivo == null || visibile == si)
            {
                return;
            }
            visibile = si;
            attivo.Radice.gameObject.SetActive(si);
        }

        // Cerca le ossa, calcola le correzioni dal modello fermo; null (e il motivo in "problemi") se manca qualcosa.
        private static Modello Prepara(Transform radice, string prefisso, bool normaleInvertita, List<string> problemi)
        {
            string lato = prefisso == "R_" ? "destra" : "sinistra";
            if (radice == null)
            {
                problemi.Add($"manca il modello della mano {lato}");
                return null;
            }
            var perNome = new Dictionary<string, Transform>();
            foreach (Transform t in radice.GetComponentsInChildren<Transform>(true))
            {
                if (!perNome.ContainsKey(t.name))
                {
                    perNome.Add(t.name, t);
                }
            }
            var assenti = new List<string>();
            var modello = new Modello { Radice = radice };
            var punti = new Vector3[PuntiMediaPipe];
            for (int i = 0; i < PuntiMediaPipe; i++)
            {
                if (perNome.TryGetValue(prefisso + NomiPunti[i], out Transform t))
                {
                    punti[i] = MatriceNelModello(t, radice).MultiplyPoint3x4(Vector3.zero);
                }
                else
                {
                    assenti.Add(prefisso + NomiPunti[i]);
                }
            }
            for (int k = 0; k < OssaServer; k++)
            {
                if (!perNome.TryGetValue(prefisso + NomiOssa[k], out modello.Ossa[k]))
                {
                    assenti.Add(prefisso + NomiOssa[k]);
                }
            }
            if (assenti.Count > 0)
            {
                problemi.Add($"mano {lato}: mancano {string.Join(", ", new HashSet<string>(assenti))}");
                return null;
            }
            var serverFermo = new Quaternion[OssaServer];
            RotazioniComeIlServer(punti, normaleInvertita, serverFermo);
            for (int k = 0; k < OssaServer; k++)
            {
                Transform osso = modello.Ossa[k];
                modello.Rotazione[k] = RotazioneNelModello(osso, radice);
                modello.Correzione[k] = Quaternion.Inverse(serverFermo[k]) * modello.Rotazione[k];
                modello.Genitore[k] = Array.IndexOf(modello.Ossa, osso.parent);
                // il modello deve essere fatto come XR Hands: ogni osso (tranne il polso) figlio diretto di un altro
                // osso del server che viene prima, e scale positive e uguali nei tre assi (i conti non le guardano)
                if (modello.Genitore[k] >= k || (k > 0 && modello.Genitore[k] < 0))
                {
                    problemi.Add($"mano {lato}: {osso.name} non è figlio diretto di un osso che viene prima");
                    return null;
                }
                Matrix4x4 m = MatriceNelModello(osso, radice);
                float sx = m.GetColumn(0).magnitude;
                float sy = m.GetColumn(1).magnitude;
                float sz = m.GetColumn(2).magnitude;
                if (m.determinant <= 0f || Mathf.Abs(sx - sy) > 1e-3f * sx || Mathf.Abs(sx - sz) > 1e-3f * sx)
                {
                    problemi.Add($"mano {lato}: {osso.name} ha una scala negativa o diversa nei tre assi");
                    return null;
                }
                modello.GenitoreFermo[k] = modello.Genitore[k] < 0 ? RotazioneNelModello(osso.parent, radice)
                                                                   : Quaternion.identity;
                modello.ScalaOsso[k] = sx;
                if (Array.IndexOf(Metacarpi, k) >= 0)
                {
                    if (modello.Genitore[k] != 0)
                    {
                        problemi.Add($"mano {lato}: {osso.name} non è figlio diretto del polso");
                        return null;
                    }
                    Transform nocca = perNome[prefisso + NomiPunti[Fine[k]]];
                    modello.PernoNelPolso[k] = osso.localPosition;
                    modello.NoccaLocale[k] = osso.InverseTransformPoint(nocca.position);   // unità dell'osso
                }
            }
            modello.GenitoreDelPolsoNelModello = MatriceNelModello(modello.Ossa[0].parent, radice);
            modello.DalModelloAlGenitoreDelPolso = modello.GenitoreDelPolsoNelModello.inverse;
            modello.PolsoNellAncora = modello.DalModelloAlGenitoreDelPolso.MultiplyPoint3x4(Vector3.zero);
            foreach (int k in Metacarpi)
            {
                modello.LunghezzaPalmo += Vector3.Distance(punti[Fine[k]], punti[0]);
            }
            if (modello.LunghezzaPalmo < 1e-4f)
            {
                problemi.Add($"mano {lato}: palmo di lunghezza nulla");
                return null;
            }
            // niente collider: con la mano davanti agli occhi lo sguardo e i raggi di MRTK ci si fermerebbero sopra
            foreach (Collider collider in radice.GetComponentsInChildren<Collider>(true))
            {
                collider.enabled = false;
            }
            return modello;
        }

        // Rotazione di t negli assi della radice del modello (le scale delle ossa sono positive)
        private static Quaternion RotazioneNelModello(Transform t, Transform radice)
        {
            Quaternion r = Quaternion.identity;
            for (Transform x = t; x != null && x != radice; x = x.parent)
            {
                r = x.localRotation * r;
            }
            return r;
        }

        // Dagli assi locali di t a quelli della radice del modello (identità se t è la radice)
        private static Matrix4x4 MatriceNelModello(Transform t, Transform radice)
        {
            Matrix4x4 m = Matrix4x4.identity;
            for (Transform x = t; x != null && x != radice; x = x.parent)
            {
                m = Matrix4x4.TRS(x.localPosition, x.localRotation, x.localScale) * m;
            }
            return m;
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
