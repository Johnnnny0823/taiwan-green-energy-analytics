# 最終交付索引：今天的電，誰在值班？｜台灣綠能三問 V2.0（公開發布版）

- **GitHub Repository**：https://github.com/Johnnnny0823/taiwan-green-energy-analytics
- **GitHub Pages 公開網站**：https://johnnnny0823.github.io/taiwan-green-energy-analytics/
- **版本狀態**：**2026-12-01 V2.0 正式公開結案版（Feature Freeze）**

| 成果 | 入口 |
|---|---|
| 線上互動網站 | https://johnnnny0823.github.io/taiwan-green-energy-analytics/ |
| 網站原始碼與建置 | `web/`；`python scripts/build_site.py --out dist`（純靜態，無 npm 或後端依賴） |
| 正式 GitHub README | [README.md](README.md) |
| 公開研究摘要 | [PUBLIC_RESEARCH_SUMMARY.md](docs/PUBLIC_RESEARCH_SUMMARY.md) |
| 正式研究報告 | [FINAL_RESEARCH_REPORT.md](docs/FINAL_RESEARCH_REPORT.md) |
| 繁體中文面試教材 | [INTERVIEW_LEARNING_GUIDE.zh-TW.md](INTERVIEW_LEARNING_GUIDE.zh-TW.md) |
| RQ1 基礎教材 | [RQ1_LEARNING_GUIDE.zh-TW.md](RQ1_LEARNING_GUIDE.zh-TW.md) |
| 正式衍生統計與圖表 | `reports/final_analysis/`；[數值追溯 CSV](reports/final_analysis/claim_evidence.csv) |
| 保留的 RQ1 | `reports/rq1/`，19 個原分析輸出不變 |
| 資料字典與方法偏離 | [FINAL_DATA_DICTIONARY.md](docs/FINAL_DATA_DICTIONARY.md) · [RQ2／RQ3](docs/RQ23_METHOD_DEVIATIONS.md) · [每日比率](docs/DAILY_RATE_QUALITY_FINDING.md) |
| 來源與資料授權 | [DATA_SOURCES_AND_LICENSES.md](DATA_SOURCES_AND_LICENSES.md)，程式碼 [MIT](LICENSE) |
| 官方七月資料後續 SOP | [JULY_OFFICIAL_FOLLOWUP_SOP.md](docs/JULY_OFFICIAL_FOLLOWUP_SOP.md) |
| 公開檔案清單與 CI | `PUBLICATION_FILES.csv`、`PUBLIC_SHA256.csv`、`.github/workflows/ci.yml`、`.github/workflows/pages.yml` |
| 實際網站畫面 | [桌面](docs/screenshots/home-desktop.jpg)、[手機](docs/screenshots/intraday-mobile.jpg) |

## 公開版與私人完整研究版差異

1. **公開版（本 Repository）**：僅包含可依政府資料開放授權條款第 1 版再散布之台電官方 `19995` 與 `37331` 資料及衍生分析、靜態網站、研究報告與公開研究摘要。
2. **私人完整研究版（本機工作區）**：額外保留原始 Wayback 封存 payload、七月系統代理衍生資料（`loadfueltype`，因第三方封存再散布授權尚未確認而於公開版排除）、原始逐筆稽核檔與個人七頁書審附件 PDF（`NTUT_Research_Appendix.zh-TW.pdf`）。

## 一鍵操作

```powershell
python scripts/run_final.py
python scripts/serve_site.py
```

## 功能凍結與研究限制

- 本專案自 V2.0 起正式進入 **Feature Freeze（功能凍結）**，不再新增研究問題、網站功能或重構。
- 完整同口徑七、八月確認性主分析尚未執行；六月與春夏結果標為 `LIMITED_EXPLORATORY`。
- 官方時區、部分負值與儲能分類尚待確認；預先登記建立先後無外部可信時間戳證據。
