# SM-X810 live data (2026-12-08)

Read under the stock Samsung Android with root: `/dev/block/by-name`, `/proc/partitions`, the first
6 blocks of LUN 0 (`sda`), `/proc/iomem`, `/proc/cmdline`, `/sys/firmware/fdt` and
`/proc/device-tree/memory/reg`. The raw files are in the private repository
(`x810-firmware-private`, `collect/2026-12-08-android`); the command line there carries the device
serial number, so it stays private.

## LUN 0 GPT (`sda`)

Header and partition-entry CRCs valid. 4096-byte LBAs, 40 entries from LBA 2, usable LBAs
6-62275574 (backup header at 62275583, about 237.6 GiB).

| # | Name | First LBA | Last LBA | Blocks | Size |
| --- | --- | --- | --- | --- | --- |
| 33 | `catefv` | 3567616 | 3568127 | 512 | 2 MiB |
| 34 | `userdata` | 3568128 | 32921599 | 29353472 | 112 GiB |
| 35 | `linuxroot` | 32921600 | 62275071 | 29353472 | 112 GiB |

`board.toml [userdata]` took `last_lba = 38792191` from x810-fedroid's partition notes, which ran
5870592 blocks (22.4 GiB) into `linuxroot`; it is now `32921599`. The UniXNU root image (OS 5.7 GiB,
SystemOS 3.1 GiB, the two hash tables 70 MiB) fits sda34 with about 103 GiB to spare.

## Memory

`/memory/reg` as Samsung ABL passes it, sorted (it also lists a zero-size bank at 0xd8800000):

| Base | Size | End |
| --- | --- | --- |
| `0x0_80000000` | 14 MiB | `0x0_80e00000` |
| `0x0_811d0000` | 1390.2 MiB | `0x0_d8000000` |
| `0x0_d8140000` | 128 KiB | `0x0_d8160000` |
| `0x0_e11f0000` | 494.1 MiB | `0x1_00000000` |
| `0x8_80000000` | 888 MiB | `0x8_b7800000` |
| `0x8_b7a00000` | 30 MiB | `0x8_b9800000` |
| `0x8_c0000000` | 3 GiB | `0x9_80000000` |
| `0x9_80000000` | 6 GiB | `0xb_00000000` |

Total 0x2f0060000 bytes (11.75 GiB). They match the `System RAM` ranges of `/proc/iomem`. UniXNU's
ADT handoff takes one contiguous DRAM range, so `dts/gts9pwifi.dts` declares the 2 GiB at
0x80000000 that marble and fuxi declare (`[payload] dram_size = 0x80000000`), and DarwinBoot takes
XNU's memory from the UEFI map: `[payload.adt] owned_memory_size = 0x100000000` (4 GiB, as marble).
The largest free run is 0x8_c0000000-0xa_eaf80000, about 8.9 GiB.

## Reserved memory against the UEFI map

The live FDT has 52 fixed `/reserved-memory` nodes (two of them the zero-sized `demura_region_*`)
and 19 dynamically placed ones. `scripts/check-uefi-memory-map.py` against uefi-gts9pwifi's
`MemoryMapLib.c`: 48 of 50 fixed ranges are covered by non-conventional map regions. The two that
are not, `global_sync_region@82600000` (1 MiB) and `hwfence-shmem` at 0xe6440000 (0x2dd000), carry
`status = "disabled"`: Linux does not reserve them, and iomem shows that RAM as free.

## Identity and panel

- `model = "Samsung GTS9PWIFI PROJECT (board-id,04)"`, `qcom,board-id = <0x10008 0x04>`, msm-id
  pairs 0x207/0x218 rev 1.0 and 2.0: the same values as `dts/gts9pwifi.dts`.
- Panel `msm_drm.dsi_display0=GTS9P_ANA38407_AMSA24VU05`, `lcd_id=800005`.
- ABL starts the kernel with `nokaslr`, `kvm-arm.mode=protected` and the Gunyah hypervisor carveout at
  0x80000000 (10 MiB).
- `vendor_boot`, `boot`: sda24 and sda21, 96 MiB each; `recovery` sda23, 104.5 MiB.
