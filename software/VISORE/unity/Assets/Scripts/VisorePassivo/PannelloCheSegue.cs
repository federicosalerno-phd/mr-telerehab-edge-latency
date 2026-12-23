// PANNELLOCHESEGUE.CS - Il pannello si mette davanti al paziente e lo segue con calma
// ===================================================================================
// Prima il pannello restava dove era stato disegnato nella scena: sul visore la sua
// altezza dipendeva da dove l'app stimava il pavimento, e da seduti il titolo poteva
// finire sopra il campo visivo (HoloLens 2 vede circa ±14,5 gradi in verticale e ±21,5
// in orizzontale).
// Adesso, all'inizio di ogni fase (scelta della mano, sessione), il pannello si mette
// davanti agli occhi, con la barra del titolo poco sopra la linea dello sguardo, e per
// mezzo secondo segue la testa da vicino (il tracciamento può sistemarsi nelle prime
// immagini). Poi resta fermo finché lo sguardo non si sposta troppo, e solo allora
// scivola dolcemente davanti allo sguardo nuovo ("tag-along"), girando attorno alla
// testa. Le tolleranze sono due, perché i margini sono diversi:
//   - in orizzontale (SogliaGradi): la barra è larga circa ±11 gradi, il campo visivo
//     ±21,5, quindi con 10 gradi la barra resta tutta dentro;
//   - in verticale (SogliaVerticaleGradi): tolleranza stretta verso l'alto, tripla verso il
//     basso. Fino al 23/11 la barra era vicina al bordo alto del campo visivo (+12,6 gradi);
//     dal 23/11 il pannello è più basso (barra a +5,7 gradi, mano di esempio fino a -7 gradi)
//     e i 2 gradi in su / 6 in giù tengono dentro sia la barra sia la mano di esempio.

