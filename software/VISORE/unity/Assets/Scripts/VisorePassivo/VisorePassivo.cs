// VISOREPASSIVO.CS - L'app del visore in versione passiva
// ======================================================
// Il visore non calcola nulla: mostra quello che gli arriva dal PC paziente.
//   MANO      (UDP 5053) -> muove la mano virtuale (ManoRealistica, o la vecchia ManoVirtuale)
//   GIUDIZIO  (UDP 5054) -> esercizio e colore del riquadro (PannelloVisore)
// e per ogni messaggio rimanda al PC una RICEVUTA con tre orari del visore:
// arrivo (thread di ricezione), "mostrato" e invio. Attenzione: "mostrato" è
// l'istante in cui la mano è stata APPLICATA alla scena (qui in Update); il
// fotogramma viene disegnato dopo e arriva all'occhio almeno un fotogramma più
// tardi (16,7 ms a 60 Hz): quel tratto finale qui non si misura.
//
// Mano FLUIDA (pulsante di mezzo del pannello, o campo "manoFluida"): i MANO non si
// applicano appena arrivano, si riproducono a ritmo costante con le pose di mezzo, con un
// piccolo ritardo (RiproduzioneFluida). La ricevuta di ogni MANO parte quando la
// riproduzione arriva alla sua posa, quindi quel ritardo finisce nelle misure.
// Mano DIRETTA: ogni MANO si applica appena arriva, come prima.
//
// All'avvio il pannello chiede quale mano mostrare. Poi, come nella versione attiva, la
// mano sta nel punto specchiato della mano sana che il visore vede con il suo hand
// tracking (Riferimento = Specchio, dal 10/11; dita e forma dalla rete). Con il campo
// "riferimento" può invece seguire la testa o restare ferma dove compare. La vecchia app "attiva"
// (HandTracking, con l'hand tracking del visore) in questa scena è spenta ma non cancellata.
// Dal 23/11 l'app ha tre scene: Menu (si sceglie la modalità), Passive (questa) e Active (la
// versione attiva, con HandTracking acceso); il pulsante Menu del pannello torna al menu.
// Lasciando la scena, OnDestroy chiude le porte UDP: rientrando si riaprono.

