# ncp-unix-v6 — the release

Everything needed to run Unix V6 with its Illinois/NOSC NCP (ARPANET 1822,
host↔IMP) networking yourself.

    v6-disks.zip        the two V6 disk images (10.5 MB each, compressed to 5 MB)
      v6-illinois.dsk   host ILLINOIS (host number 12)
      v6-harvard.dsk    host HARVARD (host number 137) — our test host
    simh/               the simulator patches, and where they come from
    CUSTOMISE.md        the host table, accounts, ptys: how to change them
    ../development/     the sources, the tools, the log of the work
    ../log.html         what was done, and how

## The two disks

Both are the same Unix V6 system on an RL02 disk (19000 blocks): the kernel
built from the Illinois/NOSC sources (`rlnew` on the disk; `/rlunix` is the
squoze base kernel), the NCP daemon (`/usr/net/etc/smalldaemon`), the telnet
servers (`svrtel` on socket 23, `srvrtelnet` on socket 1), FTP
(`ftpsvr`/`srvrftp`, socket 3), the user programs (`telnet`, `tn`, `ftp`,
`sndmsg`/`mailer`/`msg`), and under `/usr/sys` the sources with the PWB 1.0
compiler in `/lib` — you can rebuild the kernel on the V6 itself.

Both carry `/usr/net/hnames` (16 host names → numbers) and a `/dev/net/<NAME>`
device node per host (see `CUSTOMISE.md`). Accounts: `root` (no password),
`guest`/`guest` (uid 4), `ftp`/`foo` (uid 0). HARVARD's `/etc/passwd` also has
`FTP`/`FOO` (TENEX upcases its input).

### A word about HARVARD

For the V6↔V6 tests a second V6 host was needed: we borrowed the zoo's host
slot HARVARD (IMP 9, host 2) and put a copy of the V6 disk there. **HARVARD was
our experimental test setup.** Historically that slot is HARV-11, a PDP-11
user host (RFC 597) — as far as we know, the real Harvard PDP-11 did not run
this software. (ILLINOIS is likewise the zoo's name for the host at IMP 12,
host 0; the 1973 tables call it ILL-CAC, an ANTS PDP-11/20. The name is taken
from the Illinois/NOSC stack the software comes from.)

## Boot it

The simulator must have the ACC LH-DH/11 IMP device — `pdp11-imp`;
[`simh/README.md`](simh/README.md) has the build recipe (open-simh `87eb7d5e`
+ two patches). Then:

    $ pdp11
    sim> set cpu 11/45
    sim> set rl0 rl02
    sim> att rl0 v6-illinois.dsk
    sim> d sr 1
    sim> boot rl0
    ! rlnew                   <- the kernel file name at the boot loader's prompt
    ...
    login: root
    # /usr/net/etc/smalldaemon &      <- the NCP daemon (needs an IMP, below)
    # /usr/net/etc/ftpsvr &
    # /usr/net/etc/svrtel &
    # /usr/net/etc/srvrtelnet &
    # /usr/net/etc/mailer 5 3 1 &     <- optional: the mail delivery daemon

Without an IMP the machine still boots and runs as a plain V6; the NCP daemon
will just have no link.

## Networking: the IMP

The host's NCP talks to an IMP over the LH-DH/11 interface; the simh device
connects over UDP to an H316 IMP simulator — open-simh's H316 plus the
`h316-*.patch` files in `simh/`. Our runs wired IMPs and hosts together with
the arpanet-zoo (github.com/aap/arpanet-zoo); its v6 cage is our local branch,
not published. The simh side is the `set imp` / `att imp` pair:

    sim> set imp enabled
    sim> att imp 21012:127.0.0.1:20012     <- own UDP port : host : the IMP's port

(ILLINOIS's line from the zoo; the peer side uses the same two ports swapped.)

## Accounts

- `root` — no password (deliberate)
- `guest` / `guest` — uid 4, home `/usr/guest`
- `ftp` / `foo` — the FTP server's login (uid 0)
- `FTP` / `FOO` — the same, uppercase (HARVARD only; TENEX upcases input)

## Customising

[`CUSTOMISE.md`](CUSTOMISE.md) — host table, device nodes, accounts, ptys.

## Why the two disks

They are the two zoo nodes of our test bed: ILLINOIS is the V6 host; HARVARD
is a second copy for the two-host checks. They are one system; they differ in
small details (siteinfo.h says which host, /etc/passwd on HARVARD has the
FTP/FOO login, build products).

## What this is built from (provenance)

- **The V6 sources**: Illinois/NOSC "Network Unix" — github.com/pdp11/network-unix-v6
  (`nosc-files`; same as TUHS's SRI-NOSC). Our changes: log.html §43.
- **Open SIMH** — https://github.com/open-simh/simh — commit `87eb7d5e`
  (`87eb7d5e96f9ce0ee6ac183e20160e5c486b0712`, 2026-07-15, "S3: Fix zoned
  decimal negative number representation"), MIT licence (LICENSE.open-simh.txt).
  It provides the PDP-11 simulator and the H316 IMP simulator (Bob Supnik).
- **The PDP-11 ACC LH-DH/11 IMP device** (`pdp11_imp.c`): John D. Bruner's,
  from github.com/jdbruner/simh branch `ncp`, commit `8df4f68c` — with our
  fixes (the IMP-ready poll, the LH-DH/11 byte swap, the multi-datagram
  fragment fix).
- **The patches**: `simh/pdp11-ii.patch` (the zoo's II IMP interface device),
  `simh/pdp11-imp.patch` (the ACC device and the 64-interrupt change),
  `simh/h316-*.patch` (H316 IMP simulator fixes) are from our arpanet-zoo
  work tree (github.com/aap/arpanet-zoo, our branch `v6`, not pushed).
- **The disk images**: built with `development/work` (the log tells the story).

## Checksums (sha256)

    1fe90fc5fa0e5fcf7f771a24e24aa857f9ad4431c1ccd8f9988f95be28a532d5  v6-disks.zip
    a8a83e520432b2d445342b696eaed05188d11b00bbf8dd15b5d4259bf49adb6f  v6-illinois.dsk
    a0fe1df969a9c1c51753fe684071467035e9f5eb4494ad8995cf6b47e01f5203  v6-harvard.dsk

`v6-disks.zip.sha256` holds the first line for `sha256sum -c`.
