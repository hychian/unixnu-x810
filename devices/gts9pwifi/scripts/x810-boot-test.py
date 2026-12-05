#!/usr/bin/env python3
"""Back up, flash and restore the SM-X810 boot set for UniXNU tests, from TWRP.

  x810-boot-test.py backup  DIR
  x810-boot-test.py flash   --backup DIR --boot IMG [--vendor-boot IMG] [--init-boot IMG] [--dtbo IMG]
  x810-boot-test.py restore --backup DIR

Only boot, init_boot, vendor_boot and dtbo are ever written; never recovery,
vbmeta, EFS, modem or userdata. Flash refuses to run without a complete backup
taken by this script, and every write is checked by a SHA-256 read-back on the
tablet. Restoring the backup brings back the boot set that was installed when
the backup was taken (Fedora or Android).
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

MODEL = "SM-X810"
DEVICE = "gts9pwifi"
PARTITIONS = {  # bytes, from the x810-fedroid installer
    "boot": 100_663_296,
    "init_boot": 8_388_608,
    "vendor_boot": 100_663_296,
    "dtbo": 16_777_216,
}
MANIFEST = "x810-boot-backup.json"


class Stop(Exception):
    pass


def adb(*args, binary=False, timeout=600):
    exe = shutil.which("adb")
    if not exe:
        raise Stop("adb not found on PATH")
    result = subprocess.run([exe, *args], capture_output=True, timeout=timeout, check=False)
    if result.returncode != 0:
        err = result.stderr.decode(errors="replace").strip() or result.stdout.decode(errors="replace").strip()
        raise Stop(f"adb {' '.join(args[:3])} failed: {err}")
    return result.stdout if binary else result.stdout.decode(errors="replace").strip()


def shell(command):
    return adb("shell", command)


def check_tablet():
    """TWRP on a positively identified SM-X810, as the Fedora installer requires."""
    prop = lambda key: shell(f"getprop {key}")
    if not prop("ro.twrp.version"):
        raise Stop("the tablet is not in TWRP recovery")
    em_model, model, device, bootloader = (prop(k) for k in (
        "ro.boot.em.model", "ro.product.model", "ro.product.device", "ro.bootloader"))
    if not (em_model == MODEL or (model == MODEL and device == DEVICE)
            or (bootloader.startswith("X810") and device == DEVICE)):
        raise Stop(f"could not prove SM-X810 (em.model={em_model or '?'}, model={model or '?'}, device={device or '?'})")
    for name, size in PARTITIONS.items():
        got = shell(f"blockdev --getsize64 /dev/block/by-name/{name}")
        if got != str(size):
            raise Stop(f"{name}: partition size {got or '?'}, expected {size}")
    print(f"[OK] {em_model or model} / {device} in TWRP; boot-set partition sizes match")


def remote_sha256(path, length):
    out = shell(f"head -c {length} {path} | sha256sum")
    return out.split()[0] if out else ""


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def load_backup(directory):
    directory = Path(directory)
    try:
        manifest = json.loads((directory / MANIFEST).read_text())
    except (OSError, ValueError):
        raise Stop(f"{directory} has no backup manifest made by this script")
    if manifest.get("model") != MODEL or set(manifest.get("images", {})) != set(PARTITIONS):
        raise Stop(f"{directory} is not a complete SM-X810 boot-set backup")
    for name, entry in manifest["images"].items():
        path = directory / f"{name}.img"
        if not path.is_file() or path.stat().st_size != PARTITIONS[name] or sha256_file(path) != entry["sha256"]:
            raise Stop(f"backup image {path} is missing or does not match its manifest")
    print(f"[OK] backup {directory} verified")
    return directory, manifest


def backup(directory):
    directory = Path(directory)
    if (directory / MANIFEST).exists():
        raise Stop(f"{directory} already holds a backup; choose a new directory")
    check_tablet()
    directory.mkdir(parents=True, exist_ok=True)
    images = {}
    for name, size in PARTITIONS.items():
        node = f"/dev/block/by-name/{name}"
        data = adb("exec-out", f"dd if={node} bs=4M 2>/dev/null", binary=True)
        digest = hashlib.sha256(data).hexdigest()
        if len(data) != size or remote_sha256(node, size) != digest:
            raise Stop(f"{name}: read of {len(data)} bytes does not match the partition on the tablet")
        (directory / f"{name}.img").write_bytes(data)
        images[name] = {"bytes": size, "sha256": digest}
        print(f"[OK] {name} saved ({size // 1048576} MiB, {digest[:12]})")
    (directory / MANIFEST).write_text(json.dumps({"model": MODEL, "images": images}, indent=2) + "\n")
    print(f"[OK] backup complete: {directory}")


def write_partition(name, image):
    image = Path(image)
    size = image.stat().st_size
    if size == 0 or size > PARTITIONS[name]:
        raise Stop(f"{image}: {size} bytes does not fit {name} ({PARTITIONS[name]} bytes)")
    digest = sha256_file(image)
    node, staged = f"/dev/block/by-name/{name}", f"/tmp/unixnu-{name}.img"
    adb("push", str(image), staged)
    if remote_sha256(staged, size) != digest:
        raise Stop(f"{name}: staged copy differs; partition not written")
    shell(f"dd if={staged} of={node} bs=4M && sync")
    if remote_sha256(node, size) != digest:
        raise Stop(f"{name}: read-back differs after writing; run restore")
    shell(f"rm -f {staged}")
    print(f"[OK] {name} written and verified ({size} bytes)")


def confirm(phrase):
    answer = input(f'Type "{phrase}" to continue: ')
    if answer.strip() != phrase:
        raise Stop("not confirmed; nothing written")


def flash(args):
    load_backup(args.backup)
    plan = {name: getattr(args, name) for name in PARTITIONS if getattr(args, name)}
    if "boot" not in plan:
        raise Stop("--boot is required")
    check_tablet()
    for name, image in plan.items():
        print(f"  {name} <- {image}")
    confirm("FLASH UNIXNU TEST")
    for name, image in plan.items():
        write_partition(name, image)
    print("[OK] reboot from TWRP to test; run restore to go back")


def restore(args):
    directory, _ = load_backup(args.backup)
    check_tablet()
    confirm("RESTORE BOOT SET")
    for name in PARTITIONS:
        write_partition(name, directory / f"{name}.img")
    print("[OK] boot set restored")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("backup").add_argument("directory")
    f = sub.add_parser("flash")
    f.add_argument("--backup", required=True)
    f.add_argument("--boot")
    f.add_argument("--vendor-boot", dest="vendor_boot")
    f.add_argument("--init-boot", dest="init_boot")
    f.add_argument("--dtbo")
    sub.add_parser("restore").add_argument("--backup", required=True)
    args = parser.parse_args()
    try:
        if args.command == "backup":
            backup(args.directory)
        elif args.command == "flash":
            flash(args)
        else:
            restore(args)
    except Stop as error:
        print(f"[STOP] {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
