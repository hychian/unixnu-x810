# SM-X810 (`gts9pwifi`) Hardware Test Log

## 2026-12-12 — Test 2 (`kernel-test-2`), attempt 1

- **Profile:** `ipados-17.7.11-21H461` (`kernel-test-2`, RAM-root kernel)
- **Flashed partitions:** `boot`, `vendor_boot` (via `scripts/x810-boot-test.py`, read-back SHA-256 verified)
- **Images:**
  - `boot.img`: `1347584` B, SHA-256 `578f456315617d6b2764c95b17ec78cd7c9c39c2a75f4551cd7c872413ee26ad` (`ANDROID! v4`, no `AVBf` footer)
  - `vendor_boot.img`: `100663296` B, SHA-256 `e2ae7c80e7db10abe30c26721234b8314feebbf598627702a79db4ec04db3005` (`VNDRBOOT v4`, inherited Fedora `AVBf` footer over modified ramdisk)
- **Result:** Did not reach UniXNU menu or XNU; device booted straight into Samsung **Download Mode**.
- **Last visible screen line:** `rpmb fuse set` (normal Download Mode status block, no red error banner reported).
- **Diagnosis:**
  - Comparing with the working `x810-fedroid` boot set (`boot.img` and `vendor_boot.img`), `x810-fedroid/boot/build-bundle.sh` pads and signs both images with `avbtool add_hash_footer --partition_size 100663296` (`AVBf` tail present on both).
  - `kernel-test-2/boot.img` has **no** `AVBf` footer (`1347584` B vs `100663296` B), and `kernel-test-2/vendor_boot.img` retains the original Fedora `AVBf` footer whose hash no longer matches the 64 MiB UniXNU payload ramdisk.
  - **Next change:** Strip stale AVB footer on `vendor_boot.img` (`avbtool erase_footer`) and apply fresh `avbtool add_hash_footer --partition_size 100663296` to both `boot.img` and `vendor_boot.img`, then re-test.

## 2026-12-12 — Test 2 (`kernel-test-2` + AVB footer), attempt 2

- **Profile:** `ipados-17.7.11-21H461` (`kernel-test-2` repacked with `x810-fedroid/tools/avbtool`)
- **Flashed partitions:** `boot`, `vendor_boot` (read-back SHA-256 verified)
- **Images:**
  - `boot.img`: `100663296` B (`Original image size: 1347584`, `AVB Footer 1.0`), SHA-256 `e6a8b7146e3b3e9f602bed9118990d59ebd172aa10f70648635effecc8e48a96`
  - `vendor_boot.img`: `100663296` B (`Original image size: 67301376`, `AVB Footer 1.0`), SHA-256 `cac73249a5762da5d69ee1c84776a2fd78a44145c0aa5c97d8c5ef655f07bdf2`
- **Result:** Same as attempt 1 — straight into Samsung **Download Mode** (`rpmb fuse set`).
- **Diagnosis:**
  - Inspecting the v4 headers against the working `backup/boot.img` and `backup/vendor_boot.img`:
    1. `test2 boot.img` has `signature_size = 4096` with **4096 zero bytes** at offset `1343488`, whereas working `backup/boot.img` has `signature_size = 0` (`x810-fedroid/tools/mkbootimg.py` omits the v4 boot signature).
    2. `test2 vendor_boot.img` has addresses offset by `0x80000000` (`ka=0x80008000`, `ra=0x82000000`, `tags=0x81e00000`, `dtb_addr=0x81f00000`) vs working `backup/vendor_boot.img` (`ka=0x8000`, `ra=0x1000000`, `tags=0x100`, `dtb_addr=0x1f00000`).
    3. `backup/boot.img` kernel is uncompressed `ARMd` (`MZ...`) without appended DTB (`fdt_magic_offset = -1`), whereas `test2 boot.img` is `gzip` + appended DTB (`Image.gz-dtb`).
  - **Next change:** Isolate `boot.img` vs `vendor_boot.img`: repack `test2` `boot.img` using `x810-fedroid/tools/mkbootimg.py` (`signature_size = 0`, `avbtool add_hash_footer`) and test with `backup/vendor_boot.img` first (to verify UEFI reaches the built-in "UniXNU" menu), or repack `vendor_boot.img` with the backup offsets as well.

