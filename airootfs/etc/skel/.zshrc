
# User config is portable across live and installed systems.
HISTSIZE=10000
SAVEHIST=$HISTSIZE
HISTFILE="$HOME/.zsh_history"
setopt APPEND_HISTORY SHARE_HISTORY
unsetopt BANG_HIST

bindkey -v
KEYTIMEOUT=1

autoload -Uz compinit vcs_info
compinit
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Za-z}'

# --- Catppuccin Mocha Pure Zsh Prompt ---
setopt PROMPT_SUBST

zstyle ':vcs_info:*' enable git
zstyle ':vcs_info:git:*' check-for-changes true
zstyle ':vcs_info:git:*' stagedstr '%F{#a6e3a1}+%f'
zstyle ':vcs_info:git:*' unstagedstr '%F{#f9e2af}*%f'
zstyle ':vcs_info:git:*' formats ' %F{#6c7086}(%f%F{#cba6f7}%b%f%u%c%F{#6c7086})%f'
zstyle ':vcs_info:git:*' actionformats ' %F{#6c7086}(%f%F{#f38ba8}%b|%a%f%F{#6c7086})%f'

precmd() {
  vcs_info
}

# Indikator Vi-mode di simbol prompt (> untuk Insert, < untuk Normal)
PROMPT_CHAR='%F{#a6e3a1}>%f'
function zle-keymap-select {
  if [[ ${KEYMAP} == vicmd ]] || [[ $1 = 'block' ]]; then
    PROMPT_CHAR='%F{#fab387}<%f'
  else
    PROMPT_CHAR='%(?.%F{#a6e3a1}.%F{#f38ba8})>%f'
  fi
  zle reset-prompt
}
zle -N zle-keymap-select

function zle-line-init {
  PROMPT_CHAR='%(?.%F{#a6e3a1}.%F{#f38ba8})>%f'
  zle reset-prompt
}
zle -N zle-line-init

PROMPT='%F{#89b4fa}%~%f${vcs_info_msg_0_} ${PROMPT_CHAR} '
RPROMPT='%F{#6c7086}[%D{%H:%M}]%f'
# ----------------------------------------

[[ -r /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh ]] && \
  source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
[[ -r /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ]] && \
  source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh

if command -v fzf >/dev/null; then
  eval "$(fzf --zsh)"
fi
if command -v zoxide >/dev/null; then
  eval "$(zoxide init --cmd cd zsh)"
fi

[[ -x /usr/bin/eza ]] && alias ls='eza'
[[ -x /usr/bin/tmux ]] && {
  alias t='tmux' ta='tmux attach -t' tn='tmux new -s' tls='tmux ls'
  alias trs='tmux rename-session -t' tkill='tmux kill-server'
}
[[ -x /usr/bin/lazygit ]] && alias lg='lazygit'
[[ -x /usr/bin/wl-copy ]] && alias wlcp='wl-copy'
[[ -x /usr/bin/bat ]] && {
  alias cat='bat --paging=never' less='bat --paging=always' man='batman'
}
alias h='history' c='clear'

EDITOR=$(command -v nvim || command -v vim)
export EDITOR VISUAL=$EDITOR
export PATH="$HOME/.local/bin:$PATH"

function v() {
  if (( $# == 0 )); then
    "$EDITOR" .
  else
    "$EDITOR" "$@"
  fi
}
