# 模型對照表

> 最後核對：2026-12-04
> 核對時的版本：codex 0.166.0｜agy 1.5.23｜claude 2.1.336｜hc 0.1.23
>
> 新模型推出、CLI 改版時只改這個檔案，SKILL.md 的判斷規則不用動。檢視的時機與步驟寫在 SKILL.md「什麼時候檢視這份 skill」。
>
> - Codex、agy 兩欄：跑 `python3 evals/ask/refresh.py` 請它們自己重答（題目在 `evals/ask/`，每次的答案存在 `evals/ask/answers/`，拿來跟上一次比），不要自己推
> - Claude：子代理用別名 `haiku` / `sonnet` / `opus` / `fable`，自動指向最新版
> - 啟動指令有改，或某家 CLI 改版：跑 `python3 evals/live_check.py`（實機冒煙測試，直接拿下面程式碼區塊裡的指令去跑）
> - 改完把上面兩行的日期與版本更新，再跑 `python3 evals/static_check.py`（拿這台機器的 `codex`、`agy`、`claude`、`hc` 對照表裡的模型名稱與參數；清單多了沒提過的模型、CLI 版本變了、超過 30 天沒核對會提醒）

## 等級 × 廠商

> Codex 與 agy 這兩欄是請它們自己回答的（原文 `evals/ask/answers/2026-12-04-*.md`；題目只給任務分級和它們自己 CLI 列出的模型清單）。它們引用的官方文件與數字沒有另外查證；在這台機器上核對過的另外註明。

| 等級 | Claude（子代理） | Codex | agy |
|---|---|---|---|
| **輕** | `haiku` | `gpt-6-luna` low | `gemini-4-hydrogen-low` |
| **標準** | `sonnet` | `gpt-6.2-sol` medium | `gemini-4-neon-medium` |
| **重** | `opus`；升級過一次仍不夠再 `fable`（比 Opus 高一階、最貴） | `gpt-6.2-astra` high；多個原因或約束互相影響用 xhigh | `gemini-4-neon-high` 起手，不夠換 `gemini-4-carbon-medium` / `gemini-4-carbon-high` |

## 情境 × 廠商

| 情境 | Codex | agy |
|---|---|---|
| **背景批次** | `gpt-6-luna` low：讓它寫一支腳本處理，再核對件數、彙整失敗項目 | `gemini-4-hydrogen-low`（`agy -p`）；能寫成固定腳本就不要逐檔叫模型 |
| **大範圍掃描** | `gpt-6-luna` low 配 `rg` 找候選；要追呼叫鏈或辨認不同寫法的同一行為用 `gpt-6.2-sol` medium | `gemini-4-hydrogen-low` / `gemini-4-hydrogen-medium`，定位後要深讀再換 Neon |
| **讀圖、截圖、掃描版 PDF** | `gpt-6.1-terra` medium；文字為主的 PDF 先抽文字給 `gpt-6.2-sol` medium | `gemini-4-neon-medium`；簡單辨識用 `gemini-4-hydrogen-medium`；複雜圖表用 `gemini-4-carbon-medium` |
| **影音** | 不能直接讀（模型輸入只有文字與圖片，已核對本機模型清單）；要先轉成逐字稿、抽關鍵影格 | 可以直接讀：`gemini-4-neon-medium`，長影音用 `gemini-4-carbon-medium` |
| **操作畫面** | `gpt-6.1-terra` medium；一邊操作一邊追複雜 bug 用 `gpt-6.2-astra` high。要環境有提供操作工具，它自己也不確定每種跑法都有 | 沒有回答 |
| **生圖** | 指令開頭寫 `$imagegen`，主模型 `gpt-6.2-sol` low；改圖用 `-i` 附原圖。非互動模式能不能用，它不確定 | 在指令中要求呼叫內建 `image-generator`，外層用 `gemini-4-hydrogen-low` 或 `gemini-4-neon-low` |
| **先規劃、再大量跨檔修改** | — | `gemini-pro-orchestrator-neon`（Neon 規劃＋Hydrogen 執行）；設計很難時用 `gemini-pro-orchestrator`（Carbon 規劃）。純問答、審查、一兩步的小改動不用 |

## 升級路徑（同一家內，一次升一格）

- **Codex**：`gpt-6.2-sol` medium → 方向對、只差多追一層或補邊界條件：`gpt-6.2-sol` high → 卡在跨模組因果、互斥約束、設計取捨：`gpt-6.2-astra` high → xhigh → 最後才 `max`（一條拆不開的因果鏈）或 `ultra`。卡在缺 log、缺重現條件、驗收標準不清楚時，先補資料，不要升級。
- **Codex 的 `ultra` 會自己派子代理**，每個子代理另外計量。外層已經分工時不要用。`gpt-6-luna` 沒有 `ultra`。
- **agy**：`gemini-4-neon-medium` → `gemini-4-neon-high` → `gemini-4-neon-xhigh` → `gemini-4-carbon-medium` → `gemini-4-carbon-high` → 還是卡住就換 `claude-opus-5-5-high` 看盲點。強弱排序是 Carbon > Neon > Hydrogen。
- **調 effort 還是換模型**（兩家說法一致）：模型看得懂題目、只是漏邊界或驗證不夠 → 調 effort；調高了還是原地打轉，或任務性質不同（搬運對設計）→ 換模型。
- **最貴、留到最後**：Codex 的 `gpt-6.2-astra` 搭 `max` / `ultra`（Astra 單價是 Sol 的 4 倍）；agy 的 `gemini-4-carbon-high`、`claude-opus-5-5-high`、`gemini-4-neon-xhigh`。

