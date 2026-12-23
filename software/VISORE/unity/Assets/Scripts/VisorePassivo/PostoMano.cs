// POSTOMANO.CS - Dove compare la mano virtuale: il polso fermo, come attaccato al braccio
// =======================================================================================
// Una mano vera non galleggia davanti agli occhi: è attaccata all'avambraccio, che arriva
// da sotto, e quando la si guarda la si vede un po' dall'alto. Qui:
//   - l'ANCORA è il POLSO della mano virtuale. La mano gira attorno al polso, come una mano
//     vera (fino al 05/11 l'ancora era il centro della mano e il polso girava attorno a lui);
//   - con la mano che segue la testa, l'ancora è figlia della camera ma inclinata: sono gli
//     assi del CORPO del paziente visti da una testa che guarda in giù di InclinazioneGradi.
//     Il polso sta nel corpo, davanti al petto, e la mano si vede come quando si abbassa lo
//     sguardo sulla propria mano: il polso resta appena sotto il bordo basso del campo visivo
//     e la mano "spunta da sotto";
//   - con la mano ferma nella stanza il corpo è quello vero: per vederla il paziente abbassa
//     davvero lo sguardo;
//   - con Riferimento = Specchio (dal 10/11, come la versione attiva) gli assi sono quelli
//     della stanza come in Stanza, ma il polso si sposta a ogni immagine nel punto specchiato
//     del polso della mano sana, che il visore vede con il suo hand tracking (IPolsoSano).
//     Lo specchio è il piano verticale che passa per la testa al momento della scelta della
//     mano, diretto come lo sguardo (orizzontale): la mano virtuale è simmetrica a quella sana
//     rispetto al piano in mezzo al corpo, come nella versione attiva (lì il piano è x = 0 del
//     mondo, la testa quando parte l'app). Dita e forma restano quelle della rete.
// I dati del server sono già negli assi del corpo (x = destra, y = su, z = avanti, vedi
// scena_mano.py): in tutti i modi vanno negli assi dell'ancora così come sono.
// Attenzione con Specchio: la POSIZIONE arriva dal visore (un'immagine di ritardo), dita e
// orientamento dalla rete (cattura, server, rete e mano fluida: circa 100 ms). Nelle prove con
// ritardi o perdite di rete la posizione non ne risente: per confrontare il ritardo percepito
// si tiene lo stesso modo in tutta una campagna (il riepilogo del log scrive quale).
//
// HoloLens 2 vede circa ±14,5 gradi in verticale. Con i valori della scena (polso 0,30 m sotto
// gli occhi e 0,35 m avanti, testa inclinata di 24 gradi) il polso si vede a 16,6 gradi sotto il
// centro: 2 gradi fuori dal campo visivo, quindi la mano entra dal bordo basso e il taglio del
// polso non si vede (con 25 gradi, a mano in giù, se ne vedeva una striscia sul bordo).

