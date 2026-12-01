# 今天的電，誰在值班？｜台灣綠能三問 V2.0

**線上互動網站**：https://johnnnny0823.github.io/taiwan-green-energy-analytics/

> **專案狀態：V2.0 正式公開結案版（Feature Freeze · 2026-12-01）**  
> 本專案以政府開放資料為基礎，結合資料品質治理、統計偏誤量化與靜態互動視覺化，回答台灣電力系統的「有電嗎？夠電嗎？隨時有電嗎？」。

---

## 實際網站畫面

| 桌面首頁（`1280px`） | 手機日內曲線（`390px`） |
|---|---|
| ![桌面首頁](docs/screenshots/home-desktop.jpg) | ![手機日內曲線](docs/screenshots/intraday-mobile.jpg) |

---

## 研究問題與核心成果

### 1. 歷史用電尖峰與供電餘裕（Dataset 19995）
![歷史每日尖峰負載與備轉容量率](reports/final_analysis/figures/daily_load_reserve.png)
- **資料範圍**：2026-12-01 取得版共 **669 日**（`2025-01-01`–`2026-10-31`），另保存 **516 日**歷史版。
- **核心數據**：最高每日尖峰為 `2026-05-28` 的 **41,431 MW**；最低有效原載備轉容量率為 `2025-09-23` 的 **6.08%**。
- **品質發現**：原載備轉容量率有 **6 格**（101%–209%）與同列容量／負載公式不符，主要分析將其隔離留白後保留 **663 日**有效比率，公式重算結果另列敏感度分析。

### 2. 季節能源比較與日內出力特性（Dataset 37331）
![季節尖峰再生能源占比](reports/final_analysis/figures/seasonal_peak_shares.png)
- **資料範圍**：台電自有 **153 部機組** 10 分鐘瞬時淨出力，分為冬季（90 日）與春夏（91 日），去重後合計 **3,987,792 筆**紀錄（未含民間購電）。
- **日內特性**：2026-06-30 台電自有光電於 **11:30** 達到 **173.8 MW**（涵蓋機組總淨出力 18,330.9 MW）；各月及各季的每日尖峰與日內曲線分開口徑呈現。

### 3. RQ1：整日重複紀錄對平均與尾部統計的不同偏誤
![RQ1 指標偏誤比較](reports/rq1/figures/fig_rq1_2_rel_bias_by_indicator.png)
- 冬季（`2026-01-01`）與春夏（`2026-04-01`）兩檔各有 **22,032 筆**整日完全重複紀錄。
- 重複對期間平均出力的相對偏誤有限，但對 `P99 |ΔP|` 等尾部極端變動指標造成顯著扭曲；`H1b` 在涵蓋機組合計成立、太陽能不成立、冬季風力部分成立。

### 4. 有限 RQ2／RQ3：風光互補與標準化權重波動（`LIMITED_EXPLORATORY`）
| 有限 RQ2：白天距平相關與區塊 95% CI | 有限 RQ3：標準化權重組合 P99 曲線 |
|---|---|
| ![有限 RQ2 相關係數與區塊信賴區間](reports/final_analysis/figures/rq2_correlation_intervals.png) | ![有限 RQ3 權重曲線](reports/final_analysis/figures/rq3_weight_curves.png) |

- **RQ2**：冬季白天距平 Pearson **+0.192**（95% CI `[+0.046, +0.333]`）、春夏 **−0.078**（CI `[−0.208, +0.049]`）、六月子集 **−0.317**（CI `[−0.508, −0.089]`），顯示風光並非在所有季節皆呈互補。
- **RQ3**：以期間平均標準化後的權重組合在點估計與時間留出測試均呈現負值差值 `D`（低於單一能源基準），但屬純數學波動度量，**不是**容量配置、投資或電網可靠度建議。

---

## 資料公開範圍與研究分級

本專案明確區分以下三類研究範圍：

1. **可直接重現的公開分析（本 Repository）**
   - 依政府資料開放授權條款第 1 版公開之台電 `19995` 每日供需（`data/inputs/daily_current.csv`、`daily_historical.csv`）與 `37331` 去重彙總（`data/research/`），可完整重現每日供需、日內描述、RQ1 驗證與有限 RQ2／RQ3 分析，並建置 11 頁純靜態網站。
