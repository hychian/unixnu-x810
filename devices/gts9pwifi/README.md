# UniXNU for Samsung Galaxy Tab S9+ Wi-Fi (SM-X810, gts9pwifi)

SM8550 board for UniXNU, built from `examples/device`. Hardware values come from
the mainline Fedora port (`hychian/x810-fedroid`, `kernel/files/sm8550-samsung-gts9wifi.dts`
and `docs/Hardware-Notes.md`).

```sh
# from the UniXNU checkout
./unixnu defconfig gts9pwifi_defconfig -D devices/gts9pwifi
./unixnu fetch -D devices/gts9pwifi
./unixnu status -D devices/gts9pwifi
```

## State

| Area | State |
| --- | --- |
| Configuration | Resolves: SoC `UniXNU-sm8550-common` 2dc650c, iPadOS 17.7.11, 7 drivers + XnuPrelink |
| Device tree | Compiles; identity, ABL IDs and Samsung protected carveouts filled |
| Kernel | Builds on Linux: prelinked `kernel.macho` sha256 `158f48c8328874a2a464bf88ef749ed92d1b626650fd5de303c745ab77fe1ca7` (commit 01d6165); binary kept out of this public repository |
| Memory map | `/memory` and `[payload.adt] owned_memory_size` set from the tablet (2026-12-08, [docs/X810-live-data.md](docs/X810-live-data.md)); the UEFI map covers every active fixed carveout |
| UEFI | `uefi-gts9pwifi` (Mu-Silicium `gts9pwifiPkg` from the X710 `gts9wifiPkg`): X810 memory map covers all 67 measured fixed carveouts; not built yet; Qualcomm DXEs are still the X710 binaries |
| Display | `GopFramebuffer` over ABL splash at `0xb8000000`; panel ANA38407 driver pending |
| Storage | `RamBlock` root. UFS root kernel (`gts9pwifi_root_defconfig`: ShengUfs on sda34 + VerifiedRoot, header-only OS/SystemOS policies) links and prelinks: `kernel.macho` sha256 `5f5516da8e2c7a51b5d008aeafd5ee06babc36bff9c735d5ea341495f37ab9d0` (51 MB). Pending: userdata image with `OS.vroot`/`SystemOS.vroot`, root kernel args |
| Touch FTS1BA90A, Wi-Fi WCN6855, audio CS35L45, S Pen, keyboard | No component yet |

## First test: firmware and menu only

```sh
scripts/build-menu-test.sh ../../../uefi-gts9pwifi /path/to/x810-fedroid/vendor_boot.img out-menu-test
```

builds `SILICIUM_UEFI.fd`, `boot.img` (BootShim + FD, header v4 like Fedora's) and a
`vendor_boot.img` that keeps the Fedora release DTB and bootconfig and replaces only the
ramdisk with a 40 MiB FAT32 payload holding `tests/menu-test/EFI/UniXNU/unixnu.toml`:
Tools (log export), Restart and Power off. No kernel is started. Success is the menu
titled "UniXNU X810 menu test"; the built-in menu (title "UniXNU") instead means the
payload was not found.

## Second test: kernel

```sh
scripts/build-kernel-test.sh ../../../uefi-gts9pwifi /path/to/x810-fedroid/vendor_boot.img out-kernel-test
```

uses the same firmware and `boot.img`, and puts the real 64 MiB payload (prelinked kernel, ADT,
IPSW trust cache bundle, generated menu) in `vendor_boot`. No root filesystem yet: success is XNU's verbose
log on screen up to the root mount. It refuses to build while `/memory` in the DTS is zero.

## Testing on the tablet

UniXNU uses the same `boot`, `init_boot`, `vendor_boot` and `dtbo` partitions as
Fedora, so Fedora does not boot while a UniXNU test image is installed. From
TWRP, on the PC:

```sh
scripts/x810-boot-test.py backup ~/x810-bootset-fedora      # once, before the first test
scripts/x810-boot-test.py flash --backup ~/x810-bootset-fedora --boot boot.img --vendor-boot vendor_boot.img
scripts/x810-boot-test.py restore --backup ~/x810-bootset-fedora  # back to Fedora
```

The script writes only those four partitions, refuses to flash without a
verified backup or on a tablet it cannot identify as SM-X810, and checks every
write with a SHA-256 read-back on the tablet.

The platform seed (`unique_chip_id`, 8 hex digits) lives in the ignored
`unixnu.local.toml` of the UniXNU checkout, never in this repository.

## Root policies (UFS root, sda34)

`scripts/policies/ipados-17.7.11-21H461/{OS,SystemOS}/verification.json` record the two signed
root windows. Their `manifest.header.bin` (signed 544-byte header) and `trusted-key.bin` (owner
anchor) sit next to them but are ignored (`*.bin`), as upstream ships them:

| Window | Raw disk sha256 | 4 KiB blocks | APFS volume |
| --- | --- | --- | --- |
| OS (`044-76040-038.dmg`) | `e5634d04a8ac35f024845f583394e0a35deb26a04cb0c00286a8674e25a9a4f2` | 1483785 | `04769D26-2CA0-4825-B443-E2E5F88300F2` |
| SystemOS (`044-76034-038.dmg`) | `b4908cde41d23e6bc05e6af51a2c9eeb00cf0f863a6a18b1600c96a3fd70414f` | 806400 | `8846FE78-2910-4297-AF97-D59BB6F8FC16` |

The private owner key and the full hash tables (`OS.vroot`, `SystemOS.vroot`) stay in the
ignored build tree (`build/verified-root-host/keys`, `build/verified-root-{OS,SystemOS}`).
A new key means re-signing both windows and rebuilding the kernel. On Linux, apply
`patches/host/verifiedroot-linux-host.patch` to `kits/VerifiedRoot` first, then:

```sh
./unixnu ipsw fetch OS Cryptex1,SystemOS -D devices/gts9pwifi
# raw disk of each dmg (udif.py), then:
python3 scripts/make-root-policies.py --tree TREE --output devices/gts9pwifi/scripts/policies/ipados-17.7.11-21H461 \
    --window OS=OS.raw:04769D26-2CA0-4825-B443-E2E5F88300F2 \
    --window SystemOS=SystemOS.raw:8846FE78-2910-4297-AF97-D59BB6F8FC16
```

See [docs/X710-vs-X810.md](docs/X710-vs-X810.md) for what the X710 UEFI shares with this board.

## Next steps

1. Write the Mu-Silicium platform (`Platforms/Samsung/gts9pwifiPkg`) with
   `UniXNURamDiskDxe`, DiskIoDxe and FAT, and a GOP over the splash region.
2. Build `firmware`, `payload` and `bootimg` and look for the DarwinBoot green band.
