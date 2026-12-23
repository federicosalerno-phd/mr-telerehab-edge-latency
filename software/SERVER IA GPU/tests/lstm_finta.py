"""Un file .h5 "alla Keras" piccolo e finto, scritto con h5py: serve ai test della conversione senza TensorFlow."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

import numpy as np


def scrivi_h5_finto(percorso: Path, unita: Sequence[int] = (4, 3), densi: Sequence[tuple[int, str]] = ((5, "relu"), (7, "softmax")),
                    lunghezza: int = 6, dim: int = 5, seme: int = 0,
                    modifica: dict[str, Any] | None = None, strato_extra: dict[str, Any] | None = None) -> Path:
    """Scrive un modello Sequential con LSTM (relu) + Dropout + Dense, come model_real_4p_best.h5 ma piccolo.

    Args:
        unita: unità di ogni LSTM (tutte con return_sequences tranne l'ultima).
        densi: (unità, attivazione) di ogni Dense.
        modifica: valori da cambiare nella config della prima LSTM (per provare i rifiuti).
        strato_extra: uno strato in più da mettere in testa (per provare i rifiuti).
    """
    import h5py

    rng = np.random.default_rng(seme)
    strati: list[dict[str, Any]] = [{"class_name": "InputLayer",
                                     "config": {"name": "ingresso", "batch_input_shape": [None, lunghezza, dim]}}]
    if strato_extra:
        strati.append(strato_extra)
    with h5py.File(percorso, "w") as f:
        pesi = f.create_group("model_weights")
        ingresso = dim
        for k, u in enumerate(unita):
            nome = f"lstm_{k}"
            config = {"name": nome, "units": u, "activation": "relu", "recurrent_activation": "sigmoid",
                      "return_sequences": k < len(unita) - 1, "use_bias": True, "go_backwards": False,
                      "stateful": False, "time_major": False}
            if k == 0 and modifica:
                config.update(modifica)
            strati.append({"class_name": "LSTM", "config": config})
            _scrivi_pesi(pesi, nome, {"kernel:0": rng.normal(0, 0.4, (ingresso, 4 * u)),
                                      "recurrent_kernel:0": rng.normal(0, 0.4, (u, 4 * u)),
                                      "bias:0": rng.normal(0, 0.2, (4 * u,))})
            ingresso = u
        for k, (u, attivazione) in enumerate(densi):
            nome = f"dense_{k}"
            strati.append({"class_name": "Dropout", "config": {"name": f"dropout_{k}", "rate": 0.4}})
            strati.append({"class_name": "Dense", "config": {"name": nome, "units": u, "activation": attivazione}})
            _scrivi_pesi(pesi, nome, {"kernel:0": rng.normal(0, 0.5, (ingresso, u)), "bias:0": rng.normal(0, 0.1, (u,))})
            ingresso = u
        f.attrs["model_config"] = json.dumps({"class_name": "Sequential", "config": {"name": "finto", "layers": strati}})
        f.attrs["keras_version"] = "2.12.0"
        f.attrs["backend"] = "tensorflow"
    return percorso


def _scrivi_pesi(gruppo: Any, nome: str, pesi: dict[str, np.ndarray]) -> None:
    """Come Keras: un gruppo per strato, i pesi in un sottogruppo, i nomi in ordine nell'attributo weight_names."""
    strato = gruppo.create_group(nome)
    nomi = []
    for chiave, valore in pesi.items():
        percorso = f"{nome}/cella/{chiave}"
        strato.create_dataset(percorso, data=np.asarray(valore, dtype=np.float32))
        nomi.append(percorso.encode())
    strato.attrs["weight_names"] = nomi
