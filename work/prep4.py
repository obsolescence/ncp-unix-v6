#!/usr/bin/env python3
from v6sim import V6

v = V6("v6build.dsk", logfile="prep4.log")
cmds = [
    ("ls -l /bin/sh /bin/sh.orig /usr/sys/s2/a.out", 30),
    ("rm -f /bin/sh", 30),
    ("cp /usr/sys/s2/a.out /bin/sh", 30),
    ("chmod 555 /bin/sh", 30),
    ('/bin/sh -c "echo yale shell test"', 30),
    ("chdir /usr/sys", 30),
    ("sh compile wkacc", 900),
]
for q, t in cmds:
    print("==", q, flush=True)
    try:
        out = v.cmd(q, timeout=t).replace("\r", "")
        print(out[:5000])
        if len(out) > 5000:
            print("...[%d chars total]" % len(out))
    except Exception as e:
        print("ERR", repr(e)[:2000])
        break
print("== done")
v.close()
