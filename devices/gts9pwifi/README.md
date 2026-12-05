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
| Memory map | **Pending**: `/memory` banks of the 12 GiB board (read from the tablet) |
| UEFI | **Pending**: base on Mu-Silicium `Platforms/Samsung/gts9wifiPkg` (X710). Its MemoryMapLib must change for X810: ADSP/SLPI ends at `0xA43B4000` (overlaps X710 "Display Demura" at `0xA2A80000`), add TrustUI `0xF3800000-0xF79FFFFF` and keep `uh_guest` 54 MiB |
| Display | `GopFramebuffer` over ABL splash at `0xb8000000`; panel ANA38407 driver pending |
| Storage | `RamBlock` root; `ShengUfs` needs the Android + Fedora userdata layout |
| Touch FTS1BA90A, Wi-Fi WCN6855, audio CS35L45, S Pen, keyboard | No component yet |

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

## Next steps

1. Dump `/memory` and `/proc/iomem` from the tablet and fill `dts/gts9pwifi.dts`.
2. Write the Mu-Silicium platform (`Platforms/Samsung/gts9pwifiPkg`) with
   `UniXNURamDiskDxe`, DiskIoDxe and FAT, and a GOP over the splash region.
3. Build `firmware`, `payload` and `bootimg` and look for the DarwinBoot green band.
