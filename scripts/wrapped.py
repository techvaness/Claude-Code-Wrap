#!/usr/bin/env python3
"""Claude Code Wrapped: collect a year of Claude Code activity and render a story page.

Sources (all local, nothing leaves the machine):
  ~/.claude/history.jsonl          every prompt typed (long retention)
  ~/.claude/projects/**/*.jsonl    full session logs (usually only the last ~30 days)
  git repos under the scan roots   the user's own commits for the year

Usage:
  python wrapped.py --out DIR [--year 2026] [--root PATH ...] [--no-drives]
                    [--author REGEX ...] [--name "Display Name"]

Writes DIR/data.json and DIR/index.html, and prints a short summary.
"""
import argparse, collections, concurrent.futures as cf, datetime as dt, glob, json, os, re, string, subprocess, sys

HOME = os.path.expanduser("~")
CLAUDE = os.path.join(HOME, ".claude")
HERE = os.path.dirname(os.path.abspath(__file__))
SKIP_DIRS = {"node_modules", "vendor", ".venv", "venv", "$RECYCLE.BIN", "System Volume Information",
             "AppData", "Library", ".cache", "dist", "build", ".next", "target", "Windows", "Program Files",
             "Program Files (x86)", "ProgramData"}
STOP = set("""the a an to and of in on for is it this that i my me you can do with be are we as at so if or not but all
from have it's its your just will what how now please also there then they them make use want need should would like get
any one out up into was were has had by about which when here their our more some no yes only these those than don't dont
im i'm let lets let's same other new go see did does done been being thing things way still very ahead okay well etc where why what's there's
http https www com users desktop downloads documents file files folder html png jpg pasted text image's""".split())
LANG = {".ts": "TypeScript", ".tsx": "React (TSX)", ".js": "JavaScript", ".jsx": "React (JSX)", ".mjs": "JavaScript",
        ".py": "Python", ".php": "PHP", ".md": "Markdown", ".rs": "Rust", ".cs": "C#", ".go": "Go", ".java": "Java",
        ".kt": "Kotlin", ".swift": "Swift", ".sh": "Shell", ".ps1": "PowerShell", ".sql": "SQL", ".css": "CSS",
        ".scss": "CSS", ".html": "HTML", ".vue": "Vue", ".dart": "Dart", ".rb": "Ruby", ".yml": "YAML", ".yaml": "YAML",
        ".json": "JSON", ".c": "C", ".cpp": "C++", ".blade.php": "Blade"}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def norm(p):
    return os.path.normcase(os.path.normpath(p)) if p else ""


def volume_label(root):
    if os.name != "nt":
        return ""
    try:
        import ctypes
        buf = ctypes.create_unicode_buffer(261)
        ctypes.windll.kernel32.GetVolumeInformationW(ctypes.c_wchar_p(root), buf, 261, None, None, None, None, 0)
        return buf.value
    except Exception:
        return ""


def extra_drives():
    """Every mounted drive except the system one (Windows only)."""
    if os.name != "nt":
        return []
    sysd = os.environ.get("SystemDrive", "C:").upper()
    out = []
    for L in string.ascii_uppercase:
        r = f"{L}:\\"
        if f"{L}:" != sysd and os.path.isdir(r):
            out.append(r)
    return out


def project_name(path, roots):
    """First folder under the matching root, skipping a generic 'Projects' level."""
    if not path:
        return "unknown"
    n = norm(path)
    for r in sorted(roots, key=lambda x: -len(x)):
        rn = norm(r)
        if n == rn:
            return os.path.basename(path.rstrip("\\/")) or path
        if n.startswith(rn.rstrip("\\/") + os.sep):
            parts = [p for p in path[len(r.rstrip("\\/")) + 1:].replace("/", "\\").split("\\") if p]
            while len(parts) > 1 and parts[0].lower() in ("projects", "repos", "code", "src", "dev", "work"):
                parts = parts[1:]
            return parts[0] if parts else os.path.basename(r.rstrip("\\/"))
    return os.path.basename(path.rstrip("\\/")) or path


