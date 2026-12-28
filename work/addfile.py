#!/usr/bin/env python3
"""Add/replace a single file in a V6 disk image.  usage: addfile.py IMG IMGPATH LOCAL"""
import sys, os
from fsedit import V6FSW

img, imgpath, local = sys.argv[1], sys.argv[2], sys.argv[3]
parts = [p for p in imgpath.split("/") if p]
fw = V6FSW(img)
parent = fw.lookup("/" + "/".join(parts[:-1]))
data = open(local, "rb").read()
mode = os.stat(local).st_mode & 0o777
fw.create_file(parent, parts[-1], data, mode=0o100000 | mode)
fw.save()
print("added", imgpath, len(data))
