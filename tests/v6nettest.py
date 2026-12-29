#!/usr/bin/env python3
"""v6nettest - the V6 NCP acceptance tests: telnet, FTP, mail.

Twelve checks, driven through the hosts' own programs:

  v6-v6-telnet-i-h   ILLINOIS -> HARVARD  /usr/bin/telnet: login, echo, ^bye
  v6-v6-telnet-h-i   HARVARD -> ILLINOIS  the same the other way
  v6-v6-ftp-i-h      ILLINOIS -> HARVARD  /usr/bin/ftp: get /etc/passwd, put a file
  v6-v6-ftp-h-i      HARVARD -> ILLINOIS  the same the other way
  v6-v6-mail-i-h     ILLINOIS -> HARVARD  sndmsg root@HARVARD, mailer, /.mail
  v6-v6-mail-h-i     HARVARD -> ILLINOIS  the same the other way
  v6-tenex-telnet    ILLINOIS -> BBN-TENEX  /usr/bin/telnet BBN-TENEX: LOGIN, SYSTAT, ^bye
  tenex-v6-telnet    BBN-TENEX -> HARVARD   TENEX User Telnet 3.5: conn 211 27, ROOT, ls
  v6-tenex-ftp       ILLINOIS -> BBN-TENEX  /usr/bin/ftp: guest/secret/1, get, put
  tenex-v6-ftp       BBN-TENEX -> HARVARD   TENEX User FTP 1.22: GET, SEND
  v6-tenex-mail      ILLINOIS -> BBN-TENEX  sndmsg guest@BBN-TENEX; READMAIL sees it
  tenex-v6-mail      BBN-TENEX -> HARVARD   TENEX SNDMSG root@HARVARD; /.mail has it

Usage:
  python3 tests/v6nettest.py                 all tests
  python3 tests/v6nettest.py --list          the names
  python3 tests/v6nettest.py NAME...         some tests

Logs: tests/logs/<YYYYmmdd-HHMMSS>/<name>.txt and summary.txt (and a
`latest` symlink).  Needs the zoo up: ILLINOIS, HARVARD, BBN-TENEX (see
arpanet-zoo: arpa up imp4 imp12 imp6 imp31 imp5 imp9 imp49 illinois
harvard linux bbn-tenex).  The V6 hosts are driven on their consoles
(root's shell); BBN-TENEX on its tty line (TCP 12349).
"""
import os
import re
import select
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ZOO = os.environ.get('ARPANET_ZOO') or os.path.normpath(
    os.path.join(HERE, '..', '..', '..', 'arpanet2', 'arpanet-zoo'))
sys.path.insert(0, os.path.join(ZOO, 'lib'))
import arpazoo as A                                        # noqa: E402

NET = A.Net()
TENEX_TTY = 12349          # BBN-TENEX DC terminal lines (line 1 on first connect)
TAG = time.strftime('%H%M%S')


class Fail(Exception):
    """A check did not meet its expected text."""


def need(cond, what):
    if not cond:
        raise Fail(what)


# --------------------------------------------------------------------------
# A V6 node's console, with the transcript going to the test's log file.

