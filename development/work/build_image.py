#!/usr/bin/env python3
"""Build v6build.dsk: base image + cleaned nosc-src over /usr/sys + wkacc config."""
import os, shutil
from fsedit import V6FSW

BASE = "v6rl02_40_45.dsk"
SRC = "nosc-src"
OUT = "v6build.dsk"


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
            with open(p, "rb") as f:
                data = f.read()
            fw.create_file(parent, name, data, mode=0o100644)
    fw.write_super()


if __name__ == "__main__":
    shutil.copyfile(BASE, OUT)
    fw = V6FSW(OUT)
    sysino = fw.lookup("/usr/sys")
    overlay(fw, sysino, SRC)
    # add wkacc config dir
    wk = None
    for n, nm in fw.listdir(sysino):
        if nm == "wkacc":
            wk = n
            break
    if wk is None:
        wk = fw.mkdir(sysino, "wkacc")
    for f in ("configuration", "c.c", "l.s"):
        data = open(os.path.join("wkacc", f), "rb").read()
        fw.create_file(wk, f, data, mode=0o100644)
    fw.save()
    print("built", OUT, "nfree", fw.nfree)
