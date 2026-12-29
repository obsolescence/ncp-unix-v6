# V6 NCP acceptance tests — telnet, FTP, mail

`v6nettest.py` runs twelve end-to-end checks through the hosts' own programs:
telnet, FTP and mail, from a V6 host to another V6 host and to BBN-TENEX, and
the other way round.

## A note on the host names

Two V6 hosts are needed for the V6↔V6 checks. The zoo's single profile had
one V6 node — ILLINOIS (host 12, IMP 12 host 0) — and a spare PDP-11 host
slot, HARVARD (host 137 = IMP 9 host 2). So for the tests HARVARD is borrowed
and treated as a Unix V6 host: a second copy of the same V6 disk image sits
there. It was not one historically — the host tables of the day (RFC 597)
list IMP 9 host 2 as HARV-11, a PDP-11 user host (and IMP 12 host 0 as
ILL-CAC, an ANTS PDP-11/20). The names are just the zoo's slots for the test
bed; the two disks are the same V6 system (HARVARD's /etc/passwd also has the
FTP/FOO login the TENEX checks need).

## Prerequisites

The zoo up with ILLINOIS, HARVARD and BBN-TENEX (the IMPs on their path):

    cd ~/Documents/x5/arpanet2/arpanet-zoo
    /usr/bin/python3 ./arpa up imp4 imp12 imp6 imp31 imp5 imp9 imp49 illinois harvard linux bbn-tenex
    /usr/bin/python3 ./arpa status ILLINOIS HARVARD BBN-TENEX      # all "up"

(`linux` is not needed by these tests; it is what the zoo line above starts.)

No manual setup: the suite starts the V6 mailer on a host when the console has
not shown a `Mailer: Sleep time` banner since boot (`/usr/net/etc/mailer 5 3 1 &`
— a 5 s cycle, with logging), and it creates and removes its own test files.

## Running

    cd ~/Documents/x5/pidp11/v6ncp
    /usr/bin/python3 development/tests/v6nettest.py              # all 12, about 5 1/2 minutes
    /usr/bin/python3 development/tests/v6nettest.py --list       # names and what they check
    /usr/bin/python3 development/tests/v6nettest.py NAME...      # a few

One line PASS / FAIL per test; exit status 0 when all pass.

## The tests

| name | what it checks |
|---|---|
| `v6-v6-telnet-i-h` | ILLINOIS console: `/usr/bin/telnet HARVARD` → `login:` → root → `echo` → `^bye` → shell |
| `v6-v6-telnet-h-i` | the same HARVARD → ILLINOIS |
| `v6-v6-ftp-i-h` | ILLINOIS: `/usr/bin/ftp HARVARD` → `user ftp` / `pass foo` → `get` `/etc/passwd` (content checked) → `put` a file (checked on HARVARD) → `bye` |
| `v6-v6-ftp-h-i` | the same HARVARD → ILLINOIS |
| `v6-v6-mail-i-h` | ILLINOIS: `sndmsg root@HARVARD` → `queued` → mailer `256 Mail Delivered` → HARVARD `cat /.mail` has the subject |
| `v6-v6-mail-h-i` | the same HARVARD → ILLINOIS |
| `v6-tenex-telnet` | ILLINOIS: `/usr/bin/telnet BBN-TENEX` → EXEC banner → `LOGIN GUEST SECRET 1` → `SYSTAT` → `^bye` |
| `tenex-v6-telnet` | TENEX tty: `TELNET` → `conn 211 27` → V6 `login:` → `ROOT` → `ls` → `^Z`, `disconnect`, `quit` |
| `v6-tenex-ftp` | ILLINOIS: `/usr/bin/ftp BBN-TENEX` → `user guest`, `pass secret`, `acct 1` → `put` a file, `get` it back (content checked) → `bye` |
| `tenex-v6-ftp` | TENEX tty: `FTP` → `CONNECT 211` → `LOGIN ftp foo` → `GET PASSC.TXT` → `SEND` → file checked on HARVARD |
| `v6-tenex-mail` | ILLINOIS: `sndmsg guest@BBN-TENEX` → mailer ack → TENEX `READMAIL` shows the subject |
| `tenex-v6-mail` | TENEX: `SNDMSG root@HARVARD` → `ok` → HARVARD `cat /.mail` has the subject |

## Logs

`development/tests/logs/<YYYYmmdd-HHMMSS>/` holds `summary.txt` and one `<name>.txt` per
test (plus a `latest` symlink to the newest directory).  A transcript is the
console output as it arrived; keys sent are marked `<<< ...` and each wait
shows the pattern it matched (`[wait '...': ok]`, or `TIMEOUT`).

## How the tests drive the hosts

- V6 hosts: their console — the root shell, the same screen as
  `arpa console NODE`.  Output is read from `run/nodes/<node>/console.raw`
  (arpazoo Console), typing goes through the node's tmux window.
- BBN-TENEX: its tty line, TCP 127.0.0.1:12349 (simh DC device, line 1) — the
  persistent GUEST job at the EXEC `@` prompt.  `^C` returns to `@` from
  whatever program was running; where EXEC is needed the tests log in with
  `LOGIN GUEST SECRET 1`.

## Pitfalls (learned building it)

- Let the output settle before sending the next command.  The V6 ftp client
  prints its last lines ("231 Toodles, call again", "L bytes transfered …") up
  to a second AFTER the shell prompt, and they land inside the next command's
  output (once splitting the prompt itself: `pe#riod`).  Hence `quiet(2.0)`
  after leaving ftp.
- Match only what you consume: the runner keeps a buffer and consumes just the
  text up to the match.  An early "match and flush" ate the `login:` prompt
  when it arrived in the same chunk as `Connection open`.
- The svrtel pty takes up to ~10 s to be free after an abruptly ended session
  (ncpd's 5 s tick + netread's 4 s lbolt; log §45) — a retry may say
  "Sorry, no ptys" for that while.
- TENEX raises lower case to upper case on input: the V6 FTP password has to be
  `FTP` / `FOO` (the `/etc/passwd` entry FTP:zCBtgzBD).
- From the V6 FTP client to TENEX: `user guest` → `pass secret` → the server
  answers "331 Password OK, Account please." → `acct 1` (the V6 client passes
  unknown lines to the server as-is) → `230 Login completed.`
- TENEX User Telnet 3.5: `^Z` escapes to its `#` command prompt; then
  `disconnect` as the FIRST word (any command returns to connected mode);
  `quit` leaves the program.
- V6 srvrftp's mail reply is "256 Mail Delivered"; TENEX's is "256 Mail
  completed successfully".  In sndmsg, ^D (EOT) ends the letter.
- After TENEX's `disconnect`/`quit` the V6 side sees a normal close; the pty is
  reusable as soon as the svrtel session exits.

## What a run leaves behind

- the log directory;
- the mailer instances it started (they loop every 5 s until the next reboot);
- the mails: V6 `/.mail`, TENEX GUEST's mailbox (READMAIL);
- the TENEX tty line keeps its logged-in GUEST job (normal TENEX behaviour);
- test files are removed on the V6 hosts; a few TENEX files (PASS2.TXT,
  G<tag>.TXT …) are left.

## Result

2026-12-29: 12/12 pass, 5 min 31 s — see log.html §46 and
`development/tests/logs/20261229-171740/`.
