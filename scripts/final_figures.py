"""Publication figures from canonical final analysis outputs, with source/scope captions."""
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", ".cache/matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports/final_analysis"
OUT = DATA / "figures"


def save(fig, filename, caption):
    fig.text(.02, .012, caption, fontsize=8, color="#526660")
    fig.tight_layout(rect=(0, .055, 1, 1))
    fig.savefig(OUT / filename, dpi=160, metadata={"Software": None})
    plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": ["Microsoft JhengHei", "sans-serif"], "axes.unicode_minus": False,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.labelsize": 10,
                         "figure.facecolor": "white", "axes.facecolor": "white"})
    daily = pd.read_csv(DATA / "daily_supply.csv", parse_dates=["date"])
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 6), sharex=True)
    axes[0].plot(daily.date, daily.peak_load_mw, color="#296cb3", lw=1)
    axes[0].set_ylabel("每日尖峰負載（MW）")
    axes[1].plot(daily.date, daily.reserve_pct, color="#17664b", lw=1)
    axes[1].set_ylabel("有效原載備轉容量率（%）")
    axes[1].axhline(10, color="#b37607", ls="--", lw=.9, label="研究自訂 10% 門檻")
    axes[1].legend(frameon=False, fontsize=9)
    for a in axes: a.grid(axis="y", alpha=.18)
    fig.suptitle("每日尖峰需求與歷史供電餘裕，2025-01～2026-10", fontsize=14)
    save(fig, "daily_load_reserve.png", "來源：台電 19995，2026-12-01 版。669 日負載／663 日有效比率；6 個不一致比率留白。非未來供電保證。")
    seasonal = pd.read_csv(DATA / "daily_season_summary.csv").set_index("season").reindex(["冬", "春", "夏", "秋"])
    fig, ax = plt.subplots(figsize=(8, 4.2));x = np.arange(4)
    ax.bar(x-.17, seasonal.solar_peak_share_mean_pct, width=.34, label="太陽能", color="#b37607")
    ax.bar(x+.17, seasonal.wind_peak_share_mean_pct, width=.34, label="風力", color="#296cb3")
    ax.set_xticks(x, seasonal.index);ax.set_ylabel("平均每日尖峰時占比（%）");ax.legend(frameon=False)
    ax.set_title("相同每日產品的季節能源特性")
    save(fig, "seasonal_peak_shares.png", "來源：台電 19995，2025-01～2026-10。每日出力／尖峰負載後取平均；各季樣本日數不同，非全天發電占比。")
    july = json.loads((ROOT / "web/data/intraday_july_full.json").read_text(encoding="utf8"))
    j = pd.DataFrame(july["rows"], columns=july["columns"]).set_index("datetime")
    j.index = pd.to_datetime(j.index)
    fuels = ["燃煤", "民營燃煤", "燃氣", "民營燃氣", "汽電共生", "燃油", "水力", "風力", "太陽能", "儲能", "其他再生"]
    palette = ["#494e5a", "#8a8e9b", "#71887b", "#a0b9a8", "#b19983", "#8b6552", "#178e9b", "#296cb3", "#b37607", "#7057a0", "#71934e"]
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 6.5))
    for ax, day in zip(axes, ["2026-07-13", "2026-07-14"]):
        g = j.loc[day]
        ax.stackplot(np.arange(len(g))/6, *[g[f].to_numpy(float) for f in fuels], labels=fuels, colors=palette)
        peak = g["太陽能"].idxmax()
        ax.set_title(f"{day}：光電峰值 {g['太陽能'].max():,.0f} MW，{peak:%H:%M}", fontsize=11)
        ax.set_xlim(0, 24);ax.set_xticks([0, 4, 8, 12, 16, 20, 24]);ax.set_ylabel("出力（MW）")
    handles, names = axes[0].get_legend_handles_labels();fig.legend(handles, names, loc="lower center", bbox_to_anchor=(.5, .055), ncol=6, frameon=False, fontsize=8)
    axes[1].set_xlabel("原檔標示小時")
    fig.subplots_adjust(bottom=.18,hspace=.38)
    # Keep space for a shared legend rather than covering data.
    fig.text(.02,.012,"來源：Internet Archive / 台電 loadfueltype 代理；欄義及萬瓩×10 為推定，含購電。儲能負載不計供給；非 8931 原始快照。",fontsize=8)
    fig.savefig(OUT / "july_relay_cases.png",dpi=160,metadata={"Software":None});plt.close(fig)
    rq = json.loads((DATA / "rq23_results_LIMITED_EXPLORATORY.json").read_text(encoding="utf8"))["results"]
    fig, ax = plt.subplots(figsize=(8.5,4.3));names = ["winter","spring_q2","june"]
    for i, label in enumerate(names):
        r=rq[label];p=r["point"]["pearson_day_anomaly"];ci=r["ci"]["pearson_day_anomaly"]
        ax.errorbar(p,i,xerr=[[p-ci["ci_low"]],[ci["ci_high"]-p]],fmt="o",color=["#296cb3","#17664b","#b37607"][i],capsize=4)
    ax.axvline(0,color="#777",lw=1,ls="--");ax.set_yticks(range(3),["冬季 90 日","春夏 91 日","六月 30 日"])
    ax.set_xlabel("白天月 × 時刻距平 Pearson（整日區塊 95% CI）");ax.set_title("RQ2：資料不保證呈負相關【有限探索】")
    save(fig,"rq2_correlation_intervals.png","來源：台電 37331，台電自有機組；B=2000，種子 20261201–20261203。六月非完整夏季；時區門檻未全通過。")
    acf = pd.read_csv(DATA / "rq23_acf.csv")
    fig, axes = plt.subplots(1,3,figsize=(11,3.7),sharey=True)
    for ax,(label,title) in zip(axes,zip(names,["冬季","春夏","六月"])):
        for fuel,name,color in [("solar","太陽能","#b37607"),("wind","風力","#296cb3")]:
            g=acf[(acf.dataset==label)&(acf.group=="all")&(acf.fuel==fuel)]
            ax.plot(g.lag,g.acf,label=name,color=color)
        ax.axhline(0,color="#999",lw=.7);ax.set_title(title);ax.set_xlabel("lag（10 分鐘）");ax.set_xticks([1,72,144,216,288])
    axes[0].set_ylabel("距平 ACF");axes[0].legend(frameon=False,fontsize=8)
    save(fig,"rq23_acf.png","來源：台電 37331，月份 × 時刻去週期後。觀測仍有自相關；不將每 10 分鐘視為 IID。")
    curve = pd.read_csv(DATA / "rq3_weight_curves_LIMITED_EXPLORATORY.csv")
    fig, axes = plt.subplots(1,3,figsize=(11,3.8),sharey=True)
    for ax,(label,title,color) in zip(axes,zip(names,["冬季","春夏","六月"],["#296cb3","#17664b","#b37607"])):
        g=curve[curve.dataset==label];ax.plot(g.w,g.p99_abs_dP,color=color)
        ax.fill_between(g.w,g.p99_abs_dP_ci_low,g.p99_abs_dP_ci_high,color=color,alpha=.15)
        ax.axvline(rq[label]["point"]["w_star"],color="#777",ls="--",lw=.9)
        ax.set_title(title);ax.set_xlabel("太陽能標準化出力權重 w")
    axes[0].set_ylabel("P99 |ΔP|（無因次）")
    save(fig,"rq3_weight_curves.png","來源：台電 37331，有限探索。色帶：整日 bootstrap 95% CI；虛線：ramp 最小變異 w*。不是裝置容量配置。")
    print(f"Final figures: {len(list(OUT.glob('*.png')))}")


if __name__ == "__main__":
    main()
