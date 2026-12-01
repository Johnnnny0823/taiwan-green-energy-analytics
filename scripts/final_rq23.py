"""LIMITED_EXPLORATORY RQ2/RQ3; fixed methods in docs/RQ23_METHOD_DEVIATIONS.md.

No original RQ1 outputs, frozen design, or raw data are written.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from final_descriptive import ROOT, OUT, WEB, PERIODS, official_series, csv_write, json_write, clean_json

B = 2000
SEED = 20261201
WEIGHTS = np.linspace(0, 1, 21)
CURVE_METRICS = ["sd_level", "sd_ramp", "p99_abs_dP", "p99_down_dP", "cv", "low_fraction"]


def pearson(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def spearman(x, y):
    return pearson(pd.Series(x).rank().to_numpy(), pd.Series(y).rank().to_numpy())


def climate(s, weekly=False):
    group = s.index.to_period("W").astype(str) if weekly else s.index.month
    return s.groupby([group, s.index.strftime("%H:%M")]).transform("mean").to_numpy()


def setup(frame):
    s, w = frame["太陽能"], frame["風力"]
    cs, cw = climate(s), climate(w)
    month_max = pd.Series(cs, index=frame.index).groupby(frame.index.month).transform("max").to_numpy()
    day = cs > .05 * month_max
    low_s = s.to_numpy() < s.groupby([s.index.month, s.index.strftime("%H:%M")]).transform(lambda a: a.quantile(.1)).to_numpy()
    low_w = w.to_numpy() < w.groupby([w.index.month, w.index.strftime("%H:%M")]).transform(lambda a: a.quantile(.1)).to_numpy()
    return {"s": s.to_numpy() / s.mean(), "w": w.to_numpy() / w.mean(), "as": s.to_numpy() - cs,
            "aw": w.to_numpy() - cw, "raw_s": s.to_numpy(), "raw_w": w.to_numpy(),
            "cs": cs, "cw": cw, "day": day, "low_s": low_s, "low_w": low_w,
            "month_max": month_max, "index": frame.index}


def block_indices(n, rng, mode="day", length=144):
    if mode == "stationary":
        chunks, size = [], 0
        while size < n:
            take = min(int(rng.geometric(1 / length)), n - size)
            start = int(rng.integers(n))
            chunks.append((start + np.arange(take)) % n)
            size += take
        return np.concatenate(chunks)
    n_days = n // 144
    days_per_block = 2 if mode == "two_day" else 1
    starts = rng.integers(0, n_days - days_per_block + 1, size=math.ceil(n_days / days_per_block)) * 144
    return (starts[:, None] + np.arange(days_per_block * 144)[None, :]).ravel()[:n]


def selected_ramps(s, w, index):
    good = np.diff(index) == 1
    return np.diff(s)[good], np.diff(w)[good]


def optimal_weight(ds, dw):
    vs, vw = np.var(ds, ddof=1), np.var(dw, ddof=1)
    cov = np.cov(ds, dw, ddof=1)[0, 1]
    den = vs + vw - 2 * cov
    return float(np.clip((vw - cov) / den, 0, 1)) if den > 0 else .5


def combo_curve(s, w, ds, dw):
    lv = WEIGHTS[:, None] * s + (1 - WEIGHTS[:, None]) * w
    dp = WEIGHTS[:, None] * ds + (1 - WEIGHTS[:, None]) * dw
    mean, sd = lv.mean(axis=1), lv.std(axis=1, ddof=1)
    return np.stack([sd, dp.std(axis=1, ddof=1), np.quantile(np.abs(dp), .99, axis=1),
                     np.quantile(np.maximum(-dp, 0), .99, axis=1), sd / mean, (lv < .1).mean(axis=1)], axis=1)


def sample_metrics(a, idx, curve=False):
    s, w = a["s"][idx], a["w"][idx]
    day = a["day"][idx]
    ds, dw = selected_ramps(s, w, idx)
    weight = optimal_weight(ds, dw)
    combined = weight * ds + (1 - weight) * dw
    baseline = min(np.quantile(np.abs(ds), .99), np.quantile(np.abs(dw), .99))
    ps = a["low_s"][idx][day].mean()
    pw = a["low_w"][idx][day].mean()
    joint = (a["low_s"][idx][day] & a["low_w"][idx][day]).mean()
    std_s, std_w = s.std(ddof=1), w.std(ddof=1)
    metrics = {"pearson_day_anomaly": pearson(a["as"][idx][day], a["aw"][idx][day]),
               "C": 1 - (s + w).std(ddof=1) / (std_s + std_w),
               "R_low": joint / (ps * pw) if ps * pw > 0 else np.nan,
               "w_star": weight, "D": np.quantile(np.abs(combined), .99) - baseline,
               "opt_p99_abs_dP": np.quantile(np.abs(combined), .99),
               "solar_p99_abs_dP": np.quantile(np.abs(ds), .99), "wind_p99_abs_dP": np.quantile(np.abs(dw), .99),
               "n_ramps": len(ds)}
    return metrics, combo_curve(s, w, ds, dw) if curve else None


def interval(values):
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    return {"ci_low": np.quantile(v, .025) if len(v) else None,
            "ci_high": np.quantile(v, .975) if len(v) else None, "n_valid": len(v)}


def acf_rows(a, label):
    rows = []
    for group, mask in [("all", np.ones(len(a["day"]), bool)), ("day", a["day"]), ("night", ~a["day"])]:
        for fuel, x in [("solar", a["as"]), ("wind", a["aw"])]:
            for lag in range(1, 289):
                good = mask[lag:] & mask[:-lag]
                rows.append({"dataset": label, "group": group, "fuel": fuel, "lag": lag,
                             "acf": pearson(x[lag:][good], x[:-lag][good]), "n_pairs": good.sum()})
    return rows


def effective_n(a):
    m = a["day"]
    good = m[1:] & m[:-1]
    rs = pearson(a["as"][1:][good], a["as"][:-1][good])
    rw = pearson(a["aw"][1:][good], a["aw"][:-1][good])
    n = int(m.sum())
    ne = float(np.clip(n * (1 - rs * rw) / (1 + rs * rw), 4, n))
    r = pearson(a["as"][m], a["aw"][m])
    z = np.arctanh(np.clip(r, -.999999, .999999))
    delta = 1.96 / math.sqrt(ne - 3)
    return {"n": n, "n_eff_approx": ne, "solar_lag1": rs, "wind_lag1": rw,
            "fisher_ci_low": np.tanh(z - delta), "fisher_ci_high": np.tanh(z + delta)}


def point_sensitivities(frame, label):
    rows, weight_rows = [], []
    a = setup(frame)
    for name, mask in [("all", np.ones(len(frame), bool)), ("day", a["day"]), ("night", ~a["day"])]:
        for kind, x, y in [("raw", a["raw_s"], a["raw_w"]), ("monthly_anomaly", a["as"], a["aw"])]:
            rows.append({"dataset": label, "variant": name, "quantity": kind, "n": mask.sum(),
                         "pearson": pearson(x[mask], y[mask]), "spearman": spearman(x[mask], y[mask])})
    for threshold in (.01, .05, .1):
        mask = a["cs"] > threshold * a["month_max"]
        rows.append({"dataset": label, "variant": f"day_threshold_{threshold}", "quantity": "monthly_anomaly",
                     "n": mask.sum(), "pearson": pearson(a["as"][mask], a["aw"][mask]), "spearman": spearman(a["as"][mask], a["aw"][mask])})
    xs, xw = climate(frame["太陽能"], True), climate(frame["風力"], True)
    rows.append({"dataset": label, "variant": "weekly_climate_day", "quantity": "weekly_anomaly", "n": a["day"].sum(),
                 "pearson": pearson((a["raw_s"] - xs)[a["day"]], (a["raw_w"] - xw)[a["day"]]),
                 "spearman": spearman((a["raw_s"] - xs)[a["day"]], (a["raw_w"] - xw)[a["day"]])})
    cases = {"mean_full": (frame, np.ones(len(frame), bool), "mean"), "mean_day": (frame, a["day"], "mean"),
             "p95_full": (frame, np.ones(len(frame), bool), "p95"), "climate_day": (frame, a["day"], "climate")}
    for tag, (f, mask, norm) in cases.items():
        s, w = f["太陽能"].to_numpy(), f["風力"].to_numpy()
        if norm == "mean": s, w = s / s.mean(), w / w.mean()
        elif norm == "p95": s, w = s / np.quantile(s, .95), w / np.quantile(w, .95)
        else:
            cs, cw = a["cs"], a["cw"]
            mask = mask & (cw > .05 * np.max(cw))
            s, w = np.divide(s, cs, out=np.zeros_like(s), where=cs != 0), np.divide(w, cw, out=np.zeros_like(w), where=cw != 0)
        ids = np.flatnonzero(mask)
        ds, dw = selected_ramps(s[ids], w[ids], ids)
        opt = optimal_weight(ds, dw)
        for weight in [0, .5, 1, opt]:
            d = weight * ds + (1 - weight) * dw
            weight_rows.append({"dataset": label, "variant": tag, "w": weight, "w_star": opt,
                                "sd_ramp": d.std(ddof=1), "p99_abs_dP": np.quantile(np.abs(d), .99),
                                "p99_down_dP": np.quantile(np.maximum(-d, 0), .99), "n_ramps": len(d)})
    for tag, f in [("hourly", frame.resample("1h").mean()),
                   ("exclude_first_day", frame[frame.index.normalize() != frame.index.normalize()[0]]),
                   ("exclude_duplicate_day", frame[frame.index.normalize() != pd.Timestamp("2026-01-01" if label == "winter" else "2026-04-01")])]:
        # Explicit exact-gap filter prevents bridging an excluded calendar day.
        sa = setup(f)
        rows.append({"dataset": label, "variant": tag, "quantity": "monthly_anomaly", "n": sa["day"].sum(),
                     "pearson": pearson(sa["as"][sa["day"]], sa["aw"][sa["day"]]),
                     "spearman": spearman(sa["as"][sa["day"]], sa["aw"][sa["day"]])})
        step = pd.Timedelta("1h" if tag == "hourly" else "10min")
        mask = f.index.to_series().diff().eq(step).to_numpy()[1:]
        ds, dw = np.diff(sa["s"])[mask], np.diff(sa["w"])[mask]
        opt = optimal_weight(ds, dw)
        for weight in [0, .5, 1, opt]:
            d = weight * ds + (1 - weight) * dw
            weight_rows.append({"dataset": label, "variant": tag, "w": weight, "w_star": opt,
                                "sd_ramp": d.std(ddof=1), "p99_abs_dP": np.quantile(np.abs(d), .99),
                                "p99_down_dP": np.quantile(np.maximum(-d, 0), .99), "n_ramps": len(d)})
    return rows, weight_rows


def holdout(frame):
    days = frame.index.normalize().unique()
    cut = int(len(days) * 2 / 3)
    train, test = frame[frame.index.normalize().isin(days[:cut])], frame[frame.index.normalize().isin(days[cut:])]
    s_mean, w_mean = train["太陽能"].mean(), train["風力"].mean()
    weight = optimal_weight(np.diff(train["太陽能"] / s_mean), np.diff(train["風力"] / w_mean))
    ds, dw = np.diff(test["太陽能"] / s_mean), np.diff(test["風力"] / w_mean)
    opt = weight * ds + (1 - weight) * dw
    return {"train_days": cut, "test_days": len(days) - cut, "train_end": str(train.index.max()),
            "test_start": str(test.index.min()), "train_w_star": weight, "test_opt_p99": np.quantile(np.abs(opt), .99),
            "test_solar_p99": np.quantile(np.abs(ds), .99), "test_wind_p99": np.quantile(np.abs(dw), .99),
            "test_D": np.quantile(np.abs(opt), .99) - min(np.quantile(np.abs(ds), .99), np.quantile(np.abs(dw), .99)),
            "normalization": "fixed training-period means; no test optimization"}


def common_units():
    all_sets, active_sets = {}, {}
    for label, folder in PERIODS.items():
        df = pd.read_csv(ROOT / "data/research" / folder / "completeness_by_unit.csv")
        df = df[df.FUEL_TYPE.isin(["太陽能", "風力"])]
        all_sets[label] = set(map(tuple, df[["FUEL_TYPE", "UNIT_NAME"]].to_numpy()))
        active_sets[label] = set(map(tuple, df[(df.min_mw != 0) | (df.max_mw != 0)][["FUEL_TYPE", "UNIT_NAME"]].to_numpy()))
    identical = all_sets["winter"] == all_sets["spring_q2"] and active_sets["winter"] == active_sets["spring_q2"]
    if not identical:
        raise ValueError("Common-unit aggregate must be recomputed: effective unit sets differ")
    return {"all_solar_wind_pairs_each": len(all_sets["winter"]), "active_common_pairs": len(active_sets["winter"]),
            "sets_identical": identical, "common_active_subset_max_sum_difference_mw": 0,
            "explanation": "Excluded units have min=max=0 in both periods; removing them leaves each timestamp sum exactly unchanged"}


def main():
    frozen = json.loads((ROOT / "reports/final_review/RQ23_partA_sha256.json").read_text(encoding="utf8"))
    actual = hashlib.sha256((ROOT / frozen["path"]).read_bytes().split(b"## B.")[0]).hexdigest().upper()
    if actual != frozen["sha256"]:
        raise ValueError("RQ23 operationalisation changed")
    series = official_series()
    series["june"] = series["spring_q2"].loc["2026-06"]
    all_results, curve_rows, acfs, sensitivities, weights, bootstrap_rows = {}, [], [], [], [], []
    for number, (label, frame) in enumerate(series.items()):
        print(label, "diagnostics + bootstrap", flush=True)
        a = setup(frame)
        point, point_curve = sample_metrics(a, np.arange(len(frame)), True)
        acfs.extend(acf_rows(a, label))
        sens, w_sens = point_sensitivities(frame, label)
        sensitivities.extend(sens); weights.extend(w_sens)
        rng = np.random.default_rng(SEED + number)
        samples, curves = [], []
        # Main day bootstrap: compute all registered curve quantities and intervals.
        for rep in range(B):
            idx = block_indices(len(frame), rng)
            sample, curve = sample_metrics(a, idx, True)
            samples.append(sample); curves.append(curve)
            if (rep + 1) % 500 == 0: print(label, "day bootstrap", rep + 1, flush=True)
        main_samples = pd.DataFrame(samples)
        ci = {k: interval(main_samples[k]) for k in point if k != "n_ramps"}
        curve_array = np.asarray(curves)
        for j, w in enumerate(WEIGHTS):
            curve_rows.append({"dataset": label, "w": w, **{name: point_curve[j, k] for k, name in enumerate(CURVE_METRICS)},
                               **{f"{name}_ci_low": np.quantile(curve_array[:, j, k], .025) for k, name in enumerate(CURVE_METRICS)},
                               **{f"{name}_ci_high": np.quantile(curve_array[:, j, k], .975) for k, name in enumerate(CURVE_METRICS)}})
        for rep, sample in enumerate(samples):
            bootstrap_rows.append({"dataset": label, "method": "day", "rep": rep, **sample})
        sensitivity_ci = []
        for mode, length in [("two_day", 288), ("stationary", 72), ("stationary", 144), ("stationary", 288)]:
            values = []
            for rep in range(B):
                sample, _ = sample_metrics(a, block_indices(len(frame), rng, mode, length), False)
                values.append(sample)
                bootstrap_rows.append({"dataset": label, "method": f"{mode}_{length}", "rep": rep, **sample})
            values = pd.DataFrame(values)
            sensitivity_ci.append({"method": mode, "mean_block_length": length, "B": B,
                                   **{k: interval(values[k]) for k in ("pearson_day_anomaly", "C", "R_low", "w_star", "D")}})
            print(label, mode, length, "done", flush=True)
        cloud = []
        for day, g in frame.groupby(frame.index.normalize()):
            for hour, hh in g.groupby(g.index.hour):
                ix = frame.index.get_indexer(hh.index)
                cloud.append({"date": str(day.date()), "hour": hour, "s_anomaly": a["as"][ix].mean(),
                              "w_anomaly": a["aw"][ix].mean(), "day": bool(a["day"][ix].any())})
        monthly_peaks = frame["太陽能"].groupby([frame.index.month, frame.index.strftime("%H:%M")]).mean().groupby(level=0).idxmax()
        peaks = {str(m): t for m, (_, t) in monthly_peaks.items()}
        all_results[label] = {"label": "LIMITED_EXPLORATORY", "n_days": frame.index.normalize().nunique(),
                              "start": str(frame.index.min()), "end": str(frame.index.max()), "seed": SEED + number, "B": B,
                              "point": point, "ci": ci, "effective_sample": effective_n(a), "block_sensitivity_ci": sensitivity_ci,
                              "monthly_solar_peaks": peaks, "timezone_gate_passed": all("11:30" <= t <= "12:30" for t in peaks.values()),
                              "holdout": holdout(frame), "scatter_hourly_anomalies": cloud,
                              "H2b_direction": "negative_CI" if ci["pearson_day_anomaly"]["ci_high"] < 0 else "positive_CI" if ci["pearson_day_anomaly"]["ci_low"] > 0 else "CI_crosses_zero",
                              "H3b_direction": "negative_D_CI" if ci["D"]["ci_high"] < 0 else "CI_does_not_show_lower_than_both"}
    csv_write(pd.DataFrame(acfs), "rq23_acf.csv")
    csv_write(pd.DataFrame(curve_rows), "rq3_weight_curves_LIMITED_EXPLORATORY.csv")
    csv_write(pd.DataFrame(sensitivities), "rq2_sensitivity_LIMITED_EXPLORATORY.csv")
    csv_write(pd.DataFrame(weights), "rq3_sensitivity_LIMITED_EXPLORATORY.csv")
    csv_write(pd.DataFrame(bootstrap_rows), "rq23_bootstrap_replicates_LIMITED_EXPLORATORY.csv")
    common = common_units()
    json_write(OUT / "rq23_results_LIMITED_EXPLORATORY.json", {"results": all_results, "common_units": common,
                "method": "Conditionally fixed climate; no bootstrap seams used for ramps; percentile intervals, no p-values or Holm claim",
                "scope_limit": "Not a completed frozen full-summer confirmatory study"})
    json_write(WEB / "rq23.json", {"results": all_results, "common_units": common, "curves": curve_rows,
                                   "correlation_sensitivities": sensitivities, "weight_sensitivities": weights,
                                   "acf": acfs})
    print(json.dumps(clean_json({k: {"point": v["point"], "ci": v["ci"], "holdout": v["holdout"]} for k, v in all_results.items()}), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
