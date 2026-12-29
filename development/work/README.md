# development/work/ — the workshop behind the V6 NCP system

The working directory of the reconstruction: the patched Illinois/NOSC source
tree, the host-side disk-image tools, the kernel build configuration, the simh
patches, and the console scripts of the first day. Everything `log.html`
talks about lives here.

This is the bench, not the product. To *run* the result see the top-level
`README.md`; for what is on the V6 disk itself see `disk-state.md`.

## I want to...

| want | use |
|---|---|
| look inside a V6 disk image | `dumpfs.py` |
| change or add one file in a disk image | `addfile.py` |
| scripted edits of an image | `fsedit.py` |
| repair the free list after host-side edits | `rebuild_free.py IMG`; on a booted V6: `icheck -s /dev/rl0` |
| build a V6 disk image from scratch | `build_fresh.py` |
| drive a V6 console from a script | `v6sim.py` |
| see the kernel configuration that was used | `wkacc/` |
| diff against stock V6 sources | `vanilla-sys/` |
| rebuild pdp11-imp (simh with the IMP device) | `open-simh-imp-port.patch`, `simh/` |
| test the IMP device alone | `pdp11_imp_test.ini` |
| the sources | `nosc-src/` |

## The tools

### dumpfs.py — read a V6 disk image

    python3 dumpfs.py IMG            # superblock numbers only

From Python:

    from dumpfs import V6FS
    fs = V6FS("v6ncp.dsk")
    ino = fs.lookup("/etc/passwd")     # inode number (FileNotFoundError if absent)
    fs.readfile(ino)                   # -> bytes
    fs.listdir(fs.lookup("/"))         # -> [(inode, name), ...]
    fs.inode(ino)                      # dict: mode, nlink, uid, gid, size, addr

Two things to know: `listdir` also returns *deleted* directory slots — inode
number 0 with the old name bytes still in place — so test `if ino:`.
And don't print a binary file's contents (a `walk()` of the whole tree with
contents floods the terminal).

### fsedit.py — write a V6 disk image (host side)

    from fsedit import V6FSW
    fw = V6FSW("copy.dsk")
    parent = fw.lookup("/etc")
    fw.create_file(parent, "foo", b"data", mode=0o100644, uid=3, gid=3)
    fw.mkdir(parent, "newdir")
    fw.save()

`create_file`, `mkdir`, `lookup`, `listdir`, `readfile` mirror dumpfs; for
lower-level surgery there are `alloc_block`, `alloc_inode`, `put_inode`,
`write_super`.

**It leaks blocks on overwrite** — the old blocks of a replaced file are
never freed. So: build a fresh image in one pass (as `build_fresh.py` does)
rather than editing over and over, and afterwards run `rebuild_free.py` (or
boot the V6 and `icheck -s /dev/rl0`).

### addfile.py — replace one file

    python3 addfile.py IMG /etc/hosts localfile

A one-line convenience over fsedit (mode from the local file). Same leak
caveat.

### rebuild_free.py — reconstruct the free list

    python3 rebuild_free.py IMG [--low-first]

Rebuilds the V6 free-list chain from an inode scan (everything no inode uses is
free). `--low-first` hands out blocks below 10240 first: needed before writing
a kernel file the boot loader has to read (RL02 cylinder < 256 — see the
hard-won facts in the top README).

### v6sim.py — drive a V6 console from a script

    from v6sim import V6
    v = V6("v6ncp.dsk")         # boots rl0 with /rlunix, logs in as root, waits for '# '
    print(v.cmd("ls /"))         # send one line, return the output (waits for '# ')
    v.close()                    # sync, ^E, quit

