// SPDX-License-Identifier: BSD-2-Clause-Patent
// Original IOBlockStorageDevice (prelinked IOStorageFamily) in the iPadOS 17.7.11 21H461 kernelcache
// (sha256 f18b4df8...). Values from UniXNU-marble scripts/data/native-storage-original-bindings.S
// (Copyright (c) 2026, UniXNU contributors), agreeing with unixnu-fuxi scripts/fuxi_storage_abi.py.
// Checked against this board's kernel.macho: constructor and D2 code bytes, and all 14 vtable slots
// IOBlockStorageDevice implements, at these exact addresses. They are the kernelcache's; a kernel
// build does not move them.
.text
.globl __ZN20IOBlockStorageDevice10gMetaClassE
.set __ZN20IOBlockStorageDevice10gMetaClassE, 0xfffffff006add1d0
.globl __ZN20IOBlockStorageDevice11requestIdleEv
.set __ZN20IOBlockStorageDevice11requestIdleEv, 0xfffffff00496f050
.globl __ZN20IOBlockStorageDevice13doSetPriorityEP26IOBlockStorageDeviceExtentjh
.set __ZN20IOBlockStorageDevice13doSetPriorityEP26IOBlockStorageDeviceExtentjh, 0xfffffff00496f068
.globl __ZN20IOBlockStorageDevice13doSynchronizeEyyj
.set __ZN20IOBlockStorageDevice13doSynchronizeEyyj, 0xfffffff00496f080
.globl __ZN20IOBlockStorageDevice13setPropertiesEP8OSObject
.set __ZN20IOBlockStorageDevice13setPropertiesEP8OSObject, 0xfffffff00496ef38
.globl __ZN20IOBlockStorageDevice18doSynchronizeCacheEv
.set __ZN20IOBlockStorageDevice18doSynchronizeCacheEv, 0xfffffff00496f074
.globl __ZN20IOBlockStorageDevice18getWriteCacheStateEPb
.set __ZN20IOBlockStorageDevice18getWriteCacheStateEPb, 0xfffffff00496f038
.globl __ZN20IOBlockStorageDevice18setWriteCacheStateEb
.set __ZN20IOBlockStorageDevice18setWriteCacheStateEb, 0xfffffff00496f044
.globl __ZN20IOBlockStorageDevice20doGetProvisionStatusEyyPjP35IOBlockStorageProvisionDeviceExtenty
.set __ZN20IOBlockStorageDevice20doGetProvisionStatusEyyPjP35IOBlockStorageProvisionDeviceExtenty, 0xfffffff00496f08c
.globl __ZN20IOBlockStorageDevice4initEP12OSDictionary
.set __ZN20IOBlockStorageDevice4initEP12OSDictionary, 0xfffffff00496ee30
.globl __ZN20IOBlockStorageDevice7doUnmapEP26IOBlockStorageDeviceExtentjj
.set __ZN20IOBlockStorageDevice7doUnmapEP26IOBlockStorageDeviceExtentjj, 0xfffffff00496f05c
.globl __ZN20IOBlockStorageDeviceC1EPK11OSMetaClass
.set __ZN20IOBlockStorageDeviceC1EPK11OSMetaClass, 0xfffffff00496ed98
.globl __ZN20IOBlockStorageDeviceC2EPK11OSMetaClass
.set __ZN20IOBlockStorageDeviceC2EPK11OSMetaClass, 0xfffffff00496ed98
.globl __ZN20IOBlockStorageDeviceD0Ev
.set __ZN20IOBlockStorageDeviceD0Ev, 0xfffffff00496edc0
.globl __ZN20IOBlockStorageDeviceD1Ev
.set __ZN20IOBlockStorageDeviceD1Ev, 0xfffffff00496edbc
.globl __ZN20IOBlockStorageDeviceD2Ev
.set __ZN20IOBlockStorageDeviceD2Ev, 0xfffffff00496edb8
.globl __ZNK20IOBlockStorageDevice11getPropertyEPK8OSSymbol
.set __ZNK20IOBlockStorageDevice11getPropertyEPK8OSSymbol, 0xfffffff00496ee88
.globl __ZNK20IOBlockStorageDevice12getMetaClassEv
.set __ZNK20IOBlockStorageDevice12getMetaClassEv, 0xfffffff00496edc4
.globl __ZTV20IOBlockStorageDevice
.set __ZTV20IOBlockStorageDevice, 0xfffffff005cb44c0

// Not from marble: ShengUfs calls boot_progress_poll() after each verified block through a weak
// reference, and the static kernel link cannot leave it unresolved. No BootProgress layer on this
// board yet, so a weak no-op; a linked BootProgress definition wins.
.globl _boot_progress_poll
.weak_definition _boot_progress_poll
.p2align 2
_boot_progress_poll:
    ret