## 2026-12-12 — Test 2 (`boot.img` isolation with Fedora `vendor_boot.img`), attempt 3

- **Profile:** `ipados-17.7.11-21H461` (`kernel-test-2` kernel/UEFI repacked with `x810-fedroid/tools/mkbootimg.py` + `avbtool`, paired with Fedora backup `vendor_boot.img`)
- **Flashed partitions:** `boot`, `vendor_boot` (read-back SHA-256 verified)
- **Images:**
  - `boot.img`: `100663296` B (`sig_size = 0`, `os_ver = 0x1a000197`, `AVB Footer 1.0`), SHA-256 `eda8e413119adfadce130d545e98c1cc2b00f4aa966875cfe8ce30f053225e15`
  - `vendor_boot.img`: `100663296` B (Fedora backup), SHA-256 `bcc0b4beb4c6fd6bb24cbf04dc32d41c3b4dcb0a2bd8aacb8cfe174cbd5258c1`
- **Result:** **UEFI booted and displayed on screen.** Reached the UniXNU selection menu.
- **Last visible screen line:** Selection menu with `no boot entry found` at the bottom (expected: Fedora `vendor_boot.img` carries an LZ4 Linux initramfs, not the UniXNU FAT32 payload).
- **Diagnosis:**
  - Confirms Samsung ABL accepts `boot.img` when `signature_size = 0` (`x810-fedroid/tools/mkbootimg.py`) and `AVB Footer 1.0` (`avbtool add_hash_footer`) are present, and `SILICIUM_UEFI.fd` + GOP framebuffer work on SM-X810.
  - **Next change:** Repack `kernel-test-2/vendor_boot.img` with `x810-fedroid/tools/mkbootimg.py` matching the working `backup/vendor_boot.img` offsets (`ka=0x8000`, `ra=0x1000000`, `tags=0x100`, `dtb_addr=0x1f00000`) and a fresh `avbtool add_hash_footer --partition_size 100663296`, then flash `vendor_boot` alongside the working `boot.img` to run full `kernel-test-2`.

## 2026-12-12 — Test 2 (repacked `boot.img` + repacked `vendor_boot.img`), attempt 4

- **Profile:** `ipados-17.7.11-21H461` (`kernel-test-2` repacked with `x810-fedroid/tools/mkbootimg.py` + `avbtool` and backup `vendor_boot` offsets)
- **Flashed partitions:** `boot`, `vendor_boot` (read-back SHA-256 verified)
- **Images:**
  - `boot.img`: `100663296` B (same working image from attempt 3), SHA-256 `eda8e413119adfadce130d545e98c1cc2b00f4aa966875cfe8ce30f053225e15`
  - `vendor_boot.img`: `100663296` B (`ka=0x8000`, `ra=0x1000000`, `tags=0x100`, `dtb_addr=0x1f00000`, `AVB Footer 1.0`), SHA-256 `dc11e6a572d88e3ba7e7f28dc5428be3c14349b7d772107682a2fe1191c1e2b2`
- **Result:** Returned straight to Samsung **Download Mode**.
- **Diagnosis:**
  - Because `boot.img` + `backup/vendor_boot.img` booted UEFI in attempt 3, the failure is isolated to `vendor_boot.img`.
  - Comparing `backup/vendor_boot.img` vs `test2 vendor_boot.img`:
    1. `backup` ramdisk starts with `02 21 4c 18` (**LZ4 legacy stream**, `10476050` B), whereas `test2` ramdisk is an uncompressed raw FAT32 image (`eb 58 90 4d`, `67108864` B). Samsung ABL expects LZ4 legacy fragments in `vendor_boot` (or rejects a 64 MiB uncompressed fragment).
    2. `backup` DTB blob is `1803086` B (4 concatenated DTBs) vs `176820` B (1 DTB) in `test2`.
  - **Next change:** Check how `uefi-gts9pwifi` / `RamBlock` consumes the `vendor_boot` ramdisk (in-memory decompressed by ABL vs raw), and test `vendor_boot.img` with `lz4 -l` compressed `payload.img` (and/or `backup` DTB + `bootconfig`).