def drive_of(path, drives):
    n = norm(path)
    for d in drives:
        if n.startswith(norm(d["root"])):
            return d
    return None


# ---------------------------------------------------------------- prompts
def collect_history(year, roots, drives):
    """Prompts from history.jsonl: counts, calendar, hours, streak, projects, words."""
    hist = []
    fp = os.path.join(CLAUDE, "history.jsonl")
    if os.path.exists(fp):
        with open(fp, encoding="utf-8", errors="ignore") as f:
            for line in f:
                try:
                    h = json.loads(line)
                    t = dt.datetime.fromtimestamp(h["timestamp"] / 1000)
                except Exception:
                    continue
                if t.year == year:
                    h["_t"] = t
                    hist.append(h)
    prompts = [h for h in hist if not h.get("display", "").startswith("/")]
    if not prompts:
        raise SystemExit(f"No Claude Code prompts found for {year} in {fp}")
    prompts.sort(key=lambda h: h["_t"])
    ts = [h["_t"] for h in prompts]
    days = collections.Counter(t.date() for t in ts)
    ds = sorted(days)
    best, cur, bs, be, s = 1, 1, ds[0], ds[0], ds[0]
    for a, b in zip(ds, ds[1:]):
        if (b - a).days == 1:
            cur += 1
        else:
            cur, s = 1, b
        if cur > best:
            best, bs, be = cur, s, b
    bd, bn = days.most_common(1)[0]
    week = [0] * 7
    for t in ts:
        week[t.weekday()] += 1
    months = collections.Counter(t.month for t in ts)
    proj = collections.Counter(project_name(h.get("project"), roots) for h in prompts)
    for d in drives:
        mine = [h for h in prompts if h.get("project") and norm(h["project"]).startswith(norm(d["root"]))]
        d["prompts"] = len(mine)
        d["claudeProjects"] = sorted({project_name(h["project"], roots) for h in mine})
    short = collections.Counter(h["display"].strip().lower().rstrip(".!") for h in prompts
                                if 0 < len(h["display"].strip()) <= 14 and not h["display"].startswith("["))
    user = os.path.basename(HOME).lower()
    words = collections.Counter()
    for h in prompts:
        txt = h["display"]
        if txt.startswith("[Pasted"):
            continue
        txt = re.sub(r"https?://\S+|[A-Za-z]:\\\S*|/\S+/\S*|\S+@\S+|\[[^\]]*\]", " ", txt)
        for w in re.findall(r"[a-zA-Z][a-zA-Z']{2,}", txt.lower()):
            if w not in STOP and w != user:
                words[w] += 1
    first = prompts[0]
    first_text = next((h["display"] for h in prompts if len(h["display"].strip()) > 3), first["display"])
    return {
        "prompts": len(prompts),
        "sessions": len({h.get("sessionId") for h in hist if h.get("sessionId")}),
        "activeDays": len(days),
        "folders": len(proj),
        "first": {"date": first["_t"].date().isoformat(), "text": first_text[:120]},
        "last": ts[-1].date().isoformat(),
        "day": {d.isoformat(): n for d, n in sorted(days.items())},
        "months": [[m, months.get(m, 0)] for m in range(ts[0].month, ts[-1].month + 1)],
        "hours": [sum(1 for t in ts if t.hour == h) for h in range(24)],
        "week": [[WEEKDAYS[i], week[i]] for i in range(7)],
        "busiest": {"date": bd.isoformat(), "n": bn},
        "streak": {"n": best, "start": bs.isoformat(), "end": be.isoformat()},
        "lateNight": sum(1 for t in ts if t.hour < 5),
        "proj": proj.most_common(8),
        "chips": short.most_common(6),
        "words": words.most_common(24),
    }


