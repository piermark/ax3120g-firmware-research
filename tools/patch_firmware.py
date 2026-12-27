#!/usr/bin/env python3
"""Regional front end: RC1 tested on one Italian unit (other-region) or experimental US system only."""
import argparse
import json
from pathlib import Path
import zipfile
import regional_research as r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--region",choices=("other","us"))
    p.add_argument("--output",type=Path,help="New output file; without this option only identify")
    p.add_argument("--experimental",action="store_true",help="Allow US laboratory system image, NOT for flashing")
    args=p.parse_args()
    print("Hardware testing covered only European TA034 RC1 (For_other_region) on one Italian AX3120G (1000) MTK-F.")
    print("US/Canada/Mexico/UK received offline checks only. Never installed on hardware. Do not flash.")
    available={}
    with zipfile.ZipFile(args.archive) as z:
        for label,region in (("other",r.EU),("us",r.US)):
            if not any(n.endswith("/"+region+"/system.ubi") for n in z.namelist()):continue
            data=r.image(args.archive,region)
            digest=r.sha(data)
            if digest!=r.EXPECTED[region][0]:
                print(label+": UNSUPPORTED image "+digest)
                continue
            available[label]=data
            print(label+": exact known TA034 original ("+("RC1 tested on one Italian unit" if label=="other" else "experimental filesystem only")+")")
    if not args.output:return
    if args.output.exists() or args.output.is_symlink():raise FileExistsError(args.output)
    selected=args.region
    if selected is None:
        if len(available)!=1:raise ValueError("Select --region other or --region us explicitly")
        selected=next(iter(available))
    if selected not in available:raise ValueError("Unsupported or absent regional original")
    if selected=="other":
        if args.output.suffix.lower()!=".zip":raise ValueError("Choose .zip for the RC1 output")
        from build_rc1 import build
        build(args.archive,args.output)
    else:
        if not args.experimental:raise ValueError("US port is experimental; do not flash. Explicit --experimental is required")
        if args.output.suffix.lower()!=".ubi":raise ValueError("Experimental output must be .ubi, not a flashable ZIP")
        us=available["us"]
        port=r.patch_app(r.reconstruct(us,r.scan(us)[0])[0],r.US)
        image,report=r.build_experimental_system(us,port)
        with args.output.open("xb") as dest:dest.write(image)
        print(json.dumps(report,indent=2))
        print("EXPERIMENTAL LABORATORY IMAGE ONLY; NOT VALIDATED FOR FLASHING")

if __name__=="__main__":
    try:main()
    except (ValueError,OSError,ImportError,KeyError,zipfile.BadZipFile) as exc:raise SystemExit("Refused: "+str(exc))
