"""
TFLITE_A_ONNX.PY - Prototipo: le due reti di MediaPipe (hand_landmarker.task) in formato ONNX
=============================================================================================
Primo passo della strada "MediaPipe sulla GPU" (vedi plan\\gpu_server_20261104.md): le reti dentro
hand_landmarker.task sono TensorFlow Lite, che su Windows gira solo sulla CPU. Riscritte in ONNX
girano con ONNX Runtime anche su CUDA. Qui c'è SOLO la conversione delle reti, non la parte di
MediaPipe intorno (ritaglio della mano, ancore del palmo, filtri): quella è il lavoro grosso che resta.

Le due reti usano pochi operatori (contati il 04/11): CONV_2D, DEPTHWISE_CONV_2D, PRELU, ADD,
MAX_POOL_2D, PAD, RESHAPE, RESIZE_BILINEAR, CONCATENATION, FULLY_CONNECTED, LOGISTIC, MEAN e
DEQUANTIZE (i pesi sono salvati in float16 e diventano float32). Ognuno ha qui il suo equivalente ONNX.

Due differenze da gestire:
- TFLite tiene le immagini come (1, altezza, larghezza, canali), ONNX come (1, canali, altezza, larghezza):
  si gira l'ingresso una volta all'inizio e si girano i pesi delle convoluzioni; prima di RESHAPE si
  torna all'ordine di TFLite, perché l'ordine dei numeri appiattiti deve restare quello.
- il "padding SAME" di TFLite con passo 2 aggiunge più bordo in fondo che in cima: in ONNX i bordi si
  scrivono a mano (_bordi_same).

Per leggere il formato .tflite serve lo schema di TensorFlow (schema_py_generated.py): si prende,
in sola lettura, dall'installazione di TensorFlow del venv rete6g (--schema). Servono onnx e flatbuffers.

Uso:  .venv_gpu\\Scripts\\python.exe tflite_a_onnx.py            → modelli\\mano_rilevatore.onnx, modelli\\mano_punti.onnx
Controllo e tempi: prova_mediapipe_onnx.py.
"""

from __future__ import annotations

import argparse
import importlib.util
import logging
import zipfile
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np

logger = logging.getLogger("tflite_a_onnx")

CARTELLA_BASE = Path(__file__).resolve().parent
SCHEMA_PREDEFINITO = (CARTELLA_BASE.parent / "rete6g" / "venv" / "Lib" / "site-packages" / "tensorflow" / "lite"
                      / "python" / "schema_py_generated.py")
RETI = {"hand_detector.tflite": "mano_rilevatore.onnx", "hand_landmarks_detector.tflite": "mano_punti.onnx"}
_ATTIVAZIONI = {0: None, 1: "Relu", 3: "Relu6"}        # fusedActivationFunction di TFLite
_SAME, _VALID = 0, 1                                   # padding di TFLite


