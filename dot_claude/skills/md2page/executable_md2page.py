#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["markdown-it-py[linkify]==4.3.0", "mdit-py-plugins==0.7.0", "pillow==13.0.0"]
# ///
"""Rend un document Markdown d'un dépôt en page HTML d'artifact, contenu intégral.

md2page.py DOC.md OUT.html [--aides AIDES.md] [--depuis REV] [--shots]

Les aides (résumés, encadrés écrits par la session, hors du document) s'insèrent en encadrés
distincts, qu'un bouton masque. Avec --depuis, les blocs ajoutés ou modifiés depuis cette révision git
sont marqués, et un bouton ne garde qu'eux. Titre « <dépôt>: <chemin> » et pied de page tirés de git. Avec --shots, capture la page
(bureau et téléphone, clair et sombre) avec chromium et la découpe en morceaux lisibles.
"""
import argparse
import base64
import difflib
import html
import mimetypes
import re
import shutil
import subprocess
import sys
from collections import namedtuple
from pathlib import Path
from urllib.parse import quote, unquote

from markdown_it import MarkdownIt
from markdown_it.token import Token
from mdit_py_plugins.anchors import anchors_plugin
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.front_matter import front_matter_plugin
from mdit_py_plugins.tasklists import tasklists_plugin

# Alertes GitHub (> [!NOTE] …) : la convention des encadrés, rendue aussi par le forge.
ALERTS = {"NOTE": "Note", "TIP": "Conseil", "IMPORTANT": "Important", "WARNING": "Attention", "CAUTION": "Prudence"}
ALERT_RE = re.compile(r"^\[!(" + "|".join(ALERTS) + r")\]\s*", re.I)
BOX_DRAWING = re.compile("[─-▟]")
SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:|^#|^//", re.I)
# Le HTML brut du document passe, sauf les balises dont le contenu est du texte brut : citées dans
# la prose (« un élément <style> »), elles avaleraient le reste de la page. Elles s'affichent en texte.
RAW_TEXT_TAG = re.compile(r"<\s*/?\s*(?:script|style|title|textarea|xmp|iframe|noscript|noembed|noframes|plaintext)\b", re.I)


def git(cwd, *args):
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def repo_info(doc):
    top = git(doc.parent, "rev-parse", "--show-toplevel")
    if not top:
        return {"name": doc.parent.name, "rel": doc.name, "line": f"Fichier hors dépôt git : <code>{html.escape(str(doc))}</code>.", "blob": None}
    rel = doc.resolve().relative_to(Path(top).resolve()).as_posix()
    remote = git(top, "remote", "get-url", "origin")
    m = re.match(r"^(?:[a-z+]+://)?(?:[^@/]+@)?([^/:]+)[:/](?:\d+/)?(.+?)(?:\.git)?/?$", remote)
    host, slug = (m.group(1), m.group(2)) if m else ("", "")
    name = slug.rsplit("/", 1)[-1] if slug else Path(git(top, "rev-parse", "--git-common-dir") or top).resolve().parent.name
    branch = git(top, "rev-parse", "--abbrev-ref", "@{u}").split("/", 1)[-1] or git(top, "branch", "--show-current")
    commit = git(top, "log", "-1", "--format=%h du %cs", "--", rel)
    dirty = git(top, "status", "--porcelain", "--", rel)
    rev = git(top, "log", "-1", "--format=%H", "--", rel)
    blob = None
    if host == "github.com" and branch:
        blob = f"https://github.com/{slug}/blob/{branch}/"
    elif host == "codeberg.org" and branch:
        blob = f"https://codeberg.org/{slug}/src/branch/{branch}/"
    if not commit:
        state = "jamais commité"
    else:
        state = f"dernier commit {html.escape(commit)}" + (", modifié depuis, non commité" if dirty else "")
    line = (f"Rendu de <code>{html.escape(rel)}</code>, dépôt {html.escape(name)}, branche "
            f"<code>{html.escape(branch or '?')}</code>, {state}. "
            "Le fichier reste la source : cette page n'en change que la présentation.")
    return {"name": name, "rel": rel, "line": line, "blob": blob, "top": Path(top),
            "rev": rev + ("+dirty" if rev and dirty else "")}


def plain(inline):
    return "".join(c.content for c in inline.children or [] if c.type in ("text", "code_inline")).strip()


