#!/usr/bin/env python3
"""Boot squoze v6 RL02 image with switches; interact."""
import pexpect, sys, time

SIM = "/home/x/Documents/x5/arpanet2/arpanet-zoo/run/ext/open-simh/BIN/pdp11"
IMG = "v6rl02_40_45.dsk"

c = pexpect.spawn(SIM, encoding="latin-1", timeout=10, dimensions=(24, 80))
log = open("boot3.log", "w")
c.logfile = log

c.expect("sim> ")
for cmd in [
    "set cpu 11/45",
    "set rl rl0",
    "set rl0 rl02",
    f"att rl0 {IMG}",
    "d sr 1",
    "boot rl0",
]:
    c.sendline(cmd)
    time.sleep(0.2)

# watch for output for a while
end = time.time() + 20
try:
    while time.time() < end:
        i = c.expect([pexpect.TIMEOUT, "login: ", "\n"], timeout=1)
        if i == 1:
            print("LOGIN PROMPT")
            break
except Exception as e:
    print("exc", e)

# send CR and look
c.send("\r")
time.sleep(2)
try:
    c.expect(pexpect.TIMEOUT, timeout=1)
except Exception:
    pass
print("---- before ctrl-e ----")
print(c.before[-2000:])

c.sendcontrol("e")
try:
    c.expect("sim> ", timeout=5)
    print("GOT SIM PROMPT after Ctrl-E")
except Exception as e:
    print("no prompt:", e)
c.sendline("quit")
try:
    c.expect(pexpect.EOF, timeout=3)
except Exception:
    c.close(force=True)
log.close()
