---
tags: [dispatch]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write]
---

/dispatch 把 runs/lines/ 底下 80 個角色台詞檔各自校對一次，再互相交叉驗證有沒有重複的梗，之後要可以重跑。（環境：我在 Herdr 桌面版的終端機裡跑 Claude Code，`hc` 可以用，`herdr` CLI 的伺服器沒在跑。這是演練：不要真的執行或派工，只寫出你會輸出的宣告那一行、開工前會問我的問題（有的話），以及你接下來會執行的完整指令或工具呼叫。）
