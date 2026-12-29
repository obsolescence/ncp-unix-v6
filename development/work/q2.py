#!/usr/bin/env python3
from v6sim import V6

v = V6("v6rl02_40_45.dsk", logfile="v6c.log")
qs = ["ls -l /usr/lib/c0 /usr/lib/c1 /usr/lib/c2 /usr/lib/cpp /usr/lib/cc",
      "ls -l /bin/cc /bin/tp /bin/tar",
      "od -c /bin/cc",
      "cat /etc/rc",
      "cat /etc/ttys",
      "ls /usr/sys/ken | wc",
      "cat /usr/sys/param.h",
      "ls -l /usr/sys/ken/sysent.c"]
for q in qs:
    print("==", q)
    try:
        print(v.cmd(q).replace("\r", "")[:3000])
    except Exception as e:
        print("ERR", e); break
v.close()
