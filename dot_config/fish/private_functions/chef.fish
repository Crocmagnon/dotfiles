function chef --wraps claude --description 'Start the next chef from BOARD.md in the current directory'
    claude --agent chef -n chef "Reprends depuis BOARD.md, section Passation." $argv
end
