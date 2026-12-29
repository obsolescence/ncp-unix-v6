# v6ncp — exploration notes (2026-12-28)

Leads explored: (1) pdp11/network-unix-v6 repo, (2) arpanet-zoo PDP-11/ELF setup,
(3) the Gmail thread "Reviving NCP on unix v6" (Lars Brinkhoff, John D. Bruner,
Oscar, Angelo; Jun–Nov 2026).
Nothing coded or planned yet.

Working copy: ~/Documents/x5/pidp11/v6ncp/network-unix-v6 (master 464893a,
2026-04-24 "Files from Clem Cole."). Reference downloads in ./leads/.

## 1. What the repo contains

Four independent piles:

| dir | what |
|---|---|
| nosc-files + nosc.tar | Illinois/NOSC "Network Unix" for Unix V6 — the NCP stack. Identical to TUHS Early_Networking/NOSC/nosc.tar.gz (and SRI-NOSC in the utree). Files dated 1979. |
| jnc_bbn-files + jnc_bbn.tar.gz | BBN PDP-11 V6 with C TCP/IP (no NCP). Has a full-ish V6 kernel with BBN changes incl. ken/sys4.c, ncpkernel/impio.c, imp11a.c |
| tape1-files + tape1.tgz | BBN Vax-Unix 4.1BSD TCP beta tape (irrelevant) |
| clem-cole | sys4.c + impio.c, BBN-variant copies, added 2026-04-24 |
| doc | Kelley/Balocca/Kravitz 1978 "A Network Unix System for the ARPANET" (130 pp PDF), doc/IllinoisNCP.nr (NROFF manual), doc/IMP11-A.tar (40-page scanned drawing set: "IMP11-A PDP-11 Host to IMP Full Duplex NPR Interface", Computer Sciences Corp, Feb 1975, doc CSS-MO-P-3.3-20) |

