#!/usr/bin/env python3
# Hook SessionStart (compact|resume) : signale une session qui a trop vécu, pour que Claude
# propose une relève (voir la règle « Workflow coaching »). Ne bloque jamais le démarrage.
import json
import sys
from datetime import datetime, timezone

MAX_COMPACTIONS = 2
MAX_DAYS = 2

try:
    compactions, first = 0, None
    with open(json.load(sys.stdin)["transcript_path"], encoding="utf-8", errors="replace") as f:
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

if compactions >= MAX_COMPACTIONS or days >= MAX_DAYS:
    json.dump({"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": f"This session started {days} day(s) ago and has been compacted "
        f"{compactions} time(s). Apply the \"Workflow coaching\" rule: propose a handoff to a fresh "
        "session at the end of your next reply.",
    }}, sys.stdout)
