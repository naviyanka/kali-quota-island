# User deployment · v0.1.0

The local deployment tag identifies this accepted checkout. The optional Debian build uses the public release version, currently 0.1.1. No package installation is needed.

## Install and enable login startup

Run as the desktop user from the repository. The installer refuses to overwrite existing files. The autostart copy below uses the installed desktop launcher, which already contains the absolute executable path. Leave the disabled repository template untouched.

```sh
cd ~/nvlabs-ai-island
./install.sh
mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
install -m 0644 "${XDG_DATA_HOME:-$HOME/.local/share}/applications/nvlabs-ai-island.desktop" \
  "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/nvlabs-ai-island.desktop"
```

## Launch

Run `~/.local/bin/nvlabs-ai-island` or select NVLabs AI Island in the desktop application menu. Use the gear for settings. Right-click the pill to quit. The initial deployment used a transient user service named nvlabs-ai-island-live so the process survives the deployment shell. Future logins use the XDG entry alone.

The wrapper starts ~/.local/lib/nvlabs-ai-island/launch.sh. Settings are in `~/.config/nvlabs-ai-island/config.json` on this host. The default position is below the panel. The Claude bridge remains in the repository.

## Update

Quit the island. Before changing source versions, run `./uninstall.sh` from the matching old checkout. Switch to the desired local revision, run `./install.sh`, then launch again. The existing XDG entry continues to use the same executable path. Settings and cache survive.

## Uninstall

Quit the island and run these commands from the matching checkout.

```sh
cd ~/nvlabs-ai-island
rm -f -- "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/nvlabs-ai-island.desktop"
./uninstall.sh
```

The uninstaller retains user settings, state, cache and modified files.
