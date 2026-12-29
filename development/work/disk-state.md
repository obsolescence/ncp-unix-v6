# Disk image state (work/v6ncp.dsk, the working V6 system)

Base: squoze.net `v6rl02_40_45.dsk` (bootable V6 on RL02, 19000-block fs), rebuilt
by `work/build_fresh.py` (overlay: nosc-src under /usr/sys, wkacc config,
PWB1 c0/c1/c2 in /lib, /dev/rl0 node; then built self-hosted on V6).

## Kernel

`/usr/sys/wkacc/` — `configuration` is the 4-line file `rl`, `dh`, `acc`, `ptyc`
(replace with `wkacc/configuration` for the pty-less variant); `c.c` has
bdevsw rl + cdevsw dh, ncp (5), pty controller (6), pty slave (7), `nchrdev 8`;
`l.s` has the vectors. `sh compile wkacc; sh loadit /usr/sys wkacc` then
`cp wkacc/unix /rlnew`.

- `h/param.h` has `NBUF 6` (was 8; must keep `_end` < 0o140000 — see README).
- source fixes live in `work/nosc-src/` (acc.c/impio.c/imp.h, dmr/rl.c mask,
  ncpp/tel-u telnet fixups, ncpp/tel-s/hnumcvt.c reconstruction, ...).

## Devices (on the image)

| node | major | minor |
|---|---|---|
| /dev/ncpkernel | 5 | 0 |
| /dev/ptyA | 6 | 0 |
| /dev/ttyA | 7 | 0 |
| /dev/net/anyhost | 0200 | 0 |
| /dev/net/LINUX | 0200 | 0261 (177) |

## Files on the image

- /usr/net/etc/smalldaemon (954 B), Largedaemon (17648 B) — prebuilt from nosc-files/ncpd
- /usr/net/etc/svrtel (7202 B) — built from ncpp/tel-s/svrtel.c + hnumcvt.c
- /usr/bin/telnet (9156 B), /usr/bin/usrtelnetin (3044 B), mode 1755
- /usr/bin/ftp (8546 B) — userftp.c; linked with s3/ilongops.o + s3/csv.o
- /usr/net/etc/srvrftp (11450 B), /usr/net/etc/ftpsvr (1620 B) — ftp server
- /bin/dir — copy of /bin/ls (srvrftp execs /bin/dir for NLST/LIST)
- /etc/passwd: leading line `ftp:5onVm5n0:0:3::/:` (crypt("foo") = 5onVm5n0)
- /usr/sys/s3/ilongops.o, csv.o — assembled long-ops for linking (ldiv etc.)
- /usr/net/hnames: `V6 113` / `LINUX 177` / `TENEX 241`
- /etc/ttys: stock lines plus `1A-` (getty on /dev/ttyA for svrtel)
- /etc/host_status (512 B) — created by the daemon

## Milestone backups (backups/, not in this repo)

- v6ncp-GOOD-telnet-client.dsk — V6 telnet client works (non-pty kernel)
- v6ncp-both-directions.dsk — pty kernel; telnet client + svrtel server work
- v6ncp-zoo-harvard-20261228.dsk, v6ncp-zoo-illinois-20261228.dsk — the zoo's two V6
  disks after the mail, telnet-family, hosts, reset and band work (sha256 in
  work/zoo-disks-20261228.sha256)
- v6ncp-zoo-harvard-20261228-clean.dsk, v6ncp-zoo-illinois-20261228-clean.dsk — after the
  disk cleanup (§31): debris gone, free list rebuilt (icheck -s), /bin/sh.yale and three
  orphan inodes cleared, HARVARD rebuilt without the IMP:ldr printfs
- earlier: v6ncp-ncpd-running.dsk, v6ncp-telnet-works.dsk, v6ncp-before-pty.dsk, ...
