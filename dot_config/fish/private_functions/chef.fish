function chef --wraps claude --description 'Start the next chef in the current directory'
    set -l agents (claude agents --json --all | string collect)
    or return
    set -l relay (chef-board chef handover status --json 2>/dev/null | jq -r 'select(. != null and .state != "failed") | "\(.id) (\(.state))"')
    if test -n "$relay"
        read -l -P "Une relève du chef est ouverte ($relay). Lancer quand même ? [o/N] " answer
        contains -- $answer o O oui; or return 1
    end
    set -l live (printf '%s' $agents | jq -r '.[] | select(.name == "chef" and has("pid")) | .id')
    if test -n "$live"
        read -l -P "Un chef tourne encore ($live). Lancer quand même ? [o/N] " answer
        contains -- $answer o O oui; or return 1
    end
    for id in (printf '%s' $agents | jq -r '.[] | select(.kind == "background" and .name == "chef" and (has("pid") | not)) | .id')
        claude rm $id; or return
    end
    claude --agent chef -n chef "Reprends depuis la dernière passation (chef-board get handover)." $argv
end
