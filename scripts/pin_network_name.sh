#!/usr/bin/env bash
# Keeps wave83's network port named enp5s0 whichever slots the cards are in:   sudo scripts/pin_network_name.sh
#
# The port is named after its position on the PCIe bus, and a card in the top slot shifts those positions.
# wave83's addresses are set up under the name enp5s0, so it and everything that relies on it drops off the network
# when the name changes. This ties the name to the port's hardware address instead. Works before a card swap,
# or after one that already renamed the port; it takes effect at the next restart.
# Undo: sudo rm /etc/systemd/network/10-enp5s0.link && sudo update-initramfs -u -k "$(uname -r)"
set -euo pipefail
NAME=enp5s0
FILE=/etc/systemd/network/10-$NAME.link
[ "$(id -u)" = 0 ] || { echo "Run this with sudo." >&2; exit 1; }

ports=()                                         # wired ports on the PCIe bus, whatever they are called now
for d in /sys/class/net/*/device; do
  p=${d%/device}
  [[ $(readlink -f "$d/subsystem") == */bus/pci && ! -d $p/wireless ]] && ports+=("${p##*/}")
done
[ ${#ports[@]} = 1 ] || { echo "Expected one wired port, found ${#ports[@]} (${ports[*]:-none}); nothing changed." >&2; exit 1; }
port=${ports[0]}
mac=$(ethtool -P "$port")
mac=${mac##* }
[[ $mac =~ ^([0-9a-f]{2}:){5}[0-9a-f]{2}$ ]] || { echo "Could not read the hardware address of $port; nothing changed." >&2; exit 1; }

printf '# Written by assess_local_maxxer/scripts/pin_network_name.sh\n[Match]\nPermanentMACAddress=%s\n\n[Link]\nName=%s\n' "$mac" "$NAME" > "$FILE"
chmod 644 "$FILE"
udevadm test-builtin net_setup_link "/sys/class/net/$port" 2>/dev/null | grep -qx "ID_NET_NAME=$NAME" ||
  { rm -f "$FILE"; echo "The rule did not take effect; it was removed and nothing changed." >&2; exit 1; }
# The port is named early in startup, from the boot image. Update the image of the Linux version in use: wave83 is
# set to start that one, and without -k only the newest installed version would be updated.
kernel=$(uname -r)
echo "Updating the boot image for Linux $kernel (about a minute)..."
update-initramfs -u -k "$kernel"
files=$(lsinitramfs "/boot/initrd.img-$kernel")
for f in "10-$NAME.link" /r8169.ko; do           # the rule, and the port's driver
  grep -qF -- "$f" <<< "$files" || { echo "The boot image for $kernel is missing $f. Do not restart yet." >&2; exit 1; }
done
echo "OK: the port with address $mac, now $port, will be called $NAME from the next restart on."
