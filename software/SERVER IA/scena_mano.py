"""
SCENA_MANO.PY - Blocco "Scene Update": specchiare la mano e preparare le ossa
=============================================================================
Prende i 21 punti in metri trovati da MediaPipe (punti_mano.py) e prepara,
per ogni osso della mano virtuale, POSIZIONE e ROTAZIONE già pronte per Unity.
Il visore deve solo applicarle: è "passivo".

I passaggi, in ordine:
1. Dagli assi della webcam agli assi del paziente.
   MediaPipe usa gli assi dell'immagine: x a destra, y in BASSO, z lontano
   dalla camera. Come questi assi corrispondano al paziente dipende da dove
   sta la webcam:
     - "frontale":  webcam davanti al paziente che lo guarda (es. portatile);
     - "dall_alto": webcam sopra la mano, lato alto dell'immagine = avanti.
2. Specchiatura: la mano sana diventa quella mancante (destra <-> sinistra),
   riflettendola sul piano che divide il corpo a metà (x -> -x).
3. Assi di Unity: x a destra, y in alto, z in avanti (sistema "sinistrorso").
4. Ossa. Per ogni osso (falange, metacarpo o palmo):
     - posizione = punto medio tra le due articolazioni;
     - asse Y locale = direzione dell'osso, verso la punta del dito;
     - asse Z locale = verso il lato del palmo, perpendicolare all'osso:
         * dita e palmo: Z = osso × asse trasversale della mano (dalla base
           dell'indice a quella del mignolo). Il dito si piega proprio attorno
           a quell'asse, quindi Z segue la flessione e non si capovolge mai,
           nemmeno nel pugno;
         * pollice: si muove su un altro piano, quindi Z = normale del palmo
           resa perpendicolare all'osso.
       Con la mano piatta le due regole danno lo stesso asse.
   La rotazione è un quaternione (x, y, z, w) calcolato con la stessa regola
   di Quaternion.LookRotation di Unity: in Unity si usa così com'è.

Le posizioni sono in metri, relative al centro della mano: è il visore a
decidere DOVE mettere la mano nella stanza (punto di ancoraggio).
Il calcolo è vettoriale (tutte le ossa insieme), così occupa pochissimo tempo.
"""

from __future__ import annotations

import numpy as np

from protocollo import VALORI_PER_OSSO

# Indici dei 21 punti MediaPipe
POLSO = 0
INDICE_BASE = 5
MIGNOLO_BASE = 17
BASI_DITA = (5, 9, 13, 17)

# Ossa delle dita: (nome, articolazione di partenza, articolazione verso la punta)
OSSA_DITA: tuple[tuple[str, int, int], ...] = (
    ("pollice_metacarpo", 1, 2),
    ("pollice_prossimale", 2, 3),
    ("pollice_distale", 3, 4),
    ("indice_metacarpo", 0, 5),
    ("indice_prossimale", 5, 6),
    ("indice_intermedia", 6, 7),
    ("indice_distale", 7, 8),
    ("medio_metacarpo", 0, 9),
    ("medio_prossimale", 9, 10),
    ("medio_intermedia", 10, 11),
    ("medio_distale", 11, 12),
    ("anulare_metacarpo", 0, 13),
    ("anulare_prossimale", 13, 14),
    ("anulare_intermedia", 14, 15),
    ("anulare_distale", 15, 16),
    ("mignolo_metacarpo", 0, 17),
    ("mignolo_prossimale", 17, 18),
    ("mignolo_intermedia", 18, 19),
    ("mignolo_distale", 19, 20),
)
# Ordine delle ossa nel messaggio MANO: prima il palmo, poi le dita
NOMI_OSSA: tuple[str, ...] = ("palmo",) + tuple(nome for nome, _, _ in OSSA_DITA)

