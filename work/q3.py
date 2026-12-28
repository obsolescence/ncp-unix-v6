#!/usr/bin/env python3
from v6sim import V6

v = V6("test1.out.dsk", logfile="v6t1.log")
for q in ["cat /hello", "/etc/mknod /dev/rl0 b 8 0", "/etc/mknod /dev/rrl0 c 10 0",
          "/bin/icheck /dev/rl0", "/bin/dcheck /dev/rl0"]:
    print("==", q)
    try:
        print(v.cmd(q, timeout=30).replace("\r", ""))
    except Exception as e:
        print("ERR", e)
        break
v.close()
