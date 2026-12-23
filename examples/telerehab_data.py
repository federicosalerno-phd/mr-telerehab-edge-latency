"""Loader for the measurement campaigns in ``data/``.

Reads the per-run folders of the patient PC, the AI server, the two SRT bridges and the
gateway analysis, pairs them into runs and exposes the per-frame tables. Nothing is copied:
every file is read from the repository root (``REPO``, the folder above ``examples/``).

Pairing rules (docs/campaigns.md, docs/data_dictionary.md):

* a run is a patient-PC folder ``<run>_paziente_<YYYYMMDD>_<HHMMSS>``;
* the AI-server folder ``<variant>_<date>_<YYYYMMDD>_<HHMMSS>`` (``giornata_...`` on 23 Oct)
  whose start time is within ``MATCH_TOLERANCE_S`` of the patient run; the match is then
  confirmed by the first ``t1_ns`` (the server copies it from the FRAME), as the original
  ``server_report.py`` does;
* the SRT bridges ``<run>_ponte_zbook_<ts>`` / ``<run>_ponte_server_<ts>`` with the same run
  name and a start time within ``MATCH_TOLERANCE_S``;
* the gateway analysis ``gateway_analysis/<run>_gateway_<ts>`` and the capture metadata
  ``gateway_capture_meta/<run>_gateway_<ts>`` by run name (their time stamps are those of the
  analysis or of the capture start, not of the patient run).

Exclusions: the runs listed in ``data/campaigns.json`` (``excluded``) are not in the archive;
the loader refuses to load them if they ever reappear. The 26 Oct campaign has no patient-side
data and is therefore not analysed (docs/campaigns.md).

Units: ``*_ns`` are wall-clock instants in ns, ``*_us`` intervals in us. The helper columns
added by this module are in **milliseconds** and end in ``_ms``.
"""

from __future__ import annotations

import json
import os
import pickle
import re
from dataclasses import dataclass, field
from datetime import datetime
from functools import cached_property
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

REPO = Path(os.environ.get("TELEREHAB_REPO", Path(__file__).resolve().parents[1]))  # this repository
DATA = Path(os.environ.get("TELEREHAB_DATA", REPO / "data"))  # override: data folder outside REPO
SOFTWARE = REPO / "software"
CACHE = Path(os.environ.get("TELEREHAB_CACHE", REPO / ".cache"))  # pickled CSVs, git-ignored

MATCH_TOLERANCE_S = 6.0  # docs/campaigns.md: "matched to a patient run by timestamp (within 6 s)"

# Runs whose clocks were not yet synchronised (docs/campaigns.md, 23 Oct: "prima_sincro_02 ...
# clocks not yet synchronised"). Single-clock intervals are valid; the clock table skips them.
UNSYNCHRONISED_RUNS = {"prima_sincro_02"}

# Headset mode is not written in the patient run_info. It is documented in docs/campaigns.md:
# 23 Oct "catena_01 full chain with headset (SMOOTH)", "sincro_fluida" SMOOTH, "sincro_diretta"
# DIRECT, "prima_sincro_02" and "webcam_02" without headset; from 5 Nov the suffix "-fluida"
# marks SMOOTH, every other run is DIRECT.
NO_HEADSET_RUNS = {"prima_sincro_02", "webcam_02"}

_PC_DIR = re.compile(r"(?P<run>.+)_paziente_(?P<d>\d{8})_(?P<t>\d{6})")
_BRIDGE_DIR = re.compile(r"(?P<run>.+)_ponte_(?P<side>zbook|server)_(?P<d>\d{8})_(?P<t>\d{6})")
_SERVER_DIR = re.compile(r"(?P<prefix>.+)_(?P<d>\d{8})_(?P<t>\d{6})")
_GW_DIR = re.compile(r"(?P<run>.+)_gateway_(?P<d>\d{8})_(?P<t>\d{6})")


