# Customising the V6 images

Everything lives on the V6 disk (a 19000-block RL02 filesystem). Edit it in
either of two ways:

- **on the V6** (console, as root): `echo … >> file`, `ed`, `/etc/mknod`, …
- **host-side, offline**: the tools in `development/work/` — `dumpfs.py` (read),
  `fsedit.py` / `addfile.py` (write). After host-side edits the free list is
  out of date (`fsedit` leaks blocks): run `rebuild_free.py IMG`, or boot the
  V6 and `icheck -s /dev/rl0`. And `sync` before copying a live image.

## The host table — /usr/net/hnames

A text file, one host per line: `NAME DECIMAL-NUMBER`.

    UTAH-10 4
    MIT-MULTICS 6
    SU-AI 11
    ILLINOIS 12
    …
    HARVARD 137
    …
    BBN-TENEX 241

The NCP daemon reads it at start (which hosts to send resets to), and the user
programs use it for name → number (`hnconv.c`). To add a host:

    # echo 'NEWHOST 99' >> /usr/net/hnames

(works; verified). The daemon reads the file at startup, so restart it:
kill `smalldaemon` and start `/usr/net/etc/smalldaemon &` again.

## A host's device node — /dev/net/<NAME>

Opening `/dev/net/<NAME>` is how a program opens a connection to host NAME: the
kernel's network device driver takes the **minor number** of the node as the
host number, and the major number **0200** (decimal 128) is the value `open()`
intercepts as a net device. Every host in `hnames` needs a character device of
the same name:

    # /etc/mknod /dev/net/NEWHOST c 128 99
    # ls -l /dev/net/NEWHOST
    crw-rw-rw-  1 ftp       128,  99 Jan  1  1970 /dev/net/NEWHOST

(verified on the image: major 128 decimal = 0200 octal, minor = the host
number from `hnames`).

## Accounts — /etc/passwd

V6 passwd line: `name:password:uid:gid:gcos:home:shell`. An empty shell field
means the default shell (/bin/dnsh; the prompt of a non-root login is `%`).
Current accounts: `root` (no password), `guest`/`guest` (uid 4, home
`/usr/guest`), `ftp`/`foo` (uid 0), and on HARVARD `FTP`/`FOO`.

To add one, append a line with a V6 crypt password — `guest:73Qvsr3r:4:3:Guest:/usr/guest:`
is `crypt("guest")`. V6 crypt takes one argument and returns 8 characters;
get a hash from a tiny probe compiled with the disk's own cc (no `#include`
needed):

    char *crypt();
    main(c, v) char **v; { printf("%s\n", crypt(v[1])); }

    # cc /tmp/cp.c
    # a.out guest
    73Qvsr3r

Then make the home directory and give it to the user:

    # mkdir /usr/guest
    # chown guest /usr/guest        (V6 chown: login file)
    # chmod 755 /usr/guest

## Pty — one telnet session at a time

The kernel is configured with `NPTY 2` (`/usr/sys/h/param.h`) but the disk
carries only `/dev/ptyA` and `/dev/ttyA` (char major 6 / 7, minor 0) and one
ttys line, `1A-` (`/etc/ttys`: flag, line letter, newline; `0` = ignore,
`1` = getty). To allow more simultaneous telnet sessions you would add
`ptyB…` / `ttyB…` nodes, `1B-`-style ttys lines and raise NPTY — and keep the
kernel's `_end` below 0o140000 (shave NBUF if needed). Not done — one session
is what the archive configuration gives.

## Other knobs

- **Mailer** — start it: `/usr/net/etc/mailer 5 3 1 &` (sleep 5 s, bypass 3,
  logging 1). The disk does not start it at boot.
- **The host name** — `/usr/sys/h/siteinfo.h`: `#define HOSTNAME "ILLINOIS"` /
  `#define NETNUMBER 12`. Used when building `sndmsg`, `snd`, `mailer`
  (`LOCIMP = NETNUMBER & 077`). On the images: ILLINOIS / HARVARD.
- **Telnet servers** — `svrtel` socket 23 (new telnet), `srvrtelnet` socket
  1 (old telnet). FTP: `ftpsvr` (listens on socket 3, execs `srvrftp`).
- **The kernel file name** — the boot loader prompt `!` takes a name from the
  disk root: `rlnew` = the NCP kernel, `rlunix` = the squoze base kernel.
