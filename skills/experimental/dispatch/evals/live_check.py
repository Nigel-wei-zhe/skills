#!/usr/bin/env python3
"""dispatch 的實機冒煙測試：照 models.md 寫的啟動指令真的把三家開起來，給一句話的小任務，
確認「開得起來、等得到、讀得到、收得乾淨」。不靠模型判斷，結果只有過或不過。

用法：python3 evals/live_check.py [選項]
  --only codex,agy,claude   只測某幾家（預設三家都測）
  --no-hc                   不測 hc 互動模式
  --no-bg                   不測背景非互動指令
  --pits                    另外重試已知坑（Codex 的沙箱連不連得到 hc、agy 跑指令會不會跳權限）
  --cwd <資料夾>            測試用的工作資料夾（預設 ~/.cache/dispatch-smoke，固定同一個，信任只要按一次）
  --cleanup                 只收掉這支腳本先前留下的終端機，然後結束
  --timeout <秒>            每家最多等多久（預設 240）

要在 Herdr 桌面版的終端機裡跑（需要 hc）。每家花一次很小的額度。
PASS／FAIL 之外：
  NEED  需要人去按（信任資料夾、權限詢問）。信任是使用者的決定，腳本不代按；
        那個終端機會留著，按完再跑一次。
  WARN  已知坑的情況變了（可能修好了），該回頭改 SKILL.md。
結束碼：0 全過；1 有 FAIL；2 沒有 FAIL 但有 NEED。"""
import json, os, random, re, shlex, string, subprocess, sys, time

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[1:]

def opt(name, default=None):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else default

ONLY = [v.strip() for v in opt("--only", "codex,agy,claude").split(",")]
CWD = os.path.expanduser(opt("--cwd", "~/.cache/dispatch-smoke"))
TIMEOUT = int(opt("--timeout", "240"))
LABEL = "dispatch-smoke=1"
res = []

def log(tag, name, detail=""):
    res.append(tag)
    print(f"{tag:5} {name}" + (f"  — {detail}" if detail else ""), flush=True)

def sh(cmd, timeout=120, cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        return 124, e.stdout or "", "timeout"
    except FileNotFoundError:
        return 127, "", "找不到指令"

def hcj(*a, timeout=120):
    code, o, e = sh(["hc", *a, "--json"], timeout=timeout)
    try:
        return code, json.loads(o)
    except Exception:
        return code, {"_raw": (o + e).strip()}

def status_of(g):
    """hc get 的 status 是物件 {state, kind, msg, app}（hc ls 才是字串）；沒回報過是 None。"""
    st = g.get("status")
    if isinstance(st, dict):
        return st.get("state"), st.get("kind"), st.get("msg") or ""
    return st, None, ""

def mine():
    _, d = hcj("ls", "--all", "--label", LABEL)
    return d.get("terminals", [])

def close(name):
    sh(["hc", "kill", name]); sh(["hc", "rm", name])

def task():
    """答案不會出現在題目裡，才能從畫面分辨是它答的還是題目的回顯。"""
    a = "".join(random.choice(string.ascii_lowercase) for _ in range(5))
    b = "".join(random.choice(string.ascii_lowercase) for _ in range(5))
    return (f"這是連線測試。不要執行任何指令、不要讀寫檔案。把 {a} 和 {b} 兩段字直接接在一起，"
            f"中間不加任何東西，只回覆接好的那一個字。"), a + b

def doc_lines():
    """models.md 程式碼區塊裡的指令，照文件原樣拿來跑。"""
    out, inside = [], False
    for ln in open(os.path.join(root, "models.md"), encoding="utf-8").read().splitlines():
        if ln.strip().startswith("```"):
            inside = not inside
        elif inside and not ln.strip().startswith("#") and ln.strip():
            out.append(ln.strip())
    return out

def vendor_of(line):
    for v in ("codex", "agy", "claude"):
        if re.search(r"(^|\s)" + v + r"(\s|$)", line):
            return v

def argv_of(line, name, text):
    """把文件裡的指令換上測試用的名字、資料夾與任務。"""
    m = re.match(r'^(.*?)\s*"[^"]*"(.*)$', line)
    if not m:
        return None
    head, tail = m.group(1), m.group(2)
    parts = shlex.split(head.replace("<名字>", name).replace("<專案>", CWD)) + [text] + shlex.split(tail)
    return parts

def looks_like_trust(screen):
    return bool(re.search(r"trust|信任", screen, re.I))

# ---------- 前置 ----------
if sh(["hc", "--version"])[0] != 0:
    print("SKIP  沒有 hc（要在 Herdr 桌面版的終端機裡跑）"); sys.exit(0)

if "--cleanup" in args:
    left = mine()
    for t in left:
        close(t["address"])
    print(f"收掉 {len(left)} 個先前留下的測試終端機"); sys.exit(0)

os.makedirs(CWD, exist_ok=True)
note = os.path.join(CWD, "README.md")
if not os.path.exists(note):
    open(note, "w", encoding="utf-8").write("dispatch skill 的冒煙測試用資料夾，裡面沒有專案。可以整個刪掉。\n")
old = mine()
if old:
    log("WARN", "上次留下的測試終端機還在", "、".join(t.get("name") or t["address"] for t in old) + "（按完信任後可用 --cleanup 收掉）")

lines = doc_lines()
stamp = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(4))

