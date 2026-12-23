// PREPARAMANOREALISTICA.CS - Mette nella scena la mano realistica (menu PLP > Visore passivo)
// ==========================================================================================
// Prepara quello che serve a ManoRealistica, senza toccare la vecchia mano protesica:
//   - sotto "MANO REALISTICA" i modelli RightHand e LeftHand del pacchetto XR Hands
//     (spenti: li accende l'app quando arriva la mano);
//   - la pelle: materiale MRTK/Standard color pelle chiara, con luce direzionale;
//   - il polso si dissolve invece di finire con un taglio netto: i triangoli vicini al
//     polso sono una seconda parte della mesh, con i colori dei vertici che vanno verso
//     il nero e un materiale "additivo" (somma la sua luce a quella che c'è dietro e non
//     copre niente). Sul visore il nero non si vede, e visto da dietro il polso il taglio
//     non nasconde il dorso della mano (con un materiale normale, nero = un buco);
//   - 4 ossa per vertice: le nocche si piegano come la pelle e non a gomito. Non basta
//     dirlo alla mano (SkinnedMeshRenderer.quality): il livello di qualità della build per
//     HoloLens ("Windows Store Apps" = "Very Low") limita TUTTE le mesh a 1 osso, e il
//     limite vince (provato il 05/11: immagini identiche con 4 e con 1 osso). Si alza a 4
//     il limite di quel solo livello (Project Settings > Quality > Skin Weights); nello
//     stesso livello il filtro anisotropico passa da spento a "per texture" (dal 09/11);
//   - la pelle dipinta (dal 06/11, VISORE\strumenti\pelle_mano): UV nuove senza
//     sovrapposizioni, mesh riempita con l'API di Unity, una coppia di materiali per mano
//     con le texture di colore e di rilievo, messe solo se l'impronta delle UV combacia;
//   - la mano di esempio del pannello con un materiale azzurro chiaro ("guida"),
//     così non si confonde con la mano del paziente;
//   - "Plane (1)", una striscia rossa larga 5 cm e lunga 24 m rimasta nella scena
//     (nessuno script la usa), viene spenta: si vedeva come una lama rossa nel campo visivo;
//   - l'oggetto "MANO REALISTICA ATTIVA" (ManoRealisticaAttiva): la stessa mano anche nella
//     versione con il visore attivo (HandTracking). Lavora solo quando HandTracking è acceso;
//   - su VISORE PASSIVO il componente PolsoSanoDalVisore (dal 10/11): dice dove il visore vede
//     la mano sana, per la mano simmetrica del visore passivo (Riferimento = Specchio).
// Le risorse create finiscono in Assets/VisorePassivo_Risorse.
// Vive in una cartella "Editor": non entra nell'app del visore.

