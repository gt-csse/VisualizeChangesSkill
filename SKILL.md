---
name: visualize-changes
description: Produce before/after visualizations of a branch's changes for a pull request description — a side-by-side video of user-experience changes (web, CLI/TUI, desktop GUI) and before/after diagrams of structural changes — delivered as a local asset folder plus a ready-to-paste PR markdown snippet. Use when the user asks to visualize, demo, record, screenshot, or diagram a change, show before and after, or create visuals for a PR.
metadata:
  version: '0.2.0'
---

# Change Visualization

Show reviewers what a change does: a video for anything a user sees, diagrams for everything else. Output is a local folder of assets and a platform-agnostic PR markdown snippet. The user attaches the assets to the PR by hand, or, on GitHub, has the skill create a draft PR with `gh`, which uploads the assets (see "Create the PR with `gh`").

## Preconditions

Stop and report if any fail.

- Inside a git work tree.
- No rebase/merge/cherry-pick in progress (`.git/rebase-merge`, `.git/rebase-apply`, `.git/MERGE_HEAD` absent).
- Not a detached HEAD.

## Step 1 — Establish the change set

The change set covers everything from the merge-base with the base ref through the working tree, uncommitted changes included.

The base ref is an optional argument (branch, tag, or SHA). Stacked branches use it to exclude changes that belong to the parent branch. When it is omitted, the base ref is mainline, which matches the range `prepare-pr` uses.

```bash
git remote show origin | grep 'HEAD branch'   # mainline, when no base ref is given
git merge-base HEAD <base-ref>                # <base>
git diff --stat <base>                        # committed + uncommitted vs base
git diff <base>
git status --porcelain                        # untracked files are part of "after"
```

Determine mainline from `origin`'s HEAD, falling back to whichever of `main` or `master` exists locally. If a provided base ref does not resolve, stop and report. If the diff is empty, report that and stop.

"Before" is `<base>`. "After" is the current working tree.

## Step 2 — Classify the changes

Sort every changed area into one or both buckets:

**User-visible (video).** Identify the surface for each one:

| Surface | Signals | Recorder |
| --- | --- | --- |
| Web UI | templates, components, CSS, routes, client JS/TS | Playwright |
| CLI / TUI | argument parsing, help text, console output, prompts, rendering | VHS |
| Desktop GUI | windowing/widget toolkits, resource/layout files | ffmpeg screen capture |
| API / library | public endpoints, public signatures, return shapes | No video; output transcript diff |

**Structural (diagram).** Choose the diagram type from what changed:

| Change | Mermaid diagram |
| --- | --- |
| Modules, packages, dependencies between them | `flowchart` (component/dependency) |
| Classes, interfaces, inheritance, composition | `classDiagram` |
| Call order, request handling, message passing | `sequenceDiagram` |
| Data pipelines, control flow, branching logic | `flowchart` |
| Schemas, models, persisted entities | `erDiagram` |
| States and transitions | `stateDiagram-v2` |
| Build, CI, deployment topology | `flowchart` |

Generate at least one diagram for every change set. Assess each diagram's usefulness and flag it as **low value** when any of these applies:

- The before and after diagrams would be identical or differ by one trivial node or edge.
- The change is confined to function bodies, formatting, comments, renames, docs, tests, or dependency version bumps.
- The relevant structure exceeds ~30 nodes and cannot be scoped down without losing the point.
- The video already conveys the change completely.

Low-value diagrams are still generated. Step 9 records why each was flagged.

## Step 3 — Plan and confirm

Present the plan and wait for approval:

- The change set summary (base SHA, files changed, uncommitted included).
- For each user-visible surface, a proposed **scenario**: a numbered list of concrete user steps that exercises the changed behavior and runs identically against before and after. Derive it from the diff, tests, docs, and route/command definitions. Prefer existing e2e tests or fixtures as a starting point.
- The seed data, test accounts, and environment each scenario will use (see Step 9).
- The theme(s) to record. Record the default theme only, unless the change specifically targets particular themes or the differences between them (theme tokens, `prefers-color-scheme` rules, theme-specific assets). In that case, run each scenario once per affected theme.
- The diagram list, with type, scope, and any low-value flag with its reason.
- Surfaces that cannot be recorded and why.