# ---------- 一、hc 互動模式 ----------
def hc_case(v, line):
    name = f"smk-{v}-{stamp}"
    text, want = task()
    argv = argv_of(line, name, text)
    if not argv or argv[:2] != ["hc", "run"]:
        log("FAIL", f"hc {v}：看不懂 models.md 的啟動指令", line); return
    # 不往呼叫者的終端機打通知。照常掛在呼叫者底下（不加 --no-parent）：
    # 沒有上層的終端機在 Herdr 視窗裡沒有歸屬，使用者要去按信任時不好找。
    argv = argv[:2] + ["--json", "--no-notify", "--label", LABEL] + argv[2:]
    code, o, e = sh(argv, timeout=60)
    if code != 0:
        log("FAIL", f"hc {v}：開不起來", (o + e).strip()[-300:]); return
    t0 = time.time()
    status, kind, msg, sent = None, None, "", None
    while time.time() - t0 < TIMEOUT:
        hcj("wait", name, "--timeout", "30", timeout=60)
        _, g = hcj("get", name)
        (status, kind, msg), sent = status_of(g), (g.get("first_message") or {}).get("sent")
        if g.get("state") == "finished":
            _, scr, _ = sh(["hc", "read", "--lines", "40", name])
            log("FAIL", f"hc {v}：程式自己結束了（exit {g.get('exit_code')}）", scr.strip()[-300:]); close(name); return
        # 剛開機時會先回一次 idle、turn 0：那是還沒開始，不是做完（見 SKILL.md 已知坑）
        if status in ("done", "blocked", "error") or (status == "idle" and (g.get("turn") or 0) >= 1):
            break
        time.sleep(1)
    _, scr, _ = sh(["hc", "read", "--lines", "120", name])
    took = int(time.time() - t0)
    if status == "blocked":
        why = "信任這個資料夾的提示" if looks_like_trust(msg + scr) else f"權限詢問或提問（{msg or kind}）"
        log("NEED", f"hc {v}：停在{why}", f"請到終端機 {name} 去看、去按（hc attach {name}；資料夾 {CWD}），按完再跑一次；腳本不代按")
        return                                   # 留著讓使用者按
    if want in scr:
        log("PASS", f"hc {v}：開得起來、等得到、讀得到答案", f"{took} 秒")
    elif sent is False:
        log("FAIL", f"hc {v}：任務沒有送進去（啟動時被提示擋住）", scr.strip()[-300:])
        close(name); return
    else:
        log("FAIL", f"hc {v}：等到了但畫面裡沒有答案（狀態 {status}）", scr.strip()[-300:])
        close(name); return
    if "--pits" in args:
        pit(v, name)
    close(name)
    gone = not any(t.get("name") == name for t in mine())
    log("PASS" if gone else "FAIL", f"hc {v}：收尾後沒有殘留終端機")

def pit(v, name):
    """已知坑重試。只做不會改動東西的事：請它跑一次 hc ls。"""
    if v == "claude":
        return
    sh(["hc", "send", name, "請執行 hc ls 這個指令一次（只執行這一個），把它印出的第一行或錯誤訊息原樣回報。"])
    t0, status = time.time(), None
    while time.time() - t0 < 120:
        hcj("wait", name, "--timeout", "30", timeout=60)
        _, g = hcj("get", name)
        status = status_of(g)[0]
        if status in ("done", "blocked", "error"):
            break
    _, scr, _ = sh(["hc", "read", "--lines", "120", name])
    if v == "codex":
        if "Operation not permitted" in scr:
            log("PASS", "坑還在：Codex 的沙箱連不到 hc（Operation not permitted）")
        elif status == "blocked":
            log("NEED", "Codex 跑 hc 前先問了權限，這次看不出沙箱連不連得到", f"終端機 {name} 已收掉，不代按")
        elif '"terminals"' in scr or "address" in scr:
            log("WARN", "Codex 的沙箱現在連得到 hc 了", "SKILL.md「叫它回報」可以改回讓 Codex 用 hc send")
        else:
            log("WARN", "Codex 跑 hc ls 的結果看不出來", scr.strip()[-200:])
    if v == "agy":
        if status == "blocked":
            log("PASS", "坑還在：agy 執行指令前會跳權限詢問（狀態 blocked）")
        else:
            log("WARN", "agy 這次跑指令沒有停下來問權限", "探測用的是唯讀的 hc ls，hc send 可能還是會問；也可能改版了，或這台選過永久允許。要改 SKILL.md「叫它回報」前，先手動讓 agy 跑一次 hc send 確認")

if "--no-hc" not in args:
    for line in [l for l in lines if l.startswith("hc run")]:
        v = vendor_of(line)
        if v in ONLY:
            hc_case(v, line)

# ---------- 二、背景非互動 ----------
if "--no-bg" not in args:
    for line in [l for l in lines if re.match(r"(codex exec|agy -p|claude -p)\b", l)]:
        v = vendor_of(line)
        if v not in ONLY:
            continue
        text, want = task()
        argv = argv_of(line, "", text)
        if v == "codex" and sh(["git", "rev-parse", "--is-inside-work-tree"], cwd=CWD)[0] != 0:
            argv = argv[:2] + ["--skip-git-repo-check"] + argv[2:]      # 見 SKILL.md 已知坑
        t0 = time.time()
        code, o, e = sh(argv, timeout=TIMEOUT, cwd=CWD)
        if code == 0 and want in o:
            log("PASS", f"背景 {v}：{' '.join(argv[:2])} 跑得完、拿得到答案", f"{int(time.time() - t0)} 秒")
        else:
            log("FAIL", f"背景 {v}：{' '.join(argv[:2])}（exit {code}）", (e + o).strip()[-300:])

n = {k: res.count(k) for k in ("PASS", "FAIL", "NEED", "WARN")}
print(f"\n{n['PASS']} 過 / {n['FAIL']} 沒過 / {n['NEED']} 要人按 / {n['WARN']} 提醒")
sys.exit(1 if n["FAIL"] else (2 if n["NEED"] else 0))