class Con:
    def __init__(self, name, f):
        self.name = name
        self.f = f
        self.c = A.Console(NET, NET.find(name))
        self.off = os.path.getsize(self.c.raw)   # bytes in console.raw read so far
        self.buf = ''                            # text waiting to be matched
        f.write('\n===== console %s =====\n' % name)

    def _more(self):
        try:
            sz = os.path.getsize(self.c.raw)
        except OSError:
            return
        if sz > self.off:
            self.buf += A.readtext(self.c.raw, self.off)
            self.off = sz

    def send(self, s, delay=0.03):
        self.f.write('\n<<< ' + s.replace('\r', '\\r').replace('\n', '\\n')
                     .replace('\x04', '^D').replace('\x1a', '^Z') + '\n')
        self.c.send(s, delay)

    def wait(self, pat, timeout=30):
        """Wait for PAT in the console output.  Only the text up to the match
        is consumed: what came after stays in the buffer for the next wait."""
        rx = re.compile(pat)
        end = time.time() + timeout
        while True:
            self._more()
            m = rx.search(self.buf)
            if m:
                self.f.write(self.buf[:m.end()].replace('\r', ''))
                self.f.write('\n[wait %r: ok]\n' % pat)
                self.buf = self.buf[m.end():]
                return True
            if time.time() > end:
                self.f.write(self.buf.replace('\r', ''))
                self.buf = ''
                self.f.write('\n[wait %r: TIMEOUT]\n' % pat)
                return False
            time.sleep(0.2)

    def quiet(self, quiet=1.0, timeout=30):
        """Wait until the console has been silent for QUIET seconds (the rest
        of a listing, a late reply).  The text stays in the buffer."""
        end = time.time() + timeout
        last = time.time()
        n = len(self.buf)
        while time.time() < end:
            self._more()
            if len(self.buf) != n:
                n = len(self.buf)
                last = time.time()
            elif time.time() - last >= quiet:
                return True
            time.sleep(0.1)
        return False

    def sync(self, timeout=15):
        """Bring the console to the root shell prompt, whatever it is in
        (a dangling telnet or ftp client, a login prompt ...)."""
        for _ in range(3):
            self.send('\r')
            if self.wait(r'\n# ', min(timeout, 4)):
                return True
            self.send('^bye\r', 0.05)          # leave a V6 telnet client
            if self.wait(r'\n# ', 4):
                return True
            self.send('bye\r')                 # leave a V6 ftp client
            if self.wait(r'\n# ', 4):
                return True
            self.send('\x03')                  # a login prompt / getty
        return False


# --------------------------------------------------------------------------
# BBN-TENEX on its tty line (TCP): the simulator's DC device, line 1.

class Tty:
    def __init__(self, f, port=None):
        self.f = f
        self.s = socket.create_connection(('127.0.0.1', port or TENEX_TTY), timeout=15)
        self.s.setblocking(False)
        self.buf = ''

    def close(self):
        try:
            self.s.close()
        except OSError:
            pass

    def _pump(self, t):
        end = time.time() + t
        while time.time() < end:
            r, _, _ = select.select([self.s], [], [], max(0, end - time.time()))
            if r:
                try:
                    b = self.s.recv(65536)
                except (BlockingIOError, InterruptedError):
                    continue
                if not b:
                    return
                self.buf += b.decode('latin-1')

    def send(self, s):
        self.f.write('\n<<< ' + repr(s) + '\n')
        if isinstance(s, str):
            s = s.encode('latin-1')
        self.s.sendall(s)
        time.sleep(0.2)

    def wait(self, pat, timeout=20, flags=re.I):
        rx = re.compile(pat, flags)
        end = time.time() + timeout
        while True:
            m = rx.search(self.buf)
            if m:
                self.f.write(self.buf[:m.end()].replace('\r', ''))
                self.buf = self.buf[m.end():]
                self.f.write('\n[wait %r: ok]\n' % pat)
                return True
            if time.time() > end:
                self.f.write(self.buf.replace('\r', ''))
                self.buf = ''
                self.f.write('\n[wait %r: TIMEOUT]\n' % pat)
                return False
            self._pump(0.3)

    def goto_exec(self):
        """Bring the line to its EXEC '@' prompt (^C out of whatever it is in)."""
        for _ in range(4):
            self.send('\x03')
            if self.wait(r'@', 8):
                return True
            self.send('\x1a')            # TELNET escape, if stuck connected
        return False


# --------------------------------------------------------------------------

def mailbox_has(con, tag):
    """cat /.mail on a V6 host; does it hold a Subject with TAG?"""
    con.send('cat /.mail\r')
    return con.wait(re.escape(tag), 30)


