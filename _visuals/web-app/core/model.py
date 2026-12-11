"""GRU seed ensemble of SolarSentinel, run with NumPy only.

The network and its inputs are exactly those of the single-target GRU of Notebook 05b
(three seeds, averaged in Notebook 07). Notebook 08 exports the weights to
``model/gru_seed_ensemble.npz`` and checks that this module reproduces every stored
test forecast.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

RAW_CHANNELS = ("bz_gsm", "speed", "density", "by_gsm", "b_mag")
POLICY_CHANNELS = ("bz_gsm", "speed", "density")          # gap-filled by the policy
VALUE_CHANNELS = ("bz_gsm", "speed", "log_density", "by_gsm", "log_b_mag", "log_newell")
MASK_CHANNELS = ("observed_bz_gsm", "observed_speed", "observed_density", "observed_by_gsm",
                 "observed_b_mag", "filled_bz_gsm", "filled_speed", "filled_density", "available_newell")
CHANNELS = VALUE_CHANNELS + MASK_CHANNELS
STATIC = ("kp_last_completed_block", "season_sin", "season_cos", "ut_sin", "ut_cos")
WINDOW = 180
MAX_TERMINAL_FILL = 4      # trailing gaps up to the issue minute (Notebook 02 validation: 1-4 min)
MAX_INTERNAL_FILL = 20     # gaps with observations on both sides (Notebook 02 validation: 1-20 min)
MIN_JOINT_MINUTES = 144    # Notebook 01 coverage rule: minutes with all five channels observed
FRESH_MINUTES = 5          # Notebook 01 freshness rule: a joint observation in the last 5 minutes
OUTPUTS = ("kp", "q10", "q50", "q90", "storm_probability")
AUX_TARGETS = ("hp30_max", "hp60_max", "sym_h_min", "ae_max")   # multi-task GRU of Notebook 05b, in this order
SYMH_SCALE_NT = 20.0
LAYERS = ("gru.weight_ih_l0", "gru.weight_hh_l0", "gru.bias_ih_l0", "gru.bias_hh_l0",
          "gru.weight_ih_l1", "gru.weight_hh_l1", "gru.bias_ih_l1", "gru.bias_hh_l1",
          "head.0.weight", "head.0.bias", "head.3.weight", "head.3.bias")
SCALER = ("value_mean", "value_std", "static_mean", "static_std", "kp_mean", "kp_std")
AUX_SCALER = ("aux_mean", "aux_std")
ENSEMBLES = {"single_target": ("gru_seed_ensemble.npz", "model_card.json"),
             "multi_task": ("gru_multitask_ensemble.npz", "model_card_multitask.json")}


def aux_to_index_scale(name, z):
    """Inverse of the Notebook 05b target transforms: SYM-H asinh(x / 20 nT), AE ln(1 + x), Hpo none."""
    z = np.asarray(z, dtype=np.float64)
    if name == "sym_h_min":
        return SYMH_SCALE_NT * np.sinh(z)
    if name == "ae_max":
        return np.expm1(z)
    return z
MODEL_DIR = Path(__file__).resolve().parents[1] / "model"


def newell_coupling(bz, v, by):
    """Newell et al. (2007): dPhi/dt = V^(4/3) Bt^(2/3) sin^(8/3)(theta/2), as in Notebook 03."""
    bz, v, by = (np.asarray(a, dtype=np.float64) for a in (bz, v, by))
    half_sin = np.abs(np.sin(np.arctan2(by, bz) / 2))
    return v ** (4 / 3) * np.hypot(by, bz) ** (2 / 3) * half_sin ** (8 / 3)


def fill_gaps_carry(raw):
    """Carry-forward gap filling of Notebook 03 for POLICY_CHANNELS (Bz, speed, density).

    A missing minute takes the last observed value of its channel if its gap has
    observations on both sides and is at most 20 minutes long, or if it is a trailing gap
    (up to the issue minute) of at most 4 minutes; all other minutes stay missing.
    raw: (n, 180, 5) as in build_inputs. Returns (n, 180, 3).
    """
    values = np.asarray(raw, dtype=np.float32)[:, :, :len(POLICY_CHANNELS)]
    observed = np.isfinite(values)
    positions = np.arange(values.shape[1])[None, :, None]
    prev_obs = np.maximum.accumulate(np.where(observed, positions, -1), axis=1)
    next_obs = np.minimum.accumulate(np.where(observed, positions, values.shape[1])[:, ::-1, :], axis=1)[:, ::-1, :]
    has_left, has_right = prev_obs >= 0, next_obs < values.shape[1]
    internal = ~observed & has_left & has_right
    terminal = ~observed & has_left & ~has_right
    internal_length = np.where(internal, next_obs - prev_obs - 1, 0)
    terminal_length = np.where(terminal, (values.shape[1] - 1) - prev_obs, 0)
    fill = (internal & (internal_length <= MAX_INTERNAL_FILL)) | (terminal & (terminal_length <= MAX_TERMINAL_FILL))
    carry_value = np.take_along_axis(values, np.maximum(prev_obs, 0), axis=1)
    return np.where(observed, values, np.where(fill, carry_value, np.nan)).astype(np.float32)


def availability(raw):
    """Coverage and freshness rules of Notebook 01/03 from original observations only.

    Returns joint observed minutes, minutes since the last joint observation (NaN if none)
    and whether a forecast may be issued (>= 144 joint minutes and one in the last 5).
    """
    joint = np.isfinite(np.asarray(raw, dtype=np.float32)).all(axis=2)
    joint_minutes = joint.sum(axis=1)
    last = np.where(joint.any(axis=1), (joint.shape[1] - 1) - np.argmax(joint[:, ::-1], axis=1), -1)
    age = np.where(last >= 0, (joint.shape[1] - 1) - last, np.nan)
    eligible = (joint_minutes >= MIN_JOINT_MINUTES) & joint[:, -FRESH_MINUTES:].any(axis=1)
    return {"joint_observed_minutes": joint_minutes, "joint_age_minutes": age, "eligible": eligible}


def calendar_inputs(target_block_utc):
    """Season and UT terms of the target block midpoint, exactly as in Notebook 03."""
    midpoint = pd.DatetimeIndex(pd.to_datetime(target_block_utc, utc=True)) + pd.Timedelta(minutes=90)
    year_fraction = (midpoint.day_of_year - 1 + midpoint.hour / 24 + midpoint.minute / 1440) \
        / np.where(midpoint.is_leap_year, 366.0, 365.0)
    ut_fraction = (midpoint.hour + midpoint.minute / 60) / 24
    return np.column_stack([np.sin(2 * np.pi * year_fraction), np.cos(2 * np.pi * year_fraction),
                            np.sin(2 * np.pi * ut_fraction), np.cos(2 * np.pi * ut_fraction)])


def static_inputs(last_kp, target_block_utc):
    """The 5 static inputs: Kp of the last completed block, then the four calendar terms."""
    last_kp = np.atleast_1d(np.asarray(last_kp, dtype=np.float64))
    return np.column_stack([last_kp, calendar_inputs(target_block_utc)]).astype(np.float32)


def build_inputs(raw, filled):
    """Model inputs from one-minute solar wind, exactly as in Notebook 05.

    raw:    (n, 180, 5) observed values of RAW_CHANNELS, NaN where not observed.
    filled: (n, 180, 3) POLICY_CHANNELS after gap filling: observed values unchanged,
            filled minutes with their filled value, NaN where still missing.
    Returns values (n, 180, 6) with NaN for missing values and masks (n, 180, 9) of 0/1.
    """
    raw, filled = np.asarray(raw, dtype=np.float32), np.asarray(filled, dtype=np.float32)
    if raw.ndim != 3 or raw.shape[1:] != (WINDOW, len(RAW_CHANNELS)):
        raise ValueError(f"raw must have shape (n, {WINDOW}, {len(RAW_CHANNELS)}), not {raw.shape}.")
    if filled.shape != raw.shape[:2] + (len(POLICY_CHANNELS),):
        raise ValueError(f"filled must have shape (n, {WINDOW}, {len(POLICY_CHANNELS)}), not {filled.shape}.")
    observed = np.isfinite(raw)
    bz, v, n_p, by, b = (raw[:, :, i] for i in range(len(RAW_CHANNELS)))
    if (n_p[observed[:, :, 2]] < 0).any() or (b[observed[:, :, 4]] < 0).any() or (v[observed[:, :, 1]] <= 0).any():
        raise ValueError("Negative density or field magnitude, or non-positive speed.")
    if not np.array_equal(filled[observed[:, :, :3]], raw[:, :, :3][observed[:, :, :3]]):
        raise ValueError("Gap filling changed an observed value.")
    if (filled[:, :, 2][np.isfinite(filled[:, :, 2])] < 0).any():
        raise ValueError("Gap filling produced a negative density.")

    policy_values = filled.copy()
    policy_values[:, :, 2] = np.log1p(policy_values[:, :, 2])
    newell = newell_coupling(bz, v, by)
    common = np.stack([by, np.log1p(b), np.log1p(newell)], axis=2)
    was_filled = ~observed[:, :, :3] & np.isfinite(filled)
    masks = np.concatenate([observed, was_filled, np.isfinite(newell)[:, :, None]], axis=2)
    values = np.concatenate([policy_values, common], axis=2)
    return values.astype(np.float32), masks.astype(np.float32)


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def _softplus(x):
    return np.logaddexp(0.0, x)


class GRUMember:
    """One trained GRU: 2 layers of 64 units, then Linear-ReLU-Linear to 5 outputs."""

    def __init__(self, seed, weights, scaler):
        self.seed, self.w, self.s = seed, weights, scaler
        self.hidden = weights["gru.weight_hh_l0"].shape[1]

    def _gru_layer(self, x, layer):
        w_ih, w_hh = self.w[f"gru.weight_ih_l{layer}"], self.w[f"gru.weight_hh_l{layer}"]
        b_ih, b_hh = self.w[f"gru.bias_ih_l{layer}"], self.w[f"gru.bias_hh_l{layer}"]
        h_size = self.hidden
        gates_in = x @ w_ih.T + b_ih                       # (n, T, 3H): reset, update, new (PyTorch order)
        h = np.zeros((x.shape[0], h_size), dtype=np.float32)
        out = np.empty((x.shape[0], x.shape[1], h_size), dtype=np.float32)
        for t in range(x.shape[1]):
            gates_h = h @ w_hh.T + b_hh
            r = _sigmoid(gates_in[:, t, :h_size] + gates_h[:, :h_size])
            z = _sigmoid(gates_in[:, t, h_size:2 * h_size] + gates_h[:, h_size:2 * h_size])
            n = np.tanh(gates_in[:, t, 2 * h_size:] + r * gates_h[:, 2 * h_size:])
            h = (1.0 - z) * n + z * h
            out[:, t] = h
        return out

    def raw_outputs(self, values, masks, static):
        """The 5 network outputs before decoding (dropout is inactive at prediction time)."""
        k = len(VALUE_CHANNELS)
        scaled = np.nan_to_num((values - self.s["value_mean"]) / self.s["value_std"], nan=0.0)
        x = np.concatenate([scaled, masks], axis=2).astype(np.float32)
        s = ((static - self.s["static_mean"]) / self.s["static_std"]).astype(np.float32)
        if x.shape[2] != k + len(MASK_CHANNELS):
            raise ValueError("Wrong number of input channels.")
        h_last = self._gru_layer(self._gru_layer(x, 0), 1)[:, -1]
        hidden = np.maximum(np.concatenate([h_last, s], axis=1) @ self.w["head.0.weight"].T + self.w["head.0.bias"], 0)
        return hidden @ self.w["head.3.weight"].T + self.w["head.3.bias"]

    def predict(self, values, masks, static):
        raw = self.raw_outputs(values, masks, static)
        m, sd = self.s["kp_mean"], self.s["kp_std"]
        q50 = m + sd * raw[:, 1]
        out = {"kp": m + sd * raw[:, 0], "q10": q50 - sd * _softplus(raw[:, 2]), "q50": q50,
               "q90": q50 + sd * _softplus(raw[:, 3]), "storm_probability": _sigmoid(raw[:, 4])}
        for key in ("kp", "q10", "q50", "q90"):
            out[key] = np.clip(out[key], 0.0, 9.0)
        if raw.shape[1] > len(OUTPUTS):
            z = self.s["aux_mean"] + self.s["aux_std"] * raw[:, len(OUTPUTS):]
            for j, name in enumerate(AUX_TARGETS[:z.shape[1]]):
                value = aux_to_index_scale(name, z[:, j])
                out[name] = np.maximum(value, 0.0) if name in ("hp30_max", "hp60_max", "ae_max") else value
        return out


class GRUEnsemble:
    """Mean of three GRUs (seeds 43, 143, 243): the single-target ensemble for Kp (best forecast of
    Notebook 07) or the multi-task ensemble for the auxiliary indices (Notebook 05b)."""

    def __init__(self, members, card):
        self.members, self.card = members, card
        self.outputs = OUTPUTS + tuple(card.get("auxiliary_targets", ()))

    @classmethod
    def load(cls, model_dir=MODEL_DIR, kind="single_target"):
        model_dir = Path(model_dir)
        weights_name, card_name = ENSEMBLES[kind]
        card = json.loads((model_dir / card_name).read_text(encoding="utf-8"))
        inputs = card["inputs"]
        if (tuple(inputs["channels"]) != CHANNELS or tuple(inputs["static_inputs"]) != STATIC
                or int(inputs["window_minutes"]) != WINDOW):
            raise ValueError("The model card describes different inputs than this module builds.")
        if tuple(card.get("auxiliary_targets", ())) != (AUX_TARGETS if kind == "multi_task" else ()):
            raise ValueError("The model card lists different auxiliary targets than this module decodes.")
        path = model_dir / weights_name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != card["weights_file"]["sha256"]:
            raise ValueError(f"{weights_name} does not match the checksum in the model card.")
        members = []
        with np.load(path, allow_pickle=False) as data:
            for seed in card["members"]:
                weights = {k: data[f"seed{seed}__{k}"] for k in LAYERS}
                scaler = {k: data[f"seed{seed}__scaler.{k}"] for k in SCALER + (AUX_SCALER if kind == "multi_task" else ())}
                members.append(GRUMember(int(seed), weights, scaler))
        return cls(members, card)

    def predict_members(self, values, masks, static, batch=1024):
        """Forecasts of each member: {seed: {output: (n,) array}}."""
        static = np.asarray(static, dtype=np.float32)
        if values.shape[:2] != masks.shape[:2] or len(static) != len(values) or static.shape[1] != len(STATIC):
            raise ValueError("values, masks and static inputs do not describe the same forecasts.")
        result = {}
        for member in self.members:
            parts = [member.predict(values[i:i + batch], masks[i:i + batch], static[i:i + batch])
                     for i in range(0, len(values), batch)]
            result[member.seed] = {k: np.concatenate([p[k] for p in parts]) for k in self.outputs}
        return result

    def predict(self, values, masks, static, batch=1024):
        """Ensemble forecast (mean over members) plus the members themselves."""
        members = self.predict_members(values, masks, static, batch)
        mean = {k: np.mean([members[s][k] for s in members], axis=0) for k in self.outputs}
        return mean, members


class EnsembleRules:
    """Warning rule and 80% interval of the ensemble (fixed in Notebook 07, exported in Notebook 08)."""

    def __init__(self, rules):
        self.rules = rules
        self.field = rules["warning"]["field"]
        self.threshold = float(rules["warning"]["threshold"])
        interval = rules["interval"]
        self.global_margin = interval["kept"].endswith("global")
        self.margin = float(interval["margin_global"])
        self.mondrian_edges = list(interval["mondrian_edges_q50"])
        self.mondrian_margins = np.asarray(list(interval["margins_mondrian"].values()), dtype=np.float64)

    @classmethod
    def load(cls, model_dir=MODEL_DIR):
        return cls(json.loads((Path(model_dir) / "ensemble_rules.json").read_text(encoding="utf-8")))

    def apply(self, forecast):
        """(warning, interval low, interval high) for a dict of arrays with kp, q10, q50, q90, storm_probability."""
        q10, q50, q90 = (np.asarray(forecast[k], dtype=np.float64) for k in ("q10", "q50", "q90"))
        margin = (np.full(len(q50), self.margin) if self.global_margin
                  else self.mondrian_margins[np.digitize(q50, self.mondrian_edges)])
        lo = np.minimum(np.clip(q10 - margin, 0, 9), q50)
        hi = np.maximum(np.clip(q90 + margin, 0, 9), q50)
        return np.asarray(forecast[self.field]) >= self.threshold, lo, hi
