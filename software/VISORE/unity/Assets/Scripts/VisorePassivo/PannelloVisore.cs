// PANNELLOVISORE.CS - Il pannello davanti al paziente (menu "ExercisesMenu" della scena)
// ======================================================================================
// Riusa gli oggetti già presenti nella scena, così l'aspetto resta quello di sempre.
// I testi che vede il paziente sono in inglese (dal 23/11):
//   - all'avvio: "Which hand do you want to see?" con due pulsanti, LEFT e RIGHT
//     (sono ButtonEx2 e ButtonEx5, i loro vecchi comandi vengono spenti). Il
//     pulsante tra i due (ButtonEx3) sceglie come si muove la mano: SMOOTH, cioè
//     fluida (riproduzione con le pose di mezzo), o DIRECT, cioè diretta (ogni MANO
//     appena arriva);
//   - durante la sessione: i pulsanti spariscono (l'esercizio lo sceglie il
//     server), il titolo dice l'esercizio in corso, la mano di esempio ne fa
//     l'animazione e il riquadro colorato dà il giudizio:
//     verde = corretto, rosso = sbagliato, bianco = nessun giudizio.
// Una riga di stato sotto il titolo mostra l'IP del visore e se i messaggi arrivano.
// Con ImpostazioniPannello.PulsanteMenu (scena Passive) il pulsante "Menu" resta
// all'inizio della barra del titolo in tutte e due le fasi: lo collega alla scena del
// menu iniziale BackToMenuButton (cartella Scripts/Scenes), qui si mette solo al suo posto.
// Mentre dal PC arrivano messaggi il pulsante è spento (AbilitaMenu, lo chiede VisorePassivo).
//
// All'avvio gli oggetti vengono riordinati (Riordina), senza toccare la scena salvata:
// il riquadro va in fondo alla barra del titolo e il titolo si ferma prima (prima ci
// passava sotto), il pulsante "Fai seguire" sparisce (nel visore passivo non serve), la
// riga di stato sta subito sotto la barra, i tre pulsanti sono in fila e centrati, e la
// mano di esempio è più piccola, dalla parte opposta alla mano virtuale e dello stesso
// lato (il modello è una mano sinistra: per la destra si specchia).