The user may edit scenarios. Do not record until they approve.

## Step 4 — Prepare the "before" checkout

Create a detached, temporary worktree at `<base>` outside the repository, in the agent's scratch directory if one exists, otherwise the OS temp directory:

```bash
git worktree add --detach <temp-path> <base>
```

Run project setup there using the setup documented in `CLAUDE.md`, `CONTRIBUTING.md`, or `DEVELOPMENT.md`, falling back to the marker-file table in the `create-worktree` skill (step 5). Never record "before" by stashing or checking out in the user's working tree.

When the before and after apps run at the same time, give them distinct ports, databases, and data directories.

If the "before" build or launch fails, report the output, skip video for the affected surfaces, and continue with diagrams.

## Step 5 — Resolve tooling

Prefer ephemeral runners. Stop and report only when every option for a required tool fails.

| Tool | Resolution order |
| --- | --- |
| Playwright | project dependency → `npx -y playwright` (run `npx -y playwright install chromium` first) |
| VHS | `vhs` on `PATH` → `docker run --rm -v <dir>:/vhs ghcr.io/charmbracelet/vhs <tape>` |
| ffmpeg | `ffmpeg` on `PATH` and `ffmpeg -filters \| grep drawtext` → `uvx --from static-ffmpeg static_ffmpeg` |
| Mermaid CLI | `npx -y @mermaid-js/mermaid-cli` (`mmdc`) |
| pixelmatch | `npx -y pixelmatch` |

Resolve ffmpeg once, before recording, and call it the same way everywhere. If `ffmpeg -hide_banner -filters | grep -q drawtext` fails, define a shell function and use it for every ffmpeg call:

```bash
FF() { uvx --from static-ffmpeg static_ffmpeg "$@"; }
```

Never store a multi-word command in a string variable (`FF="uvx …"; $FF …`). zsh does not word-split unquoted variables, so it runs a single command named `uvx --from …` and fails.

## Step 6 — Record

Write **one** scenario script per surface, parameterized by target (URL, working directory, executable path). Run it unchanged against before and after. Identical inputs make the side-by-side comparison meaningful.

Rules for every recording:

- Fixed viewport/terminal size: 1280×720 for web and desktop, 100×30 for terminals.
- Deterministic data: seeded fixtures, fixed clock/locale/timezone where the app allows, animations disabled when they are not the subject of the change.
- Pause ~1 s after each scenario step so viewers can follow.
- Make interactions visible: a cursor, a click indicator, and the keys pressed. Headless and automated recordings otherwise show the UI changing with no visible cause.
- Each recording stays under ~30 s. Split longer flows into multiple scenarios.

### Web UI — Playwright

Use a browser context with `recordVideo: { dir, size: { width: 1280, height: 720 } }` and a matching viewport. Close the context to flush the video. Prefer role/text locators so the same script survives markup changes between before and after. When a step fails on one side because the UI changed, branch explicitly in the script and keep the user-visible intent of the step the same on both sides.

Playwright videos do not show the mouse. Register a `page.addInitScript` overlay that:

- Draws a cursor dot that follows `mousemove`.
- Shows an expanding ring on `mousedown`.
- Shows a fading badge with the key or chord on `keydown`. Mask password fields as `•••`.

Give the overlay `pointer-events: none` and the maximum `z-index`. Before each click, call `hover()` on the target and pause briefly so the cursor visibly travels to it.

After each scenario step, take a viewport screenshot (`<step>-before.png` / `<step>-after.png`) for the visual diffs in Step 7. Hide the overlay while taking each screenshot.

### CLI / TUI — VHS

Write a `.tape` with `Set Width`, `Set Height`, `Set FontSize`, `Set TypingSpeed`, and `Output "<name>.mp4"`. Use `Sleep` between commands. Generate the before and after tapes from one template, changing only the working directory or executable path.

