# 模型對照表

> 最後核對：2026-12-04。新模型推出時只改這個檔案，SKILL.md 的判斷規則不用動。
>
> 更新方式：
> - Codex：讀 `~/.codex/models_cache.json`（hidden 的不要列入）
> - agy：執行 `agy models`
> - Claude：子代理用別名 `haiku` / `sonnet` / `opus` / `fable`，自動指向最新版
> - 改完跑 `python3 evals/static_check.py`，它會拿這台機器的 `codex`、`agy`、`claude`、`hc` 對照表裡的模型名稱與參數

## 等級 × 廠商

| 等級 | Claude（子代理） | Codex | agy |
|---|---|---|---|
| **輕** | `haiku` | `gpt-6-luna` low（牽涉多檔判斷用 medium） | `gemini-4-hydrogen-low` / `gemini-4-hydrogen-medium` |
| **標準** | `sonnet` | `gpt-6.2-sol` medium | `gemini-4-neon-medium` |
| **重** | `opus`；升級過一次仍不夠再 `fable`（比 Opus 高一階、最貴） | 先 `gpt-6.2-sol` high，架構取捨或難 bug 再 `gpt-6.2-astra` high | `gemini-4-neon-high` / `gemini-4-carbon-high` / `claude-opus-5-5-high` |
| **生圖** | — | Codex 內建生圖（耗額度快） | 預設模型，在指令中要求使用內建 `image-generator` |

不列入：`gpt-reserve`（hidden）、`codex-auto-review`（審核專用）、上一代與 legacy 的 Codex 模型（`gpt-6.1-sol`、`gpt-6-astra`、`gpt-6-sol`、`gpt-5.6-*`）、agy 的 Orchestrator 系列（`gemini-pro-orchestrator*`，規劃與執行分用兩個模型，未試過）。

`gpt-6.1-terra` 官方定位是視覺理解與 computer use，需要讀圖或操作畫面時才考慮，不放進等級表。

agy 的等級對應是推測，官方沒有公布排序：Hydrogen 在 Orchestrator 裡負責執行、也被拿來做指令審查，視為輕量；Carbon 與 Neon 都能當 Orchestrator 的規劃模型，視為主力；Neon 最晚加入，`gemini-4-neon-medium` 在 2026-12-02 實際跑過 `agy -p` 可用。`gemini-4-argon-*` 與 `gemini-3.8-flash-*` 已不在 `agy models` 清單內。

agy 清單裡還有沒放進表的：`gemini-4-neon-low` / `-xhigh`、`gemini-4-hydrogen-high` / `-xhigh`、`gemini-4-carbon-low` / `-medium`、`claude-sonnet-5-5-*`。需要在同一個模型上調高或調低一格時用；`xhigh` 只在重級升級後仍不夠時用。agy 另有 `--effort` 參數，但模型名稱已經帶 effort，兩個不要同時指定。

Codex 的 effort 有 `low` / `medium` / `high` / `xhigh` / `max` / `ultra`（`gpt-6-luna` 沒有 `ultra`）。`gpt-6.2-astra` 搭 `xhigh` 以上是最貴的組合，只用在重級且已升級過一次仍不夠的情況。

## 各家強項

- **Claude**：子代理交接穩、可 worktree 隔離、可中途改方向；適合需要遵守專案規則的實作
- **Codex**：有 repo、驗收條件明確的實作、除錯、測試、跨檔審查；不適合需要看畫面的視覺微調
- **agy**：單一入口有 Gemini 與 Claude、能讀圖片 / PDF / 影音、大範圍掃描快、內建生圖；主對話已是 Claude 時不必繞 agy 叫 Claude 模型

## 啟動參數

### hc 互動模式（Herdr 桌面版的終端機）

指令是 `hc`（herdr-core），不是舊的 `herdr` CLI；完整手冊 `hc --skill`。任務直接寫在啟動那一行，結尾交代回報方式。

前面的 `env PATH="$PATH"` 不能省：hc 開程式用登入環境的 PATH，看不到 nvm 裝的 `codex` 與新版 `node`。`$PATH` 和 `$HC_TERMINAL_ID` 都由你這邊的 shell 展開（所以整句用雙引號）。

```bash
# Codex（一定要 --no-daemon）
hc run --bg --name <名字> --cwd <專案> env PATH="$PATH" codex --no-daemon -m gpt-6.2-sol -c model_reasoning_effort=medium "任務。完成或卡住時用 hc send $HC_TERMINAL_ID 回報。"

# agy（模型名稱已含 effort；-i ＝帶第一句話進互動模式。這個資料夾第一次用 agy 會先跳信任提示，請使用者去按）
hc run --bg --name <名字> --cwd <專案> env PATH="$PATH" agy --model gemini-4-neon-medium -i "任務。完成或卡住時用 hc send $HC_TERMINAL_ID 回報。"

# Claude
hc run --bg --name <名字> --cwd <專案> env PATH="$PATH" claude --model sonnet "任務。完成或卡住時用 hc send $HC_TERMINAL_ID 回報。"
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
codex exec -m gpt-6.2-sol -c model_reasoning_effort=medium "任務"
agy -p "任務" --model gemini-4-hydrogen-medium --mode accept-edits
claude -p "任務" --model sonnet
```

## 額度注意

- **Codex**：ChatGPT 帳號登入時吃方案內額度，可在 Codex 內 `/status` 查剩餘量；API key 登入則依用量計費
- **agy**：據 agy 自述，透過 agy 用 Claude 模型吃的是 agy 訂閱額度，不吃 Claude Code；扣點倍率未公開，當作 Claude 見底時的備案，不當首選
- **Claude Code**：子代理、workflow 全部吃同一份 Claude 額度；workflow 先跑小範圍估成本