`SIM` at the top is the simh binary to spawn — change it to your own pdp11
(it points at the zoo's pdp11 here). The console is a pexpect child (24x80);
`cmd()` sends CR line endings (the NOSC tty maps CR to NL). `V6(img,
kernel="rlnew")` boots another kernel file name at the boot loader's `!`
prompt.

### build_fresh.py — the disk image from zero

    cd work && python3 build_fresh.py        # writes v6ncp.dsk

From `v6rl02_40_45.dsk` (the squoze V6 RL02 base): overlays `nosc-src/` onto
`/usr/sys`, adds `wkacc` (configuration, c.c, l.s), installs the PWB 1.0
compiler (`pwb1_c0/c1/c2`) in `/lib` (the stock ones are kept as `*.v6`), and
makes `/dev/rl0`, `/dev/rrl0` (major 1). The kernel itself is then built on the
V6: `chdir /usr/sys`, `sh compile wkacc`, `sh loadit /usr/sys wkacc`,
`cp wkacc/unix /rlnew`, reboot (log §36).

### The first day's one-off scripts — history, not a pipeline

`prep1.py` … `prep11.py`, `q1.py` … `q4.py`, `chk1.py`, `boot_test.py`,
`runbuild1.py`, `runbuild2.py`, `recover_rlunix.py`: console sessions typed
once while bringing the system up (boot probes, toolchain installs, kernel
builds, the /rlunix recovery). Read them as examples of the interactive
sequence; don't expect to re-run them as they are. Their `.log` files are here
too (not in git).

## nosc-src/ — the source tree

The Illinois/NOSC "Network Unix" V6 sources in V6's own `usr/source` layout,
with our fixes in place. (It started from `nosc-files` in
github.com/pdp11/network-unix-v6; the fixes are what log.html describes.)

| dir | what |
|---|---|
| `h/` | kernel headers: `param.h`, `tty.h`, `net/*.h` … |
| `ken/` | V6 kernel core: sys1..4.c, alloc.c, slp.c, sig.c, sysent.c … |
| `dmr/` | device drivers: dh, rl, tty, pty, dhfdm … |
| `ncpk/` | the NCP kernel driver: `drivers/acc.c` (ACC LH-DH/11), impio.c, ncpio.c, nrdwr.c, contab.c … |
| `ncpd/` | the NCP daemon: 1main.c, files.c, ir_proc.c, hr_proc.c …; `smalldaemon.c` plus the prebuilt smalldaemon / Largedaemon |
| `ncpp/` | user programs: `tel-u/` (telnet, tn, nsw …), `tel-s/` (svrtel server, hnumcvt.c), `ftp-u/` (userftp), `ftp-s/` (srvrftp, srvrdaemon), `mail/` (sndmsg, snd, msg, mailer), `misc/` (band_in/out), `reset/`, `hosts.c`, `getdate*.c` |
| `s1/` `s2/` `s3/` | commands (sh.c, login, ls, cc …) and library helpers |
| `conf/` | the kernel config machinery and distribution build scripts (`compile`, `loadit`, `install`, mkconf) |
| `doc/` | the NOSC documents (IllinoisNCP.nr, getting.set.up …) |
| `mdec/` | boot blocks (rlboot …) |
| `bin/` | the tape's extra commands |
| `mh/` `mmdf/` | the MH and MMDF mail systems shipped on the tape — archive matter, not used |
| `new/` `green/` `green47/` | other people's trees that came with the tape — archive |

Caveats: it contains old versions (`.orig`, `.old`, …) beside the live files;
and the copy actually built on the zoo disks is `/usr/sys` there — `nosc-src`
matches it in most places but can lag a little (e.g. mailer.c).

## Build inputs and references

- `wkacc/` — the kernel build config: `configuration` (`rl`, `dh`, `acc`,
  `ptyc`), `c.c`, `l.s`; the `*.pty` variants are the pty-less configuration.
  On the V6 these go to `/usr/sys/wkacc`.
- `vanilla-sys/` — pristine V6 sources, for reference and diffing.
- `simh/` — the simh side: `pdp11-imp` (the pdp11 binary with the IMP device),
  `open-simh-imp-full.diff` (full diff from a clean open-simh 87eb7d5e to our
  tree), `pdp11_imp.c.fixed`.
- `open-simh-imp-port.patch` — the port of the IMP device onto a clean
  open-simh 87eb7d5e (what the zoo's `patches/pdp11-imp.patch` turns into
  against its own tree). Sources: open-simh/simh at 87eb7d5e; John Bruner's
  `pdp11_imp.c` from github.com/jdbruner/simh branch `ncp` (the files are in
  `../leads/`); the H316 IMP simulator is open-simh's (Bob Supnik) with the
  zoo's `h316-*.patch` set.
- `pdp11_imp_test.ini` — the simh device test for the IMP interface
  (`BIN/pdp11 PDP11/tests/pdp11_imp_test.ini` → 8 PASSED).
- `pwb1_c0` `pwb1_c1` `pwb1_c2` — PWB 1.0 compiler binaries (the stock c0
  overflows its symbol table on tty.c / impio.c).
- `mail/` — `hnconv.c` (name → number via `/usr/net/hnames`) and
  `siteinfo_illinois.h` / `siteinfo_harvard.h` (HOSTNAME, NETNUMBER) written
  for the mail programs.
- `imp49/imp49_v6host.simh` — the standalone H316 IMP 49 config of the
  pre-zoo bench.
- `ncplinux/` — logs from the linux-ncp client runs (not in git).
- `compile_dbg` — the distribution's `compile` script with tracing added.
- `impio_tail.c` — reconstruction of the tail of `ncpk/drivers/impio.c`.
- `disk-state.md` — what the working image contains: device majors, kernel facts.
- `zoo-disks-*.sha256` — sha256 hashes of the zoo clean snapshots.

## Disk images and logs here (not in git)

`*.dsk` are ignored by git: `v6rl02_40_45.dsk` is the squoze base,
`v6build.dsk`, `v6nosc.dsk`, `test1.dsk` are build steps, and `v6ncp.dsk` is
the current working build disk (the zoo's node disks are copies of it).
`*.log` (the first day's console transcripts) are ignored too, as is the
pristine upstream clone `jdbruner-simh/`.
