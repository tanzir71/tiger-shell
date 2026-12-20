# Show a line at a prompt without accepting it. Only interactive, job-controlled shells.
[[ -o interactive && -o monitor && -t 0 && -n $XDG_RUNTIME_DIR ]] || return 0
# The prompt in the pictures: the folder in grey, then what you type, and # in red as root.
# Put TIGER_PROMPT=kali in ~/.zshrc, before the line that loads this file, to keep Kali's own.
if [[ ${TIGER_PROMPT-} != kali ]]; then
  PROMPT='%F{8}%~%f %(#.%F{1}#%f .)'
  RPROMPT=''
fi
[[ -d $XDG_RUNTIME_DIR && -O $XDG_RUNTIME_DIR && ! -L $XDG_RUNTIME_DIR ]] || return 0
(( ! ${+_tiger_dir} && ! ${+functions[TRAPUSR1]} )) || return 0
zmodload zsh/datetime || return 0
zmodload -F zsh/files b:zf_mv b:zf_rm || return 0
autoload -Uz add-zsh-hook add-zle-hook-widget
typeset -g _tiger_dir=$XDG_RUNTIME_DIR/tigershell
typeset -g _tiger_id="$$-$EPOCHREALTIME" _tiger_word='' _tiger_ready=0
(umask 077; command mkdir -p -- "$_tiger_dir/shells") || return 0
[[ -O $_tiger_dir && ! -L $_tiger_dir && -O $_tiger_dir/shells && ! -L $_tiger_dir/shells ]] || return 0

_tiger_register() {
  emulate -L zsh
  local tmp="$_tiger_dir/shells/.$$"
  (umask 077; printf '%s\0' "$$" "$PPID" "$_tiger_id" "$PWD" "$_tiger_ready" >| "$tmp") &&
    zf_mv -f -- "$tmp" "$_tiger_dir/shells/$$"
}

_tiger_prompt() {
  _tiger_ready=1
  _tiger_register
  [[ $TERM == (xterm*|konsole*) ]] && printf '\e[?1004h' > /dev/tty
  return 0
}

_tiger_busy() {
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

_tiger_redraw() {
  emulate -L zsh
  [[ $_tiger_ready == 1 ]] || return 0
  # A one-word expansion is a scalar in zsh. Index an explicit array so
  # a command without arguments does not collapse to its first character.
  local -a tokens
  tokens=("${(@z)BUFFER}")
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
  local request=$(<"$target") expected=''
  if [[ $request == "$_tiger_id:"* ]]; then
    expected=${request#*:}
    [[ -n $expected && $expected != *[^a-z0-9.+-]* ]] || return 0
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
  zle -I
  BUFFER=$text
  CURSOR=${#BUFFER}
  zle -R
  zf_rm -f -- "$target" "$line"
}

TRAPUSR1() {
  [[ $_tiger_ready == 1 ]] && zle && zle _tiger_receive
  return 0
}
_tiger_exit() {
  zf_rm -f -- "$_tiger_dir/shells/$$" "$_tiger_dir/shells/.$$" "$_tiger_dir/.typing-$$" "$_tiger_dir/.answer-$$"
}

zle -N _tiger_receive
if [[ $TERM == (xterm*|konsole*) ]]; then
  # Focus reports distinguish tabs sharing the same Konsole process.
  _tiger_focused() { _tiger_ready=1; _tiger_word='!'; _tiger_register; _tiger_redraw }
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
add-zsh-hook chpwd _tiger_register
add-zsh-hook zshexit _tiger_exit
