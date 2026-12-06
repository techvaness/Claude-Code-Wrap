# Contributing to Claude Code Wrapped

Thanks for helping. This guide takes you from a fresh clone to a merged pull request. If anything here is unclear, open an issue: that is a contribution too.

## Contents

- [Ground rules](#ground-rules)
- [Set up](#set-up)
- [How the code fits together](#how-the-code-fits-together)
- [Your first change, step by step](#your-first-change-step-by-step)
- [Adding a card](#adding-a-card)
- [Adding a new number](#adding-a-new-number)
- [Changing the look](#changing-the-look)
- [Tests](#tests)
- [Updating the screenshots and demo](#updating-the-screenshots-and-demo)
- [Add your Wrapped to the gallery](#add-your-wrapped-to-the-gallery)
- [Pull requests](#pull-requests)
- [Reporting bugs](#reporting-bugs)

## Ground rules

1. **Standard library only.** `scripts/wrapped.py` must run on a clean Python 3.10+ with `git`, with no `pip install`. Tests may use `pytest`.
2. **Local only.** The script never makes network requests and never uploads anything.
3. **Real numbers only.** Every figure on a card comes from `data.json`. No made-up stats, no hard-coded copy that assumes a number.
4. **No personal data in the repo.** Never commit your own `data.json`, a page built from your own data, or screenshots of it. Use `examples/sample-data.json`.
5. **Every change ships with a test**, and CI must pass on Linux, macOS and Windows.
6. **Copy style:** plain words, sentence case, and no em dashes or en dashes anywhere (a test checks this). Use a comma, a colon or "to" for ranges.
7. **Text is never markup.** Any value that reaches the page goes through `esc()` in the template.

## Set up

```bash
git clone https://github.com/<your-username>/Claude-Code-Wrap.git
cd Claude-Code-Wrap
python -m pip install pytest
python -m pytest                  # all tests should pass
python scripts/wrapped.py --out preview --from-json examples/sample-data.json
```

Open `preview/index.html` in a browser. That is the demo, built from made-up data. You don't need any Claude Code history of your own to work on this project.

To try it on your own data (stays on your machine):

```bash
python scripts/wrapped.py --out mine
```

`preview/`, `mine/` and any `data.json` are ignored by git.

## How the code fits together

```mermaid
flowchart TB
    subgraph wrapped.py
        direction TB
        M["main()<br/>parse options"] --> C["collect()"]
        C --> H["collect_history()<br/>prompts, calendar, hours,<br/>streak, projects, words"]
        C --> T["collect_transcripts()<br/>tools, edits, languages,<br/>models, marathon"]
        C --> G["collect_git()<br/>find_repos() + git_log()<br/>deduped by hash"]
        C --> PS["persona()"]
        M --> AN["anonymize()<br/>(optional)"]
        M --> R["render()<br/>writes data.json + index.html"]
    end
    R --> TPL["assets/template.html<br/>/*__DATA__*/null is replaced by the JSON"]
    TPL --> CARDS["card() calls build each section<br/>C.push(card(...)) in order"]
```

The data that flows from Python to the page (see `examples/sample-data.json` for a full example):

| Key | Shape | Used by |
|---|---|---|
| `prompts`, `sessions`, `activeDays`, `folders` | numbers | prompts card, summary |
| `first` | `{date, text}` | intro, prompts card |
| `day` | `{"YYYY-MM-DD": count}` | calendar |
| `months` | `[[monthNumber, count], ...]` | month bars |
| `hours` | 24 counts, index = hour | clock |
| `week` | `[["Monday", count], ...]` | streak card bars |
| `busiest`, `streak` | `{date, n}`, `{n, start, end}` | streak card |
| `proj` | `[[name, prompts], ...]` top 8 | projects card |
| `chips` | `[[short reply, count], ...]` | catchphrase card |
| `words` | `[[word, count], ...]` top 24 | word wall, persona |
| `recent` | tool, edit and model stats, or `null` | under the hood card |
| `mara` | `[[project, hours, replies, date], ...]` | marathon card |
| `commits` | `{total, repos, ins, del, bestDay, top}` or `null` | shipped card |
| `drives` | `[{root, label, commits, repos, top, prompts, claudeProjects}]` | one card each |
| `persona` | `{title, peak, kind, when}` | personality card |
| `year`, `asOf`, `name`, `places` | strings | intro, summary |

## Your first change, step by step

```mermaid
flowchart LR
    A[Pick or open an issue] --> B["git switch -c my-change"]
    B --> C[Edit]
    C --> D[Add or update a test]
    D --> E["python -m pytest"]
    E --> F["Preview with --from-json"]
    F --> G["git commit, git push"]
    G --> H[Open PR]
```

1. Comment on the issue you're taking (or open one for your idea) so work isn't duplicated.
2. Make a branch: `git switch -c card-slash-commands`.
3. Make the change, keeping it small and focused.
4. Add or update a test in `tests/test_wrapped.py`.
5. Run `python -m pytest`.
6. Preview: `python scripts/wrapped.py --out preview --from-json examples/sample-data.json` and check the card at desktop width and at phone width (browser dev tools, 390px).
7. Commit with a clear message, push, and open a pull request.

## Adding a card

Each card is one `C.push(card(...))` call in `assets/template.html`, in the order the cards appear.

```js
// card(background, text colour, bar colour, leftHTML, rightHTML)
if (D.something) C.push(card('var(--cobalt)', '#fff', '',
  `<p class="kick">Short lead-in</p>
   <div class="big">${fmt(D.something.n)}</div>
   <h2>what the number means</h2>
   <p class="lead">One or two sentences built from the data.</p>`,
  `<div class="pic rows">${rows(D.something.top)}</div>`));
```

Building blocks already in the template:

| Helper or class | Use it for |
|---|---|
| `fmt(n)`, `mil(n)` | `1,234` and `1.48M` style numbers |
| `fd(date, weekday?)` | "12 November" or "Thursday 12 November" |
| `hr(h)` | "8am", "noon", "midnight" |
| `P(n, word)` | "1 day" or "3 days" |
| `esc(s)` | **always** for any string from the data |
| `rows(arr, unit?)` | horizontal bar list in `.pic.rows` |
| `.big`, `h1`, `h2`, `.kick`, `.lead`, `.note` | the type scale |
| `.chips`, `.wall`, `.tiles`, `.card` | pills, word wall, summary tiles, paper card |
| `--clay --forest --lime --pink --plum --cobalt --sun --paper` | the palette |

Checklist for a new card:

- [ ] Guard it with `if (...)` so it's skipped when the data is missing.
- [ ] Add the new data to `collect()` in `wrapped.py` (see below) and to `examples/sample-data.json`.
- [ ] If it holds names, handle it in `anonymize()` and add to that test.
- [ ] Check it at 1280px and at 390px.
- [ ] Add a screenshot and a row in the README card table.

## Adding a new number

1. Compute it in the matching collector (`collect_history`, `collect_transcripts` or `collect_git`), or a new function called from `collect()`.
2. Return plain JSON types only (numbers, strings, lists, dicts).
3. Extend the fake data in `tests/test_wrapped.py` (`fake_claude()` or the git setup) and assert the exact value in `EndToEnd.test_collects_the_year`.
4. Add a realistic value to `examples/sample-data.json`.

Session log lines look like this (fields you can rely on):

```json
{"type": "assistant", "timestamp": "2026-03-02T08:00:05Z", "sessionId": "...", "cwd": "...",
 "message": {"model": "claude-opus-5-5", "usage": {"output_tokens": 120},
   "content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": "...", "new_string": "..."}}]}}
```

`history.jsonl` lines look like this:

```json
{"display": "the prompt text", "timestamp": 1780083363247, "project": "C:\\path\\to\\project", "sessionId": "..."}
```

## Changing the look

- All styling is in the `<style>` block of `assets/template.html`. The comment at the top describes the design idea: keep to it, or explain your new idea in the PR.
- The page must work from 360px wide up, with no sideways page scroll, and respect `prefers-reduced-motion`.
- Keep the page one self-contained file: no build step, no framework, no external scripts.

## Tests

```bash
python -m pytest            # everything
python -m pytest -k anonymize
```

| Test group | What it checks |
|---|---|
| `Units` | project naming, persona rules, anonymize |
| `EndToEnd` | builds a fake `~/.claude` and a real git repo in a temp folder, runs the whole script and checks every number, including that other authors' commits are not counted |
| `EndToEnd.test_page_embeds_data_and_is_valid_js` | the rendered page has its data and its script parses (needs `node` on PATH, skipped otherwise) |
| `NoDashes` | no em or en dashes in source files |

CI (`.github/workflows/ci.yml`) runs the tests on Ubuntu, macOS and Windows with Python 3.10 and 3.13, and checks that the demo in `docs/` is up to date with the template and sample data.

## Updating the screenshots and demo

If you change the template or the sample data, rebuild the demo:

```bash
python scripts/wrapped.py --out docs --from-json examples/sample-data.json
rm docs/data.json
```

CI fails if `docs/index.html` is out of date. For screenshots, open `docs/index.html#card-N` at 1280x720 (and 390x844 for the phone images), take a screenshot, and save it in `docs/screenshots/` with the same file name.

## Add your Wrapped to the gallery

The easiest first pull request:

1. Make your page: `python scripts/wrapped.py --out mine --anonymize --name "Your Name"` (drop `--anonymize` if you're happy to show project names).
2. Open `mine/index.html`, go to the last card and click **Save as image**.
3. Copy the PNG to `gallery/<your-github-username>.png` (under 500 KB please).
4. Add one row to the Gallery table in `README.md`:

   ```markdown
   | <img src="gallery/your-username.png" width="120"> | [@your-username](https://github.com/your-username) | The Dawn Architect | 10,224 | 47 days |
   ```

   If the table still has the "Be the first" row, replace that row with yours.
5. Open a pull request titled "Gallery: @your-username".

Only add your own Wrapped, and only what you're happy to share publicly.

## Pull requests

- One change per PR, with a short description of what and why, and a screenshot for anything visual.
- CI must be green. Don't skip, loosen or delete tests to get there.
- A maintainer will review. Small follow-up commits are fine, no need to squash.

## Reporting bugs

Open an issue with:

- your OS and Python version,
- the command you ran,
- what you expected and what happened,
- the printed summary with **project names and personal details removed**. Never paste your `data.json` or prompt text.
