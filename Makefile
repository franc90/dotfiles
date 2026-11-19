SHELL = /bin/bash
DOTFILES_DIR := $(dir $(realpath $(firstword $(MAKEFILE_LIST))))
PATH := $(DOTFILES_DIR)/makefile_scripts:$(PATH)
export XDG_CONFIG_HOME := $(HOME)/.config
export STOW_DIR := $(DOTFILES_DIR)
DNF_PACKAGES := stow exfatprogs unrar curl vim-enhanced htop tmux git nmap jq \
	maven tree ShellCheck mpv qbittorrent xclip firewall-config flameshot \
	yt-dlp bat nnn fzf prettyping ripgrep fd-find alacritty filezilla \
	flatpak gimp perl-Image-ExifTool calibre diff-so-fancy gnome-tweaks pop-icon-theme \
	python3-evdev

.PHONY: install install-nillkin-pointer

install: install-apps
	install-nillkin-pointer.sh
	@log.sh "Installing dotfiles:"
	@mkdir -p ~/.local/bin
	@mkdir -p ~/.local/share/bash-completion/completions
	create-links.sh home
	create-links.sh fonts /usr/local/share/fonts true && fc-cache -fv
	create-links.sh bin /usr/local/bin true
	@log.sh "Configuring desktop:"
	configure-keybindings.sh
	gsettings set org.gnome.desktop.interface icon-theme 'Pop'
	gsettings set org.gnome.desktop.wm.preferences resize-with-right-button "true"
	@cat post_install

install-apps: update-system
	@log.sh "Installing apps:"
	sudo dnf install -y $(DNF_PACKAGES)
	if rpm -q ffmpeg-free >/dev/null 2>&1; then \
		sudo dnf swap -y --allowerasing ffmpeg-free ffmpeg; \
	else \
		sudo dnf install -y ffmpeg; \
	fi
	flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
	flatpak install -y flathub md.obsidian.Obsidian

install-nillkin-pointer:
	rpm -q python3-evdev >/dev/null 2>&1 || sudo dnf install -y python3-evdev
	install-nillkin-pointer.sh

update-system:
	@log.sh "Updating system:"
	sudo dnf upgrade --refresh -y
