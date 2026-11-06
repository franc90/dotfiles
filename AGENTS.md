# Repository guidance

## Purpose and scope

This repository contains personal dotfiles, setup for a fresh Fedora Workstation
installation with GNOME, and a manually invoked system update command. Keep
changes focused on this personal workflow. Prefer straightforward Bash, GNU Make,
and existing tools over adding frameworks or dependencies.

## Repository layout

- `Makefile`: setup entry point, Fedora package list, system upgrade, Flatpak
  installation, Stow deployment, fonts, and GNOME settings.
- `makefile_scripts/`: helpers invoked by Make; this directory is added to `PATH`
  by the Makefile.
- `home/`: GNU Stow package mirroring `$HOME`, including hidden shell dotfiles,
  application settings under `.config/`, and scripts under `.local/bin/`.
- `home/.local/bin/update`: manual update entry point. Resolves the checkout from
  the installed command, runs `git pull`, then runs `make`. Passing `-o` skips
  `git pull`; it still runs setup and system updates.
- `bin/`: Stow package targeting `/usr/local/bin` (currently a placeholder).
- `fonts/`: bundled fonts and licenses, deployed to `/usr/local/share/fonts`.
- `post_install`: text printed at the end of setup with remaining manual steps;
  it is not an executable setup script.
- `README.md`: prerequisites and user-facing installation instructions.

Use `rg --files --hidden` or `git ls-files` when inspecting this repository;
ordinary file searches can miss most of `home/`.

## Installation and update behavior

Prerequisites are `git`, `make`, and manually enabled RPM Fusion repositories, as
documented in `README.md`. Fedora uses `dnf`; preserve the existing GNOME and
firewalld assumptions.

The default `make` target is `install`. Its dependency chain runs
`update-system` (`sudo dnf upgrade --refresh -y`), then `install-apps`, then
deploys dotfiles and configures the desktop. `make update-system` only performs
the DNF upgrade. Keep these distinctions clear when changing commands or docs.

Stow links point into this checkout, so edits here may immediately affect the
installed configuration. `create-links.sh` also backs up some existing files to
`.bak`; preserve user files and consider conflicts when changing link handling.

## Editing conventions

- Keep the mirrored home-directory layout and executable permissions for scripts.
- Follow the surrounding Bash style, quote path and argument expansions, and use
  arrays when constructing commands with multiple arguments.
- For new standalone Bash scripts, use `#!/usr/bin/env bash` and
  `set -euo pipefail` when appropriate. Account for unset variables in shell
  startup files; do not apply strict mode to sourced files indiscriminately.
- Keep setup repeatable and preserve unrelated GNOME shortcuts and user settings.
- Update `README.md` or `post_install` when prerequisites, shortcuts, or manual
  steps change. Keep automated package installation in the Makefile.
- Avoid unrelated cleanup of bundled scripts, font binaries, and license files.
  Do not commit credentials or tokens in dotfiles.

## Validation

There is no automated test suite. Validate only the affected behavior:

- Run `bash -n path/to/script` for changed Bash scripts and startup files.
- Run `shellcheck path/to/script` when available. Distinguish existing findings
  from those introduced by the change.
- Use `make -n`, `make -n install-apps`, or `make -n update-system` to inspect
  planned commands without executing setup.
- Run `git diff --check` and review the final diff.

Do not run `make`, the `update` command, installation helpers, or source the
shell startup files merely to validate an edit: they can change packages,
files, links, or desktop settings. Use a disposable environment for installation
tests unless the user has requested changes to the current machine. State which
checks ran and whether actual Fedora installation behavior remains untested.