## 2026-12-12 — Test 2 (`boot.img` + `lz4 -l` `vendor_boot.img`), attempt 5 — PASS

- **Profile:** `ipados-17.7.11-21H461` (`kernel-test-2` RAM-root kernel)
- **Flashed partitions:** `boot`, `vendor_boot` (read-back SHA-256 verified)
- **Images:**
  - `boot.img`: `100663296` B (`sig_size = 0`, `os_ver = 0x1a000197`, `AVB Footer 1.0`), SHA-256 `eda8e413119adfadce130d545e98c1cc2b00f4aa966875cfe8ce30f053225e15`
  - `vendor_boot.img`: `100663296` B (`lz4 -l -12` 12 MiB payload ramdisk over Fedora backup DTB/cmdline/bootconfig/offsets + `AVB Footer 1.0`), SHA-256 `c49ccec24fe49c191f818adaf9e45be5d757a273cb89ecc16964411eec992aad`
- **Result:** **PASS (Test 2 goal reached).**
  - UEFI booted and loaded the `GTS9PWIFI` FAT32 payload from RAM.
  - Menu displayed the `"UniXNU"` entry with a 3 s countdown.
  - XNU verbose boot log ran on screen (`-v serial=3`).
- **Last visible screen line:** `fail to find operating system` (expected: no root filesystem in `kernel-test-2`), then returned to the UniXNU menu.
- **Diagnosis & takeaway for packaging:**
  - SM-X810 ABL requires:
    1. `boot.img` v4 with `signature_size = 0` (`x810-fedroid/tools/mkbootimg.py`) + `avbtool add_hash_footer --partition_size 100663296`.
    2. `vendor_boot.img` v4 with `lz4 -l` legacy compressed ramdisk, Fedora-compatible offsets (`ka=0x8000`, `ra=0x1000000`, `tags=0x100`, `dtb_addr=0x1f00000`), working DTB/bootconfig, and fresh `avbtool add_hash_footer --partition_size 100663296`.
  - **Next step:** Decide storage layout before Test 3 (`kernel-test-3-root`): use `sda34` (`userdata`, wipes Android) as currently built, or shrink `sda35` (`linuxroot`) for a dedicated UniXNU GPT partition and update `ShengUfs` to keep Android dual-boot.

## 2026-12-12 — Test 3 (`unixnu-root` on `sda35`), attempt 1

- **Profile:** `ipados-17.7.11-21H461` (`gts9pwifi_root_defconfig` with `ShengUfs/RootLayout.h` patched to `"unixnu"`)
- **Storage (`sda35`):** GPT partition 35 renamed `linuxroot` → `unixnu` (`32921600`–`62275071`, 112.0 GiB; `sda34` Android untouched); `unixnu-root.img` (`9457106944` B) written in 9×1 GiB chunks and verified on-device (`f7c29dc9ce667c4f9d4199fbf322028e41686edaf0075869d3fdc2b22689775d`).
- **Flashed partitions:** `boot` (`eda8e413...`), `vendor_boot` (`f8f97af9...`, `kernel.macho` `9f8fe027...`).
- **Result:** Booted to `Bds booting mstemp` → UniXNU menu (`3 s` countdown) → aborted before XNU handoff (`image at 000BB671000 start at failed: Aborted` → `fail to find os` → loops back to UniXNU menu).
- **Diagnosis:** EDK2 `MsTemp` (UniXNU menu) returned `EFI_ABORTED` when attempting to launch the `UniXNU` entry, meaning `DarwinBoot` / menu failed prior to `ExitBootServices`.

## 2026-12-12 — Test 3 (`vendor_boot_clean`, `vendor_boot_iso`, `vendor_boot_vonly`), attempts 2–4

