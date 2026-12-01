"""Render the final Chinese research narrative and numeric evidence index from canonical outputs."""
import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/final_analysis"


def main():
    daily = json.loads((OUT / "daily_summary.json").read_text(encoding="utf8"))
    rq = json.loads((OUT / "rq23_results_LIMITED_EXPLORATORY.json").read_text(encoding="utf8"))
    intraday = json.loads((OUT / "intraday_summary.json").read_text(encoding="utf8"))
    supplement = json.loads((OUT / "rq23_supplement_LIMITED_EXPLORATORY.json").read_text(encoding="utf8"))
    high, low = daily["highest_peak_day"], daily["lowest_reserve_day"]
    rate = daily["current_qc"]
    season = pd.DataFrame(daily["groups"]["season"]).set_index("season")
    rq_rows, hold_rows, ci_rows = [], [], []
    for label, name in [("winter", "冬季 90 日"), ("spring_q2", "春夏 91 日"), ("june", "六月 30 日")]:
        result = rq["results"][label];point=result["point"];ci=result["ci"];hold=result["holdout"]
        rq_rows.append(f"| {name} | {point['pearson_day_anomaly']:+.4f} | [{ci['pearson_day_anomaly']['ci_low']:+.4f}, {ci['pearson_day_anomaly']['ci_high']:+.4f}] | {point['w_star']:.4f} | {point['D']:+.5f} | [{ci['D']['ci_low']:+.5f}, {ci['D']['ci_high']:+.5f}] |")
        hold_rows.append(f"| {name} | {hold['train_days']}／{hold['test_days']} | {hold['train_w_star']:.4f} | {hold['test_opt_p99']:.5f} | {hold['test_solar_p99']:.5f} | {hold['test_wind_p99']:.5f} | {hold['test_D']:+.5f} |")
        ci_rows.append(f"| {name} | {result['effective_sample']['n']} | {result['effective_sample']['n_eff_approx']:.1f} | {point['C']:.4f} | [{ci['C']['ci_low']:.4f}, {ci['C']['ci_high']:.4f}] | {point['R_low']:.4f} | [{ci['R_low']['ci_low']:.4f}, {ci['R_low']['ci_high']:.4f}] |")
    anomaly_rows="\n".join(f"| {r['date']} | {r['reserve_pct_reported']:.2f} | {r['reserve_pct_calculated']:.4f} | {r['reserve_rate_identity_error_pp']:.4f} |" for r in rate["invalid_rate_rows"])
    threshold_rows="\n".join(f"| <{r['threshold_pct']}% | {r['n_days']}／{r['n_valid']} | {r['fraction_pct']:.2f}% | {r['calculated_all_days_n']}／669 | {r['calculated_all_days_fraction_pct']:.2f}% |" for r in daily["thresholds"])
    relations="\n".join(f"| {r['x']} | {r['treatment']} | {r['n']} | {r['pearson']:+.4f} | {r['spearman']:+.4f} |" for r in daily["associations"] if r["scope"]=="all")
    seasonal_rows="\n".join(f"| {s} | {int(row.n_days)} | {row.peak_mean_mw:,.1f} | {row.solar_peak_share_mean_pct:.2f}% | {row.wind_peak_share_mean_pct:.2f}% | {int(row.n_valid_reserve_rates)} | {row.reserve_mean_pct:.2f}% |" for s,row in season.iterrows())
    report=f'''# 台灣綠能三問：基於政府開放資料之能源時間序列分析、資料品質治理與出力波動研究

產品：**今天的電，誰在值班？** 版本：最終有限研究版，2026-12-01。

## 摘要

本研究以台電政府開放資料與保存的七月系統能源代理，建立從資料復原、品質治理到描述與時間序列分析的可重現流程。每日供需涵蓋 2025-01-01 至 2026-10-31 共 669 日；37331 冬季與春夏各自分析；七月使用 11 個完整日，12 個缺 23:50 的近完整日另列敏感度。

在此保存版本，最高每日尖峰為 {high['date']} 的 **{high['peak_load_mw']:,.0f} MW**，最低有效原載備轉容量率為 {low['date']} 的 **{low['reserve_pct']:.2f}%**。另發現六個原載比率與同列容量／負載恆等式嚴重不符，保留原值並隔離比率，主要比率分析有效 663 日。

RQ1 量化完全重複對平均與尾部指標的不同影響。有限 RQ2 的白天去週期相關並非一致負向：冬季為正，春夏區間跨零，六月呈負；RQ3 的數學權重組合在有限樣本降低 P99 變動，但不能解釋成裝置容量、金融風險或供電可靠度。研究以 **CONDITIONAL GO** 的限制揭露原則交付，沒有完整確認性季節主分析或外部認可宣稱。

## 1. 研究背景與動機

電力議題常把出力、用電量、供給能力與供電餘裕放在同一敘事。相同數字若來自不同涵蓋範圍或時間尺度，可能回答完全不同的問題。本作品從「有電嗎、夠電嗎、隨時有電嗎」切入，讓民眾能讀懂歷史資料，讓研究審查者追溯每個統計結論。

研究重點在資料工程、資料品質治理、基礎統計與時間序列推論的邊界，不以新演算法、機器學習或即時預測作為貢獻。

## 2. 原始競賽經歷與作品演進

申請者於 2026 年 7 月個人參與 115 年度大專院校能源開放資料創意競賽「用 AI．懂能源」，原提案為「今天的電，誰在值班？」── AI 拆解綠電時差的一日能源接力。未入圍決賽，沒有獲獎或論文發表宣稱。

後續 Phase 1 至 2.1 逐步復原資料、對照歷史主張、建立正式研究參考與凍結設計。Phase 3.1 的 RQ1 已受限結案；本次沿用其 19 個原輸出，沒有重做或改寫既有正確結果。本次新增每日比率一致性檢查、日內與接力描述及有限 RQ2／RQ3，將研究呈現為本機可操作網站、書審附件與學習教材。

## 3. 研究問題與可推論範圍

民眾版回答：不同能源在資料涵蓋範圍的出力如何變化、每日尖峰與餘裕如何分布、日落前後哪些能源同步變動。研究版回答 RQ1 重複資料偏誤、RQ2 太陽能與風力去週期關聯、RQ3 標準化權重組合與出力波動。

主要假設保留原方向；不因正相關、區間跨零或部分支持而改寫。RQ2／RQ3 全部標示 **LIMITED_EXPLORATORY**，因時區門檻未全通過且缺完整同口徑夏季，不能稱原凍結研究主分析已完成。

## 4. 資料來源、定義及限制

| 來源 | 保存範圍 | 粒度與單位 | 能回答／不能回答 |
|---|---|---|---|
| 19995 現行保存版 | 2025-01～2026-10，669 日 | 系統每日尖峰快照；萬瓩乘 10 為 MW | 可描述每日尖峰與餘裕；無尖峰發生時刻，不是全日電量 |
| 19995 歷史復原版 | 2025-01～2026-05，516 日 | 同產品、不同取得版 | 作版本對照，不與現行版重疊堆加 |
| 37331 冬季 | 2025-12～2026-02，90 日 | 台電自有 153 機組，10 分鐘瞬時 MW | 同口徑出力與變動；不是全臺需求 |
| 37331 春夏 | 2026-04～06，91 日 | 同上；六月 30 日為有限夏季子集 | 可比涵蓋集合；四五月不併稱夏季 |
| 七月 loadfueltype 代理 | 11 個完整日；12 個近完整日 | 系統能源別、含購電（推定），萬瓩×10 | 可描述日內型態；不是完整七月或 8931 原始快照 |

官方 19995／37331 頁面與檔案欄名、metadata 相互核對。備轉容量率以容量減負載後除負載或備轉容量除負載定義，並非備用容量率。政府資料授權依提供機關顯名；台電官網與 IA 的原始封存適用範圍仍有保留，不公開原封存檔。

## 5. 資料復原、版本管理與證據

recovered、原企劃書、凍結研究設計、統計方法與 RQ1 Part A 保持不變。每個處理版本與衍生輸出有相對路徑、SHA-256、來源日期與口徑。hash 是內容完整性工具，不能代替可信時間戳；既有預先登記先後無獨立外部證明，本研究不稱正式預註冊或盲驗。

所有正式數值來自 CSV／JSON，網站不以假即時資料或固定前端數字製造結果。`reports/final_analysis/claim_evidence.csv` 對照主要數字與 owning source，研究方法與偏離另檔保存。

## 6. ETL 與資料品質治理

複合鍵為 (DATETIME,FUEL_TYPE,UNIT_NAME)；四欄完全相同的多餘紀錄移到稽核紀錄，同鍵異值隔離而非挑選。缺漏不補零，負值保留。聚合前驗證完整唯一機組／時間網格；10 分鐘與每小時變動各驗證正確間隔，排除日與缺口不跨越。

### 6.1 新發現：每日比率與同列容量不一致

| 日期 | 原載備轉容量率 % | 備轉容量／負載重算 % | 差異百分點 |
|---|---:|---:|---:|
{anomaly_rows}

此六個比率並非被推定修復為除十或補小數點，而是原值保留、主要比率留白，負載等其餘有效欄保留。0.05 百分點容許差屬看見資料後固定的品質規則，不能包裝為事前未知檢驗。歷史 516 日版無此六個不一致比率，顯示版本差異本身也是治理對象，不能推定最新檔所有欄都較正確。

## 7. 歷史尖峰與供電餘裕

最高尖峰 {high['date']}：{high['peak_load_mw']:,.0f} MW；最低有效原載比率 {low['date']}：{low['reserve_pct']:.2f}%。兩者描述保存期間，不代表歷史所有年份或現在狀態。

| 自訂門檻 | 主要低於門檻日數／有效日 | 主要比例 | 重算敏感度日數／全部日 | 敏感度比例 |
|---|---:|---:|---:|---:|
{threshold_rows}

門檻僅為研究描述，不冒用歷史警戒燈號。低於 6% 的觀測日為零，只能描述本資料，不代表沒有其他供電事件。

| 變數 | 比率版本 | 有效配對日數 | Pearson | Spearman |
|---|---|---:|---:|---:|
{relations}

相關沒有控制天氣、調度、歲時或資產結構，也未當成獨立日樣本進行顯著性檢定；不能得出提高再生能源必然提高餘裕的因果結論。每月與季節完整分布、P05／P25／中位／P75／P95 見衍生 CSV 與網站。

![每日負載與有效比率](../reports/final_analysis/figures/daily_load_reserve.png)

## 8. 能源時間序列、季節與日內特性

| 季節 | 日數 | 平均每日尖峰 MW | 平均尖峰光電占比 | 平均尖峰風力占比 | 有效比率日數 | 平均備轉容量率 |
|---|---:|---:|---:|---:|---:|---:|
{seasonal_rows}

以上為各日占比後的平均；不同於先加總分子分母、全天電量占比或容量因子。各季跨年與日數不相同，未作季節因果效果估計。37331 冬季與六月可做相同自有機組的有限形狀比較；七月系統代理不與自有機組直接比較總量。

七月資料共 14 個 143 筆日期，其中 2 日格點不規則，不符合「只缺 23:50」規則；保留 12 日為近完整敏感度，不拼湊多個快照填缺。07-15 有跨捕獲版本的光電修訂差異，採依筆數及較晚捕獲的既定選取規則，保留衝突標記，不視為官方真值。

光電各日峰時、同時刻平均／中位／P05／P95、每日出力與 16:00→19:00 能源別差值均可下載。07-13 光電 {intraday['july_case_0713_peak_time']} 峰值 {intraday['july_case_0713_peak_mw']:,.0f} MW；12:00 為 {intraday['july_case_0713_noon_mw']:,.0f} MW。原提案把中午值稱全天峰值的主張已更正。

![季節尖峰占比](../reports/final_analysis/figures/seasonal_peak_shares.png)
![兩日能源接力](../reports/final_analysis/figures/july_relay_cases.png)

晚間其他能源上升與光電下降可稱同步變化，不能辨識是哪一種能源「因為光電下降而被調度」。沒有相同時間的系統負載與調度指令資料，不回答幾點需求最高或供電最充裕。

## 9. RQ1：重複紀錄的統計偏誤

沿用 Phase 3.1 正式輸出；兩檔各多出 22,032 筆。冬季 2026-01-01 位於檔案中段，春夏 2026-04-01 是首日。兩者都是季度起始日期，但不能據此推定成因或所有官方檔均重複。

合計期間平均偏誤約 1.04%／1.13%，P99 絕對變動偏誤 4.49%／2.90%，最大絕對變動偏誤 1,241.6%／1,305.8%。H1a 是代數與程式檢查；H1b 合計兩期間支持，太陽能不支持，冬季風力僅部分支持。H1c 沒有等價界限，只報告敏感度，不宣稱已證明完全不受日期影響。

E1 穩健統計、E2 比例模擬、E3 時間分布模擬分開。E3b 約 33 的數字是相對偏誤，污染值／參考值比約 34.90／34.08 倍；不能把這個模擬套到實際整日重複的 P99。詳細見原 RQ1 報告與本機研究頁面。

## 10. RQ2：有限資料的互補性研究

先扣除月 × 10 分鐘時刻氣候值，白天光電氣候值大於月峰 5%；另列全天／夜間、1%／10%、週氣候、小時及排日期敏感度。Pearson 與 Spearman 使用實際時點；ACF 與 lag-1 不把隔夜兩個白天值接起來。整日 B=2000 區塊 CI 保留日內相依性；連續兩日與定常平均格數 72／144／288 另列。

| 範圍 | 白天距平 Pearson | 整日 95% CI | RQ3 w* | RQ3 D | D 95% CI |
|---|---:|---|---:|---:|---|
{chr(10).join(rq_rows)}

冬季點估計及整日 CI 為正，與原負相關方向相反；春夏 CI 跨零，不支持該範圍負向二分結論；六月負向區間只能視為該月有限探索，不能外推完整夏季。敏感度區塊的方向與區間必須並讀，不只選整日結果。

| 範圍 | 白天時點 n | n_eff 近似 | C | C 95% CI | R_low | R_low 95% CI |
|---|---:|---:|---:|---|---:|---|
{chr(10).join(ci_rows)}

C 基於原出力各除以期間平均；R_low 使用白天月 × 時刻 P10 低出力，嚴格小於。n_eff 僅 AR(1) 近似，Fisher-z 是輔助，不取代區塊 CI。區塊氣候值與尺度固定，CI 條件於這些估計，可能偏窄。

![RQ2 區間](../reports/final_analysis/figures/rq2_correlation_intervals.png)
![ACF 診斷](../reports/final_analysis/figures/rq23_acf.png)

## 11. RQ3：能源組合與出力波動

P_w=w·S/mean(S)+(1−w)·W/mean(W)，網格 0、0.05…1。權重是標準化出力組合，非容量或投資配置。每個權重計算水準 SD、ramp SD、P99 絕對與下行變動、CV、低出力比例，並給主要區塊 CI。

解析最小 ramp 變異權重由兩者變異與共變異決定；原設計「只要 rho<1 就必有內點最優」不是充分條件，已在新偏離紀錄勘誤，未改凍結原文。D 是最優變異權重的 P99 減去兩個單一能源中較低 P99；B=2000 中每次重新估計 w*，不從同一條 P99 網格另挑最小值。

依原設計可行部分，另報冬季減春夏的 w* 差值 {supplement['seasonal_weight_difference']['point']:+.5f}，獨立兩期間重抽差的 95% CI [{supplement['seasonal_weight_difference']['ci_low']:+.5f}, {supplement['seasonal_weight_difference']['ci_high']:+.5f}]；這不是冬季減完整夏季。實際觀測平均出力占比 w_obs 的基準與固定基準區塊 CI 見 `rq23_supplement_LIMITED_EXPLORATORY.json`，不只與端點比較。

| 範圍 | 訓練／測試日 | 訓練 w* | 測試組合 P99 | 測試光電 P99 | 測試風力 P99 | 測試 D |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(hold_rows)}

時間切分以前 2/3 日估計尺度與權重，後 1/3 固定後評估，沒有用測試集重新最佳化。觀察到的改善不等於跨年度穩健性或真實設備可執行配置。均值、P95、白天氣候值正規化、小時與排異常日敏感度完整輸出；光電／風力 44 個機組對與 41 個曾非零機組對在兩檔相同，剔除全零共同集合不改聚合。

![權重曲線](../reports/final_analysis/figures/rq3_weight_curves.png)

## 12. 結論與能源應用價值

資料品質可對尾部統計造成遠高於平均數的偏誤；來源版本甚至可能讓原載比率失去同列一致性。先把鍵、單位、完整性及版本管理做好，才有可信的公共資料敘事。

每日供需能回答歷史觀測的尖峰與餘裕；日內資料能描述光電下山與其他能源同步變化；互補性不能由「一個白天、一個晚上」直覺保證，有限資料需要去週期及區塊方法。數學組合可呈現平滑潛力，但不直接提供政策、價格、投資或電網可靠度建議。

## 13. 方法偏離、研究限制及後續

原時區月峰門檻在 2 月 11:10、6 月 11:20 未通過，官方時區仍不明，不改時刻也不改門檻。本次補 ACF 是事後有限研究前置工作，不能倒稱 RQ1 原流程已完成。凍結設計保留，RQ2／RQ3 原完整夏季主分析未完成；百分位區間不是正式多重比較校正後的顯著性，凍結的 bootstrap 越零比例 p 值／Holm 做法未採用。

EMS、負值與儲能歸類仍有限制；dedup 只是研究參考。跨季節比較只有兩份自有機組資料與六月子集，不能推定全臺能源、因果調度、金融損失或停電機率。七月代理欄義與單位屬推定，來源授權逐檔範圍有保留。後續官方七月資料補充 SOP 另檔交付，不回寫本次結果。

## 14. AI 使用與實際個人貢獻

申請者的個人競賽參與與作品方向依其提供資訊記錄；Claude Code 協助既有資料復原與 RQ1，Codex 接手技術審查並完成本次分析、文件及網站。程式與文件包含大量 AI 輔助，不宣稱申請者完全獨立撰寫或已充分理解全部方法。

個人可主張的反思是如何提出問題、選擇可信證據、理解去重與口徑、辨識限制並親自重跑答辯。學習教材提供重現練習及問題，不把尚未完成的本人學習包裝成既成能力。此作品沒有獲獎、入圍、正式預註冊、同儕審查或台電背書宣稱。

## 15. 可重現流程與參考資料

本機先驗證保存輸入與輸出，再建置網站；重算研究明確指定，避免無理由重跑大型已通過實驗。GitHub 作品包採明確公開清單，排除私人企劃書、完整個資擷取、封存原檔及本機路徑。程式碼與資料授權分離，尚未推送或建立 Release。

核心重現：`python scripts/run_final.py`；明確重算：`python scripts/run_final.py --recompute`；網站：`python scripts/serve_site.py`；測試：`python -m pytest -q`。本機完整研究、公開精簡包的輸入層級與可重現範圍詳見 README。

參考來源：

- 台灣電力股份有限公司，[過去電力供需資訊 19995](https://data.gov.tw/dataset/19995)，保存版 2026-12-01。
- 台灣電力股份有限公司，[各機組過去發電量 37331](https://data.gov.tw/dataset/37331)，保存冬季／春夏版本。
- 政府資料開放平臺，[政府資料開放授權條款第 1 版](https://data.gov.tw/license)。
- 台電，[電力小辭典](https://www.taipower.com.tw/media/11norpsj/2019101615300187610.pdf?mediaDL=true)，備轉容量與比率定義。
- Internet Archive，[Terms of Use](https://archive.org/about/terms)，研究封存來源；原檔不再散布。
- Politis, D. N. & Romano, J. P. (1994), [The Stationary Bootstrap](https://doi.org/10.1080/01621459.1994.10476870)。

書審 PDF 是研究作品附件，不代替校方招生自傳、報名表或其他必繳資料；依實際申請年度規定使用。本作品未代為提交申請。
'''
    (ROOT / "docs/FINAL_RESEARCH_REPORT.md").write_text(report, encoding="utf8", newline="\n")
    claims=[]
    for source,pointers in [("daily_summary.json",[("highest_peak_mw", "highest_peak_day/peak_load_mw"),("highest_peak_date", "highest_peak_day/date"),("lowest_reserve_pct","lowest_reserve_day/reserve_pct"),("lowest_reserve_date","lowest_reserve_day/date"),("valid_rate_days","current_qc/rate_valid_n")]),("intraday_summary.json",[("july_peak_mw","july_case_0713_peak_mw"),("july_peak_time","july_case_0713_peak_time"),("july_noon_mw","july_case_0713_noon_mw"),("full_july_days","july_complete_days"),("near_july_days","july_near_days")])]:
        file=OUT/source;obj=json.loads(file.read_text(encoding="utf8"))
        for name,pointer in pointers:
            value=obj
            for key in pointer.split("/"):value=value[key]
            claims.append({"claim":name,"value":value,"source":file.relative_to(ROOT).as_posix(),"json_pointer":"/"+pointer,"source_sha256":hashlib.sha256(file.read_bytes()).hexdigest().upper()})
    file=OUT/"rq23_results_LIMITED_EXPLORATORY.json"
    for label,r in rq["results"].items():
        for key in ["pearson_day_anomaly","w_star","D"]:
            claims.append({"claim":label+"_"+key,"value":r['point'][key],"source":file.relative_to(ROOT).as_posix(),"json_pointer":f"/results/{label}/point/{key}","source_sha256":hashlib.sha256(file.read_bytes()).hexdigest().upper()})
    pd.DataFrame(claims).to_csv(OUT / "claim_evidence.csv", index=False, lineterminator="\n")
    print("Final research report and numeric evidence index generated.")


if __name__ == "__main__":
    main()
