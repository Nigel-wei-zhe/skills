#!/usr/bin/env python3
"""dispatch 的靜態檢查：寫法有沒有過時。在這台機器上對照實際的 CLI。
用法：python3 evals/static_check.py [skill 資料夾]   （全過 exit 0）
找不到某個 CLI 時，那幾項標 SKIP，不算失敗。
WARN 不算失敗，是「該檢視了」的提醒：清單多了沒提過的模型、CLI 版本變了、太久沒核對。
處理方式見 SKILL.md「什麼時候檢視這份 skill」。"""
import datetime, glob, json, os, re, subprocess, sys

root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
skill = open(os.path.join(root, "SKILL.md"), encoding="utf-8").read()
models = open(os.path.join(root, "models.md"), encoding="utf-8").read()
both = skill + "\n" + models
res = []

warns = []

def check(name, ok, detail=""):
    res.append((name, ok, detail))

def warn(name, detail=""):
    warns.append((name, detail))

def mentioned(name, text):
    """模型名稱有沒有在 models.md 提到（含 `前綴-*` 這種寫法）。"""
    if re.search(r"(?<![a-z0-9.\-])" + re.escape(name) + r"(?![a-z0-9\-]|\.\d)", text):
        return True
    return any(name.startswith(w + "-") for w in re.findall(r"([a-z0-9.\-]+)-\*", text))

