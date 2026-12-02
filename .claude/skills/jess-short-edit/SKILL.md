---
name: jess-short-edit
description: 剪「Jess學AI」頻道的影片（Short / 長片）。用戶說「剪片」「做 Short」「做 Jess學AI 影片」「做學 AI 影片」（語音常聽成 Jazz學AI = Jess學AI）時使用。照 12/2 第 1 支片定版的標準剪法：裁到腰、深色棚去背、彈跳字幕、步驟卡、對話卡、印章、結尾卡、老公花絮、程式合成音樂，每版自動發審片小幫手。
---

# Jess學AI 剪片

照下面順序做。每一步做完用簡體中文、表格、一次一個下一步回報（用戶有 ADHD）。

## 0. 開始前（每次都要）

1. `git pull`；讀 `docs/channel-guide.md`（頻道設定、Jess 人設、誠實規則）、`docs/editing-style.md` 最後一節「Jess學AI 標準剪法」、`docs/pitfall-checklist.md`
2. 範本程式在 `shorts/2026-12-02/`。新片建 `shorts/<日期>/`，把 `build_cut.py`、`overlay.html`、`chat.html`、`compose.py`、`audio_mix.py`、`add_bts.py` 複製過去，**只改時間軸和文字**
3. 規則：先 storyboard 給用戶確認才渲染（`CLAUDE.md`）；花任何額度先問；不編造事實；老公做的事不能寫成 Jess 做的

## 1. 拿素材

- 原檔從 Google Drive「Jess」資料夾拿（請用戶設「知道連結的人可檢視」，下載完提醒改回私人）。**不要用 WhatsApp 壓過的檔**（只有 360p）
- `curl -L -o X.mp4 "https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t"`
- 轉文字免費：`pip install faster-whisper`，`small` 模型、`language='zh'`（ffmpeg 先轉 16k 單聲道 wav 再丟進去）

## 2. 挑內容（必停點）

列表：每鏡用哪段、台詞、不用哪段 → 等用戶說「可以」。注意：
- Jess 說「我」的句子，必須真的是她做的；不是就請老公鏡頭外錄，或改成「他…」
- 看旁邊 / 低頭 / 半閉眼的秒數 → 記下來，之後用 B-roll 蓋

## 3. 初剪（必停點）

`python build_cut.py <原檔資料夾> out/初剪.mp4`（裁到腰：720x1280 原檔 `crop=494:880:113:20`，坐偏的鏡頭另調 x/y）
→ **馬上**：`python tools/make_review_page.py out/初剪.mp4` 並用 SendUserFile 發 `_審片.html`（電腦用 Chrome 開）+ 一個 540x960 手機版 mp4。等用戶說節奏 OK。

## 4. 字幕 + 動畫 + 音樂

1. `overlay.html`：改 `SUB`（字幕時間抓各段的 silencedetect）、`STEP`、`INTRO`、`END`、`COVER`（眼神飄的秒數）、大字、印章、問題卡、結尾卡
2. `chat.html`：對話卡只放**原句**；AI 的話只能用真的回覆節錄
3. Playwright 渲染：`overlay.html` 透明幀（omitBackground）→ `fg/`；`?layer=bg` 只渲 Jess 鏡頭的時間 → `bg/`；`?layer=cover` → `cov/`
4. `python compose.py base.mp4 fg bg out.mp4 cov`（rembg `u2net_human_seg` 去背，約 10–15 分鐘，用背景執行）
5. `python audio_mix.py base.mp4 out.video.mp4 混音.mp4`
6. 有老公花絮：`python add_bts.py 混音.mp4 花絮.mp4 完整.mp4`（鏡 3 後插 2 秒「這位就是老公」+ 片尾幕後花絮）
7. 結尾有雜音就 `-t <秒數>` 切掉 + 0.5 秒淡出
8. 自己抽幀檢查：字幕被切、擋臉、左上/右下被蓋、去背邊緣、**重要字在 y 300–1600 安全區內**（FB 會裁成 4:5）→ 修好才發
   片頭固定用 `intro/intro_jess_vertical.mp4`（橫版 `intro_jess.mp4`），不要用舊的 `intro_A*`。片尾固定用 `overlay.html` 的 `endcard()`（通用版 `intro/outro_jess_vertical.mp4`），只能改下面兩行鋪梗字。**片頭片尾每支片都一樣，不要重做**
9. **馬上**發審片小幫手 + 手機版

## 5. 定版

用戶說「定版」或「可以了」→ 對一次 `docs/pitfall-checklist.md` → 發 1080p 上傳版 + 各平台標題文案。同一個問題第三次 → 寫進踩雷清單 E 區。

## 6. 發佈（YouTube 經 Metricool）

- Metricool 品牌 blogId `8508661`，目前只綁了 YouTube（FB 要「專頁」、IG 要專業帳號才綁得上）
- 雲端 session **傳不了大檔到 Google Drive**（每次呼叫上限約 3 MB）。所以：請用戶把定版 mp4 放進 Drive「Jess」資料夾（Windows 剪的就直接存進 Google Drive 同步資料夾）→ 用 `search_files` 找到檔案 → Metricool `createScheduledPost`，media 放 Drive 連結（Metricool 要先綁 Google Drive）
- YouTube：`youtubeData.type = "short"`、`madeForKids: false`、標題用定版標題；`isAiGeneratedContent` 依頻道規則（程式畫的動畫不算逼真 AI 畫面 → false）
- **發佈前一定先給用戶看**：平台、標題、說明、時間、公開/私人 → 用戶說「發」才呼叫
