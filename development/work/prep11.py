#!/usr/bin/env python3
from v6sim import V6
v = V6("v6build.dsk", logfile="prep11.log")
for q,t in [("chdir /usr/sys",30),("sh compile wkacc",60),("echo END",30)]:
    print("==",q,flush=True)
    try:
        print(v.cmd(q,timeout=t).replace("\r","")[:2000])
    except Exception as e:
        print("ERR", repr(e)[:800]); break
v.close()
