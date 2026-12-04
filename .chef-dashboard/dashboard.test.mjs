import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const html = readFileSync(new URL("../dot_claude/chef/dashboard.html", import.meta.url), "utf8");
const view = html.match(/<script id="view">([\s\S]*?)<\/script>/);
if (view) vm.runInThisContext(view[1]);
const V = globalThis.ChefView;

const at = (iso) => new Date(iso);

test("ChefView is exposed", () => {
  assert.equal(typeof V, "object");
});

test("parisDay uses the Paris calendar day", () => {
  assert.equal(V.parisDay("2026-12-03T23:30:00Z"), "2026-12-04");
  assert.equal(V.parisDay("2026-07-01T22:30:00Z"), "2026-07-02");
  assert.equal(V.parisDay("2026-12-03T22:30:00Z"), "2026-12-03");
});

test("formatParis: today, yesterday, older", () => {
  const now = at("2026-12-04T10:00:00Z");
  assert.equal(V.formatParis("2026-12-04T08:05:00Z", now), "9 h 05");
  assert.equal(V.formatParis("2026-12-03T22:40:00Z", now), "hier 23 h 40");
  assert.equal(V.formatParis("2026-12-02T22:40:00Z", now), "2 déc. 23 h 40");
});

test("formatAge", () => {
  const now = at("2026-12-04T10:00:00Z");
  assert.equal(V.formatAge("2026-12-04T09:59:30Z", now), "à l'instant");
  assert.equal(V.formatAge("2026-12-04T09:55:00Z", now), "5 min");
  assert.equal(V.formatAge("2026-12-04T08:00:00Z", now), "2 h");
  assert.equal(V.formatAge("2026-12-01T10:00:00Z", now), "3 j");
});

test("isStale beyond 30 minutes", () => {
  const now = at("2026-12-04T10:00:00Z");
  assert.equal(V.isStale("2026-12-04T09:29:00Z", now), true);
  assert.equal(V.isStale("2026-12-04T09:31:00Z", now), false);
});

test("openPoints: open only, priority ascending, unsorted last by createdAt", () => {
  const pts = [
    { id: "p2", open: true, priority: 2, createdAt: "2026-12-04T09:00:00Z" },
    { id: "none-old", open: true, createdAt: "2026-12-04T07:00:00Z" },
    { id: "p1", open: true, priority: 1, createdAt: "2026-12-04T09:30:00Z" },
    { id: "none-new", open: true, createdAt: "2026-12-04T09:45:00Z" },
    { id: "closed", open: false, priority: 1, createdAt: "2026-12-04T06:00:00Z" },
  ];
  assert.deepStrictEqual(V.openPoints(pts).map((p) => p.id), ["p1", "p2", "none-old", "none-new"]);
});

test("linkify: only https, trailing punctuation outside", () => {
  assert.deepStrictEqual(V.linkify("voir https://x.io/a."), [
    { text: "voir " }, { href: "https://x.io/a" }, { text: "." },
  ]);
  assert.deepStrictEqual(V.linkify("(https://x.io/b)"), [
    { text: "(" }, { href: "https://x.io/b" }, { text: ")" },
  ]);
  assert.deepStrictEqual(V.linkify("https://x.io/c;:!?"), [
    { href: "https://x.io/c" }, { text: ";:!?" },
  ]);
  assert.deepStrictEqual(V.linkify("javascript:alert(1)"), [{ text: "javascript:alert(1)" }]);
  assert.deepStrictEqual(V.linkify("http://x.io"), [{ text: "http://x.io" }]);
  const parts = V.linkify('https://x.io/?q="a"');
  for (const p of parts) if (p.href) assert.ok(!p.href.includes('"'), p.href);
  assert.ok(parts.some((p) => p.href));
});

test("escapeHtml", () => {
  assert.equal(V.escapeHtml("<b a=\"x\">&'"), "&lt;b a=&quot;x&quot;&gt;&amp;&#39;");
});

