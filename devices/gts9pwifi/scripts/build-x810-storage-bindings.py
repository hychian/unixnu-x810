#!/usr/bin/env python3
"""Bind ShengUfs's NativeUfsBlock to the original IOBlockStorageDevice of the 21H461 kernelcache.

NativeUfsBlock subclasses IOBlockStorageDevice, which lives in the prelinked IOStorageFamily. UniXNU binds it
through build/storage-abi/interface-audit.json, which needs a research kernel and a live gdb observation this board
does not have; the recorded addresses in scripts/data/x810-storage-original-bindings.S stand in for that audit.
Runs only with CONFIG_XNU_NATIVE_UFS."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kernel_target import TRIPLE

if os.environ.get('XNU_NATIVE_UFS') != '1':
    print('SKIP: CONFIG_XNU_NATIVE_UFS is not set')
    raise SystemExit(0)
out = ROOT / 'build/sheng-ufs'
archive = out / 'libShengUfs.a'
if not archive.is_file():
    raise SystemExit('libShengUfs.a missing: component:ShengUfs must come first in [kernel] archives')
source = ROOT / 'scripts/data/x810-storage-original-bindings.S'
obj = out / 'x810-storage-original-bindings.o'
subprocess.run(['xcrun', 'clang', '-target', TRIPLE, '-Werror', '-Wno-incompatible-sysroot', '-c', source, '-o', obj],
               check=True)
subprocess.run(['xcrun', 'ar', 'rs', archive, obj], check=True)
print(f'PASS: {archive.name} bound to the recorded IOBlockStorageDevice of 21H461')
