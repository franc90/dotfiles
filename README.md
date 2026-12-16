# Personal dotfiles

### Installation
Prerequisites:
* `git`
* `make`
* RPM Fusion enabled manually before running `make`

Enable RPM Fusion first:
```
    sudo dnf install \
      https://download1.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm
```

Optional:
```
    sudo dnf install \
      https://download1.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-$(rpm -E %fedora).noarch.rpm
```

Executing:
``` 
    git clone https://github.com/franc90/dotfiles.git
    cd dotfiles
    make
```
should do, but it's not tested regularly, so YMMV.

This repo is intended for Fedora Workstation and uses `dnf`.

Custom shortcuts:
- `Super+Return` launches Alacritty
- `Super+b` launches Firefox
- `Super+f` opens Nautilus in the home folder.
- `Super+w` changes wallpaper.
- `Super+F4` closes the active window on any keyboard; existing close shortcuts
  such as `Alt+F4` are preserved.

### NILLKIN touchpad fix and modifier keys

Normal `make` setup also installs the NILLKIN Cube Pocket keyboard pointer bridge and its
`python3-evdev` dependency, plus an Alt/Command (Super) swap on both sides of the
NILLKIN keyboard. To install or update only these settings, run:

```bash
make install-nillkin-pointer
```

This standalone target does not run the system upgrade or desktop setup.
`make update-system` still only performs the DNF upgrade.

The working files are kept in `system/nillkin-pointer/` and copied as root-owned
files to:

- `/usr/local/libexec/nillkin_pointer_bridge.py` (executable)
- `/etc/udev/rules.d/90-nillkin-pointer.rules`
- `/etc/systemd/system/nillkin-pointer@.service`
- `/etc/udev/hwdb.d/90-nillkin-keyboard.hwdb`

Differing existing files are backed up to `.bak` before replacement; older `.bak`
files are preserved with numbered suffixes. Setup rebuilds the hardware database
and reloads systemd units and udev rules without restarting the running bridge.
Reconnect the keyboard after the
first installation or an update to activate the installed version.

The modifier mapping matches Bluetooth vendor/product ID `21CE:B907`, leaving
other keyboard models unchanged. It uses standard HID modifier scan codes; if
your keyboard mode reports different codes, inspect them with `sudo evtest`
and adjust the hwdb file. Remove the `700e6` and `700e7` mappings if you want to
keep right Alt/AltGr unchanged.

The udev rule starts a service instance for input devices named
`Cube Pocket Keyboard 1 Touchpad`. No manual service enablement is needed.
Inspect the service and its logs with:

```bash
systemctl status 'nillkin-pointer@*.service'
journalctl -b -u 'nillkin-pointer@*.service'
```

### A little bit of paranoia

* [privacytools](https://www.privacytools.io/)

### Moar
So that I don't waste time looking for it in the future.
* [awesome-dotfiles](https://github.com/webpro/awesome-dotfiles)
* [Luke Smith's voidrice](https://github.com/LukeSmithxyz/voidrice)
* [DT](https://gitlab.com/dwt1/dotfiles/)
* [rootbeersoup](https://github.com/rootbeersoup/dotfiles)
* [webpro](https://github.com/webpro/dotfiles)
* [thoughtbot](https://github.com/thoughtbot/dotfiles) 
