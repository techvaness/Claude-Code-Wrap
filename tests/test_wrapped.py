import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import wrapped  # noqa: E402

YEAR = 2026


def ms(y, m, d, h=10):
    return int(dt.datetime(y, m, d, h).timestamp() * 1000)


def fake_claude(tmp, projects_root):
    """A tiny ~/.claude with a history file and one session log."""
    cdir = os.path.join(tmp, ".claude")
    os.makedirs(os.path.join(cdir, "projects", "demo"))
    app = os.path.join(projects_root, "Projects", "Alpha")
    other = os.path.join(projects_root, "Beta")
    rows = [
        ("login", app, ms(YEAR, 3, 1, 8)),
        ("/model", app, ms(YEAR, 3, 1, 8)),
        ("deploy the api to staging", app, ms(YEAR, 3, 2, 8)),
        ("go ahead", app, ms(YEAR, 3, 3, 8)),
        ("go ahead", other, ms(YEAR, 3, 3, 9)),
        ("yes go ahead", other, ms(YEAR, 3, 10, 22)),
        ("ssh into the server and deploy", other, ms(YEAR, 4, 2, 7)),
        ("last year, ignored", app, ms(YEAR - 1, 12, 31, 7)),
    ]
    with open(os.path.join(cdir, "history.jsonl"), "w", encoding="utf-8") as f:
        for i, (text, proj, t) in enumerate(rows):
            f.write(json.dumps({"display": text, "pastedContents": {}, "timestamp": t,
                                "project": proj, "sessionId": f"s{i % 3}"}) + "\n")
    log = [
        {"type": "user", "timestamp": f"{YEAR}-03-02T08:00:00Z", "sessionId": "s1", "cwd": app},
        {"type": "assistant", "timestamp": f"{YEAR}-03-02T08:00:05Z", "sessionId": "s1",
         "message": {"model": "claude-opus-5-5", "content": [
             {"type": "tool_use", "name": "Write", "input": {"file_path": os.path.join(app, "a.ts"), "content": "x\ny\n"}},
             {"type": "tool_use", "name": "Bash", "input": {"command": "npx vitest run && git commit -m x"}}]}},
        {"type": "assistant", "timestamp": f"{YEAR}-03-02T10:00:00Z", "sessionId": "s1",
         "message": {"model": "claude-opus-5-5", "content": [
             {"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(app, "b.py"), "new_string": "z"}}]}},
    ]
    with open(os.path.join(cdir, "projects", "demo", "s1.jsonl"), "w", encoding="utf-8") as f:
        for e in log:
            f.write(json.dumps(e) + "\n")
    return cdir


def git(repo, *args, env=None):
    subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True, env=env)


class Units(unittest.TestCase):
    def test_project_name_skips_generic_level(self):
        root = os.path.join("C:" + os.sep, "work") if os.name == "nt" else "/work"
        self.assertEqual(wrapped.project_name(os.path.join(root, "Projects", "Alpha", "src"), [root]), "Alpha")
        self.assertEqual(wrapped.project_name(os.path.join(root, "Beta"), [root]), "Beta")
        self.assertEqual(wrapped.project_name("", [root]), "unknown")

    def test_persona_from_hours_and_words(self):
        hours = [0] * 24
        hours[6] = 10
        p = wrapped.persona({"hours": hours, "words": [["deploy", 9], ["fix", 2]]})
        self.assertEqual(p["title"], "The Dawn Deployer")
        hours = [0] * 24
        hours[23] = 5
        self.assertEqual(wrapped.persona({"hours": hours, "words": []})["title"], "The Midnight Builder")

    def test_anonymize_hides_names_and_keeps_numbers(self):
        data = {"proj": [["Acme Shop", 40], ["Zed", 3]], "commits": {"top": [["Acme Shop", 9]]},
                "drives": [{"top": [["Zed", 1]], "claudeProjects": ["Zed"]}],
                "mara": [["Acme Shop", 4.5, 120, "2026-03-02"]], "words": [["acme", 5], ["deploy", 4]],
                "first": {"text": "secret plan"}, "name": "Someone"}
        out = wrapped.anonymize(data)
        self.assertEqual(out["proj"], [["Project A", 40], ["Project B", 3]])
        self.assertEqual(out["commits"]["top"], [["Project A", 9]])
        self.assertEqual(out["drives"][0]["claudeProjects"], ["Project B"])
        self.assertEqual(out["mara"][0][0], "Project A")
        self.assertEqual(out["words"], [["deploy", 4]])
        self.assertEqual((out["first"]["text"], out["name"]), ("", ""))


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(os.path.join(self.work, "Projects", "Alpha"))
        os.makedirs(os.path.join(self.work, "Beta"))
        self.cdir = fake_claude(self.tmp, self.work)
        repo = os.path.join(self.work, "Projects", "Alpha")
        env = dict(os.environ, GIT_AUTHOR_NAME="Wrap Tester", GIT_AUTHOR_EMAIL="tester@example.com",
                   GIT_COMMITTER_NAME="Wrap Tester", GIT_COMMITTER_EMAIL="tester@example.com")
        git(repo, "init", "-q")
        for i, day in enumerate(["2026-03-02", "2026-03-02", "2026-04-01"]):
            with open(os.path.join(repo, f"f{i}.txt"), "w") as f:
                f.write("a\nb\n")
            git(repo, "add", ".")
            e = dict(env, GIT_AUTHOR_DATE=f"{day}T12:00:00", GIT_COMMITTER_DATE=f"{day}T12:00:00")
            git(repo, "commit", "-q", "-m", f"c{i}", env=e)
        other = dict(env, GIT_AUTHOR_NAME="Somebody Else", GIT_AUTHOR_EMAIL="else@example.com",
                     GIT_AUTHOR_DATE="2026-03-05T12:00:00", GIT_COMMITTER_DATE="2026-03-05T12:00:00")
        with open(os.path.join(repo, "theirs.txt"), "w") as f:
            f.write("x\n")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "not mine", env=other)
        self.out = os.path.join(self.tmp, "out")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_main(self, *extra):
        return wrapped.main(["--out", self.out, "--year", str(YEAR), "--root", self.work, "--no-drives",
                             "--claude-dir", self.cdir, "--author", "tester@example\\.com", "--name", "Tester",
                             "--as-of", f"{YEAR}-04-02", *extra])

    def test_collects_the_year(self):
        d = self.run_main()
        self.assertEqual(d["prompts"], 6)  # slash commands and last year's prompt are left out
        self.assertEqual(d["activeDays"], 5)
        self.assertEqual(d["streak"]["n"], 3)
        self.assertEqual(d["streak"]["start"], f"{YEAR}-03-01")
        self.assertEqual(dict(d["proj"]), {"Alpha": 3, "Beta": 3})
        self.assertEqual(list(d["chips"][0]), ["go ahead", 2])
        self.assertEqual(d["hours"][8], 3)
        self.assertEqual(d["commits"]["total"], 3)  # the other author's commit is not counted
        self.assertEqual(d["commits"]["bestDay"], {"date": f"{YEAR}-03-02", "n": 2})
        self.assertEqual(d["commits"]["ins"], 6)
        r = d["recent"]
        self.assertEqual((r["tools"], r["edits"], r["files"], r["shell"], r["tests"], r["gitCommits"]), (3, 2, 2, 1, 1, 1))
        self.assertEqual(r["topModel"], "Opus 5.5")
        self.assertEqual(d["mara"][0][:3], ["Alpha", 2.0, 2])
        self.assertEqual(d["persona"]["title"], "The Dawn Deployer")

    def test_page_embeds_data_and_is_valid_js(self):
        self.run_main("--anonymize")
        with open(os.path.join(self.out, "index.html"), encoding="utf-8") as f:
            html = f.read()
        self.assertNotIn("/*__DATA__*/null", html)
        self.assertNotIn("__YEAR__", html)
        self.assertNotIn("Alpha", html)
        self.assertIn("Project A", html)
        self.assertIn('id="save"', html)  # share image button
        self.assertIn("https://github.com/techvaness/Claude-Code-Wrap", html)  # link back on the last card
        if shutil.which("node"):
            js = re.search(r"<script>\n(.*)</script>", html, re.S).group(1)
            p = os.path.join(self.tmp, "page.js")
            with open(p, "w", encoding="utf-8") as f:
                f.write(js)
            subprocess.run(["node", "--check", p], check=True)

    def test_render_from_json_round_trip(self):
        self.run_main()
        again = os.path.join(self.tmp, "again")
        d = wrapped.main(["--out", again, "--from-json", os.path.join(self.out, "data.json")])
        self.assertEqual(d["prompts"], 6)
        self.assertTrue(os.path.exists(os.path.join(again, "index.html")))

    def test_no_prompts_for_year_fails_clearly(self):
        with self.assertRaises(SystemExit) as e:
            wrapped.main(["--out", self.out, "--year", "1999", "--root", self.work, "--no-drives",
                          "--claude-dir", self.cdir, "--no-git"])
        self.assertIn("No Claude Code prompts", str(e.exception))


class NoDashes(unittest.TestCase):
    def test_no_em_or_en_dashes_in_sources(self):
        for dirpath, _, files in os.walk(ROOT):
            if ".git" in dirpath:
                continue
            for n in files:
                if n.endswith((".py", ".html", ".md", ".yml", ".json")):
                    with open(os.path.join(dirpath, n), encoding="utf-8") as f:
                        txt = f.read()
                    self.assertFalse(chr(0x2014) in txt or chr(0x2013) in txt, n)


if __name__ == "__main__":
    unittest.main()