- **Result:** All three (`vendor_boot_clean` with `write_volume`, `vendor_boot_iso` with `test2.adt`, and `vendor_boot_vonly` with `-v serial=3`) produced the same UEFI failure after the 3 s `"UniXNU"` countdown: `Unable to boot` / `image at 000BB671000 start at failed: Aborted` / `fail to find an os`.
- **Root cause re-evaluation:**
  - Checked `BootManager.c` (`uefi-gts9pwifi`) and `UniXNULib/Boot.c`: `image at 000BB671000 start at failed: Aborted` and `fail to find an os` (`PlatformBootManagerUnableToBoot`) come from EDK2 `BootManagerLib`, **not** from XNU.
  - This means Test 2 (`kernel-test-2`, attempt 5) also aborted inside `DarwinBoot` / UEFI before `ExitBootServices` (the brief text on screen was UEFI/DarwinBoot output, not XNU's kernel log).
  - **Next step:** Capture the exact `DARWINBOOT: ...` line printed at countdown `0` (via slow-motion video or UART/log) to see which `DarwinBoot.c` check (`AllocateSpan`, `DescribeWindow`, `AdtNode`, etc.) is returning an error on SM-X810.

## 2026-12-12 — Firmware diagnosis (`DEBUG` assert + `no-hob` root cause)

- **Firmware build 1 (`DEBUG_CLANGPDB`, `3a955c5b...`):** Hit `ASSERT UncachedMemoryAllocationLib.c (389)` in Qualcomm binary DXEs on 69 MiB `DXE Heap`.
- **Firmware build 2 (`RELEASE_CLANGPDB` + `Config.c`/`UniXNURamDiskDxe.c` screen diagnostics, `aabf42f9...`):** Booted cleanly to UniXNU menu and reported `no entry fs=3 blk=94 (no-hob)`.
- **Root cause:** `uefi-gts9pwifi` (`39f1cc6`) `Silicon/Silicium/SiliciumPkg/Sec` overwrites `x0` in `ModuleEntryPoint.S` and never builds `gSiliciumEntryArgHobGuid` (`DAEE82E6-8090-4E72-BFB9-78C13CD4E359`), so `UniXNURamDiskDxe` never receives the bootloader's FDT handoff or publishes the `vendor_boot` FAT32 payload.
- **Next change:** Applied the `UniXNU/uefi-sheng` SEC entry-argument fix (`ModuleEntryPoint.S`, `Helper.S`, `Sec.c`, `Sec.inf`, `SiliciumPkg.dec`) and built `boot_sec.img` (`17e0255f7e9551a505e5eb85604bb49a325814bea29bf561ce2c859764383e45`).

## 2026-12-12 — Firmware with SEC EntryArg HOB + Legacy LZ4 Decompressor (`boot_lz4.img`) — XNU Handoff Reached

- **Images:**
  - `boot`: `test3-diag/boot_lz4.img` (`58d542e1cfc51ec4fad6708d3b322560d78646b69e30ed048ecbec8ec1fe2e4b`, `RELEASE_CLANGPDB`, `DXE Heap` enlarged to 320 MiB `0xBAE00000..0xCEE00000`, `UniXNURamDiskDxe` multi-stream legacy LZ4 decoder).
  - `vendor_boot`: `test3-unixnu/vendor_boot_dbg.img` (`8ffa6dafe6a3c8ef7d7b94257e24fbfe0dd43b710167a4ee6f8101ef4d8afd03`, `kernel.macho` `9f8fe027...` targeting GPT `"unixnu"`, args `native-ufs-root=1 native-ufs-stats-delay=30 boot-progress=2 -v serial=3 debug=0x14e keepsyms=1`).
- **Intermediate finding (`boot_sec.img`):** Reported `no entry fs=3 blk=95 (ok:B7024000-B7FFF67C 184C2102)` — Samsung ABL concatenates `init_boot` + `vendor_boot` in RAM still compressed as legacy LZ4 streams (`0x184C2102`).
- **Result (`boot_lz4.img`):** `UniXNURamDiskDxe` skipped the `init_boot` cpio stream and decompressed the 64 MiB `GTS9PWIFI` FAT32 volume in RAM; UniXNU menu loaded `"UniXNU"`, `DarwinBoot` printed `DARWINBOOT: inputs validated; exiting boot services`, `ExitBootServices()` succeeded, and the **green square in the bottom-right corner** appeared (confirmed `DarwinEnter` handoff into XNU). Execution stopped inside early XNU before drawing console text.
- **Next change:** Apply `scripts/patch-xnu-entry-probe.py --panic-screen --no-reset` to `kernel.macho` (and optionally enable `Print` for `DARWINBOOT:` diagnostics) to see which XNU stage bar / panic string occurs after the green square.

## 2026-12-12 — Test 3 with entry probe (`--panic-screen --no-reset`), attempt 2

- **Images:** `boot_lz4.img` (`58d542e1...`) + `test3-probe/vendor_boot.img` (`f0bb0e6f...`, stage 1 blue + stage 2 magenta + panic screen, no reset).
- **Result:** All **three squares** (green, blue, magenta) appeared in the bottom-right corner; then froze without drawing a panic screen.
- **Diagnosis:** XNU executed `_start` (blue square) and reached `msr SCTLR_EL1, x0` (magenta square), then hung before `panic()` / framebuffer mapping.
- **Next change:** Run stage-3 probe (`--reset-delay 5`) right after `msr SCTLR_EL1, x0` (`AFTER_MMU_VA`) to bisect whether the hang happens at MMU enable itself or later in C (`arm_init` / `vm_mem_bootstrap` / `PE_init_iokit`).

## 2026-12-12 — Test 3 stage-3 MMU probe (`--reset-delay 5`), attempt 3 — PASS

- **Images:** `boot_lz4.img` (`58d542e1...`) + `test3-probe/vendor_boot_s3.img` (`80b85c1d...`).
- **Result:** All three squares appeared and the tablet **reset automatically after 5 s** via PSCI `SYSTEM_RESET`.
- **Diagnosis:** XNU survived enabling the MMU (`msr SCTLR_EL1, x0`) and reached C bootstrap. Now bisecting `--reset-after` inside `_arm_init` / `_kernel_bootstrap` to locate the exact call that hangs before framebuffer console / panic output.

## 2026-12-12 — Test 3 stage-4 bisect (`--reset-after _early_random --in _arm_init`), attempt 4

- **Images:** `boot_lz4.img` (`58d542e1...`) + `test3-probe/vendor_boot_s4_er.img` (`5c975c1d...`, stage 4 reset `4 s` after `bl _early_random` at `0xfffffff0079fb4e0`).
- **Result:** Only the **green square** (`DarwinEnter`) stayed visible and the tablet **did not reset after 4 s**.
- **Diagnosis & anomaly:**
  - Disassembly (`llvm-objdump`) and byte comparison confirm `kernel_s4_er.macho` (`66a5a1c0...`) is bit-for-bit identical to `kernel_s3.macho` (`0a3e0a84...`) through `MMU_ENABLE_VA` (`0x41e350`), differing only at `CAVES[3]`, `CAVES[4]`, `AFTER_MMU_VA` (`0x41e370`), and `0x9f74e0` (`_arm_init`).
  - No 4 s reset means execution stopped inside `_arm_init` **before** returning from `_early_random` (or a stage-1/FAT/panel quirk masked the blue/magenta squares).
  - **Next step:** Disassemble `_arm_init` call targets (`_PE_init_platform`, `_arm_vm_init`, `_PE_create_console`) and bisect earlier in `_arm_init` (e.g., `--reset-before _arm_vm_init` or `--reset-after _arm_vm_init`, and verify why blue/magenta squares were not observed vs attempt 2/3, e.g., by re-testing `payload_s3.img` method or probing `_PE_create_console` without `boot-progress=2`).

## 2026-12-12 — Offline analysis of attempt 4 + stage-5 bisect images (not flashed)

- **Packaging of attempt 4 is consistent:** `vendor_boot_s4_er.img` carries `payload_s4_er.lz4` (offset 4096), which decompresses to `payload_s4_er.img`, whose `kernel.macho` is `kernel_s4_er.macho` (`66a5a1c0...`); `unixnu.toml` is identical in `payload`, `payload_s3` and `payload_s4_er`. Rebuilding with `mkbootimg.py` + `avbtool --salt <original>` reproduces `5c975c1d...` bit for bit.
- **Kernel diffs vs clean (`9f8fe027...`):** s3 and s4_er share entry branch, stage-1/2 caves and the `msr SCTLR_EL1` hook; they differ only in the stage-3/4 cave and its hook. Stage 1/2 code is identical, so the missing blue/magenta squares are not explained by the kernel image.
- **`boot-progress=2` is inert in this kernel:** `_boot_progress_poll` is a 4-byte stub (no `CONFIG_XNU_BOOT_PROGRESS`), so it cannot repaint the screen. Remaining candidates for clearing the framebuffer: `_PE_create_console` (verbose console init) or the user missing the squares.
- **`_early_random` is late in `_arm_init`:** after `_PE_init_platform` #1, `_arm_vm_init`, `_serial_init`, `_kernel_startup_initialize_upto`, `_PE_create_console`, `_PE_init_platform` #2, `_PE_init_cpu`, `_fiq_context_init`. Probe caves sit in `__TEXT_EXEC,__text` (`0xfffffff007420500..`), which stays RX after `_arm_vm_init`. The ADT has no UART node.
- **Built (`test4-bisect/`, `build-probe.sh`, all `--reset-delay 4 --in _arm_init`):**
  - `s5_pi1` (after `_PE_init_platform` #1): vendor_boot `3fcd007b...`
  - `s5_vm` (after `_arm_vm_init`): vendor_boot `7d61cf0f...`
  - `s5_con` (after `_PE_create_console`): vendor_boot `5fcfa783...`
  - `s5_pi2` (after `_PE_init_platform` #2): vendor_boot `9e0d65b9...`
  - `s5_cpu` (after `_PE_init_cpu`): vendor_boot `5c2fee80...`
- **Next step:** flash `s5_vm` first (binary split). Reset → hang is after `_arm_vm_init` (try `s5_con`); no reset → try `s5_pi1`. Note whether blue/magenta are visible: nothing touches the framebuffer before `_PE_create_console`.

## 2026-12-12 — Offline review (hardware tests paused)

- `DarwinEnter` cleans and invalidates the whole owned window to PoC (`dc civac`), runs `ic iallu`, turns the MMU off and then branches: the handoff cache maintenance is correct.
- The `configure_*_apple_regs` calls are `ret` stubs, and `osfmk` uses no IMPDEF (`S3_*`) system registers in this early path.
- `PE_create_console` in text mode (`-v`) maps the framebuffer but does not clear it. Nothing between `_start` and `_early_random` should erase the blue or magenta squares.
- The ADT has no `interrupt-controller = master` or timer node, so `pe_arm_init_interrupts` returns early (the GIC is ArmCpu's job later). `/chosen` `dram-base/size` (2 GiB at 0x80000000) do not match the DarwinBoot window; they are informational in `_arm_init`.
- A panic before `_PE_create_console` is invisible (no `_vinfo`), and with `debug=0x14e` it hangs instead of resetting. A silent hang and an early panic look the same.

## 2026-12-23 — Test 2 resumed: images verified on the PC (nothing flashed)

- **`kernel-test-2` SHA256SUMS:** `boot.img`, `vendor_boot.img`, `boot.img.gz` and `vendor_boot.img.gz` match; both `.gz` files also decompress to the expected hashes (`578f4563...`, `e2ae7c80...`).
- **Do not reflash these two images as published:** they are the ones from attempt 1 (2026-12-12), which went straight to Download Mode.
- **Correction to attempt 5:** its "PASS" was withdrawn by the later re-evaluation (DarwinBoot aborted before `ExitBootServices`). The first confirmed XNU handoff is `boot_lz4.img` (`58d542e1...`).
- **Tablet state changed since 2026-12-12:** Android now boots LineageOS with another kernel, so the 2026-12-12 boot-set backup (Fedora) cannot bring back the current system. A new backup is required before any flash. `sda35` was reused after the UniXNU root was written; treat that root as gone until its hash is checked.
- **Candidate for the next flash:** `boot_lz4.img` (`58d542e1...`) + `vendor_boot_s5_vm.img` (`7d61cf0f...`); both hashes were rechecked today. Pending: tablet connection and new backup.
