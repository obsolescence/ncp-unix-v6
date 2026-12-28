#!/usr/bin/env python3
from v6sim import V6
v = V6("v6build.dsk", logfile="prep5.log")
for q,t in [("chdir /usr/sys",30),("sh compile wkacc",900)]:
    print("==",q,flush=True)
    try:
        out=v.cmd(q,timeout=t).replace("\r","")
        print(out[:6000]); print("...[%d chars]"%len(out) if len(out)>6000 else "")
    except Exception as e:
        print("ERR", repr(e)[:1000]); break
v.close()
