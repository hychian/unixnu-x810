#!/bin/sh
# Build the third SM-X810 test: the root kernel (ShengUfs, VerifiedRoot, owner root trust, cache
# startup) with native-ufs-root=1, booting OS and SystemOS from sda34 as scripts/x810-install-root.py
# writes them. Same firmware and boot.img as the second test; only vendor_boot changes.
#
#   scripts/build-root-test.sh UEFI_CHECKOUT STOCK_VENDOR_BOOT OUTPUT_DIR
#
# Needs: the policies of scripts/policies/ipados-17.7.11-21H461 rebuilt with the owner key into
# tree/build/verified-root-{OS,SystemOS}, ./unixnu build kernel with gts9pwifi_root_defconfig, and the
# platform seed in unixnu.local.toml. There is no Data volume yet: success is APFS mounting the OS
# window as root and launchd starting, then stopping for want of Data.
set -eu
uefi=$(cd "$1" && pwd); stock=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); out=$3
board=$(cd "$(dirname "$0")/.." && pwd); unixnu=$(cd "$board/../.." && pwd)
target=out/gts9pwifi/ipados-17.7.11-21H461/gts9pwifi_root

mkdir -p "$out"; out=$(cd "$out" && pwd)
cd "$unixnu"
./unixnu defconfig gts9pwifi_root_defconfig -D "$board"
test -f "$target/kernel/kernel.macho" || { echo "no root kernel: run ./unixnu build kernel" >&2; exit 1; }
./unixnu build firmware --uefi "$uefi" -D "$board"
./unixnu ipsw fetch StaticTrustCache Cryptex1,SystemTrustCache -D "$board"
ipsw=out/ipsw/21H461
python3 scripts/bundle-ipsw-trust.py "$ipsw/trust-bundle.bin" \
    "$ipsw/044-76040-038.dmg.trustcache" "$ipsw/044-76034-038.dmg.trustcache"
# native-ufs-stats-delay keeps the UFS capacity and GPT lines on screen long enough to photograph.
./unixnu build payload -D "$board" --trust-cache "$ipsw/trust-bundle.bin" \
    --kernel-arg native-ufs-root=1 --kernel-arg native-ufs-stats-delay=30 \
    --kernel-arg boot-progress=2
./unixnu bootimg -D "$board" --uefi "$uefi" --dtb "$uefi/Resources/DTBs/gts9pwifi.dtb" --ramdisk none
cp "$target/boot/boot.img" "$out/boot.img"
cp "$target/payload/payload.img" "$out/payload.img"
./unixnu vendor_boot -D "$board" --stock "$stock" --ramdisk "$out/payload.img" -o "$out/vendor_boot.img"

cd "$out" && sha256sum boot.img vendor_boot.img payload.img | tee SHA256SUMS
