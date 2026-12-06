#!/bin/sh
# Collect what the UniXNU port needs from a running SM-X810, read-only. Run as root on the
# tablet under Fedora (x810-fedroid):
#
#   sudo sh x810-collect.sh            -> ./x810-collect-<date>.tar.gz
#
# Nothing is written to the tablet's storage except the output archive in the current directory.
# The archive holds the bootloader partitions (xbl, uefi, abl...): Samsung proprietary code, so
# keep it private (hychian/x810-firmware-private), never in a public repository.
set -eu
[ "$(id -u)" = 0 ] || { echo "run as root (sudo)" >&2; exit 1; }
out="x810-collect-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$out/partitions"

save() { name=$1; shift; "$@" > "$out/$name" 2>&1 || echo "(failed: $*)" >> "$out/$name"; }

# Memory: RAM banks the ABL passes, every reserved range, and the full live device tree.
save iomem.txt cat /proc/iomem
for f in /sys/firmware/devicetree/base/memory*/reg; do
    [ -e "$f" ] && { echo "== $f"; hexdump -C "$f"; }
done > "$out/memory-reg.txt"
cp /sys/firmware/fdt "$out/live.dtb" 2>/dev/null || echo "no /sys/firmware/fdt" > "$out/live.dtb.missing"
save cmdline.txt cat /proc/cmdline
save soc.txt sh -c 'for f in /sys/devices/soc0/*; do [ -f "$f" ] && echo "$(basename "$f"): $(cat "$f" 2>/dev/null)"; done'

# Storage layout: partition names, sizes and the GPT of every UFS LUN (for a UniXNU partition
# that leaves Fedora's userdata alone).
save partlabels.txt ls -l /dev/disk/by-partlabel/
save lsblk.txt lsblk -b -o NAME,PARTLABEL,SIZE,START,TYPE,FSTYPE,MOUNTPOINT
for d in /dev/sd?; do
    [ -b "$d" ] || continue
    save "gpt-$(basename "$d").txt" sfdisk -d "$d"
    save "free-$(basename "$d").txt" sfdisk -F "$d"
done

# Bootloader partitions, read only: the X810's own UEFI drivers are extracted from these.
for label in xbl xbl_a xbl_b xbl_config xbl_config_a xbl_config_b uefi uefi_a uefi_b \
             uefisecapp abl abl_a abl_b; do
    p="/dev/disk/by-partlabel/$label"
    [ -e "$p" ] && dd if="$p" of="$out/partitions/$label.img" bs=1M status=none
done
( cd "$out/partitions" && sha256sum ./*.img > SHA256SUMS 2>/dev/null || true )

tar -czf "$out.tar.gz" "$out" && rm -rf "$out"
ls -la "$out.tar.gz"
echo "Send $out.tar.gz privately; it contains Samsung bootloader code."
