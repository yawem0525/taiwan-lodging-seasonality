# 台灣住一晚的季節密碼：旅館與民宿淡旺季價差與鄉鎮價格地圖

報告者：張雅雯（學號 111210539）

網站：https://yawem0525.github.io/taiwan-lodging-seasonality/

資料來源：交通部觀光署行政資訊網「旅館業(一般旅館)營運報表」「民宿營運報表」、臺灣旅宿網。2019-2026 月度全國序列（旅館 93 個月、民宿 90 個月）與 2025 年鄉鎮比較（各 371 個鄉鎮市區）。

- `docs/index.html`：EDA 分析網站（含 EDA 總覽、淡旺季指數、鄉鎮比較）
- `data/`：monthly_national.csv、township.csv、county_2025.csv、stats.json
- `analyze.py`：下載 ODS 並重算統計（需 pandas + odfpy）

限制：平均房價=客房收入/客房住用數；2026 為部分年度；疫情期 2020-2022 分開呈現；鄉鎮無家數欄位以住用房晚呈現規模。
