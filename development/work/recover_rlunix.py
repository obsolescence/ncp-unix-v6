#!/usr/bin/env python3
"""Put a bootable squoze kernel back at /rlunix in low blocks."""
import sys
sys.path.insert(0, '/home/x/Documents/x5/pidp11/v6ncp/development/work')
from dumpfs import V6FS
from fsedit import V6FSW
from rebuild_free import rebuild_free

IMG = '/home/x/Documents/x5/pidp11/v6ncp/development/work/v6ncp.dsk'
SRC = '/home/x/Documents/x5/pidp11/v6ncp/development/work/v6nosc.dsk'
src = V6FS(SRC)
data = src.readfile(src.lookup('/rlunix'))
print('squoze rlunix', len(data))

fw = V6FSW(IMG)
n = rebuild_free(fw, low_first=True)
print('free rebuilt:', n)
ino = fw.create_file(1, 'rlunix', data, mode=0o100666, uid=3, gid=3)
i = fw.inode(ino)
print('rlunix inode', ino, 'size', i['size'], 'addr', i['addr'])
# list its blocks
inv = [b for b in i['addr'][:7] if b]
ind = fw.block(inv[0])
blks = [int.from_bytes(ind[k * 2:k * 2 + 2], 'little') for k in range(256)]
blks = [b for b in blks if b]
print('n block', len(blks), 'first', blks[:2], 'last', blks[-2:],
      'max', max(blks + inv))
fw.save(IMG)
print('saved')