## 不拿來派工

- **Codex**：`gpt-reserve`（hidden）、`codex-auto-review`（審核專用）、四款舊模型（`gpt-6.1-sol`、`gpt-6-astra`、`gpt-6-sol`、`gpt-5.6-luna`；Codex 說它們的公開單價沒有比新款便宜，只留給已驗證過的舊流程或回歸比對）。
- **agy**：`gemini-pro-orchestrator-argon`（Argon 已退場）、`gemini-4-hydrogen-xhigh`（不如直接換 Neon）、`gemini-4-carbon-low`（不如 Neon medium / high）。`claude-opus-5-5-*`、`claude-sonnet-5-5-*` 只當偶爾的第二意見或備案。

## 其他

- agy 的模型名稱已經帶 effort，另有 `--effort` 參數；兩個同時給時誰優先，agy 自己也說不確定，只用帶字尾的名稱。清單裡沒放進表的 `gemini-4-neon-low`、`gemini-4-hydrogen-high`、`claude-sonnet-5-5-*`，需要在同一個模型上調一格時用。
- Codex 的 effort 有 `low` / `medium` / `high` / `xhigh` / `max` / `ultra`。
- 兩家各自提到、還沒用過的功能：Codex 的 `codex review`（針對基準分支、指定 commit 或未提交變更審查；這台機器有這個子指令）、`codex exec --output-schema`（最後一則回覆照 JSON Schema）；agy 的 `--output-format json` 搭 `--json-schema`、內建唯讀的 `research` 子代理。`agy agents` 在這台機器上沒有列出任何東西，`image-generator` 與 `research` 能不能直接用 `--agent` 指定沒有確認，照上表寫在指令裡要求。

## 各家強項

- **Claude**：子代理交接穩、可 worktree 隔離、可中途改方向；適合需要遵守專案規則的實作
- **Codex**：有 repo、驗收條件明確的實作、除錯、測試、跨檔審查；不適合需要看畫面的視覺微調，也不能直接讀影音
- **agy**：單一入口有 Gemini 與 Claude、能讀圖片 / PDF / 影音、大範圍掃描快、內建生圖；主對話已是 Claude 時不必繞 agy 叫 Claude 模型

## 啟動參數

### hc 互動模式（Herdr 桌面版的終端機）

指令是 `hc`（herdr-core），不是舊的 `herdr` CLI；完整手冊 `hc --skill`。任務直接寫在啟動那一行，結尾交代回報方式（只有 Claude 用 `hc send` 回報；Codex 的沙箱連不到 hc、agy 會卡在權限詢問，這兩家由你 `hc wait` 後 `hc read`）。

`$HC_TERMINAL_ID` 由你這邊的 shell 展開成自己的位址（所以整句用雙引號）。

```bash
# Codex（一定要 --no-daemon；不叫它 hc send）
hc run --bg --name <名字> --cwd <專案> codex --no-daemon -m gpt-6.2-sol -c model_reasoning_effort=medium "任務。結論寫在最後一則回覆，長內容寫進 <檔案>。"

# agy（模型名稱已含 effort；-i ＝帶第一句話進互動模式。這個資料夾第一次用 agy 會先跳信任提示，請使用者去按，按一次就記住；不叫它 hc send）
hc run --bg --name <名字> --cwd <專案> agy --model gemini-4-neon-medium -i "任務。結論寫在最後一則回覆，長內容寫進 <檔案>。"

# Claude
hc run --bg --name <名字> --cwd <專案> claude --model sonnet "任務。完成或卡住時用 hc send $HC_TERMINAL_ID 回報。"
```

之後：

```bash
hc wait <名字>                    # 等它停下來（預設 180 秒回來報一次，不是失敗，再等一次）
hc read --lines 100 <名字>        # 看畫面與歷史
hc send <名字> "追加指示"          # 再給一輪
hc keys <名字> esc                # 按鍵（關掉啟動提示）
hc kill <名字>; hc rm <名字>      # 驗收完收掉
```

### 背景非互動

```bash
# 專案不是 git repo 時，codex exec 要加 --skip-git-repo-check，不然直接拒絕
codex exec -m gpt-6.2-sol -c model_reasoning_effort=medium "任務"
agy -p "任務" --model gemini-4-hydrogen-low --mode accept-edits
claude -p "任務" --model sonnet
```

## 額度注意

- **Codex**：ChatGPT 帳號登入時吃方案內額度，可在 Codex 內 `/status` 查剩餘量；API key 登入則依用量計費。生圖跟一般用量共用額度，Codex 說平均約是文字回合的 3–5 倍
- **agy**：Gemini 模型與「Claude and GPT」模型分兩個額度池，各有 5 小時與每週上限，用 `agy usage` 查（已在這台機器核對）。透過 agy 用 Claude 模型吃的是 agy 的池，不吃 Claude Code；倍率未公開，當作 Claude 見底時的備案，不當首選
- **Claude Code**：子代理、workflow 全部吃同一份 Claude 額度；workflow 先跑小範圍估成本
