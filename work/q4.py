#!/usr/bin/env python3
from v6sim import V6

v = V6("v6nosc.dsk", logfile="v6d1.log")
for q in ["ls /usr/sys", "ls /usr/sys/ncpk", "ls /usr/sys/conf",
          "/etc/mknod /dev/rl0 b 8 0", "/bin/icheck /dev/rl0", "/bin/dcheck /dev/rl0",
          "cat /usr/sys/doc/getting.set.up | head"]:
    print("==", q)
    try:
        print(v.cmd(q, timeout=30).replace("\r", "")[:2000])
    except Exception as e:
        print("ERR", e); break
v.close()
