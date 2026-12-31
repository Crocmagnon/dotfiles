# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

chezmoi source directory for Gabriel's dotfiles. One repo, four machines:

| Machine | OS | `work` | `headless` |
|---|---|---|---|
| Work laptop | Ubuntu 24.04 | true | false |
| Work server | Debian 12 | true | true |
| Personal laptop (Framework) | Arch | false | false |
| Personal desktop | Arch | false | false |

`.chezmoi.toml.tmpl` stores both in `~/.config/chezmoi/chezmoi.toml`: `work` is asked once (`promptBoolOnce`); `headless` is derived from `hostnamectl chassis` (`vm`, `server`, `container`) on the first init, asked only without systemd, and a stored value wins, so fix a wrong guess there. Arch-specific bits test `.chezmoi.osRelease.id "arch"`; per-host bits (Plasma) test `.chezmoi.hostname`.

## Commands

- `chezmoi diff` / `chezmoi status`: what `apply` would change here.
- `chezmoi apply [target]`: deploy (writes to `$HOME`, runs the `run_onchange_*` scripts). Run it yourself once a change is done, after `chezmoi diff` shows only the expected change; then make it take effect without asking (Krohnkite: reload it as described in `docs/krohnkite.md`). Other things outside the repo (`host.config`, keys, YubiKey) stay the user's to run: give them the command.
- `chezmoi cat ~/path/to/target`: render one file for this machine.
- Render for another profile: `chezmoi --override-data '{"work":false,"headless":false}' cat ~/.config/mise/config.toml`. This only overrides `work`/`headless`; Arch/hostname branches still follow the current machine.
- `chezmoi execute-template < file.tmpl`: render an arbitrary template snippet.
- `chezmoi managed` / `chezmoi ignored`: check a target is (not) deployed on this machine.

No build or lint: verification is rendering the affected targets for each profile they touch. Four parts have tests: the scripts of the `retro` and `signaler-spam` skills (`uv run --with pytest pytest .tests/retro -q`, `.tests/signaler-spam`), `veille` (`.tests/veille`) and the `relais` mod, on its deployed target (see its entry below).

## How machine differences are handled

Two mechanisms, pick the right one:

- **Whole file per machine** → `.chezmoiignore` (itself a template). Work-only files (company hosts, k8s helpers, `.netrc`, `.ovh.conf`, jira/stash MCP credentials), personal-only files, desktop-only files (fonts, autostart, `environment.d`) are gated there by target path. A new work-only file needs a line there, not a template guard.
- **Part of a file** → `{{ if get . "work" }}` inside a `.tmpl`. Use `get .` rather than `.work`: templates run with `missingkey=error`, and machines that have not re-run `chezmoi init` lack the key.

Work renders must stay byte-identical when adding personal-only content: use `{{-`/`-}}` trimming so no blank lines or empty directories appear on work machines. Check with `chezmoi diff` on the current (work) machine.

## Template gotchas

- **`{{-` also eats the newline before the tag, gluing headings together.** Put tags on their own line with `-}}` only.
- **chezmoi skips only truly empty renders:** a lone `\n` still creates the file.
- **Never template a file that already contains `{{`** (kitty.conf has some in its comments). Include a small templated file instead (`shell.conf`).
- **Test renders without touching `$HOME`:** `chezmoi --config <tmp.toml> --source . --destination <tmp> execute-template` or `managed`. `--promptBool` matches the prompt *text*, not the key.

## Secrets and encryption