# Assi camera (x destra, y giù, z lontano) -> assi corpo (X destra, Y su, Z indietro)
DA_CAMERA_A_CORPO: dict[str, np.ndarray] = {
    # la webcam guarda il paziente: la sua destra è la sinistra del paziente
    "frontale": np.diag([-1.0, -1.0, 1.0]),
    # la webcam guarda in giù: lontano dalla camera = verso il basso
    "dall_alto": np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]]),
}

_INIZI_DITA = np.array([inizio for _, inizio, _ in OSSA_DITA])
_FINI_DITA = np.array([fine for _, _, fine in OSSA_DITA])
_E_POLLICE = np.array([False] + [nome.startswith("pollice") for nome, _, _ in OSSA_DITA])
_SPECCHIO = np.array([-1.0, 1.0, 1.0])
_CORPO_A_UNITY = np.array([1.0, 1.0, -1.0])
_ASSE_Y = np.array([0.0, 1.0, 0.0])
_QUATERNIONE_NULLO = np.array([0.0, 0.0, 0.0, 1.0])
_EPS = 1e-9
# Se l'osso è quasi parallelo al riferimento (< ~3°) la rotazione attorno
# all'osso non è definita bene: si usa la rotazione più breve.
_MIN_RIFERIMENTO = 0.05


def in_coordinate_unity(mondo_camera: np.ndarray, posizione_camera: str,
                        specchia: bool = True) -> np.ndarray:
    """Porta i 21 punti dagli assi della camera agli assi di Unity.

    Args:
        mondo_camera: (21, 3) punti in metri, assi della camera (MediaPipe).
        posizione_camera: chiave di DA_CAMERA_A_CORPO.
        specchia: se vero, trasforma la mano sana in quella mancante.

    Returns:
        (21, 3) punti in metri, assi di Unity.
    """
    if posizione_camera not in DA_CAMERA_A_CORPO:
        raise ValueError(f"posizione_camera sconosciuta: {posizione_camera}")
    corpo = np.asarray(mondo_camera, dtype=np.float64) @ DA_CAMERA_A_CORPO[posizione_camera].T
    if specchia:
        corpo = corpo * _SPECCHIO
    return corpo * _CORPO_A_UNITY


def calcola_ossa(punti_unity: np.ndarray, inverti_normale: bool = False) -> np.ndarray:
    """Posizione e rotazione di ogni osso (regole nell'intestazione del modulo).

    Args:
        punti_unity: (21, 3) punti in metri, già negli assi di Unity.
        inverti_normale: gira di 180° l'asse Z di tutte le ossa (taratura).

    Returns:
        (20, 7) float32: per ogni osso, nell'ordine di NOMI_OSSA,
        [x, y, z, qx, qy, qz, qw].
    """
    punti = np.asarray(punti_unity, dtype=np.float64)
    if punti.shape != (21, 3):
        raise ValueError(f"Attesi 21 punti 3D, ricevuto {punti.shape}")
    centro_palmo = punti[[POLSO, *BASI_DITA]].mean(axis=0)
    inizi = np.vstack((punti[POLSO], punti[_INIZI_DITA]))
    fini = np.vstack((centro_palmo, punti[_FINI_DITA]))
    su, su_valido = _normalizza_righe(fini - inizi, _EPS)

    normale = _normalizza(np.cross(punti[INDICE_BASE] - punti[POLSO], punti[MIGNOLO_BASE] - punti[POLSO]))
    trasversale = _normalizza(punti[MIGNOLO_BASE] - punti[INDICE_BASE])
    if normale is None or trasversale is None:
        riferimento = np.zeros_like(su)          # mano degenere: rotazione più breve per tutti
    else:
        dita = np.cross(su, trasversale)
        pollice = normale - (su @ normale)[:, np.newaxis] * su
        riferimento = np.where(_E_POLLICE[:, np.newaxis], pollice, dita)
        if inverti_normale:
            riferimento = -riferimento
    avanti, avanti_valido = _normalizza_righe(riferimento, _MIN_RIFERIMENTO)

    quaternioni = np.tile(_QUATERNIONE_NULLO, (len(su), 1))
    con_avanti = su_valido & avanti_valido
    if con_avanti.any():
        quaternioni[con_avanti] = _look_rotation_righe(avanti[con_avanti], su[con_avanti])
    ricaduta = su_valido & ~avanti_valido
    if ricaduta.any():
        quaternioni[ricaduta] = _from_to_righe(_ASSE_Y, su[ricaduta])

    ossa = np.empty((len(su), VALORI_PER_OSSO), dtype=np.float32)
    ossa[:, :3] = (inizi + fini) / 2.0
    ossa[:, 3:] = quaternioni
    return ossa


