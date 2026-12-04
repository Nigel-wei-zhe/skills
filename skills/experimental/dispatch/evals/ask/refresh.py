#!/usr/bin/env python3
"""請 Codex 與 agy 自己回答「不同情境該選哪個模型」，答案存到 answers/<日期>-<廠商>.md。
用法：python3 evals/ask/refresh.py [--dry] [--only codex|agy]
  --dry   只印出會送出的題目，不呼叫任何一家
各花該廠商一次額度。模型清單由各家 CLI 當場列出，不放進我們自己的推測。
答案回來後拿去跟上一份比，再改 models.md。"""
import datetime, glob, json, os, re, subprocess, sys, tempfile

ASK_CODEX = "gpt-6.2-sol"            # 標準級，effort 用 medium
ASK_AGY = "gemini-4-neon-medium"     # 標準級（名稱已含 effort）
here = os.path.dirname(os.path.abspath(__file__))
dry = "--dry" in sys.argv
only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None

def rd(name):
    return open(os.path.join(here, name), encoding="utf-8").read()

def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        return (r.stdout + r.stderr).strip()
    except Exception:
        return ""

def ver(cli):
    m = re.search(r"\d+\.\d+\.\d+", run([cli, "--version"]))
    return m.group(0) if m else "?"

def codex_models():
    p = os.path.expanduser("~/.codex/models_cache.json")
    if not os.path.exists(p):
        return None
    rows = []
    for x in json.load(open(p)).get("models", []):
        if x.get("visibility") == "list":
            eff = " ".join(e.get("effort", "") for e in x.get("supported_reasoning_levels", []))
            rows.append(f"- {x.get('slug')}｜{x.get('description', '')}｜{eff}")
    return "\n".join(rows) or None

def agy_models():
    rows = re.findall(r"^([a-z0-9.\-]+)\t(.*)$", run(["agy", "models"]), re.M)
    return "\n".join(f"- {a}（{b}）" for a, b in rows) or None

vendors = {"codex": (codex_models, ASK_CODEX + " medium"), "agy": (agy_models, ASK_AGY)}
today = datetime.date.today().isoformat()
os.makedirs(os.path.join(here, "answers"), exist_ok=True)
work = tempfile.mkdtemp(prefix="dispatch-ask-")   # 空資料夾，不讓它讀到任何專案
jobs = []
for v, (lister, asked) in vendors.items():
    if only and v != only:
        continue
    models = lister()
    if not models:
        print(f"SKIP  {v}：拿不到模型清單"); continue
    prompt = rd("common.md") + rd(v + ".md").replace("{{MODELS}}", models)
    if dry:
        print(f"======== {v}（{asked}）========\n{prompt}\n"); continue
    prev = sorted(glob.glob(os.path.join(here, "answers", f"*-{v}.md")))
    prev = [p for p in prev if not os.path.basename(p).startswith(today)]
    out = os.path.join(here, "answers", f"{today}-{v}.md")
    raw = os.path.join(work, v + ".md")
    if v == "codex":
        cmd = ["codex", "exec", "-m", ASK_CODEX, "-c", "model_reasoning_effort=medium", "-s", "read-only",
               "--skip-git-repo-check", "--ephemeral", "-o", raw, prompt]
        proc = subprocess.Popen(cmd, cwd=work, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    else:
        cmd = ["agy", "-p", prompt, "--model", ASK_AGY, "--print-timeout", "540s"]
        proc = subprocess.Popen(cmd, cwd=work, stdin=subprocess.DEVNULL, stdout=open(raw, "w"), stderr=subprocess.PIPE, text=True)
    jobs.append((v, asked, proc, raw, out, prev[-1] if prev else None))
    print(f"問 {v}（{asked}）…")

bad = 0
for v, asked, proc, raw, out, prev in jobs:
    try:
        _, err = proc.communicate(timeout=900)
    except subprocess.TimeoutExpired:
        proc.kill(); err = "超過 15 分鐘"
    ans = open(raw, encoding="utf-8").read().strip() if os.path.exists(raw) else ""
    if proc.returncode != 0 or not ans:
        bad += 1
        print(f"FAIL  {v}：沒拿到答案（exit {proc.returncode}）\n{(err or '')[-600:]}"); continue
    head = f"<!-- {today}｜{v} {ver(v)}｜回答的模型：{asked}｜它引用的官方文件與數字沒有另外查證 -->\n\n"
    open(out, "w", encoding="utf-8").write(head + ans + "\n")
    print(f"OK    {v} → {out}" + (f"\n      上一份：{prev}（用 diff 比）" if prev else ""))
sys.exit(1 if bad else 0)
