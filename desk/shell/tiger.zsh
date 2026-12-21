# Show a line at a prompt without accepting it. Only interactive, job-controlled shells.
[[ -o interactive && -o monitor && -t 0 && -n $XDG_RUNTIME_DIR ]] || return 0
# Show the folder, with a warning for root and a hint after a failed command.
# Put TIGER_PROMPT=kali in ~/.zshrc, before the line that loads this file, to keep Kali's own.
if [[ ${TIGER_PROMPT-} != kali ]]; then
  PROMPT=$'%(?..%F{1}%?%f %F{8}Super / shows commands with a name like this%f\n\n)%(#.%F{3}root%f .)%F{8}%~%f '
  NEWLINE_BEFORE_PROMPT=no
  RPROMPT=''
fi
[[ -d $XDG_RUNTIME_DIR && -O $XDG_RUNTIME_DIR && ! -L $XDG_RUNTIME_DIR ]] || return 0
(( ! ${+_tiger_dir} && ! ${+functions[TRAPUSR1]} )) || return 0
zmodload zsh/datetime || return 0
zmodload -F zsh/files b:zf_mv b:zf_rm || return 0
autoload -Uz add-zsh-hook add-zle-hook-widget
typeset -g _tiger_dir=$XDG_RUNTIME_DIR/tigershell
typeset -g _tiger_id="$$-$EPOCHREALTIME" _tiger_word='' _tiger_ready=0
typeset -g _tiger_hint='' _tiger_behind=0 _tiger_ran=0 _tiger_dot=0
(umask 077; command mkdir -p -- "$_tiger_dir/shells") || return 0
[[ -O $_tiger_dir && ! -L $_tiger_dir && -O $_tiger_dir/shells && ! -L $_tiger_dir/shells ]] || return 0

_tiger_register() {
  emulate -L zsh
  local tmp="$_tiger_dir/shells/.$$"
  (umask 077; printf '%s\0' "$$" "$PPID" "$_tiger_id" "$PWD" "$_tiger_ready" >| "$tmp") &&
    zf_mv -f -- "$tmp" "$_tiger_dir/shells/$$"
}

