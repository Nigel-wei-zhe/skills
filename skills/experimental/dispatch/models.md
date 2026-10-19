# 模型對照表

> 最後核對：2026-10-19。新模型推出時只改這個檔案，SKILL.md 的判斷規則不用動。
>
> 更新方式：
> - Codex：讀 `~/.codex/models_cache.json`（hidden 的不要列入）
> - agy：執行 `agy models`
> - Claude：子代理用別名 `haiku` / `sonnet` / `opus`，自動指向最新版

## 等級 × 廠商

| 等級 | Claude（子代理） | Codex | agy |
|---|---|---|---|
| **輕** | `haiku` | `gpt-6-luna` low（牽涉多檔判斷用 medium） | `gemini-3.8-flash-low` / `-medium` |
| **標準** | `sonnet` | `gpt-6.1-sol` medium | `gemini-4-argon-medium` |
| **重** | `opus` | 先 `gpt-6.1-sol` high，架構取捨或難 bug 再 `gpt-6-astra` high | `gemini-4-argon-high` / `claude-opus-5-5-high` |
| **生圖** | — | Codex 內建生圖（耗額度快） | 預設模型，在指令中要求使用內建 `image-generator` |

不列入：`gpt-reserve`（hidden）、`gpt-oss-120b`（需自備運行環境 / 定位不明）、`codex-auto-review`（審核專用）。

`gpt-6-astra` 搭 `xhigh` 以上是最貴的組合，只用在重級且已升級過一次仍不夠的情況。

## 各家強項

- **Claude**：子代理交接穩、可 worktree 隔離、可中途改方向；適合需要遵守專案規則的實作
- **Codex**：有 repo、驗收條件明確的實作、除錯、測試、跨檔審查；不適合需要看畫面的視覺微調
- **agy**：單一入口有 Gemini 與 Claude、能讀圖片 / PDF / 影音、大範圍掃描快、內建生圖；主對話已是 Claude 時不必繞 agy 叫 Claude 模型

## 啟動參數

### herdr 互動模式（agent 參數放在 `--` 後面）

```bash
# Codex
herdr agent start <name> --kind codex --pane <id> -- -m gpt-6.1-sol -c model_reasoning_effort=medium

# agy（模型名稱已含 effort）
herdr agent start <name> --kind agy --pane <id> -- --model gemini-4-argon-medium

# Claude
herdr agent start <name> --kind claude --pane <id> -- --model sonnet
```

### 背景非互動

```bash
codex exec -m gpt-6.1-sol -c model_reasoning_effort=medium "任務"
agy -p "任務" --model gemini-3.8-flash-medium --mode accept-edits
claude -p "任務" --model sonnet
```

## 額度注意

- **Codex**：ChatGPT 帳號登入時吃方案內額度，可在 Codex 內 `/status` 查剩餘量；API key 登入則依用量計費
- **agy**：據 agy 自述，透過 agy 用 Claude 模型吃的是 agy 訂閱額度，不吃 Claude Code；扣點倍率未公開，當作 Claude 見底時的備案，不當首選
- **Claude Code**：子代理、workflow 全部吃同一份 Claude 額度；workflow 先跑小範圍估成本
