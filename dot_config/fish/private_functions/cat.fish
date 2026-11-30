function cat --wraps=bat --description 'alias cat bat, images via kitten icat'
  # Images affichées dans le terminal si tous les arguments en sont ; bat si icat échoue
  if isatty stdout; and type -q kitten; and type -q file; and set -q argv[1]; \
      and not string match -qv 'image/*' (file -bL --mime-type -- $argv)
    kitten icat --stdin=no $argv; and return
  end
  if type -q bat
    bat $argv
  else
    command cat $argv
  end
end