def transform(tokens, doc, info):
    """Ajuste les jetons : encadrés, tableaux empilables, schémas, liens et images relatifs."""
    out, heads, col = [], [], 0
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t.type == "blockquote_open":
            t.attrSet("class", "call")
            p, inl = tokens[i + 1], tokens[i + 2] if i + 2 < len(tokens) else None
            if p.type == "paragraph_open" and inl is not None and inl.type == "inline":
                m = ALERT_RE.match(inl.content)
                if m:
                    kind = m.group(1).upper()
                    t.attrSet("class", f"call {kind.lower()}")
                    kids = inl.children
                    kids[0].content = ALERT_RE.sub("", kids[0].content)
                    while kids and (kids[0].type in ("softbreak", "hardbreak") or (kids[0].type == "text" and not kids[0].content)):
                        kids.pop(0)
                    lbl = Token("html_block", "", 0, content=f'<p class="lbl">{ALERTS[kind]}</p>\n')
                    out.append(t)
                    out.append(lbl)
                    if not kids:  # marqueur seul dans son paragraphe
                        i += 4
                        continue
                    i += 1
                    continue
        elif t.type == "table_open":
            heads = []
            j = i
            while tokens[j].type != "tbody_open" and tokens[j].type != "table_close":
                if tokens[j].type == "th_open":
                    heads.append(plain(tokens[j + 1]))
                j += 1
            cls = ["stack"] if len(heads) >= 3 and any(heads) else []
            if not any(heads):
                cls.append("nohead")
            if cls:
                t.attrSet("class", " ".join(cls))
            out.append(Token("html_block", "", 0, content='<div class="scroll">\n'))
        elif t.type == "table_close":
            out.append(t)
            out.append(Token("html_block", "", 0, content="</div>\n"))
            i += 1
            continue
        elif t.type == "tr_open":
            col = 0
        elif t.type == "td_open":
            if col < len(heads):
                t.attrSet("data-l", heads[col])
            col += 1
        elif t.type == "fence":
            lang = t.info.strip().split(" ")[0].lower()
            if lang == "mermaid":
                t = Token("html_block", "", 0, content=f'<pre class="mermaid">{html.escape(t.content)}</pre>\n')
            elif not lang or lang == "text":
                if BOX_DRAWING.search(t.content):
                    t.attrSet("class", "dia")
        elif t.type == "inline":
            for c in t.children or []:
                if c.type == "link_open":
                    href = c.attrGet("href") or ""
                    if href and not SCHEME.match(href):
                        path = unquote(href.split("#")[0])
                        base = info.get("top", doc.parent) if path.startswith("/") else doc.parent
                        target = (base / path.lstrip("/")).resolve()
                        frag = "#" + href.split("#", 1)[1] if "#" in href else ""
                        try:
                            rel = target.relative_to(info["top"].resolve()).as_posix()
                        except (KeyError, ValueError):
                            rel = None
                        if info["blob"] and rel:
                            c.attrSet("href", info["blob"] + quote(rel) + frag)
                        else:
                            c.attrs.pop("href", None)
                            c.attrSet("title", href)
                elif c.type == "image":
                    src = c.attrGet("src") or ""
                    if src and not SCHEME.match(src):
                        f = doc.parent / unquote(src)
                        if f.is_file():
                            mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                            c.attrSet("src", f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode())
                        else:
                            print(f"attention : image introuvable, cassée dans la page : {src}", file=sys.stderr)
        out.append(t)
        i += 1
    return out


LISTS = ("bullet_list_open", "ordered_list_open")
Unit = namedtuple("Unit", "start end map list")


def units(tokens):
    """Unités comparables : chaque bloc de premier niveau, et chaque élément des listes de premier niveau."""
    out, i = [], 0
    while i < len(tokens):
        t = tokens[i]
        if t.level or t.nesting < 0 or not t.map:
            i += 1
            continue
        end = i
        if t.nesting == 1:
            end = next(j for j in range(i + 1, len(tokens)) if tokens[j].level == 0 and tokens[j].nesting == -1)
        if t.type in LISTS:
            j = i + 1
            while j < end:
                if tokens[j].type == "list_item_open" and tokens[j].level == 1:
                    stop = next(k for k in range(j + 1, end) if tokens[k].level == 1 and tokens[k].nesting == -1)
                    out.append(Unit(j, stop, tokens[j].map, i))
                    j = stop
                j += 1
        else:
            out.append(Unit(i, end, t.map, None))
        i = end + 1
    return out


def source(lines, u):
    return "\n".join(lines[u.map[0]:u.map[1]])


