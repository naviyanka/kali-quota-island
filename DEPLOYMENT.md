# User deployment · v0.1.0

The local deployment tag identifies this accepted checkout. The optional Debian build uses the public release version, currently 0.1.1. No package installation is needed.

## Install and enable login startup

Run as the desktop user from the repository. The installer refuses to overwrite existing files. The autostart copy below uses the installed desktop launcher, which already contains the absolute executable path. Leave the disabled repository template untouched.

```sh
cd ~/kali-quota-island
./install.sh
mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
install -m 0644 "${XDG_DATA_HOME:-$HOME/.local/share}/applications/kali-quota-island.desktop" \
  "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/kali-quota-island.desktop"
```

## Launch

Run `~/.local/bin/kali-quota-island` or select Kali Quota Island in the desktop application menu. Use the gear for settings. Right-click the pill to quit. The initial deployment used a transient user service named nvlabs-ai-island-live so the process survives the deployment shell. Future logins use the XDG entry alone.

The wrapper starts ~/.local/lib/kali-quota-island/launch.sh. Settings are in `~/.config/nvlabs-ai-island/config.json` on this host. The default position is below the panel. The Claude bridge remains in the repository.

## Update

Quit the island. Before changing source versions, run `./uninstall.sh` from the matching old checkout. Switch to the desired local revision, run `./install.sh`, then launch again. The existing XDG entry continues to use the same executable path. Settings and cache survive.

Installs made before 0.1.1 use the old name, nvlabs-ai-island. Uninstall them from the old checkout before installing this version. If login startup was enabled, also delete `~/.config/autostart/nvlabs-ai-island.desktop` and repeat the autostart step above.

## Uninstall

Quit the island and run these commands from the matching checkout.

```sh
cd ~/kali-quota-island
rm -f -- "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/kali-quota-island.desktop"
./uninstall.sh
```

The uninstaller retains user settings, state, cache and modified files.
