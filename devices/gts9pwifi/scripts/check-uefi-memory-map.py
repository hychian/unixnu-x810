#!/usr/bin/env python3
"""Check that a Mu-Silicium MemoryMapLib.c reserves every fixed X810 carveout.

  check-uefi-memory-map.py MemoryMapLib.c x810-fedroid/docs/x810-research/MEMORY-MAP.md dts/gts9pwifi.dts

A range counts as covered only by map regions that are not EfiConventionalMemory: Mu-Silicium
hands every RAM-partition byte outside the static map to the OS as free memory.
"""
import re,sys
mapc=open(sys.argv[1]).read(); doc=open(sys.argv[2]).read(); dts=open(sys.argv[3]).read()
regs=[]
for m in re.finditer(r'\{"([^"]+)",\s*(0x[0-9A-Fa-f]+),\s*(0x[0-9A-Fa-f]+),\s*(\w+),\s*(\w+),\s*(\w+),\s*(\w+)',mapc):
    n,a,s,hob,res,attr,typ=m.groups(); a=int(a,16); s=int(s,16)
    if a>=0x80000000: regs.append((a,a+s,n,typ))
regs.sort()
bad=0
for (a,e,n,t),(b,f,n2,t2) in zip(regs,regs[1:]):
    if b<e: print("OVERLAP",n,n2); bad+=1
want={}
for m in re.finditer(r'\|\s*`(0x[0-9a-f]+)`\s*\|\s*`(0x[0-9a-f]+)`\s*\|\s*`([^`]+)`',doc): want[m[3]]=(int(m[1],16),int(m[2],16))
for m in re.finditer(r'\|\s*`(\w+)`\s*\|\s*`(0x[0-9a-f]+) \+ (0x[0-9a-f]+)`',doc): want[m[1]]=(int(m[2],16),int(m[3],16))
for m in re.finditer(r'([\w@-]+)\s*\{[^}]*?reg = <(0x[0-9a-f]+) (0x[0-9a-f]+) 0x0 (0x[0-9a-f]+)>',dts):
    want.setdefault("dts:"+m[1],((int(m[2],16)<<32)|int(m[3],16),int(m[4],16)))
for name,(a,s) in sorted(want.items(),key=lambda x:x[1]):
    e=a+s; cur=a
    for ra,re_,rn,rt in regs:
        if rt=="Conv": continue
        if ra<=cur<re_: cur=re_
    ok=cur>=e
    if not ok: bad+=1
    print("OK  " if ok else "MISS", f"{a:#011x}-{e:#011x}", name, "" if ok else f"(uncovered from {cur:#x})")
print(len(want),"ranges checked,",bad,"problems"); sys.exit(1 if bad else 0)
