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

The page title is `<repo>: <path in the repo>`, the repo being the last part of the `origin`
remote (the script prints the title it used). List artifacts with that title (`list_artifacts` with `query`, or the Artifact tool's `list`). If one exists, you will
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
  section heading of that exact text (case ignored), at any level below the page title. The
  script stops on a title that matches nothing, or given twice, and lists the headings it knows.
- Each aid is drawn in a dashed box labelled as Claude's reading aid, and the page's
  « Texte du fichier seul » button hides them all.
- Only facts from the document, exact figures and names, nothing new, no opinion, no decision it
  does not take. If the document is unclear or contradicts itself, say so in your reply, not in
  an aid.
- Short: `En bref` under about 120 words plus at most one table or diagram; section aids only
  where the section is long or hard to scan. No aid for a short document. A mermaid diagram of
  more than four boxes reads better as `flowchart TD` than as a long line.
- When the file changes, reread the aids against it and fix them before republishing: a stale
  aid is wrong.

## 3. Mark what changed (a republish only)

Gabriel wants to see what changed since the version he read. Each page carries
`<meta name="md2page-rev" content="<commit>">`, the last commit of the file when it was rendered
(`+dirty` appended when the file had uncommitted changes). Read the existing page, take that
commit and pass it as `--depuis`:

```sh
~/.claude/skills/md2page/md2page.py <doc.md> <scratch>/<name>/page.html --depuis <commit> [...]
```

- Without the meta (page published before this option) or with `+dirty`, the text he read is in no
  commit: render without `--depuis` and say why. Commit the document before publishing, so the next
  republish has a commit to compare to.
- Changed or added blocks (and list items) get a green bar; a replaced one keeps its old source in
  an « Avant » fold; what disappeared without a replacement is listed at the end. Headings show
  « modifié », and the table of contents marks the sections touched. The « Changements seulement »
  button hides everything else, « Nouvelle version seule » hides the marks and the old texts. The comparison is per block (paragraph, table, code block, list
  item): a changed word marks its whole block.
- The aides are not compared: reread them against the changes (step 2).

## 4. Render and look, in one command

```sh
~/.claude/skills/md2page/md2page.py <doc.md> <scratch>/<name>/page.html --aides <aides.md> [--depuis <commit>] --shots
```

`--shots` captures the page with chromium at 1280 px and 390 px wide, light and dark, cut into
pieces `page.<variant>-NN.png`. Look at piece 00 of each variant, and at the pieces holding the
aids, a wide table, a diagram or a code block in a list. Act on every `attention` line it prints
(missing image, element overflowing the width). Fix what you see; a rendering defect of the
script itself goes in your reply. Without chromium (headless servers), say the page was not
looked at. A snap chromium (Ubuntu) cannot read hidden directories: if it fails there, render
into a visible directory such as `~/md2page-tmp/`. Dependencies come through `uv` (inline script metadata); the first run downloads them.

## 5. Publish

Publish the HTML file as `index.html`: `publish_files` with the printed title and `icon`
`document` for a new page. To update one: `get_artifact` for its version and read mode, then
`publish_files` with `slug`, `base_version`, and `shared_live` when the read mode is not `owner`.
Give Gabriel the link and say in one line which aids you added and what you looked at.

## Conventions the script understands

Write them in the documents themselves; GitHub renders them too.

- Callouts: GitHub alerts. `> [!IMPORTANT]` for a decision, `> [!TIP]` for a recommendation,
  `> [!NOTE]`, `> [!WARNING]`, `> [!CAUTION]`; a plain `>` quote is a neutral box.
- Lists nested by 2 spaces, code blocks inside list items, task lists `- [ ]` / `- [x]`.
- Diagrams: ` ```mermaid ` blocks, or box-drawing characters (`┌─┐│└┘`) in a fence with no language.
- Tables of 3 columns or more stack into labelled rows on a phone.
- Relative links point to the file on GitHub or Codeberg, on the upstream branch (the current
  branch when there is none: push it first); elsewhere (Stash) they stay as plain text. Local
  images are embedded.
- Raw HTML passes through, except tags whose content is raw text (`<style>`, `<script>`,
  `<textarea>`…), shown as text so that one quoted in prose cannot swallow the page.
