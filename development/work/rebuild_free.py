#!/usr/bin/env python3
"""Rebuild the V6 free list from a block scan.

The fsedit writer leaks blocks on overwrite, so the on-disk free list drifts
out of sync (icheck: "missing NNNN").  This reconstructs a consistent free
list: enumerate every block referenced by every allocated inode, everything
else is free, then lay the free blocks out as a V6 chain (superblock s_free[],
100 entries per level, entry[0] = next chain block, popped LIFO).

Usage: rebuild_free.py IMG [--low-first]

With --low-first the blocks below 10240 (RL02 cylinder < 256, which the V6
rl driver can address) are handed out before the rest -- needed when writing
a kernel file that the boot loader will read.
"""
import sys
from fsedit import V6FSW


def used_blocks(fw):
    """All blocks belonging to allocated inodes (incl. indirect blocks)."""
    used = set()
    for n in range(1, fw.ninodes + 1):
        i = fw.inode(n)
        if not (i["mode"] & 0o100000):
            continue
        addrs = i["addr"]
        if not (i["mode"] & 0o10000):
            for b in addrs:
                if b:
                    used.add(b)
        else:
            for idx in range(7):
                ib = addrs[idx]
                if not ib:
                    continue
                used.add(ib)
                ind = fw.block(ib)
                for k in range(256):
                    b = int.from_bytes(ind[k * 2:k * 2 + 2], "little")
                    if b:
                        used.add(b)
            ib = addrs[7]
            if ib:
                used.add(ib)
                ind = fw.block(ib)
                for j in range(256):
                    ib2 = int.from_bytes(ind[j * 2:j * 2 + 2], "little")
                    if ib2:
                        used.add(ib2)
                        ind2 = fw.block(ib2)
                        for k in range(256):
                            b = int.from_bytes(ind2[k * 2:k * 2 + 2], "little")
                            if b:
                                used.add(b)
    return used


def rebuild_free(fw, low_first=False, low_limit=10240):
    used = used_blocks(fw) | {0, 1} | set(range(2, 2 + fw.isize))
    F = [b for b in range(0, fw.fsize) if b not in used]
    if low_first:
        seq = [b for b in F if b < low_limit] + [b for b in F if b >= low_limit]
    else:
        seq = F
    # allocation order = seq (first element allocated first).  Pops are LIFO
    # from s_free[count-1], so store each chunk reversed.
    seq = list(seq)
    levels = []          # (kind, chunk, chain_block)
    while len(seq) > 100:
        chunk = seq[:99]
        seq = seq[99:]
        chain = seq.pop()        # chain block for the next level (last free)
        levels.append(("mid", chunk, chain))
    levels.append(("last", seq, None))

    for li, (kind, chunk, chain) in enumerate(levels):
        if kind == "mid":
            entries = [chain] + list(reversed(chunk))
            count = 100
        else:
            entries = [0] + list(reversed(chunk))
            count = 1 + len(chunk)
        entries += [0] * (100 - len(entries))
        if li == 0:
            fw.nfree = count
            fw.free = entries
        else:
            prev_chain = levels[li - 1][2]
            blk = bytearray(512)
            blk[0:2] = count.to_bytes(2, "little")
            for k in range(100):
                blk[2 + k * 2:4 + k * 2] = entries[k].to_bytes(2, "little")
            fw.setblock(prev_chain, bytes(blk))
    fw.write_super()
    return len(F)


if __name__ == "__main__":
    img = sys.argv[1]
    low = "--low-first" in sys.argv
    fw = V6FSW(img)
    n = rebuild_free(fw, low_first=low)
    fw.save(img)
    print("rebuilt free list: %d free blocks, nfree=%d, low_first=%s"
          % (n, fw.nfree, low))
