"""Stage the current checkout in the user's home. Never touch autostart."""
import os
from pathlib import Path
import sys

if os.geteuid() == 0:
    sys.exit("Run as your desktop user.")
home = Path.home()
data = Path(os.getenv("XDG_DATA_HOME",""))
if not data.is_absolute():
    data = home/".local/share"
app = home/".local/lib/kali-quota-island"
launcher = home/".local/bin/kali-quota-island"
desktop = data/"applications/kali-quota-island.desktop"
if any(c in str(launcher) for c in '\n\r"\\$' + chr(96) + '%'):
    sys.exit("Unsupported desktop launcher path.")
files = {app/src:src.read_bytes() for src in (Path("launch.sh"), *Path("island").glob("*.py"),
                                              *Path("island/assets").glob("*.svg"))}
files[launcher] = b'#!/bin/sh\nexec "$HOME/.local/lib/kali-quota-island/launch.sh" "$@"\n'
files[desktop] = Path("packaging/kali-quota-island.desktop").read_text().replace(
    "Exec=kali-quota-island", f'Exec="{launcher}"').encode()
if sys.argv[1:] == ["install"]:
    for target in files:
        if target.exists() or target.is_symlink():
            sys.exit(f"Refusing to overwrite {target}")
    for target, content in files.items():
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as output:
            output.write(content)
        target.chmod(0o755 if target.name=="launch.sh" or target==launcher else 0o644)
    print(f"Installed {launcher}. Autostart unchanged.")
elif sys.argv[1:] == ["uninstall"]:
    for target, content in files.items():
        if target.is_file() and not target.is_symlink():
            if target.read_bytes() == content:
                target.unlink()
            else:
                print(f"Kept modified file {target}")
    for folder in (app/"island/assets", app/"island", app):
        try:
            folder.rmdir()
        except OSError:
            pass
    print("Uninstalled matching files. User data retained.")
else:
    sys.exit("Use install.sh or uninstall.sh.")