def _stamp(d: str, t: str) -> datetime:
    return datetime.strptime(d + t, "%Y%m%d%H%M%S")


def _read_json(path: Path) -> dict:
    with Path(path).open(encoding="utf-8") as fh:
        return json.load(fh)


def read_csv(path: Path) -> pd.DataFrame:
    """CSV reader with an optional pickle cache outside the project folder (keyed by size and mtime)."""
    path = Path(path)
    if os.environ.get("TELEREHAB_NO_CACHE"):
        return pd.read_csv(path)
    st = path.stat()
    key = re.sub(r"[^A-Za-z0-9_.-]", "_", str(path.relative_to(REPO) if path.is_relative_to(REPO) else path))
    cached = CACHE / f"{key}.{st.st_size}.{int(st.st_mtime)}.pkl"
    if cached.is_file():
        with cached.open("rb") as fh:
            return pickle.load(fh)
    df = pd.read_csv(path)
    CACHE.mkdir(parents=True, exist_ok=True)
    with cached.open("wb") as fh:
        pickle.dump(df, fh, protocol=pickle.HIGHEST_PROTOCOL)
    return df


# --------------------------------------------------------------------------------------------
# netem profiles
# --------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Netem:
    """One netem configuration, per direction (both NICs carry the same one in all campaigns)."""

    delay_ms: float = 0.0
    jitter_ms: float = 0.0
    loss_pct: float = 0.0            # random loss, %
    ge: Optional[tuple] = None       # Gilbert-Elliott (p, r, 1-h, 1-k) in %
    rate_mbit: Optional[float] = None

    @property
    def added_rtt_ms(self) -> float:
        return 2.0 * self.delay_ms

    @property
    def mean_loss_pct(self) -> float:
        """Random loss, or the stationary mean loss of the Gilbert-Elliott chain."""
        if self.ge is None:
            return self.loss_pct
        p, r, one_minus_h, one_minus_k = (v / 100.0 for v in self.ge)
        bad = p / (p + r)
        return 100.0 * (bad * one_minus_h + (1.0 - bad) * one_minus_k)

    @property
    def is_none(self) -> bool:
        return (self.delay_ms == 0 and self.jitter_ms == 0 and self.loss_pct == 0 and self.ge is None
                and self.rate_mbit is None)

    @property
    def delay_only(self) -> bool:
        return self.jitter_ms == 0 and self.loss_pct == 0 and self.ge is None and self.rate_mbit is None

    def label(self) -> str:
        """Short English label, e.g. '25 ms, 1 % loss'. LaTeX-free."""
        if self.is_none:
            return "none"
        parts = [f"{self.delay_ms:g} ms" + (f" ± {self.jitter_ms:g} ms" if self.jitter_ms else "")]
        if self.ge is not None:
            parts.append(f"GE loss, mean {self.mean_loss_pct:.2f} %")
        elif self.loss_pct:
            parts.append(f"{self.loss_pct:g} % loss")
        if self.rate_mbit is not None:
            parts.append(f"{self.rate_mbit:g} Mbit/s")
        return ", ".join(parts)


_SHEET_GE = re.compile(r"ge:([\d.]+)%,([\d.]+)%,([\d.]+)%,([\d.]+)%")


def parse_sheet_netem(text: str) -> Netem:
    """Parse the 'rete' column of software/AUTOMATICO/prove_punto3.csv ('25ms 10ms 1%', 'togli', ...)."""
    text = text.strip()
    if text in ("togli", ""):
        return Netem()
    tokens = text.split()
    delay = float(tokens[0].removesuffix("ms"))
    jitter = float(tokens[1].removesuffix("ms")) if len(tokens) > 1 else 0.0
    loss, ge, rate = 0.0, None, None
    for tok in tokens[2:]:
        m = _SHEET_GE.fullmatch(tok)
        if m:
            ge = tuple(float(v) for v in m.groups())
        elif tok.endswith("mbit"):
            rate = float(tok.removesuffix("mbit"))
        elif tok.endswith("%"):
            loss = float(tok.removesuffix("%"))
    return Netem(delay, jitter, loss, ge, rate)