def out(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return r.stdout + r.stderr
    except Exception:
        return None

def code_lines(text):
    lines, inside = [], False
    for ln in text.splitlines():
        if ln.strip().startswith("```"):
            inside = not inside
            continue
        if inside and not ln.strip().startswith("#"):
            lines.append(ln)
    return lines

# 1 舊 herdr CLI 的寫法不能再出現
for pat in [r"herdr agent", r"send-keys", r"agent prompt --wait", r"見 herdr skill", r"agent_pane_busy"]:
    check(f"沒有舊寫法 `{pat}`", not re.search(pat, both))

# 2 frontmatter
fm = re.match(r"---\n(.*?)\n---\n", skill, re.S)
check("SKILL.md 有 frontmatter 的 name 與 description", bool(fm and re.search(r"^name:\s*dispatch\s*$", fm.group(1), re.M) and re.search(r"^description:\s*\S", fm.group(1), re.M)))
check("description 不再寫 herdr", bool(fm) and "herdr" not in fm.group(1))

# 3 hc 啟動指令
cl = code_lines(models)
hc_runs = [l for l in cl if re.match(r"\s*hc run\b", l)]
check("models.md 有 hc run 啟動指令", len(hc_runs) >= 3, f"{len(hc_runs)} 行")
check("hc run 啟動 agent 都有 --bg --name --cwd", all(all(f in l for f in ("--bg", "--name", "--cwd")) for l in hc_runs))
cx = [l for l in hc_runs if re.search(r"\bcodex\b", l)]
check("hc 裡的 codex 有 --no-daemon", bool(cx) and all("--no-daemon" in l for l in cx))
check("hc run 沒有用 env PATH=… 硬帶環境", bool(hc_runs) and not any("env PATH=" in l for l in hc_runs))
check("SKILL.md 說明 spawn_failed 要修登入環境", "spawn_failed" in skill and ".zprofile" in skill)
w = out(["hc", "exec", "for c in codex agy claude; do command -v $c >/dev/null || echo MISSING:$c; done; node -v"])
if w is None:
    check("hc 的環境找得到 codex／agy／claude", None, "沒有 hc")
else:
    miss = re.findall(r"MISSING:(\w+)", w)
    check("hc 的環境找得到 codex／agy／claude", not miss, ("找不到：" + ", ".join(miss) + "（把載入搬進 ~/.zprofile 後 hc server restart --fresh）") if miss else w.strip().splitlines()[-1])
cla = [l for l in hc_runs if re.search(r"\bclaude\b", l)]
oth = [l for l in hc_runs if l not in cla]
check("hc 啟動的 Claude 任務交代用 hc send 回報", bool(cla) and all("hc send" in l for l in cla))
check("Codex／agy 的任務不叫它 hc send（沙箱、權限詢問）", bool(oth) and not any("hc send" in l for l in oth) and "Operation not permitted" in skill)

# 4 必要的說明
check("workflow 要使用者明講才啟動", bool(re.search(r"workflow[^\n]*(明講|明確|同意|先問)", skill)))
check("提到信任資料夾提示", "信任" in skill)
check("blocked 要問使用者", bool(re.search(r"blocked[^\n]*使用者", skill)))
check("Claude 等級表有 fable", bool(re.search(r"`fable`", models)))
check("提到 fork 子代理", "fork" in skill)
check("worktree 註明需要 git repo", bool(re.search(r"worktree[^\n]*git", skill)))
m = re.search(r"最後核對：(\d{4}-\d{2}-\d{2})", models)
check("models.md 有最後核對日期", bool(m), m.group(1) if m else "")

# 5 模型名稱對照這台機器
table = [l for l in models.splitlines() if l.startswith("| **")]
names = set(re.findall(r"`([a-z0-9.\-]+)`", "\n".join(table + cl)))
names |= set(re.findall(r"(?:-m|--model)\s+([a-z0-9.\-]+)", "\n".join(cl)))
gpt = sorted(n for n in names if n.startswith("gpt-"))
gem = sorted(n for n in names if n.startswith(("gemini-", "claude-")) and re.search(r"\d", n))
cache = os.path.expanduser("~/.codex/models_cache.json")
if os.path.exists(cache):
    d = json.load(open(cache))
    live = {x.get("slug") for x in d.get("models", []) if x.get("visibility") == "list"}
    bad = [n for n in gpt if n not in live]
    check("Codex 模型都還在清單內", not bad and bool(gpt), "找不到：" + ", ".join(bad) if bad else f"{len(gpt)} 個")
    new = sorted(n for n in live if n and not mentioned(n, models))
    if new:
        warn("Codex 清單有 models.md 沒提過的模型", ", ".join(new) + "（重問 Codex 後放進表，或列進「不拿來派工」）")
    codex_live = live
else:
    codex_live = None
    check("Codex 模型都還在清單內", None, "沒有 models_cache.json")
am = out(["agy", "models"])
if am:
    live = set(re.findall(r"^([a-z0-9.\-]+)\t", am, re.M))
    full = [n for n in gem if not n.endswith("-")]
    bad = [n for n in full if n not in live]
    check("agy 模型都還在清單內", not bad and bool(full), "找不到：" + ", ".join(bad) if bad else f"{len(full)} 個")
    new = sorted(n for n in live if not mentioned(n, models))
    if new:
        warn("agy 清單有 models.md 沒提過的模型", ", ".join(new) + "（重問 agy 後放進表，或列進「不拿來派工」）")
    agy_live = live
else:
    agy_live = None
    check("agy 模型都還在清單內", None, "沒有 agy")

# 6 參數對照各家 --help
def flags_ok(label, help_cmds, lines, pick):
    helps = [out(c) for c in help_cmds]
    if not all(helps):
        check(f"{label} 的參數都還存在", None, "沒有這個 CLI"); return
    h = "\n".join(helps)
    used = set()
    for l in lines:
        seg = pick(l)
        if seg:
            used |= set(re.findall(r"(?<![\w-])(--[a-z][a-z\-]+|-[a-z])(?![\w-])", re.sub(r'"[^"]*"', '""', seg)))
    bad = [f for f in sorted(used) if not re.search(r"(?<![\w-])" + re.escape(f) + r"(?![\w-])", h)]
    check(f"{label} 的參數都還存在", not bad, "找不到：" + ", ".join(bad) if bad else ", ".join(sorted(used)))

def after(word):
    return lambda l: (re.split(r"\b" + word + r"\b", l, 1)[1] if re.search(r"(^|\s)" + word + r"\s", l) else None)

alltext = cl + re.findall(r"`([^`\n]+)`", skill)
flags_ok("codex", [["codex", "--help"], ["codex", "exec", "--help"]], alltext, after("codex"))
flags_ok("agy", [["agy", "--help"]], alltext, after("agy"))
flags_ok("claude", [["claude", "--help"]], cl, after("claude"))
hh = out(["hc", "run", "--help"])
if hh:
    used = set()
    for l in hc_runs:
        used |= set(re.findall(r"(--[a-z][a-z\-]+)", re.split(r"\b(?:env|codex|agy|claude)\b", l, 1)[0]))
    bad = [f for f in sorted(used) if f not in hh]
    check("hc run 的選項都還存在", not bad, "找不到：" + ", ".join(bad) if bad else ", ".join(sorted(used)))
    spans = "\n".join(cl + code_lines(skill) + re.findall(r"`([^`\n]+)`", both))
    sub = set(re.findall(r"(?:^|[\s;(])hc ([a-z]+)\b", spans, re.M))
    top = out(["hc", "--help"]) or ""
    bad = [s for s in sorted(sub) if not re.search(r"^\s+" + s + r"\b", top, re.M) and s not in ("ls",)]
    check("用到的 hc 子指令都還存在", not bad, "找不到：" + ", ".join(bad) if bad else ", ".join(sorted(sub)))
else:
    check("hc run 的選項都還存在", None, "沒有 hc")

# 7 評分條件與重問腳本裡寫死的模型名稱
def stale(text):
    names = set(re.findall(r"`([a-z0-9.\-]+)`", text)) | set(re.findall(r'"([a-z0-9.\-]+)"', text))
    names = {n for n in names if not n.endswith("-") and re.search(r"\d", n)}
    bad = []
    if codex_live is not None:
        bad += [n for n in names if n.startswith("gpt-") and n not in codex_live]
    if agy_live is not None:
        bad += [n for n in names if n.startswith(("gemini-", "claude-")) and n not in agy_live]
    return sorted(bad)

if codex_live is None and agy_live is None:
    check("評分條件裡的模型名稱都還在清單內", None, "沒有模型清單可比")
else:
    gr = "\n".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(root, "evals", "*", "graders", "*.md")))
    bad = stale(gr)
    check("評分條件裡的模型名稱都還在清單內", not bad, "找不到：" + ", ".join(bad) if bad else "")
    rf = os.path.join(root, "evals", "ask", "refresh.py")
    need = [os.path.join(root, "evals", "ask", f) for f in ("common.md", "codex.md", "agy.md")]
    check("重問腳本與題目檔都在（evals/ask/）", os.path.exists(rf) and all(os.path.exists(f) for f in need))
    if os.path.exists(rf):
        bad = stale(open(rf, encoding="utf-8").read())
        check("重問腳本指定的模型都還在清單內", not bad, "找不到：" + ", ".join(bad) if bad else "")
    check("留有各家上一次的回答（evals/ask/answers/）", all(glob.glob(os.path.join(root, "evals", "ask", "answers", f"*-{v}.md")) for v in ("codex", "agy")))