# Set a dot only on the desk's default tab format. Keep renamed tabs intact.
_tiger_tab() {
  emulate -L zsh
  local current title
  current=$(qdbus6 "$KONSOLE_DBUS_SERVICE" "$KONSOLE_DBUS_SESSION" tabTitleFormat 0 2>/dev/null) || return 0
  title=$(qdbus6 "$KONSOLE_DBUS_SERVICE" "$KONSOLE_DBUS_SESSION" title 1 2>/dev/null) || return 0
  if [[ $1 == mark ]]; then
    [[ $current == '%d' && -n $title && $title != '● '* && $title != *%* ]] || return 0
    _tiger_dot="● $title"
    title=$_tiger_dot
  else
    [[ $current == "$_tiger_dot" && $title == "$_tiger_dot" ]] || return 0
    title=${title#● }
  fi
  qdbus6 "$KONSOLE_DBUS_SERVICE" "$KONSOLE_DBUS_SESSION" setTitle 1 "$title" >/dev/null 2>&1
  # setTitle updates the painted label and also replaces its live folder format.
  if [[ $1 == clear ]]; then
    qdbus6 "$KONSOLE_DBUS_SERVICE" "$KONSOLE_DBUS_SESSION" setTabTitleFormat 0 '%d' >/dev/null 2>&1
  fi
  return 0
}
typeset -g _tiger_last='' _tiger_start='' _tiger_elapsed=0 _tiger_status=0
_tiger_started() {
  _tiger_ran=1
  _tiger_start=$EPOCHSECONDS
  _tiger_last=$1
}
_tiger_finished() {
  local exit_code=$?
  emulate -L zsh
  _tiger_behind=0
  (( _tiger_ran )) || return 0
  _tiger_status=$exit_code
  _tiger_elapsed=$(( EPOCHSECONDS - _tiger_start ))
  _tiger_ran=0
  [[ -n $KONSOLE_DBUS_SERVICE && $KONSOLE_DBUS_SESSION == /Sessions/<-> &&
     $KONSOLE_DBUS_WINDOW == /Windows/<-> && -n $commands[qdbus6] ]] || return 0
  local active
  active=$(qdbus6 "$KONSOLE_DBUS_SERVICE" "$KONSOLE_DBUS_WINDOW" currentSession 2>/dev/null) || return 0
  if [[ $active == <-> && $KONSOLE_DBUS_SESSION != "/Sessions/$active" ]]; then
    _tiger_behind=1
    _tiger_tab mark
  fi
  return 0
}

_tiger_prompt() {
  _tiger_ready=$((1 - _tiger_behind))
  _tiger_hint=''
  _tiger_register
  [[ $TERM == (xterm*|konsole*) ]] && printf '\e[?1004h' > /dev/tty
  return 0
}

_tiger_busy() {
  [[ -n $_tiger_hint && $POSTDISPLAY == "$_tiger_hint" ]] && POSTDISPLAY=''
  _tiger_hint=''
  if [[ $_tiger_ready == 1 && -n $_tiger_word ]]; then
    _tiger_word=''
    local tmp="$_tiger_dir/.typing-$$"
    (umask 077; print -rn -- '' >| "$tmp") && zf_mv -f -- "$tmp" "$_tiger_dir/typing"
  fi
  _tiger_ready=0
  [[ $TERM == (xterm*|konsole*) ]] && printf '\e[?1004l' > /dev/tty
  _tiger_register
  return 0
}

_tiger_colors() {
  emulate -L zsh
  region_highlight=("${(@)region_highlight:#*memo=tigershell}")
  [[ ${TIGER_PROMPT-} != kali && -z ${functions[_zsh_highlight]-} ]] || return 0
  (( ${#BUFFER} <= 4096 )) || return 0
  local token tail=$BUFFER
  local -i start=0 end=0 color
  for token in "$@"; do
    # Only color literal spans. Avoid reinterpreting quoting or substituting variables.
    while [[ $tail == [[:space:]]* ]]; do tail=${tail[2,-1]}; (( ++end )); done
    [[ -n $token && $tail == "$token"* ]] || break
    start=$end
    (( end += ${#token} ))
    tail=${tail[${#token}+1,-1]}
    if (( ! color )); then color=4
    elif [[ $token == -* ]]; then color=5
    else color=2
    fi
    region_highlight+=("$start $end fg=$color memo=tigershell")
  done
}

_tiger_redraw() {
  emulate -L zsh
  [[ $_tiger_ready == 1 ]] || return 0
  # A one-word expansion is a scalar in zsh. Index an explicit array so
  # a command without arguments does not collapse to its first character.
  local -a tokens
  tokens=("${(@z)BUFFER}")
  if [[ -n $_tiger_hint ]]; then
    [[ $POSTDISPLAY == "$_tiger_hint" ]] && POSTDISPLAY=''
    _tiger_hint=''
  fi
  _tiger_colors "${tokens[@]}"
  local first=${tokens[1]-}
  # The helper needs a program name only. Never publish the rest of the line.
  [[ $first == [[:alnum:]]* && $first != *[^[:alnum:]_.+-]* ]] || first=''
  [[ $first != $_tiger_word ]] || return 0
  _tiger_word=$first
  local tmp="$_tiger_dir/.typing-$$"
  (umask 077; print -rn -- "$first" >| "$tmp") && zf_mv -f -- "$tmp" "$_tiger_dir/typing"
  return 0
}

_tiger_receive() {
  emulate -L zsh
  local line="$_tiger_dir/line" target="$_tiger_dir/line.target" text=''
  [[ $_tiger_ready == 1 && -f $target && -O $target && ! -L $target ]] || return 0
  local request=$(<"$target") expected='' hint=''
  if [[ $request == "$_tiger_id:!recipe" ]]; then
    hint='  Enter runs it'
  elif [[ $request == "$_tiger_id:"* ]]; then
    expected=${request#*:}
    [[ -n $expected && $expected != *[^a-z0-9._+-]* ]] || return 0
  elif [[ $request != "$_tiger_id" ]]; then
    return 0
  fi
  [[ -f $line && -O $line && ! -L $line ]] || return 0
  # ZLE owns the current edit. A key can arrive after the desk selects this prompt.
  if [[ $BUFFER != "$expected" ]]; then
    local reply="$_tiger_dir/.answer-$$"
    (umask 077; print -rn -- busy >| "$reply") &&
      zf_mv -f -- "$reply" "$_tiger_dir/line.answer" || return 0
    zf_rm -f -- "$target" "$line"
    return 0
  fi
  IFS= read -r -d '' text < "$line" || :
  [[ -n $text && $text != *[[:cntrl:]]* ]] || return 0
  BUFFER=$text
  CURSOR=${#BUFFER}
  _tiger_colors "${(@z)BUFFER}"
  if [[ -n $hint ]]; then
    _tiger_hint=$hint
    POSTDISPLAY=$hint
    local -i end=$((${#PREDISPLAY} + CURSOR))
    region_highlight+=("P$end $((end + ${#hint})) fg=8 memo=tigershell")
  fi
  zle -R
  zf_rm -f -- "$target" "$line"
}

TRAPUSR1() {
  if [[ $_tiger_ready == 1 ]] && zle; then
    if [[ -S $_tiger_dir/keep-$$ && -O $_tiger_dir/keep-$$ ]]; then
      zle _tiger_keep
    else
      zle _tiger_receive
    fi
  fi
  return 0
}
# An explicit Keep reads one finished command in memory. Never send a pending edit.
_tiger_keep() {
  emulate -L zsh
  [[ -z $BUFFER && -n $_tiger_last && ${#_tiger_last} -le 4096 ]] || return 0
  zmodload zsh/net/socket || return 0
  local REPLY
  zsocket "$_tiger_dir/keep-$$" 2>/dev/null || return 0
  printf '%s\0' "$_tiger_id" "$KONSOLE_DBUS_SERVICE" "$KONSOLE_DBUS_SESSION" "$KONSOLE_DBUS_WINDOW" \
    "$_tiger_status" "$_tiger_elapsed" "$_tiger_last" >&$REPLY
  exec {REPLY}>&-
}
zle -N _tiger_keep
_tiger_exit() {
  zf_rm -f -- "$_tiger_dir/shells/$$" "$_tiger_dir/shells/.$$" "$_tiger_dir/.typing-$$" "$_tiger_dir/.answer-$$"
}

zle -N _tiger_receive
if [[ $TERM == (xterm*|konsole*) ]]; then
  # Focus reports distinguish tabs sharing the same Konsole process.
  _tiger_focused() {
    if [[ $_tiger_dot != 0 ]]; then _tiger_tab clear; _tiger_dot=0; fi
    _tiger_behind=0
    _tiger_ready=1
    _tiger_word='!'
    _tiger_register
    if [[ -z $_tiger_hint ]]; then _tiger_redraw; fi
  }
  _tiger_unfocused() {
    # Report only that an edit exists, never the contents of the buffer.
    _tiger_ready=0
    [[ -n $BUFFER ]] && _tiger_ready=2
    _tiger_word=''
    _tiger_register
  }
  zle -N _tiger_focused
  zle -N _tiger_unfocused
  bindkey '^[[I' _tiger_focused
  bindkey '^[[O' _tiger_unfocused
fi
add-zle-hook-widget line-init _tiger_prompt
add-zle-hook-widget line-finish _tiger_busy
add-zle-hook-widget line-pre-redraw _tiger_redraw
add-zsh-hook preexec _tiger_started
add-zsh-hook precmd _tiger_finished
add-zsh-hook chpwd _tiger_register
add-zsh-hook zshexit _tiger_exit