_QDISC = re.compile(r"^qdisc netem 30: dev (?P<dev>\S+) .*?limit \d+\s*(?P<rest>.*)$")


def parse_qdisc(rest: str) -> Netem:
    """Parse the netem part of a 'tc qdisc show' line (stato_gateway.txt)."""
    delay = jitter = loss = 0.0
    ge = None
    rate = None
    m = re.search(r"delay ([\d.]+)(us|ms|s)(?:\s+([\d.]+)(us|ms|s))?", rest)
    unit = {"us": 1e-3, "ms": 1.0, "s": 1e3}
    if m:
        delay = float(m.group(1)) * unit[m.group(2)]
        if m.group(3):
            jitter = float(m.group(3)) * unit[m.group(4)]
    m = re.search(r"loss gemodel p ([\d.]+)% r ([\d.]+)% 1-h ([\d.]+)% 1-k ([\d.]+)%", rest)
    if m:
        ge = tuple(float(v) for v in m.groups())
    else:
        m = re.search(r"loss ([\d.]+)%", rest)
        if m:
            loss = float(m.group(1))
    m = re.search(r"rate ([\d.]+)(K|M|G)bit", rest)
    if m:
        r = float(m.group(1)) * {"K": 1e-3, "M": 1.0, "G": 1e3}[m.group(2)]
        rate = None if r >= 1000 else r   # 'rate 10Gbit' keeps packets in order, it is not a limit
    return Netem(delay, jitter, loss, ge, rate)


def read_applied_netem(meta_dir: Path) -> Dict[str, Netem]:
    """netem applied on each gateway NIC at the start of the capture (first block of stato_gateway.txt)."""
    out: Dict[str, Netem] = {}
    path = Path(meta_dir) / "stato_gateway.txt"
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("### dopo"):
            break
        m = _QDISC.match(line.strip())
        if m and m.group("dev") not in out:
            out[m.group("dev")] = parse_qdisc(m.group("rest"))
    return out


def read_profile_sheet() -> pd.DataFrame:
    """The 18-profile run sheet of 11 Nov with the parsed netem of each profile."""
    sheet = pd.read_csv(SOFTWARE / "AUTOMATICO" / "prove_punto3.csv", encoding="utf-8-sig", dtype=str)
    sheet["profile"] = sheet["profilo"].astype(int)
    sheet["netem"] = sheet["rete"].map(parse_sheet_netem)
    return sheet


# --------------------------------------------------------------------------------------------
# runs
# --------------------------------------------------------------------------------------------

