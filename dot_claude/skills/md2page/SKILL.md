---
name: md2page
description: Use when a Markdown document from a repository (plan, design, study, handoff, report) must be shown to Gabriel as an artifact page, or its page republished after the file changed.
---

# md2page

`md2page.py` (next to this file) renders the whole document faithfully as one HTML page: title band,
table of contents, callouts, tables stacked on a phone, diagrams, light and dark themes. Your part
is the reading aids, a look at the result, and publishing. Never rewrite the document's text into
the page by hand: the script keeps every word of it.

## 1. Find the page to update

The page title is `<repo>: <path in the repo>`; the script prints it. List artifacts with that
title (`list_artifacts` with `query`, or the Artifact tool's `list`). If one exists, you will
republish to it, never create a second one.

## 2. Write the reading aids

Gabriel validates the document's text; the aids help him read it and share it, nothing more.
Write them for any document longer than about a screen, in one Markdown file in your scratch
directory (`$CLAUDE_JOB_DIR/tmp` or the session scratchpad), never in the repository:

```markdown
# En bref

What the document is, what it decides or asks, its state, in a few lines;
a small table, a GitHub alert or a ```mermaid diagram when they say it better.

# Contraintes globales

Summary of that section, for a long or dense one only.
```

- `# En bref` goes at the top of the page; any other `# Title` goes right under the document's
  `##` or `###` heading of that exact text (case ignored). The script stops on a title that
  matches nothing and lists the headings it knows.
- Each aid is drawn in a dashed box labelled as Claude's reading aid, and the page's
  « Texte du fichier seul » button hides them all.
- Only facts from the document, exact figures and names, nothing new, no opinion, no decision it
  does not take. If the document is unclear or contradicts itself, say so in your reply, not in
  an aid.
- Short: `En bref` under about 120 words plus at most one table or diagram; section aids only
  where the section is long or hard to scan. No aid for a short document.
- When the file changes, reread the aids against it and fix them before republishing: a stale
  aid is wrong.

## 3. Render and look, in one command

```sh
~/.claude/skills/md2page/md2page.py <doc.md> <scratch>/<name>/page.html --aides <aides.md> --shots
```

`--shots` captures the page with chromium at 1280 px and 390 px wide, light and dark, cut into
pieces `page.<variant>-NN.png`. Look at piece 00 of each variant, and at the pieces holding the
aids, a wide table, a diagram or a code block in a list. Fix what you see; a rendering defect of
the script itself goes in your reply. Without chromium (headless servers), say the page was not
looked at. Dependencies come through `uv` (inline script metadata); the first run downloads them.

## 4. Publish

Publish the HTML file as `index.html`: `publish_files` with the printed title and `icon`
`document` for a new page; with `slug` and `base_version` (from `get_artifact`) to update one.
Give Gabriel the link and say in one line which aids you added and what you looked at.

## Conventions the script understands

Write them in the documents themselves; GitHub renders them too.

- Callouts: GitHub alerts. `> [!IMPORTANT]` for a decision, `> [!TIP]` for a recommendation,
  `> [!NOTE]`, `> [!WARNING]`, `> [!CAUTION]`; a plain `>` quote is a neutral box.
- Lists nested by 2 spaces, code blocks inside list items, task lists `- [ ]` / `- [x]`.
- Diagrams: ` ```mermaid ` blocks, or box-drawing characters (`┌─┐│└┘`) in a fence with no language.
- Tables of 3 columns or more stack into labelled rows on a phone.
- Relative links point to the file on GitHub or Codeberg (upstream branch); local images are
  embedded.