using System;
using System.Collections.Generic;
using Microsoft.MixedReality.Toolkit.UI;
using TMPro;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UI;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Il pannello del visore passivo: scelta della mano, esercizio, giudizio, stato.</summary>
    public sealed class PannelloVisore
    {
        private const int PulsanteSinistra = 1;     // ButtonEx2, a sinistra sul pannello
        private const int PulsanteFluida = 2;       // ButtonEx3, tra i due
        private const int PulsanteDestra = 4;       // ButtonEx5, a destra sul pannello
        private const int NumeroPulsanti = 6;

        // misure in metri, negli assi del pannello
        private const float Margine = 0.012f;               // dentro la barra del titolo
        private const float SottoBarra = 0.004f;            // spazio tra barra e riga di stato
        private const float AltezzaStato = 0.026f;          // due righe piccole
        private const float SottoStato = 0.010f;            // spazio tra riga di stato e pulsanti o mano di esempio
        private const float RaggioPulsante = 0.024f;
        private const float PassoPulsanti = 0.10f;          // distanza tra i tre pulsanti
        private const float GrandezzaManoEsempio = 0.7f;
        private const float GrandezzaStato = 0.6f;          // la riga di stato rispetto al titolo
        private const float TitoloMinimo = 0.6f;            // il titolo si rimpicciolisce fino al 60% per stare nella barra
        private static readonly Color ColoreStato = new Color(0.80f, 0.84f, 0.90f);

        // senza la barra del titolo la riga di stato va dove stava prima (sotto i pulsanti)
        private static readonly Vector3 PosizioneStatoDiRiserva = new Vector3(-0.296f, -0.075f, 0.05f);

        // componenti MRTK che fanno afferrare, spostare o ridimensionare il pannello con le mani: con il pannello
        // che segue lo sguardo si spengono, altrimenti mano e pannello si contenderebbero la posizione
        private static readonly string[] Manipolatori =
        {
            "ObjectManipulator", "CursorContextObjectManipulator", "BoundsControl", "NearInteractionGrabbable",
        };

        // i nomi degli esercizi sul pannello (in inglese dal 23/11), nella numerazione del server (0-5)
        private static readonly string[] NomiEsercizi =
        {
            "Thumb to index finger",
            "Thumb to middle finger",
            "Thumb to ring finger",
            "Thumb to little finger",
            "Make a fist",
            "Bend and straighten the thumb",
        };

        private readonly Transform radice;
        private readonly TMP_Text titolo;
        private readonly TMP_Text stato;
        private readonly Image riquadro;
        private readonly Animator manoEsempio;
        private readonly GameObject pulsanteUscita;
        private readonly GameObject seguimi;
        private readonly GameObject pianoPulsanti;
        private readonly GameObject[] pulsanti = new GameObject[NumeroPulsanti];
        private readonly TMP_Text[] etichette = new TMP_Text[NumeroPulsanti];
        private readonly List<UnityAction> azioniCollegate = new List<UnityAction>();
        private readonly PannelloCheSegue posto;
        private readonly bool mostraMenu;           // il pulsante "Menu" (TitleBar/ButtonExit) resta visibile
        private readonly Interactable interagibileMenu;     // per spegnerlo mentre il PC manda messaggi (AbilitaMenu)
        private int esercizioMostrato = int.MinValue;
        private bool riordinato;
        private float sinistraBarra;
        private float destraBarra;
        private float sottoStato;
        private Vector3 scalaManoEsempio;
        private Vector3 centroManoEsempio;       // centro della mano rispetto al suo perno, a grandezza 1
        private Vector3 mezzaManoEsempio;       // mezze misure della mano, a grandezza 1

        /// <summary>Trova gli oggetti del pannello (quelli che mancano si saltano) e li riordina.</summary>
        /// <param name="radice">Il menu "Menus/ExercisesMenu".</param>
        /// <param name="impostazioni">Dove mettere il pannello rispetto allo sguardo.</param>
        /// <param name="mancanti">Oggetti non trovati (vuoto se ci sono tutti).</param>
        public PannelloVisore(Transform radice, ImpostazioniPannello impostazioni, out string mancanti)
        {
            this.radice = radice;
            mostraMenu = impostazioni.PulsanteMenu;
            var assenti = new List<string>();
            titolo = Trova<TMP_Text>(radice, "TitleBar/Title", assenti);
            riquadro = Trova<Image>(radice, "TitleBar/FeedbackImg/ImagePositive", assenti);
            manoEsempio = Trova<Animator>(radice, "LeftHand", assenti);
            pulsanteUscita = Oggetto(Cerca(radice, "TitleBar/ButtonExit", assenti));
            seguimi = Oggetto(Cerca(radice, "TitleBar/Buttons", assenti));
            pianoPulsanti = Oggetto(Cerca(radice, "ContentBackPlate", assenti));
            for (int i = 0; i < NumeroPulsanti; i++)
            {
                pulsanti[i] = Oggetto(Cerca(radice, $"ContentBackPlate/ButtonEx{i + 1}", assenti));
                string nomeEtichetta = i == 0 ? "Text (TMP)" : $"Text (TMP) ({i})";
                etichette[i] = Trova<TMP_Text>(radice, "ContentBackPlate/Text/" + nomeEtichetta, assenti);
            }
            interagibileMenu = mostraMenu && pulsanteUscita != null ? pulsanteUscita.GetComponent<Interactable>() : null;
            stato = titolo != null ? CreaRigaStato(radice, titolo) : null;
            Vector3 centroBarra = Riordina(assenti);
            posto = new PannelloCheSegue(radice, centroBarra, impostazioni);
            if (impostazioni.Segue)
            {
                SpegniManipolatori();
            }
            mancanti = string.Join(", ", assenti);
        }

        /// <summary>Fase 1: chiede quale mano mostrare; il pulsante di mezzo sceglie mano fluida o diretta.</summary>
        /// <param name="allaScelta">Chiamata con la mano scelta.</param>
        /// <param name="fluida">Scelta iniziale: vero = FLUIDA.</param>
        /// <param name="alCambioFluida">Chiamata a ogni pressione del pulsante di mezzo, con la nuova scelta.</param>
        public void MostraScelta(Action<LatoMano> allaScelta, bool fluida, Action<bool> alCambioFluida)
        {
            ScriviTitolo("Which hand do you want to see?");
            ColoraRiquadro(Color.white);
            MostraOggetto(pulsanteUscita, mostraMenu);
            MostraOggetto(pianoPulsanti, true);
            MostraOggetto(manoEsempio != null ? manoEsempio.gameObject : null, false);
            for (int i = 0; i < NumeroPulsanti; i++)
            {
                bool usato = i == PulsanteSinistra || i == PulsanteDestra || i == PulsanteFluida;
                MostraOggetto(pulsanti[i], usato);
                MostraOggetto(etichette[i] != null ? etichette[i].gameObject : null, usato);
            }
            PreparaPulsante(PulsanteSinistra, "LEFT", () => allaScelta(LatoMano.Sinistra));
            PreparaPulsante(PulsanteDestra, "RIGHT", () => allaScelta(LatoMano.Destra));
            bool scelta = fluida;
            PreparaPulsante(PulsanteFluida, EtichettaFluida(scelta), () =>
            {
                scelta = !scelta;
                ScriviEtichetta(PulsanteFluida, EtichettaFluida(scelta));
                alCambioFluida(scelta);
            });
            posto.Ricentra();
        }

        /// <summary>Fase 2: sessione in corso, i pulsanti spariscono.</summary>
        /// <param name="lato">La mano virtuale scelta: la mano di esempio è dello stesso lato e sta dall'altra parte.</param>
        public void MostraSessione(LatoMano lato)
        {
            for (int i = 0; i < NumeroPulsanti; i++)
            {
                StaccaPulsante(i);
                MostraOggetto(pulsanti[i], false);
                MostraOggetto(etichette[i] != null ? etichette[i].gameObject : null, false);
            }
            MostraOggetto(pulsanteUscita, mostraMenu);
            MostraOggetto(pianoPulsanti, false);
            SistemaManoEsempio(lato);
            MostraOggetto(manoEsempio != null ? manoEsempio.gameObject : null, true);
            ColoraRiquadro(Color.white);
            esercizioMostrato = int.MinValue;
            ScriviTitolo("Waiting for the server...");
            posto.Ricentra();
        }

        /// <summary>Da chiamare a ogni immagine: tiene il pannello davanti al paziente (se "Segue").</summary>
        public void Segui(Transform testa, float secondi) => posto.Aggiorna(testa, secondi);

        /// <summary>Mostra esercizio ed esito di un GIUDIZIO.</summary>
        public void ApplicaGiudizio(MessaggioGiudizio giudizio)
        {
            if (giudizio.Esercizio != esercizioMostrato)
            {
                esercizioMostrato = giudizio.Esercizio;
                ScriviTitolo(NomeEsercizio(giudizio.Esercizio));
                if (manoEsempio != null && giudizio.Esercizio >= 0 && giudizio.Esercizio < NomiEsercizi.Length)
                {
                    // le animazioni della mano di esempio sono numerate da 1: esercizio del server + 1
                    manoEsempio.SetTrigger((giudizio.Esercizio + 1).ToString());
                }
            }
            if (giudizio.Esito == ProtocolloPL.EsitoCorretto)
            {
                ColoraRiquadro(Color.green);
            }
            else if (giudizio.Esito == ProtocolloPL.EsitoSbagliato)
            {
                ColoraRiquadro(Color.red);
            }
            else
            {
                ColoraRiquadro(Color.white);
            }
        }

        /// <summary>Accende o spegne (grigio, non si preme) il pulsante "Menu". Si spegne mentre dal PC arrivano
        /// messaggi: l'esercizio "tocca l'indice con il pollice" è proprio il gesto di selezione di MRTK (air-tap), e
        /// con il raggio della mano sul pulsante chiuderebbe la scena a metà prova (porte UDP chiuse, ricevute perse).
        /// Fermato il PC, dopo pochi secondi il pulsante torna a funzionare.</summary>
        public void AbilitaMenu(bool si)
        {
            if (interagibileMenu != null && interagibileMenu.IsEnabled != si)
            {
                interagibileMenu.IsEnabled = si;
            }
        }

        /// <summary>Scrive la riga di stato sotto il titolo.</summary>
        public void ScriviStato(string testo)
        {
            if (stato != null && stato.text != testo)
            {
                stato.text = testo;
            }
        }

        /// <summary>Nome dell'esercizio da mostrare (numerazione del server, 0–5).</summary>
        public static string NomeEsercizio(int esercizio)
        {
            return esercizio >= 0 && esercizio < NomiEsercizi.Length ? NomiEsercizi[esercizio] : $"Exercise {esercizio}";
        }

        // Sposta gli oggetti del pannello (vedi l'intestazione); restituisce il centro della barra del titolo
        private Vector3 Riordina(List<string> assenti)
        {
            Transform sfondo = Cerca(radice, "TitleBar/BackPlate", assenti);
            if (sfondo == null)
            {
                // senza la barra non si sa dove mettere le cose: si lascia tutto com'è, riga di stato compresa
                if (stato != null)
                {
                    MettiTesto(stato, PosizioneStatoDiRiserva, 0.36f, 0.05f);
                }
                return titolo != null ? radice.InverseTransformPoint(titolo.transform.position) : Vector3.zero;
            }
            Vector3 a = radice.InverseTransformPoint(sfondo.TransformPoint(new Vector3(-0.5f, -0.5f, 0f)));
            Vector3 b = radice.InverseTransformPoint(sfondo.TransformPoint(new Vector3(0.5f, 0.5f, 0f)));
            Vector3 centro = (a + b) / 2f;
            sinistraBarra = Mathf.Min(a.x, b.x);
            destraBarra = Mathf.Max(a.x, b.x);
            float sottoBarra = Mathf.Min(a.y, b.y);
            float altezzaBarra = Mathf.Abs(b.y - a.y);
            MostraOggetto(seguimi, false);

            float fineTitolo = destraBarra - Margine;
            if (riquadro != null)
            {
                RectTransform r = riquadro.rectTransform;
                Vector3 c1 = radice.InverseTransformPoint(r.TransformPoint(r.rect.min));
                Vector3 c2 = radice.InverseTransformPoint(r.TransformPoint(r.rect.max));
                float lato = Mathf.Abs(c2.x - c1.x);
                Vector3 adesso = (c1 + c2) / 2f;
                var voluto = new Vector3(destraBarra - Margine - lato / 2f, centro.y, adesso.z);
                Transform tela = riquadro.canvas != null ? riquadro.canvas.transform : r;
                tela.position += radice.TransformVector(voluto - adesso);
                fineTitolo = destraBarra - 2f * Margine - lato;
            }
            // il pulsante "Menu", se resta visibile, va all'inizio della barra e il titolo parte dopo di lui
            float inizio = sinistraBarra + Margine;
            if (mostraMenu && pulsanteUscita != null)
            {
                inizio = MettiPulsanteMenu(centro.y) + Margine;
            }
            float zTesto = titolo != null ? radice.InverseTransformPoint(titolo.transform.position).z : centro.z;
            if (titolo != null)
            {
                MettiTesto(titolo, new Vector3((inizio + fineTitolo) / 2f, centro.y, zTesto),
                           fineTitolo - inizio, altezzaBarra - 2f * 0.004f);
                titolo.alignment = TextAlignmentOptions.MidlineLeft;
                titolo.enableWordWrapping = true;
                titolo.overflowMode = TextOverflowModes.Ellipsis;
                titolo.fontSizeMax = titolo.fontSize;
                titolo.fontSizeMin = titolo.fontSize * TitoloMinimo;
                titolo.enableAutoSizing = true;
            }
            sottoStato = sottoBarra - SottoBarra - AltezzaStato;
            if (stato != null)
            {
                MettiTesto(stato, new Vector3(centro.x, sottoBarra - SottoBarra - AltezzaStato / 2f, zTesto),
                           destraBarra - sinistraBarra, AltezzaStato);
            }
            AllineaPulsanti(centro.x, sottoStato - SottoStato - RaggioPulsante);
            MisuraManoEsempio();
            riordinato = true;
            return centro;
        }

        // Il pulsante "Menu" all'inizio della barra del titolo, centrato in altezza; restituisce il suo bordo destro
        // (assi del pannello). La grandezza viene dal suo BoxCollider, che vale anche con il pulsante spento.
        private float MettiPulsanteMenu(float altezza)
        {
            Transform t = pulsanteUscita.transform;
            var forma = pulsanteUscita.GetComponent<BoxCollider>();
            float mezzo = forma != null
                ? Mathf.Abs(radice.InverseTransformVector(t.TransformVector(new Vector3(forma.size.x, 0f, 0f))).x) / 2f
                : RaggioPulsante;
            Vector3 adesso = radice.InverseTransformPoint(t.position);
            var voluto = new Vector3(sinistraBarra + Margine + mezzo, altezza, adesso.z);
            t.position += radice.TransformVector(voluto - adesso);
            return voluto.x + mezzo;
        }

        // I tre pulsanti usati, in fila e centrati sotto la riga di stato (con le loro etichette)
        private void AllineaPulsanti(float centroX, float altezzaPulsanti)
        {
            GameObject riferimento = pulsanti[PulsanteFluida];
            if (pianoPulsanti == null || riferimento == null)
            {
                return;
            }
            Vector3 adesso = radice.InverseTransformPoint(riferimento.transform.position);
            pianoPulsanti.transform.position += radice.TransformVector(new Vector3(0f, altezzaPulsanti - adesso.y, 0f));
            int[] usati = { PulsanteSinistra, PulsanteFluida, PulsanteDestra };
            for (int n = 0; n < usati.Length; n++)
            {
                int i = usati[n];
                if (pulsanti[i] == null)
                {
                    continue;
                }
                float dx = centroX + (n - 1) * PassoPulsanti - radice.InverseTransformPoint(pulsanti[i].transform.position).x;
                Vector3 spostamento = radice.TransformVector(new Vector3(dx, 0f, 0f));
                pulsanti[i].transform.position += spostamento;
                if (etichette[i] != null)
                {
                    etichette[i].transform.position += spostamento;
                }
            }
        }

        // Misure della mano di esempio (modello fermo), per metterla sotto la riga di stato
        private void MisuraManoEsempio()
        {
            if (manoEsempio == null)
            {
                return;
            }
            Transform t = manoEsempio.transform;
            scalaManoEsempio = t.localScale;
            Renderer forma = manoEsempio.GetComponentInChildren<Renderer>(true);
            if (forma == null)
            {
                return;
            }
            Bounds b = forma.bounds;
            Vector3 perno = radice.InverseTransformPoint(t.position);
            Vector3 minimo = Vector3.positiveInfinity;
            Vector3 massimo = Vector3.negativeInfinity;
            for (int i = 0; i < 8; i++)        // gli 8 spigoli della scatola, negli assi del pannello
            {
                var spigolo = new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y,
                                          (i & 4) == 0 ? b.min.z : b.max.z);
                Vector3 locale = radice.InverseTransformPoint(spigolo);
                minimo = Vector3.Min(minimo, locale);
                massimo = Vector3.Max(massimo, locale);
            }
            centroManoEsempio = (minimo + massimo) / 2f - perno;
            mezzaManoEsempio = (massimo - minimo) / 2f;
        }

        // Mano di esempio: piccola, sotto la riga di stato, dalla parte opposta alla mano virtuale e dello stesso lato
        private void SistemaManoEsempio(LatoMano lato)
        {
            if (manoEsempio == null || !riordinato || mezzaManoEsempio == Vector3.zero)
            {
                return;
            }
            bool destra = lato == LatoMano.Destra;
            float specchio = destra ? -1f : 1f;      // il modello è una mano sinistra
            Transform t = manoEsempio.transform;
            t.localScale = new Vector3(specchio * Mathf.Abs(scalaManoEsempio.x), scalaManoEsempio.y, scalaManoEsempio.z)
                           * GrandezzaManoEsempio;
            Vector3 centro = Vector3.Scale(centroManoEsempio, new Vector3(specchio, 1f, 1f)) * GrandezzaManoEsempio;
            Vector3 mezza = mezzaManoEsempio * GrandezzaManoEsempio;
            float x = destra ? sinistraBarra + Margine + mezza.x : destraBarra - Margine - mezza.x;
            float y = sottoStato - SottoStato - mezza.y;
            Vector3 perno = radice.InverseTransformPoint(t.position);
            t.position = radice.TransformPoint(new Vector3(x, y, perno.z + centro.z) - new Vector3(centro.x, centro.y, centro.z));
        }

        private static string EtichettaFluida(bool fluida) => fluida ? "SMOOTH" : "DIRECT";

        private void ScriviEtichetta(int indice, string testo)
        {
            if (etichette[indice] != null)
            {
                etichette[indice].text = testo;
                etichette[indice].enableWordWrapping = false;
            }
        }

        private void PreparaPulsante(int indice, string testo, UnityAction azione)
        {
            ScriviEtichetta(indice, testo);
            Interactable interagibile = pulsanti[indice] != null ? pulsanti[indice].GetComponent<Interactable>() : null;
            if (interagibile == null)
            {
                return;
            }
            // i vecchi comandi (HandTracking.SetExercise) non devono più partire
            UnityEvent evento = interagibile.OnClick;
            for (int i = 0; i < evento.GetPersistentEventCount(); i++)
            {
                evento.SetPersistentListenerState(i, UnityEventCallState.Off);
            }
            evento.AddListener(azione);
            while (azioniCollegate.Count <= indice)
            {
                azioniCollegate.Add(null);
            }
            azioniCollegate[indice] = azione;
        }

        private void StaccaPulsante(int indice)
        {
            if (indice >= azioniCollegate.Count || azioniCollegate[indice] == null || pulsanti[indice] == null)
            {
                return;
            }
            Interactable interagibile = pulsanti[indice].GetComponent<Interactable>();
            if (interagibile != null)
            {
                interagibile.OnClick.RemoveListener(azioniCollegate[indice]);
            }
            azioniCollegate[indice] = null;
        }

        private void ScriviTitolo(string testo)
        {
            if (titolo != null)
            {
                titolo.text = testo;
            }
        }

        private void ColoraRiquadro(Color colore)
        {
            if (riquadro != null)
            {
                riquadro.color = colore;
            }
        }

        private static void MostraOggetto(GameObject oggetto, bool si)
        {
            if (oggetto != null && oggetto.activeSelf != si)
            {
                oggetto.SetActive(si);
            }
        }

        // Mette un testo con il centro in "centro" (assi del pannello) e il riquadro largo e alto come richiesto
        private void MettiTesto(TMP_Text testo, Vector3 centro, float larghezza, float altezza)
        {
            RectTransform r = testo.rectTransform;
            // quanto è lungo, negli assi del pannello, un'unità del testo in larghezza e in altezza
            float scalaX = radice.InverseTransformVector(r.TransformVector(Vector3.right)).magnitude;
            float scalaY = radice.InverseTransformVector(r.TransformVector(Vector3.up)).magnitude;
            r.pivot = new Vector2(0.5f, 0.5f);
            r.position = radice.TransformPoint(centro);
            r.sizeDelta = new Vector2(larghezza / Mathf.Max(scalaX, 1e-6f), altezza / Mathf.Max(scalaY, 1e-6f));
            testo.margin = Vector4.zero;
        }

        // Spegne i componenti che fanno afferrare o ridimensionare il pannello (vedi Manipolatori)
        private void SpegniManipolatori()
        {
            foreach (Transform parte in new[] { radice, radice.Find("TitleBar") })
            {
                if (parte == null)
                {
                    continue;
                }
                foreach (MonoBehaviour componente in parte.GetComponents<MonoBehaviour>())
                {
                    if (componente != null && Array.IndexOf(Manipolatori, componente.GetType().Name) >= 0)
                    {
                        componente.enabled = false;
                    }
                }
            }
        }

        /// <summary>La riga di stato è una copia del titolo (stesso carattere), più piccola e grigia.</summary>
        private static TMP_Text CreaRigaStato(Transform radice, TMP_Text modello)
        {
            GameObject copia = UnityEngine.Object.Instantiate(modello.gameObject, modello.transform.parent, false);
            copia.name = "Status line";
            TMP_Text testo = copia.GetComponent<TMP_Text>();
            testo.enableAutoSizing = false;
            testo.fontSize = modello.fontSize * GrandezzaStato;
            testo.alignment = TextAlignmentOptions.Center;
            testo.enableWordWrapping = true;
            testo.overflowMode = TextOverflowModes.Ellipsis;
            testo.color = ColoreStato;
            testo.text = "";
            return testo;
        }

        private static GameObject Oggetto(Transform t) => t != null ? t.gameObject : null;

        private static Transform Cerca(Transform radice, string percorso, List<string> assenti)
        {
            Transform trovato = radice.Find(percorso);
            if (trovato == null)
            {
                assenti.Add(percorso);
            }
            return trovato;
        }

        private static T Trova<T>(Transform radice, string percorso, List<string> assenti) where T : Component
        {
            Transform trovato = Cerca(radice, percorso, assenti);
            if (trovato == null)
            {
                return null;
            }
            var componente = trovato.GetComponent<T>();
            if (componente == null)
            {
                assenti.Add($"{percorso} ({typeof(T).Name})");
            }
            return componente;
        }
    }
}
