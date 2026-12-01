# 最終衍生資料字典

所有 CSV／JSON 來自 `scripts/final_descriptive.py` 與 `final_rq23.py`；原 RQ1 格式沿用其結案文件。

| 檔案／欄位 | 粒度／單位 | 定義 |
|---|---|---|
| daily_supply.csv | 一日，日期唯一 | 669 日；歷史 516 日版另檔 |
| peak_load_mw／capability_mw／reserve_mw | MW | 原始萬瓩乘 10；系統尖峰快照 |
| reserve_pct_reported | % | 原載值，不改寫，包括六個不一致值 |
| reserve_pct_calculated | % | 原載備轉容量／尖峰負載×100，研究重算 |
| reserve_rate_valid | bool | 原載／重算誤差 ≤0.05 百分點 |
| reserve_pct | %／null | 原載通過檢查者；六格留白，不影響負載欄保留 |
| renewable_peak_share_pct | % | 同日太陽能＋風力出力／系統尖峰負載×100 |
| `<能源>_mw` | MW | 依來源 64 群組欄建立研究燃料對照，非官方分類字典 |
| daily_month／season_summary.csv | 月／季 | 每日尖峰平均／最大、有效比率分位數、尖峰能源占比；n_days 與有效比率日數分開 |
| reserve_thresholds.csv | 門檻 | 嚴格小於研究自訂 6／10／15%；有效日與重算全日分母分開 |
| intraday_profiles.csv | 資料集×月×時刻×燃料 | 原瞬時樣本的多日均值、中位、P05／P25／P75／P95，MW；不是信賴區間 |
| solar_daily_peaks.csv | 資料集×日 | 第一個日最大光電時點、峰值 MW、樣本數 |
| evening_relay.csv | 資料集×日×能源 | 固定 16:00→19:00 差值 MW，不是因果調度效果 |
| july_day_inventory.csv | 日期 | 144 正確格點／143 僅缺末點／不規則或更缺；保留跨捕獲版本衝突數 |
| rq23_acf.csv | 範圍×全天／白天／夜間×燃料×lag | 距平 ACF、有效時間配對數；lag 一格為 10 分鐘 |
| rq23_results_LIMITED_EXPLORATORY.json | 範圍 | 點估、CI、n／n_eff、B、種子、時區、留出與方法限制 |
| rq3_weight_curves…csv | 範圍×w | 水準／ramp SD、P99 絕對／下行、CV、低出力比例與整日 CI，無因次 |
| rq23_bootstrap_replicates…csv | 範圍×方法×rep | 原資料區塊重抽的統計量，不是新的真實觀測或人工注入模擬 |
| claim_evidence.csv | 主要數字 | claim、value、來源相對路徑、JSON pointer、來源 hash |

網站資料採 `meta`、`columns`、`rows` 或有欄名的 records；`null` 表示未定義／未知，禁止當成零。時間按原標示保留，無推定 UTC 轉換。CSV 空欄與 JSON null 語意一致。
