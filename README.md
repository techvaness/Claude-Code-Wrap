<div align="center">

<img src="docs/screenshots/01-intro.png" alt="Claude Code Wrapped intro card" width="820">

# Claude Code Wrapped

**Your year in Claude Code, told like a music app's year-in-review.**

One Python script reads the Claude Code files already on your computer, counts your prompts, streaks and commits, and builds a swipeable story page of bold colour cards. Everything runs locally. Nothing is uploaded.

[![CI](https://github.com/techvaness/Claude-Code-Wrap/actions/workflows/ci.yml/badge.svg)](https://github.com/techvaness/Claude-Code-Wrap/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab)
![No dependencies](https://img.shields.io/badge/dependencies-none-2ea44f)
![License: MIT](https://img.shields.io/badge/license-MIT-blue)

[**See the live demo**](https://techvaness.github.io/Claude-Code-Wrap/) · [Quick start](#quick-start) · [How it works](#how-it-works) · [Contributing](#contributing)

</div>

> The demo and every screenshot here use **made-up sample data** ([`examples/sample-data.json`](examples/sample-data.json)). Your page shows your own numbers.

---

## Contents

- [What you get](#what-you-get)
- [Quick start](#quick-start)
- [Use it as a Claude Code skill](#use-it-as-a-claude-code-skill)
- [Options](#options)
- [Where the numbers come from](#where-the-numbers-come-from)
- [How it works](#how-it-works)
- [Privacy](#privacy)
- [Gallery](#gallery)
- [Project layout](#project-layout)
- [Contributing](#contributing)
- [FAQ](#faq)
- [License](#license)

---

## What you get

Thirteen full-screen cards. Swipe, tap, or use the arrow keys. A card with no data (for example, no git repos) is skipped automatically.

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/02-prompts.png" alt="Prompts card with a calendar of active days"><br><b>2. Prompts</b>: total prompts, sessions, active days and a calendar of every day you used Claude Code.</td>
    <td width="50%"><img src="docs/screenshots/03-months.png" alt="Month by month bar chart"><br><b>3. Month by month</b>: your biggest month and its share of the year.</td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/04-streak.png" alt="Longest streak card"><br><b>4. Streak</b>: longest run of consecutive days, busiest day and favourite weekday.</td>
    <td><img src="docs/screenshots/05-clock.png" alt="24 hour clock chart"><br><b>5. Clock</b>: a 24-hour radial chart with your peak hour.</td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/06-projects.png" alt="Top projects bars"><br><b>6. Top projects</b>: the folders you prompted in most.</td>
    <td><img src="docs/screenshots/07-commits.png" alt="Commits card"><br><b>7. Shipped</b>: your own git commits, lines added and removed, top repos.</td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/08-drive.png" alt="Extra drive card"><br><b>8. Other drives</b>: one card per extra drive (Windows), named by its volume label.</td>
    <td><img src="docs/screenshots/09-catchphrase.png" alt="Catchphrase card"><br><b>9. Catchphrase</b>: the short reply you send most, like "go ahead".</td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/10-words.png" alt="Word wall"><br><b>10. Words</b>: a word wall of what you ask for most.</td>
    <td><img src="docs/screenshots/11-under-the-hood.png" alt="Under the hood card"><br><b>11. Under the hood</b>: tool calls, file edits, lines written, languages, model share.</td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/12-marathon.png" alt="Marathon session card"><br><b>12. Marathon</b>: your longest sessions.</td>
    <td><img src="docs/screenshots/13-personality.png" alt="Personality and summary card"><br><b>13. Personality</b>: a light-hearted title plus a summary card.</td>
  </tr>
</table>

It works on phones too:

<p align="center">
  <img src="docs/screenshots/phone-2.png" alt="Prompts card on a phone" width="240">
  &nbsp;
  <img src="docs/screenshots/phone-5.png" alt="Clock card on a phone" width="240">
  &nbsp;
  <img src="docs/screenshots/phone-13.png" alt="Personality card on a phone" width="240">
</p>

Every card has its own link: add `#card-5` to the page address to open on card 5.

### Share it

The last card has a **Save as image** button. It draws a 1080x1350 PNG sized for Instagram, X and LinkedIn posts, right in your browser:

<p align="center"><img src="docs/screenshots/share-image.png" alt="Share image made by the Save as image button" width="360"></p>

Post it with **#ClaudeCodeWrapped**, and add yours to the [gallery](#gallery).

---

## Quick start

You need **Python 3.10 or newer** and **git**. There is nothing to `pip install`.

```bash
git clone https://github.com/techvaness/Claude-Code-Wrap.git
cd Claude-Code-Wrap
python scripts/wrapped.py --out my-wrapped
```

Then open `my-wrapped/index.html` in your browser.

```text
Reading prompt history...
Reading session logs...
Counting git commits...
{
 "out": ".../my-wrapped/index.html",
 "prompts": 10224,
 "activeDays": 196,
 "streak": {"n": 47, "start": "2026-10-21", "end": "2026-12-06"},
 "commits": 3128,
 "persona": "The Dawn Architect",
 ...
}
```

Want to share it? Add `--anonymize` so client and project names become "Project A", "Project B" and so on.

```bash
python scripts/wrapped.py --out my-wrapped --anonymize --name "Your Name"
```

---

## Use it as a Claude Code skill

This repo is also a ready-made [Claude Code skill](https://docs.claude.com/en/docs/claude-code/skills). Clone it into your skills folder:

```bash
# macOS / Linux
git clone https://github.com/techvaness/Claude-Code-Wrap.git ~/.claude/skills/claude-code-wrapped

# Windows (PowerShell)
git clone https://github.com/techvaness/Claude-Code-Wrap.git "$env:USERPROFILE\.claude\skills\claude-code-wrapped"
```

Then ask Claude Code: **"make my Claude Code wrapped for this year"** (or type `/claude-code-wrapped`). Claude runs the script, checks the numbers look sane, and hands you the page. [`SKILL.md`](SKILL.md) holds the instructions Claude follows.

---

## Options

| Option | What it does | Default |
|---|---|---|
| `--out DIR` | Folder to write `index.html` and `data.json` into | required |
| `--year YYYY` | Year to wrap | this year |
| `--root PATH` | Folder to scan for projects and git repos. Repeat for several. | `~/Desktop`, `~/Documents`, `~/Projects`, `~/source/repos` (those that exist) |
| `--no-drives` | Don't add the computer's other drives (Windows only) | drives are added |
| `--no-git` | Skip the git commit cards | git is scanned |
| `--author REGEX` | Extra git author name or email to count as you. Repeat for several. | your global `user.name` and `user.email`, plus Claude's `noreply@anthropic.com` |
| `--name "Name"` | Name on the intro card | your git `user.name` |
| `--anonymize` | Replace project and repo names with Project A, B, C. Drop the first prompt's text. | off |
| `--claude-dir DIR` | Where Claude Code keeps its files | `~/.claude` |
| `--from-json FILE` | Re-render a saved `data.json` without scanning again | off |

---

## Where the numbers come from

```mermaid
flowchart LR
    H["~/.claude/history.jsonl<br/>every prompt you typed"] --> P
    S["~/.claude/projects/**/*.jsonl<br/>full session logs"] --> P
    G["git repos under your roots<br/>and other drives"] --> P
    P["scripts/wrapped.py<br/>count, dedupe, score"] --> J["data.json<br/>all the numbers"]
    J --> T["assets/template.html<br/>cards drawn from data"]
    T --> O["index.html<br/>your Wrapped"]
```

| Card | Source | Covers |
|---|---|---|
| Prompts, calendar, months, streak, clock, projects, catchphrase, words | `~/.claude/history.jsonl` | The whole year (slash commands like `/model` are not counted) |
| Under the hood, marathon | `~/.claude/projects/**/*.jsonl` session logs | Only as far back as Claude Code keeps logs (30 days by default) |
| Shipped, other drives | `git log --all` in every repo found | The whole year, your own commits only, each commit counted once |

> **Want a full year of session logs next time?** Claude Code deletes session logs after `cleanupPeriodDays` (default 30). Raise it in `~/.claude/settings.json`, for example `"cleanupPeriodDays": 400`.

How a few numbers are worked out:

- **Streak**: the longest run of calendar days with at least one prompt.
- **Projects**: the first folder under a scan root. A generic level such as `Projects`, `repos`, `code` or `dev` is skipped, so `~/Desktop/Projects/Shop/api` counts as **Shop**.
- **Commits**: `git log --all --author=<you>` for the year. Commit hashes are de-duplicated, so a repo copied to a backup drive is counted once. Your computer's folders are scanned before the extra drives.
- **Catchphrase**: the most common prompt of 14 characters or fewer. Longer prompts that end with the same phrase (for example "yes go ahead") are added in.
- **Personality**: the peak hour picks the time of day, and your most-used words pick the type:

```mermaid
flowchart TB
    A[Peak hour] --> B{"3am to 9am: Dawn<br/>9am to 5pm: Daylight<br/>5pm to 10pm: Evening<br/>otherwise: Midnight"}
    C[Top 24 words] --> D{"deploy, ssh, staging: Deployer<br/>fix, error, bug: Debugger<br/>design, logo, layout: Designer<br/>plan, schema, api: Architect<br/>test, coverage: Tester<br/>none of these: Builder"}
    B --> E["The Dawn Deployer"]
    D --> E
```

---

## How it works

```mermaid
sequenceDiagram
    participant You
    participant Script as wrapped.py
    participant Disk as Local files
    participant Git
    You->>Script: python scripts/wrapped.py --out my-wrapped
    Script->>Disk: read history.jsonl (prompts)
    Script->>Disk: read projects/**/*.jsonl (tools, edits, models)
    Script->>Git: git log in each repo (8 at a time)
    Git-->>Script: commits, insertions, deletions
    Script->>Script: streaks, persona, optional anonymize
    Script->>Disk: write data.json
    Script->>Disk: fill template.html, write index.html
    You->>Disk: open index.html
```

The page is a single HTML file with the data baked in. It loads two Google Fonts and needs nothing else, so you can email it, host it anywhere or open it offline (it falls back to system fonts).

---

## Privacy

- **Nothing leaves your computer.** The script makes no network requests. The page only fetches fonts.
- **Your page contains your data.** `index.html` and `data.json` include project names and counts. Use `--anonymize` before sharing, and never commit `data.json` (it is in `.gitignore`).
- **Prompt text is not stored**, apart from counted single words, short replies, and the first prompt of the year (dropped by `--anonymize`).

---

## Gallery

What did your year look like? Add your Wrapped share image here with a pull request (see [how to add yours](CONTRIBUTING.md#add-your-wrapped-to-the-gallery)). Use `--anonymize` if your project names are private.

| | Who | Personality | Prompts | Best streak |
|---|---|---|---|---|
| | *Be the first: open a pull request* | | | |

---

## Project layout

```text
Claude-Code-Wrap/
├── SKILL.md                 instructions Claude follows when used as a skill
├── scripts/
│   └── wrapped.py           collector and renderer (standard library only)
├── assets/
│   └── template.html        the story page, filled from data
├── examples/
│   └── sample-data.json     made-up data for the demo, screenshots and template work
├── docs/
│   ├── index.html           live demo (GitHub Pages), built from the sample data
│   └── screenshots/         images used in this README
├── gallery/                 share images people add (see Gallery)
├── tests/
│   └── test_wrapped.py      unit and end-to-end tests with a fake ~/.claude and git repo
└── .github/workflows/ci.yml tests on Linux, macOS and Windows
```

---

## Contributing

Contributions of every size are welcome: a new card, a better chart, a fix for macOS paths, a typo. Read **[CONTRIBUTING.md](CONTRIBUTING.md)** for the full guide. The short version:

```mermaid
flowchart LR
    A[Fork and clone] --> B[Make a branch]
    B --> C[Change code or template]
    C --> D["Run tests<br/>python -m pytest"]
    D --> E["Preview with sample data<br/>--from-json examples/sample-data.json"]
    E --> F[Open a pull request]
    F --> G[CI runs on 3 operating systems]
```

```bash
git clone https://github.com/<you>/Claude-Code-Wrap.git
cd Claude-Code-Wrap
python -m pip install pytest
python -m pytest
python scripts/wrapped.py --out preview --from-json examples/sample-data.json
```

Good first issues:

- A new card (for example "your top slash commands" or "your longest prompt")
- Light theme or alternative colour palettes
- A "download as image" button for the summary card
- Linux and macOS extra-drive detection (`/Volumes`, `/media`)
- Translations of the card copy

---

## FAQ

<details>
<summary><b>The "under the hood" card only covers a month. Why?</b></summary>

Claude Code keeps full session logs for `cleanupPeriodDays` days (30 by default) and then deletes them. Your prompt history lasts longer, so most cards still cover the whole year. Raise `cleanupPeriodDays` to keep more next year.
</details>

<details>
<summary><b>My commit count is far too high.</b></summary>

A cloned third-party repo probably matches your author pattern. The script counts only commits whose author matches your global git `user.name` or `user.email` (or `--author`). If your name is common, use your email: `--author "you@example\.com"`.
</details>

<details>
<summary><b>A project shows up as my username or "unknown".</b></summary>

That project lives outside the scan roots. Add its parent folder with `--root`.
</details>

<details>
<summary><b>Does it work on macOS and Linux?</b></summary>

Yes. CI runs the tests on Ubuntu, macOS and Windows. Extra-drive cards are Windows-only for now (a good first contribution).
</details>

<details>
<summary><b>Can I change the colours or add a card?</b></summary>

Yes. Everything visual lives in `assets/template.html`. See [CONTRIBUTING.md](CONTRIBUTING.md#adding-a-card).
</details>

---

## License

[MIT](LICENSE). Not affiliated with or endorsed by Anthropic or Spotify. "Claude" and "Claude Code" are trademarks of Anthropic.
