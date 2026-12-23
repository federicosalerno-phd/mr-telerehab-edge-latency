// CONFIGURAVISOREPASSIVO.CS - Menu "PLP > Visore passivo" dell'Editor di Unity
// ===========================================================================
// Tre comandi, così la scena non va toccata a mano:
//   1 - Configura la scena: aggiunge l'oggetto "VISORE PASSIVO" con i suoi
//       riferimenti, spegne la vecchia app attiva (HandTracking, non la
//       cancella), prepara la mano realistica (passo 3), accende i permessi di
//       rete per ricevere UDP e salva. Dal 23/11 solo nella scena Passive (o
//       SampleScene): nella scena Active spegnerebbe la versione attiva.
//   3 - Prepara la mano realistica: solo la mano (PreparaManoRealistica.cs); va
//       rifatto in Passive e in Active (ognuna ha la sua copia della mano).
//   2 - Prepara la build UWP: costruisce in Builds/WSAPlayer_PLP2 (cartella
//       a parte, la vecchia build resta com'è) le scene della lista di build, che dal
//       23/11 deve essere Menu, Passive, Active (menu PLP > Scenes), e controlla i
//       permessi e il nome nel Package.appxmanifest. Dal 23/11 l'app si chiama
//       "PLP 2.0" (pacchetto PLP2.0, versione 2.0.0.0): la vecchia si chiamava
//       PLP-XR (pacchetto Vuforia.Engine.HoloLens). Con un nome di pacchetto
//       diverso il visore installa la nuova ACCANTO alla vecchia, senza sostituirla.
//       La vecchia build sta in Builds/WSAPlayer_passivo.
// Fino al 22/11 c'era anche "Torna alla versione attiva" (spegneva VISORE PASSIVO e
// riaccendeva HandTracking nella scena unica): ora la versione attiva è la scena Active.
// I permessi finiscono nel manifest solo con "Sync Capabilities" acceso (Unity
// 2022.3): senza, la build esce senza nessun permesso, nemmeno internetClient.
// Vive in una cartella "Editor": non entra nell'app del visore.