def ensure_mailer(d):
    """The mailer is not started by the cage: start it (5 s cycle, logging)
    unless a Mailer banner is already in this boot's console."""
    txt = A.readtext(d.c.raw)
    if 'Mailer: Sleep time' in txt:
        d.f.write('[mailer already running on %s]\n' % d.name)
        return
    d.send('/usr/net/etc/mailer 5 3 1 &\r')
    need(d.wait(r'Mailer: Sleep time', 20), 'mailer did not start on %s' % d.name)


# --------------------------------------------------------------------------
# the tests

def t_telnet_v6v6(src, dst):
    def run(f):
        d = Con(src, f)
        need(d.sync(), 'no shell prompt on %s' % src)
        d.send('/usr/bin/telnet %s\r' % dst)
        need(d.wait(r'Connection open', 30), 'no "Connection open"')
        d.quiet()
        need(d.wait(r'login: ', 60), 'no login: prompt')
        d.send('root\r')
        need(d.wait(r'\n# ', 30), 'no shell prompt after login')
        d.send('echo V6TNET-%s\r' % TAG)
        need(d.wait(r'\nV6TNET-%s\r' % TAG, 30), 'echo command gave no output')
        d.quiet()
        need(d.wait(r'\n# ', 20), 'no prompt after the echo')
        d.send('^bye\r', 0.05)
        need(d.wait(r'\n# ', 20), 'no prompt after ^bye')
        d.quiet()
        d.send('echo BACK-%s\r' % TAG)
        need(d.wait(r'\nBACK-%s\r' % TAG, 20), 'shell not usable after ^bye')
        d.quiet()
    return run


def t_ftp_v6v6(src, dst):
    def run(f):
        lo = 'gf%s.txt' % TAG          # local file the get writes
        up = 'up%s.txt' % TAG          # local file the put sends
        dn = 'up%s.2' % TAG            # its name at the destination
        d = Con(src, f)
        need(d.sync(), 'no shell prompt on %s' % src)

        d.send('/usr/bin/ftp %s\r' % dst)
        need(d.wait(r'300 ', 30), 'no 300 greeting')
        d.quiet()
        d.send('user ftp\r')
        need(d.wait(r'330', 30), 'no 330')
        d.quiet()
        d.send('pass foo\r')
        need(d.wait(r'230', 30), 'no 230')
        d.quiet()
        d.send('get\r')
        need(d.wait(r'Local File Name:', 20), 'no Local File Name:')
        d.send(lo + '\r')
        need(d.wait(r'Foreign File Name:', 20), 'no Foreign File Name:')
        d.send('/etc/passwd\r')
        need(d.wait(r'252', 60), 'no 252 (get did not complete)')
        d.quiet()
        d.send('bye\r')
        need(d.wait(r'\n# ', 30), 'no prompt after bye')
        d.quiet(2.0)   # ftp's child prints its last lines after the prompt

        d.send('cat %s\r' % lo)
        need(d.wait(r'root::0:3', 30), '%s does not look like /etc/passwd' % lo)
        d.quiet()
        need(d.wait(r'\n# ', 20), 'no prompt after cat')

        d.send('echo V6FTP-%s > %s\r' % (TAG, up))
        need(d.wait(r'\n# ', 20), 'no prompt after echo >')
        d.quiet()

        d.send('/usr/bin/ftp %s\r' % dst)
        need(d.wait(r'300 ', 30), 'no 300 greeting (2)')
        d.quiet()
        d.send('user ftp\r')
        need(d.wait(r'330', 30), 'no 330 (2)')
        d.quiet()
        d.send('pass foo\r')
        need(d.wait(r'230', 30), 'no 230 (2)')
        d.quiet()
        d.send('put\r')
        need(d.wait(r'Local File Name:', 20), 'no Local File Name: (2)')
        d.send(up + '\r')
        need(d.wait(r'Foreign File Name:', 20), 'no Foreign File Name: (2)')
        d.send(dn + '\r')
        need(d.wait(r'252', 60), 'no 252 (put did not complete)')
        d.quiet()
        d.send('bye\r')
        need(d.wait(r'\n# ', 30), 'no prompt after bye (2)')
        d.quiet(2.0)

        e = Con(dst, f)
        need(e.sync(), 'no shell prompt on %s' % dst)
        e.send('cat %s\r' % dn)
        need(e.wait(re.escape('V6FTP-%s' % TAG), 30), 'put file not found on %s' % dst)
        e.quiet()
        need(e.wait(r'\n# ', 20), 'no prompt after cat (dst)')
        e.send('rm %s\r' % dn)
        need(e.wait(r'\n# ', 20), 'no prompt after rm')
        e.quiet()
        d.send('rm %s %s\r' % (lo, up))
        need(d.wait(r'\n# ', 20), 'no prompt after rm (src)')
        d.quiet()
    return run