using System.IO;
using Com.TreDLab.HandExercise;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Com.TreDLab.VisorePassivo.Strumenti
{
    /// <summary>Prepara nella scena i modelli e i materiali della mano realistica.</summary>
    public static class PreparaManoRealistica
    {
        private const string Prefisso = "[VisorePassivo] ";
        private const string NomeRadice = "MANO REALISTICA";
        private const string NomeAttiva = "MANO REALISTICA ATTIVA";
        private const string Cartella = "Assets/VisorePassivo_Risorse";
        private const string ModelloDestro = "Assets/XR Hands/1.1.0/HandVisualizer/Models/RightHand.fbx";
        private const string ModelloSinistro = "Assets/XR Hands/1.1.0/HandVisualizer/Models/LeftHand.fbx";
        private const string Shader = "Mixed Reality Toolkit/Standard";

        // la pelle sfuma dal polso verso l'avambraccio: piena da +2 mm, nera a -17 mm (il modello finisce a -20 mm)
        private const float SfumaturaInizioM = 0.002f;
        private const float SfumaturaFineM = -0.017f;

        // luminosità del tappo del polso: sul visore più scuro = più trasparente, così visto da dietro il polso
        // non sembra un taglio netto ma si dissolve come i lati (resta opaco quanto basta a non far vedere dentro)
        private const float LuceTappo = 0.45f;

        // riflesso leggero della pelle dipinta (MRTK/Standard: riflesso = lucidità x metallo; il metallo scurisce poco)
        private const float MetalloPelle = 0.08f;
        private const float LuciditaPelle = 0.45f;

        private static readonly Color Pelle = new Color(0.93f, 0.75f, 0.64f);
        private static readonly Color BordoPelle = new Color(0.30f, 0.14f, 0.11f);
        private static readonly Color Guida = new Color(0.62f, 0.82f, 1.00f);
        private static readonly Color BordoGuida = new Color(0.10f, 0.30f, 0.45f);

        /// <summary>Esegue la preparazione sulla scena aperta (stessa cosa del passo 1, solo la mano).</summary>
        [MenuItem("PLP/Visore passivo/3 - Prepara la mano realistica", priority = 3)]
        public static void DalMenu()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                Debug.LogError(Prefisso + "fermare prima il Play");
                return;
            }
            Scene scena = SceneManager.GetActiveScene();
            VisorePassivo visore = Object.FindObjectOfType<VisorePassivo>(true);
            if (visore == null)
            {
                Debug.LogError(Prefisso + "prima usare: PLP > Visore passivo > 1 - Configura la scena");
                return;
            }
            Prepara(scena, visore);
            UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scena);
            bool salvata = UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scena);
            Debug.Log(Prefisso + $"mano realistica pronta (scena salvata: {salvata})");
        }

        /// <summary>Crea o aggiorna modelli, materiali e riferimenti; non salva la scena.</summary>
        public static void Prepara(Scene scena, VisorePassivo visore)
        {
            if (UnityEngine.Shader.Find(Shader) == null)
            {
                Debug.LogError(Prefisso + $"shader '{Shader}' non trovato (manca MRTK?): mano realistica non preparata");
                return;
            }
            if (!AssetDatabase.IsValidFolder(Cartella))
            {
                AssetDatabase.CreateFolder("Assets", Path.GetFileName(Cartella));
            }
            // pelle dipinta (VISORE\strumenti\pelle_mano\pelle_mano.py): una texture per mano, perché le due mesh hanno
            // UV diverse. Colori dei vertici accesi: servono al tappo del polso (tutto il resto della mano è bianco)
            Material[] MaterialiDi(string mano, string pelle, string polso)
            {
                Texture2D colore = Texture($"Pelle_{mano}_Colore", false);
                Texture2D rilievo = Texture($"Pelle_{mano}_Rilievo", true);
                return new[]
                {
                    Materiale(pelle, Pelle, 0.35f, true, false, BordoPelle, 3.5f, colore, rilievo),
                    // bordo nero: niente riflesso sui contorni della parte che si dissolve
                    Materiale(polso, Pelle, 0.35f, true, true, Color.black, 3.5f, colore, null),
                };
            }
            Material[] materialiDestra = MaterialiDi("RightHand", "PelleMano", "PelleManoPolso");
            Material[] materialiSinistra = MaterialiDi("LeftHand", "PelleManoSinistra", "PelleManoPolsoSinistra");
            Material guida = Materiale("ManoEsempio", Guida, 0.5f, false, false, BordoGuida, 2.5f, null, null);

            GameObject radice = TrovaRadice(scena, NomeRadice);
            if (radice == null)
            {
                radice = new GameObject(NomeRadice);
                Undo.RegisterCreatedObjectUndo(radice, "Mano realistica");
            }
            Transform destra = Modello(radice.transform, ModelloDestro, "Mano destra", materialiDestra);
            Transform sinistra = Modello(radice.transform, ModelloSinistro, "Mano sinistra", materialiSinistra);
            ControllaPelle(destra, "RightHand", "PelleMano", "PelleManoPolso");
            ControllaPelle(sinistra, "LeftHand", "PelleManoSinistra", "PelleManoPolsoSinistra");

            // "Usa Mano Realistica" non si tocca: se qualcuno ha scelto la vecchia mano, la scelta resta
            var proprieta = new SerializedObject(visore);
            proprieta.FindProperty("manoRealisticaDestra").objectReferenceValue = destra;
            proprieta.FindProperty("manoRealisticaSinistra").objectReferenceValue = sinistra;
            // la mano simmetrica (Riferimento = Specchio, dal 10/11) vuole sapere dove il visore vede la mano sana
            PolsoSanoDalVisore fonte = visore.GetComponent<PolsoSanoDalVisore>();
            if (fonte == null)
            {
                fonte = Undo.AddComponent<PolsoSanoDalVisore>(visore.gameObject);
            }
            proprieta.FindProperty("fontePolsoSano").objectReferenceValue = fonte;
            proprieta.ApplyModifiedProperties();
            ManoNellaVersioneAttiva(scena, destra, sinistra);

            Transform pannello = (Transform)proprieta.FindProperty("pannello").objectReferenceValue;
            Transform esempio = pannello != null ? pannello.Find("LeftHand") : null;
            if (esempio != null)
            {
                foreach (SkinnedMeshRenderer pelleEsempio in esempio.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    Undo.RecordObject(pelleEsempio, "Mano realistica");
                    pelleEsempio.sharedMaterial = guida;
                    pelleEsempio.quality = SkinQuality.Bone4;
                }
            }
            QualitaDellaManoSulVisore();
            GameObject striscia = TrovaRadice(scena, "Plane (1)", true);
            if (striscia != null && striscia.activeSelf)
            {
                Undo.RecordObject(striscia, "Mano realistica");
                striscia.SetActive(false);
                Debug.Log(Prefisso + "spenta la striscia rossa 'Plane (1)' (non è usata da nessuno script)");
            }
            AssetDatabase.SaveAssets();
        }

        // La stessa mano nella versione con il visore attivo: un oggetto a parte con ManoRealisticaAttiva, legato a
        // HandTracking, alla mano protesica e ai due modelli (rifatti a ogni passo 3, quindi i riferimenti si rimettono).
        // "Usa Mano Realistica" del componente non si tocca, come per il visore passivo
        private static void ManoNellaVersioneAttiva(Scene scena, Transform destra, Transform sinistra)
        {
            HandTracking vecchia = Object.FindObjectOfType<HandTracking>(true);
            if (vecchia == null)
            {
                Debug.LogWarning(Prefisso + "HandTracking non trovato: niente mano realistica nella versione attiva");
                return;
            }
            GameObject oggetto = TrovaRadice(scena, NomeAttiva);
            if (oggetto == null)
            {
                oggetto = new GameObject(NomeAttiva);
                Undo.RegisterCreatedObjectUndo(oggetto, "Mano realistica");
            }
            ManoRealisticaAttiva componente = oggetto.GetComponent<ManoRealisticaAttiva>();
            if (componente == null)
            {
                componente = Undo.AddComponent<ManoRealisticaAttiva>(oggetto);
            }
            var proprieta = new SerializedObject(componente);
            proprieta.FindProperty("appAttiva").objectReferenceValue = vecchia;
            proprieta.FindProperty("manoProtesica").objectReferenceValue = vecchia.prostheticHandObject;
            proprieta.FindProperty("manoRealisticaDestra").objectReferenceValue = destra;
            proprieta.FindProperty("manoRealisticaSinistra").objectReferenceValue = sinistra;
            proprieta.ApplyModifiedProperties();
        }

        // La pelle dipinta va sulla mesh solo se ha ancora le UV e i triangoli da cui pelle_mano.py l'ha dipinta (impronta
        // scritta accanto alle immagini). Altrimenti (UV cambiate, disposizione non riuscita, mesh rifatta da un altro
        // Unity...) la pelle finirebbe nei posti sbagliati senza nessun errore: si toglie e si scrive un errore.
        private static void ControllaPelle(Transform modello, string mano, string pelle, string polso)
        {
            var materiale = AssetDatabase.LoadAssetAtPath<Material>($"{Cartella}/{pelle}.mat");
            SkinnedMeshRenderer forma = modello != null ? modello.GetComponentInChildren<SkinnedMeshRenderer>(true) : null;
            if (materiale == null || materiale.GetTexture("_MainTex") == null || forma == null || forma.sharedMesh == null)
            {
                return;                                 // nessuna pelle dipinta da controllare
            }
            string file = Path.Combine(Path.GetDirectoryName(Application.dataPath), Cartella, $"Pelle_{mano}_Impronta.txt");
            string attesa = File.Exists(file) ? File.ReadAllText(file).Trim() : "";
            string vera = Impronta(forma.sharedMesh);
            if (attesa == vera)
            {
                return;
            }
            Debug.LogError(Prefisso + $"{mano}: la pelle dipinta non è per questa mesh (impronta {(attesa == "" ? "assente" : attesa)}, "
                           + $"mesh {vera}). Pelle di un colore solo; rifare: esporta_mesh.cs, pelle_mano.py, poi questo menu");
            Materiale(pelle, Pelle, 0.35f, true, false, BordoPelle, 3.5f, null, null);
            Materiale(polso, Pelle, 0.35f, true, true, Color.black, 3.5f, null, null);
        }

        // SHA-1 di UV (float a 32 bit) e triangoli (interi a 32 bit), come impronta() in pelle_mano.py
        private static string Impronta(Mesh mesh)
        {
            Vector2[] uv = mesh.uv;
            int[] triangoli = mesh.triangles;
            var numeri = new float[uv.Length * 2];
            for (int i = 0; i < uv.Length; i++)
            {
                numeri[2 * i] = uv[i].x;
                numeri[2 * i + 1] = uv[i].y;
            }
            var dati = new byte[numeri.Length * 4 + triangoli.Length * 4];
            System.Buffer.BlockCopy(numeri, 0, dati, 0, numeri.Length * 4);
            System.Buffer.BlockCopy(triangoli, 0, dati, numeri.Length * 4, triangoli.Length * 4);
            using (var sha = System.Security.Cryptography.SHA1.Create())
            {
                return System.BitConverter.ToString(sha.ComputeHash(dati)).Replace("-", "").ToLowerInvariant();
            }
        }

        // Nel livello di qualità usato dalla build UWP: 4 ossa per vertice (prima 1: nocche a scalini) e filtro
        // anisotropico "per texture" (prima spento: la pelle, vista spesso di sbieco, usa anisoLevel 4; le altre texture
        // hanno 1 e non cambiano). Si cambia solo quello che è più basso
        private static void QualitaDellaManoSulVisore()
        {
            Object[] impostazioni = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset");
            if (impostazioni.Length == 0)
            {
                Debug.LogWarning(Prefisso + "QualitySettings non trovato: controllare a mano Skin Weights = 4 Bones");
                return;
            }
            var qualita = new SerializedObject(impostazioni[0]);
            SerializedProperty predefiniti = qualita.FindProperty("m_PerPlatformDefaultQuality");
            SerializedProperty livelli = qualita.FindProperty("m_QualitySettings");
            int livello = -1;
            for (int i = 0; predefiniti != null && i < predefiniti.arraySize; i++)
            {
                SerializedProperty voce = predefiniti.GetArrayElementAtIndex(i);
                if (voce.FindPropertyRelative("first")?.stringValue == "Windows Store Apps")
                {
                    livello = voce.FindPropertyRelative("second").intValue;
                }
            }
            if (livelli == null || livello < 0 || livello >= livelli.arraySize)
            {
                Debug.LogWarning(Prefisso + "livello di qualità della build UWP non trovato: controllare a mano Skin Weights");
                return;
            }
            SerializedProperty voceLivello = livelli.GetArrayElementAtIndex(livello);
            SerializedProperty ossa = voceLivello.FindPropertyRelative("skinWeights");
            SerializedProperty anisotropico = voceLivello.FindPropertyRelative("anisotropicTextures");
            string nome = voceLivello.FindPropertyRelative("name").stringValue;
            if (ossa.intValue < 4)
            {
                Debug.Log(Prefisso + $"livello di qualità '{nome}' (build per HoloLens): ossa per vertice {ossa.intValue} -> 4");
                ossa.intValue = 4;
            }
            if (anisotropico != null && anisotropico.intValue == 0)
            {
                Debug.Log(Prefisso + $"livello di qualità '{nome}': filtro anisotropico spento -> per texture");
                anisotropico.intValue = 1;          // AnisotropicFiltering.Enable = ognuna con il suo anisoLevel
            }
            qualita.ApplyModifiedProperties();
        }

        // Il modello XR Hands sotto la radice: pelle e polso che si dissolve, 4 ossa per vertice, niente Animator, spento
        private static Transform Modello(Transform radice, string percorso, string nome, Material[] materiali)
        {
            Transform esistente = radice.Find(nome);
            if (esistente != null)
            {
                Undo.DestroyObjectImmediate(esistente.gameObject);      // si rifà da capo: niente pose rimaste
            }
            var origine = AssetDatabase.LoadAssetAtPath<GameObject>(percorso);
            if (origine == null)
            {
                Debug.LogError(Prefisso + "modello non trovato: " + percorso);
                return null;
            }
            var copia = (GameObject)PrefabUtility.InstantiatePrefab(origine, radice);
            Undo.RegisterCreatedObjectUndo(copia, "Mano realistica");
            copia.name = nome;
            copia.transform.localPosition = Vector3.zero;
            copia.transform.localRotation = Quaternion.identity;
            copia.transform.localScale = Vector3.one;
            foreach (Animator animatore in copia.GetComponentsInChildren<Animator>(true))
            {
                animatore.enabled = false;              // le ossa le muove lo script, non un'animazione
            }
            foreach (SkinnedMeshRenderer forma in copia.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                forma.sharedMesh = MeshSfumata(forma, Path.GetFileNameWithoutExtension(percorso));
                forma.sharedMaterials = materiali;      // parte 0 = mano, parte 1 = polso che si dissolve
                forma.quality = SkinQuality.Bone4;
                forma.updateWhenOffscreen = true;       // la scatola segue la posa vera: niente mano tagliata via
                forma.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                forma.receiveShadows = false;
            }
            copia.SetActive(false);
            return copia.transform;
        }

        // Copia della mesh in due parti: 0 = mano (bianca), 1 = triangoli del polso, con i colori dei vertici
        // che vanno dal bianco al nero. "forma" è sempre una copia nuova del modello originale (vedi Modello).
        private static Mesh MeshSfumata(SkinnedMeshRenderer forma, string nome)
        {
            Mesh originale = forma.sharedMesh;
            string percorso = $"{Cartella}/{nome}_PolsoSfumato.asset";
            int polso = IndiceOsso(forma, "Wrist");
            int medio = IndiceOsso(forma, "MiddleProximal");
            Mesh copia = Object.Instantiate(originale);
            copia.name = nome + "_PolsoSfumato";
            // le UV del modello sono una proiezione piatta: dorso e palmo usano gli stessi punti della texture, e la
            // pelle (unghie sul dorso, linee sul palmo) non si potrebbe dipingere. Si usa una disposizione senza
            // sovrapposizioni, quella che Unity calcola per le luci: alcuni vertici si sdoppiano sulle cuciture, con
            // gli stessi pesi delle ossa (provato il 06/11: 1616 -> 2051 vertici, pesi identici)
            UnwrapParam.SetDefaults(out UnwrapParam disposizione);
            disposizione.packMargin = 8f / 2048f;
            if (Unwrapping.GenerateSecondaryUVSet(copia, disposizione))
            {
                copia.uv = copia.uv2;
            }
            else
            {
                Debug.LogWarning(Prefisso + $"{nome}: UV senza sovrapposizioni non riuscite, la pelle dipinta non combacerà");
            }
            Vector3[] vertici = copia.vertices;
            var colori = new Color[vertici.Length];
            for (int i = 0; i < colori.Length; i++)
            {
                colori[i] = Color.white;
            }
            if (polso < 0 || medio < 0)
            {
                Debug.LogWarning(Prefisso + $"{nome}: ossa del polso non trovate, niente sfumatura");
            }
            else
            {
                // posizione delle ossa negli assi della mesh: inversa della "bind pose"
                Vector3 p = copia.bindposes[polso].inverse.MultiplyPoint3x4(Vector3.zero);
                Vector3 asse = (copia.bindposes[medio].inverse.MultiplyPoint3x4(Vector3.zero) - p).normalized;
                for (int i = 0; i < vertici.Length; i++)
                {
                    float t = Vector3.Dot(vertici[i] - p, asse);
                    float c = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(SfumaturaFineM, SfumaturaInizioM, t));
                    colori[i] = new Color(c, c, c, 1f);
                }
            }
            copia.colors = colori;
            // tutti i triangoli in un'unica lista, poi divisi: un triangolo con un vertice non bianco va nel polso
            var mano = new System.Collections.Generic.List<int>();
            var parteDelPolso = new System.Collections.Generic.List<int>();
            // i triangoli della COPIA: con le UV nuove i vertici sono rinumerati, quelli dell'originale non valgono più
            for (int s = 0; s < copia.subMeshCount; s++)
            {
                int[] triangoli = copia.GetTriangles(s);
                for (int i = 0; i < triangoli.Length; i += 3)
                {
                    bool sfuma = colori[triangoli[i]].r < 0.999f || colori[triangoli[i + 1]].r < 0.999f
                                 || colori[triangoli[i + 2]].r < 0.999f;
                    var lista = sfuma ? parteDelPolso : mano;
                    lista.Add(triangoli[i]);
                    lista.Add(triangoli[i + 1]);
                    lista.Add(triangoli[i + 2]);
                }
            }
            if (polso >= 0 && medio >= 0)
            {
                Vector3 p = copia.bindposes[polso].inverse.MultiplyPoint3x4(Vector3.zero);
                Vector3 asse = (copia.bindposes[medio].inverse.MultiplyPoint3x4(Vector3.zero) - p).normalized;
                ChiudiPolso(copia, mano, polso, p, asse, nome);
            }
            copia.subMeshCount = 2;
            copia.SetTriangles(mano, 0);
            copia.SetTriangles(parteDelPolso, 1);
            copia.RecalculateTangents();                // tangenti per le UV nuove (servono al rilievo della pelle)
            Debug.Log(Prefisso + $"{nome}: {mano.Count / 3} triangoli di mano, {parteDelPolso.Count / 3} di polso che si dissolve");
            // una mesh già creata si riempie al suo posto (stesso GUID: scena, Undo e altri riferimenti restano validi).
            // Con l'API della mesh, NON con EditorUtility.CopySerialized: la copia serializzata si portava dietro dati
            // delle ossa che non combaciavano con i vertici e lo SkinnedMeshRenderer non la disegnava (06/11)
            Mesh esistente = AssetDatabase.LoadAssetAtPath<Mesh>(percorso);
            Mesh finale = esistente != null ? esistente : new Mesh();
            Riempi(finale, copia);
            Object.DestroyImmediate(copia);
            if (esistente == null)
            {
                AssetDatabase.CreateAsset(finale, percorso);
            }
            EditorUtility.SetDirty(finale);
            return finale;
        }

        // Riempie "nuova" (svuotata) con i dati di m. La copia del modello, con più vertici di prima (UV nuove, tappo),
        // tiene dei dati delle ossa che non combaciano più con i vertici: lo SkinnedMeshRenderer non la disegna ("does not
        // match the expected mesh data size and vertex stride", provato il 06/11; con la CPU la mano si calcolava giusta).
        // Qui i pesi passano con l'API nuova (ossa per vertice + pesi), coerente con il numero di vertici
        private static void Riempi(Mesh nuova, Mesh m)
        {
            nuova.Clear(false);                         // anche la disposizione dei dati: niente resti della mesh di prima
            nuova.name = m.name;
            nuova.indexFormat = m.indexFormat;
            nuova.SetVertices(m.vertices);
            nuova.SetNormals(m.normals);
            nuova.SetTangents(m.tangents);
            nuova.SetColors(m.colors);
            nuova.SetUVs(0, m.uv);
            nuova.SetBoneWeights(m.GetBonesPerVertex(), m.GetAllBoneWeights());
            nuova.bindposes = m.bindposes;
            nuova.subMeshCount = m.subMeshCount;
            for (int s = 0; s < m.subMeshCount; s++)
            {
                nuova.SetTriangles(m.GetTriangles(s), s);
            }
            nuova.RecalculateBounds();
        }

        // La parte "mano" finisce al polso con un anello aperto (oltre c'è la parte che si dissolve, che non
        // copre niente): senza un tappo, guardando la mano dal lato del polso si vedrebbe dentro, vuota.
        // Si chiude l'anello con un disco color pelle (vertici nuovi, normale verso l'avambraccio).
        private static void ChiudiPolso(Mesh mesh, System.Collections.Generic.List<int> mano, int ossoPolso,
                                        Vector3 polso, Vector3 asse, string nome)
        {
            if (mesh.blendShapeCount > 0)
            {
                Debug.LogWarning(Prefisso + $"{nome}: la mesh ha forme miste (blend shape), niente tappo al polso");
                return;
            }
            Vector3[] v = mesh.vertices;
            // vertici nella stessa posizione (cuciture delle UV) contano come uno solo
            var saldato = new int[v.Length];
            var perPosizione = new System.Collections.Generic.Dictionary<Vector3Int, int>();
            for (int i = 0; i < v.Length; i++)
            {
                var chiave = Vector3Int.RoundToInt(v[i] * 100000f);       // 0,01 mm
                if (!perPosizione.TryGetValue(chiave, out saldato[i]))
                {
                    saldato[i] = i;
                    perPosizione.Add(chiave, i);
                }
            }
            // spigoli usati da un solo triangolo = il bordo aperto, con il verso che hanno nel loro triangolo
            var usi = new System.Collections.Generic.Dictionary<long, int>();
            var verso = new System.Collections.Generic.Dictionary<long, Vector2Int>();
            for (int t = 0; t < mano.Count; t += 3)
            {
                for (int k = 0; k < 3; k++)
                {
                    int a = saldato[mano[t + k]];
                    int b = saldato[mano[t + (k + 1) % 3]];
                    long chiave = (long)Mathf.Min(a, b) * v.Length + Mathf.Max(a, b);
                    usi.TryGetValue(chiave, out int n);
                    usi[chiave] = n + 1;
                    verso[chiave] = new Vector2Int(a, b);
                }
            }
            // solo il bordo vicino al polso (entro 3 cm lungo l'asse della mano): altri bordi aperti non si toccano
            var bordo = new System.Collections.Generic.List<Vector2Int>();
            foreach (var coppia in usi)
            {
                Vector2Int spigolo = verso[coppia.Key];
                if (coppia.Value == 1 && Mathf.Abs(Vector3.Dot(v[spigolo.x] - polso, asse)) < 0.03f
                    && Mathf.Abs(Vector3.Dot(v[spigolo.y] - polso, asse)) < 0.03f)
                {
                    bordo.Add(spigolo);
                }
            }
            if (bordo.Count < 3)
            {
                Debug.LogWarning(Prefisso + $"{nome}: nessun bordo aperto al polso, niente tappo");
                return;
            }
            // nuovi vertici: una copia di ogni vertice del bordo (normale piatta) e il centro
            var nuovo = new System.Collections.Generic.Dictionary<int, int>();
            var posizioni = new System.Collections.Generic.List<Vector3>(v);
            var normali = new System.Collections.Generic.List<Vector3>(mesh.normals);
            var uv = new System.Collections.Generic.List<Vector2>(mesh.uv);
            var colori = new System.Collections.Generic.List<Color>(mesh.colors);
            var pesi = new System.Collections.Generic.List<BoneWeight>(mesh.boneWeights);
            var tangenti = new System.Collections.Generic.List<Vector4>(mesh.tangents);
            // tutto il tappo in un solo punto della texture (quello di un vertice del bordo): un colore unico di pelle,
            // e nessun triangolo del tappo "dipinto" sopra la texture
            Vector2 uvTappo = uv[bordo[0].x];
            Vector3 centro = Vector3.zero;
            foreach (Vector2Int spigolo in bordo)
            {
                foreach (int i in new[] { spigolo.x, spigolo.y })
                {
                    if (nuovo.ContainsKey(i))
                    {
                        continue;
                    }
                    nuovo.Add(i, posizioni.Count);
                    centro += v[i];
                    posizioni.Add(v[i]);
                    uv.Add(uvTappo);
                    colori.Add(new Color(LuceTappo, LuceTappo, LuceTappo, 1f));
                    pesi.Add(pesi[i]);
                    if (tangenti.Count > 0)
                    {
                        tangenti.Add(tangenti[i]);
                    }
                }
            }
            centro /= nuovo.Count;
            int indiceCentro = posizioni.Count;
            posizioni.Add(centro);
            uv.Add(uvTappo);
            colori.Add(new Color(LuceTappo, LuceTappo, LuceTappo, 1f));
            pesi.Add(new BoneWeight { boneIndex0 = ossoPolso, weight0 = 1f });
            if (tangenti.Count > 0)
            {
                tangenti.Add(new Vector4(1f, 0f, 0f, 1f));
            }
            // il tappo percorre ogni spigolo al contrario del suo triangolo: stesso verso del resto della mesh
            var tappo = new System.Collections.Generic.List<int>();
            Vector3 normale = Vector3.zero;
            foreach (Vector2Int spigolo in bordo)
            {
                int a = nuovo[spigolo.y];
                int b = nuovo[spigolo.x];
                tappo.Add(a);
                tappo.Add(b);
                tappo.Add(indiceCentro);
                normale += Vector3.Cross(posizioni[b] - posizioni[a], centro - posizioni[a]);
            }
            normale = normale.normalized;
            if (Vector3.Dot(normale, asse) > 0f)
            {
                // il tappo guarderebbe dentro la mano: si gira (la mesh ha il verso opposto a quello atteso)
                for (int t = 0; t < tappo.Count; t += 3)
                {
                    (tappo[t], tappo[t + 1]) = (tappo[t + 1], tappo[t]);
                }
                normale = -normale;
            }
            for (int i = normali.Count; i < posizioni.Count; i++)
            {
                normali.Add(normale);
            }
            mesh.SetVertices(posizioni);
            mesh.SetNormals(normali);
            mesh.SetUVs(0, uv);
            mesh.SetColors(colori);
            mesh.boneWeights = pesi.ToArray();
            if (tangenti.Count > 0)
            {
                mesh.SetTangents(tangenti);
            }
            mano.AddRange(tappo);
            Debug.Log(Prefisso + $"{nome}: tappo del polso con {bordo.Count} triangoli (normale·asse = "
                      + $"{Vector3.Dot(normale, asse):0.00})");
        }

        private static int IndiceOsso(SkinnedMeshRenderer forma, string suffisso)
        {
            Transform[] ossa = forma.bones;
            for (int i = 0; i < ossa.Length; i++)
            {
                if (ossa[i] != null && (ossa[i].name == "R_" + suffisso || ossa[i].name == "L_" + suffisso))
                {
                    return i;
                }
            }
            return -1;
        }

        // La texture della pelle in Assets/VisorePassivo_Risorse, importata come serve (rilievo = normal map);
        // null se pelle_mano.py non l'ha ancora creata (la mano resta di un colore solo, come prima)
        private static Texture2D Texture(string nome, bool rilievo)
        {
            string percorso = $"{Cartella}/{nome}.png";
            if (!File.Exists(Path.Combine(Path.GetDirectoryName(Application.dataPath), percorso)))
            {
                Debug.LogWarning(Prefisso + $"{percorso} non c'è (VISORE\\strumenti\\pelle_mano\\pelle_mano.py): pelle senza texture");
                return null;
            }
            AssetDatabase.ImportAsset(percorso);
            var importatore = AssetImporter.GetAtPath(percorso) as TextureImporter;
            if (importatore == null)
            {
                return null;
            }
            TextureImporterType tipo = rilievo ? TextureImporterType.NormalMap : TextureImporterType.Default;
            if (importatore.textureType != tipo || importatore.sRGBTexture == rilievo || importatore.maxTextureSize != 2048
                || importatore.wrapMode != TextureWrapMode.Clamp || importatore.anisoLevel != 4 || !importatore.mipmapEnabled
                || importatore.textureCompression != TextureImporterCompression.CompressedHQ || !importatore.ignoreMipmapLimit)
            {
                importatore.textureType = tipo;
                importatore.sRGBTexture = !rilievo;
                importatore.maxTextureSize = 2048;
                importatore.mipmapEnabled = true;
                importatore.wrapMode = TextureWrapMode.Clamp;
                importatore.anisoLevel = 4;            // la mano si vede spesso di sbieco
                importatore.textureCompression = TextureImporterCompression.CompressedHQ;
                // il livello di qualità della build per HoloLens dimezza tutte le texture (mipmap limit 1): la pelle no,
                // a 2048 ha circa 5 texel per mm, quanto vede il visore a 40-50 cm
                importatore.ignoreMipmapLimit = true;
                importatore.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(percorso);
        }

        // Materiale MRTK/Standard (lo shader consigliato per HoloLens), creato o aggiornato.
        // additivo = come la modalità "Additive" del pannello di MRTK: somma la luce, non scrive la profondità.
        // Con la texture della pelle il colore viene da lei (colore del materiale bianco) e la pelle ha un leggero
        // riflesso (in MRTK/Standard il riflesso c'è solo con un po' di "metallo"); senza, come prima.
        private static Material Materiale(string nome, Color colore, float lucidita, bool coloriVertici, bool additivo,
                                          Color bordo, float potenzaBordo, Texture2D pelle, Texture2D rilievo)
        {
            string percorso = $"{Cartella}/{nome}.mat";
            var shader = UnityEngine.Shader.Find(Shader);
            var materiale = AssetDatabase.LoadAssetAtPath<Material>(percorso);
            if (materiale == null)
            {
                materiale = new Material(shader);
                AssetDatabase.CreateAsset(materiale, percorso);
            }
            materiale.shader = shader;
            bool dipinta = pelle != null;
            materiale.SetTexture("_MainTex", pelle);
            materiale.DisableKeyword("_DISABLE_ALBEDO_MAP");      // MRTK: con questa parola la texture si ignora
            materiale.SetColor("_Color", dipinta ? Color.white : colore);
            bool riflesso = dipinta && !additivo;
            materiale.SetFloat("_Metallic", riflesso ? MetalloPelle : 0f);
            materiale.SetFloat("_Smoothness", riflesso ? LuciditaPelle : lucidita);
            materiale.SetTexture("_NormalMap", rilievo);
            materiale.SetFloat("_NormalMapScale", 1f);
            Opzione(materiale, "_EnableNormalMap", "_NORMAL_MAP", rilievo != null);
            Opzione(materiale, "_DirectionalLight", "_DIRECTIONAL_LIGHT", true);
            Opzione(materiale, "_SpecularHighlights", "_SPECULAR_HIGHLIGHTS", riflesso);
            Opzione(materiale, "_SphericalHarmonics", "_SPHERICAL_HARMONICS", false);
            Opzione(materiale, "_VertexColors", "_VERTEX_COLORS", coloriVertici);
            // luci di MRTK che seguono dita e cursore: sulla mano schiarirebbero anche il polso che deve sparire
            Opzione(materiale, "_HoverLight", "_HOVER_LIGHT", false);
            Opzione(materiale, "_ProximityLight", "_PROXIMITY_LIGHT", false);
            Opzione(materiale, "_RimLight", "_RIM_LIGHT", true);
            materiale.SetColor("_RimColor", bordo);
            materiale.SetFloat("_RimPower", potenzaBordo);
            // modalità di disegno, con i valori che usa il pannello di MRTK (MixedRealityShaderGUI)
            materiale.SetFloat("_Mode", additivo ? 4f : 0f);                 // 4 = Additive, 0 = Opaque
            materiale.SetFloat("_CustomMode", additivo ? 2f : 0f);           // 2 = Fade, 0 = Opaque
            materiale.SetOverrideTag("RenderType", additivo ? "Fade" : "Opaque");
            materiale.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.One);
            materiale.SetInt("_DstBlend", (int)(additivo ? UnityEngine.Rendering.BlendMode.One
                                                          : UnityEngine.Rendering.BlendMode.Zero));
            materiale.SetInt("_ZWrite", additivo ? 0 : 1);
            materiale.DisableKeyword("_ALPHATEST_ON");
            if (additivo)
            {
                materiale.EnableKeyword("_ALPHABLEND_ON");
            }
            else
            {
                materiale.DisableKeyword("_ALPHABLEND_ON");
            }
            materiale.renderQueue = (int)(additivo ? UnityEngine.Rendering.RenderQueue.Transparent
                                                   : UnityEngine.Rendering.RenderQueue.Geometry);
            materiale.enableInstancing = true;
            EditorUtility.SetDirty(materiale);
            return materiale;
        }

        private static void Opzione(Material materiale, string proprieta, string parolaChiave, bool accesa)
        {
            materiale.SetFloat(proprieta, accesa ? 1f : 0f);
            if (accesa)
            {
                materiale.EnableKeyword(parolaChiave);
            }
            else
            {
                materiale.DisableKeyword(parolaChiave);
            }
        }

        private static GameObject TrovaRadice(Scene scena, string nome, bool ancheFigli = false)
        {
            foreach (GameObject radice in scena.GetRootGameObjects())
            {
                if (radice.name == nome)
                {
                    return radice;
                }
                if (!ancheFigli)
                {
                    continue;
                }
                foreach (Transform t in radice.GetComponentsInChildren<Transform>(true))
                {
                    if (t.name == nome)
                    {
                        return t.gameObject;
                    }
                }
            }
            return null;
        }
    }
}
