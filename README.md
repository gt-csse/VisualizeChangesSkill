# VisualizeChanges Skill

A skill to help creating various diagrams / UI videos to show the user-facing changes in PR.  It will help reviewers to grasp the gist of changes quickly.

## Getting started

From Claude's "Customize" screen, upload [SKILL.md](./SKILL.md) in the "Skills" tab with the "Add" button.  It will appear as the `change-visualization` skill.

In Claude Code, go to the work tree from which you want to create a PR.  The changes may be uncommitted, or committed to a topic branch.  Invoke `/change-visualization`.  It compares your work against the default branch (if your PR is based on another branch, pass it as an argument, e.g. `/change-visualization my-parent-branch`), proposes a plan, and after your approval records a side-by-side before/after video that highlights the change.  You can prompt further to tailor the video to the point of the changes.

Along with the video, it creates diagrams showing changes in dependencies, class hierarchies, call order, control flow, schemas, state transitions, and build/deployment topology.  The diagrams are Mermaid, with added, modified, and removed parts color-coded.

## What you get

A folder in the scratch/temp directory containing:

- `pr-snippet.md` — markdown ready to paste into the PR description
- `videos/` — side-by-side MP4 (and GIF fallback), each under 10 MB
- `visual-diffs/` — changed pixels highlighted, for web UIs
- `diagrams/` — Mermaid sources plus rendered SVG/PNG
- `transcripts/` — output diffs for APIs/libraries that have no UI

It will leave no changes on the work tree, and nothing is committed or pushed.  Drag the videos and images into the PR editor to replace the placeholders in the snippet.

## Prerequisites

- Node.js (`npx`) for Playwright, Mermaid CLI, and pixelmatch
- For terminal apps: [VHS](https://github.com/charmbracelet/vhs) or Docker
- `ffmpeg` with `drawtext`, or `uvx` (it falls back to `static-ffmpeg`)

## Examples

See PRs in [VisualizeChangesSkillSample_snake](https://github.com/gt-csse/VisualizeChangesSkillSample_snake) for PRs generated with this skill.