2. **已完成但依賴私人保存資料的研究（僅私人完整研究版）**
   - 原始 Wayback 封存 payload、七月系統代理衍生資料（`loadfueltype`，因第三方封存再散布授權範圍尚未確認而於公開版排除）、原始逐筆品質稽核檔與個人書審附件 PDF，僅保留於私人研究工作區。
3. **尚待取得完整官方資料的後續研究**
   - 完整同口徑七、八月台電官方機組與系統級資料之確認性夏季主分析，待取得官方資料後依 [JULY_OFFICIAL_FOLLOWUP_SOP.md](docs/JULY_OFFICIAL_FOLLOWUP_SOP.md) 另版進行。

### 必要研究限制
- 不宣稱完整冬夏研究、最佳能源配置、金融風險預測或台灣未來不缺電。
- 37331 二月與六月光電月平均峰時落在原 `11:30–12:30` 門檻之外，官方時區、部分負值與儲能分類尚待確認。
- 凍結設計檔與 SHA-256 可核對內容完整性，但建立先後缺乏外部可信時間戳證據，不宣稱正式預註冊或盲驗。

---

## 快速啟動與可重現方式

網站為純靜態 HTML／CSS／JavaScript，**不需要 Node.js／npm、後端伺服器、資料庫或任何 API 金鑰**。

```powershell
# 1. 安裝 Python 依賴
python -m pip install -r requirements.txt

# 2. 驗證公開資料與既有分析輸出並建置靜態網站（預設不重跑大型實驗）
python scripts/run_final.py

# 3. 啟動本機靜態伺服器瀏覽網站
python scripts/serve_site.py

# 4. 執行公開套件自動化測試
python -m pytest -q
```

> 僅在明確需要從公開衍生輸入重算每日供需、日內描述與 `B=2000` 區塊統計時使用 `python scripts/run_final.py --recompute`；已結案的 RQ1 19 項原始輸出只驗證、不重跑。  
> 輸出靜態部署目錄：`python scripts/build_site.py --out dist`。

---

## 專案結構與文件索引

```mermaid
flowchart LR
  S[官方每日檔 19995 / 機組彙整 37331] --> Q[單位、複合鍵、完整性與比率核查]
  Q --> D[每日供需與日內描述]
  Q --> R[ACF、去週期、區塊 bootstrap RQ2 / RQ3]
  D --> J[CSV / JSON 與數值追溯]
  R --> J
  O[保留的 RQ1 結案輸出] --> J
  J --> W[靜態互動網站 web/]
  J --> P[研究報告與公開研究摘要]
  J --> T[SHA-256 驗證與自動化測試]
```

| 類別 | 入口文件 |
|---|---|
| 公開研究摘要 | [PUBLIC_RESEARCH_SUMMARY.md](docs/PUBLIC_RESEARCH_SUMMARY.md) |
| 完整研究報告 | [FINAL_RESEARCH_REPORT.md](docs/FINAL_RESEARCH_REPORT.md) |
| 交付總索引 | [FINAL_DELIVERY.md](FINAL_DELIVERY.md) |
| 面試學習指南 | [INTERVIEW_LEARNING_GUIDE.zh-TW.md](INTERVIEW_LEARNING_GUIDE.zh-TW.md) |
| RQ1 基礎教材 | [RQ1_LEARNING_GUIDE.zh-TW.md](RQ1_LEARNING_GUIDE.zh-TW.md) |
| 資料品質與方法偏離 | [每日比率異常發現](docs/DAILY_RATE_QUALITY_FINDING.md) · [RQ2／RQ3 方法偏離](docs/RQ23_METHOD_DEVIATIONS.md) · [資料字典](docs/FINAL_DATA_DICTIONARY.md) |
| 驗收與版本紀錄 | [FINAL_ACCEPTANCE_REPORT.md](docs/FINAL_ACCEPTANCE_REPORT.md) · [CHANGELOG.md](CHANGELOG.md) |

---

## 授權與資料來源

- **程式碼授權**：本專案原創程式碼採 [MIT License](LICENSE)。
- **政府開放資料**：台灣電力公司過去電力供需資訊（`19995`）與各機組過去發電量（`37331`）依[政府資料開放授權條款第 1 版](https://data.gov.tw/license)顯名使用。完整授權審查見 [DATA_SOURCES_AND_LICENSES.md](DATA_SOURCES_AND_LICENSES.md)。
