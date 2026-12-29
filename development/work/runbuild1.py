#!/usr/bin/env python3
from v6sim import V6
v = V6("v6ncp.dsk", logfile="rb1.log")
cmds = [
    ("ls -l /dev/rl0", 30),
    ("/bin/icheck /dev/rl0", 60),
    ("chdir /usr/sys/s1", 30),
    ("cc cc.c", 120),
    ("ls -l a.out", 30),
]
for q,t in cmds:
    print("==",q,flush=True)
    try: print(v.cmd(q,timeout=t).replace("\r","")[:1500])
    except Exception as e: print("ERR",repr(e)[:600]); break
v.close()
