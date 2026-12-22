#!/bin/sh
set -eu
umask 022
cd "$(dirname "$0")/.."
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
app="$root/usr/lib/kali-quota-island"
mkdir -p "$app/island/assets" "$root/DEBIAN" "$root/usr/bin" "$root/usr/share/applications"
cp island/*.py "$app/island/"
cp island/assets/*.svg "$app/island/assets/"
cp launch.sh claude-with-island "$app/"
doc="$root/usr/share/doc/kali-quota-island"
mkdir -p "$doc"
cat > "$doc/copyright" <<'COPYRIGHT'
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Source: https://github.com/naviyanka/kali-quota-island

Files: *
Copyright: 2026 naviyanka
License: GPL-3+
 This program is free software: you can redistribute it and/or modify it
 under the terms of the GNU General Public License as published by the Free
 Software Foundation, either version 3 of the License, or (at your option)
 any later version. It is distributed without any warranty.
 .
 On Debian systems the full text is in /usr/share/common-licenses/GPL-3.
COPYRIGHT
cp packaging/kali-quota-island.desktop "$root/usr/share/applications/"
printf '%s\n' '#!/bin/sh' 'exec /usr/lib/kali-quota-island/launch.sh "$@"' > "$root/usr/bin/kali-quota-island"
chmod 755 "$root/usr/bin/kali-quota-island" "$root"
cat > "$root/DEBIAN/control" <<'CONTROL'
Package: kali-quota-island
Version: 0.1.1
Architecture: all
Maintainer: naviyanka <naviyanka@users.noreply.github.com>
Homepage: https://github.com/naviyanka/kali-quota-island
Depends: python3 (>= 3.10), python3-pyqt6 (>= 6.6), python3-pyqt6.qtsvg, python3-xlib, libnotify-bin
Section: utils
Priority: optional
Description: Kali Quota Island desktop quota and Herdr monitor
CONTROL
dpkg-deb --root-owner-group --build "$root" "${1:-kali-quota-island_0.1.1_all.deb}"