def calcola_scena(mondo_camera: np.ndarray, posizione_camera: str,
                  inverti_normale: bool = False) -> np.ndarray:
    """Dai punti MediaPipe in metri alle ossa della mano specchiata, pronte per Unity.

    Args:
        mondo_camera: (21, 3) punti in metri, assi della camera (MediaPipe).
        posizione_camera: "frontale" o "dall_alto".
        inverti_normale: gira di 180° l'asse Z di tutte le ossa (taratura).

    Returns:
        (20, 7) float32, come calcola_ossa.
    """
    return calcola_ossa(in_coordinate_unity(mondo_camera, posizione_camera, specchia=True),
                        inverti_normale)


def look_rotation(avanti: np.ndarray, su: np.ndarray) -> np.ndarray:
    """Come Quaternion.LookRotation(avanti, su) di Unity.

    Asse Z = avanti; asse X = su × Z; asse Y = Z × X.

    Args:
        avanti: direzione dell'asse Z.
        su: direzione approssimativa dell'asse Y (non parallela ad avanti).

    Returns:
        Quaternione [x, y, z, w] con w >= 0.
    """
    avanti_riga = np.asarray(avanti, dtype=np.float64).reshape(1, 3)
    su_riga = np.asarray(su, dtype=np.float64).reshape(1, 3)
    if np.linalg.norm(avanti_riga) < _EPS:
        raise ValueError("direzione 'avanti' nulla")
    if np.linalg.norm(np.cross(su_riga, avanti_riga)) < _EPS:
        raise ValueError("'avanti' e 'su' sono paralleli")
    return _look_rotation_righe(avanti_riga, su_riga)[0]