# ---------------------------------------------------------------- session logs
def collect_transcripts(year, roots):
    tools = collections.Counter(); models = collections.Counter(); langs = collections.Counter()
    files = set(); sessions = {}; edits = lines = vitest = gitc = shell = replies = 0
    tag = f'"{year}-'  # cheap pre-filter: any ISO date in that year
    for fp in glob.glob(os.path.join(CLAUDE, "projects", "**", "*.jsonl"), recursive=True):
        with open(fp, encoding="utf-8", errors="ignore") as f:
            for line in f:
                if tag not in line:
                    continue
                try:
                    e = json.loads(line)
                except Exception:
                    continue
                sid, t = e.get("sessionId"), e.get("timestamp")
                if sid and t:
                    s = sessions.setdefault(sid, {"start": t, "end": t, "cwd": e.get("cwd"), "n": 0})
                    s["start"], s["end"] = min(s["start"], t), max(s["end"], t)
                    s["cwd"] = s["cwd"] or e.get("cwd")
                if e.get("type") != "assistant" or e.get("isSidechain"):
                    continue
                m = e.get("message") or {}
                replies += 1
                if sid:
                    sessions[sid]["n"] += 1
                mod = m.get("model") or ""
                if mod.startswith("claude"):
                    models[mod] += 1
                for c in m.get("content") or []:
                    if not isinstance(c, dict) or c.get("type") != "tool_use":
                        continue
                    n, inp = c.get("name", ""), c.get("input") or {}
                    tools[n] += 1
                    if n in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                        p = inp.get("file_path") or inp.get("notebook_path") or ""
                        files.add(norm(p)); edits += 1
                        ext = ".blade.php" if p.endswith(".blade.php") else os.path.splitext(p)[1].lower()
                        if ext in LANG:
                            langs[LANG[ext]] += 1
                        txt = inp.get("content") or inp.get("new_string") or ""
                        lines += txt.count("\n") + (1 if txt else 0)
                    if n in ("Bash", "PowerShell"):
                        shell += 1
                        cmd = inp.get("command") or ""
                        vitest += "vitest" in cmd or "npm test" in cmd or "pytest" in cmd or "artisan test" in cmd
                        gitc += "git commit" in cmd
    if not sessions:
        return None, []
    def hours(s):
        a = dt.datetime.fromisoformat(s["start"].replace("Z", "+00:00"))
        b = dt.datetime.fromisoformat(s["end"].replace("Z", "+00:00"))
        return round((b - a).total_seconds() / 3600, 1)
    mara = sorted(sessions.values(), key=lambda s: s["n"], reverse=True)[:5]
    top_model, top_n = (models.most_common(1) or [("", 0)])[0]
    mm = re.match(r"claude-([a-z]+)-(\d+)-(\d+)", top_model)
    recent = {
        "from": min(s["start"] for s in sessions.values())[:10],
        "to": max(s["end"] for s in sessions.values())[:10],
        "tools": sum(tools.values()), "shell": shell, "edits": edits, "files": len(files), "lines": lines,
        "tests": vitest, "gitCommits": gitc, "replies": replies,
        "lang": langs.most_common(8),
        "topModel": f"{mm.group(1).title()} {mm.group(2)}.{mm.group(3)}" if mm else top_model,
        "topShare": round(100 * top_n / max(1, sum(models.values()))),
        "topTools": tools.most_common(6),
    }
    return recent, [[project_name(s["cwd"], roots), hours(s), s["n"], s["start"][:10]] for s in mara if s["n"]]


# ---------------------------------------------------------------- git
def find_repos(root, depth=4):
    out = []
    root_depth = root.rstrip("\\/").count(os.sep)
    for dirpath, dirnames, _ in os.walk(root):
        if ".git" in dirnames:
            out.append(dirpath)
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and d != ".git" and not d.startswith(".")]
        if dirpath.count(os.sep) - root_depth >= depth:
            dirnames[:] = []
    return out


def git_author_regex(extra):
    pats = ["noreply@anthropic\\.com"] + list(extra)
    for key in ("user.name", "user.email"):
        try:
            v = subprocess.run(["git", "config", "--global", key], capture_output=True, text=True).stdout.strip()
            if v:
                pats.append(re.escape(v))
        except Exception:
            pass
    return "|".join(pats)


def git_log(repo, year, author):
    try:
        r = subprocess.run(["git", "-C", repo, "log", "--all", f"--since={year}-01-01", f"--until={year + 1}-01-01",
                            "--perl-regexp", f"--author={author}", "--format=@@%H|%ad", "--date=short", "--shortstat"],
                           capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=120)
        return repo, r.stdout
    except Exception:
        return repo, ""


