#!/usr/bin/env python3
"""Re-overlay nosc-src onto v6build.dsk, update wkacc, install PWB1 c0/c1/c2."""
import os
from fsedit import V6FSW
from dumpfs import V6FS

IMG = "v6build.dsk"
BASE = "v6rl02_40_45.dsk"


def overlay(fw, parent, path):
    for name in sorted(os.listdir(path)):
        p = os.path.join(path, name)
        if os.path.isdir(p):
            ino = None
            for n, nm in fw.listdir(parent):
                if nm == name:
                    ino = n
                    break
            if ino is None:
                ino = fw.mkdir(parent, name)
            overlay(fw, ino, p)
        elif os.path.isfile(p):
            data = open(p, "rb").read()
            fw.create_file(parent, name, data, mode=0o100644)
    fw.write_super()


fw = V6FSW(IMG)
sysino = fw.lookup("/usr/sys")
overlay(fw, sysino, "nosc-src")
wk = fw.lookup("/usr/sys/wkacc")
for f in ("configuration", "c.c", "l.s"):
    fw.create_file(wk, f, open("wkacc/" + f, "rb").read(), mode=0o100644)

base = V6FS(BASE)
libino = fw.lookup("/lib")
for name, local in (("c0", "pwb1_c0"), ("c1", "pwb1_c1"), ("c2", "pwb1_c2")):
    data = open(local, "rb").read()
    fw.create_file(libino, name, data, mode=0o100755)
# save the original V6 passes as .v6
for name in ("c0", "c1", "c2"):
    data = base.readfile(base.lookup("/lib/" + name))
    fw.create_file(libino, name + ".v6", data, mode=0o100755)
fw.save()
print("updated", IMG, "nfree", fw.nfree)