- git-crypt (not chezmoi's age/gpg) encrypts every `encrypted_*` file (`.gitattributes`). chezmoi runs with `encryption = "transparent"`: it strips the `encrypted_` prefix but decrypts nothing. The repo must be `git-crypt unlock`ed for templates to render.
- Once unlocked, never print a rendered template that includes a secret: use `chezmoi apply` without `-v`, and `chezmoi status` for names only.
- Secret values live one per file in `.secrets/encrypted_*` (ignored by chezmoi as a dot-dir) and are pulled into templates with `{{ include ".secrets/encrypted_<name>" | trim }}`. Scripts needing a secret at runtime reference the source path (`joinPath .chezmoi.sourceDir ".secrets/..."`) rather than inlining it.
- Work material — company hostnames, URLs, credentials, keyservers — goes in `.secrets/` or an `encrypted_` file, never in plaintext templates. Whole binary files (fonts, credential JSONs) are encrypted in place with the `encrypted_` prefix.
- The agenix identity of the personal desktops (`~/.config/agenix/identity.txt`, see the nixos-config `CLAUDE.md`) is `dot_config/private_agenix/encrypted_private_identity.txt`, ignored on work machines.
- Per-host overrides (`host.config` included by `git/config` and `ssh/config`) are local per machine and not in this repo.

## Layout notes

- `run_onchange_after_*.sh.tmpl`: post-apply hooks, re-run when their rendered content changes. To re-trigger on another file's change, embed its hash in a comment (`{{ include "..." | sha256sum }}`, see `fisher-update`). Scripts guard with `command -v … || exit 0` because tools may not be installed yet, and put `{{ lookPath "…" }}` in a comment: chezmoi records the hash even when the guard exits, so without it the script would not run again once the tool appears. A script whose whole body is inside `{{ if }}` renders empty and is skipped on other machines.
- `.chezmoidata/*.yaml`: data driving scripts — Plasma `kwriteconfig` keys (only changed keys, optionally `hosts:`-restricted), pinned Rotatrix version.
- Plasma settings (`plasma.yaml`) are written by `~/.local/bin/plasma-settings` at every login, before KWin (`plasma-settings.service`, wanted by `plasma-kwin_wayland.service`), and by `run_onchange_after_plasma.sh` when they change (it holds the script's hash). kglobalaccel, inside KWin, reads `kglobalshortcutsrc` when it starts and rewrites the whole file from memory at logout, so a shortcut written during a session was lost (laptop, 01/11/2026): a shortcut change takes effect at the next login. A versioned key changed in the GUI comes back at the next login.
- `.chezmoitemplates/starship.toml`: shared starship config, rendered twice with a palette (`starship.toml.tmpl` light, `starship-mocha.toml.tmpl` dark); `conf.d/theme-auto.fish` switches between them.
- `.chezmoiremove` (absent when empty): targets to delete from `$HOME` on apply. When removing a file from the repo, add its target here so it disappears from machines too, then drop the entry once every machine has applied: a stale entry deletes any file later recreated at that path.
- `dot_claude/`: Claude Code settings and personal rules, templated per work/personal (work: Stash rules; personal: French; curl/wget allowed so Claude can probe deployed services, `curl | bash` is left to the auto-mode classifier, which blocks downloaded code by default). Runtime state under `~/.claude` is listed in `.chezmoiignore`, and so is everything under `~/.claude/skills` but our own skills, each re-included there (`md2page`, `relecture` and `retro` everywhere, `tempo-timesheet` at work, `signaler-spam` on personal machines). `md2page` renders a repo's Markdown document as an artifact page; its script runs through `uv run --script` and captures the page with chromium. `relecture` is the method an independent reviewer subagent reads from its brief, and what the launching session puts in that brief; it is forge-neutral (GitHub at home, Stash at work). `retro` is the weekly retrospective of the Claude Code setup: its `mesure.py` (`uv run --script`, read-only) condenses atuin's threads into weekly figures, then the skill reads the changelog, Readeck articles tagged `ia` (`~/.config/readeck/config`) and the rules and skills, and proposes at most three changes. `signaler-spam` investigates a spam received (read-only on the Thunderbird profile), blocks its sender on every Migadu domain (key in the keyring, `secret-tool`, to store on each machine) and opens the abuse reports as Thunderbird drafts; its table of abuse desks is completed after each case, without any alias or ticket number (public repo). This repo registers no user-scope MCP server. Project-scoped ones live in that project's `.mcp.json` and read their token from a chezmoi-managed file (`~/.config/paperless-mcp/token` for `~/pCloudSync/paperless`, personal machines only). Home Assistant too: `home-assistant` in `~/pCloudSync/Home Assistant` (`~/.config/ha-mcp/token`) and `ha-parents` in `~/pCloudSync/Home Assistant parents` (`token-parents`), so neither HA is reachable elsewhere.
- `dot_claude/mods/relais/` (every machine): the mod that rewrites `state.md`, runs `/clear` and resumes at the context threshold. Read `docs/relais.md` before touching it. Its tests run on the deployed target: `chezmoi apply ~/.claude/mods/relais`, then `claude plugin test ~/.claude/mods/relais`.
- Tools come from mise (`dot_config/mise/config.toml.tmpl`), split into common/work/personal. On Arch, some come from pacman instead, declared in the `arch-config` repo (decman), which owns everything outside `$HOME` on the Arch desktops; its `CLAUDE.md` lists which and why. On the work machines, tools not listed here come from apt (laptop) or a local mise config (server).
- Claude Code comes from its native installer (`run_once_after_claude-install.sh`, every machine) into `~/.local/bin`, and updates itself. User units that call it must not rely on the PATH Plasma imports: `ranger-impressions-3d.service` sets its own.
- SolidCraft (personal desktops) is an AppImage downloaded once into `~/Applications` by `run_once_after_solidcraft-install.sh.tmpl`, then updated by its own in-app updater (stable releases, about one a day: too often for the AUR). Its AppRun writes the menu entry, icons and (after 0.22) `~/.local/bin/solidcraft-cli` on each launch: don't manage those here, and don't use `.chezmoiexternal` for it (it would fight the updater). Since 0.22.1 the app adds itself as an MCP server to Claude Code at each launch (`~/.claude.json`, entry `solidcraft`), so it is not declared here. It uses the CLI next to its own binary: from the AppImage, a `/tmp/.mount_…` path gone once it closes. `environment.d/60-solidcraft.conf` sets `SOLIDCRAFT_CLI` to the wrapper instead; it takes effect at the next login.
- `ranger-impressions-3d` (`dot_local/bin`, user `.path`/`.service`, enabled by its `run_onchange` script; personal Arch desktops only): sorts `~/pCloudSync/Projets/Impressions 3D/_Inbox` by asking `claude -p` for a JSON plan. Every machine runs it on the same pCloud folder, so it takes a per-host lock file in the inbox; the inbox must always end empty, or the `.path` unit retriggers in a loop.
- `veille` (`dot_local/bin`, personal Arch desktops): run by hand in a tab, suspends the PC once every Claude Code session has finished or waits for an answer; Ctrl-C or the notification's button cancels. It reads Claude Code's internal files (`~/.claude/sessions/*.json`, the date of the last transcript entry, shells started through `shell-snapshots/`), so check them there first if it never suspends or suspends too early after an update. Rules and the real cases behind them: `docs/plans/2026-12-31-veille-design.md`.
- `bitwarden-float` (`dot_local/share/kwin/scripts`, personal Arch desktops, enabled in `plasma.yaml`): our own KWin script. Firefox opens Bitwarden's popout window as "Mozilla Firefox" and sets its title afterwards, while Krohnkite decides tile/float only when a window appears, so a `floatConfig` title rule never matches (12/11/2026). The script waits for the title, then invokes Krohnkite's `KrohnkiteToggleFloat` shortcut through kglobalaccel: the window tiles for an instant, then floats. A newly enabled KWin script is loaded by `qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.start`, not by `reconfigure`.
- `docs/` (plans, designs, studies) is versioned but chezmoi-ignored. The repo is public: work material only in `encrypted_` files, and no raw data dumps (archive those in pCloud).
- niri (with Dux Shell) was the main session on the Arch desktops from 30/10 to 01/11/2026, then dropped for Karousel, then Krohnkite, on Plasma. Its config and the workarounds it needed (portals, `environment.d` KDE variables, Nautilus kept away, light/dark relay) are in git history (`git log -i --grep=niri`).
- Krohnkite (every Plasma machine): automatic tiling as a KWin script, two versions (0.9 fork on Plasma 6, 0.8.1 patched on Plasma 5) with different setting and shortcut names. Read `docs/krohnkite.md` before touching it, its shortcuts in `plasma.yaml` or its KWin effects.

## gpg-agent and SSH

- **gpg-agent is the SSH agent (except on headless machines, below), and GnuPG stays in `~/.gnupg`.** Arch does not export `SSH_AUTH_SOCK` for it: `environment.d/50-gpg-agent.conf.tmpl` sets it for the Arch graphical session, `config.fish` for every fish, except over `ssh -A`, where the forwarded agent is kept.
- **Headless machines use OpenSSH's `ssh-agent` instead** (`~/.ssh/agent.sock`, started by the first fish that finds it dead). Without a display, gpg-agent's pinentry-curses opens on the startup TTY, i.e. the last fish started, often another Herdr pane or a Claude session, and breaks it (18/11/2026). With ssh-agent, ssh asks the passphrase in its own terminal and `AddKeysToAgent` keeps it until the agent dies. A forwarded agent (`ssh -A`) is recognised by its live `/tmp/ssh-*` socket, not by `SSH_CONNECTION`, which multiplexer panes inherit. gpg no longer goes through pinentry there either: `gpg.conf` sets `pinentry-mode loopback`, so gpg asks in its own terminal, and fails at once without one (a commit signed from Claude Code while the passphrase is not cached: the user runs `echo | gpg --clearsign >/dev/null` in their shell, then the cache lasts until the agent restarts, 400 days at most). `updatestartuptty`, gpg-agent's SSH support and its pinentry-curses are gone from headless machines.
- **gpg-agent starts about 1 s before the Plasma session, without a display.** SSH requests carry no display, so pinentry needs `updatestartuptty`, run by `autostart/gpg-agent-display.desktop` and by every interactive fish except on headless machines. Never run `updatestartuptty` from a display-less ssh command (VM tests): it wipes the display.
- **On the Arch desktops, pinentry-qt keeps passphrases in KWallet** (`PINENTRY_KDE_USE_WALLET`), which PAM unlocks at autologin. The PAM side and how to check the wallet live in arch-config.
- **Two git identities.** Work (default on work machines) signs with GPG, the primary of the one RSA key set as `user.signingkey` (with `!`) in `host.config`: CDS only knows primary key IDs (ovh/cds#7891), so the per-machine signing subkeys stay unused until it does. Personal (`git/perso.config`: everywhere on personal machines, GitHub/Codeberg remotes on work machines via `includeIf hasconfig:remote.*.url`) signs with the machine's SSH key. A new machine's SSH key goes in `git/allowed_signers` and as a signing key on GitHub and Codeberg.

## Conventions

- Comments inside the files are written in French; commit messages in English, one short line.
- Private files use chezmoi's `private_` prefix (0600/0700), executables `executable_`, symlinks `symlink_`.
- Top-level repo files that aren't dotfiles (README, LICENSE, this file) must be listed in `.chezmoiignore`.