Give `Output` a relative path and run `vhs` from the directory that should receive the video. VHS's parser rejects an absolute path such as `/private/tmp/...`.

Avoid keypresses that must land at a specific app state (e.g. "turn when the snake reaches x"). Startup time varies between runs, so the before and after sides drift apart. Drive state changes with a deterministic launcher (fixed seeds or patched inputs), and send keypresses only at timing-insensitive moments.

### Desktop GUI — ffmpeg

Capture a fixed region or window (`gdigrab -i title=<window>` on Windows, `avfoundation` on macOS, `x11grab` on Linux) while UI automation drives the app (pywinauto, AppleScript, xdotool). Capture the cursor (`-draw_mouse 1` for `gdigrab`, `-capture_cursor 1 -capture_mouse_clicks 1` for `avfoundation`, `-draw_mouse 1` for `x11grab`). Have the automation move the pointer to each target and pause before clicking. If automation is impractical, tell the user the capture is running and have them perform the approved scenario manually, once per side.

### API / library — transcript

Run the same requests or calls against before and after, capture normalized output (sorted keys, stripped timestamps/IDs), and render a unified diff for the snippet. Do not produce a video.

## Step 7 — Compose videos and visual diffs

### Side-by-side video

For each surface, combine before (left) and after (right) into one video. Write the commands to `compose.sh` and run it with `bash compose.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
cat > sbs.filter <<'EOF'
[0:v]scale=-2:720,tpad=stop_mode=clone:stop_duration=<pad0>,pad=iw:ih+56:0:56,drawtext=text='Before':x=20:y=10:fontsize=36:fontcolor=white[l];
[1:v]scale=-2:720,tpad=stop_mode=clone:stop_duration=<pad1>,pad=iw:ih+56:0:56,drawtext=text='After':x=20:y=10:fontsize=36:fontcolor=white[r];
[l][r]hstack=inputs=2
EOF
ffmpeg -i before.mp4 -i after.mp4 -/filter_complex sbs.filter \
  -c:v libx264 -pix_fmt yuv420p -crf 28 -movflags +faststart -an <surface>-before-after.mp4
```

- **Run composition under bash, not the interactive shell.** The agent's shell is often the user's zsh. zsh rewrites `$VAR:t…` as a path modifier (also `:h`, `:r`, `:e`, `:a`), so `fontfile=$F:text=…` silently becomes `fontfile=<basename>ext=…`. It also reads `$VAR[l]` as an array subscript, treats unquoted `[0:v]` as a glob ("no matches found"), and does not word-split `$CMD`. In any shell, write `${VAR}` with braces.
- **Filter graph in a file.** Write it through a quoted heredoc (`<<'EOF'`) with no shell variables in it. Hard-code paths, or fill `<placeholders>` afterwards with `sed`. Pass it with `-/filter_complex <file>` (ffmpeg ≥ 7). `-filter_complex_script` was removed in ffmpeg 8; use it only on ffmpeg older than 7 (`ffmpeg -version`).
- **drawtext escaping.** Inside `text='…'`, spaces and parentheses need no escaping. Escape `:` and `,` as `\:` and `\,`. Write Windows font paths as `C\:/Windows/Fonts/<font>.ttf`.
- **Labels in a header strip.** Pad a 56 px strip above each side (`pad=iw:ih+56:0:56`) and draw "Before"/"After" there. A label drawn over the top-left corner hides the typed command in terminal recordings.
- Pad the shorter side with its last frame (`tpad`) so both end together.
- If `drawtext` fails (no font configuration, common on Windows and macOS), add `fontfile=<path to a system font>` (e.g. `/System/Library/Fonts/Menlo.ttc` on macOS) or omit the labels and caption the video in the snippet instead.
- Keep each MP4 **under 10 MB**, the smallest common PR attachment limit. If it is larger, raise `-crf`, lower the frame rate (`-r 15`), or scale to 540p, in that order.
- Also produce a GIF (`fps=10,scale=1280:-1` with `palettegen`/`paletteuse`) for platforms that do not inline video. Discard the GIF if it cannot be brought under 10 MB, and say so.

### Web UI visual diffs

