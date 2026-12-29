#!/usr/bin/env python3
"""Build a fresh v6ncp.dsk from base + cleaned nosc-src + toolchain + wkacc config."""
import os, shutil
from fsedit import V6FSW, IALLOC, IFBLK, IFCHR
from dumpfs import V6FS

BASE = "v6rl02_40_45.dsk"
OUT = "v6ncp.dsk"
SRC = "nosc-src"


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
            hm = os.stat(p).st_mode & 0o777
            mode = 0o755 if (hm & 0o111) else 0o644
            fw.create_file(parent, name, data, mode=0o100000 | mode)
    fw.write_super()


def mknod(fw, parent, name, major, minor, isblk, perm=0o666):
    ino = fw.alloc_inode()
    typebits = IFBLK if isblk else IFCHR
    addr = [((major << 8) | minor) & 0xFFFF] + [0] * 7
    fw.put_inode(ino, IALLOC | typebits | perm, 1, 0, 0, 0, addr)
    fw.add_dirent(parent, name, ino)
    fw.write_super()


if __name__ == "__main__":
    shutil.copyfile(BASE, OUT)
    fw = V6FSW(OUT)
    sysino = fw.lookup("/usr/sys")
    overlay(fw, sysino, SRC)
    wk = fw.mkdir(sysino, "wkacc") if not any(nm == "wkacc" for _, nm in fw.listdir(sysino)) else fw.lookup("/usr/sys/wkacc")
    for f in ("configuration", "c.c", "l.s"):
        fw.create_file(wk, f, open("wkacc/" + f, "rb").read(), mode=0o100644)
    # PWB1 compiler passes into /lib
    libino = fw.lookup("/lib")
    base = V6FS(BASE)
    for name in ("c0", "c1", "c2"):
        orig = base.readfile(base.lookup("/lib/" + name))
        fw.create_file(libino, name + ".v6", orig, mode=0o100755)
        fw.create_file(libino, name, open("pwb1_" + name, "rb").read(), mode=0o100755)
    # device nodes: rl0 block/char major 1 (bdevsw index of rl)
    devino = fw.lookup("/dev")
    mknod(fw, devino, "rl0", 1, 0, True)
    mknod(fw, devino, "rrl0", 1, 0, False)
    fw.save()
    print("built", OUT, "nfree", fw.nfree)
