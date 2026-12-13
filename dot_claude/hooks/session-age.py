#!/usr/bin/env python3
# Hook SessionStart (compact|resume) et UserPromptSubmit : signale une session qui a trop vécu
# (compactions, âge), pour que Claude propose une relève (règle « Workflow coaching »). La taille
# du contexte est l'affaire du mod relais. Seuils passés en arguments par settings.json. Ne bloque
# jamais.
import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

p = argparse.ArgumentParser()
p.add_argument("--compactions", type=int, required=True)
p.add_argument("--days", type=int, required=True)
# TODO : retirer quand plus aucune session ne tourne avec un settings.json d'avant dotfiles#109, qui
# passait encore --context : sans lui, argparse sortirait en code 2 et bloquerait le prompt.
p.add_argument("--context", help=argparse.SUPPRESS)
args = p.parse_args()

try:
    event = json.load(sys.stdin)
    compactions, first = 0, None
    with open(event["transcript_path"], encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"subtype":"compact_boundary"' in line:
                compactions += 1
            if first is None and '"timestamp"' in line:
                try:
                    first = datetime.fromisoformat(json.loads(line)["timestamp"].replace("Z", "+00:00"))
                except (ValueError, KeyError, AttributeError):
                    pass
    days = (datetime.now(timezone.utc) - first).days if first else 0
except Exception:
    sys.exit(0)

# Clés de motif : une nouvelle compaction ou un jour de plus réalerte.
reasons = {}
if compactions >= args.compactions:
    reasons[f"compactions-{compactions}"] = f"compacted {compactions} time(s)"
if days >= args.days:
    reasons[f"days-{days}"] = f"started {days} day(s) ago"

# Une alerte par session et par motif, que l'événement soit SessionStart ou UserPromptSubmit.
session = event.get("session_id")
if session:
    mark = os.path.join(tempfile.gettempdir(), f"claude-session-age-{session}")
    try:
        with open(mark) as f:
            seen = set(f.read().split())
    except OSError:
        seen = set()
    reasons = {k: v for k, v in reasons.items() if k not in seen}
    if reasons:
        try:
            with open(mark, "w") as f:
                f.write(" ".join(seen | reasons.keys()))
        except OSError:
            pass
if not reasons:
    sys.exit(0)

text = ", ".join(reasons.values())
json.dump({"systemMessage": f"Session lourde : {text}.",
           "hookSpecificOutput": {
               "hookEventName": event.get("hook_event_name", "SessionStart"),
               "additionalContext": f"This session has {text}. Apply the \"Workflow coaching\" "
               "rule: propose a handoff to a fresh session at the end of your next reply.",
           }}, sys.stdout)