For each scenario step, diff the before and after screenshots:

```bash
npx -y pixelmatch <step>-before.png <step>-after.png <step>-diff.png 0.1
```

The output image shows the after state faded, with changed pixels in red. This makes small layout, spacing, and styling changes visible when they are easy to miss in the video.

- Keep a diff only when changed pixels exceed ~0.1% of the image. Discard the rest.
- When nearly every pixel differs (a layout shift moved everything), the diff is noise. Discard it and note the shift in the snippet.
- pixelmatch requires identical dimensions, which the fixed viewport guarantees.

## Step 8 — Generate diagrams

For each planned diagram, write `<name>-before.mmd` and `<name>-after.mmd`.

- **Stable layout.** Use the same node IDs, declaration order, and direction in both files so the two render with comparable layouts. Removed elements stay in "before" only. Added elements appear in "after" only.
- **Change styling** (after diagram; mirror `removed` styling in the before diagram):

  ```
  classDef added fill:#d3f9d8,stroke:#2b8a3e,color:#000
  classDef modified fill:#fff3bf,stroke:#e67700,color:#000
  classDef removed fill:#ffe3e3,stroke:#c92a2a,color:#000,stroke-dasharray:5 5
  ```

  Apply with `class <id> added`. In diagram types without `classDef` support (e.g. `sequenceDiagram`), use `rect rgb(...)` blocks or note annotations. Use explicit text colors so diagrams stay legible on dark themes.
- **Scope.** Include only the changed elements and their direct neighbors. Aim for ≤ 20 nodes per diagram. Split rather than shrink.
- **Legend.** Include a one-line legend in the snippet, not inside the diagram.

Render each file to SVG and PNG:

```bash
npx -y @mermaid-js/mermaid-cli -i <name>-after.mmd -o <name>-after.svg -b white
npx -y @mermaid-js/mermaid-cli -i <name>-after.mmd -o <name>-after.png -b white -s 2
```

A render failure means the Mermaid is invalid. Fix the source and do not drop the diagram. View each rendered PNG to confirm the labels are legible and the before/after layouts are comparable, and that no diagram is so wide that the page shrinks its labels to unreadable. A `LR` diagram with more than about 5 nodes in a row is usually too wide; switch it to `TD` or shorten the labels.

## Step 9 — Sensitive data

Recordings are published to the PR, so:

- Record only with seed/fixture data and test accounts. Never use real credentials, production endpoints, or personal data. If the app requires real secrets to run, stop and ask.
- Keep environment variables, tokens, home-directory paths, and hostnames out of terminal recordings (set a neutral prompt, e.g. `PS1='$ '`).
- After composing, extract review frames (`ffmpeg -i <video> -vf fps=1 frames/%03d.png`), inspect them, and list anything questionable.
- **Require explicit user approval of the videos before writing the snippet.** Re-record on request.

## Step 10 — Assemble the output

Write everything to one folder in the agent's scratch directory (or OS temp), named `change-visualization_<slug>` with `<slug>` as defined in `prepare-pr`:

```
change-visualization_<slug>/
  pr-snippet.md
  videos/   <surface>-before-after.mp4, .gif, plus raw before/after recordings
  visual-diffs/ <surface>/<step>-diff.png
  diagrams/ <name>-{before,after}.{mmd,svg,png}
  transcripts/ <surface>.diff
```

### PR template

If the repository has a PR template, write it verbatim at the top of `pr-snippet.md`, then a blank line, then the Before/After snippet. Users otherwise merge the two by hand. Look in the working tree (not `<base>`), matching file names case-insensitively, and use the first hit:

1. `.github/pull_request_template.md`
2. `pull_request_template.md` (repository root)
3. `docs/pull_request_template.md`
4. `.gitlab/merge_request_templates/Default.md`

If none of these exist but `.github/PULL_REQUEST_TEMPLATE/` holds one or more templates, ask the user which one to use, or none. Keep the template's HTML comments and headings unchanged.

### Snippet

`pr-snippet.md` is platform-agnostic. Reference every asset by its path relative to the output folder, so the file previews locally and works unchanged with `gh pr create --attach`:

