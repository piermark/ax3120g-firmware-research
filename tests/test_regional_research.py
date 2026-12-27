#!/usr/bin/env python3
"""Offline regression; uses the user's original multi-region archive."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import regional_research as r

def main(path):
    a,b=[r.image(path,x) for x in (r.EU,r.US)]
    before=[r.sha(a),r.sha(b)]
    eu,us=[r.reconstruct(x,r.scan(x)[0])[0] for x in (a,b)]
    assert r.sha(r.patch_app(eu,r.EU))==r.EXPECTED["RC1"][1]
    print("PASS: original EU ELF + linked custom module reproduces archived RC1 ELF")
    port=r.patch_app(us,r.US)
    assert r.sha(port)=="7f7153cd197f9c449eb3eaddf5172ff77152520d274d1b97beadc4bfb54dd524"
    print("PASS: US hooks and linked module match laboratory result")
    c,report=r.build_experimental_system(b,port)
    assert report["validated_index_pointers"]==38554 and report["nodes"]==38989
    assert report["changed_pebs"]==[71,74,75,445]
    assert r.reconstruct(c,r.scan(c)[0])[0]==port
    print("PASS: US image reconstructed, all traced index references resolve, extracted ELF matches")
    d,other=r.build_experimental_system(b,port)
    assert c==d and report==other
    print("PASS: repeat build deterministic with local zlib")
    bad=bytearray(us);bad[0]^=1
    try:r.patch_app(bad,r.US)
    except ValueError:print("PASS: unknown ELF refused")
    else:raise AssertionError("Invalid ELF accepted")
    assert [r.sha(a),r.sha(b)]==before
    print("PASS: both originals unchanged")

if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("Usage: test_regional_research.py ORIGINAL_MULTI_REGION.zip")
    main(sys.argv[1])