def from_to_rotation(da: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Come Quaternion.FromToRotation(da, a) di Unity: la rotazione più breve.

    Args:
        da: vettore di partenza.
        a: vettore di arrivo.

    Returns:
        Quaternione [x, y, z, w] (identità se uno dei vettori è nullo).
    """
    u, v = _normalizza(da), _normalizza(a)
    if u is None or v is None:
        return _QUATERNIONE_NULLO.copy()
    return _from_to_righe(u, v[np.newaxis])[0]


def quaternione_da_matrice(matrice: np.ndarray) -> np.ndarray:
    """Quaternione [x, y, z, w] (w >= 0) da una matrice di rotazione 3x3 (colonne = assi)."""
    return _quaternioni_da_matrici(np.asarray(matrice, dtype=np.float64)[np.newaxis])[0]


def ruota_vettore(quaternione: np.ndarray, vettore: np.ndarray) -> np.ndarray:
    """Applica la rotazione a un vettore (come quaternione * vettore in Unity)."""
    xyz = np.asarray(quaternione[:3], dtype=np.float64)
    w = float(quaternione[3])
    v = np.asarray(vettore, dtype=np.float64)
    t = 2.0 * np.cross(xyz, v)
    return v + w * t + np.cross(xyz, t)


def _look_rotation_righe(avanti: np.ndarray, su: np.ndarray) -> np.ndarray:
    """look_rotation su n righe: (n, 3), (n, 3) -> (n, 4). Ingressi non degeneri."""
    asse_z = avanti / np.linalg.norm(avanti, axis=1, keepdims=True)
    asse_x = np.cross(su, asse_z)
    asse_x /= np.linalg.norm(asse_x, axis=1, keepdims=True)
    asse_y = np.cross(asse_z, asse_x)
    return _quaternioni_da_matrici(np.stack((asse_x, asse_y, asse_z), axis=-1))


def _from_to_righe(da: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Rotazioni più brevi dal vettore 'da' a ogni riga di 'a' (righe unitarie): (n, 4)."""
    u = da / np.linalg.norm(da)
    coseno = a @ u
    quaternioni = np.concatenate((np.cross(u, a), (1.0 + coseno)[:, np.newaxis]), axis=1)
    opposti = coseno < -1.0 + 1e-9
    if opposti.any():
        # vettori opposti: mezzo giro attorno a un asse perpendicolare
        asse = _normalizza(np.cross(u, [1.0, 0.0, 0.0]))
        if asse is None:
            asse = _normalizza(np.cross(u, [0.0, 0.0, 1.0]))
        quaternioni[opposti] = np.append(asse, 0.0)
    quaternioni /= np.linalg.norm(quaternioni, axis=1, keepdims=True)
    return _canonici(quaternioni)


def _quaternioni_da_matrici(matrici: np.ndarray) -> np.ndarray:
    """(n, 3, 3) matrici di rotazione (colonne = assi) -> (n, 4) [x, y, z, w], w >= 0.

    Metodo di Shepperd: per ogni matrice si usa la formula più stabile, scelta
    in base alla più grande tra 4w², 4x², 4y², 4z².
    """
    m = matrici
    traccia = m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]
    quadrati = np.stack((1.0 + traccia, 1.0 + 2.0 * m[:, 0, 0] - traccia,
                         1.0 + 2.0 * m[:, 1, 1] - traccia, 1.0 + 2.0 * m[:, 2, 2] - traccia), axis=1)
    scelta = np.argmax(quadrati, axis=1)
    s = 2.0 * np.sqrt(np.maximum(quadrati[np.arange(len(m)), scelta], _EPS))
    d21, d02, d10 = m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1]
    s01, s02, s12 = m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    candidati = (
        np.stack((d21 / s, d02 / s, d10 / s, s / 4.0), axis=1),     # w più grande
        np.stack((s / 4.0, s01 / s, s02 / s, d21 / s), axis=1),     # x più grande
        np.stack((s01 / s, s / 4.0, s12 / s, d02 / s), axis=1),     # y più grande
        np.stack((s02 / s, s12 / s, s / 4.0, d10 / s), axis=1),     # z più grande
    )
    quaternioni = np.choose(scelta[:, np.newaxis], candidati)
    quaternioni /= np.linalg.norm(quaternioni, axis=1, keepdims=True)
    return _canonici(quaternioni)


def _normalizza_righe(vettori: np.ndarray, minimo: float) -> tuple[np.ndarray, np.ndarray]:
    """Normalizza ogni riga; restituisce anche quali righe erano abbastanza lunghe."""
    lunghezze = np.linalg.norm(vettori, axis=1)
    valide = lunghezze >= minimo
    unitari = np.zeros_like(vettori)
    unitari[valide] = vettori[valide] / lunghezze[valide, np.newaxis]
    return unitari, valide


def _normalizza(vettore: np.ndarray, minimo: float = _EPS) -> np.ndarray | None:
    """Vettore di lunghezza 1, oppure None se è troppo corto per avere una direzione."""
    v = np.asarray(vettore, dtype=np.float64)
    lunghezza = float(np.linalg.norm(v))
    return None if lunghezza < minimo else v / lunghezza


def _canonici(quaternioni: np.ndarray) -> np.ndarray:
    """q e -q sono la stessa rotazione: si sceglie sempre quella con w >= 0."""
    return np.where(quaternioni[:, 3:4] < 0, -quaternioni, quaternioni)
