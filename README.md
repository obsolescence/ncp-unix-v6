# ncp-unix-v6 — Unix V6 on the ARPANET (NCP), from the NOSC/Illinois sources

Running Unix V6 with its original NCP (ARPANET 1822 host↔IMP) networking on a
simulated PDP-11 and getting it to talk to an IMP. **Not TCP** — this is the
1978-era Illinois/NOSC "Network Unix" NCP stack, the ACC LH-DH/11 host
interface (emulated in simh from `jdbruner/simh`'s `pdp11_imp.c`) and the
arpanet-zoo simulated H316 IMP.

Read the development log first: [`log.html`](log.html).

Tests: `tests/v6nettest.py` — twelve end-to-end checks of telnet, FTP and mail
between the two V6 hosts and BBN-TENEX (both directions), PASS/FAIL with transcripts
saved in `tests/logs/`; see [`tests/README.md`](tests/README.md) and log.html §46.

## What works

- The reconstructed NOSC/Illinois network Unix kernel compiles, links and boots
  (`rlnew` on the disk image).
- The ACC LH-DH/11 IMP interface is emulated in open-simh (device tests pass)
  and is attached to a running H316 IMP 49, host slot 1 → host number 113.
- The V6 NCP daemon (`/usr/net/etc/smalldaemon`) initialises the IMP link and
  speaks NCP to a peer (`linux-ncp`).
- V6 telnet **client**: `telnet LINUX` → shell on the linux peer.
- V6 telnet **server** (`/usr/net/etc/svrtel`): the linux peer's
  `ncp-telnet -c 113` gets a `login:` prompt on a pty and a V6 shell.

## Layout

- `log.html` — the development log (also the publication draft).
- `EXPLORATION.md` — early survey notes: sources, drivers, simh.
- `leads/` — reference snippets (jdbruner's ncp-branch files, illum/H316 headers).
- `work/`
  - `nosc-src/` — the Illinois/NOSC V6 source tree, cleaned and patched
    (kernel drivers `ncpk/`, daemon `ncpd/`, user programs `ncpp/`).
  - `vanilla-sys/` — pristine V6 reference sources (extracted from the base disk).
  - `wkacc/` — kernel build config: `configuration` (`rl dh acc ptyc`), `c.c`, `l.s`.
  - `*.py` — build/analysis tooling: `dumpfs.py` (V6 file system reader),
    `fsedit.py` (writer), `rebuild_free.py` (free-list repair), `build_fresh.py`
    (rebuild the disk from the base), `v6sim.py` (pexpect driver), etc.
  - `open-simh-imp-port.patch` — simh side: the ACC LH-DH/11 device
    (`pdp11_imp.c` with the IMP-ready poll and the LH-DH/11 byte swap) plus the
    32-interrupts-per-BR port, applied on top of open-simh `87eb7d5e`.
  - `pdp11_imp_test.ini` — simh device tests for the IMP interface.
  - `imp49/imp49_v6host.simh` — H316 IMP 49 config with host slot 1 attached.
  - `pwb1_c0`, `pwb1_c1`, `pwb1_c2` — PWB 1.0 compiler binaries (TUHS).

## Not in the repo (kept locally, too large / generated)

- Disk images `*.dsk` (10 MB each): `work/v6ncp.dsk` is the current build disk;
  `backups/` holds milestone images, e.g.
  `v6ncp-GOOD-telnet-client.dsk` (V6→linux telnet client working) and
  `v6ncp-both-directions.dsk` (telnet client + svrtel server working).
- Upstream clones: `network-unix-v6/` (github.com/pdp11/network-unix-v6),
  `work/jdbruner-simh/` (jdbruner/simh branch `ncp`), and the arpanet-zoo tree
  (`run/ext/open-simh`, `run/ext/linux-ncp`, H316 IMP).

## Quick start

simh against the arpanet-zoo:

```
; build the PDP-11 simulator (open-simh 87eb7d5e + work/open-simh-imp-port.patch)
set cpu 11/45
set rl rl0
set rl0 rl02
att rl0 v6ncp.dsk
set imp enabled
att imp 21149:127.0.0.1:20149      ; V6 host 113 (0161) on IMP 49 slot 1
d sr 1
boot rl0                          ; at "!" type: rlnew
```
login `root` (no password), then:

```
/usr/net/etc/smalldaemon &        ; NCP daemon: IMP:Reset, IMP:Init, 3 NOPs
/usr/net/etc/svrtel &             ; telnet server on socket 23
```

Peer side (arpanet-zoo `run/ext/linux-ncp`, host 177):
`src/ncpd 127.0.0.1 20249 21249`, `apps/ncp-telnet -s` (listener),
`apps/ncp-telnet -c 113` (client to V6).

## Hard-won facts (see log.html for the stories)

- **Kernel data must stay below 0o140000.** The u block lives at virtual
  0o140000 (`_u = 140000`, an absolute assembler symbol) and `retu()` reloads
  KISA6 per process. If `_end` crosses 0o140000 the last bss objects get
  remapped away after the first context switch. We picked `NBUF 8 → 6`
  (`h/param.h`) to get `_end` = 0o136572. Check `_end < 0o140000` after every
  kernel change.
- **The RL02 driver can only read cylinders < 256** without the mask patch: the
  kernel file (booted from the standalone loader) must live in blocks < 10240.
- **The ACC LH-DH/11 swaps the bytes of each 16-bit message word**; the simh
  device does it in `imp_swab()`.
- V6 host number 113 = 0161 octal; linux peer 177 = 0261; `/dev/net/<NAME>`
  char device with MINOR = host number and MAJOR sign bit set (0200).
