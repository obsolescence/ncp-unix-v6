#!/usr/bin/env python3
from v6sim import V6

v = V6("v6build.dsk", logfile="prep2.log")
cmds = [
    "chdir /usr/sys/s1",
    "cp /bin/cc /bin/cc.v6",
    "cp a.out /bin/cc",
    "chmod 555 /bin/cc",
    "ls -l /bin/cc",
    "chdir /usr/sys/s2",
    "cc -O -s -n sh.c",
    "ls -l a.out",
    "size a.out",
]
for q in cmds:
    print("==", q)
    try:
        print(v.cmd(q, timeout=120).replace("\r", "")[:2500])
    except Exception as e:
        print("ERR", e)
        break
print("== sync and stop")
v.close()