def t_mail_v6v6(src, dst):
    def run(f):
        d = Con(src, f)
        need(d.sync(), 'no shell prompt on %s' % src)
        ensure_mailer(d)
        d.send('/bin/sndmsg\r')
        need(d.wait(r'To: ', 20), 'no To: prompt')
        d.send('root@%s\r' % dst)
        need(d.wait(r'cc: ', 20), 'no cc: prompt')
        d.send('\r')
        need(d.wait(r'Subject: ', 20), 'no Subject: prompt')
        d.send('V6 MAIL %s\r' % TAG)
        need(d.wait(r'Type letter:', 20), 'no Type letter: prompt')
        d.send('test %s from %s\r' % (TAG, src))
        d.send('\x04')
        need(d.wait(r'queued', 20), 'not queued')
        d.quiet()
        need(d.wait(r'256 Mail (completed successfully|Delivered)', 120),
             'no delivery ack from mailer')
        d.quiet()
        e = Con(dst, f)
        need(e.sync(), 'no shell prompt on %s' % dst)
        need(mailbox_has(e, 'V6 MAIL %s' % TAG), 'mail not in %s /.mail' % dst)
        e.quiet()
    return run


def t_v6_tenex_telnet(f):
    d = Con('ILLINOIS', f)
    need(d.sync(), 'no shell prompt on ILLINOIS')
    d.send('/usr/bin/telnet BBN-TENEX\r')
    need(d.wait(r'Connection open', 30), 'no "Connection open"')
    need(d.wait(r'EXEC 1\.54', 30), 'no TENEX EXEC banner')
    d.quiet()
    d.send('LOGIN GUEST SECRET 1\r')
    need(d.wait(r'JOB \d+ ON TTY', 30), 'TENEX login failed')
    need(d.wait(r'\n@', 15), 'no TENEX @ prompt after LOGIN')
    d.quiet()
    d.send('SYSTAT\r')
    need(d.wait(r'TENEX UP', 30), 'SYSTAT gave no answer')
    need(d.wait(r'\n@', 15), 'no TENEX @ prompt after SYSTAT')
    d.quiet()
    d.send('^bye\r', 0.05)
    need(d.wait(r'\n# ', 20), 'no V6 prompt after ^bye')
    d.quiet()
    d.send('echo BACK-%s\r' % TAG)
    need(d.wait(r'\nBACK-%s\r' % TAG, 20), 'shell not usable after ^bye')
    d.quiet()


def t_tenex_v6_telnet(f):
    t = Tty(f)
    try:
        need(t.goto_exec(), 'no TENEX @ prompt')
        t.send('TELNET\r')
        need(t.wait(r'User Telnet', 20), 'no User Telnet banner')
        t.send('conn 211 27\r')
        need(t.wait(r'login:', 60), 'no V6 login: prompt')
        t.send('ROOT\r')
        need(t.wait(r'\n#', 30), 'no V6 shell prompt')
        t.send('ls\r')
        need(t.wait(r'RLUNIX', 30), 'ls gave no V6 disk listing')
        need(t.wait(r'\n#', 20), 'no prompt after ls')
        t.send('\x1a')                     # escape to the TELNET command level
        need(t.wait(r'\n#', 10), 'no TELNET command prompt')
        t.send('disconnect\r')
        time.sleep(1.5)
        t.send('quit\r')
        need(t.wait(r'@', 20), 'no EXEC prompt after QUIT')
    finally:
        t.close()


