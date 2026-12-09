#!/usr/bin/env python3
"""Write the UniXNU root image to sda34 (GPT "userdata") of a SM-X810, from Fedora on the tablet.

    sudo python3 x810-install-root.py [--work DIR] [--image FILE] [--yes]

Run from a unixnu-x810 checkout (it uses scripts/unixnu/udif.py) with Apple's `lzfse` tool installed
(sudo dnf install lzfse). Nothing is copied from another machine: the two disk images come straight from
Apple's 21H461 IPSW (HTTP ranges of the zip members), the block hash tables are recomputed from them, and
the 4 KiB root header is rebuilt from scripts/data/x810-userdata-root.json, which records the layout,
every digest and the header that `./unixnu build userdata` produced for the same inputs.

What it writes: the OS window, the SystemOS window, OS.vroot and SystemOS.vroot at their offsets, then
the header last (so an interrupted run leaves no valid root), then it reads everything back and checks
every SHA-256. Only the first 8.81 GiB of sda34 change. sda34 is Android's old userdata: any Android data
there is lost and Android will no longer boot until a factory reset. Fedora (sda35) is not touched.

--image FILE writes into a regular file instead of the partition (for testing on another machine).
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
LAYOUT = json.loads((HERE / 'data/x810-userdata-root.json').read_text())
sys.path.insert(0, str(HERE.parents[2] / 'scripts'))
from unixnu import udif  # noqa: E402

GiB, MiB, BLOCK = 1 << 30, 1 << 20, 4096


def say(text):
    print(text, flush=True)


def check_partition(path):
    """The partition must be LUN 0 entry 34 "userdata" with the measured geometry, and not in use."""
    device = Path(os.path.realpath(path))
    name = device.name
    sys_dir = Path('/sys/class/block') / name
    start = int((sys_dir / 'start').read_text()) * 512
    size = int((sys_dir / 'size').read_text()) * 512
    want = LAYOUT['partition']
    if (start, size) != (want['first_lba'] * BLOCK, (want['last_lba'] - want['first_lba'] + 1) * BLOCK):
        raise SystemExit(f'{device}: starts at byte {start}, {size} bytes; expected LBA {want["first_lba"]}-'
                         f'{want["last_lba"]}. Not the measured sda34: stopping.')
    if (sys_dir / 'partition').read_text().strip() != str(want['number']):
        raise SystemExit(f'{device}: not partition {want["number"]}')
    mounts = Path('/proc/mounts').read_text().split()
    if str(device) in mounts or any((sys_dir / 'holders').iterdir()):
        raise SystemExit(f'{device} is mounted or held by another device; unmount it first')
    return device


def download(url, start, end, target):
    """Fetch bytes start..end of url into target, resuming a partial file."""
    size = end - start + 1
    have = target.stat().st_size if target.exists() else 0
    if have < size:
        say(f'== download {target.name}: {have >> 20}/{size >> 20} MiB already')
        subprocess.run(['curl', '-fL', '--progress-bar', '--retry', '8', '--retry-delay', '5', '-r', f'{start + have}-{end}',
                        '-o', '-', url], stdout=target.open('ab'), check=True)
    if target.stat().st_size != size:
        raise SystemExit(f'{target}: {target.stat().st_size} bytes, expected {size}')


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(8 * MiB), b''):
            digest.update(chunk)
    return digest.hexdigest()


def inflate(path):
    """A raw-deflate zip member, decompressed in order."""
    decoder = zlib.decompressobj(-15)
    with open(path, 'rb') as stream:
        for chunk in iter(lambda: stream.read(8 * MiB), b''):
            data = decoder.decompress(chunk)
            if data:
                yield data
    tail = decoder.flush()
    if tail:
        yield tail


def write_window(out, offset, blocks, size, name):
    """Write a window at offset; return its SHA-256 and its 4 KiB block hash table."""
    image, table, pending, done = hashlib.sha256(), bytearray(), b'', 0
    out.seek(offset)
    for data in blocks:
        out.write(data)
        image.update(data)
        done += len(data)
        pending += data
        cut = len(pending) - len(pending) % BLOCK
        for at in range(0, cut, BLOCK):
            table += hashlib.sha256(pending[at:at + BLOCK]).digest()
        pending = pending[cut:]
        if done % GiB < len(data):
            say(f'   {name}: {done >> 20}/{size >> 20} MiB')
    if pending:
        table += hashlib.sha256(pending).digest()
    if done != size:
        raise SystemExit(f'{name}: {done} bytes written, expected {size}')
    return image.hexdigest(), bytes(table)


def read_back(path, offset, size):
    digest = hashlib.sha256()
    with open(path, 'rb', buffering=0) as stream:
        stream.seek(offset)
        left = size
        while left:
            data = stream.read(min(8 * MiB, left))
            if not data:
                raise SystemExit(f'{path}: short read at {offset + size - left}')
            digest.update(data)
            left -= len(data)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--device', default='/dev/disk/by-partlabel/userdata')
    parser.add_argument('--image', type=Path, help='write into this regular file instead (testing)')
    parser.add_argument('--work', type=Path, default=Path('x810-root-work'),
                        help='download directory: needs about 6.5 GiB free, not on sda34')
    parser.add_argument('--yes', action='store_true', help='do not ask before writing')
    args = parser.parse_args()

    if args.image:
        target = args.image
    else:
        if os.geteuid() != 0:
            raise SystemExit('run as root (sudo)')
        target = check_partition(args.device)
        if not stat.S_ISBLK(target.stat().st_mode):
            raise SystemExit(f'{target}: not a block device')
    windows = {w['name']: w for w in LAYOUT['windows']}
    objects = {o['name']: o for o in LAYOUT['objects']}
    say(f'Target {target}: {LAYOUT["image_bytes"]} bytes (OS, SystemOS, OS.vroot, SystemOS.vroot, header)')
    if not args.image and not args.yes:
        answer = input('This overwrites the start of sda34 (Android userdata). Type ERASE-SDA34 to go on: ')
        if answer.strip() != 'ERASE-SDA34':
            raise SystemExit('stopped; nothing written')

    args.work.mkdir(parents=True, exist_ok=True)
    source = LAYOUT['ipsw']
    members = {}
    for name, member in source['members'].items():
        path = args.work / member['file']
        download(source['url'], member['start'], member['end'], path)
        say(f'== check {path.name}')
        if sha256_file(path) != member['sha256']:
            path.unlink()
            raise SystemExit(f'{path}: SHA-256 differs from the IPSW record; deleted, run again')
        members[name] = path

    mode = 'r+b' if not args.image else ('r+b' if args.image.exists() else 'w+b')
    with open(target, mode, buffering=0 if not args.image else -1) as out:
        tables = {}
        for name, blocks in (('OS', udif.Image(members['OS']).blocks()), ('SystemOS', inflate(members['SystemOS']))):
            window = windows[name]
            say(f'== write {name}: {window["size"]} bytes at {window["offset"]:#x}')
            digest, tables[name] = write_window(out, window['offset'], blocks, window['size'], name)
            if digest != window['sha256']:
                raise SystemExit(f'{name}: SHA-256 {digest} differs from {window["sha256"]}; header not written')
        for name, table in tables.items():
            entry = objects[name + '.vroot']
            if len(table) != entry['size'] or hashlib.sha256(table).hexdigest() != entry['sha256']:
                raise SystemExit(f'{name}.vroot: recomputed table differs from the signed one; header not written')
            say(f'== write {name}.vroot: {len(table)} bytes at {entry["offset"]:#x}')
            out.seek(entry['offset'])
            out.write(table)
        header = base64.b64decode(LAYOUT['header_base64'])
        if hashlib.sha256(header).hexdigest() != LAYOUT['manifest_sha256']:
            raise SystemExit('the recorded header is corrupt')
        out.flush()
        os.fsync(out.fileno())
        say('== write root header (last)')
        out.seek(0)
        out.write(header)
        if args.image:
            out.truncate(LAYOUT['image_bytes'])
        out.flush()
        os.fsync(out.fileno())

    say('== read back')
    checks = [('header', 0, BLOCK, LAYOUT['manifest_sha256'])]
    checks += [(w['name'], w['offset'], w['size'], w['sha256']) for w in LAYOUT['windows']]
    checks += [(o['name'], o['offset'], o['size'], o['sha256']) for o in LAYOUT['objects']]
    for name, offset, size, digest in checks:
        got = read_back(target, offset, size)
        say(f'   {"OK " if got == digest else "BAD"} {name}')
        if got != digest:
            raise SystemExit(f'{name}: read-back SHA-256 differs; do not boot the UFS root')
    if args.image:
        say(f'image sha256 {sha256_file(target)} (unixnu build userdata: {LAYOUT["image_sha256"]})')
    say('PASS: UniXNU root written and verified. The downloads in ' + str(args.work) + ' can be deleted.')


if __name__ == '__main__':
    main()