using System;
using System.Collections.Generic;
using System.Net.Sockets;
using System.Text;
using UnityEngine;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Cosa fare all'avvio.</summary>
    public enum SceltaIniziale
    {
        /// <summary>Chiedere con il pannello (uso normale).</summary>
        Chiedi,

        /// <summary>Mano destra senza chiedere (prove).</summary>
        Destra,

        /// <summary>Mano sinistra senza chiedere (prove).</summary>
        Sinistra,
    }

    /// <summary>Riceve MANO e GIUDIZIO, li mostra e rimanda le ricevute.</summary>
    [DisallowMultipleComponent]
    public sealed class VisorePassivo : MonoBehaviour
    {
        private const string Prefisso = "[VisorePassivo] ";
        private const float SecondiSenzaMessaggi = 2f;     // oltre, la riga di stato dice "in attesa"
        private const float SecondiTraControlliIp = 5f;    // in attesa, ogni quanto si rileggono gli IP
        private const float SecondiImmagineLunga = 0.025f; // a 60 Hz un'immagine oltre 25 ms ne ha saltata almeno una
        private const float DistanzaMassimaManoSanaM = 0.8f;    // più lontano dalla testa non è la mano del paziente

        [Header("Rete (le stesse porte di pc_paziente.py)")]
        [SerializeField] private int portaMano = 5053;
        [SerializeField] private int portaGiudizio = 5054;

        [Header("Oggetti della scena")]
        [Tooltip("La mano protesica (MODEL)")]
        [SerializeField] private Transform modelloMano;
        [Tooltip("Il pannello Menus/ExercisesMenu")]
        [SerializeField] private Transform pannello;
        [Tooltip("La vecchia app attiva (HandTracking): viene spenta all'avvio")]
        [SerializeField] private Behaviour vecchiaApp;

        [Header("A cosa resta legata la mano")]
        [Tooltip("Specchio = come la versione attiva: simmetrica alla mano sana vista dal visore, ferma nella stanza "
                 + "(dal 10/11); Testa = segue lo sguardo e spunta da sotto; Stanza = resta ferma dove compare")]
        [SerializeField] private RiferimentoMano riferimento = RiferimentoMano.Specchio;
        [Tooltip("Il componente che dice dove il visore vede la mano sana (PolsoSanoDalVisore, hand tracking di MRTK): "
                 + "serve a Specchio. Senza, la mano resta dove compare")]
        [SerializeField] private MonoBehaviour fontePolsoSano;

        // La mano legata alla testa spunta dal bordo basso del campo visivo, con il polso appena fuori
        // (HoloLens 2 vede circa ±14,5 gradi in verticale): vedi PostoMano.cs.
        [Header("Polso della mano che segue la testa (metri dagli occhi, negli assi del corpo)")]
        [Tooltip("Il polso davanti al petto, come attaccato a un avambraccio che arriva da sotto (vedi PostoMano.cs)")]
        [Min(0f)] [SerializeField] private float avantiTesta = 0.35f;
        [Min(0f)] [SerializeField] private float sottoTesta = 0.30f;
        [Min(0f)] [SerializeField] private float latoTesta = 0.10f;
        [Tooltip("Gradi di cui la testa 'guarda in giù' verso la mano: la mano si vede un po' dall'alto, come la propria. "
                 + "Con 0,35 / 0,30 e 24 gradi il polso è a -16,6 gradi, 2 gradi sotto il bordo basso del campo visivo "
                 + "(circa -14,5): più gradi = mano più in alto nella vista")]
        [Range(0f, 45f)] [SerializeField] private float inclinazioneTesta = 24f;

        // valori scelti quando l'ancora era il centro della mano: ora dicono dove sta il polso (non ritarati)
        [Header("Polso della mano ferma nella stanza (metri, dagli occhi, al momento della scelta)")]
        [Min(0f)] [SerializeField] private float avanti = 0.40f;
        [Min(0f)] [SerializeField] private float sotto = 0.25f;
        [Min(0f)] [SerializeField] private float lato = 0.15f;

        [Header("Mano fluida (si cambia anche dal pannello, prima di scegliere la mano)")]
        [Tooltip("Sì = i MANO si riproducono a ritmo costante con le pose di mezzo (60 al secondo), con un "
                 + "piccolo ritardo; No = ogni MANO si applica appena arriva (mano diretta, come prima)")]
        [SerializeField] private bool manoFluida = true;
        [Tooltip("Margine aggiunto al ritardo di riproduzione calcolato (ms)")]
        [SerializeField] private float margineFluidaMs = 3f;

        [Header("Mano realistica (pelle che si piega alle nocche)")]
        [Tooltip("Sì = mano umana (modelli XR Hands, sotto 'MANO REALISTICA'); No = la vecchia mano protesica (MODEL)")]
        [SerializeField] private bool usaManoRealistica = true;
        [SerializeField] private Transform manoRealisticaDestra;
        [SerializeField] private Transform manoRealisticaSinistra;
        [Tooltip("Sì solo se il server gira con --inverti-normale-palmo")]
        [SerializeField] private bool normalePalmoInvertita = false;

        [Header("Pannello davanti al paziente (metri, gradi)")]
        [Tooltip("Sì = all'inizio di ogni fase il pannello si mette davanti agli occhi e poi segue lo sguardo con "
                 + "calma; No = resta dove è nella scena, come prima")]
        [SerializeField] private bool pannelloSegueLoSguardo = true;
        [SerializeField] private float distanzaPannello = 1.0f;
        [Tooltip("Centro della barra del titolo sopra la linea dello sguardo: 0,10 m a 1 m = circa +5,7 gradi; "
                 + "la mano di esempio arriva fino a circa -7 gradi (campo visivo ±14,5). Fino al 23/11 era 0,19 m "
                 + "(+11 gradi): barra e mano di esempio stavano troppo in alto")]
        [SerializeField] private float altezzaPannello = 0.10f;
        [Tooltip("Il pannello torna davanti agli occhi quando lo sguardo se ne allontana di lato più di così "
                 + "(la barra è larga circa ±11 gradi, il campo visivo ±21,5)")]
        [SerializeField] private float sogliaPannelloGradi = 10f;
        [Tooltip("Lo stesso in verticale, quando il pannello sale (testa che si abbassa); quando scende si tollera "
                 + "il triplo. Con 2 gradi barra e mano di esempio restano dentro il campo visivo (±14,5)")]
        [SerializeField] private float sogliaPannelloVerticaleGradi = 2f;
        [Tooltip("Sì = sul pannello resta il pulsante Menu (TitleBar/ButtonExit, collegato da BackToMenuButton) per "
                 + "tornare al menu iniziale: scena Passive. È spento (grigio) mentre dal PC arrivano messaggi, così un "
                 + "pizzico dell'esercizio non chiude la prova. No = nascosto, come nella vecchia scena unica")]
        [SerializeField] private bool mostraPulsanteMenu = false;

        [Header("Correzioni fisse dei pezzi della vecchia mano protesica (gradi)")]
        [SerializeField] private Vector3 correzioneDita = new Vector3(0f, 180f, 0f);
        [SerializeField] private Vector3 correzionePollice = new Vector3(0f, -90f, 0f);

        [Header("Prove")]
        [Tooltip("Chiedi = pannello; Destra/Sinistra = scelta automatica (per le prove nell'Editor)")]
        [SerializeField] private SceltaIniziale sceltaAllAvvio = SceltaIniziale.Chiedi;
        [Tooltip("Ogni quanti secondi scrivere i contatori nel log")]
        [SerializeField] private float secondiTraRiepiloghi = 5f;

        private RicevitoreUdp ricevitore;
        private IManoVisore mano;
        private PannelloVisore schermo;
        private Transform testaPaziente;           // la camera, per tenere il pannello davanti agli occhi
        private bool manoDaPosizionare;            // scelta fatta quando non c'era ancora una camera
        private bool sessioneIniziata;
        private LatoMano latoScelto;
        private string ipVisore = "";
        private float prossimoStato;
        private float prossimoControlloIp;
        private float prossimoRiepilogo;
        private long manoPrima;
        private long giudiziPrima;
        private float istantePrima;
        private bool fluidaAttiva;
        private RiproduzioneFluida riproduzione;
        private PianoSpecchio specchio;                // Riferimento = Specchio: fissato alla scelta della mano
        private bool specchioPronto;
        private int immaginiSpecchio;                  // per il riepilogo: immagini in Specchio e con la mano sana vista
        private int immaginiManoSanaVista;
        private IPolsoSano polsoSano;                  // fontePolsoSano, o un IPolsoSano sullo stesso oggetto
        private readonly PosaMano posa = new PosaMano();
        private readonly List<Arrivo> arriviMano = new List<Arrivo>(64);      // liste riusate: niente memoria nuova
        private readonly List<Arrivo> raggiunti = new List<Arrivo>(64);       // a ogni immagine (meno pause del GC)
        private readonly List<Arrivo> nonMostrati = new List<Arrivo>(64);
        private int immagini;
        private int immaginiLunghe;
        private float immagineMassima;

        /// <summary>Vero dopo la scelta della mano.</summary>
        public bool SessioneIniziata => sessioneIniziata;

        /// <summary>Il ricevitore UDP (null se le porte non si sono aperte).</summary>
        public RicevitoreUdp Ricevitore => ricevitore;

        /// <summary>Sceglie la mano e fa partire la sessione (lo chiama il pannello; utile anche nelle prove).</summary>
        public void ScegliMano(LatoMano scelta)
        {
            if (sessioneIniziata)
            {
                return;
            }
            latoScelto = scelta;
            PosizionaMano();
            fluidaAttiva = manoFluida && ricevitore != null;
            if (fluidaAttiva)
            {
                riproduzione = new RiproduzioneFluida(margineFluidaMs);
                ricevitore.FilaMano = true;
            }
            Debug.Log(Prefisso + (fluidaAttiva
                ? $"mano FLUIDA: riproduzione a ritmo costante con le pose di mezzo, margine {margineFluidaMs:0.0} ms"
                : "mano DIRETTA: ogni MANO si applica appena arriva"));
            schermo?.MostraSessione(scelta);
            sessioneIniziata = true;
        }

        private void CambiaFluida(bool si)
        {
            manoFluida = si;
            Debug.Log(Prefisso + "pulsante del pannello: mano " + (si ? "FLUIDA" : "DIRETTA"));
        }

        // Mette la mano davanti al paziente, dalla parte scelta, legata alla testa o alla stanza
        private void PosizionaMano()
        {
            bool testa = riferimento == RiferimentoMano.Testa;
            var posto = new PostoMano
            {
                Riferimento = riferimento,
                AvantiM = testa ? avantiTesta : avanti,
                SottoM = testa ? sottoTesta : sotto,
                LatoM = testa ? latoTesta : lato,
                InclinazioneGradi = testa ? inclinazioneTesta : 0f,
            };
            Camera camera = Camera.main;
            if (camera == null)
            {
                // si riprova in Update appena c'è una camera: senza, la mano realistica non saprebbe dove comparire
                Debug.LogWarning(Prefisso + "nessuna camera principale: la mano si posiziona appena ce n'è una");
                manoDaPosizionare = true;
                return;
            }
            manoDaPosizionare = false;
            mano?.Posiziona(camera.transform, latoScelto, posto);
            specchio = new PianoSpecchio(camera.transform);      // lo specchio è quello della testa di adesso
            specchioPronto = riferimento == RiferimentoMano.Specchio;
            Debug.Log(Prefisso + $"mano scelta: {latoScelto}; polso {posto.AvantiM:0.00} m avanti, {posto.SottoM:0.00} m "
                      + $"sotto gli occhi, {posto.LatoM:0.00} m a {NomeLato(latoScelto)}, "
                      + (testa
                          ? $"testa inclinata di {posto.InclinazioneGradi:0} gradi (polso a "
                            + $"{AncoraMano.GradiSottoLoSguardo(posto):0.0} gradi sotto il centro della vista), segue la testa"
                          : riferimento == RiferimentoMano.Specchio
                              ? $"poi nel punto specchiato del polso della mano {NomeLato(Opposto(latoScelto))} vista dal "
                                + "visore (piano per la testa di adesso), ferma nella stanza"
                              : "ferma nella stanza"));
            if (specchioPronto)
            {
                Debug.Log(Prefisso + $"specchio: piano per la testa in {specchio.Origine:F3}, perpendicolare a "
                          + $"{specchio.Destra:F2} (destra del corpo)");
            }
            if (specchioPronto && polsoSano == null)
            {
                Debug.LogWarning(Prefisso + "Riferimento = Specchio senza un componente che veda la mano sana "
                                 + "(PolsoSanoDalVisore): la mano resta dove compare. Rifare il menu PLP > Visore passivo > 3");
            }
            if (testa)
            {
                // il bordo basso vero del campo visivo (sul visore le proiezioni dei due occhi non sono centrate): se il
                // polso non gli sta almeno un grado sotto, in fondo alla vista si vede il taglio del polso
                string bordo = camera.stereoEnabled
                    ? $"occhio sinistro {BordoBasso(camera.GetStereoProjectionMatrix(Camera.StereoscopicEye.Left)):0.0}, "
                      + $"destro {BordoBasso(camera.GetStereoProjectionMatrix(Camera.StereoscopicEye.Right)):0.0}"
                    : $"camera {BordoBasso(camera.projectionMatrix):0.0}";
                Debug.Log(Prefisso + $"bordo basso del campo visivo (gradi): {bordo}; polso a "
                          + $"{-AncoraMano.GradiSottoLoSguardo(posto):0.0}");
            }
        }

        // Angolo del bordo basso di una proiezione: gradi, negativo = sotto il centro della vista
        private static float BordoBasso(Matrix4x4 p) => Mathf.Atan((p.m12 - 1f) / p.m11) * Mathf.Rad2Deg;

        // Riferimento = Specchio: il polso della mano virtuale va nel punto specchiato del polso della mano sana, se il
        // visore la vede in questa immagine; altrimenti resta dov'era (all'inizio: dove è comparsa)
        private void SeguiManoSana()
        {
            if (!specchioPronto || !sessioneIniziata || mano == null)
            {
                return;
            }
            immaginiSpecchio++;
            // una mano lontana dalla testa (per esempio quella di chi assiste il paziente) non è la mano sana
            if (polsoSano != null && polsoSano.ProvaPolso(Opposto(latoScelto), out Vector3 polso)
                && (testaPaziente == null || Vector3.Distance(polso, testaPaziente.position) <= DistanzaMassimaManoSanaM))
            {
                immaginiManoSanaVista++;
                mano.SpostaPolso(specchio.Specchia(polso));
            }
        }

        private static LatoMano Opposto(LatoMano lato) => lato == LatoMano.Destra ? LatoMano.Sinistra : LatoMano.Destra;

#if UNITY_EDITOR
        private bool daRiposizionare;

        // Solo nell'Editor, durante il Play: un valore cambiato nell'Inspector sposta subito la mano
        // (per la taratura, anche con Holographic Remoting). Qui Unity non lascia accendere o spegnere
        // oggetti, quindi la mano si sposta al prossimo Update. Nella build questo codice non c'è.
        private void OnValidate()
        {
            if (fontePolsoSano != null && !(fontePolsoSano is IPolsoSano))
            {
                Debug.LogWarning(Prefisso + $"Fonte Polso Sano: {fontePolsoSano.GetType().Name} non dice dove sta la mano "
                                 + "sana; serve PolsoSanoDalVisore");
            }
            daRiposizionare = Application.isPlaying && sessioneIniziata;
        }
#endif

        private void Awake()
        {
            // niente pila delle chiamate nei messaggi normali del log: costa tempo a ogni riga
            Application.SetStackTraceLogType(LogType.Log, StackTraceLogType.None);
            if (vecchiaApp != null && vecchiaApp.enabled)
            {
                vecchiaApp.enabled = false;     // la sua Start non parte: niente hand tracking né porta 5052
                Debug.Log(Prefisso + $"vecchia app attiva ({vecchiaApp.GetType().Name}) spenta");
            }
        }

        // Visore tolto dalla testa, app sospesa: i messaggi rimasti nelle caselle non sono "mostrati"
        // davvero (lo sarebbero solo alla ripresa); le loro ricevute partono con t_mostrato = 0 e il log
        // segna inizio e fine della pausa, così si possono escludere dalle misure.
        private void OnApplicationPause(bool inPausa)
        {
            if (ricevitore == null)
            {
                return;
            }
            int tolti = SvuotaSenzaMostrare();
            Debug.Log(Prefisso + $"{(inPausa ? "app in pausa" : "app ripresa")} (orologio del visore "
                      + $"{OrologioVisore.OraNs()} ns); messaggi in attesa dati come non mostrati: {tolti}");
        }

        private void OnApplicationFocus(bool primoPiano)
        {
            Debug.Log(Prefisso + $"{(primoPiano ? "app in primo piano" : "app non più in primo piano")} "
                      + $"(orologio del visore {OrologioVisore.OraNs()} ns)");
        }

        private void Start()
        {
            Debug.Log(Prefisso + $"cronometro: {OrologioVisore.ScattiAlSecondo} scatti/s, alta risoluzione = "
                      + OrologioVisore.AltaRisoluzione);
            PreparaMano();
            polsoSano = fontePolsoSano as IPolsoSano ?? GetComponent<IPolsoSano>();
            PreparaPannello();
            AggiornaIp();
            Debug.Log(Prefisso + "IP del visore: " + ipVisore);
            ApriPorte();
            switch (sceltaAllAvvio)
            {
                case SceltaIniziale.Destra:
                    ScegliMano(LatoMano.Destra);
                    break;
                case SceltaIniziale.Sinistra:
                    ScegliMano(LatoMano.Sinistra);
                    break;
                default:
                    if (schermo == null)
                    {
                        // senza pannello nessuno potrebbe scegliere: meglio una mano che nessuna
                        Debug.LogError(Prefisso + "pannello assente: scelgo la mano DESTRA senza chiedere");
                        ScegliMano(LatoMano.Destra);
                    }
                    else
                    {
                        schermo.MostraScelta(ScegliMano, manoFluida, CambiaFluida);
                    }
                    break;
            }
            istantePrima = Time.realtimeSinceStartup;
        }

        private void Update()
        {
            // immagini saltate: anche queste fanno andare la mano a scatti (riepilogo nel log)
            float durata = Time.unscaledDeltaTime;
            immagini++;
            if (durata > SecondiImmagineLunga)
            {
                immaginiLunghe++;
            }
            immagineMassima = Mathf.Max(immagineMassima, durata);
#if UNITY_EDITOR
            if (daRiposizionare)
            {
                daRiposizionare = false;
                PosizionaMano();
            }
#endif
            if (testaPaziente == null && Camera.main != null)
            {
                testaPaziente = Camera.main.transform;
            }
            if (manoDaPosizionare && testaPaziente != null)
            {
                PosizionaMano();
            }
            schermo?.Segui(testaPaziente, durata);
            try
            {
                SeguiManoSana();
            }
            catch (Exception errore)
            {
                // un errore della mano sana non deve fermare MANO, GIUDIZIO e ricevute qui sotto: si smette di seguirla
                specchioPronto = false;
                Debug.LogException(errore);
            }
            if (ricevitore == null)
            {
                return;
            }
            AggiornaPulsanteMenu();
            if (fluidaAttiva)
            {
                AggiornaManoFluida();
            }
            else
            {
                Arrivo arrivoMano = ricevitore.PrendiMano();
                if (arrivoMano != null)
                {
                    long tMostratoNs = 0;
                    try
                    {
                        if (sessioneIniziata && mano != null)
                        {
                            mano.Applica((MessaggioMano)arrivoMano.Messaggio);
                            tMostratoNs = OrologioVisore.OraNs();     // "applicata alla scena", prima del disegno
                        }
                    }
                    finally
                    {
                        ricevitore.MandaRicevuta(arrivoMano, tMostratoNs);    // una ricevuta sempre, anche dopo un errore
                    }
                }
            }
            Arrivo arrivoGiudizio = ricevitore.PrendiGiudizio();
            if (arrivoGiudizio != null)
            {
                long tMostratoNs = 0;
                try
                {
                    if (sessioneIniziata && schermo != null)
                    {
                        schermo.ApplicaGiudizio((MessaggioGiudizio)arrivoGiudizio.Messaggio);
                        tMostratoNs = OrologioVisore.OraNs();
                    }
                }
                finally
                {
                    ricevitore.MandaRicevuta(arrivoGiudizio, tMostratoNs);
                }
            }
            float adesso = Time.realtimeSinceStartup;
            if (adesso >= prossimoStato)
            {
                prossimoStato = adesso + 1f;
                AggiornaStato(adesso);
            }
            if (secondiTraRiepiloghi > 0f && adesso >= prossimoRiepilogo)
            {
                prossimoRiepilogo = adesso + secondiTraRiepiloghi;
                ScriviRiepilogo();
            }
        }

        private void OnDestroy()
        {
            if (ricevitore != null)
            {
                ScriviRiepilogo();
                SvuotaSenzaMostrare();      // app che si chiude: anche i messaggi in attesa hanno la loro ricevuta
                ricevitore.Dispose();
                ricevitore = null;
            }
        }

        // Toglie i messaggi in attesa (caselle, fila e riproduzione) e rimanda le loro ricevute come "non mostrati"
        private int SvuotaSenzaMostrare()
        {
            int tolti = ricevitore.SvuotaSenzaMostrare();
            if (riproduzione != null)
            {
                riproduzione.Svuota(nonMostrati);
                foreach (Arrivo arrivo in nonMostrati)
                {
                    ricevitore.MandaRicevuta(arrivo, 0);
                }
                tolti += nonMostrati.Count;
                nonMostrati.Clear();
            }
            return tolti;
        }

        // Mano fluida: tutti i MANO arrivati in fila, poi la posa di questa immagine. Le ricevute partono
        // per i MANO a cui la riproduzione è arrivata (t_mostrato) e per quelli che non verranno mostrati (0).
        private void AggiornaManoFluida()
        {
            long tMostratoNs = 0;
            int messiInFila = 0;
            try
            {
                ricevitore.PrendiTuttiMano(arriviMano);
                for (; messiInFila < arriviMano.Count; messiInFila++)
                {
                    riproduzione.Aggiungi(arriviMano[messiInFila], nonMostrati);
                }
                if (riproduzione.Avanza(OrologioVisore.OraNs(), posa, raggiunti, nonMostrati) && mano != null)
                {
                    mano.Applica(posa);
                    tMostratoNs = OrologioVisore.OraNs();
                }
            }
            finally
            {
                for (int i = messiInFila; i < arriviMano.Count; i++)
                {
                    ricevitore.MandaRicevuta(arriviMano[i], 0);     // dopo un errore: una ricevuta comunque
                }
                foreach (Arrivo arrivo in raggiunti)
                {
                    ricevitore.MandaRicevuta(arrivo, tMostratoNs);
                }
                foreach (Arrivo arrivo in nonMostrati)
                {
                    ricevitore.MandaRicevuta(arrivo, 0);
                }
                arriviMano.Clear();
                raggiunti.Clear();
                nonMostrati.Clear();
            }
        }

        private void PreparaMano()
        {
            if (usaManoRealistica)
            {
                var realistica = new ManoRealistica(manoRealisticaDestra, manoRealisticaSinistra, normalePalmoInvertita,
                                                    out string problemi);
                if (realistica.Completa)
                {
                    mano = realistica;
                    if (modelloMano != null)
                    {
                        modelloMano.gameObject.SetActive(false);     // la vecchia mano protesica non serve
                    }
                    Debug.Log(Prefisso + "mano realistica pronta (" + realistica.NumeroPezzi + " ossa per mano)");
                    return;
                }
                Debug.LogWarning(Prefisso + "mano realistica non disponibile (" + problemi + "): uso la vecchia mano "
                                 + "protesica. Per prepararla: menu PLP > Visore passivo > 1 - Configura la scena");
            }
            if (modelloMano == null)
            {
                Debug.LogError(Prefisso + "manca il riferimento alla mano protesica (MODEL): usare il menu "
                               + "PLP > Visore passivo > 1 - Configura la scena");
                return;
            }
            mano = new ManoVirtuale(modelloMano, correzioneDita, correzionePollice, out string mancanti);
            if (mancanti.Length > 0)
            {
                Debug.LogWarning(Prefisso + "pezzi della mano non trovati (non si muoveranno): " + mancanti);
            }
        }

        private void PreparaPannello()
        {
            if (pannello == null)
            {
                Debug.LogWarning(Prefisso + "manca il riferimento al pannello: niente scelta della mano né giudizio");
                return;
            }
            var impostazioni = new ImpostazioniPannello
            {
                Segue = pannelloSegueLoSguardo,
                DistanzaM = distanzaPannello,
                AltezzaM = altezzaPannello,
                SogliaGradi = sogliaPannelloGradi,
                SogliaVerticaleGradi = sogliaPannelloVerticaleGradi,
                PulsanteMenu = mostraPulsanteMenu,
            };
            schermo = new PannelloVisore(pannello, impostazioni, out string mancanti);
            if (mancanti.Length > 0)
            {
                Debug.LogWarning(Prefisso + "oggetti del pannello non trovati: " + mancanti);
            }
        }

        private void ApriPorte()
        {
            try
            {
                ricevitore = new RicevitoreUdp(portaMano, portaGiudizio);
            }
            catch (SocketException errore)
            {
                Debug.LogError(Prefisso + $"porte UDP {portaMano}/{portaGiudizio} non disponibili: {errore.Message}");
                schermo?.ScriviStato($"ERROR: UDP ports {portaMano}/{portaGiudizio} are busy");
                return;
            }
            ricevitore.Avvia();
            Debug.Log(Prefisso + $"in ascolto: MANO sulla porta UDP {ricevitore.PortaMano}, GIUDIZIO sulla "
                      + ricevitore.PortaGiudizio);
        }

        private void AggiornaStato(float adesso)
        {
            ContatoriCanale contaMano = ricevitore.ContatoriMano;
            ContatoriCanale contaGiudizio = ricevitore.ContatoriGiudizio;
            float durata = Mathf.Max(adesso - istantePrima, 1e-3f);
            float manoAlSecondo = (contaMano.Ricevuti - manoPrima) / durata;
            float giudiziAlSecondo = (contaGiudizio.Ricevuti - giudiziPrima) / durata;
            manoPrima = contaMano.Ricevuti;
            giudiziPrima = contaGiudizio.Ricevuti;
            istantePrima = adesso;
            if (schermo == null)
            {
                return;
            }
            long ultimoNs = Math.Max(contaMano.UltimoArrivoNs, contaGiudizio.UltimoArrivoNs);
            bool silenzio = ultimoNs == 0 || (OrologioVisore.OraNs() - ultimoNs) / 1e9 > SecondiSenzaMessaggi;
            if (silenzio && adesso >= prossimoControlloIp)
            {
                // il cavo o il Wi-Fi possono arrivare dopo l'avvio dell'app: si rileggono gli indirizzi
                prossimoControlloIp = adesso + SecondiTraControlliIp;
                AggiornaIp();
            }
            // riga di stato sul pannello: in inglese, come tutti i testi che vede il paziente (dal 23/11)
            string etichettaMano = sessioneIniziata
                ? $"{(latoScelto == LatoMano.Destra ? "RIGHT" : "LEFT")} hand, {(fluidaAttiva ? "smooth" : "direct")}. "
                : "";
            string testo = silenzio
                ? $"{etichettaMano}Waiting for the patient PC. Headset IP: {ipVisore}"
                : $"{etichettaMano}From PC {contaMano.UltimoMittente ?? contaGiudizio.UltimoMittente}: "
                  + $"hand {manoAlSecondo:0}/s, feedback {giudiziAlSecondo:0}/s";
            schermo.ScriviStato(testo);
        }

        // Il pulsante "Menu" funziona solo se dal PC non arriva niente da più di SecondiSenzaMessaggi (vedi
        // PannelloVisore.AbilitaMenu: un pizzico dell'esercizio con il raggio della mano sul pulsante chiuderebbe la
        // prova). Controllato a ogni immagine, così si spegne appena parte una prova; niente memoria nuova (struct)
        private void AggiornaPulsanteMenu()
        {
            if (schermo == null || !mostraPulsanteMenu)
            {
                return;
            }
            long ultimoNs = Math.Max(ricevitore.ContatoriMano.UltimoArrivoNs, ricevitore.ContatoriGiudizio.UltimoArrivoNs);
            schermo.AbilitaMenu(ultimoNs == 0 || (OrologioVisore.OraNs() - ultimoNs) / 1e9 > SecondiSenzaMessaggi);
        }

        private void AggiornaIp()
        {
            string indirizzi = IndirizziLocali.Descrizione(IndirizziLocali.Ipv4(out string problema));
            string nuovo = indirizzi.Length > 0 ? indirizzi : "not available (" + problema + ")";
            if (nuovo != ipVisore && ipVisore.Length > 0)
            {
                Debug.Log(Prefisso + "IP del visore cambiato: " + nuovo);
            }
            ipVisore = nuovo;
        }

        private static string NomeLato(LatoMano scelta) => scelta == LatoMano.Destra ? "destra" : "sinistra";

        private void ScriviRiepilogo()
        {
            if (ricevitore == null)
            {
                return;
            }
            var testo = new StringBuilder(Prefisso);
            Aggiungi(testo, "MANO", ricevitore.ContatoriMano);
            testo.Append(" | ");
            Aggiungi(testo, "GIUDIZIO", ricevitore.ContatoriGiudizio);
            if (riproduzione != null)
            {
                StatoRiproduzione s = riproduzione.Stato;
                testo.Append($" | FLUIDA: in fila {s.Ricevuti}, mostrati {s.Mostrati}, in ritardo {s.InRitardo}, "
                             + $"saltati {s.Saltati}, fila piena {s.Traboccati}, interruzioni {s.Interruzioni}, "
                             + $"immagini ferme {s.ImmaginiFerme}, ripartenze {s.Ripartenze}, "
                             + $"ritardo {s.RitardoMs:0.0} ms (intervallo {s.IntervalloMs:0.0} + irregolarità "
                             + $"{s.IrregolaritaMs:0.0} + margine {margineFluidaMs:0.0})");
            }
            testo.Append($" | RIFERIMENTO: {riferimento}");     // per sapere, dal log, in che modo era la mano
            testo.Append($" | IMMAGINI: {immagini}, oltre {SecondiImmagineLunga * 1000f:0} ms {immaginiLunghe}, "
                         + $"la più lunga {immagineMassima * 1000f:0.0} ms");
            if (immaginiSpecchio > 0)
            {
                testo.Append($" | SPECCHIO: mano sana vista dal visore in {immaginiManoSanaVista} immagini su {immaginiSpecchio}");
                immaginiSpecchio = 0;
                immaginiManoSanaVista = 0;
            }
            immagini = 0;
            immaginiLunghe = 0;
            immagineMassima = 0f;
            Debug.Log(testo.ToString());
        }

        private static void Aggiungi(StringBuilder testo, string nome, ContatoriCanale c)
        {
            testo.Append($"{nome}: ricevuti {c.Ricevuti}, scavalcati da uno più nuovo {c.Sostituiti}, non validi {c.NonValidi}, "
                         + $"ricevute {c.RicevuteInviate} (errori {c.ErroriInvio}), errori ricezione {c.ErroriRicezione}");
            if (c.UltimoMittente != null)
            {
                testo.Append($", dal PC {c.UltimoMittente}");
            }
            if (c.UltimoProblema != null)
            {
                testo.Append($", ultimo problema: {c.UltimoProblema}");
            }
        }
    }
}