def t_v6_tenex_ftp(f):
    d = Con('ILLINOIS', f)
    need(d.sync(), 'no shell prompt on ILLINOIS')
    d.send('echo V6FTP-%s > pu%s.txt\r' % (TAG, TAG))
    need(d.wait(r'\n# ', 20), 'no prompt after echo >')
    d.quiet()
    d.send('/usr/bin/ftp BBN-TENEX\r')
    need(d.wait(r'300 BBN-TENEX FTP Server', 30), 'no TENEX FTP greeting')
    d.quiet()
    d.send('user guest\r')
    need(d.wait(r'330', 30), 'no 330')
    d.quiet()
    d.send('pass secret\r')
    need(d.wait(r'331', 30), 'no 331')
    d.quiet()
    d.send('acct 1\r')
    need(d.wait(r'230', 30), 'no 230 after acct')
    d.quiet()
    d.send('get\r')
    need(d.wait(r'Local File Name:', 20), 'no Local File Name:')
    d.send('gt%s.txt\r' % TAG)
    need(d.wait(r'Foreign File Name:', 20), 'no Foreign File Name:')
    d.send('PASS2.TXT\r')
    need(d.wait(r'252', 60), 'no 252 (get from TENEX)')
    d.quiet()
    d.send('put\r')
    need(d.wait(r'Local File Name:', 20), 'no Local File Name: (put)')
    d.send('pu%s.txt\r' % TAG)
    need(d.wait(r'Foreign File Name:', 20), 'no Foreign File Name: (put)')
    d.send('TENPT%s.TXT\r' % TAG)
    need(d.wait(r'252', 60), 'no 252 (put to TENEX)')
    d.quiet()
    d.send('get\r')
    need(d.wait(r'Local File Name:', 20), 'no Local File Name: (get back)')
    d.send('gb%s.txt\r' % TAG)
    need(d.wait(r'Foreign File Name:', 20), 'no Foreign File Name: (get back)')
    d.send('TENPT%s.TXT\r' % TAG)
    need(d.wait(r'252', 60), 'no 252 (get back)')
    d.quiet()
    d.send('bye\r')
    need(d.wait(r'\n# ', 30), 'no prompt after bye')
    d.quiet(2.0)
    d.send('cat gt%s.txt\r' % TAG)
    need(d.wait(r'root::0:3', 30), 'PASS2.TXT did not look like the passwd copy')
    d.quiet()
    need(d.wait(r'\n# ', 20), 'no prompt after cat')
    d.send('cat gb%s.txt\r' % TAG)
    need(d.wait(r'V6FTP-%s' % TAG, 30), 'the put got back wrong')
    d.quiet()
    need(d.wait(r'\n# ', 20), 'no prompt after cat (2)')
    d.send('rm gt%s.txt gb%s.txt pu%s.txt\r' % (TAG, TAG, TAG))
    need(d.wait(r'\n# ', 20), 'no prompt after rm')
    d.quiet()


