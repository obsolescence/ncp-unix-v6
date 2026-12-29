#!/usr/bin/env python3
from v6sim import V6
v = V6("v6ncp.dsk", logfile="rb2.log")
cmds = [
    ("chdir /usr/sys/s1", 30),
    ("cp /bin/cc /bin/cc.v6", 30),
    ("cp a.out /bin/cc", 30),
    ("chmod 555 /bin/cc", 30),
    ("chdir /usr/sys/s2", 30),
    ("cc -O -s -n sh.c", 120),
    ("ls -l a.out", 30),
    ("cp /bin/sh /bin/sh.orig", 30),
    ("rm -f /bin/sh", 30),
    ("cp a.out /bin/sh", 30),
    ("chmod 555 /bin/sh", 30),
    ('/bin/sh -c "echo yale2"', 30),
    ("chdir /usr/sys", 30),
    ("sh compile wkacc", 500),
    ("sh loadit /usr/sys wkacc", 180),
    ("ls -l wkacc/unix", 30),
    ("size wkacc/unix", 30),
]
for q, t in cmds:
    print("==", q, flush=True)
    try:
        out = v.cmd(q, timeout=t).replace("\r", "")
        if len(out) > 2500:
            out = out[:800] + "\n...\n" + out[-1500:]
        print(out)
    except Exception as e:
        print("ERR", repr(e)[:700])
        break
v.close()
