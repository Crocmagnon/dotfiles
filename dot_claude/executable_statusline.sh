#!/usr/bin/env bash
# Claude Code statusline: model·effort | repo[worktree]:branch*↑↓ #PR | contexte | quotas 5h/7j
# C stabilise la sortie de git et de date.
export LC_ALL=C

input=$(cat)

IFS=$'\x1f' read -r model dir effort tokens pr_num pr_url pr_state q5_used q5_reset q7_used q7_reset < <(jq -r '[
  ((.model.display_name // "?") | ascii_downcase | sub(" \\(.*\\)$"; "")),
  (.workspace.current_dir // .cwd // "."),
  (.effort.level // ""),
  ((.context_window.current_usage | objects | [.input_tokens, .cache_creation_input_tokens, .cache_read_input_tokens] | map(numbers) | add) // 0),
  (.pr.number // ""),
  (.pr.url // ""),
  (.pr.review_state // ""),
  ((.rate_limits.five_hour.used_percentage | numbers | . + 0.5 | floor) // ""),
  ((.rate_limits.five_hour.resets_at | numbers | floor) // ""),
  ((.rate_limits.seven_day.used_percentage | numbers | . + 0.5 | floor) // ""),
  ((.rate_limits.seven_day.resets_at | numbers | floor) // "")
] | map(tostring) | join("\u001f")' <<<"$input")

# Quotas de l'abonnement pour claude-chef-ui : Claude Code ne les passe qu'aux sessions d'un
# abonnement claude.ai, après la première réponse. Plusieurs sessions écrivent : la dernière gagne,
# le fichier temporaire porte le PID pour qu'elles ne se mélangent pas.
usage_dir="${XDG_STATE_HOME:-$HOME/.local/state}/claude-usage"
if usage=$(jq -c --argjson t "$(date +%s)" 'select(.rate_limits) | {written_at: $t, rate_limits}' <<<"$input" 2>/dev/null) &&
  [ -n "$usage" ] && mkdir -p "$usage_dir" 2>/dev/null; then
  tmp="$usage_dir/rate-limits.json.$$"
  { printf '%s\n' "$usage" >"$tmp" && mv -f "$tmp" "$usage_dir/rate-limits.json"; } 2>/dev/null || rm -f "$tmp"
fi

R=$'\e[0m' DIM=$'\e[2m' REPO=$'\e[1;34m' BRANCH=$'\e[35m' PR=$'\e[36m'
RED_FG=$'\e[31m' YEL_FG=$'\e[33m' GRN_FG=$'\e[32m'
LINK=$'\e]8;;' LINKMID=$'\e\\' LINKEND=$'\e]8;;\e\\'
SEP="${DIM} | ${R}"

# Bitbucket/Stash publishes refs/pull-requests/<id>/from; the ref whose tip is the pushed
# branch tip is this branch's PR. Refreshed in the background so a render never waits on it.
pr_id() {
  local sha cache file
  sha=$(git -C "$dir" rev-parse --verify --quiet '@{upstream}') || return
  cache="${XDG_CACHE_HOME:-$HOME/.cache}/claude-statusline"
  file="$cache/$(printf '%s' "$root" | cksum | cut -d' ' -f1)"
  mkdir -p "$cache"
  if [ ! -s "$file" ] || [ -n "$(find "$file" -mmin +5 2>/dev/null)" ]; then
    # Jamais de demande de passphrase ou d'identifiants : en arrière-plan, elle bloquerait ou
    # s'afficherait ailleurs.
    (GIT_SSH_COMMAND="ssh -o BatchMode=yes" GIT_TERMINAL_PROMPT=0 GIT_ASKPASS= git -C "$dir" ls-remote origin 'refs/pull-requests/*/from' >"$file.tmp" 2>/dev/null &&
      mv "$file.tmp" "$file") >/dev/null 2>&1 &
    disown 2>/dev/null
  fi
  awk -v s="$sha" '$1 == s { split($2, p, "/"); print p[3]; exit }' "$file" 2>/dev/null
}

case "$effort" in
  low) effort=L ;; medium) effort=M ;; high) effort=H ;; xhigh) effort=XH ;; max) effort=MAX ;;
esac
out="${DIM}${model}${effort:+·$effort}${R}"

if root=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null); then
  # In a linked worktree the common dir is the main clone's .git, so the two names differ.
  repo=$(basename "$(dirname "$(cd "$dir" && git rev-parse --path-format=absolute --git-common-dir)")")
  wt=$(basename "$root")
  loc="${REPO}${repo}${R}"
  [ "$wt" != "$repo" ] && loc="$loc${DIM}[${R}${REPO}${wt}${R}${DIM}]${R}"

  branch=$(git -C "$dir" rev-parse --abbrev-ref HEAD 2>/dev/null)
  [ -n "$branch" ] && loc="$loc${DIM}:${R}${BRANCH}${branch}${R}"
  [ -n "$(git -C "$dir" status --porcelain --untracked-files=no 2>/dev/null | head -1)" ] && loc="$loc${RED_FG}*${R}"

  if counts=$(git -C "$dir" rev-list --count --left-right '@{upstream}...HEAD' 2>/dev/null); then
    behind=${counts%%[[:space:]]*} ahead=${counts##*[[:space:]]}
    [ "$ahead" -gt 0 ] 2>/dev/null && loc="$loc ${YEL_FG}↑$ahead${R}"
    [ "$behind" -gt 0 ] 2>/dev/null && loc="$loc ${YEL_FG}↓$behind${R}"
  fi

  if [ -n "$pr_num" ]; then
    pr_label="${PR}#${pr_num}${R}"
    case "$pr_state" in
      approved) mark="${GRN_FG}✓${R}" ;;
      changes_requested) mark="${RED_FG}✗${R}" ;;
      pending) mark="${DIM}…${R}" ;;
      draft) pr_label="${DIM}#${pr_num} draft${R}" mark= ;;
      *) mark= ;;
    esac
    [ -n "$pr_url" ] && pr_label="${LINK}${pr_url}${LINKMID}${pr_label}${LINKEND}"
    loc="$loc $pr_label$mark"
  elif pr=$(pr_id) && [ -n "$pr" ]; then
    # ssh://git@host:7999/project/repo.git -> https://host/projects/PROJECT/repos/repo
    url=$(git -C "$dir" remote get-url origin 2>/dev/null |
      sed -E 's#^[a-z+]+://##; s#^[^/@]*@##; s#\.git$##; s#:[0-9]+/#/#; s#^([^/]+)/(.*)/([^/]+)$#https://\1/projects/\U\2\E/repos/\3#')
    case "$url" in
      https://*) loc="$loc ${LINK}${url}/pull-requests/${pr}${LINKMID}${PR}#$pr${R}${LINKEND}" ;;
      *) loc="$loc ${PR}#$pr${R}" ;;
    esac
  fi
  out="$out$SEP$loc"
else
  out="$out$SEP${REPO}$(basename "$dir")${R}"
fi

# Nul ou tout à zéro après /compact jusqu'au prochain appel : rien à afficher.
if [ "$tokens" -gt 0 ] 2>/dev/null; then
  if   [ "$tokens" -ge 180000 ]; then c=$RED_FG
  elif [ "$tokens" -ge 120000 ]; then c=$YEL_FG
  else                                c=$GRN_FG
  fi
  if [ "$tokens" -ge 1000 ]; then label="$(( tokens / 1000 ))k"; else label=$tokens; fi
  out="$out$SEP${c}${label}${R}"
fi

# Quota : le pourcentage seul tant qu'on est dans le rythme ; l'écart entre consommé et temps
# écoulé de la fenêtre colore, et ajoute le temps écoulé et l'heure de reset.
quota() {
  local name=$1 used=$2 reset=$3 win=$4 now elapsed gap c when day
  [ -n "$used" ] || return 0
  if [ -z "$reset" ]; then printf '%s%s%s %s%%' "$DIM" "$name" "$R" "$used"; return; fi
  now=$(date +%s)
  elapsed=$(( (100 * (win - (reset - now)) + win / 2) / win ))
  [ "$elapsed" -lt 0 ] && elapsed=0
  [ "$elapsed" -gt 100 ] && elapsed=100
  gap=$(( used - elapsed ))
  if [ "$gap" -le 10 ] && [ "$used" -lt 90 ]; then
    printf '%s%s%s %s%%' "$DIM" "$name" "$R" "$used"; return
  fi
  if [ "$gap" -le 30 ] && [ "$used" -lt 90 ]; then c=$YEL_FG; else c=$RED_FG; fi
  if [ "$win" -eq 604800 ]; then
    case $(date -d "@$reset" +%u) in
      1) day=lun. ;; 2) day=mar. ;; 3) day=mer. ;; 4) day=jeu. ;; 5) day=ven. ;; 6) day=sam. ;; 7) day=dim. ;;
    esac
    when="$day $(date -d "@$reset" +%H:%M)"
  else
    when=$(date -d "@$reset" +%H:%M)
  fi
  printf '%s%s%s %s%s%%%s%s/%s%%%s %s↻%s%s' "$DIM" "$name" "$R" "$c" "$used" "$R" "$DIM" "$elapsed" "$R" "$c" "$when" "$R"
}

q5=$(quota 5h "$q5_used" "$q5_reset" 18000)
q7=$(quota 7j "$q7_used" "$q7_reset" 604800)
quotas="$q5${q5:+${q7:+ }}$q7"
[ -n "$quotas" ] && out="$out$SEP$quotas"

printf '%s' "$out"