def collect_git(year, roots, drives, author):
    repos = []
    for r in roots:
        repos += find_repos(r)
    repos = list(dict.fromkeys(repos))
    with cf.ThreadPoolExecutor(8) as ex:
        logs = dict(ex.map(lambda p: git_log(p, year, author), repos))
    seen, per, days = set(), {}, collections.Counter()
    for repo in repos:  # roots order: PC first, extra drives after, so mirrors on a drive are not counted twice
        c = ins = dele = 0; cur = None
        for l in logs.get(repo, "").splitlines():
            if l.startswith("@@"):
                h, d = l[2:].split("|", 1)
                cur = None if h in seen else h
                if cur:
                    seen.add(h); c += 1; days[d] += 1
            elif cur and "changed" in l:
                m = re.search(r"(\d+) insertion", l); ins += int(m.group(1)) if m else 0
                m = re.search(r"(\d+) deletion", l); dele += int(m.group(1)) if m else 0
        if c:
            per[repo] = [c, ins, dele]
    if not per:
        return None
    name = lambda p: os.path.basename(p.rstrip("\\/"))
    top = sorted(per.items(), key=lambda kv: -kv[1][0])
    for d in drives:
        mine = [(p, v) for p, v in top if norm(p).startswith(norm(d["root"]))]
        d["commits"] = sum(v[0] for _, v in mine)
        d["repos"] = len(mine)
        d["top"] = [[name(p), v[0]] for p, v in mine[:8]]
    bd = days.most_common(1)[0]
    return {"total": sum(v[0] for v in per.values()), "repos": len(per),
            "ins": sum(v[1] for v in per.values()), "del": sum(v[2] for v in per.values()),
            "bestDay": {"date": bd[0], "n": bd[1]}, "top": [[name(p), v[0]] for p, v in top[:8]]}


# ---------------------------------------------------------------- persona
def persona(d):
    peak = max(range(24), key=lambda h: d["hours"][h])
    when = "Dawn" if 3 <= peak < 9 else "Daylight" if peak < 17 else "Evening" if peak < 22 else "Midnight"
    w = dict(d["words"])
    groups = {
        "Deployer": ["deploy", "ssh", "staging", "production", "server", "push", "merge", "docker", "vps", "nginx"],
        "Debugger": ["fix", "error", "bug", "broken", "failing", "issue", "crash", "wrong", "debug"],
        "Designer": ["design", "image", "screenshot", "logo", "color", "colour", "page", "layout", "style", "font"],
        "Architect": ["plan", "architecture", "structure", "database", "schema", "api", "refactor"],
        "Tester": ["test", "tests", "coverage", "vitest", "jest", "pytest"],
    }
    kind = max(groups, key=lambda g: sum(w.get(x, 0) for x in groups[g]))
    if sum(w.get(x, 0) for x in groups[kind]) == 0:
        kind = "Builder"
    return {"title": f"The {when} {kind}", "peak": peak, "kind": kind, "when": when}