@dataclass
class Run:
    campaign: str
    name: str
    start: datetime
    pc_dir: Path
    server_dir: Optional[Path] = None
    bridge_client_dir: Optional[Path] = None
    bridge_server_dir: Optional[Path] = None
    gateway_dir: Optional[Path] = None
    gateway_meta_dir: Optional[Path] = None
    warnings: List[str] = field(default_factory=list)

    # ---------------- identity ----------------
    @property
    def day(self) -> str:
        return self.campaign[:10]

    @property
    def tokens(self) -> List[str]:
        return self.name.split("_")

    @property
    def transport(self) -> str:
        """'SRT' for runs whose name contains the token 'srt' (docs/campaigns.md), else 'TCP'."""
        return "SRT" if "srt" in self.tokens else "TCP"

    @property
    def repetition(self) -> Optional[int]:
        last = self.tokens[-1]
        return int(last) if last.isdigit() else None

    @property
    def has_gateway(self) -> bool:
        return (DATA / self.campaign / "gateway_analysis").is_dir()

    @property
    def network(self) -> str:
        if self.day == "2026-10-23":
            return "lab cable"
        if self.has_gateway:
            return "lab gateway"
        if self.name.startswith("hotspot5g_senzats"):
            return "hotspot direct"
        if self.name.startswith("hotspot5g"):
            return "hotspot Tailscale"
        if self.name.startswith("wifits"):
            return "Wi-Fi Tailscale"
        return "unknown"

    @property
    def headset_mode(self) -> Optional[str]:
        base = self.name.rsplit("_", 1)[0]
        if base in NO_HEADSET_RUNS or self.name in NO_HEADSET_RUNS:
            return None
        if "fluida" in self.name or self.name.startswith("catena"):
            return "SMOOTH"
        return "DIRECT"

    @property
    def scenario(self) -> str:
        """Scenario part of the name: 'normale', 'p04-r25', 'ritardo10', 'B100', 'tcp', ..."""
        toks = self.tokens[:-1] if self.repetition is not None else list(self.tokens)
        if toks and re.fullmatch(r"(imm|vid)-(tf|onnx)(-fluida)?", toks[0]):
            toks = toks[1:]
        if toks and toks[0] == "srt":
            toks = toks[1:]
        return "_".join(toks)

    @property
    def profile(self) -> Optional[int]:
        """11 Nov profile number (01 = 'normale')."""
        if self.day != "2026-11-11":
            return None
        if self.scenario == "normale":
            return 1
        m = re.match(r"p(\d\d)-", self.scenario)
        return int(m.group(1)) if m else None

    # ---------------- run_info ----------------
    @cached_property
    def pc_info(self) -> dict:
        return _read_json(self.pc_dir / "run_info.json")

    @cached_property
    def server_info(self) -> dict:
        return _read_json(self.server_dir / "run_info.json") if self.server_dir else {}

    @cached_property
    def bridge_client_info(self) -> dict:
        return _read_json(self.bridge_client_dir / "ponte_info.json") if self.bridge_client_dir else {}

    @cached_property
    def bridge_server_info(self) -> dict:
        return _read_json(self.bridge_server_dir / "ponte_info.json") if self.bridge_server_dir else {}

    @property
    def end_reason(self) -> Optional[str]:
        return self.pc_info.get("riepilogo", {}).get("motivo_fine")

    @property
    def completed(self) -> bool:
        """The patient PC stopped because the planned duration elapsed (prove_giornata.py: 'durata')."""
        return self.end_reason == "durata"

    @property
    def variant(self) -> Optional[str]:
        """Server variant from the server's own run_info (the run name can be wrong, see 5 Nov)."""
        cfg = self.server_info.get("config", {})
        if not cfg:
            return None
        hand = {"immagine": "imm", "video": "vid", None: "imm"}[cfg.get("modalita_mano")]
        lstm = {"tf": "tf", "onnx-cpu": "onnx", None: "tf"}[cfg.get("motore_lstm")]
        return f"{hand}-{lstm}"

    @property
    def confidence_threshold(self) -> Optional[float]:
        return self.server_info.get("config", {}).get("soglia_confidenza")

    @property
    def srt_latency_ms(self) -> Optional[tuple]:
        """(forward, return) SRT receive latency agreed by the bridges, ms."""
        info = self.bridge_client_info
        if not info:
            return None
        agreed = info.get("latenze_concordate") or {}
        return agreed.get("andata_ms"), agreed.get("ritorno_ms")

    @cached_property
    def netem(self) -> Optional[Netem]:
        """netem applied on the gateway (patient-side NIC eno1; both NICs are checked to agree)."""
        if self.gateway_meta_dir is None:
            return None
        applied = read_applied_netem(self.gateway_meta_dir)
        if not applied:
            return Netem()
        values = set(applied.values())
        if len(values) != 1:
            self.warnings.append(f"netem differs between NICs: {applied}")
        return applied.get("eno1", next(iter(applied.values())))

    # ---------------- tables ----------------
    def pc_frames(self) -> pd.DataFrame:
        return read_csv(self.pc_dir / "paziente_frame.csv")

    def pc_messages(self) -> pd.DataFrame:
        return read_csv(self.pc_dir / "paziente_messaggi.csv")

    def pc_receipts(self) -> pd.DataFrame:
        return read_csv(self.pc_dir / "paziente_ricevute.csv")

    def pc_pings(self) -> pd.DataFrame:
        return read_csv(self.pc_dir / "paziente_ping.csv")

    def server_frames(self) -> pd.DataFrame:
        return read_csv(self.server_dir / "server_frame.csv")

    def server_judgements(self) -> pd.DataFrame:
        return read_csv(self.server_dir / "server_giudizi.csv")

    def bridge_stats(self, side: str = "client") -> Optional[pd.DataFrame]:
        d = self.bridge_client_dir if side == "client" else self.bridge_server_dir
        return read_csv(d / "ponte_srt.csv") if d else None

    def gateway_frames(self) -> Optional[pd.DataFrame]:
        if self.gateway_dir is None or not (self.gateway_dir / "gateway_frame.csv").is_file():
            return None
        return read_csv(self.gateway_dir / "gateway_frame.csv")

    def gateway_pings(self) -> Optional[pd.DataFrame]:
        if self.gateway_dir is None or not (self.gateway_dir / "gateway_ping.csv").is_file():
            return None
        return read_csv(self.gateway_dir / "gateway_ping.csv")

    # ---------------- derived per-frame tables (ms) ----------------
    def hands(self) -> pd.DataFrame:
        """One row per HAND received at the PC, with the perceived latency where a receipt exists.

        Columns (ms): hand_loop_ms = t11 - t1; server_ms = t5 - t4; network_ms = hand loop - server;
        forward_ms = t_inoltro - t11; headset_rtt_ms = PC <-> headset round trip;
        perceived_ms = (t_inoltro - t1) + headset_rtt / 2 (recomputed from the stamps and checked
        against the column stima_arrivo_us); shown_ms = stima_mostrato_us.
        """
        msg = self.pc_messages()
        hand = msg[msg["tipo"] == "mano"].copy()
        hand["hand_loop_ms"] = (hand["t_arrivo_ns"] - hand["t1_ns"]) / 1e6
        hand["server_ms"] = (hand["t_server_ns"] - hand["t4_ns"]) / 1e6
        hand["network_ms"] = hand["hand_loop_ms"] - hand["server_ms"]
        hand["forward_ms"] = hand["inoltro_us"] / 1e3
        rec = self.pc_receipts()
        rec = rec[rec["tipo"] == "mano"][["frame_id", "t_inoltro_ns", "rete_visore_us", "stima_arrivo_us",
                                          "stima_mostrato_us", "mostrato_us"]]
        rec = rec.drop_duplicates("frame_id")
        out = hand.merge(rec, on="frame_id", how="left", suffixes=("", "_rec"))
        out["headset_rtt_ms"] = out["rete_visore_us"] / 1e3
        out["perceived_ms"] = (out["t_inoltro_ns"] - out["t1_ns"]) / 1e6 + out["headset_rtt_ms"] / 2
        out["shown_ms"] = out["stima_mostrato_us"] / 1e3
        check = (out["perceived_ms"] - out["stima_arrivo_us"] / 1e3).abs()
        if (check > 0.01).any():
            self.warnings.append(f"perceived latency differs from stima_arrivo_us by up to {check.max():.3f} ms")
        return out

    def judgements_pc(self) -> pd.DataFrame:
        """One row per JUDGEMENT received at the PC: judgement_loop_ms = t12 - t1; server_ms = t6 - t4."""
        msg = self.pc_messages()
        j = msg[msg["tipo"] == "giudizio"].copy()
        j["judgement_loop_ms"] = (j["t_arrivo_ns"] - j["t1_ns"]) / 1e6
        j["server_ms"] = (j["t_server_ns"] - j["t4_ns"]) / 1e6
        return j


