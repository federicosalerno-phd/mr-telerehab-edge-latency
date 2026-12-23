// IMANOVISORE.CS - Quello che il visore chiede a una mano virtuale
// ==================================================================
// Due mani possibili, scelte nell'Inspector di VISORE PASSIVO:
//   - ManoVirtuale:   la vecchia mano protesica (MODEL), 15 pezzi rigidi;
//   - ManoRealistica: una mano umana con la pelle che si piega alle nocche.
// Tutte e due ricevono gli stessi dati (MANO del server o pose della mano fluida).

using UnityEngine;

namespace Com.TreDLab.VisorePassivo
{
    /// <summary>Una mano virtuale mossa con i messaggi MANO del server.</summary>
    public interface IManoVisore
    {
        /// <summary>Ossa (o pezzi) del modello che si muovono con i dati.</summary>
        int NumeroPezzi { get; }

        /// <summary>La mano è visibile adesso.</summary>
        bool Visibile { get; }

        /// <summary>Lega la mano alla testa (o alla stanza), dalla parte scelta, con il polso nel posto dato.</summary>
        /// <param name="testa">La camera (la testa del paziente).</param>
        /// <param name="lato">La mano da mostrare.</param>
        /// <param name="posto">Dove sta il polso e a cosa resta legato (vedi PostoMano.cs).</param>
        void Posiziona(Transform testa, LatoMano lato, PostoMano posto);

        /// <summary>Sposta il polso (l'ancora) in un punto del mondo, assi invariati: per Riferimento = Specchio.</summary>
        /// <param name="posizione">Il polso negli assi del mondo (metri).</param>
        void SpostaPolso(Vector3 posizione);

        /// <summary>Applica un MANO (o nasconde la mano se il server non l'ha trovata).</summary>
        /// <returns>Vero se dopo la chiamata la mano è visibile.</returns>
        bool Applica(MessaggioMano mano);

        /// <summary>Applica una posa della mano fluida, con le stesse regole di un MANO.</summary>
        /// <returns>Vero se dopo la chiamata la mano è visibile.</returns>
        bool Applica(PosaMano posa);

        /// <summary>Nasconde la mano.</summary>
        void Nascondi();
    }
}
