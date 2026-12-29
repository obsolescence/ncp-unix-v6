# simh/ — the simulator patches

    pdp11-ii.patch      the zoo's II IMP interface device (PDP11/pdp11_ii.c) — apply first
    pdp11-imp.patch     the ACC LH-DH/11 IMP device (PDP11/pdp11_imp.c), the
                        64-interrupt port, imp_swab, the multi-datagram fix
    h316-zoo.patch      the arpanet-zoo's H316 IMP simulator state (the IMP side)
    pdp11_imp.c         the ACC device source as built (same as in pdp11-imp.patch)
    LICENSE.open-simh.txt   Open SIMH's MIT licence

## Build pdp11-imp

    git clone https://github.com/open-simh/simh simh
    cd simh
    git checkout 87eb7d5e96f9ce0ee6ac183e20160e5c486b0712
    git apply ../pdp11-ii.patch
    git apply ../pdp11-imp.patch
    make pdp11 TESTS=0
    # -> BIN/pdp11 — that is pdp11-imp

Tried from a clean checkout of that commit (29 Dec 2026): both patches apply
(whitespace warnings only), the build succeeds, and the device test passes:

    ./BIN/pdp11 ../development/work/pdp11_imp_test.ini     # 8 PASSED

`h316-zoo.patch` applies to the same tree on top of the two (`git apply
../h316-zoo.patch`) and gives the H316 IMP simulator with the zoo's fixes —
the other end of the UDP link. (The zoo keeps this as a series of single
patches, `patches/h316-*.patch`; that series does not apply to a clean
87eb7d5e — this one combined diff does.)

## What the patches are

- **pdp11-ii.patch** — the zoo's `PDP11/pdp11_ii.c`, the ISI/ANTS IMP
  interface device (the zoo's other host emulations use it).
- **pdp11-imp.patch** — the ACC LH-DH/11 IMP interface: John D. Bruner's
  `pdp11_imp.c` with our fixes, plus the port of the "64 interrupts per BR
  level" change (`int_req` → `t_int_reqs`) and the `imp_swab()` byte swap
  (the ACC LH-DH/11 swaps the bytes of every 16-bit message word); it also
  carries the multi-datagram fragment fix (an H316 host message can arrive in
  several UDP datagrams — only the last has FINAL — and imp_udp_receive() must
  take every one of them).
- **h316-zoo.patch** — the arpanet-zoo's changes to open-simh's H316 (Bob
  Supnik's IMP simulator): the UDP host link, the once-a-second repeat of the
  ready line, the status and idle fixes, the NCC devices.

## Provenance

- **Open SIMH** — https://github.com/open-simh/simh — commit `87eb7d5e`
  (`87eb7d5e96f9ce0ee6ac183e20160e5c486b0712`, 2026-07-15, "S3: Fix zoned
  decimal negative number representation"). MIT licence:
  `LICENSE.open-simh.txt`. Gives the PDP-11 simulator (`PDP11/`) and the H316
  IMP simulator (`H316/`).
- **pdp11_imp.c** — John D. Bruner's ACC LH-DH/11 IMP device for PDP-11:
  github.com/jdbruner/simh branch `ncp`, commit `8df4f68c` (the files from
  that branch are in `development/leads/`). Our fixes: the IMP-ready poll, the
  byte swap, the fragment fix.
- **The patches** — from our arpanet-zoo work tree (github.com/aap/arpanet-zoo,
  our branch `v6`, local — not pushed).
- **Notes**: `development/work/open-simh-imp-port.patch` is our first port of
  the same device onto a clean 87eb7d5e in one patch (with makefile edits) —
  not the recipe above.
