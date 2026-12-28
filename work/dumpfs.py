#!/usr/bin/env python3
"""Minimal Unix V6 filesystem reader on the host (for image inspection)."""
import sys

BSIZE = 512
INODE_SIZE = 32


class V6FS:
    def __init__(self, path):
        self.d = bytearray(open(path, "rb").read())
        sb = self.block(1)
        self.isize = int.from_bytes(sb[0:2], "little")
        self.fsize = int.from_bytes(sb[2:4], "little")
        self.nfree = int.from_bytes(sb[4:6], "little")
        self.free = [int.from_bytes(sb[6 + i * 2:8 + i * 2], "little") for i in range(100)]
        # inodes: index 1..isize*16-1
        self.ninodes = self.isize * (BSIZE // INODE_SIZE)

    def block(self, n):
        return self.d[n * BSIZE:(n + 1) * BSIZE]

    def inode(self, n):
        # V6 inode number n (1-based) lives in table slot n-1
        off = 2 * BSIZE + (n - 1) * INODE_SIZE
        raw = self.d[off:off + INODE_SIZE]
        mode = int.from_bytes(raw[0:2], "little")
        nlink = raw[2]
        uid = raw[3]
        gid = raw[4]
        size0 = raw[5]
        size1 = int.from_bytes(raw[6:8], "little")
        size = size0 * 65536 + size1
        addr = [int.from_bytes(raw[8 + i * 2:10 + i * 2], "little") for i in range(8)]
        return dict(mode=mode, nlink=nlink, uid=uid, gid=gid, size=size, addr=addr)

    def readfile(self, ino):
        i = self.inode(ino)
        sz = i["size"]
        if sz <= 0:
            return b""
        nblk = (sz + BSIZE - 1) // BSIZE
        out = bytearray()
        big = bool(i["mode"] & 0o010000)
        for bn in range(nblk):
            if not big:
                b = i["addr"][bn] if bn < 8 else 0
            else:
                idx = bn >> 8
                if bn & 0o174000:
                    idx = 7
                if idx < 7:
                    indb = i["addr"][idx]
                    if indb == 0:
                        b = 0
                    else:
                        ind = self.block(indb)
                        b = int.from_bytes(ind[(bn & 0o377) * 2:(bn & 0o377) * 2 + 2], "little")
                else:
                    db = i["addr"][7]
                    if db == 0:
                        b = 0
                    else:
                        ind = self.block(db)
                        j = ((bn >> 8) & 0o377) - 7
                        indb = int.from_bytes(ind[j * 2:j * 2 + 2], "little")
                        if indb == 0:
                            b = 0
                        else:
                            ind2 = self.block(indb)
                            b = int.from_bytes(ind2[(bn & 0o377) * 2:(bn & 0o377) * 2 + 2], "little")
            out += self.block(b) if b else bytes(BSIZE)
        return bytes(out[:sz])

    def listdir(self, ino):
        raw = self.readfile(ino)
        out = []
        for off in range(0, len(raw), 16):
            e = raw[off:off + 16]
            if len(e) < 16:
                break
            n = int.from_bytes(e[0:2], "little")
            name = e[2:16].split(b"\0")[0].decode("latin-1")
            out.append((n, name))
        return out

    def lookup(self, path):
        ino = 1
        parts = [p for p in path.split("/") if p]
        for p in parts:
            for n, name in self.listdir(ino):
                if name == p:
                    ino = n
                    break
            else:
                raise FileNotFoundError(path)
        return ino

    def walk(self, path="/", maxdepth=10, visit=None):
        ino = self.lookup(path)
        if visit:
            visit(path, ino)
        i = self.inode(ino)
        if i["mode"] & 0o170000 == 0o040000 and maxdepth > 0:
            for n, name in self.listdir(ino):
                if name in (".", "..") or n == 0:
                    continue
                self.walk(path.rstrip("/") + "/" + name, maxdepth - 1, visit)


if __name__ == "__main__":
    fs = V6FS(sys.argv[1])
    print("isize", fs.isize, "fsize", fs.fsize, "nfree", fs.nfree, "ninodes", fs.ninodes)
    what = sys.argv[2] if len(sys.argv) > 2 else "/"

    def visit(path, ino):
        i = fs.inode(ino)
        print("%6d %6d %06o %s" % (ino, i["size"], i["mode"], path))
    if what.startswith("ls:"):
        for n, name in fs.listdir(fs.lookup(what[3:])):
            print(n, repr(name))
    else:
        fs.walk(what, visit=visit)