def anonymize(data):
    """Swap every project, repo and folder name for Project A, B, C... Numbers stay the same."""
    names = {}
    def alias(n):
        if n not in names:
            i = len(names)
            names[n] = "Project " + (string.ascii_uppercase[i % 26] + (str(i // 26 + 1) if i >= 26 else ""))
        return names[n]
    data["proj"] = [[alias(n), c] for n, c in data["proj"]]
    if data.get("commits"):
        data["commits"]["top"] = [[alias(n), c] for n, c in data["commits"]["top"]]
    for d in data.get("drives", []):
        d["top"] = [[alias(n), c] for n, c in d["top"]]
        d["claudeProjects"] = [alias(n) for n in d["claudeProjects"]]
    data["mara"] = [[alias(m[0])] + m[1:] for m in data.get("mara", [])]
    tokens = {t for n in names for t in re.split(r"[^a-z0-9]+", n.lower()) if len(t) > 2}
    data["words"] = [w for w in data["words"] if w[0] not in tokens]
    data["first"]["text"] = ""
    data["name"] = ""
    return data


def render(data, out):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    with open(os.path.join(HERE, "..", "assets", "template.html"), encoding="utf-8") as f:
        tpl = f.read()
    blob = json.dumps(data).replace("</", "<\\/")
    page = os.path.join(out, "index.html")
    with open(page, "w", encoding="utf-8") as f:
        f.write(tpl.replace("/*__DATA__*/null", blob).replace("__YEAR__", str(data["year"])))
    return page


def collect(a):
    roots = a.root or [p for p in (os.path.join(HOME, "Desktop"), os.path.join(HOME, "Documents"),
                                    os.path.join(HOME, "Projects"), os.path.join(HOME, "source", "repos")) if os.path.isdir(p)]
    drives = []
    for r in ([] if a.no_drives else extra_drives()):
        drives.append({"root": r, "label": volume_label(r) or r.rstrip("\\"), "commits": 0, "repos": 0, "top": [],
                       "prompts": 0, "claudeProjects": []})
        roots.append(r)
    roots.append(HOME)  # so ~ itself and odd folders still name sensibly

    print("Reading prompt history...", file=sys.stderr)
    data = collect_history(a.year, roots, drives)
    print("Reading session logs...", file=sys.stderr)
    data["recent"], data["mara"] = collect_transcripts(a.year, roots)
    data["commits"] = None
    if not a.no_git:
        print("Counting git commits...", file=sys.stderr)
        data["commits"] = collect_git(a.year, [r for r in roots if r != HOME], drives, git_author_regex(a.author))
    data["drives"] = [d for d in drives if d["commits"] or d["prompts"]]
    data["year"] = a.year
    data["asOf"] = a.as_of or dt.date.today().isoformat()
    name = a.name
    if not name:
        try:
            name = subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, text=True).stdout.strip()
        except Exception:
            pass
    data["name"] = name
    data["places"] = "this PC" + "".join(f" and the {d['label']} drive" for d in data["drives"])
    data["persona"] = persona(data)
    return data


def main(argv=None):
    global CLAUDE
    ap = argparse.ArgumentParser(description="Build a Spotify Wrapped style year-in-review of your Claude Code activity.")
    ap.add_argument("--out", required=True, help="folder for index.html and data.json")
    ap.add_argument("--year", type=int, default=dt.date.today().year)
    ap.add_argument("--root", action="append", default=[], help="folder to scan for projects and repos (repeatable)")
    ap.add_argument("--no-drives", action="store_true", help="do not add the machine's other drives (Windows)")
    ap.add_argument("--no-git", action="store_true", help="skip the git commit cards")
    ap.add_argument("--author", action="append", default=[], help="extra git author regex (repeatable)")
    ap.add_argument("--name", default="", help="name shown on the intro card (default: git user.name)")
    ap.add_argument("--anonymize", action="store_true", help="replace project and repo names with Project A, B, C")
    ap.add_argument("--claude-dir", default=CLAUDE, help="Claude Code config folder (default: ~/.claude)")
    ap.add_argument("--from-json", help="render an existing data.json instead of collecting")
    ap.add_argument("--as-of", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    CLAUDE = a.claude_dir

    if a.from_json:
        with open(a.from_json, encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = collect(a)
    if a.name:
        data["name"] = a.name
    if a.anonymize:
        data = anonymize(data)
    page = render(data, a.out)

    c = data.get("commits") or {}
    print(json.dumps({
        "out": os.path.abspath(page),
        "prompts": data["prompts"], "sessions": data["sessions"], "activeDays": data["activeDays"],
        "streak": data["streak"], "busiest": data["busiest"],
        "topProject": data["proj"][0] if data["proj"] else None,
        "commits": c.get("total"), "repos": c.get("repos"),
        "drives": [(d["label"], d["commits"], d["prompts"]) for d in data.get("drives", [])],
        "recentWindow": [data["recent"]["from"], data["recent"]["to"]] if data.get("recent") else None,
        "persona": data["persona"]["title"], "words": data["words"][:8],
    }, indent=1))
    return data


if __name__ == "__main__":
    main()
