#!/usr/bin/env python3
from v6sim import V6

v = V6("v6rl02_40_45.dsk", logfile="v6b.log")
for q in ["ls /bin", "ls /usr/bin", "ls /usr/lib", "ls /etc",
          "ls /usr/sys/conf", "cat /usr/sys/conf/myconf",
          "ls -l /usr/sys/lib1 /usr/sys/lib2 /usr/sys/conf/cc",
          "ls -l /usr/sys/ken/sys4.c /usr/sys/ken/main.c",
          "ls /dev"]:
    print("==", q)
    try:
        print(v.cmd(q).replace("\r", ""))
    except Exception as e:
        print("ERR", e)
        break
v.close()
