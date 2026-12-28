#!/usr/bin/env python3
from v6sim import V6
v = V6("v6build.dsk", logfile="prep6.log")
for q,t in [("ls -l /usr/sys/wkacc",30),
            ("chdir /usr/sys",30),
            ("sh loadit wkacc",120),
            ("ls -l wkacc/unix",30),
            ("size wkacc/unix",30)]:
    print("==",q,flush=True)
    try:
        out=v.cmd(q,timeout=t).replace("\r","")
        print(out[:4000])
    except Exception as e:
        print("ERR", repr(e)[:800]); break
v.close()
