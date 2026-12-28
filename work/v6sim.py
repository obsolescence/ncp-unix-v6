#!/usr/bin/env python3
"""V6 console driver for open-simh pdp11 (pexpect)."""
import pexpect, time, sys

SIM = "/home/x/Documents/x5/arpanet2/arpanet-zoo/run/ext/open-simh/BIN/pdp11"


class V6:
    def __init__(self, img, cpu="11/45", kernel="rlunix", logfile="v6.log"):
        self.c = pexpect.spawn(SIM, encoding="latin-1", timeout=10, dimensions=(24, 80))
        self.c.logfile = open(logfile, "w")
        self.c.expect("sim> ")
        for cmd in ["set cpu " + cpu, "set rl rl0", "set rl0 rl02",
                    "att rl0 " + img, "d sr 1", "boot rl0"]:
            self.c.sendline(cmd)
        self.c.expect("!")
        self.c.sendline(kernel)
        self.c.expect("login: ")
        self.c.sendline("root")
        self.c.expect("# ")
        # NOSC tty maps CR->NL (CRMOD); send CR line endings throughout.

    def cmd(self, line, timeout=10):
        self.c.send(line + "\r")
        self.c.expect("# ", timeout=timeout)
        return self.c.before

    def close(self):
        try:
            self.c.send("sync\r")
            self.c.send("sync\r")
            self.c.expect("# ", timeout=5)
            self.c.sendcontrol("e")
            self.c.expect("sim> ", timeout=5)
            self.c.sendline("quit")
            self.c.expect(pexpect.EOF, timeout=5)
        except Exception:
            self.c.close(force=True)


if __name__ == "__main__":
    v = V6("v6rl02_40_45.dsk")
    print("BOOTED")
    for q in ["pwd", "ls /", "ls /usr", "ls /usr/sys", "ls /usr/sys/conf",
              "ls /usr/sys/dmr", "ls /usr/sys/ken", "ls /usr/source", "cat /unix", "ls /usr/mdec"]:
        try:
            out = v.cmd(q)
            print("== %s\n%s" % (q, out.replace("\r", "")))
        except Exception as e:
            print("ERR %s: %s" % (q, e))
            break
    v.close()