def t_tenex_v6_ftp(f):
    h = Con('HARVARD', f)
    need(h.sync(), 'no shell prompt on HARVARD')
    h.send('cat /etc/passwd > PASSC.TXT\r')
    need(h.wait(r'\n# ', 20), 'no prompt after cat > PASSC.TXT')
    h.quiet()
    t = Tty(f)
    try:
        need(t.goto_exec(), 'no TENEX @ prompt')
        t.send('FTP\r')
        need(t.wait(r'FTP User process', 20), 'no TENEX FTP banner')
        t.send('CONNECT 211\r')
        need(t.wait(r'Connection opened', 30), 'no Connection opened')
        t.send('LOGIN ftp foo\r')
        need(t.wait(r'User Logged in', 30), 'no User Logged in after LOGIN')
        t.send('GET PASSC.TXT\r')
        need(t.wait(r'to local-file', 20), 'no to local-file prompt')
        t.send('G%s.TXT\r' % TAG)
        need(t.wait(r'New (file|version)', 20), 'no New file prompt')
        t.send('\r')
        need(t.wait(r'Transfer completed', 60), 'GET did not complete')
        need(t.wait(r'\*', 20), 'no FTP prompt after GET')
        t.send('SEND G%s.TXT\r' % TAG)
        need(t.wait(r'Confirm', 20), 'no Confirm prompt')
        t.send('\r')
        need(t.wait(r'to remote-file', 20), 'no to remote-file prompt')
        t.send('U%s.TXT\r' % TAG)
        need(t.wait(r'Transfer completed', 60), 'SEND did not complete')
        need(t.wait(r'\*', 20), 'no FTP prompt after SEND')
        t.send('BYE\r')
        t.send('QUIT\r')
        need(t.wait(r'@', 20), 'no EXEC prompt after QUIT')
    finally:
        t.close()
    h.send('cat U%s.TXT\r' % TAG)
    need(h.wait(r'root::0:3', 30), 'the file SEND did not arrive on HARVARD')
    h.quiet()
    need(h.wait(r'\n# ', 20), 'no prompt after cat U')
    h.send('rm U%s.TXT\r' % TAG)
    need(h.wait(r'\n# ', 20), 'no prompt after rm')


def t_v6_tenex_mail(f):
    d = Con('ILLINOIS', f)
    need(d.sync(), 'no shell prompt on ILLINOIS')
    ensure_mailer(d)
    d.send('/bin/sndmsg\r')
    need(d.wait(r'To: ', 20), 'no To: prompt')
    d.send('guest@BBN-TENEX\r')
    need(d.wait(r'cc: ', 20), 'no cc: prompt')
    d.send('\r')
    need(d.wait(r'Subject: ', 20), 'no Subject: prompt')
    d.send('V6 MAIL %s\r' % TAG)
    need(d.wait(r'Type letter:', 20), 'no Type letter: prompt')
    d.send('from illinois %s\r' % TAG)
    d.send('\x04')
    need(d.wait(r'queued', 20), 'not queued')
    d.quiet()
    need(d.wait(r'256 Mail (completed successfully|Delivered)', 120),
         'no delivery ack from mailer')
    d.quiet()
    t = Tty(f)
    try:
        need(t.goto_exec(), 'no TENEX @ prompt')
        t.send('READMAIL\r')
        need(t.wait(r'TYPE \? FOR HELP', 20), 'no READMAIL banner')
        t.send('\r')
        need(t.wait(re.escape('V6 MAIL %s' % TAG), 30), 'READMAIL does not show the mail')
    finally:
        t.close()


def t_tenex_v6_mail(f):
    t = Tty(f)
    try:
        need(t.goto_exec(), 'no TENEX @ prompt')
        t.send('SNDMSG\r')
        need(t.wait(r'To \(', 20), 'no To prompt')
        t.send('root@HARVARD\r')
        need(t.wait(r'cc \(', 20), 'no cc prompt')
        t.send('\r')
        need(t.wait(r'Subject:', 20), 'no Subject prompt')
        t.send('TENEX MAIL %s\r' % TAG)
        need(t.wait(r'Message \(', 20), 'no Message prompt')
        t.send('from tenex %s\r' % TAG)
        t.send('\x1a')                     # ^Z ends the message
        need(t.wait(r'carriage-return', 20), 'no Q,S,? prompt')
        t.send('\r')
        need(t.wait(r'ok', 30), 'TENEX SNDMSG did not answer ok')
    finally:
        t.close()
    h = Con('HARVARD', f)
    need(h.sync(), 'no shell prompt on HARVARD')
    need(mailbox_has(h, 'TENEX MAIL %s' % TAG), 'mail not in HARVARD /.mail')
    h.quiet()


# --------------------------------------------------------------------------

