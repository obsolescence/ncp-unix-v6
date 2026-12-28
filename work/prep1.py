#!/usr/bin/env python3
from v6sim import V6

v = V6("v6build.dsk", logfile="prep1.log")
cmds = [
    "ls /lib",
    "chdir /usr/sys/s1",
    "cc cc.c",
    "ls -l a.out",
    "size a.out",
]
for q in cmds:
    print("==", q)
    try:
        print(v.cmd(q, timeout=60).replace("\r", "")[:2500])
    except Exception as e:
        print("ERR", e)
        break
v.close()
