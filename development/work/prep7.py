#!/usr/bin/env python3
from v6sim import V6
v = V6("v6build.dsk", logfile="prep7.log")
for q,t in [("chdir /usr/sys",30),("sh loadit /usr/sys wkacc",180),
            ("ls -l wkacc/unix",30),("size wkacc/unix",30)]:
    print("==",q,flush=True)
    try:
        out=v.cmd(q,timeout=t).replace("\r","")
        print(out[:4000])
    except Exception as e:
        print("ERR", repr(e)[:800]); break
v.close()