````markdown
## Before / After

### <Surface>: <one-line description of the visible change>

![](videos/<surface>-before-after.mp4)

GIF fallback for platforms that do not play video: `videos/<surface>-before-after.gif`

<details><summary>Visual diffs (changed pixels in red)</summary>

**<step description>**
![diff](visual-diffs/<surface>/<step>-diff.png)
</details>

### <Diagram title>
<one sentence on what changed structurally>

**Before**
```mermaid
<before diagram source>
```

**After**
```mermaid
<after diagram source>
```

<details><summary>Rendered images (for platforms without Mermaid)</summary>

| Before | After |
| --- | --- |
| ![before](diagrams/<name>-before.png) | ![after](diagrams/<name>-after.png) |
</details>

Legend: 🟩 added · 🟨 modified · 🟥 removed (dashed)
````

- Keep each video reference alone in its own paragraph. GitHub plays a video inline only then, and renders it as a plain link inside a sentence.
- On platforms that render Mermaid (GitHub included), the user can delete the rendered-images block. On platforms that do not, delete the Mermaid blocks and replace the image paths with uploaded attachment URLs. When the skill creates the PR with `gh`, every local path still in the file is uploaded and rewritten automatically.
- Place low-value diagrams in a trailing `<details><summary>Additional diagrams (low value)</summary>` block, not the main body. Inside `<details>`, use **only the rendered PNGs**, never ```` ```mermaid ```` blocks. Some renderers lay out a Mermaid diagram while its section is collapsed, when its text measures as zero, and produce an empty 16×16 SVG that stays broken after the section is opened. Put the `.mmd` source in the output folder for anyone who wants it.
- Do not commit or push anything, except a push the user explicitly approves in "Create the PR with `gh`".

## Step 11 - Verify the rendered snippet

Render `pr-snippet.md` to HTML (GitHub markdown CSS plus Mermaid) and save it as `pr-snippet.html` in the output folder, so local asset paths resolve and Step 14 can reuse the renderer. Render a paragraph holding only a video reference (`![](….mp4)`) as `<video controls>`, as GitHub does. Load the page in headless Chrome. Expand every `<details>`, then check that each Mermaid SVG's `viewBox` and on-screen size are non-trivial (larger than 16×16) and roughly match its PNG. Take a screenshot of the full page, view it, and fix any problem before reporting. Expand the `<details>` sections only in the test browser, never in the saved `pr-snippet.html`. When a preview page renders Mermaid itself, render a diagram inside `<details>` only on the section's `toggle` event, not on page load.

To get a browser for this, reuse the Chrome that the Mermaid CLI already downloaded (`~/.cache/puppeteer/chrome/...`) through Playwright's `executablePath` before downloading Playwright's own Chromium.

## Step 12 — Clean up

Stop every process started for recording. Remove the temporary worktree:

```bash
git worktree remove --force <temp-path>
git worktree prune
```

## Step 13 — Report

State:

- The output folder path and `pr-snippet.md` path.
- The PR template prepended to the snippet, if any.
- The base ref used and the resolved `<base>` SHA.
- Each video produced, its duration and size, whether a GIF fallback exists, and which themes were recorded.
- Each visual diff kept, and steps whose diffs were discarded as layout-shift noise.
- Each diagram produced. List every **low-value** diagram separately with the reason, so the user can drop it.
- Surfaces that were not recorded and why.
- What remains: the user may edit `pr-snippet.md` freely, including deleting sections, images, or videos. Then either drag the referenced assets into the PR editor by hand, or have the skill create the PR (Step 14).

## Step 14 — What now

Offer the next actions as a multiple-choice question, using the agent's multiple-choice tool if it has one, otherwise a numbered list. Leave out options that do not apply:

1. **Preview the PR description in the browser.** Re-render the *current* `pr-snippet.md` to `pr-snippet.html` with the Step 11 renderer, because the user may have edited it. Then open it with the OS opener (`open` on macOS, `xdg-open` on Linux, `start ""` on Windows).
2. **Open the output folder** in the OS file manager, with the same opener.
3. **Play the before/after video.** Offer this only if a video was produced. Open it in the default player; if there are several, ask which one, or open all of them.
4. **Create a draft PR on GitHub.** Offer this only when `origin` is a GitHub remote. Say that it creates the PR on the remote right away, and suggest editing `pr-snippet.md` first. Then follow "Create the PR with `gh`".
5. **Talk about something else.** This is the free-text answer; tools that offer a free-text "Other" choice cover it already.

After options 1–3, show the menu again. The user may also ask to create the PR later in the conversation, for example after editing the snippet. Follow the same flow then.

## Create the PR with `gh`

`gh pr create --attach <file>` (gh ≥ 2.99) uploads an image or video to GitHub. When the body also references that file by the same local path, gh rewrites the reference to the uploaded URL in place. **An attached file the body does not reference is appended to the end of the body.** So attach exactly the files that `pr-snippet.md` references at the moment of running, and nothing else. Assets the user removed from the snippet must not come back.

1. **Preflight checks.** If any check fails, report how to fix it and create nothing.
   - `gh --version` is 2.99 or later. If it is older, offer to create the PR without attachments, leaving any remaining local references for the user to attach by hand.
   - `gh auth status` succeeds.
   - `origin` is on GitHub.
   - The branch has no PR yet (`gh pr view` fails). If one exists, offer to update its description with `gh pr edit --body-file pr-snippet.md --attach …` instead, under the same confirmation rules.
2. **Branch state.**
   - If `git status --porcelain` is not empty, say that the visualization included uncommitted changes the PR will not contain, and stop. This skill never commits.
   - If the branch has no upstream or is ahead of it, show the exact `git push -u origin <branch>` command and run it only after explicit approval.
3. **Collect attachments.** Read `pr-snippet.md` again now. Collect the targets of markdown image and link references and of `<img src>`/`<video src>` attributes. Skip fenced code blocks, HTML comments, absolute URLs, and anchors. Remove duplicates, since gh refuses to attach the same file twice. Every target must exist inside the output folder and be a supported type: PNG, JPEG, GIF, WebP, SVG, MP4, MOV, or WebM. If any target fails this check, report it and stop.
4. **Build the command.** Take the title from the commit subject when there is one commit, or summarize the commits otherwise. Use the base ref's branch name as the base (mainline, or the base ref given for a stacked branch). Run the command from the output folder, so each `--attach` path matches the reference in the markdown exactly.  You also need `--repo` argument, as the folder is not managed by the git and `gh` command needs to know which repository it is concerning:

   ```bash
   cd <output-folder> && gh pr create --draft \
     --repo <repository-path> \
     --base <base-branch> --head <branch> --title "<title>" \
     --body-file pr-snippet.md \
     --attach videos/<surface>-before-after.mp4 --attach diagrams/<name>-after.png
   ```

5. **Confirm.** Show the title, base, head, draft status, each file to upload with its size, and the exact command. State the consequences plainly:
   - The PR is created immediately and is visible to everyone who can see the repository.
   - Uploaded files are hosted by GitHub and cannot easily be deleted.
   - A draft does not request reviews, but it may start CI and notify repository watchers.

   Run only after an explicit yes. The user may change the title, ask for a ready-for-review PR instead of a draft, or go back to edit the snippet first.
6. **Report** the PR URL. If the command fails partway, report its output and check `gh pr view` before trying again. A blind retry can create a duplicate PR.

## Failure handling

- **Before or after fails to build or launch.** Report the output, skip video for that surface, and continue with diagrams.
- **Scenario diverges between sides** (a step is impossible on one side). This is often the change itself. Show the divergence rather than forcing parity, and note it in the snippet.
- **Nondeterministic recordings** (flaky timing, network). Re-run once. If the problem persists, report it and ask whether to stub the source of nondeterminism.
- **Tooling unavailable after every fallback.** Produce whatever is possible (diagrams need only Mermaid CLI) and list what was skipped.
- **Worktree removal fails** (locked files on Windows). Stop the remaining processes, retry, and report the path if it still fails.