def old_source(info, since):
    top, rel = info.get("top"), info["rel"]
    if not top:
        sys.exit("--depuis demande un document dans un dépôt git")
    if not git(top, "rev-parse", "--verify", "--quiet", since + "^{commit}"):
        sys.exit(f"--depuis : révision introuvable dans {top} : {since}")
    r = subprocess.run(["git", "-C", str(top), "show", f"{since}:{rel}"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"--depuis : {rel} n'existe pas dans {since} (fichier renommé ou créé depuis ?)")
    return r.stdout, git(top, "log", "-1", "--format=%h du %cs", since)


def avant(src):
    return Token("html_block", "", 0, content=f'<details class="avant"><summary>Avant</summary>'
                                              f'<pre class="old"><code>{html.escape(src)}</code></pre></details>\n')


def mark_changes(md, tokens, text, old_text):
    """Marque dans `tokens` (avant transform) les unités absentes de l'ancienne version.

    Titres : classe chg (modifié) ou ctx (une section en dessous a changé). Éléments de liste : chg,
    leur liste has-chg. Autres blocs : enveloppés dans un div chg. Un texte remplacé garde son ancienne
    source dans un « Avant » ; ce qui a disparu sans remplaçant est rendu à la suite. Rend
    (nombre d'unités changées, nombre de retraits, HTML des retraits).
    """
    # markdown-it ne coupe que sur \n, \r\n et \r : splitlines() couperait aussi sur U+2028, \x0b, \x0c…
    lines, old_lines = (re.split(r"\r\n|\r|\n", x) for x in (text, old_text))
    new_u, old_u = units(tokens), units(md.parse(old_text, {}))
    norm = lambda lns, u: " ".join(source(lns, u).split())
    olds, news = [norm(old_lines, u) for u in old_u], [norm(lines, u) for u in new_u]
    ops = difflib.SequenceMatcher(None, olds, news, autojunk=False).get_opcodes()
    changed, before, gone = set(), {}, []
    for op, i1, i2, j1, j2 in ops:
        if op in ("replace", "insert"):
            changed.update(range(j1, j2))
        if op == "replace":
            # Chaque unité nouvelle reprend, dans l'ordre, l'ancienne la plus proche (ressemblance d'au moins 0,5).
            free = list(range(i1, i2))
            for j in range(j1, j2):
                best = max(free, key=lambda i: difflib.SequenceMatcher(None, olds[i], news[j]).ratio(), default=None)
                if best is not None and difflib.SequenceMatcher(None, olds[best], news[j]).ratio() >= 0.5:
                    before[j] = old_u[best]
                    free = [i for i in free if i > best]
            paired = {u.start for u in before.values()}
            gone.extend(old_u[i] for i in range(i1, i2) if old_u[i].start not in paired)
        elif op == "delete":
            gone.extend(old_u[i1:i2])
    # Sections : un titre dont la section contient un changement, sans en être un, est le contexte.
    heads = [(k, int(t.tag[1]), t.map) for k, t in enumerate(tokens) if t.type == "heading_open" and t.level == 0 and t.map]
    starts = [new_u[n].map[0] for n in changed]
    own = {new_u[n].start for n in changed}
    for h, (k, lvl, m) in enumerate(heads):
        if k in own:
            continue
        stop = next((hm[0] for _, hl, hm in heads[h + 1:] if hl <= lvl), len(lines) + 1)
        if any(m[1] <= s < stop for s in starts):
            tokens[k].attrSet("class", "ctx")
    title = next((k for k, t in enumerate(tokens) if t.type == "heading_open" and t.tag == "h1"), None)
    for n in sorted(changed, key=lambda n: -new_u[n].start):
        u, t = new_u[n], tokens[new_u[n].start]
        old = [avant(source(old_lines, before[n]))] if n in before else []
        if t.type == "heading_open":
            t.attrSet("class", "chg")
            # Le titre du document part dans le bandeau : un « Avant » resterait orphelin en tête de page.
            tokens[u.end + 1:u.end + 1] = [] if u.start == title else old
        elif u.list is not None:
            t.attrSet("class", "chg")
            tokens[u.list].attrSet("class", "has-chg")
            tokens[u.end:u.end] = old
        else:
            tokens[u.end + 1:u.end + 1] = old + [Token("html_block", "", 0, content="</div>\n")]
            tokens[u.start:u.start] = [Token("html_block", "", 0, content='<div class="chg">\n')]
    rm = ""
    if gone:
        items = "".join(f'<pre class="old"><code>{html.escape(source(old_lines, u))}</code></pre>' for u in gone)
        rm = f'<details class="avant rm" open><summary>Retiré depuis l\'ancienne version ({len(gone)})</summary>{items}</details>\n'
    return len(changed), len(gone), rm


def parser(anchors):
    md = MarkdownIt("gfm-like").use(front_matter_plugin).use(tasklists_plugin).use(footnote_plugin)
    if anchors:
        md.use(anchors_plugin, min_level=1, max_level=4)
    md.add_render_rule("fence", fence_rule)
    md.add_render_rule("front_matter", lambda self, tokens, idx, options, env:
                       f'<pre data-lang="yaml"><code>{html.escape(tokens[idx].content)}</code></pre>\n')
    for kind in ("html_block", "html_inline"):
        md.add_render_rule(kind, raw_html_rule)
    return md


def raw_html_rule(self, tokens, idx, options, env):
    c = tokens[idx].content
    return html.escape(c) if RAW_TEXT_TAG.search(c) else c


AIDE_LABEL = "Aide à la lecture rédigée par Claude, pas le texte validé"


def load_aides(path, doc, info):
    """Lit les aides : chaque « # Titre » vise la section de ce titre, « # En bref » le haut de page."""
    aides, name, buf, fence = {}, None, [], None
    for line in path.read_text(encoding="utf-8").splitlines() + ["# "]:
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if m and (fence is None or m.group(1).startswith(fence)):
            fence = m.group(1) if fence is None else None
        if line.startswith("# ") and fence is None:
            if name:
                if name.casefold() in aides:
                    sys.exit(f"{path} : deux aides « # {name} »")
                md = parser(anchors=False)
                env = {}
                inner = md.renderer.render(transform(md.parse("\n".join(buf), env), doc, info), md.options, env)
                aides[name.casefold()] = (name, f'<aside class="aide"><p class="aide-lbl">{AIDE_LABEL}</p>\n{inner}</aside>\n')
            name, buf = line[2:].strip(), []
        elif name:
            buf.append(line)
        elif line.strip():
            sys.exit(f"{path} : texte avant le premier « # Titre » : {line!r}")
    return aides


def render(doc, aides_path, since=None):
    text = doc.read_text(encoding="utf-8")
    md = parser(anchors=True)
    env = {}
    info = repo_info(doc)
    tokens = md.parse(text, env)
    diff = None
    if since:
        old_text, old_desc = old_source(info, since)
        added, removed, rm = mark_changes(md, tokens, text, old_text)
        diff = {"desc": old_desc, "added": added, "removed": removed}
        if rm:
            tokens.append(Token("html_block", "", 0, content=rm))
    tokens = transform(tokens, doc, info)
    aides = load_aides(aides_path, doc, info) if aides_path else {}
    top = aides.pop("en bref", ("", ""))[1]
    # Un document dont les sections sont des « # » : le premier est le titre, les suivants les sections.
    h1s = sum(1 for t in tokens if t.type == "heading_open" and t.tag == "h1")
    top_lvl = 1 if h1s > 1 else 2
    toc, title, names, k = [], None, [], 0
    while k < len(tokens):
        t = tokens[k]
        if t.type == "heading_open":
            lvl, name = int(t.tag[1]), plain(tokens[k + 1])
            if lvl == 1 and title is None:
                title = k
            else:
                names.append(name)
                if lvl in (top_lvl, top_lvl + 1):
                    toc.append((lvl - top_lvl + 2, t.attrGet("id"), name, t.attrGet("class") in ("chg", "ctx")))
                aide = aides.pop(name.casefold(), None)
                if aide:
                    tokens.insert(k + 3, Token("html_block", "", 0, content=aide[1]))
        k += 1
    if aides:
        listing = "\n  ".join(names)
        sys.exit(f"aides sans section correspondante : {', '.join(n for n, _ in aides.values())}\n"
                 f"titres « # » possibles : En bref, ou l'un de :\n  {listing}")
    if title is not None:
        h1 = md.renderer.render(tokens[title:title + 3], md.options, env)
        del tokens[title:title + 3]
    else:
        h1 = f"<h1>{html.escape(doc.stem)}</h1>"
    body = top + md.renderer.render(tokens, md.options, env)
    if diff:
        diff["sections"] = sum(1 for lvl, _, _, flag in toc if lvl == 2 and flag)
    return info, h1, body, toc, '<pre class="mermaid">' in body, diff


def fence_rule(self, tokens, idx, options, env):
    t = tokens[idx]
    lang = t.info.strip().split(" ")[0]
    cls = f' class="{t.attrGet("class")}"' if t.attrGet("class") else ""
    data = f' data-lang="{html.escape(lang)}"' if lang else ""
    return f'<pre{cls}{data}><code>{html.escape(t.content)}</code></pre>\n'


def toc_html(toc):
    if sum(1 for lvl, _, _, _ in toc if lvl == 2) < 3:
        return "", ""
    mark = lambda flag: ' class="chg"' if flag else ""
    rows = "".join(f'<li class="l{lvl}{" chg" if flag else ""}"><a href="#{html.escape(i)}">{html.escape(n)}</a></li>' for lvl, i, n, flag in toc)
    row = "".join(f'<a{mark(flag)} href="#{html.escape(i)}">{html.escape(n)}</a>' for lvl, i, n, flag in toc if lvl == 2)
    side = f'<nav class="toc" aria-label="Sommaire"><p>Sommaire</p><ol>{rows}</ol></nav>'
    top = f'<nav class="row" aria-label="Sections">{row}</nav>'
    return top, side


CSS = """
/* VOICE travail : document à relire, chaque fait gardé, calme et facile à parcourir
   IDEA une fiche technique bien composée : bandeau de titre, colonne de lecture, sommaire en marge
   PICTURE les tableaux, schémas et encadrés du document lui-même ; rien d'inventé
   COLOUR fond blanc, encre noire, bandeau cobalt, zones bleu pâle ; encadrés aux couleurs des alertes GitHub
   TYPE polices du système (aucune requête externe), Codelia puis monospace pour le code
   LAYOUT bureau large : sommaire collant à gauche, colonne de 78ch ; en dessous de 1200px, rangée de sections ; téléphone : tableaux empilés */
:root{color-scheme:light dark;--bg:light-dark(#fff,#0a0d18);--ink:light-dark(#121418,#e8eaf2);--mut:light-dark(#555b66,#9aa1b2);--line:light-dark(#dfe3ec,#262b3d);--zone:light-dark(#eef2ff,#141a2e);--code:light-dark(#f3f5fa,#121729);--strip:light-dark(#1240e0,#16246b);--strip-ink:#fff;--link:light-dark(#1240e0,#8fa8ff);--note:light-dark(#1f6feb,#58a6ff);--tip:light-dark(#1a7f37,#3fb950);--important:light-dark(#8250df,#b48cff);--warning:light-dark(#9a6700,#d29922);--caution:light-dark(#cf222e,#f85149);--quote:light-dark(#6b7280,#7d8596);--chgc:light-dark(#0d7a6b,#3dd6c0)}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:72px}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif;overflow-x:clip}
.band{padding-block:clamp(24px,4vw,48px);padding-inline:max(5vw,16px)}
.strip{background:var(--strip);color:var(--strip-ink)}
.strip h1{font-size:clamp(28px,4vw,44px);line-height:1.08;letter-spacing:-.02em;margin:0;text-wrap:balance;max-width:32ch}
.strip .meta{margin:12px 0 0;font-size:14px;opacity:.85;overflow-wrap:anywhere}
.strip code{background:rgb(255 255 255/.14);color:inherit}
.wrap{max-width:1100px;margin:0 auto}
.grid{display:grid;grid-template-columns:minmax(0,1fr);gap:48px}
.narrow .wrap{max-width:78ch}
main{max-width:78ch}
h2,main h1{font-size:26px;line-height:1.15;letter-spacing:-.015em;margin:48px 0 12px;padding-top:14px;border-top:2px solid var(--ink)}
h3{font-size:20px;line-height:1.25;margin:32px 0 8px}
h4{font-size:17px;margin:24px 0 6px}
main>:first-child{margin-top:0}
p,li{max-width:78ch}
li{margin:4px 0}
li>p{margin:6px 0}
ul,ol{padding-left:1.4em}
a{color:var(--link);overflow-wrap:anywhere}
a:not([href]){color:inherit;text-decoration:underline dotted}
code{font:.88em "Codelia",ui-monospace,"SF Mono",Menlo,monospace;background:var(--code);border-radius:4px;padding:1px 5px;overflow-wrap:anywhere}
pre{position:relative;overflow-x:auto;tab-size:4;background:var(--code);border:1px solid var(--line);border-radius:8px;padding:14px 16px;margin:14px 0;line-height:1.5}
pre code{background:none;padding:0;font-size:13.5px;overflow-wrap:normal}
pre.dia{background:var(--zone);border-color:color-mix(in srgb,var(--link) 35%,var(--line))}
pre.dia code{font-size:14px;line-height:1.2}
pre.mermaid{background:var(--bg);text-align:center}
.copy{position:absolute;top:6px;right:6px;font:13px system-ui,sans-serif;color:var(--mut);background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:4px 10px;cursor:pointer;opacity:0;transition:opacity .15s}
pre:hover .copy,.copy:focus-visible{opacity:1}
@media(hover:none){.copy{opacity:1}}
.scroll{overflow-x:auto;margin:16px 0;border:1px solid var(--line);border-radius:8px}
table{border-collapse:collapse;width:100%;font-size:14.5px}
th,td{text-align:left;vertical-align:top;padding:8px 12px;border-top:1px solid var(--line)}
th{border-top:0;font-weight:600;background:var(--zone)}
.nohead thead{display:none}
td code,th code,td a{overflow-wrap:break-word}
.nohead tr:first-child td{border-top:0}
td[style*="right"],th[style*="right"]{font-variant-numeric:tabular-nums}
.call{margin:16px 0;padding:10px 16px;border-left:4px solid var(--quote);background:color-mix(in srgb,var(--quote) 7%,var(--bg));border-radius:0 8px 8px 0}
.call>:first-child{margin-top:0}.call>:last-child{margin-bottom:0}
.call .lbl{font-weight:700;margin-bottom:4px}
.note{--quote:var(--note)}.tip{--quote:var(--tip)}.important{--quote:var(--important)}.warning{--quote:var(--warning)}.caution{--quote:var(--caution)}
.call .lbl{color:var(--quote)}
.call.important,.call.tip{background:color-mix(in srgb,var(--quote) 11%,var(--bg))}
.task-list-item{list-style:none;margin-left:-1.4em}
.task-list-item-checkbox{width:16px;height:16px;margin:0 8px 0 0;vertical-align:-2px;accent-color:var(--link)}
hr{border:0;border-top:1px solid var(--line);margin:32px 0}
img{max-width:100%}
.footnotes{font-size:14px;color:var(--mut)}
.row{display:flex;gap:6px;overflow-x:auto;padding:10px max(5vw,16px);background:var(--bg);border-bottom:1px solid var(--line)}
.row a{flex:none;font-size:14px;font-weight:500;color:var(--ink);text-decoration:none;padding:6px 12px;border-radius:999px;background:var(--zone)}
.row a:hover{background:color-mix(in srgb,var(--link) 18%,var(--bg))}
.toc{display:none;font-size:14px}
.toc p{font-weight:700;margin:0 0 8px}
.toc ol{list-style:none;margin:0;padding:0}
.toc li{margin:0;max-width:none}
.toc a{display:block;padding:3px 8px;border-left:2px solid var(--line);color:var(--mut);text-decoration:none;line-height:1.35}
.toc a:hover{color:var(--ink);border-color:var(--link)}
.toc .l2 a{color:var(--ink);font-weight:600;margin-top:6px}
.toc .l3 a{padding-left:20px}
.aide{margin:18px 0 22px;padding:12px 16px;border:1.5px dashed color-mix(in srgb,var(--link) 55%,var(--line));border-radius:10px;background:var(--zone)}
.aide>:last-child{margin-bottom:0}
.aide-lbl{margin:0 0 6px;font-size:13px;font-weight:600;color:var(--mut)}
.plain .aide{display:none}
.only{margin-top:16px;font:600 14px system-ui,sans-serif;color:var(--strip-ink);background:transparent;border:1.5px solid rgb(255 255 255/.6);border-radius:999px;padding:8px 16px;min-height:40px;cursor:pointer}
.only+.only{margin-left:8px}
.only:hover{background:rgb(255 255 255/.12)}
.only[aria-pressed=true]{background:var(--strip-ink);color:var(--strip)}
.only:focus-visible{outline:2px solid var(--strip-ink);outline-offset:2px}
div.chg,li.chg{border-left:4px solid var(--chgc);padding-left:12px;background:color-mix(in srgb,var(--chgc) 9%,var(--bg));border-radius:0 6px 6px 0}
h2.chg::after,h3.chg::after,h4.chg::after,main h1.chg::after,.row a.chg::after,.toc li.chg a::after{content:"modifié";font:600 12px system-ui,sans-serif;color:var(--bg);background:var(--chgc);border-radius:999px;padding:2px 8px;margin-left:10px;vertical-align:middle}
.row a.chg::after,.toc li.chg a::after{content:"●";background:none;color:var(--chgc);padding:0;margin-left:6px}
.toc li.chg a{border-left-color:var(--chgc)}
.avant{margin:8px 0;font-size:14px;color:var(--mut)}
.avant summary{cursor:pointer;font-weight:600}
.avant pre{margin:6px 0;border-style:dashed;opacity:.85}
.clean .avant{display:none}
.clean div.chg,.clean li.chg{border-left:0;padding-left:0;background:none}
.clean h2.chg::after,.clean h3.chg::after,.clean h4.chg::after,.clean main h1.chg::after,.clean .row a.chg::after,.clean .toc li.chg a::after{display:none}
.clean .toc li.chg a{border-left-color:var(--line)}
.only-chg main>:not(.chg):not(.ctx):not(.has-chg):not(.avant):not(.foot){display:none}
.only-chg .has-chg>li:not(.chg){display:none}
.foot{max-width:none;color:var(--mut);font-size:14px;margin-top:56px;padding-top:14px;border-top:1px solid var(--line)}
@media(min-width:900px){.row{position:sticky;top:0;z-index:2}}
@media(min-width:1200px){.row{display:none}.grid.has-toc{grid-template-columns:250px minmax(0,1fr)}.toc{display:block;position:sticky;top:24px;align-self:start;max-height:calc(100vh - 48px);overflow-y:auto}html{scroll-padding-top:24px}}
@media(max-width:600px){pre:not(.mermaid){padding-top:40px}h2,main h1{font-size:22px}table{font-size:13px}th,td{padding:6px 8px}.stack thead{display:none}.stack tr{display:grid;padding-block:8px;border-top:1px solid var(--line)}.stack td{display:flow-root;border:0;padding:3px 8px 3px 8.5em}.stack td::before{content:attr(data-l);float:left;width:7.5em;margin-left:-7.8em;color:var(--mut);font-weight:600}.stack td:empty{display:none}}
"""

SCRIPT = """
{
// « Changements seulement » et « Nouvelle version seule » s'excluent : l'un en allumant l'autre l'éteint.
const toggles = [['only', 'plain', 'md2page-plain', null], ['chg', 'only-chg', 'md2page-chg', 'clean'], ['new', 'clean', 'md2page-new', 'only-chg']];
const keyOf = cls => toggles.find(t => t[1] === cls);
const remember = (key, on) => { try { localStorage.setItem(key, on ? '1' : '0'); } catch (e) {} };
const apply = ([id, cls, key], on) => {
  document.documentElement.classList.toggle(cls, on);
  const btn = document.getElementById(id);
  if (btn) btn.setAttribute('aria-pressed', on);
};
for (const t of toggles) {
  const [id, cls, key, other] = t;
  const btn = document.getElementById(id);
  if (!btn) continue;
  let saved = false;
  try { saved = localStorage.getItem(key) === '1'; } catch (e) {}
  apply(t, saved && !(other && document.documentElement.classList.contains(other)));
  btn.addEventListener('click', () => {
    const on = !document.documentElement.classList.contains(cls);
    apply(t, on);
    remember(key, on);
    if (on && other) { apply(keyOf(other), false); remember(keyOf(other)[2], false); }
  });
}
for (const p of document.querySelectorAll('pre:not(.mermaid):not(.old)')) {
  const b = document.createElement('button');
  b.className = 'copy'; b.type = 'button'; b.textContent = 'Copier';
  b.addEventListener('click', () => {
    navigator.clipboard.writeText(p.querySelector('code').textContent)
      .then(() => { b.textContent = 'Copié'; setTimeout(() => { b.textContent = 'Copier'; }, 1500); })
      .catch(() => { b.textContent = 'Copie refusée'; });
  });
  p.append(b);
}
}
"""

def buttons(body, diff):
    out = ""
    if '<aside class="aide">' in body:
        out += '<button class="only" id="only" type="button" aria-pressed="false">Texte du fichier seul</button>'
    if diff and (diff["added"] or diff["removed"]):
        out += '<button class="only" id="chg" type="button" aria-pressed="false">Changements seulement</button>'
        out += '<button class="only" id="new" type="button" aria-pressed="false">Nouvelle version seule</button>'
    return out


def diff_line(diff):
    if not diff:
        return ""
    if not (diff["added"] or diff["removed"]):
        return f'<p class="meta">Aucun changement depuis <code>{html.escape(diff["desc"])}</code>.</p>'
    return (f'<p class="meta">Depuis <code>{html.escape(diff["desc"])}</code> : {diff["sections"]} section(s) touchée(s), '
            f'{diff["added"]} bloc(s) ou élément(s) de liste ajouté(s) ou modifié(s) (barre verte), '
            f'{diff["removed"]} retiré(s) sans remplaçant.</p>')


MERMAID = """<script src="https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"></script>
<script>{const t=document.documentElement.dataset.theme,d=t?t==='dark':matchMedia('(prefers-color-scheme: dark)').matches;mermaid.initialize({startOnLoad:true,theme:d?'dark':'default'});}</script>"""


def page(doc, aides_path, since=None):
    info, h1, body, toc, mermaid, diff = render(doc, aides_path, since)
    title = f'{info["name"]}: {info["rel"]}'
    top, side = toc_html(toc)
    return title, f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{f'<meta name="md2page-rev" content="{info["rev"]}">' if info.get("rev") else ""}
<title>{html.escape(title)}</title>
<style>{CSS}</style></head><body{'' if side else ' class="narrow"'}>
<header class="strip band"><div class="wrap">{h1}<p class="meta">{html.escape(title)}</p>{diff_line(diff)}{buttons(body, diff)}</div></header>
{top}
<div class="band"><div class="wrap grid{' has-toc' if side else ''}">{side}<main>
{body}
<p class="foot">{info["line"]}</p>
</main></div></div>
<script>{SCRIPT}</script>
{MERMAID if mermaid else ""}
</body></html>
"""


# Sonde injectée dans la copie capturée : hauteur de la page et éléments qui débordent à droite
# (hors blocs qui défilent d'eux-mêmes), écrits dans le titre que --dump-dom rend.
PROBE = """<script>addEventListener('load',()=>setTimeout(()=>{
const W=document.documentElement.clientWidth,skip='pre,.scroll,.row,.toc,.mermaid';
const over=[...document.body.querySelectorAll('*')].filter(e=>!e.closest(skip)&&e.getBoundingClientRect().right>W+1);
document.title='H'+document.documentElement.scrollHeight+' O'+over.length+' '+over.slice(0,3).map(e=>e.tagName.toLowerCase()+(e.className?'.'+e.className:'')).join(' ');
},800))</script>"""


def shots(out, chromium):
    """Capture la page entière en 4 variantes et la découpe ; rend les morceaux par variante."""
    from PIL import Image, ImageChops

    src = out.read_text(encoding="utf-8")
    files = {}
    base = [chromium, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
            "--virtual-time-budget=6000", f"--user-data-dir={out.parent / '.chromium'}"]
    for name, width, theme, step in (("bureau-clair", 1280, "light", 1100), ("bureau-sombre", 1280, "dark", 1100),
                                     ("tel-clair", 390, "light", 1400), ("tel-sombre", 390, "dark", 1400)):
        themed = src.replace("<html ", f'<html data-theme="{theme}" ', 1)
        # chromium headless ne descend pas sous 500 px de fenêtre : la sonde fixe la largeur de la page.
        probe = out.with_name(f"{out.stem}.{name}.probe.html")
        probe.write_text(themed.replace("</head>", f"<style>html{{width:{width}px}}</style></head>", 1)
                         .replace("</body>", PROBE + "</body>", 1), encoding="utf-8")
        dom = subprocess.run([*base, f"--window-size={max(width, 500)},900", "--dump-dom", probe.as_uri()],
                             capture_output=True, text=True, timeout=120).stdout
        probe.unlink()
        m = re.search(r"<title>H(\d+) O(\d+) ?([^<]*)</title>", dom)
        if not m:
            sys.exit(f"{name} : la sonde n'a rien rendu (chromium a-t-il pu lire {out.parent} ?)")
        if int(m.group(2)):
            print(f"attention, {name} : {m.group(2)} éléments débordent à droite, dont {m.group(3)}")
        # Capture plus haute que mesuré, puis rognage du fond uni en bas : la page n'est jamais coupée.
        shot = out.with_name(f"{out.stem}.{name}.html")
        shot.write_text(themed, encoding="utf-8")
        png = out.with_name(f"{out.stem}.{name}.png")
        tall = int(m.group(1)) * 3 // 2 + 1000
        subprocess.run([*base, f"--window-size={width},{tall}", f"--screenshot={png}", shot.as_uri()],
                       capture_output=True, timeout=180)
        shot.unlink()
        if not png.is_file():
            sys.exit(f"{name} : chromium n'a pas écrit {png} (un chromium en snap ne lit ni n'écrit les dossiers cachés)")
        im = Image.open(png).convert("RGB")
        w, h = im.size
        box = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((w - 1, h - 1)))).getbbox()
        bottom = min(h, box[3] + 32) if box else h
        if bottom == h:
            print(f"attention, {name} : la page touche le bas de la capture, elle peut être coupée")
        for old in png.parent.glob(f"{png.stem}-*.png"):
            old.unlink()
        for k, y in enumerate(range(0, bottom, step)):
            part = png.with_name(f"{png.stem}-{k:02d}.png")
            im.crop((0, y, w, min(bottom, y + step))).save(part)
            files.setdefault(name, []).append(part)
        png.unlink()
    shutil.rmtree(out.parent / ".chromium", ignore_errors=True)
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("doc", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--aides", type=Path, help="aides à la lecture : « # En bref » et « # <titre de section> »")
    ap.add_argument("--depuis", metavar="REV", help="marquer ce qui a changé depuis cette révision git du document")
    ap.add_argument("--shots", action="store_true", help="capturer la page (bureau, téléphone, clair, sombre)")
    a = ap.parse_args()
    doc = a.doc.resolve()
    title, text = page(doc, a.aides, a.depuis)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(text, encoding="utf-8")
    print(f"titre : {title}\npage : {a.out.resolve()} ({len(text)} octets)")
    if a.shots:
        chromium = next((shutil.which(c) for c in ("chromium", "chromium-browser", "google-chrome-stable", "google-chrome") if shutil.which(c)), None)
        if not chromium:
            sys.exit("pas de chromium : captures impossibles sur cette machine")
        for name, parts in shots(a.out.resolve(), chromium).items():
            print(f"{name} : {len(parts)} morceaux, {parts[0].parent}/{parts[0].name[:-6]}NN.png")


if __name__ == "__main__":
    main()
