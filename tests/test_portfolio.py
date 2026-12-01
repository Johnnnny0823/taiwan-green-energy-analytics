"""Portable quality checks against bundled legal inputs and derived outputs."""
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
import final_rq23 as R
def test_public_manifest():
    rows=list(csv.DictReader((ROOT/"PUBLIC_SHA256.csv").open(encoding="utf8")))
    assert len(rows)>40
    for r in rows:assert hashlib.sha256((ROOT/r["path"]).read_bytes()).hexdigest()==r["sha256"],r["path"]
def test_daily_conversion_and_quarantine():
    raw=pd.read_csv(ROOT/"data/inputs/daily_current.csv");d=pd.read_csv(ROOT/"reports/final_analysis/daily_supply.csv")
    assert len(d)==669 and d.reserve_pct.notna().sum()==663
    np.testing.assert_allclose(d.peak_load_mw,raw["尖峰負載(萬瓩)"]*10)
    np.testing.assert_allclose(d.reserve_pct_reported,raw["備轉容量率(%)"])
    assert d.loc[~d.reserve_rate_valid,"reserve_pct"].isna().all()
def test_real_peak_and_grid():
    assert not (ROOT/"web/data/intraday_july_full.json").exists()
    assert not (ROOT/"web/data/intraday_july_near.json").exists()
    assert not (ROOT/"data/inputs/july_selected_derived_MW.csv").exists()
    w=json.loads((ROOT/"web/data/intraday_winter.json").read_text(encoding="utf8"))
    s=json.loads((ROOT/"web/data/intraday_spring_q2.json").read_text(encoding="utf8"))
    assert len(w["rows"])==90*144 and len(s["rows"])==91*144
    df=pd.DataFrame(s["rows"],columns=s["columns"]);g=df[df.datetime.str.startswith("2026-06-30")]
    assert g["太陽能"].max()==pytest.approx(173.83) and g.loc[g["太陽能"].idxmax(),"datetime"].endswith("11:30:00")
def test_ramps_do_not_cross_bootstrap_seam():
    ids=np.array([3,4,5,0,1,2]);x=np.arange(6.)
    ds,dw=R.selected_ramps(x[ids],2*x[ids],ids)
    np.testing.assert_array_equal(ds,[1,1,1,1]);np.testing.assert_array_equal(dw,[2,2,2,2])
def test_bootstrap_ci_from_replicates():
    d=pd.read_csv(ROOT/"reports/final_analysis/rq23_bootstrap_replicates_LIMITED_EXPLORATORY.csv")
    results=json.loads((ROOT/"reports/final_analysis/rq23_results_LIMITED_EXPLORATORY.json").read_text(encoding="utf8"))["results"]
    for name,r in results.items():
        s=d[(d.dataset==name)&(d.method=="day")];assert len(s)==2000
        assert r["label"]=="LIMITED_EXPLORATORY"
        for key,v in r["ci"].items():
            assert v["ci_low"]==pytest.approx(s[key].quantile(.025),abs=1e-8)
            assert v["ci_high"]==pytest.approx(s[key].quantile(.975),abs=1e-8)
def test_weight_variance_endpoints():
    d=pd.read_csv(ROOT/"reports/final_analysis/rq3_weight_curves_LIMITED_EXPLORATORY.csv")
    for label in d.dataset.unique():
        f=R.official_series()["spring_q2" if label=="june" else label]
        if label=="june":f=f.loc["2026-06"]
        g=d[d.dataset==label];assert len(g)==21
        assert g[g.w==0].sd_ramp.iloc[0]==pytest.approx(np.diff(f["風力"]/f["風力"].mean()).std(ddof=1))
        assert g[g.w==1].sd_ramp.iloc[0]==pytest.approx(np.diff(f["太陽能"]/f["太陽能"].mean()).std(ddof=1))
def test_required_site_payloads_are_strict_json():
    for p in (ROOT/"web/data").glob("*.json"):
        json.loads(p.read_text(encoding="utf8"),parse_constant=lambda c:(_ for _ in ()).throw(ValueError(c)))