# --------------------------------------------------------------------------------------------
# discovery and pairing
# --------------------------------------------------------------------------------------------

def campaigns() -> Dict[str, dict]:
    return _read_json(DATA / "campaigns.json")


def excluded_names() -> set:
    return {name for info in campaigns().values() for name in info.get("excluded", [])}


def _first_t1(path: Path) -> Optional[int]:
    try:
        df = pd.read_csv(path, usecols=["t1_ns"], nrows=1)
    except (OSError, ValueError):
        return None
    return int(df["t1_ns"].iloc[0]) if len(df) else None


def _nearest(start: datetime, candidates: Dict[Path, datetime]) -> Optional[Path]:
    best, best_dt = None, None
    for path, ts in candidates.items():
        dt = abs((ts - start).total_seconds())
        if dt <= MATCH_TOLERANCE_S and (best_dt is None or dt < best_dt):
            best, best_dt = path, dt
    return best


def load_runs(campaign_filter: Optional[List[str]] = None) -> List[Run]:
    """All analysed runs, paired with their server, bridge and gateway folders.

    Raises if an excluded folder is found in the archive or if a pairing is ambiguous.
    """
    excluded = excluded_names()
    runs: List[Run] = []
    for campaign in sorted(campaigns()):
        if campaign_filter and campaign not in campaign_filter:
            continue
        cdir = DATA / campaign
        pc_root = cdir / "patient_pc"
        if not pc_root.is_dir():
            continue  # 26 Oct: no patient-side data
        servers = {}
        for d in (cdir / "ai_server").iterdir():
            m = _SERVER_DIR.fullmatch(d.name)
            if m and d.is_dir():
                servers[d] = _stamp(m.group("d"), m.group("t"))
        bridges = {"zbook": {}, "server": {}}
        for sub, side in (("srt_bridge_client", "zbook"), ("srt_bridge_server", "server")):
            root = cdir / sub
            if not root.is_dir():
                continue
            for d in root.iterdir():
                m = _BRIDGE_DIR.fullmatch(d.name)
                if m and d.is_dir() and d.name not in excluded:
                    bridges[side][d] = (m.group("run"), _stamp(m.group("d"), m.group("t")))
        gw = {}
        for sub in ("gateway_analysis", "gateway_capture_meta"):
            root = cdir / sub
            if root.is_dir():
                for d in root.iterdir():
                    m = _GW_DIR.fullmatch(d.name)
                    if m and d.is_dir():
                        if (sub, m.group("run")) in gw:
                            raise RuntimeError(f"two {sub} folders for {m.group('run')}")
                        gw[(sub, m.group("run"))] = d
        used_servers = set()
        for d in sorted(pc_root.iterdir()):
            m = _PC_DIR.fullmatch(d.name)
            if not m or not d.is_dir():
                continue
            if d.name in excluded:
                raise RuntimeError(f"excluded run present in the archive: {d.name}")
            run = Run(campaign, m.group("run"), _stamp(m.group("d"), m.group("t")), d)
            # AI server: nearest start within tolerance, confirmed by the first t1
            srv = _nearest(run.start, {p: t for p, t in servers.items() if p not in used_servers})
            if srv is None:
                run.warnings.append("no server folder within tolerance")
            else:
                f_pc, f_srv = _first_t1(d / "paziente_frame.csv"), _first_t1(srv / "server_frame.csv")
                if f_pc is not None and f_srv is not None and f_pc != f_srv:
                    run.warnings.append(f"first t1 differs between PC and server ({srv.name})")
                run.server_dir = srv
                used_servers.add(srv)
            for side, attr in (("zbook", "bridge_client_dir"), ("server", "bridge_server_dir")):
                cands = {p: ts for p, (name, ts) in bridges[side].items() if name == run.name}
                setattr(run, attr, _nearest(run.start, cands))
            run.gateway_dir = gw.get(("gateway_analysis", run.name))
            run.gateway_meta_dir = gw.get(("gateway_capture_meta", run.name))
            if run.transport == "SRT" and (run.bridge_client_dir is None or run.bridge_server_dir is None):
                run.warnings.append("SRT run without both bridge folders")
            runs.append(run)
    return runs


