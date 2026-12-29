#!/usr/bin/env python3
from v6sim import V6
v = V6("v6build.dsk", logfile="prep8.log")
for q,t in [("chdir /usr/sys",30),("sh compile wkacc",900),("sh loadit /usr/sys wkacc",180),
            ("ls -l wkacc/unix",30),("size wkacc/unix",30)]:
    print("==",q,flush=True)
    try:
        out=v.cmd(q,timeout=t).replace("\r","")
        if len(out)>4000: out=out[:1000]+"\n...\n"+out[-3000:]
        print(out)
    except Exception as e:
        print("ERR", repr(e)[:800]); break
v.close()
