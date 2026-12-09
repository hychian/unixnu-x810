#!/usr/bin/env python3
"""Build the VerifiedRoot provider archive of the UFS root kernel from the owner-signed windows.

Runs as a [kernel] archives step when XNU_VERIFIED_ROOT_PROBE=1. scripts/make-root-policies.py leaves
each signed window in build/verified-root-{OS,SystemOS}; build-verified-root-probe.py (the marble
path for 21H461) reads build/verified-root-{os,systemos}, and for the OS window four original sample
blocks. This step lays those out (header-only policies unless X810_ROOT_FULL_TABLES=1), takes the samples from the raw OS disk and checks each against the
signed table with the host verifier, then builds build/verified-root-os-xnu-bundle/libVerifiedRootProbe.a.

The raw OS disk is X810_OS_RAW, or out/ipsw/21H461/raw/OS.raw of the checkout.
"""
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if os.environ.get('XNU_VERIFIED_ROOT_PROBE') != '1':
    print('build-x810-root-probe: XNU_VERIFIED_ROOT_PROBE is not set; nothing to build')
    sys.exit(0)
build = ROOT / 'build'
raw = Path(os.environ.get('X810_OS_RAW') or ROOT.parents[3] / 'ipsw/21H461/raw/OS.raw')
for name in ('OS', 'SystemOS'):
    if not (build / f'verified-root-{name}/manifest.bin').is_file():
        raise SystemExit(f'build/verified-root-{name} missing: run scripts/make-root-policies.py first')
if not raw.is_file():
    raise SystemExit(f'{raw}: raw OS disk missing (set X810_OS_RAW)')


class View(ctypes.Structure):
    _fields_ = [('hashes', ctypes.c_void_p), ('image_bytes', ctypes.c_uint64), ('block_count', ctypes.c_uint64),
                ('generation', ctypes.c_uint64), ('volume_uuid', ctypes.c_uint8 * 16), ('image_sha256', ctypes.c_uint8 * 32)]


native = ctypes.CDLL(str(build / 'verified-root-host/verified-root.dylib'))
native.vr_host_open.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_uint64, ctypes.POINTER(View)]
native.vr_host_block.argtypes = [ctypes.POINTER(View), ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t]

for source, target in (('OS', 'os'), ('SystemOS', 'systemos')):
    src, dst = build / f'verified-root-{source}', build / f'verified-root-{target}'
    dst.mkdir(exist_ok=True)
    # Header-only by default: the kernel keeps the 544-byte signed header and ShengUfs reads the hash
    # table from the userdata object <window>.vroot (build/verified-root-<window>/hashes.bin), checked
    # against the signed digest. X810_ROOT_FULL_TABLES=1 embeds the full tables instead (73 MB: the
    # kernel then no longer fits the 96 MiB boot or vendor_boot partition).
    manifest = (src / 'manifest.bin').read_bytes()
    (dst / 'manifest.bin').write_bytes(manifest if os.environ.get('X810_ROOT_FULL_TABLES') == '1' else manifest[:544])
    shutil.copyfile(src / 'trusted-key.bin', dst / 'trusted-key.bin')
    record = json.loads((src / 'verification.json').read_text())
    if target == 'os':
        encoded, anchor, view = (ctypes.create_string_buffer(manifest),
                                 ctypes.create_string_buffer((src / 'trusted-key.bin').read_bytes()), View())
        if native.vr_host_open(encoded, len(manifest), anchor, record['generation'], ctypes.byref(view)):
            raise SystemExit('OS policy: signature authentication failed')
        if raw.stat().st_size != view.image_bytes:
            raise SystemExit(f'{raw}: {raw.stat().st_size} bytes, the policy signs {view.image_bytes}')
        indices = [0, 1, view.block_count // 2, view.block_count - 1]
        samples, lengths = [], []
        with raw.open('rb') as stream:
            for index in indices:
                stream.seek(index * 4096)
                block = stream.read(min(4096, view.image_bytes - index * 4096))
                if native.vr_host_block(ctypes.byref(view), index, block, len(block)) != 0:
                    raise SystemExit(f'OS block {index} does not match the signed table')
                samples.append(block.ljust(4096, b'\0'))
                lengths.append(len(block))
        (dst / 'original-samples.bin').write_bytes(b''.join(samples))
        record.update(actual_sample_indices=indices, actual_sample_lengths=lengths)
    (dst / 'verification.json').write_text(json.dumps(record, indent=2) + '\n')

# build-verified-root-probe.py appends -Werror to the bsd_init compile record. With the Linux toolchain's
# clang that turns three warnings of the record into errors: the missing EXPORT_HDRS/libsa directory,
# headers both in the source tree and in EXPORT_HDRS (-Wshadow-header) and -Wunsafe-buffer-usage in
# verified_root.c. Run a copy (next to the original, so its ROOT is the same) that silences only those.
upstream = ROOT / 'scripts/build-verified-root-probe.py'
text = upstream.read_text()
marker = "'-Werror']"
if text.count(marker) != 1:
    raise SystemExit(f'{upstream}: the -Werror compile flags changed; review this adapter')
probe = ROOT / 'scripts/build-verified-root-probe.x810.py'
probe.write_text(text.replace(marker, "'-Werror', '-Wno-missing-include-dirs', '-Wno-shadow-header', "
                                      "'-Wno-unsafe-buffer-usage']"))
subprocess.run([sys.executable, str(probe), '--component', 'os',
                '--include-systemos'], check=True)
archive = build / 'verified-root-os-xnu-bundle/libVerifiedRootProbe.a'
print(f'PASS: {archive} ({archive.stat().st_size} bytes), OS + SystemOS policies under one owner anchor')

# Owner root acceptance (XNU_OWNER_ROOT_TRUST) also links the VirtioMmioBlock driver built against the same
# policy bundle (marble's build-arm-driver.py NativeVirtioBlock --verified-root --verified-root-bundle).
if os.environ.get('XNU_OWNER_ROOT_TRUST') == '1':
    subprocess.run([sys.executable, str(ROOT / 'scripts/build-arm-driver.py'), 'NativeVirtioBlock', '--verified-root',
                    '--verified-root-bundle'], check=True)
    print('PASS:', build / 'virtio-mmio-block-verified-bundle/libVirtioMmioBlock.a')