# --------------------------------------------------------------------------------------------
# clock offset (re-implementation of software/ORCHESTRATORE/controllo_orologi.py)
# --------------------------------------------------------------------------------------------

FASTEST_PCT = 10        # controllo_orologi.py QUOTA_VELOCI
PINGS_PER_GROUP = 10    # controllo_orologi.py PING_PER_FINESTRA
MIN_GROUPS = 5          # controllo_orologi.py MINIMO_RETTA


def clock_offset(pings: pd.DataFrame) -> dict:
    """Offset (server - PC), its uncertainty and drift from the four-stamp pings of one run.

    As controllo_orologi.py: offset = median of theta over the 10 % fastest pings, uncertainty =
    the largest delta/2 among them, drift = Theil-Sen slope over the fastest ping of each group of
    10 (us/s = ppm), only with at least 50 pings.
    """
    p = pings.dropna(subset=["t_a_ns", "t_b_ns", "t_c_ns", "t_d_ns"]).copy()
    p = p.astype({c: "int64" for c in ("t_a_ns", "t_b_ns", "t_c_ns", "t_d_ns")})
    p["theta_us"] = ((p.t_b_ns - p.t_a_ns) + (p.t_c_ns - p.t_d_ns)) / 2000
    p["delta_us"] = ((p.t_d_ns - p.t_a_ns) - (p.t_c_ns - p.t_b_ns)) / 1000
    total = len(p)
    p = p[p.delta_us > 0].sort_values("t_a_ns").reset_index(drop=True)
    res = {"pings": total, "impossible": total - len(p), "offset_ms": np.nan, "uncertainty_ms": np.nan,
           "drift_ppm": np.nan, "rtt_median_ms": np.nan}
    if p.empty:
        return res
    res["rtt_median_ms"] = float(p.delta_us.median()) / 1e3
    threshold = np.percentile(p.delta_us.to_numpy(), FASTEST_PCT)   # linear, as _percentile()
    fast = p[p.delta_us <= threshold]
    res["offset_ms"] = float(fast.theta_us.median()) / 1e3
    res["uncertainty_ms"] = float(fast.delta_us.max()) / 2 / 1e3
    groups = len(p) // PINGS_PER_GROUP
    if groups >= MIN_GROUPS:
        n = len(p)
        pts = [p.iloc[k * n // groups:(k + 1) * n // groups].sort_values("delta_us").iloc[0] for k in range(groups)]
        t0 = pts[0].t_a_ns
        xs = np.array([(q.t_a_ns - t0) / 1e9 for q in pts])
        ys = np.array([q.theta_us for q in pts])
        i, j = np.triu_indices(len(xs), k=1)
        ok = xs[j] != xs[i]
        res["drift_ppm"] = float(np.median((ys[j][ok] - ys[i][ok]) / (xs[j][ok] - xs[i][ok])))
    return res


# --------------------------------------------------------------------------------------------
# statistics helpers
# --------------------------------------------------------------------------------------------

def p95(values) -> float:
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    return float(np.percentile(v, 95)) if v.size else float("nan")


def median(values) -> float:
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    return float(np.median(v)) if v.size else float("nan")


def input_rate(t4_ns: pd.Series) -> tuple:
    """(frames - 1, seconds between first and last arrival): sum both over runs to pool rates."""
    t = np.sort(t4_ns.to_numpy(dtype="int64"))
    if t.size < 2:
        return 0, 0.0
    return t.size - 1, (t[-1] - t[0]) / 1e9