using UnityEngine;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Dove sta il polso della mano virtuale rispetto agli occhi del paziente.</summary>
    public struct PostoMano
    {
        /// <summary>Testa = segue lo sguardo; Stanza = resta dove compare adesso; Specchio = come Stanza, poi il polso
        /// va nel punto specchiato della mano sana vista dal visore.</summary>
        public RiferimentoMano Riferimento;

        /// <summary>Polso: distanza in avanti dagli occhi, negli assi del corpo (metri).</summary>
        public float AvantiM;

        /// <summary>Polso: distanza sotto gli occhi, negli assi del corpo (metri).</summary>
        public float SottoM;

        /// <summary>Polso: distanza di lato, verso la mano scelta (metri).</summary>
        public float LatoM;

        /// <summary>Solo con la mano che segue la testa: quanto la testa guarda in giù verso la mano (gradi).</summary>
        public float InclinazioneGradi;
    }

    /// <summary>Chi sa dove il visore vede la mano sana (il suo hand tracking): serve a Riferimento = Specchio.</summary>
    public interface IPolsoSano
    {
        /// <summary>Il polso della mano sana nel mondo, se il visore la vede adesso.</summary>
        /// <param name="latoSano">La mano sana (l'opposta di quella virtuale).</param>
        /// <param name="polso">Uscita: posizione del polso negli assi del mondo (metri).</param>
        /// <returns>Vero se il visore vede la mano sana in questa immagine.</returns>
        bool ProvaPolso(LatoMano latoSano, out Vector3 polso);
    }

    /// <summary>Lo specchio tra mano sana e mano virtuale: piano verticale per la testa, diretto come lo sguardo.</summary>
    public readonly struct PianoSpecchio
    {
        /// <summary>Prepara lo specchio dalla testa di adesso (vedi l'intestazione).</summary>
        public PianoSpecchio(Transform testa)
        {
            // gli stessi assi dell'ancora nella stanza: il piano resta perpendicolare alla sua x (la destra del corpo)
            Origine = testa.position;
            Destra = AncoraMano.AssiStanza(testa) * Vector3.right;
        }

        /// <summary>Un punto del piano (la testa al momento della scelta).</summary>
        public Vector3 Origine { get; }

        /// <summary>Perpendicolare al piano, verso destra (orizzontale).</summary>
        public Vector3 Destra { get; }

        /// <summary>Il punto simmetrico di p rispetto al piano.</summary>
        public Vector3 Specchia(Vector3 p) => p - 2f * Vector3.Dot(p - Origine, Destra) * Destra;
    }

    /// <summary>Mette l'ancora (il polso) della mano virtuale.</summary>
    public static class AncoraMano
    {
        /// <summary>Lega l'ancora alla testa (inclinata) o la fissa nella stanza, dalla parte scelta.</summary>
        /// <param name="ancora">L'ancora della mano: il polso.</param>
        /// <param name="testa">La camera (la testa del paziente).</param>
        /// <param name="sinistra">Vero per la mano sinistra: il polso va a sinistra.</param>
        /// <param name="posto">Dove mettere il polso.</param>
        public static void Metti(Transform ancora, Transform testa, bool sinistra, PostoMano posto)
        {
            var polso = new Vector3(sinistra ? -posto.LatoM : posto.LatoM, -posto.SottoM, posto.AvantiM);
            if (posto.Riferimento == RiferimentoMano.Testa)
            {
                // figlia della camera: Unity la sposta con la testa a ogni immagine. "corpo" = gli assi del corpo
                // visti da una testa che guarda in giù di InclinazioneGradi (in Unity una rotazione +x guarda in giù)
                Quaternion corpo = Quaternion.Euler(-posto.InclinazioneGradi, 0f, 0f);
                ancora.SetParent(testa, false);
                ancora.localPosition = corpo * polso;
                ancora.localRotation = corpo;
                return;
            }
            // ferma nella stanza (anche Specchio, che poi sposta il polso)
            ancora.SetParent(null, false);
            Quaternion stanza = AssiStanza(testa);
            ancora.SetPositionAndRotation(testa.position + stanza * polso, stanza);
        }

        /// <summary>Gli assi del corpo nella stanza: la verticale vera, avanti = la direzione orizzontale dello sguardo.</summary>
        /// <remarks>Usati dall'ancora nella stanza e dal piano dello specchio: devono restare gli stessi.</remarks>
        public static Quaternion AssiStanza(Transform testa)
        {
            Vector3 avanti = testa.forward;
            avanti.y = 0f;
            if (avanti.sqrMagnitude < 1e-6f)
            {
                avanti = Vector3.forward;               // sguardo quasi verticale: direzione non affidabile
            }
            return Quaternion.LookRotation(avanti.normalized, Vector3.up);
        }

        /// <summary>A quanti gradi sotto il centro della vista si vede il polso, con la testa che guarda come previsto.</summary>
        /// <remarks>Con la mano che segue la testa è sempre così; ferma nella stanza, con lo sguardo orizzontale.</remarks>
        public static float GradiSottoLoSguardo(PostoMano posto)
        {
            float nelCorpo = Mathf.Atan2(posto.SottoM, posto.AvantiM) * Mathf.Rad2Deg;
            return posto.Riferimento == RiferimentoMano.Testa ? nelCorpo - posto.InclinazioneGradi : nelCorpo;
        }
    }
}