using System.IO;
using System.Linq;
using Com.TreDLab.HandExercise;
using Com.TreDLab.Scenes;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Com.TreDLab.VisorePassivo.Strumenti
{
    /// <summary>Comandi dell'Editor per il visore passivo.</summary>
    public static class ConfiguraVisorePassivo
    {
        private const string Menu = "PLP/Visore passivo/";
        private const string Prefisso = "[VisorePassivo] ";
        private const string NomeOggetto = "VISORE PASSIVO";
        private const string PercorsoPannello = "Menus/ExercisesMenu";
        private const string NomeModello = "MODEL";
        private const string CartellaBuild = "Builds/WSAPlayer_PLP2";

        // Nome dell'app sul visore (lista delle app, riquadro) e identità del pacchetto UWP. Il nome del pacchetto
        // decide se è "la stessa app": diverso da Vuforia.Engine.HoloLens = app nuova, installata accanto alla vecchia
        private const string NomeApp = "PLP 2.0";
        private const string NomePacchetto = "PLP2.0";
        private static readonly System.Version VersionePacchetto = new System.Version(2, 0, 0, 0);
        private const string DescrizioneApp = "PLP 2.0: hand rehabilitation on HoloLens 2 (passive and active mode)";

        /// <summary>Aggiunge il visore passivo alla scena aperta e accende i permessi di rete.</summary>
        [MenuItem(Menu + "1 - Configura la scena", priority = 1)]
        public static void ConfiguraScena()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                Debug.LogError(Prefisso + "fermare prima il Play");
                return;
            }
            Scene scena = SceneManager.GetActiveScene();
            if (scena.name == AppScenes.Active || scena.name == AppScenes.Menu)
            {
                Debug.LogError(Prefisso + $"la scena {scena.name} non è quella del visore passivo: aprire la scena "
                               + $"{AppScenes.Passive} (il passo 1 spegnerebbe la versione attiva)");
                return;
            }
            HandTracking vecchia = Object.FindObjectOfType<HandTracking>(true);
            Transform modello = vecchia != null && vecchia.prostheticHandObject != null
                ? vecchia.prostheticHandObject.transform
                : TrovaPerNome(scena, NomeModello);
            Transform pannello = TrovaPerPercorso(scena, PercorsoPannello);
            if (modello == null)
            {
                Debug.LogError(Prefisso + $"mano protesica ({NomeModello}) non trovata nella scena {scena.name}");
                return;
            }
            if (pannello == null)
            {
                Debug.LogWarning(Prefisso + $"pannello {PercorsoPannello} non trovato: l'app sceglierà la mano destra "
                                 + "senza chiedere e non mostrerà il giudizio");
            }

            GameObject oggetto = TrovaOggetto(scena);
            if (oggetto == null)
            {
                oggetto = new GameObject(NomeOggetto);
                Undo.RegisterCreatedObjectUndo(oggetto, "Visore passivo");
            }
            Undo.RecordObject(oggetto, "Visore passivo");
            oggetto.SetActive(true);
            VisorePassivo componente = oggetto.GetComponent<VisorePassivo>();
            if (componente == null)
            {
                componente = Undo.AddComponent<VisorePassivo>(oggetto);
            }
            var proprieta = new SerializedObject(componente);
            proprieta.FindProperty("modelloMano").objectReferenceValue = modello;
            proprieta.FindProperty("pannello").objectReferenceValue = pannello;
            proprieta.FindProperty("vecchiaApp").objectReferenceValue = vecchia;
            proprieta.ApplyModifiedProperties();

            if (vecchia != null)
            {
                Undo.RecordObject(vecchia, "Visore passivo");
                vecchia.enabled = false;
                EditorUtility.SetDirty(vecchia);
            }
            PreparaManoRealistica.Prepara(scena, componente);
            AccendiPermessiDiRete();
            EditorSceneManager.MarkSceneDirty(scena);
            bool salvata = EditorSceneManager.SaveScene(scena);
            Debug.Log(Prefisso + $"scena {scena.name} configurata (salvata: {salvata}). Mano: {modello.name}; pannello: "
                      + (pannello != null ? PercorsoPannello : "NON TROVATO")
                      + $"; vecchia app: {(vecchia != null ? "spenta" : "non trovata")}; permessi UDP e Sync Capabilities "
                      + "accesi; GC incrementale acceso.");
        }

        /// <summary>Costruisce il progetto Visual Studio per HoloLens in una cartella apposta.</summary>
        [MenuItem(Menu + "2 - Prepara la build UWP (cartella nuova)", priority = 2)]
        public static void PreparaBuild()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                Debug.LogError(Prefisso + "fermare prima il Play");
                return;
            }
            // dal 23/11 l'app ha tre scene: si parte dal Menu, che apre Passive o Active
            string[] scene = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray();
            string[] nomi = scene.Select(Path.GetFileNameWithoutExtension).ToArray();
            if (nomi.Length == 0 || nomi[0] != AppScenes.Menu || !nomi.Contains(AppScenes.Passive)
                || !nomi.Contains(AppScenes.Active) || !scene.All(File.Exists))
            {
                Debug.LogError(Prefisso + $"lista di build sbagliata o scene mancanti ({string.Join(", ", nomi)}): serve {AppScenes.Menu}, "
                               + $"{AppScenes.Passive}, {AppScenes.Active}. Menu PLP > Scenes > 2 (o 1 se le scene non ci sono)");
                return;
            }
            EditorSceneManager.SaveOpenScenes();
            AccendiPermessiDiRete();
            ImpostaNomeApp();
            string cartella = Path.GetFullPath(Path.Combine(Application.dataPath, "..", CartellaBuild));
            string manifest = Path.Combine(cartella, PlayerSettings.productName, "Package.appxmanifest");
            Debug.Log(Prefisso + $"build UWP in {cartella}: scene {string.Join(", ", scene)}; architettura "
                      + EditorUserBuildSettings.wsaArchitecture);
            var opzioni = new BuildPlayerOptions
            {
                scenes = scene,
                locationPathName = cartella,
                target = BuildTarget.WSAPlayer,
                targetGroup = BuildTargetGroup.WSA,
                options = BuildOptions.None,
            };
            BuildSummary esito = BuildPipeline.BuildPlayer(opzioni).summary;
            if (esito.result != BuildResult.Succeeded)
            {
                Debug.LogError(Prefisso + $"build non riuscita: {esito.result}, {esito.totalErrors} errori (vedere la Console)");
                return;
            }
            bool permessi = File.Exists(manifest) && HaIPermessi(manifest);
            bool nome = File.Exists(manifest) && HaIlNomeGiusto(manifest);
            string soluzione = Path.Combine(cartella, PlayerSettings.productName + ".sln");
            Debug.Log(Prefisso + $"build pronta in {esito.totalTime.TotalSeconds:0} s. Permessi di rete nel manifest: "
                      + $"{(permessi ? "sì" : "NO, controllare")}; app \"{NomeApp}\" (pacchetto {NomePacchetto} "
                      + $"{VersionePacchetto}): {(nome ? "sì" : "NO, controllare")}. Ora aprire {soluzione} in Visual Studio "
                      + "(Release, ARM64, Dispositivo) e fare il deploy sul visore collegato con il cavo.");
            if (!permessi)
            {
                Debug.LogError(Prefisso + $"nel file {manifest} mancano privateNetworkClientServer/internetClientServer");
            }
            if (!nome)
            {
                // un manifest già esistente non viene riscritto da Unity: in una cartella vecchia resterebbe il nome vecchio
                Debug.LogError(Prefisso + $"nel file {manifest} il nome non è {NomePacchetto} / \"{NomeApp}\": cancellare "
                               + $"la cartella {cartella} e rifare il passo 2");
            }
        }

        private static void AccendiPermessiDiRete()
        {
            PlayerSettings.WSA.SetCapability(PlayerSettings.WSACapability.InternetClient, true);
            PlayerSettings.WSA.SetCapability(PlayerSettings.WSACapability.InternetClientServer, true);
            PlayerSettings.WSA.SetCapability(PlayerSettings.WSACapability.PrivateNetworkClientServer, true);
            // senza questo Unity 2022.3 non scrive i permessi nel Package.appxmanifest (nemmeno in una
            // cartella nuova); con questo li riscrive anche in un manifest che esiste già
            PlayerSettings.WSA.syncCapabilities = true;
            // GC incrementale: la pulizia della memoria si spezza in tanti passi brevi invece di una
            // pausa lunga, che fermerebbe anche i thread di ricezione e finirebbe nei tempi misurati
            PlayerSettings.gcIncremental = true;
            AssetDatabase.SaveAssets();
        }

        // Nome e identità dell'app (dal 23/11 "PLP 2.0"): si rimettono a ogni build, così non dipendono da chi ha
        // toccato le Player Settings. productName = nome che si vede sul visore e nome della soluzione di Visual Studio
        private static void ImpostaNomeApp()
        {
            PlayerSettings.productName = NomeApp;
            PlayerSettings.WSA.packageName = NomePacchetto;
            PlayerSettings.WSA.packageVersion = VersionePacchetto;
            PlayerSettings.WSA.tileShortName = NomeApp;
            PlayerSettings.WSA.applicationDescription = DescrizioneApp;
            AssetDatabase.SaveAssets();
        }

        private static bool HaIPermessi(string manifest)
        {
            string testo = File.ReadAllText(manifest);
            return testo.Contains("privateNetworkClientServer") && testo.Contains("internetClientServer");
        }

        private static bool HaIlNomeGiusto(string manifest)
        {
            string testo = File.ReadAllText(manifest);
            return testo.Contains($"Identity Name=\"{NomePacchetto}\"") && testo.Contains($"Version=\"{VersionePacchetto}\"")
                   && testo.Contains($"<DisplayName>{NomeApp}</DisplayName>");
        }

        private static GameObject TrovaOggetto(Scene scena)
        {
            return scena.GetRootGameObjects().FirstOrDefault(g => g.name == NomeOggetto);
        }

        /// <summary>Come GameObject.Find("A/B/C"): "A" può stare a qualsiasi livello; trova anche gli oggetti spenti.</summary>
        private static Transform TrovaPerPercorso(Scene scena, string percorso)
        {
            int barra = percorso.IndexOf('/');
            string primo = barra < 0 ? percorso : percorso.Substring(0, barra);
            foreach (GameObject radice in scena.GetRootGameObjects())
            {
                foreach (Transform candidato in radice.GetComponentsInChildren<Transform>(true))
                {
                    if (candidato.name != primo)
                    {
                        continue;
                    }
                    Transform trovato = barra < 0 ? candidato : candidato.Find(percorso.Substring(barra + 1));
                    if (trovato != null)
                    {
                        return trovato;
                    }
                }
            }
            return null;
        }

        private static Transform TrovaPerNome(Scene scena, string nome)
        {
            foreach (GameObject radice in scena.GetRootGameObjects())
            {
                Transform trovato = radice.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == nome);
                if (trovato != null)
                {
                    return trovato;
                }
            }
            return null;
        }
    }
}
