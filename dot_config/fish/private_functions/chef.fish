function chef --wraps claude --description 'Start the next chef from BOARD.md in the current directory'
    set -l agents (claude agents --json --all | string collect)
    or return
    set -l live (printf '%s' $agents | jq -r '.[] | select(.name == "chef" and has("pid")) | .id')
    if test -n "$live"
        read -l -P "Un chef tourne encore ($live). Lancer quand même ? [o/N] " answer
        contains -- $answer o O oui; or return 1
    end
    for id in (printf '%s' $agents | jq -r '.[] | select(.kind == "background" and .name == "chef" and (has("pid") | not)) | .id')
        claude rm $id; or return
    end
    claude --agent chef -n chef "Reprends depuis BOARD.md, section Passation." $argv
end
