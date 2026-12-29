#!/usr/bin/env python3
from v6sim import V6

v = V6("v6build.dsk", logfile="prep3.log")
cmds = [
    ("chdir /usr/sys/s2", 30),
    ("cp /bin/sh /bin/sh.orig", 30),
    ("rm /bin/sh", 30),
    ("cp a.out /bin/sh", 30),
    ("chmod 555 /bin/sh", 30),
    ('/bin/sh -c "echo yale shell test"', 30),
    ("chdir /usr/sys", 30),
    ("sh compile wkacc", 900),
]
for q, t in cmds:
    print("==", q, flush=True)
    try:
        out = v.cmd(q, timeout=t).replace("\r", "")
        print(out[:4000])
        if len(out) > 4000:
            print("...[%d chars total]" % len(out))
    except Exception as e:
        print("ERR", e)
        break
print("== done")
v.close()
