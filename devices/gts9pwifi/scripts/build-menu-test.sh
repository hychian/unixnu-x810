#!/bin/sh
# Build the first SM-X810 test: firmware, boot.img and a vendor_boot whose ramdisk is a FAT
# payload with a menu-only unixnu.toml (Tools, Restart, Power off; no kernel is started).
#
#   scripts/build-menu-test.sh UEFI_CHECKOUT STOCK_VENDOR_BOOT OUTPUT_DIR
#
# UEFI_CHECKOUT is hychian/uefi-gts9pwifi. STOCK_VENDOR_BOOT is an X810 vendor_boot.img that boots
# on the tablet (the x810-fedroid release one): its DTB and bootconfig are kept, only the
# ramdisk is replaced. Run from anywhere; the UniXNU checkout is two levels above this board.
set -eu
uefi=$(cd "$1" && pwd); stock=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); out=$3
board=$(cd "$(dirname "$0")/.." && pwd); unixnu=$(cd "$board/../.." && pwd)
mkdir -p "$out"; out=$(cd "$out" && pwd)

cd "$unixnu"
./unixnu defconfig gts9pwifi_defconfig -D "$board"
./unixnu build firmware --uefi "$uefi" -D "$board"
./unixnu bootimg -D "$board" --uefi "$uefi" --dtb "$uefi/Resources/DTBs/gts9pwifi.dtb" --ramdisk none
cp "out/gts9pwifi/ipados-17.7.11-21H461/gts9pwifi/boot/boot.img" "$out/boot.img"

# FAT32 exactly as the unixnu payload step writes it.
export MTOOLS_SKIP_CHECK=1 TZ=UTC
rm -f "$out/payload.img"
mformat -C -F -T $((40 * 2048)) -v X810TEST -N 53484e47 -i "$out/payload.img" ::
mcopy -i "$out/payload.img" -s -Q -m "$board/tests/menu-test/EFI" ::/
./unixnu vendor_boot -D "$board" --stock "$stock" --ramdisk "$out/payload.img" -o "$out/vendor_boot.img"

cd "$out" && sha256sum boot.img vendor_boot.img payload.img | tee SHA256SUMS