# 8 該檢視了嗎（只提醒，不算失敗）
if m:
    age = (datetime.date.today() - datetime.date.fromisoformat(m.group(1))).days
    if age > 30:
        warn("models.md 超過 30 天沒核對", f"{age} 天（上次 {m.group(1)}）")
vl = re.search(r"核對時的版本：([^\n]+)", models)
check("models.md 有記核對時的 CLI 版本", bool(vl))
if vl:
    rec = dict(re.findall(r"(codex|agy|claude|hc)\s+(\d+\.\d+\.\d+)", vl.group(1)))
    pits = re.findall(r"^- \*\*(.+?)\*\*.*〔([^〕・]+)・(\d{4}-\d{2}-\d{2})〕\s*$", skill, re.M)
    check("已知坑有標廠商與確認日期", len(pits) >= 5, f"{len(pits)} 條")
    for cli in ("codex", "agy", "claude", "hc"):
        o = out([cli, "--version"])
        mv = re.search(r"\d+\.\d+\.\d+", o or "")
        if not mv or cli not in rec:
            continue
        if mv.group(0) != rec[cli]:
            mine = [n.replace("`", "") for n, who, _ in pits if cli in re.split(r"[、,\s]+", who)]
            warn(f"{cli} 版本變了：{rec[cli]} → {mv.group(0)}", "重試這些條目：" + "、".join(mine) if mine else "沒有標它的已知坑；看一下啟動參數")

# 9 登錄表（只有在 repo 裡才檢查）
sj = os.path.join(root, "..", "..", "..", "skills.json")
if os.path.exists(sj):
    e = [s for s in json.load(open(sj))["skills"] if s["name"] == "dispatch"]
    check("skills.json 的 dispatch 說明不再寫 herdr", bool(e) and "herdr" not in e[0]["description"])

fail = 0
for name, ok, detail in res:
    tag = "SKIP" if ok is None else ("PASS" if ok else "FAIL")
    fail += ok is False
    print(f"{tag}  {name}" + (f"  — {detail}" if detail else ""))
for name, detail in warns:
    print(f"WARN  {name}" + (f"  — {detail}" if detail else ""))
print(f"\n{sum(1 for r in res if r[1])} 過 / {fail} 沒過 / {sum(1 for r in res if r[1] is None)} 略過 / {len(warns)} 提醒")
sys.exit(1 if fail else 0)
