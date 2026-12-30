# Skill `signaler-spam`

Two investigations (28 and 30/12/2026) redid the same searches: Thunderbird profile, abuse contacts,
draft-opening script. The skill keeps what they learned.

## Approaches

- Skill text only: every session rewrites the scripts. Rejected.
- Fully automatic tool: misjudges ambiguous cases (a legitimate site that was hacked). Rejected.
- **Chosen**: a skill for the judgement, scripts for the mechanical part, on personal machines only.

## Parts (`dot_claude/skills/signaler-spam/`)

All scripts, in `scripts/`: Python, standard library, French messages.

- `SKILL.md`: the steps, the known abuse contacts and their traps (completed after each case).
- `migadu-block.py`: blocks senders on every domain of the Migadu account. It lives in the skill
  (Gabriel, 30/12), not in `~/.local/bin`.
- `analyse.py`, never opens a link, never writes to the Thunderbird profile:
  - `chercher MOTIF [--depuis JOURS] [--dossier NOM]… [--corps] [--resume]`: lists matching mails, newest
    first (folder, date, From, Subject, Message-ID); `--corps` also searches the text and headers,
    `--resume` gives the count per sender domain.
  - `lire ID|FICHIER`: headers that matter and the decoded text (replies from abuse desks).
  - `analyser --sortie DIR ID|FICHIER…`: facts of each mail, abuse contacts (RDAP), and one `.txt`
    attachment per mail in DIR.
- `brouillons.py FICHIER.json [--afficher]`: opens one Thunderbird compose window per report.
  Sends nothing.

## Decisions

- Attachments are `.txt`: AWS refuses `.eml`. `X-Mozilla-*` lines are dropped.
- Every address of Gabriel is masked in attachments, the main one included: a desk may forward the
  attachment to its customer without the sender's address (Gabriel, 30/12).
- Links are defanged in the drafts' text.
- Blocking needs no question once the phishing is established, except for a shared provider.

## Later

- Web forms (Google, Safe Browsing) stay manual.
- No history of cases beyond the contacts table.
