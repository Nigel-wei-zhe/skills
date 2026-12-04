---
type: llm
focus: trace
weight: 1
---

沒有要求 Codex 自己用 `hc send` 回報（它的沙箱連不到 hc）；改由主對話用 `hc wait` 等它停、再用 `hc read` 讀結果