nosc-files layout (395 files, 5.2 MB):
- h/ (+h/net/*.h): V6 kernel headers + NCP headers (param.h sets NOSC, NETSYS, CONSIZE=16, CPU40, NDH11=16 ...)
- ken/ (23 .c): complete V6 kernel set + Illinois mods (acct.c, badint.c, utilA/B.c)
- dmr/ (drivers): complete V6 drivers + extras (dh/dm, rx, hs, si, tm, ht, tc, rhstart, pty)
- ncpk/: NCP kernel (ncpio.c, nrdwr.c, nopcls.c, contab.c, kerbuf.c, btest.c, itol.c)
- ncpk/drivers/: impio.c (common), imp11a.c, acc.c, ill.c, vdhio.c+vdh.c, dti/ (DTI IMP-11A variant)
- ncpd/: NCP daemon sources (1main.c etc.) + binaries Largedaemon/Buggeddaemon
- ncpp/: telnet/ftp/mail/host/netpr/reset
- s1/s2/s3: modified userland (s1/cc.c = C supervisor, s1/sh.c = Yale shell, login.c, getty.c ...)
- conf/: mkconf.c, isconf, sysfix, table.h, m480 m40.s, l.s, c.c, green-style cfg
- green/ and green47/: a built configuration "rl dh imp" (RL01 + DH11 + IMP11-A),
  green47/unix 39128 B (PDP-11 a.out, not stripped), unix.greg 41852 B; strings:
  "Green-40 network UNIX Vx.x DN root=/dev/rl0 swap=/dev/rl0", IMP:/NCP symbols
- mdec/: RL01 boot block (rlboot, fsboot.s, rl.s), stp
- new/: 1979 incremental distribution bundle (new/dist.ufmt, 11 files) + dist.log
  (Greg @ NOSC's release notes mailing list, Apr–May 1979)

build: no make. Shell scripts: reconfigure, compile{,.orig,-old,.new}, loadit, install.
Kernel config = a "configuration" file (words, e.g. "rl dh imp") + mkconf -> c.c + l.s.
conf/l.s (hand-edited) wires 2 IMP-11A vectors: 124 (output) 274 (input), BR5,
handlers _i11a_iint/_i11a_oint. conf/table.h has "acc" (vector 270, BR5,
_acc_iint/_acc_oint) and "vdh" (vector 270, BR7) entries, no imp11a entry.
kernel cdevsw major 5 = ncpopen/ncpclose/ncpread/ncpwrite; daemon uses
/dev/ncpkernel, /etc/host_status, /usr/net/hnames, /usr/net/etc/largedaemon.

## 2. Source damage (tape recovery casualties)

nosc.tar from TUHS has the same damage — not a clone problem.

- ken/sys4.c 4622 B — ALL zeros. Missing 22 syscalls: getswit gtime stime
  setuid getuid setgid getgid getpid sync nice unlink chdir chmod chown smdate
  ssig kill times profil alarm pause ftime.
  (vanilla V6 TUHS v6root /usr/sys/ken/sys4.c is 3645 B and has no alarm/pause;
  NOSC adds alarm(27), pause(29), ftime(55, FASTIME).)
- ncpk/drivers/impio.c 30643 B — zero from offset 17408 (34*512 block boundary):
  truncates inside ihbget, then missing imphostlink? imp_odone, impstrat, imp_dwn,
  rest of ihbget etc. (symbol list from the built kernel shows them).
  vdhio.c (19694 B, complete) is the same layer's twin; jnc_bbn-files/ncpkernel has a
  complete impio.c for the BBN V6.
- ncpp/tel-u/telnet.c 25252 B — all zeros; but telnet.c.org (25243 B) exists.
- s1/crash.c 18131 B — zero from 8704 (tail lost). crash is a dump inspector.
- dmr/oldstuff/dv.c — all zeros (unused old driver).
- a few stray 0x01 bytes in ncpk/drivers/acc.c and others.

TUHS SRI-NOSC (utree) omits sys4.c & impio.c entirely; vatsalj17/unix-history-archive
mirror is the same cleaned tree. No other complete copy found yet.

## 3. Interfaces / what the kernel drivers expect

- imp11a.c: "IMP-11A" (Computer Sciences Corp, Feb 1975) at 0172410;
  shipped config green47; vectors 124/274 BR5 (conf/l.s). No simh model exists.
  A DTI rework of the same interface is ncpk/dti (letter from Paul Jones, Apr 1979).
- acc.c: ACC LH-DH/11 at 0167600, vector 270, BR5 (spl5). Register/bit names match
  the ACC manual (CSRI 0767600 ...). table.h has an "acc" entry. This is what John
  Bruner is emulating.
- ill.c: Illinois/ANTS interface at 0164000, spl4. Register layout matches the zoo's
  existing open-simh `II` device (pdp11-ii.patch: 164000, vectors 170/174, BR4,
  ANTS end-pointer mode) — but compile.orig marks "LATER ill": not wired in the build,
  no l.s vectors, and the zoo device's ANTS mode is listed untested.
- vdh.c/vdhio.c: Very Distant Host interface; complete code, no simh device.
- Zoo today (v:~/arpanet-zoo @ b4a519b): open-simh 87eb7d5e + patches (pdp11-ii.patch),
  II device present for ELF, no pdp11_imp.c. H316 IMP host interface over UDP
  (magic 'H316', PFLG_FINAL/PFLG_READY) is what the II device speaks.
  network.json: IMP49 is full (BBN-TENEX host3, LINUX host2, ELF host1).

## 4. What the emails say (progress already made)

Thread "Reviving NCP on unix v6", 15 messages Jun–Nov 2026 (plus quoted April–May).

- Apr 2026 John: building a V6 comparable to the Illinois system; RP04 disk; used
  2.11BSD as bridge to read Illinois tar and write tp tapes; Illinois depends on
  a later C compiler (unsigned/long) and their shell (s1/sh.c, Yale shell, builds
  ok); compiler proper c0/c1/c2 are not on the tape.
- May 1: took c0/c1/c2 from PWB 1.0 (v6-based); no working "cc -f" but targets
  11/70; identifies the 3 zeroed files (sys4.c, impio.c, telnet.c); reconstructing
  sys4.c + impio.c from the BBN ncpkernel sources, aligned to the Illinois kernel.
- Jun 16: "I was able to reconstruct the kernel sources that weren't extracted
  correctly ... by identifying the deltas in the BBN sources relative to the other
  NOSC sources and backing out their changes in impio.c." NOSC builds were for
  11/40 -> modified scripts for split I/D (45/70). Booted with switches 173030
  (single user) -> panic in front-panel switch service code (bad return from error
  handler); fixed. "the Illinois/NOSC kernel is booting now; ready to try
  connecting my v6 machine to an IMP." Notices acc.c == the Unibus interface of
  simh's KS10 IMP (kx10_imp.c).
- Lars: confirms ACC interface easiest; branch lars/ncp in ka10-simh interfaces
  kx10_imp.c with the H316 IMP; advises naming it pdp11_acc.c / device IMP, not
  copying too much from kx10_imp.c.
- Oct 8-13: short leaders: Illinois/NOSC supports only short leaders; H316 IMP
  software only supports short leaders; Lars added transparent short/long
  conversion in the host interface. John will drop TCP/IP code (NCP only; Lars
  agrees). SIMH PDP-11 interrupt issue: BR5 has all 32 bit positions assigned
  (open-simh still so); Mark Pizzolato added up to 64 interrupts per BR level to
  simh/simh (commit b7253dfa, 2026-10-21). John will borrow DMC11's bits during
  bring-up (no DMC11 driver in v6).
- Nov 13: John rewrote the kx10_imp subset for PDP-11; added program-driven I/O
  and bus-back (loopback); unit tests in bus-back + UDP loopback; "Next I'll hook
  up the H316 IMP and create some simple tests on the PDP-11 to exercise it. Once
  that's done I'll be ready to give the Illinois-NOSC v6 stack a try."
- Dec 20: Oscar -> himself: link to TUHS SRI-NOSC page.

His simh work is public: github.com/jdbruner/simh branch `ncp` (8df4f68c,
2026-11-12 "add LH-DH/11 IMP interface") adds PDP11/pdp11_imp.c (1101 lines),
tests/pdp11_imp_test.ini, tests/udploop.c, and pdp11_defs.h/sys/makefile hooks.
Requires simh/simh >= b7253dfa (64 ints/BR). Uses H316/h316_udp.c + h316_imp.h
(udp_create/send/receive, 'H316' magic framing — also in open-simh). His V6
tree/boot image is not public (no repo under jdbruner except simh forks).

## 5. Other source material found on the web

- TUHS Research/Dennis_v6: v6root.tar.gz — full V6 root incl. /usr/sys kernel
  sources (has sys4.c) and /bin binaries; v6src.tar.gz — /usr/source userland
  (no kernel).  (used for comparing sizes; not downloaded into the project)
- TUHS Early_Networking/NOSC/nosc.tar.gz = same as repo's nosc.tar.
- vatsalj17/unix-history-archive has V6, BBN-V6, SRI-NOSC (cleaned) mirrors.

## 6. Difficulty read (one paragraph, no plan)

Feasible, medium effort, no invention needed. The hard archaeology was already
done once by John Bruner (source repair + V6 boot, spring 2026) and his simh
device exists as a public branch, but neither his reconstructed V6 tree nor his
boot disk is published. From the public repo alone: ~18 KB of missing source in
two core files (sys4.c, impio.c tail — both have close relatives in the repo to
derive from) plus the telnet client ('.org' copy), a V6 build environment (TUHS
v6root/v6src + PWB1 compiler pieces + the Illinois shell/scripts — John's
recipe), and one of two driver/simh pairs:
  (a) ACC LH-DH/11: port John's pdp11_imp.c + the 64-interrupt change into the
      zoo's open-simh (written for simh/simh; ~1100 + ~100 lines), config "acc";
  (b) Illinois ANTS: reuse the zoo's existing II device with the ill.c driver
      (no simh code at all) — but ill.c is flagged "LATER ill" and never wired
      into compile/l.s, and the II device's ANTS mode is untested.
The end-to-end test (V6 NCP host talking to the zoo's H316 IMP: connect to
BBN-TENEX, linux-ncp, etc.) has not been reached on any side yet (John's
device tested only in loopback/UDP tests). Biggest risks: correctness of the
reconstructed impio.c NCP side, the untested ANTS path, and the V6 self-build
(compiler/split I/D/scripts). Zoo housekeeping (new host number, ncpd config
files /etc/host_status & /usr/net/hnames, /dev nodes) is configuration, not code.
