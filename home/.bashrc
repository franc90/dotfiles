# ~/.bashrc: executed by bash(1) for non-login shells.
# see /usr/share/doc/bash/examples/startup-files (in the package bash-doc)
# for examples

# If not running interactively, don't do anything
case $- in
    *i*) ;;
      *) return;;
esac

# make less more friendly for non-text input files, see lesspipe(1)
[ -x /usr/bin/lesspipe ] && eval "$(SHELL=/bin/sh lesspipe)"

# ############### Terminal ###############
# Automatically trim long paths in the prompt (requires Bash 4.x)
export PROMPT_DIRTRIM=2

# Perform file completion in a case insensitive fashion
bind "set completion-ignore-case on"
# Immediately add a trailing slash when autocompleting symlinks to directories
bind "set mark-symlinked-directories on"

# If set, the pattern "**" used in a pathname expansion context will match all files and zero or more directories and subdirectories.
#shopt -s globstar
# Case-insensitive globbing (used in pathname expansion)
shopt -s nocaseglob
# check the window size after each command and, if necessary, update the values of LINES and COLUMNS.
shopt -s checkwinsize
# Prepend cd to directory names automatically
shopt -s autocd 2> /dev/null
# Correct spelling errors during tab-completion
shopt -s dirspell 2> /dev/null
# Correct spelling errors in arguments supplied to cd
shopt -s cdspell 2> /dev/null


case "$TERM" in
    xterm-color|*-256color|alacritty|xterm-kitty) color_prompt=yes;;
esac

if [ "$color_prompt" = yes ]; then
    parse_git_branch() {
        local branch
        branch=$(git symbolic-ref --quiet --short HEAD 2>/dev/null) ||
            branch=$(git rev-parse --short HEAD 2>/dev/null) || return 0
        printf ' (%s)' "$branch"
    }
    PS1="\[\033[01;32m\]\u@\h\[\033[00m\]:\[\033[01;34m\]\w\[\033[33m\]\$(parse_git_branch)\[\033[00m\] $ "
else
    PS1='\u@\h:\w\$ '
fi
unset color_prompt

# If this is an xterm set the title to user@host:dir
case "$TERM" in
xterm*|rxvt*)
    PS1="\[\e]0;\u@\h: \w\a\]$PS1"
    ;;
*)
    ;;
esac

# enable programmable completion features (you don't need to enable
# this, if it's already enabled in /etc/bash.bashrc and /etc/profile
# sources /etc/bash.bashrc).
if ! shopt -oq posix; then
  if [[ -f /usr/share/bash-completion/bash_completion ]]; then
    . /usr/share/bash-completion/bash_completion
  elif [[ -f /etc/bash_completion ]]; then
    . /etc/bash_completion
  fi
fi

# ############### Bash history ###############
# Append to the history file - don't overwrite it
shopt -s histappend
# Save multi-line commands as one command
shopt -s cmdhist
# Avoid duplicate entries
export HISTCONTROL="erasedups:ignoreboth"
export HISTSIZE=50000
export HISTFILESIZE=50000
export HISTTIMEFORMAT="[%F %T] "

# Share history between open terminals before each prompt.
case ";${PROMPT_COMMAND[*]-};" in
    *";history -a; history -n;"*) ;;
    *) PROMPT_COMMAND+=('history -a; history -n') ;;
esac

# ############### nnn ##################

# Change prompt to know I'm in shell of nnn's
[ -n "$NNNLVL" ] && PS1="N$NNNLVL $PS1"
export NNN_COLORS='3254'
export NNN_BMS='d:~/Downloads/'
export NNN_SSHFS_OPTS="sshfs -o follow_symlinks"
export NNN_DE_FILE_MANAGER=nautilus
export NNN_PLUG='v:imgview'

# ############### Others ###############
# How display man
export MANPAGER="less -FiRswX"

[ -f /etc/bash_completion.d/fzf ] && source /etc/bash_completion.d/fzf
[ -f /usr/share/fzf/shell/key-bindings.bash ] && source /usr/share/fzf/shell/key-bindings.bash
[ -f ~/.bash_aliases ] && source ~/.bash_aliases

export NVM_DIR="$HOME/.config/nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"  # This loads nvm
[ -s "$NVM_DIR/bash_completion" ] && \. "$NVM_DIR/bash_completion"  # This loads nvm bash_completion
