#!/usr/bin/env python3
"""Unix V6 filesystem writer (host side): add files/dirs to a V6 disk image."""
import os

BSIZE = 512
INODE_SIZE = 32
IALLOC = 0o100000
IFMT = 0o060000
IFDIR = 0o040000
IFCHR = 0o020000
IFBLK = 0o060000
ILARG = 0o010000
ISUID = 0o04000
ISGID = 0o02000
IREAD = 0o400
IWRITE = 0o200
IEXEC = 0o100


class V6FSW:
    def __init__(self, path):
        self.path = path
        self.d = bytearray(open(path, "rb").read())
        sb = self.block(1)
        self.isize = int.from_bytes(sb[0:2], "little")
        self.fsize = int.from_bytes(sb[2:4], "little")
        self.nfree = int.from_bytes(sb[4:6], "little")
        self.free = [int.from_bytes(sb[6 + i * 2:8 + i * 2], "little") for i in range(100)]
        self.ninodes = self.isize * (BSIZE // INODE_SIZE)

    def block(self, n):
        return self.d[n * BSIZE:(n + 1) * BSIZE]

    def setblock(self, n, data):
        assert len(data) == BSIZE, len(data)
        self.d[n * BSIZE:(n + 1) * BSIZE] = data

    def inode_off(self, n):
        return 2 * BSIZE + (n - 1) * INODE_SIZE

    def inode(self, n):
        off = self.inode_off(n)
        raw = self.d[off:off + INODE_SIZE]
        mode = int.from_bytes(raw[0:2], "little")
        size0 = raw[5]
        size1 = int.from_bytes(raw[6:8], "little")
        addr = [int.from_bytes(raw[8 + i * 2:10 + i * 2], "little") for i in range(8)]
        return dict(raw=raw, mode=mode, nlink=raw[2], uid=raw[3], gid=raw[4],
                    size=size0 * 65536 + size1, addr=addr)

    def put_inode(self, n, mode, nlink, uid, gid, size, addr, atime=0, mtime=0):
        off = self.inode_off(n)
        raw = bytearray(INODE_SIZE)
        raw[0:2] = mode.to_bytes(2, "little")
        raw[2] = nlink & 0xFF
        raw[3] = uid & 0xFF
        raw[4] = gid & 0xFF
        raw[5] = (size >> 16) & 0xFF
        raw[6:8] = (size & 0xFFFF).to_bytes(2, "little")
        for i, a in enumerate(addr):
            raw[8 + i * 2:10 + i * 2] = a.to_bytes(2, "little")
        raw[24:28] = atime.to_bytes(4, "little")
        raw[28:32] = mtime.to_bytes(4, "little")
        self.d[off:off + INODE_SIZE] = raw

    def write_super(self):
        sb = bytearray(BSIZE)
        sb[0:2] = self.isize.to_bytes(2, "little")
        sb[2:4] = self.fsize.to_bytes(2, "little")
        sb[4:6] = self.nfree.to_bytes(2, "little")
        for i in range(100):
            v = self.free[i] if i < len(self.free) else 0
            sb[6 + i * 2:8 + i * 2] = v.to_bytes(2, "little")
        self.setblock(1, bytes(sb))

    def alloc_block(self):
        if self.nfree <= 0:
            raise RuntimeError("no free blocks")
        self.nfree -= 1
        b = self.free[self.nfree]
        if b == 0:
            raise RuntimeError("free list corrupted at %d" % self.nfree)
        if self.nfree <= 0:
            # b is a free-list block: read it for the next list
            blk = self.block(b)
            self.nfree = int.from_bytes(blk[0:2], "little")
            self.free = [int.from_bytes(blk[2 + i * 2:4 + i * 2], "little") for i in range(100)]
        # zero the block
        self.setblock(b, bytes(BSIZE))
        return b

    def alloc_inode(self):
        for n in range(1, self.ninodes + 1):
            if self.inode(n)["mode"] == 0:
                return n
        raise RuntimeError("no free inodes")

    def readfile(self, ino):
        i = self.inode(ino)
        sz = i["size"]
        nblk = (sz + BSIZE - 1) // BSIZE
        out = bytearray()
        big = bool(i["mode"] & ILARG)
        for bn in range(nblk):
            if not big:
                if bn >= 8:
                    raise RuntimeError("small file with >=8 blocks")
                b = i["addr"][bn]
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
                    ind = self.block(db)
                    j = ((bn >> 8) & 0o377) - 7
                    indb = int.from_bytes(ind[j * 2:j * 2 + 2], "little")
                    ind2 = self.block(indb)
                    b = int.from_bytes(ind2[(bn & 0o377) * 2:(bn & 0o377) * 2 + 2], "little")
            if b == 0:
                out += bytes(BSIZE)
            else:
                out += self.block(b)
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

    def lookup(self, path, create=False):
        ino = 1
        for p in [x for x in path.split("/") if x]:
            found = None
            for n, name in self.listdir(ino):
                if name == p:
                    found = n
                    break
            if found is None:
                if not create:
                    raise FileNotFoundError(path)
                found = self.mkdir(ino, p)
            ino = found
        return ino

    def add_dirent(self, dir_ino, name, child_ino):
        raw = bytearray(self.readfile(dir_ino))
        # replace existing entry or find a free slot
        slot = None
        for off in range(0, len(raw), 16):
            n = int.from_bytes(raw[off:off + 2], "little")
            nm = raw[off + 2:off + 16].split(b"\0")[0].decode("latin-1")
            if n == 0:
                if slot is None:
                    slot = off
            elif nm == name:
                raw[off:off + 2] = child_ino.to_bytes(2, "little")
                self.write_file_data(dir_ino, bytes(raw))
                return
        if slot is None:
            slot = len(raw)
            raw += bytes(16)
        raw[slot:slot + 2] = child_ino.to_bytes(2, "little")
        nm = name.encode("latin-1")[:14]
        raw[slot + 2:slot + 16] = nm + bytes(14 - len(nm))
        self.write_file_data(dir_ino, bytes(raw))

    def write_file_data(self, ino, data):
        """Rewrite a file's contents (allocating blocks as needed)."""
        i = self.inode(ino)
        nblk = (len(data) + BSIZE - 1) // BSIZE
        if nblk <= 8:
            # small form (ILARG clear): 8 direct addresses
            addr = []
            for bn in range(nblk):
                b = i["addr"][bn] if not (i["mode"] & ILARG) and bn < 8 else 0
                if b == 0:
                    b = self.alloc_block()
                self.setblock(b, data[bn * BSIZE:(bn + 1) * BSIZE].ljust(BSIZE, b"\0"))
                addr.append(b)
            addr += [0] * (8 - len(addr))
            mode = (i["mode"] | IALLOC) & ~ILARG
            self.put_inode(ino, mode, i["nlink"], i["uid"], i["gid"], len(data), addr)
        else:
            # large form (ILARG): i_addr[0..6] indirect (256 ptrs each), i_addr[7] double
            addr = [0] * 8
            mode = (i["mode"] | IALLOC | ILARG)
            for bn in range(nblk):
                idx = bn >> 8
                if idx < 7:
                    if addr[idx] == 0:
                        addr[idx] = self.alloc_block()
                    ind = bytearray(self.block(addr[idx]))
                    off = (bn & 0o377) * 2
                    b = int.from_bytes(ind[off:off + 2], "little")
                    if b == 0:
                        b = self.alloc_block()
                        ind[off:off + 2] = b.to_bytes(2, "little")
                        self.setblock(addr[idx], bytes(ind))
                else:
                    if addr[7] == 0:
                        addr[7] = self.alloc_block()
                    dbl = bytearray(self.block(addr[7]))
                    j = ((bn >> 8) & 0o377) - 7
                    doff = j * 2
                    indb = int.from_bytes(dbl[doff:doff + 2], "little")
                    if indb == 0:
                        indb = self.alloc_block()
                        dbl[doff:doff + 2] = indb.to_bytes(2, "little")
                        self.setblock(addr[7], bytes(dbl))
                    ind = bytearray(self.block(indb))
                    off = (bn & 0o377) * 2
                    b = int.from_bytes(ind[off:off + 2], "little")
                    if b == 0:
                        b = self.alloc_block()
                        ind[off:off + 2] = b.to_bytes(2, "little")
                        self.setblock(indb, bytes(ind))
                self.setblock(b, data[bn * BSIZE:(bn + 1) * BSIZE].ljust(BSIZE, b"\0"))
            self.put_inode(ino, mode, i["nlink"], i["uid"], i["gid"], len(data), addr)
        # persist superblock after allocations
        self.write_super()

    def create_file(self, parent_ino, name, data, mode=0o100644, uid=3, gid=3, mtime=0):
        # if exists, overwrite
        for n, nm in self.listdir(parent_ino):
            if nm == name:
                self.write_file_data(n, data)
                return n
        ino = self.alloc_inode()
        self.put_inode(ino, IALLOC | mode, 1, uid, gid, 0, [0] * 8, 0, mtime)
        self.add_dirent(parent_ino, name, ino)
        self.write_file_data(ino, data)
        return ino

    def mkdir(self, parent_ino, name, mode=0o40755, uid=3, gid=3):
        ino = self.alloc_inode()
        self.put_inode(ino, IALLOC | IFDIR | mode, 2, uid, gid, 0, [0] * 8)
        self.write_file_data(ino, b"")
        self.add_dirent(parent_ino, name, ino)
        # now fill . and ..
        self.add_dirent(ino, ".", ino)
        self.add_dirent(ino, "..", parent_ino)
        # bump parent nlink for ".."
        p = self.inode(parent_ino)
        self.put_inode(parent_ino, p["mode"], p["nlink"] + 1, p["uid"], p["gid"],
                       p["size"], p["addr"], int.from_bytes(p["raw"][24:28], "little"),
                       int.from_bytes(p["raw"][28:32], "little"))
        self.write_super()
        return ino

    def save(self, path=None):
        self.write_super()
        open(path or self.path, "wb").write(self.d)


def add_tree(fw, parent_ino, dirpath, skip=(), uid=3, gid=3):
    """Recursively add a host directory into the fs; skip set of basenames."""
    for name in sorted(os.listdir(dirpath)):
        if name in skip:
            continue
        p = os.path.join(dirpath, name)
        if os.path.isdir(p):
            ino = None
            for n, nm in fw.listdir(parent_ino):
                if nm == name:
                    ino = n
                    break
            if ino is None:
                ino = fw.mkdir(parent_ino, name)
            add_tree(fw, ino, p, skip, uid, gid)
        else:
            with open(p, "rb") as f:
                data = f.read()
            fw.create_file(parent_ino, name[:14], data, mode=0o100644, uid=uid, gid=gid)


if __name__ == "__main__":
    import sys
    # self-test: add a hello file to root of a copy
    fw = V6FSW(sys.argv[1])
    root = 1
    fw.create_file(root, "hello", b"hello from the host\n")
    fw.save(sys.argv[2])
    print("wrote", sys.argv[2], "nfree", fw.nfree)
