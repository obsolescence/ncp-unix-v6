# ncp-unix-v6 — Unix V6 on the ARPANET (NCP), from the NOSC/Illinois sources

> [!IMPORTANT]
> **Part of the Arpanet Reconstruction Project.**
> Run your own Arpanet: <https://obsolescence.dev/arpanet_run.html>

> **Experimental but working Arpanet NCP on unix v6.**
>
> Disclaimer: I only did the last steps, based on the work of many, but
> specifically [Lars Brinkhoff](https://github.com/pdp11/network-unix-v6) (the
> ncp-unix-v6 repo) and the research of
> [John Bruner](https://github.com/jdbruner/simh/tree/ncp). John turned out to
> have a working NCP unix v6 already; if it is released you probably will be
> better off with his version; this repo was done mostly using AI.

Running Unix V6 with its original NCP (ARPANET 1822 host↔IMP) networking on a
simulated PDP-11, talking to an IMP. **Not TCP** — this is the 1978-79
Illinois/NOSC "Network Unix" NCP stack, the ACC LH-DH/11 host interface
(emulated in simh from `jdbruner/simh`'s `pdp11_imp.c`) and the arpanet-zoo
simulated H316 IMP.

**To run it yourself, start at [`release/README.md`](release/README.md)** — the
disk images, the simulator patches, how to boot, how to customise the host
table and the accounts. The story is in [`log.html`](https://obsolescence.github.io/ncp-unix-v6/log.html); the workshop
(sources, tools) is under [`development/`](development/).

## What works (29 Dec 2026)

Two V6 hosts on the arpanet-zoo — ILLINOIS (host 12, IMP 12 slot 0) and
HARVARD (host 137, IMP 9 slot 2) — run the NCP daemon
(`/usr/net/etc/smalldaemon`), the telnet servers (`svrtel` socket 23,
`srvrtelnet` socket 1), the FTP server (`ftpsvr`/`srvrftp`, socket 3) and the
user programs: `telnet`, `tn`, `ftp`, `sndmsg`/`mailer`/`msg`.

(HARVARD is a borrowed host slot — the experimental second V6: historically it
was HARV-11, a PDP-11 user host, not a Unix V6 system. See
`development/tests/README.md`.)

End to end, through the hosts' own programs (`development/tests/v6nettest.py`,
12/12):

- telnet, FTP and mail between the two V6 hosts, both directions
- the same between a V6 host and BBN-TENEX (its User Telnet 3.5,
  FTP Server 1.43, SNDMSG/READMAIL), both directions
- V6 → ITS (MIT-AI, MIT-DMS): `telnet` and `tn` work; `getdate` sets the clock
  from MIT-AI
- V6 → TOPS-20AN (UTAH-20): `telnet`, `LOGIN GUEST SECRET`, `SYSTAT` work
- linux-ncp peer: `ncp-telnet` both ways; `ncp-ftp` only with the V6 client
  (its RFC 165/354/542 socket numbering differs — authentic, log §17)

Open question: V6 → SU-AI (WAITS) — the open is refused, "Host is Unavailable"
with `telnet`, "Can't connect to host" with `tn`; nothing shows on the SU-AI
console, so WAITS's NCP turns it down before LISTNR sees it — cause not known
(log §47). `netpr` and `host` (NALCON) are left out by choice.

One telnet session at a time, as the configuration came from the archive: one
pty pair (`/dev/ptyA`, `/dev/ttyA`; `h/param.h` has NPTY 2). More sessions can
be configured (more pty/tty nodes and a larger NPTY), but that is not done.

## Accounts

Two user login options — the passwordless root is deliberate:

- `root` — no password; the console is already logged in as root
- `guest` / `guest` — uid 4, home `/usr/guest`; the visitor login (`%` prompt)

For FTP: `ftp` / `foo` (uid 0), and `FTP` / `FOO` for the TENEX-upcased login
(HARVARD only).

## Quick start (with the arpanet-zoo)

    cd ~/Documents/x5/arpanet2/arpanet-zoo
    /usr/bin/python3 ./arpa up imp4 imp12 imp6 imp31 imp5 imp9 imp49 illinois harvard linux bbn-tenex
    /usr/bin/python3 ./arpa status ILLINOIS HARVARD BBN-TENEX
    /usr/bin/python3 ./arpa console ILLINOIS          # the V6 console (already root)

The V6 stops are the two hosts and the IMPs on their path; `linux` is the
linux-ncp peer, `bbn-tenex` the TENEX for the interop tests. Add
`imp16 imp11 utah-20 mit-dms mit-ai su-ai` for the other peers of §47.

`arpa console NODE` shows a node's simulator window; the V6 shell there is
already logged in as root. The boot (what the v6 cage types):
`boot rl0` → at the `!` prompt the kernel's name, `rlnew` → `login: root` →
`/usr/net/etc/smalldaemon &`, `ftpsvr`, `svrtel`, `srvrtelnet` (`cages/v6`).

Mail needs the mailer, which the cage does not start:
`/usr/net/etc/mailer 5 3 1 &` (5 s cycle, with logging). The test suite
starts it when needed.

A standalone way (pdp11-imp + the disk images, without the zoo) is in
[`release/README.md`](release/README.md).

## Tests

`development/tests/v6nettest.py` — twelve end-to-end checks of telnet, FTP and
mail, V6↔V6 and V6↔TENEX, both directions: PASS/FAIL and a transcript per test
in `development/tests/logs/<timestamp>/`. See
[`development/tests/README.md`](development/tests/README.md) (§46).

    cd ~/Documents/x5/pidp11/v6ncp
    /usr/bin/python3 development/tests/v6nettest.py               # all 12, about 5 1/2 minutes
    /usr/bin/python3 development/tests/v6nettest.py --list

## Disk images

The two disk images to ship are in [`release/`](release/) (a zip of the two
`.dsk`, see `release/README.md`). Locally:
`backups/v6ncp-zoo-illinois-20261229-clean.dsk` and
`…-harvard-…-clean.dsk` are the zoo node disks, cleaned for a final image: no
test debris, no mail, `icheck -s` rebuilt the free list (ILLINOIS; the last
icheck showed "missing 44"), both `icheck` and `dcheck` silent; hashes in
`development/work/zoo-disks-20261229.sha256`. To use one:
`cp backups/v6ncp-zoo-illinois-20261229-clean.dsk
~/Documents/x5/arpanet2/arpanet-zoo/run/nodes/illinois/v6.dsk`.

A disk carries `/usr/net/hnames` and a `/dev/net/<NAME>` node for every host
of the zoo network, so the same image works for any v6 node. Older milestone
images are in `backups/` too (the 28 Dec pair: `…-20261228-clean.dsk`).

## Layout

- `release/` — what a visitor needs: the disk images (zip), the simulator
  patches with provenance, and the how-to (run, customise).
- `log.html` — the development log (also the publication draft).
- `development/` — the workshop:
  - `work/` — the patched source tree, disk-image tools, kernel build config,
    simh patches; detailed map and tool usage: [`development/work/README.md`](development/work/README.md).
  - `leads/` — reference snippets (jdbruner's ncp-branch files, H316 headers).
  - `tests/` — `v6nettest.py`, its README, the saved transcripts.
  - `EXPLORATION.md` — early survey notes: sources, drivers, simh.

## Not in the repo (kept locally, too large / generated)

- Disk images `*.dsk` (10 MB each; the two you need are zipped in `release/`):
  `development/work/v6ncp.dsk` is the current build disk; `backups/` holds the
  milestone images (28 Dec pair, 29 Dec clean pair).
- Upstream clones: `network-unix-v6/` (github.com/pdp11/network-unix-v6),
  `development/work/jdbruner-simh/` (jdbruner/simh branch `ncp`), and the
  arpanet-zoo tree (`run/ext/open-simh`, `run/ext/linux-ncp`, H316 IMP,
  `run/ext/tenex-zoo`).

## Hard-won facts (see [log.html](https://obsolescence.github.io/ncp-unix-v6/log.html) for the stories)

- **Kernel data must stay below 0o140000.** The u block lives at virtual
  0o140000 (`_u = 140000`, an absolute assembler symbol) and `retu()` reloads
  KISA6 per process. If `_end` crosses 0o140000 the last bss objects get
  remapped away after the first context switch. `NBUF 8 → 6` (`h/param.h`)
  puts `_end` at 0o136572. Check `_end < 0o140000` after every kernel change.
- **The RL02 driver can only read cylinders < 256** without the mask patch:
  the kernel file must live in blocks < 10240.
- **The ACC LH-DH/11 swaps the bytes of each 16-bit message word**; the simh
  device does it in `imp_swab()`.
- V6 host number = the `/dev/net/<NAME>` minor (major 0200); `/usr/net/hnames`
  carries `NAME decimal-number` lines for the daemon.
- The svrtel pty takes ~10 s to free after an abruptly ended session
  ("Sorry, no ptys"); a retry a little later works (§45).