test("headline", () => {
  assert.equal(V.headline(0), "Rien ne t'attend");
  assert.equal(V.headline(1), "1 point t'attend");
  assert.equal(V.headline(3), "3 points t'attendent");
});

test("kindLabel and attachCommand", () => {
  assert.equal(V.kindLabel("approval"), "Accord à donner");
  assert.equal(V.kindLabel("question"), "Question");
  assert.equal(V.kindLabel("decision"), "Décision");
  assert.equal(V.kindLabel("pr"), "PR");
  assert.equal(V.kindLabel("trial"), "Essai");
  assert.equal(V.kindLabel("commitment"), "Engagement");
  assert.equal(V.kindLabel("idea"), "Idée");
  assert.equal(V.kindLabel("autre"), "autre");
  assert.equal(V.attachCommand("a1b2c3d4"), "claude attach a1b2c3d4");
});

test("counts: doneToday uses the Paris day", () => {
  const now = at("2026-12-04T10:00:00Z");
  const sessions = [{ state: "you" }, { state: "run" }, { state: "run" }, { state: "hold" }, { state: "done" }];
  const points = [{ open: true }, { open: true }, { open: false }];
  const done = [{ at: "2026-12-03T23:30:00Z" }, { at: "2026-12-03T22:30:00Z" }, { at: "2026-12-04T09:00:00Z" }];
  assert.deepStrictEqual(V.counts(sessions, points, done, now), {
    sessions: 4, run: 2, hold: 1, waitingPoints: 2, doneToday: 2,
  });
});

test("invalid dates never throw", () => {
  const now = at("2026-12-04T10:00:00Z");
  assert.equal(V.parisDay("hier"), "");
  assert.equal(V.formatParis("hier", now), "date inconnue");
  assert.equal(V.formatAge("hier", now), "date inconnue");
  assert.equal(V.isStale("hier", now), true);
  assert.equal(V.counts([], [], [{ at: "hier" }, { at: "2026-12-04T09:00:00Z" }], now).doneToday, 1);
});

test("kindLabel ignores inherited properties", () => {
  assert.equal(V.kindLabel("constructor"), "constructor");
  assert.equal(V.kindLabel("__proto__"), "__proto__");
});

test("laterOrder: dated first by due, then commitments, then ideas, oldest first", () => {
  const later = [
    { id: "idea", kind: "idea", createdAt: "2026-12-01T00:00:00Z" },
    { id: "c-new", kind: "commitment", createdAt: "2026-12-03T00:00:00Z" },
    { id: "due-far", kind: "commitment", due: "2026-12-20", createdAt: "2026-12-03T00:00:00Z" },
    { id: "c-old", kind: "commitment", createdAt: "2026-12-02T00:00:00Z" },
    { id: "due-near", kind: "idea", due: "2026-12-09", createdAt: "2026-12-04T00:00:00Z" },
    { id: "bad-due", kind: "commitment", due: "bientôt", createdAt: "2026-12-01T00:00:00Z" },
    { id: "loose-due", kind: "commitment", due: "semaine 50", createdAt: "2026-12-01T01:00:00Z" },
  ];
  assert.deepStrictEqual(V.laterOrder(later).map((l) => l.id), ["due-near", "due-far", "bad-due", "loose-due", "c-old", "c-new", "idea"]);
  assert.equal(later[0].id, "idea");
});

test("figures: singular and plural labels", () => {
  assert.deepStrictEqual(V.figureLabels({ sessions: 1, run: 1, hold: 1, doneToday: 1 }),
    { sessions: "session", run: "travaille", hold: "attend une ressource ou une autre session", doneToday: "fait aujourd'hui" });
  assert.deepStrictEqual(V.figureLabels({ sessions: 0, run: 2, hold: 3, doneToday: 0 }),
    { sessions: "sessions", run: "travaillent", hold: "attendent une ressource ou une autre session", doneToday: "faits aujourd'hui" });
});
