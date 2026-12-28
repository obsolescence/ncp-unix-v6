#!/usr/bin/env python3
"""Overlay the NOSC source tree into /usr/sys of a copy of the V6 RL02 image."""
import os, shutil, sys
from fsedit import V6FSW

BASE = "v6rl02_40_45.dsk"
SRC = "../network-unix-v6/nosc-files"
OUT = "v6nosc.dsk"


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
    fw.save()
    print("done", OUT, "nfree", fw.nfree)
