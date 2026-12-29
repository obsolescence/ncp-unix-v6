#!/usr/bin/env python3
from v6sim import V6
v = V6("v6build.dsk", logfile="chk1.log")
for q,t in [("/etc/mknod /dev/rl0 b 8 0",30),("/bin/icheck /dev/rl0",60),("ls /tmp",30)]:
    print("==",q,flush=True)
    try: print(v.cmd(q,timeout=t).replace("\r","")[:2000])
    except Exception as e: print("ERR",repr(e)[:500]); break
v.close()