def carica_schema(percorso: Path) -> ModuleType:
    """Il modulo con le classi del formato .tflite (generato da TensorFlow), caricato dal file."""
    if not percorso.is_file():
        raise FileNotFoundError(f"Schema TFLite non trovato: {percorso}")
    spec = importlib.util.spec_from_file_location("schema_tflite", percorso)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _bordi_same(dim: int, kernel: int, passo: int) -> tuple[int, int]:
    """Bordi (inizio, fine) del padding SAME di TensorFlow lungo una dimensione."""
    totale = max((-(-dim // passo) - 1) * passo + kernel - dim, 0)
    return totale // 2, totale - totale // 2


class Convertitore:
    """Traduce un sottografo TFLite in nodi ONNX, un operatore alla volta."""

    def __init__(self, schema: ModuleType, contenuto: bytes) -> None:
        self.s = schema
        self.modello = schema.ModelT.InitFromObj(schema.Model.GetRootAs(contenuto, 0))
        self.grafo = self.modello.subgraphs[0]
        self.nomi_op = {v: k for k, v in vars(schema.BuiltinOperator).items() if not k.startswith("_")}
        self.nodi: list[Any] = []
        self.pesi: list[Any] = []
        self.costanti: dict[int, np.ndarray] = {}     # tensori costanti (pesi), già in float32
        self.nomi: dict[int, str] = {}                # tensore TFLite → nome ONNX (attivazioni in NCHW)
        self._contatore = 0

    # --------------------------------------------------------------- aiuti
    def _nuovo(self, base: str) -> str:
        self._contatore += 1
        return f"{base}_{self._contatore}"

    def _forma(self, indice: int) -> list[int]:
        return [int(d) for d in self.grafo.tensors[indice].shape]

    def _costante(self, valore: np.ndarray, base: str = "c") -> str:
        from onnx import numpy_helper

        nome = self._nuovo(base)
        self.pesi.append(numpy_helper.from_array(np.ascontiguousarray(valore), nome))
        return nome

    def _dati(self, indice: int) -> np.ndarray | None:
        """Il contenuto di un tensore costante (dal buffer del file), o None se è un'attivazione."""
        if indice in self.costanti:
            return self.costanti[indice]
        tensore = self.grafo.tensors[indice]
        buffer = self.modello.buffers[tensore.buffer]
        if buffer.data is None or len(buffer.data) == 0:
            return None
        tipi = {self.s.TensorType.FLOAT32: np.float32, self.s.TensorType.FLOAT16: np.float16,
                self.s.TensorType.INT32: np.int32, self.s.TensorType.INT64: np.int64}
        dati = np.frombuffer(bytes(bytearray(buffer.data)), dtype=tipi[tensore.type]).reshape(self._forma(indice))
        return dati

    def _attiva(self, uscita: str, codice: int, base: str) -> str:
        """Applica l'attivazione "fusa" di TFLite (nessuna, Relu o Relu6) dopo un nodo."""
        attivazione = _ATTIVAZIONI.get(codice, "?")
        if attivazione is None:
            return uscita
        from onnx import helper

        finale = self._nuovo(base + "_att")
        if attivazione == "Relu":
            self.nodi.append(helper.make_node("Relu", [uscita], [finale]))
        elif attivazione == "Relu6":
            self.nodi.append(helper.make_node("Clip", [uscita, self._costante(np.array(0, np.float32)),
                                                       self._costante(np.array(6, np.float32))], [finale]))
        else:
            raise ValueError(f"Attivazione TFLite {codice} non prevista")
        return finale

    # --------------------------------------------------------------- conversione
    def converti(self, nome_grafo: str) -> Any:
        """Il modello ONNX: ingresso (1, altezza, larghezza, 3) come TFLite, uscite con le forme di TFLite."""
        import onnx
        from onnx import TensorProto, helper

        ingresso = self.grafo.inputs[0]
        forma_in = self._forma(ingresso)
        nome_in = self.grafo.tensors[ingresso].name.decode()
        self.nomi[ingresso] = self._nuovo("ingresso_nchw")
        self.nodi.append(helper.make_node("Transpose", [nome_in], [self.nomi[ingresso]], perm=[0, 3, 1, 2]))
        for op in self.grafo.operators:
            codice = self.modello.operatorCodes[op.opcodeIndex]
            nome = self.nomi_op[max(codice.builtinCode, codice.deprecatedBuiltinCode)]
            metodo = getattr(self, f"_op_{nome.lower()}", None)
            if metodo is None:
                raise ValueError(f"Operatore TFLite {nome} non previsto dal convertitore")
            metodo(op)
        uscite = []
        for indice in self.grafo.outputs:
            nome_out = self.grafo.tensors[indice].name.decode()
            self.nodi.append(helper.make_node("Identity", [self.nomi[indice]], [nome_out]))
            uscite.append(helper.make_tensor_value_info(nome_out, TensorProto.FLOAT, self._forma(indice)))
        grafo = helper.make_graph(self.nodi, nome_grafo,
                                  [helper.make_tensor_value_info(nome_in, TensorProto.FLOAT, forma_in)],
                                  uscite, initializer=self.pesi)
        modello = helper.make_model(grafo, opset_imports=[helper.make_opsetid("", 17)],
                                    producer_name="SERVER IA GPU - tflite_a_onnx.py")
        modello.ir_version = 8
        onnx.checker.check_model(modello)
        return modello

    def _op_dequantize(self, op: Any) -> None:
        dati = self._dati(op.inputs[0])
        if dati is None:
            raise ValueError("DEQUANTIZE di un'attivazione non previsto")
        self.costanti[op.outputs[0]] = dati.astype(np.float32)

    def _op_conv_2d(self, op: Any, profondita: bool = False) -> None:
        from onnx import helper

        o = op.builtinOptions
        pesi = self._dati(op.inputs[1])
        bias = self._dati(op.inputs[2]) if len(op.inputs) > 2 and op.inputs[2] >= 0 else None
        _, alt, larg, canali = self._forma(op.inputs[0])
        if profondita:                                  # (1, kh, kw, canali·moltiplicatore) → (uscite, 1, kh, kw)
            w = np.transpose(pesi, (3, 0, 1, 2))
            gruppi = canali
        else:                                           # (uscite, kh, kw, ingressi) → (uscite, ingressi, kh, kw)
            w = np.transpose(pesi, (0, 3, 1, 2))
            gruppi = 1
        kh, kw = w.shape[2], w.shape[3]
        if o.padding == _SAME:
            (t, b), (l, r) = _bordi_same(alt, kh, o.strideH), _bordi_same(larg, kw, o.strideW)
        else:
            t = b = l = r = 0
        ingressi = [self.nomi[op.inputs[0]], self._costante(w.astype(np.float32), "w")]
        if bias is not None:
            ingressi.append(self._costante(bias.astype(np.float32), "b"))
        uscita = self._nuovo("conv")
        self.nodi.append(helper.make_node("Conv", ingressi, [uscita], strides=[o.strideH, o.strideW],
                                          pads=[t, l, b, r], group=gruppi,
                                          dilations=[o.dilationHFactor, o.dilationWFactor]))
        self.nomi[op.outputs[0]] = self._attiva(uscita, o.fusedActivationFunction, "conv")

    def _op_depthwise_conv_2d(self, op: Any) -> None:
        self._op_conv_2d(op, profondita=True)

    def _op_prelu(self, op: Any) -> None:
        from onnx import helper

        alfa = self._dati(op.inputs[1])                 # (1, 1, canali) o (canali,) in ordine NHWC
        uscita = self._nuovo("prelu")
        pendenza = self._costante(alfa.reshape(-1, 1, 1).astype(np.float32), "alfa")
        self.nodi.append(helper.make_node("PRelu", [self.nomi[op.inputs[0]], pendenza], [uscita]))
        self.nomi[op.outputs[0]] = uscita

    def _op_add(self, op: Any) -> None:
        from onnx import helper

        nomi = []
        for indice in op.inputs:
            dati = self._dati(indice)
            if dati is None:
                nomi.append(self.nomi[indice])
            elif dati.ndim == 4:                        # costante NHWC → NCHW
                nomi.append(self._costante(np.transpose(dati, (0, 3, 1, 2)).astype(np.float32)))
            else:
                nomi.append(self._costante(dati.astype(np.float32)))
        uscita = self._nuovo("add")
        self.nodi.append(helper.make_node("Add", nomi, [uscita]))
        self.nomi[op.outputs[0]] = self._attiva(uscita, op.builtinOptions.fusedActivationFunction, "add")

    def _op_max_pool_2d(self, op: Any) -> None:
        from onnx import helper

        o = op.builtinOptions
        _, alt, larg, _ = self._forma(op.inputs[0])
        if o.padding == _SAME:
            (t, b), (l, r) = _bordi_same(alt, o.filterHeight, o.strideH), _bordi_same(larg, o.filterWidth, o.strideW)
        else:
            t = b = l = r = 0
        uscita = self._nuovo("pool")
        self.nodi.append(helper.make_node("MaxPool", [self.nomi[op.inputs[0]]], [uscita],
                                          kernel_shape=[o.filterHeight, o.filterWidth],
                                          strides=[o.strideH, o.strideW], pads=[t, l, b, r]))
        self.nomi[op.outputs[0]] = self._attiva(uscita, o.fusedActivationFunction, "pool")

    def _op_pad(self, op: Any) -> None:
        from onnx import helper

        bordi = self._dati(op.inputs[1]).astype(np.int64)   # (4, 2) in ordine N, H, W, C
        ordine = [0, 3, 1, 2]                               # → N, C, H, W
        onnx_bordi = np.array([bordi[i, 0] for i in ordine] + [bordi[i, 1] for i in ordine], dtype=np.int64)
        uscita = self._nuovo("pad")
        self.nodi.append(helper.make_node("Pad", [self.nomi[op.inputs[0]], self._costante(onnx_bordi, "bordi")],
                                          [uscita], mode="constant"))
        self.nomi[op.outputs[0]] = uscita

    def _op_resize_bilinear(self, op: Any) -> None:
        from onnx import helper

        o = op.builtinOptions
        alt, larg = (int(v) for v in self._dati(op.inputs[1]))
        canali = self._forma(op.inputs[0])[3]
        if o.alignCorners:
            modo = "align_corners"
        else:
            modo = "half_pixel" if o.halfPixelCenters else "asymmetric"
        uscita = self._nuovo("resize")
        self.nodi.append(helper.make_node(
            "Resize", [self.nomi[op.inputs[0]], "", "", self._costante(np.array([1, canali, alt, larg], np.int64), "dim")],
            [uscita], mode="linear", coordinate_transformation_mode=modo))
        self.nomi[op.outputs[0]] = uscita

    def _op_reshape(self, op: Any) -> None:
        from onnx import helper

        forma_out = np.array(self._forma(op.outputs[0]), dtype=np.int64)
        sorgente = self.nomi[op.inputs[0]]
        if len(self._forma(op.inputs[0])) == 4:          # torna all'ordine NHWC prima di appiattire
            nhwc = self._nuovo("nhwc")
            self.nodi.append(helper.make_node("Transpose", [sorgente], [nhwc], perm=[0, 2, 3, 1]))
            sorgente = nhwc
        if len(forma_out) == 4:
            raise ValueError("RESHAPE verso 4 dimensioni non previsto")
        uscita = self._nuovo("reshape")
        self.nodi.append(helper.make_node("Reshape", [sorgente, self._costante(forma_out, "forma")], [uscita]))
        self.nomi[op.outputs[0]] = uscita

    def _op_concatenation(self, op: Any) -> None:
        from onnx import helper

        if any(len(self._forma(i)) == 4 for i in op.inputs):
            raise ValueError("CONCATENATION di immagini (4 dimensioni) non previsto")
        uscita = self._nuovo("concat")
        self.nodi.append(helper.make_node("Concat", [self.nomi[i] for i in op.inputs], [uscita],
                                          axis=op.builtinOptions.axis))
        self.nomi[op.outputs[0]] = self._attiva(uscita, op.builtinOptions.fusedActivationFunction, "concat")

    def _op_mean(self, op: Any) -> None:
        from onnx import helper

        assi = [int(a) for a in np.atleast_1d(self._dati(op.inputs[1]))]
        if sorted(assi) != [1, 2] or len(self._forma(op.inputs[0])) != 4:
            raise ValueError(f"MEAN sugli assi {assi} non previsto (solo media su altezza e larghezza)")
        uscita = self._nuovo("media")                   # opset 17: gli assi sono un attributo
        self.nodi.append(helper.make_node("ReduceMean", [self.nomi[op.inputs[0]]], [uscita], axes=[2, 3],
                                          keepdims=int(op.builtinOptions.keepDims)))
        self.nomi[op.outputs[0]] = uscita

    def _op_fully_connected(self, op: Any) -> None:
        from onnx import helper

        if len(self._forma(op.inputs[0])) != 2:
            raise ValueError("FULLY_CONNECTED su ingresso non piatto non previsto")
        pesi = self._dati(op.inputs[1]).astype(np.float32)     # (uscite, ingressi)
        ingressi = [self.nomi[op.inputs[0]], self._costante(pesi, "fc")]
        if len(op.inputs) > 2 and op.inputs[2] >= 0:
            ingressi.append(self._costante(self._dati(op.inputs[2]).astype(np.float32), "fcb"))
        uscita = self._nuovo("fc")
        self.nodi.append(helper.make_node("Gemm", ingressi, [uscita], transB=1))
        self.nomi[op.outputs[0]] = self._attiva(uscita, op.builtinOptions.fusedActivationFunction, "fc")

    def _op_logistic(self, op: Any) -> None:
        from onnx import helper

        uscita = self._nuovo("sigmoide")
        self.nodi.append(helper.make_node("Sigmoid", [self.nomi[op.inputs[0]]], [uscita]))
        self.nomi[op.outputs[0]] = uscita


def converti_task(task: Path, schema: Path, cartella: Path) -> dict[str, Path]:
    """Converte le due reti del .task; restituisce i file .onnx scritti."""
    import onnx

    modulo = carica_schema(schema)
    scritti: dict[str, Path] = {}
    with zipfile.ZipFile(task) as archivio:
        for nome_tflite, nome_onnx in RETI.items():
            modello = Convertitore(modulo, archivio.read(nome_tflite)).converti(nome_tflite.removesuffix(".tflite"))
            percorso = cartella / nome_onnx
            onnx.save(modello, str(percorso))
            scritti[nome_tflite] = percorso
            logger.info("%s → %s (%d nodi)", nome_tflite, percorso.name, len(modello.graph.node))
    return scritti


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(description="Le reti di hand_landmarker.task in formato ONNX (prototipo)")
    parser.add_argument("--task", type=Path, default=CARTELLA_BASE / "modelli" / "hand_landmarker.task")
    parser.add_argument("--schema", type=Path, default=SCHEMA_PREDEFINITO)
    parser.add_argument("--cartella", type=Path, default=CARTELLA_BASE / "modelli")
    args = parser.parse_args()
    converti_task(args.task, args.schema, args.cartella)


if __name__ == "__main__":
    main()