using UnityEngine;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Dove mettere il pannello rispetto allo sguardo e quando farlo seguire.</summary>
    public struct ImpostazioniPannello
    {
        /// <summary>Falso = il pannello resta dove è nella scena (come prima).</summary>
        public bool Segue;

        /// <summary>Distanza dagli occhi (metri).</summary>
        public float DistanzaM;

        /// <summary>Centro della barra del titolo sopra la linea dello sguardo (metri).</summary>
        public float AltezzaM;

        /// <summary>Scarto orizzontale tra pannello e sguardo oltre il quale il pannello si rimette davanti.</summary>
        public float SogliaGradi;

        /// <summary>Scarto verticale oltre il quale il pannello si rimette davanti.</summary>
        public float SogliaVerticaleGradi;

        /// <summary>Vero = il pulsante "Menu" (TitleBar/ButtonExit) resta visibile all'inizio della barra del
        /// titolo, per tornare alla scena del menu iniziale (dal 23/11). Falso = nascosto, come nella vecchia
        /// scena unica (lì quel pulsante ha ancora i vecchi comandi).</summary>
        public bool PulsanteMenu;
    }

    /// <summary>Mette il pannello davanti allo sguardo e lo fa seguire con calma ("tag-along").</summary>
    public sealed class PannelloCheSegue
    {
        private const float SecondiScivolamento = 0.25f;   // costante di tempo dello spostamento
        private const float SecondiAggancio = 0.5f;        // dopo Ricentra: segue la testa da vicino per mezzo secondo
        private const float ArrivatoSottoGradi = 1f;
        private const float ArrivatoSottoM = 0.02f;
        private const float ScartoMassimoM = 0.25f;        // anche se la testa si sposta senza girare
        private const float BeccheggioMassimo = 60f;       // guardando quasi in verticale il pannello non sale oltre
        private const float OrizzontaleMinimo = 0.1f;      // sotto, la direzione orizzontale dello sguardo non è affidabile

        private readonly Transform pannello;
        private readonly Vector3 riferimentoLocale;        // il punto del pannello da mettere davanti agli occhi
        private readonly ImpostazioniPannello impostazioni;
        private readonly float beccheggioVoluto;           // gradi sopra lo sguardo del riferimento
        private float secondiAggancio;
        private bool inMovimento;
        private float ultimaImbardata;

        /// <summary>Prepara lo spostamento del pannello.</summary>
        /// <param name="pannello">La radice del pannello (ExercisesMenu).</param>
        /// <param name="riferimentoLocale">Il centro della barra del titolo, negli assi del pannello.</param>
        /// <param name="impostazioni">Distanza, altezza e tolleranze.</param>
        public PannelloCheSegue(Transform pannello, Vector3 riferimentoLocale, ImpostazioniPannello impostazioni)
        {
            this.pannello = pannello;
            this.riferimentoLocale = riferimentoLocale;
            this.impostazioni = impostazioni;
            beccheggioVoluto = Mathf.Atan2(impostazioni.AltezzaM, Mathf.Max(impostazioni.DistanzaM, 0.01f)) * Mathf.Rad2Deg;
        }

        /// <summary>Il pannello va subito davanti agli occhi e segue la testa da vicino per mezzo secondo.</summary>
        public void Ricentra() => secondiAggancio = SecondiAggancio;

        /// <summary>Da chiamare a ogni immagine con la testa (camera) del paziente.</summary>
        /// <param name="testa">La camera.</param>
        /// <param name="secondi">Tempo dall'immagine precedente.</param>
        public void Aggiorna(Transform testa, float secondi)
        {
            if (!impostazioni.Segue || testa == null || pannello == null)
            {
                return;
            }
            Vector3 occhi = testa.position;
            Quaternion sguardo = Sguardo(testa.forward);
            Vector3 voluto = occhi + sguardo * new Vector3(0f, impostazioni.AltezzaM, impostazioni.DistanzaM);
            Quaternion rotazioneVoluta = Quaternion.LookRotation(voluto - occhi, Vector3.up);
            if (secondiAggancio > 0f)
            {
                secondiAggancio -= Mathf.Max(secondi, 0f);
                inMovimento = false;
                Metti(voluto, rotazioneVoluta);
                return;
            }
            Vector3 attuale = pannello.TransformPoint(riferimentoLocale);
            // dove si trova il pannello rispetto allo sguardo: scarto orizzontale e verticale, in gradi
            Vector3 d = Quaternion.Inverse(sguardo) * (attuale - occhi);
            float orizzontale = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
            float verticale = Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg - beccheggioVoluto;
            float scarto = Vector3.Distance(attuale, voluto);
            // in verticale solo il margine in alto è stretto (testa che si abbassa = pannello che sale verso il bordo):
            // verso il basso c'è spazio, si tollera il triplo
            if (!inMovimento && (Mathf.Abs(orizzontale) > impostazioni.SogliaGradi
                                 || verticale > impostazioni.SogliaVerticaleGradi
                                 || verticale < -3f * impostazioni.SogliaVerticaleGradi
                                 || scarto > ScartoMassimoM))
            {
                inMovimento = true;
            }
            if (!inMovimento)
            {
                return;
            }
            // si gira attorno agli occhi (direzione e distanza separate): in una svolta grande il pannello
            // non passa attraverso la testa
            float passo = 1f - Mathf.Exp(-Mathf.Max(secondi, 0f) / SecondiScivolamento);
            Vector3 da = attuale - occhi;
            Vector3 a = voluto - occhi;
            Vector3 direzione = Vector3.Slerp(da.normalized, a.normalized, passo);
            float distanza = Mathf.Lerp(da.magnitude, a.magnitude, passo);
            Metti(occhi + direzione * distanza, Quaternion.Slerp(pannello.rotation, rotazioneVoluta, passo));
            if (Vector3.Angle(da, a) < ArrivatoSottoGradi && scarto < ArrivatoSottoM)
            {
                inMovimento = false;
            }
        }

        // Lo sguardo senza inclinazione di lato: imbardata dalla direzione orizzontale (tenuta ferma se si guarda
        // quasi in verticale, dove non è affidabile) e beccheggio limitato
        private Quaternion Sguardo(Vector3 avanti)
        {
            var orizzontale = new Vector2(avanti.x, avanti.z);
            if (orizzontale.magnitude >= OrizzontaleMinimo)
            {
                ultimaImbardata = Mathf.Atan2(avanti.x, avanti.z) * Mathf.Rad2Deg;
            }
            float beccheggio = -Mathf.Asin(Mathf.Clamp(avanti.y, -1f, 1f)) * Mathf.Rad2Deg;   // positivo = in giù
            return Quaternion.Euler(Mathf.Clamp(beccheggio, -BeccheggioMassimo, BeccheggioMassimo), ultimaImbardata, 0f);
        }

        // Ruota il pannello e lo sposta in modo che il punto di riferimento finisca in "riferimento"
        private void Metti(Vector3 riferimento, Quaternion rotazione)
        {
            pannello.rotation = rotazione;
            pannello.position += riferimento - pannello.TransformPoint(riferimentoLocale);
        }
    }
}
