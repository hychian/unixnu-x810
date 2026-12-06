#!/bin/sh
# Build the second SM-X810 test: the first one's firmware and boot.img, and a vendor_boot whose
# ramdisk is the real UniXNU payload (kernel.macho, its ADT, the IPSW trust caches and the generated
# menu). No root filesystem yet: success is XNU's verbose log on screen, up to the root mount.
#
#   scripts/build-kernel-test.sh UEFI_CHECKOUT STOCK_VENDOR_BOOT OUTPUT_DIR
#
# Needs a built kernel (./unixnu build kernel), the platform seed in unixnu.local.toml, and the
# /memory banks of dts/gts9pwifi.dts read from the tablet; it refuses to run while they are zero.
set -eu
uefi=$(cd "$1" && pwd); stock=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); out=$3
board=$(cd "$(dirname "$0")/.." && pwd); unixnu=$(cd "$board/../.." && pwd)
target=out/gts9pwifi/ipados-17.7.11-21H461/gts9pwifi

if grep -q 'reg = <0 0 0 0>;' "$board/dts/gts9pwifi.dts"; then
    echo "dts/gts9pwifi.dts: /memory is still zero; fill it from the tablet first" >&2
    exit 1
fi
mkdir -p "$out"; out=$(cd "$out" && pwd)

cd "$unixnu"
test -f "$target/kernel/kernel.macho" || { echo "no kernel: run ./unixnu build kernel" >&2; exit 1; }
./unixnu defconfig gts9pwifi_defconfig -D "$board"
./unixnu build firmware --uefi "$uefi" -D "$board"
# The two IPSW trust caches, static first: the bundle the OS profile pins (trust_cache_sha256).
./unixnu ipsw fetch StaticTrustCache Cryptex1,SystemTrustCache -D "$board"
ipsw=out/ipsw/21H461
python3 scripts/bundle-ipsw-trust.py "$ipsw/trust-bundle.bin" \
    "$ipsw/044-76040-038.dmg.trustcache" "$ipsw/044-76034-038.dmg.trustcache"
./unixnu build payload -D "$board" --trust-cache "$ipsw/trust-bundle.bin"
./unixnu bootimg -D "$board" --uefi "$uefi" --dtb "$uefi/Resources/DTBs/gts9pwifi.dtb" --ramdisk none
cp "$target/boot/boot.img" "$out/boot.img"
cp "$target/payload/payload.img" "$out/payload.img"
./unixnu vendor_boot -D "$board" --stock "$stock" --ramdisk "$out/payload.img" -o "$out/vendor_boot.img"

cd "$out" && sha256sum boot.img vendor_boot.img payload.img | tee SHA256SUMS