TESTS = [
    ('v6-v6-telnet-i-h', lambda f: t_telnet_v6v6('ILLINOIS', 'HARVARD')(f),
     'telnet ILLINOIS -> HARVARD'),
    ('v6-v6-telnet-h-i', lambda f: t_telnet_v6v6('HARVARD', 'ILLINOIS')(f),
     'telnet HARVARD -> ILLINOIS'),
    ('v6-v6-ftp-i-h', lambda f: t_ftp_v6v6('ILLINOIS', 'HARVARD')(f),
     'FTP ILLINOIS -> HARVARD: get /etc/passwd, put a file'),
    ('v6-v6-ftp-h-i', lambda f: t_ftp_v6v6('HARVARD', 'ILLINOIS')(f),
     'FTP HARVARD -> ILLINOIS: get /etc/passwd, put a file'),
    ('v6-v6-mail-i-h', lambda f: t_mail_v6v6('ILLINOIS', 'HARVARD')(f),
     'mail ILLINOIS -> HARVARD'),
    ('v6-v6-mail-h-i', lambda f: t_mail_v6v6('HARVARD', 'ILLINOIS')(f),
     'mail HARVARD -> ILLINOIS'),
    ('v6-tenex-telnet', t_v6_tenex_telnet, 'telnet ILLINOIS -> BBN-TENEX'),
    ('tenex-v6-telnet', t_tenex_v6_telnet, 'telnet BBN-TENEX -> HARVARD (User Telnet 3.5)'),
    ('v6-tenex-ftp', t_v6_tenex_ftp, 'FTP ILLINOIS -> BBN-TENEX'),
    ('tenex-v6-ftp', t_tenex_v6_ftp, 'FTP BBN-TENEX -> HARVARD (User FTP 1.22)'),
    ('v6-tenex-mail', t_v6_tenex_mail, 'mail ILLINOIS -> BBN-TENEX'),
    ('tenex-v6-mail', t_tenex_v6_mail, 'mail BBN-TENEX -> HARVARD'),
]


def main(argv):
    names = [n for n, _, _ in TESTS]
    if '--list' in argv:
        for n, _, d in TESTS:
            print('%-18s %s' % (n, d))
        return 0
    want = [a for a in argv if not a.startswith('-')]
    todo = [(n, fn, d) for n, fn, d in TESTS if not want or n in want]
    if want:
        bad = [w for w in want if w not in names]
        if bad:
            print('unknown test(s): %s' % ', '.join(bad))
            return 2

    stamp = time.strftime('%Y%m%d-%H%M%S')
    out = os.path.join(HERE, 'logs', stamp)
    os.makedirs(out, exist_ok=True)
    summary = open(os.path.join(out, 'summary.txt'), 'w')
    summary.write('v6nettest %s  (tag %s)\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), TAG))
    summary.write('zoo %s\n\n' % ZOO)
    print('logs: %s' % out)

    failed = 0
    for name, fn, desc in todo:
        path = os.path.join(out, name + '.txt')
        t0 = time.time()
        with open(path, 'w') as f:
            f.write('=== %s : %s\n=== %s\n' % (name, desc, time.strftime('%Y-%m-%d %H:%M:%S')))
            try:
                fn(f)
                res = 'PASS'
            except Fail as e:
                res = 'FAIL  %s' % e
            except Exception as e:                       # noqa: BLE001
                res = 'ERROR %s: %s' % (type(e).__name__, e)
            f.write('\n=== RESULT: %s\n' % res)
            f.flush()
        secs = time.time() - t0
        line = '%-4s %-18s %-58s %5.1f s' % (
            'PASS' if res == 'PASS' else 'FAIL', name, desc, secs)
        print(line)
        summary.write(line + ('   (%s)' % res if res != 'PASS' else '') + '\n')
        summary.flush()
        if res != 'PASS':
            failed += 1

    summary.close()
    link = os.path.join(HERE, 'logs', 'latest')
    try:
        if os.path.islink(link) or os.path.exists(link):
            os.remove(link)
        os.symlink(stamp, link)
    except OSError:
        pass
    print('%d/%d passed' % (len(todo) - failed, len(todo)))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
