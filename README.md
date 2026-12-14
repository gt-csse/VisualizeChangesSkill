# visualize-changes

**Show reviewers what your PR changes, and let Claude write the PR for you.**

`visualize-changes` is a Claude skill for pull requests.

- **Easier reviews.** It records your app *before* and *after* the change and plays the two recordings side by side, and it draws color-coded diagrams of what changed in the code structure. Reviewers see what the change does before they read a line of the diff.
- **Easier PR writing.** It writes the PR description for you, with your repository's PR template filled in and the videos and diagrams in place. If you like, it even creates the draft PR on GitHub with the assets uploaded.

https://github.com/user-attachments/assets/b379fef4-c0bd-4903-950e-b3c242f9600f

<sub>From [Sample PR #6](https://github.com/gt-csse/VisualizeChangesSkill/pull/6): adding an edit history to a memo app. Left: before. Right: after, where a new History button lists each edit as a diff.</sub>

**Jump to:**
[See it in action](#see-it-in-action) ·
[Sample PRs](#sample-prs) ·
[Installation (first-time setup)](#installation-first-time-setup) ·
[Usage](#usage) ·
[How it works](#how-it-works)

---

## See it in action

Say you've just added an edit history to a [memo app](https://github.com/gt-csse/VisualizeChangesSkill/tree/showcase_memopad_history/samples/memopad) (React + Express). Each save now stores a diff in a new `editlog` table, and a History page lists the diffs. The branch is based on `showcases`, so in Claude Code, from that branch, pass it as the base:

```
> /visualize-changes showcases
```

1. **Claude reads your diff** against `showcases` (uncommitted changes included; with no argument it compares against `main`) and classifies it: *a web UI change → a browser recording; a new `editlog` table → an ER diagram; a changed save path → a sequence diagram; a new page and API route → a dependency flowchart.*
2. **It proposes a plan and waits for your OK.** The plan includes a scenario such as "open 'Shopping list', add `- butter`, save, then click History and open the newest entry", plus the list of diagrams it will draw. Edit anything you like: "Also open an older entry to show that the previous one folds."
3. **It records both sides.** "Before" runs from a temporary checkout of `showcases` and "after" from your working tree, with the same Playwright script driving both. Your working tree is never touched.
4. **It shows you the result.** You get a side-by-side video with the cursor, clicks and keystrokes shown on screen, plus Mermaid diagrams with added parts in 🟩, modified parts in 🟨 and removed parts in 🟥. You can ask for changes ("slow down at the diff", "drop the flowchart") until you're happy.
5. **It hands you a PR description.** `pr-snippet.md` merges your repository's PR template with the before/after section. Claude then offers to preview it in your browser, play the video, or **create a draft PR on GitHub with the assets uploaded**. Nothing is pushed or created without your explicit confirmation.

See [Sample PR #6](https://github.com/gt-csse/VisualizeChangesSkill/pull/6) for the result: the video above plus before/after ER, sequence and flowchart diagrams.

## Sample PRs

Each PR below was written up with this skill, on small sample projects. They are kept open for reference; please don't merge them.

| PR | Project | Kind of change | What the skill produced |
| --- | --- | --- | --- |
| [#6 Keep edit histories](https://github.com/gt-csse/VisualizeChangesSkill/pull/6) | `memopad` (React + Express) | Web UI + database | Browser recording, ER diagram for the new table, sequence diagram for the save path, page/API flowchart |
| [#10 Add next and hold area](https://github.com/gt-csse/VisualizeChangesSkill/pull/10) | `fall` (pygame) | Desktop GUI | Side-by-side gameplay video, state diagram |
| [#1 Add effect when the snake eats food](https://github.com/gt-csse/VisualizeChangesSkill/pull/1) | `snake` (terminal) | TUI | Terminal recording, control-flow diagram |
| [#2 More food items every 5 points](https://github.com/gt-csse/VisualizeChangesSkill/pull/2) | `snake` | TUI, stacked branch | Captioned video tuned by follow-up prompts; diff against a parent branch |
| [#3 Render to SVG, PNG and PDF](https://github.com/gt-csse/VisualizeChangesSkill/pull/3) | `shapelib` (Python library/CLI) | New classes and dependencies | Class-hierarchy diagram, CLI before/after |
| [#4 Add E2E tests in CI](https://github.com/gt-csse/VisualizeChangesSkill/pull/4) | `memopad` | CI only, nothing user-visible | CI workflow and test-setup diagrams |
| [#7 Use flex/bison and gettext](https://github.com/gt-csse/VisualizeChangesSkill/pull/7) | `typecheck` (C++/CMake) | Build pipeline | Build-pipeline diagram |

The sample projects live on the PR branches under `samples/`.

---

## Installation (first-time setup)

> **Already have the skill installed?** Skip to [Usage](#usage).

### 1. Install the prerequisites

The skill runs these tools on your machine. Only Node.js is needed every time; the rest depend on what kind of app you're changing.

| Tool | Needed for | Check | Install |
| --- | --- | --- | --- |
| [Node.js](https://nodejs.org/) 18+ (`npx`) | Always: diagrams (Mermaid CLI), web recording (Playwright), visual diffs (pixelmatch) | `npx --version` | nodejs.org, or your package manager |
| `ffmpeg` with `drawtext`, **or** [`uv`](https://docs.astral.sh/uv/) | Composing videos; desktop GUI capture | `ffmpeg -hide_banner -filters \| grep drawtext` | `brew install ffmpeg` / `apt install ffmpeg`. With only `uvx`, the skill falls back to `static-ffmpeg`. |
| [VHS](https://github.com/charmbracelet/vhs) **or** Docker | Recording CLI / terminal apps | `vhs --version` or `docker --version` | `brew install vhs` |
| [GitHub CLI](https://cli.github.com/) 2.99+ | Optional: letting the skill create the draft PR and upload assets | `gh --version`, `gh auth status` | `brew install gh`, then `gh auth login` |

Playwright's Chromium and the Mermaid CLI are downloaded on first use through `npx`, so you don't need to install them yourself.

### 2. Add the skill to Claude

Choose **one** of these:

<details open>
<summary><b>Option A — Claude Code, personal skill (all your projects)</b></summary>

Clone this repository straight into your skills folder:

```sh
git clone https://github.com/gt-csse/VisualizeChangesSkill.git ~/.claude/skills/visualize-changes
```

To update later, run `git -C ~/.claude/skills/visualize-changes pull`.
</details>

<details>
<summary><b>Option B — Claude Code, project skill (shared with your team through the repo)</b></summary>

Clone this repository, copy its `SKILL.md` to `.claude/skills/visualize-changes/SKILL.md` in your project, and commit it. Anyone who opens the project in Claude Code gets the skill.
</details>

<details>
<summary><b>Option C — Claude app (claude.ai / desktop)</b></summary>

Open **Customize → Skills**, click **Add**, and upload [`SKILL.md`](./SKILL.md). It shows up as `visualize-changes`.
</details>

### 3. Check that it works

Start a new Claude Code session in any git repository and type `/`. `visualize-changes` should appear in the list. If it doesn't, check the file path (it must be `…/skills/visualize-changes/SKILL.md`) and restart the session.

---

## Usage

From the work tree of the branch you want to open a PR for:

```
/visualize-changes                    # compare against the default branch (main/master)
/visualize-changes my-parent-branch   # stacked branch: compare against its parent instead
```

You can also just ask, for example: *"Make a before/after video of this change for the PR."*

- **The changes can be uncommitted** or committed on a topic branch; both count as "after."
- **There are two approval points.** You approve the plan (scenarios and diagram list) before anything is recorded, and the videos before the PR snippet is written.
- **Steer it with plain prompts**, for example: "focus on the error message", "record the dark theme too", "add captions explaining each step", "skip the dependency diagram". [Sample PR #2](https://github.com/gt-csse/VisualizeChangesSkill/pull/2) and [#10](https://github.com/gt-csse/VisualizeChangesSkill/pull/10) were refined this way.
- **When it finishes**, Claude offers to preview the PR description in the browser, open the output folder, play the video, or create a draft PR.

## How it works

### What gets visualized

Every changed area is sorted into one or both of two buckets.

**User-visible changes → a side-by-side video**

| Surface | Recorded with | Sample PRs |
| --- | --- | --- |
| Web UI | Playwright, with a cursor, click and keystroke overlay | [#6](https://github.com/gt-csse/VisualizeChangesSkill/pull/6) |
| CLI / TUI | VHS | [#1](https://github.com/gt-csse/VisualizeChangesSkill/pull/1), [#2](https://github.com/gt-csse/VisualizeChangesSkill/pull/2) |
| Desktop GUI | ffmpeg screen capture driven by UI automation (or by you, following the scenario) | [#10](https://github.com/gt-csse/VisualizeChangesSkill/pull/10) |
| API / library | No video; a normalized before/after output diff | [#3](https://github.com/gt-csse/VisualizeChangesSkill/pull/3) |

**Structural changes → before/after Mermaid diagrams**

| What changed | Diagram | Sample PRs |
| --- | --- | --- |
| Modules, packages, dependencies | `flowchart` | [#3](https://github.com/gt-csse/VisualizeChangesSkill/pull/3), [#6](https://github.com/gt-csse/VisualizeChangesSkill/pull/6) |
| Classes, interfaces, inheritance | `classDiagram` | [#3](https://github.com/gt-csse/VisualizeChangesSkill/pull/3) |
| Call order, request handling | `sequenceDiagram` | [#6](https://github.com/gt-csse/VisualizeChangesSkill/pull/6) |
| Control flow, data pipelines | `flowchart` | [#1](https://github.com/gt-csse/VisualizeChangesSkill/pull/1), [#2](https://github.com/gt-csse/VisualizeChangesSkill/pull/2) |
| Schemas, persisted entities | `erDiagram` | [#6](https://github.com/gt-csse/VisualizeChangesSkill/pull/6) |
| States and transitions | `stateDiagram-v2` | [#10](https://github.com/gt-csse/VisualizeChangesSkill/pull/10) |
| Build, CI, deployment | `flowchart` | [#4](https://github.com/gt-csse/VisualizeChangesSkill/pull/4), [#7](https://github.com/gt-csse/VisualizeChangesSkill/pull/7) |

Diagrams are limited to the changed elements and their direct neighbors. Diagrams that add little (for example, when the video already says it all) are marked *low value* and moved to a collapsed section, so you can drop them.

### What you get

One folder in Claude's scratch (or OS temp) directory:

```
change-visualization_<branch>/
  pr-snippet.md     PR description: your PR template + Before/After section
  pr-snippet.html   local preview of the above
  videos/           side-by-side MP4 + GIF fallback, each under 10 MB
  visual-diffs/     changed pixels highlighted in red (web UIs)
  diagrams/         Mermaid sources + rendered SVG/PNG
  transcripts/      output diffs for APIs/libraries with no UI
```

To publish it, either:
- edit `pr-snippet.md`, paste it into your PR, and drag the referenced files into the editor, **or**
- let the skill run `gh pr create --draft --attach …`. It uploads only the assets still referenced in your edited snippet, and shows the exact command and file list before running it.

### Safety

- **Your working tree stays as it is.** "Before" runs from a temporary `git worktree`, which is removed afterwards. The skill never commits; it pushes only if you explicitly approve.
- **Recordings use seed data and test accounts** only. Terminal prompts are neutralized, and frames are extracted for you to review before anything is written for the PR.
- **The full procedure** is in [SKILL.md](./SKILL.md). It is plain markdown, so you can read and adapt it.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md). Licensed under the terms in [LICENSE](./LICENSE).
