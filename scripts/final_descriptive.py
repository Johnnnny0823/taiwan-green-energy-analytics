"""Offline descriptive study and canonical website data. Existing datasets are read-only."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/final_analysis"
WEB = ROOT / "web/data"
PERIODS = {"winter": "unit_net_p_v1.1.0", "spring_q2": "unit_net_p_2026-04_06_v1.1.0"}
SEASONS = {12: "冬", 1: "冬", 2: "冬", 3: "春", 4: "春", 5: "春", 6: "夏", 7: "夏", 8: "夏", 9: "秋", 10: "秋", 11: "秋"}
FUELS = ["太陽能", "風力", "水力", "抽蓄發電", "燃氣", "燃煤", "核能", "汽電共生", "燃油", "輕油"]
JULY = ["燃氣", "民營燃氣", "燃煤", "民營燃煤", "汽電共生", "燃油", "太陽能", "風力", "水力", "儲能", "其他再生", "儲能負載"]


def clean_json(x):
    if isinstance(x, dict):
        return {str(k): clean_json(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [clean_json(v) for v in x]
    if isinstance(x, (pd.Timestamp, np.datetime64)):
        return str(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return round(float(x), 9) if np.isfinite(x) else None
    return x


def json_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(clean_json(data), ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")


def csv_write(data, name):
    OUT.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUT / name, index=False, lineterminator="\n", float_format="%.9g")


def corr(x, y, method="pearson"):
    return float(pd.Series(x).corr(pd.Series(y), method=method))


def daily_source(path, version):
    raw = pd.read_csv(path)
    dates = pd.to_datetime(raw["日期"].astype(str), format="%Y%m%d")
    if dates.duplicated().any() or dates.isna().any() or not dates.is_monotonic_increasing:
        raise ValueError("Daily source must have a unique ordered date key")
    d = pd.DataFrame({"date": dates.dt.strftime("%Y-%m-%d"), "month": dates.dt.strftime("%Y-%m"),
                      "season": dates.dt.month.map(SEASONS), "version": version})
    for col, name in [("淨尖峰供電能力(萬瓩)", "capability_mw"), ("尖峰負載(萬瓩)", "peak_load_mw"),
                      ("備轉容量(萬瓩)", "reserve_mw"), ("備轉容量率(%)", "reserve_pct")]:
        if col not in raw:
            raise ValueError(f"Unreviewed daily source units: {col}")
        d[name] = pd.to_numeric(raw[col], errors="raise") * (1 if name == "reserve_pct" else 10)
    if d[["peak_load_mw", "reserve_pct"]].isna().any().any():
        raise ValueError("Missing core daily values")
    # Explicitly inferred grouping, not an official fuel crosswalk.
    units = list(raw.columns[7:])
    groups = {"核能": units[:6], "燃煤": units[6:30], "汽電共生": units[30:31], "燃氣": units[31:43],
              "燃油": units[43:44], "其他火力": units[44:46], "水力含抽蓄": units[46:62],
              "風力": units[62:63], "太陽能": units[63:64]}
    assert len(units) == 64 and set(sum(groups.values(), [])) == set(units)
    assert groups["風力"] == ["風力發電(萬瓩)"] and groups["太陽能"] == ["太陽能發電(萬瓩)"]
    for fuel, cols in groups.items():
        d[f"{fuel}_mw"] = raw[cols].sum(axis=1, min_count=len(cols)) * 10
    d["renewable_peak_share_pct"] = (d["太陽能_mw"] + d["風力_mw"]) / d.peak_load_mw * 100
    capacity_error = (d.capability_mw - d.peak_load_mw - d.reserve_mw).abs().max()
    rate_error = ((d.capability_mw - d.peak_load_mw) / d.peak_load_mw * 100 - d.reserve_pct).abs().max()
    d["reserve_pct_reported"] = d.reserve_pct
    d["reserve_pct_calculated"] = d.reserve_mw / d.peak_load_mw * 100
    d["reserve_rate_identity_error_pp"] = (d.reserve_pct_reported - d.reserve_pct_calculated).abs()
    d["reserve_rate_valid"] = d.reserve_rate_identity_error_pp <= .05
    # Preserve supplied values; do not infer decimal repair. Primary rates exclude inconsistent cells.
    d["reserve_pct"] = d.reserve_pct.where(d.reserve_rate_valid)
    return d, {"version": version, "records": len(d), "start": d.date.min(), "end": d.date.max(),
               "capacity_identity_max_error_mw": capacity_error, "rate_identity_max_error_pp": rate_error,
               "rate_valid_n": int(d.reserve_rate_valid.sum()), "rate_invalid_n": int((~d.reserve_rate_valid).sum()),
               "rate_validation_tolerance_pp": .05,
               "invalid_rate_rows": d.loc[~d.reserve_rate_valid, ["date", "reserve_pct_reported", "reserve_pct_calculated", "reserve_rate_identity_error_pp"]].to_dict("records"),
               "unit_conversion": "source 萬瓩 multiplied by 10 to MW", "fuel_grouping": groups,
               "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest().upper()}


def daily_analysis():
    current, qc = daily_source(ROOT / "data/inputs/daily_current.csv", "20261201")
    old, old_qc = daily_source(ROOT / "data/inputs/daily_historical.csv", "recovered516")
    csv_write(current, "daily_supply.csv")
    csv_write(old, "daily_supply_historical516.csv")
    summary_tables = {}
    for key in ("month", "season"):
        rows = []
        for label, g in current.groupby(key, sort=True):
            rows.append({key: label, "n_days": len(g), "peak_mean_mw": g.peak_load_mw.mean(),
                         "peak_max_mw": g.peak_load_mw.max(), "reserve_min_pct": g.reserve_pct.min(),
                         "reserve_mean_pct": g.reserve_pct.mean(), "reserve_median_pct": g.reserve_pct.median(),
                         "n_valid_reserve_rates": int(g.reserve_rate_valid.sum()),
                         "reserve_p05_pct": g.reserve_pct.quantile(.05), "reserve_p25_pct": g.reserve_pct.quantile(.25),
                         "reserve_p75_pct": g.reserve_pct.quantile(.75), "reserve_p95_pct": g.reserve_pct.quantile(.95),
                         "solar_peak_share_mean_pct": (g["太陽能_mw"] / g.peak_load_mw * 100).mean(),
                         "wind_peak_share_mean_pct": (g["風力_mw"] / g.peak_load_mw * 100).mean(),
                         **{f"days_below_{t}pct": int((g.reserve_pct < t).sum()) for t in (6, 10, 15)}})
        table = pd.DataFrame(rows)
        csv_write(table, f"daily_{key}_summary.csv")
        summary_tables[key] = table.to_dict("records")
    thresholds = [{"threshold_pct": t, "operator": "<", "n_days": int((current.reserve_pct < t).sum()),
                   "n_valid": int(current.reserve_pct.notna().sum()),
                   "fraction_pct": (current.reserve_pct.dropna() < t).mean() * 100,
                   "calculated_all_days_n": int((current.reserve_pct_calculated < t).sum()),
                   "calculated_all_days_fraction_pct": (current.reserve_pct_calculated < t).mean() * 100,
                   "label": "研究自訂描述門檻，非官方燈號；主要分母為有效原載比率日數"} for t in (6, 10, 15)]
    csv_write(pd.DataFrame(thresholds), "reserve_thresholds.csv")
    high = current.loc[current.peak_load_mw.idxmax()].to_dict()
    low = current.loc[current.reserve_pct.idxmin()].to_dict()
    relations = []
    for name, d in [("all", current)] + [(f"within_{s}", g) for s, g in current.groupby("season")]:
        for x in ("peak_load_mw", "renewable_peak_share_pct"):
            for treatment, rate in [("valid_reported", "reserve_pct"), ("calculated_sensitivity", "reserve_pct_calculated")]:
                pair = d[[x, rate]].dropna()
                relations.append({"scope": name, "treatment": treatment, "x": x, "y": rate, "n": len(pair),
                                  "pearson": corr(pair[x], pair[rate]), "spearman": corr(pair[x].rank(), pair[rate].rank()),
                                  "interpretation": "描述性關聯，無因果或獨立樣本顯著性推論"})
    csv_write(pd.DataFrame(relations), "daily_associations.csv")
    csv_write(current.loc[~current.reserve_rate_valid], "daily_rate_inconsistencies.csv")
    result = {"current_qc": qc, "historical_qc": old_qc, "highest_peak_day": high, "lowest_reserve_day": low,
              "thresholds": thresholds, "groups": summary_tables, "associations": relations,
              "limits": "每日尖峰快照，無尖峰發生時刻；非全日電量、非即時供電保證"}
    json_write(OUT / "daily_summary.json", result)
    json_write(WEB / "daily.json", {"meta": {"source": "Dataset 19995 / 台灣電力股份有限公司", "unit": "MW / %",
                "scope": "系統每日尖峰快照", "start": current.date.min(), "end": current.date.max(),
                "limitation": "主要備轉比率排除 6 個不一致值；原載值與公式重算值分欄保留"},
                "versions": {"20261201": current.to_dict("records"), "recovered516": old.to_dict("records")}, "summary": result})
    return current, result


def official_series():
    datasets = {}
    for name, folder in PERIODS.items():
        d = pd.read_csv(ROOT / "data/research" / folder / "by_fuel_10min.csv", parse_dates=["datetime"])
        if not d.is_complete.all() or d.datetime.duplicated().any() or not d.datetime.diff().iloc[1:].eq(pd.Timedelta("10min")).all():
            raise ValueError("Official analysis requires a complete 10-minute grid")
        d = d.rename(columns={f"{f}_net_mw": f for f in FUELS}).set_index("datetime")[FUELS + ["total_covered_units_net_mw"]]
        datasets[name] = d
    return datasets


def july_series():
    """Portable input starts after original archive selection/unit conversion; raw audit not repeated."""
    data = pd.read_csv(ROOT / "data/inputs/july_selected_derived_MW.csv", parse_dates=["datetime"],
                       dtype={name: float for name in JULY + ["total_covered_units_net_mw"]})
    inventory = pd.read_csv(ROOT / "reports/final_analysis/july_day_inventory.csv", dtype={"capture": str}, keep_default_na=False).to_dict("records")
    frames = []
    for label in ("july_full", "july_near"):
        frames.append(data[data.dataset == label].drop(columns="dataset").set_index("datetime").sort_index().astype(float))
    return frames[0], frames[1], inventory


def intraday_analysis(datasets):
    profiles, peaks, relay, daily_fuels = [], [], [], []
    for label, d in datasets.items():
        fuels = [c for c in d if c != "total_covered_units_net_mw"]
        for day, g in d.groupby(d.index.normalize()):
            solar = g["太陽能"]
            peak = solar.idxmax()
            peaks.append({"dataset": label, "date": str(day.date()), "n_samples": len(g),
                          "solar_peak_mw": solar.max(), "solar_peak_time": peak.strftime("%H:%M"),
                          "first_solar_above_5pct": g.index[solar > .05 * solar.max()][0].strftime("%H:%M") if solar.max() > 0 else None})
            start = g[g.index.strftime("%H:%M") == "16:00"]
            end = g[g.index.strftime("%H:%M") == "19:00"]
            if len(start) and len(end):
                for fuel in fuels:
                    relay.append({"dataset": label, "date": str(day.date()), "fuel": fuel,
                                  "from_time": "16:00", "to_time": "19:00", "from_mw": start[fuel].iloc[0],
                                  "to_mw": end[fuel].iloc[0], "change_mw": end[fuel].iloc[0] - start[fuel].iloc[0]})
            for fuel in fuels:
                daily_fuels.append({"dataset": label, "date": str(day.date()), "month": day.strftime("%Y-%m"),
                                    "season": SEASONS[day.month], "fuel": fuel, "sample_mean_mw": g[fuel].mean(),
                                    "sample_max_mw": g[fuel].max(), "n_samples": len(g)})
        for month, month_df in [("all", d)] + [(m, g) for m, g in d.groupby(d.index.strftime("%Y-%m"))]:
            for time, g in month_df.groupby(month_df.index.strftime("%H:%M")):
                for fuel in fuels:
                    x = g[fuel]
                    profiles.append({"dataset": label, "month": month, "time": time, "fuel": fuel, "n": len(x),
                                     "mean_mw": x.mean(), "median_mw": x.median(), "p05_mw": x.quantile(.05),
                                     "p25_mw": x.quantile(.25), "p75_mw": x.quantile(.75), "p95_mw": x.quantile(.95)})
        # Ramps keep real interval and same-day attribution; never join discontinuous observed days.
        dt = d.index.to_series().diff().eq(pd.Timedelta("10min"))
        ramps = d.diff().where(dt, axis=0)
        packed = {"meta": {"source": "37331 / 台灣電力股份有限公司" if label in PERIODS else "Internet Archive / loadfueltype 代理",
                            "scope": "台電自有 153 機組" if label in PERIODS else "系統能源別，含購電（欄義與萬瓩轉 MW 為推定）",
                            "unit": "MW，瞬時樣本", "start": str(d.index.min()), "end": str(d.index.max()),
                            "n_days": d.index.normalize().nunique(), "n_samples": len(d),
                            "limitation": "時區未確認；不是全臺需求" if label in PERIODS else "非完整七月；不是 8931 原始快照；近完整日缺 23:50 不補值"},
                  "columns": ["datetime"] + list(d.columns),
                  "rows": [[t.strftime("%Y-%m-%dT%H:%M:%S"), *row] for t, row in zip(d.index, d.to_numpy())],
                  "ramp_columns": list(d.columns), "ramps": ramps.to_numpy()}
        json_write(WEB / f"intraday_{label}.json", packed)
    for name, rows in [("intraday_profiles.csv", profiles), ("solar_daily_peaks.csv", peaks),
                       ("evening_relay.csv", relay), ("daily_fuel_samples.csv", daily_fuels)]:
        csv_write(pd.DataFrame(rows), name)
    july_case = full.loc["2026-07-13"]
    assert july_case["太陽能"].max() == 8869 and july_case["太陽能"].idxmax().strftime("%H:%M") == "11:30"
    summary = {"july_inventory": july_qc, "july_complete_days": full.index.normalize().nunique(),
               "july_near_days": near.index.normalize().nunique(), "july_case_0713_noon_mw": july_case.loc["2026-07-13 12:00", "太陽能"],
               "july_case_0713_peak_mw": july_case["太陽能"].max(), "july_case_0713_peak_time": "11:30",
               "profiles": profiles, "peaks": peaks, "relay": relay, "daily_fuels": daily_fuels}
    json_write(WEB / "profiles.json", summary)
    json_write(OUT / "intraday_summary.json", {k: v for k, v in summary.items() if k not in ("profiles", "relay", "daily_fuels")})
    return summary


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    daily, daily_summary = daily_analysis()
    series = official_series()
    intraday = intraday_analysis(series)
    db_path = Path(os.environ.get("ENERGY_ARTIFACT_DIR", "artifacts")) / "energy-analysis.sqlite"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as db:
        daily.to_sql("daily_supply", db, if_exists="replace", index=False)
        pd.read_csv(OUT / "intraday_profiles.csv").to_sql("intraday_profiles", db, if_exists="replace", index=False)
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS daily_key ON daily_supply(date)")
    rq1 = pd.read_csv(ROOT / "reports/rq1/main_results_long.csv")
    exp = pd.read_csv(ROOT / "reports/rq1/exploratory/E3_dup_timing_summary_SIMULATED.csv")
    json_write(WEB / "rq1.json", {"main": rq1.to_dict("records"), "E3": exp.to_dict("records"),
                                  "E1": pd.read_csv(ROOT / "reports/rq1/exploratory/E1_robust_stats_EXPLORATORY.csv").to_dict("records"),
                                  "E2": pd.read_csv(ROOT / "reports/rq1/exploratory/E2_dup_share_summary_SIMULATED.csv").to_dict("records")})
    catalog = {"title": "今天的電，誰在值班？", "daily_start": daily.date.min(), "daily_end": daily.date.max(),
               "daily_records": len(daily), "highest_peak_day": daily_summary["highest_peak_day"],
               "lowest_reserve_day": daily_summary["lowest_reserve_day"], "official_10min_records": sum(len(s) * 153 for s in series.values()),
               "july_complete_days": intraday["july_complete_days"], "july_near_days": intraday["july_near_days"],
               "solar_representative_peak_time": pd.DataFrame(intraday["peaks"]).query("dataset == 'july_full'").solar_peak_time.mode().tolist(),
               "duplicate_records_each_file": 22032, "limits": ["歷史研究，非即時供電狀態", "資料口徑分開", "完整七八月主分析尚缺資料"]}
    json_write(WEB / "catalog.json", catalog)
    print(json.dumps(clean_json({k: v for k, v in catalog.items() if k != "limits"}), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
