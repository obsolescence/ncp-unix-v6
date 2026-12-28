#!/usr/bin/env python3
from v6sim import V6
v = V6("v6build.dsk", logfile="prep9.log")
for q,t in [("chdir /usr/sys",30),
            ("ls -l compile loadit",30),
            ("ls -l conf/isconf conf/mkconf",30),
            ("conf/isconf wkacc/configuration rl",30),
            ("if -r conf/isconf echo YESFILE",30),
            ("echo afterif",30),
            ("time sh compile wkacc",120),
            ("ls -l wkacc",30)]:
    print("==",q,flush=True)
    try:
        out=v.cmd(q,timeout=t).replace("\r","")
        print(out[:2000])
    except Exception as e:
        print("ERR", repr(e)[:600])
        # try to recover: send Ctrl-C? just close
        break
v.close()
