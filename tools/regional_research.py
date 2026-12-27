#!/usr/bin/env python3
"""Read-only TA034 app analysis and experimental US/CA/MX/UK ELF port.
Uses the archived custom linked ARM module. No vendor binaries bundled.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile
import zlib

PEB = 131072
DATA = 4096
EU = "Update_file(For_other_region)"
US = "Update_file(For US, Canada, Mexico, and the UK)"
EXPECTED = {
    EU: ("86fb1cab6405ea955fdd94fba66a1b259520205a84f9ef44fdd39fe16b49c675", "71e27e8a22808861448b1a2289d9e4dc470f4372740364ce9ca685fcaaee2a07"),
    US: ("fb9f653931eefefa692697e96bc41164801c0d532706840b2ae48d58aeb5fe43", "89ce516a2f7ce16a852eb0d82236c09f48ec08fecea753f447254ec514cd7a7b"),
    "RC1": ("f59077389f4dfe0468745a69a63f8341a9486134b79879e1d334d44979d05665", "a2bb68a19d6e4fff814967baa8e8e16959ce9d9d4c25a2fce5a2a16d30ef0ac4"),
}
INODE = 0x9b5
def sha(b): return hashlib.sha256(b).hexdigest()
def u32(b, p): return struct.unpack_from("<I", b, p)[0]
def crc(b): return zlib.crc32(b) ^ 0xffffffff
def align(n): return (n+7)&~7

def image(archive, region):
    with zipfile.ZipFile(archive) as z:
        matches = [n for n in z.namelist() if n.endswith("/"+region+"/system.ubi")]
        if len(matches) != 1: raise ValueError("Missing/ambiguous region: "+region)
        info = z.getinfo(matches[0])
        if info.file_size != PEB*452: raise ValueError("Unexpected UBI geometry")
        return z.read(info)

def scan(b):
    if len(b) != PEB*452: raise ValueError("Unsupported UBI geometry")
    nodes=[]; mapping={}
    for p in range(0,len(b),PEB):
        hdr=b[p:p+64]
        if hdr[:4]!=b"UBI#" or crc(hdr[:60])!=int.from_bytes(hdr[60:64],"big"):
            raise ValueError("Bad EC header")
        vid,data=struct.unpack_from(">II",hdr,16)
        if data!=DATA or vid!=2048: raise ValueError("Unexpected header offsets")
        v=b[p+vid:p+vid+64]
        if v[:4]!=b"UBI!" or crc(v[:60])!=int.from_bytes(v[60:64],"big"): raise ValueError("Bad VID header")
        vol,lnum=struct.unpack_from(">II",v,8)
        if vol!=0: continue
        if lnum in mapping: raise ValueError("Duplicate LEB")
        mapping[lnum]=p
        for i in range(p+data,p+PEB-24,8):
            if b[i:i+4]!=b"\x31\x18\x10\x06":continue
            n=u32(b,i+16)
            if n<24 or i+n>p+PEB or crc(b[i+8:i+n])!=u32(b,i+4):continue
            nodes.append((i,n,b[i+20],lnum))
    return nodes,mapping
def reconstruct(b, nodes):
    blocks={}; ino=None; dents=[]
    for i,n,t,l in nodes:
        if t==2 and b[i+56:i+n].rstrip(b"\0")==b"appmainprog":
            dents.append(struct.unpack_from("<Q",b,i+40)[0])
        if t not in (0,1) or u32(b,i+24)!=INODE:continue
        if t==0:
            if ino is not None:raise ValueError("Multiple inode nodes")
            ino=(i,n,struct.unpack_from("<Q",b,i+48)[0])
        else:
            k=u32(b,i+28)&0x1fffffff
            sz,typ=struct.unpack_from("<IH",b,i+40)
            data=b[i+48:i+n]
            if typ==2:data=zlib.decompress(data,-15)
            elif typ!=0:raise ValueError("Unsupported compression")
            if len(data)!=sz or k in blocks:raise ValueError("Invalid/duplicate data block")
            blocks[k]=(i,n,l,data)
    if dents!=[INODE] or ino is None:raise ValueError("Unexpected app inode/dentry")
    app=b"".join(blocks[k][3] for k in range(len(blocks)))
    if len(app)!=ino[2] or app[:4]!=b"\x7fELF":raise ValueError("Invalid reconstructed ELF")
    return app,blocks,ino
def audit(b):
    nodes,_=scan(b);app,blocks,ino=reconstruct(b,nodes)
    return {"image_sha256":sha(b),"app_sha256":sha(app),"app_size":len(app),"validated_nodes":len(nodes),"app_blocks":len(blocks),
            "instructions":{hex(a):app[a-0x10000:a-0x10000+4].hex() for a in (0xf7ef4,0xf7ef8,0xf7efc,0xf7f00,0xf9874,0xf98b0,0xf98ec,0xf9928,0xfa7ec,0xfa7f0)}}
def branch(src,dst,link):
    d=dst-src-8
    if d%4 or not -(1<<25)<=d<(1<<25):raise ValueError("Branch out of range")
    return struct.pack("<I",(0xeb000000 if link else 0xea000000)|((d//4)&0xffffff))
def patch_app(original, region):
    if region not in (EU,US) or sha(original)!=EXPECTED[region][1]:
        raise ValueError("Unrecognized ELF")
    for start,end,expected in [
        (0x23ffc,0x24940,"d2a182cd5b2b6bc997642aec1a3048eff368eaae274d2d2881ee464563afdd5f"),
        (0xf9800,0xf9a10,"ccf1f99132021cb67a64696a2b0c19db16a13cbbe4a401653508c638f5bd40b3")]:
        if sha(original[start-0x10000:end-0x10000])!=expected:
            raise ValueError("PLT/menu code mismatch")
    module_info=json.loads(Path(__file__).with_name("rc1-module.json").read_text())
    module=bytes.fromhex(module_info["module_hex"])
    if len(module)!=832 or sha(module)!="2ce17712530dd421abbd6861d36437ee95461655c8c446a9d7af76694a291eaa":
        raise ValueError("Linked module mismatch")
    result=bytearray(original)
    # Program header index 6 (PT_NOTE) becomes the custom read/execute PT_LOAD.
    if struct.unpack_from("<8I",result,0xf4)!=(4,0x170,0x10170,0x10170,0x44,0x44,4,4):
        raise ValueError("Unexpected ELF note header")
    struct.pack_into("<8I",result,0xf4,1,len(original),0x17f5d4,0x17f5d4,len(module),len(module),5,0x10000)
    result.extend(module)
    startup,reset=(0xf7efc,0xfa7ec) if region==EU else (0xf7f00,0xfa7f0)
    hooks={startup:(0x17f5d4,True,"58301be5"),reset:(0x17f7f8,True,"3c304be2"),
           0xf9874:(0x17f6b4,False,"560000ea"),0xf98b0:(0x17f6b4,False,"490000ea"),
           0xf98ec:(0x17f6b4,False,"3c0000ea"),0xf9928:(0x17f6b4,False,"2f0000ea")}
    for a,(dst,link,old) in hooks.items():
        i=a-0x10000
        if result[i:i+4].hex()!=old:raise ValueError("Hook mismatch")
        result[i:i+4]=branch(a,dst,link)
    if region==EU and sha(result)!=EXPECTED["RC1"][1]:raise ValueError("EU reconstruction mismatch")
    if region==US and sha(result)!="7f7153cd197f9c449eb3eaddf5172ff77152520d274d1b97beadc4bfb54dd524":
        raise ValueError("US laboratory ELF reconstruction mismatch")
    return bytes(result)

def compress_options(raw, old_node, original_raw):
    """Map aligned node sizes to one checked encoding of the exact data."""
    options={}
    if raw==original_raw:
        options[align(len(old_node))]=old_node
    for level in range(1,10):
        for mem in range(5,10):
            for strategy in (zlib.Z_DEFAULT_STRATEGY,zlib.Z_FILTERED,zlib.Z_FIXED):
                c=zlib.compressobj(level,zlib.DEFLATED,-15,mem,strategy)
                payload=c.compress(raw)+c.flush()
                if zlib.decompress(payload,-15)!=raw:raise ValueError("Compression mismatch")
                n=48+len(payload);a=align(n)
                if a in options:continue
                header=bytearray(old_node[:48])
                struct.pack_into("<I",header,16,n)
                struct.pack_into("<IHH",header,40,len(raw),2,0)
                node=header+payload
                struct.pack_into("<I",node,4,crc(node[8:]))
                options[a]=bytes(node)
    return options

def choose_exact(options, capacity):
    # Dynamic programming: require exact group capacity, never leave holes
    # or move any unrelated node. Keep smaller partial sums only in bounds.
    states={0:[]}
    for ix,opts in enumerate(options):
        remaining_min=sum(min(o) for o in options[ix+1:])
        remaining_max=sum(max(o) for o in options[ix+1:])
        new={}
        for total,nodes in states.items():
            for size,node in sorted(opts.items()):
                n=total+size
                if n+remaining_min<=capacity<=n+remaining_max and n not in new:
                    new[n]=nodes+[node]
        states=new
        if not states:raise ValueError("No exact-size UBIFS layout; refusing to repack")
    if capacity not in states:raise ValueError("No exact-size UBIFS layout")
    return states[capacity]

def check_index(b,nodes,mapping):
    positions={(l,i-mapping[l]-DATA,n):(i,t) for i,n,t,l in nodes}
    count=0
    for i,n,t,l in nodes:
        if t!=9:continue
        children,level=struct.unpack_from("<HH",b,i+24)
        if 28+20*children!=n:raise ValueError("Unknown index format")
        for j in range(children):
            offset=i+28+20*j
            ref=struct.unpack_from("<III",b,offset)
            if ref not in positions:raise ValueError("Unresolved index pointer")
            child,kind=positions[ref]
            if level==0 and (kind==9 or b[offset+12:offset+20]!=b[child+24:child+32]):
                raise ValueError("Leaf key mismatch")
            if level>0 and (kind!=9 or struct.unpack_from("<H",b,child+26)[0]!=level-1):
                raise ValueError("Index level mismatch")
            count+=1
    return count

def leaf_refs(b,nodes):
    refs={}
    for i,n,t,l in nodes:
        if t!=9:continue
        count,level=struct.unpack_from("<HH",b,i+24)
        if 28+20*count!=n:raise ValueError("Unknown index format")
        if level!=0:continue
        for j in range(count):
            offset=i+28+20*j
            key=struct.unpack_from("<III",b,offset)
            if key in refs:raise ValueError("Duplicate leaf reference")
            refs[key]=(i,n,offset)
    return refs

def build_experimental_system(us,port):
    if sha(us)!=EXPECTED[US][0]:raise ValueError("Only the exact US/CA/MX/UK baseline is supported")
    nodes,mapping=scan(us);old,blocks,ino=reconstruct(us,nodes)
    original_index_count=check_index(us,nodes,mapping)
    if sha(old)!=EXPECTED[US][1] or len(port)!=len(old)+832:raise ValueError("Unexpected app")
    new=bytearray(us);refs=leaf_refs(us,nodes);changed_index=set();relocations=[]
    groups=((0,),(231,232,233,234,235),tuple(range(295,320)))
    covered={k for group in groups for k in group}
    for k,(_,_,_,raw) in blocks.items():
        if k not in covered and raw!=port[k*4096:(k+1)*4096]:raise ValueError("Unexpected changed block")
    for group in groups:
        first=blocks[group[0]][0];last,len_last,lnum,_=blocks[group[-1]]
        end=last+align(len_last);capacity=end-first
        if any(blocks[k][2]!=lnum for k in group):raise ValueError("Group crosses LEB")
        for prev,nxt in zip(group,group[1:]):
            if blocks[prev][0]+align(blocks[prev][1])!=blocks[nxt][0]:raise ValueError("Non-contiguous group")
        options=[compress_options(port[k*4096:(k+1)*4096],us[blocks[k][0]:blocks[k][0]+blocks[k][1]],blocks[k][3]) for k in group]
        selected=choose_exact(options,capacity)
        pos=first
        for k,node in zip(group,selected):
            oldpos,oldlen,_,_=blocks[k]
            oldref=(lnum,oldpos-mapping[lnum]-DATA,oldlen)
            if oldref not in refs:raise ValueError("Missing leaf index reference")
            newref=(lnum,pos-mapping[lnum]-DATA,len(node))
            if newref!=oldref:
                idx,n,entry=refs[oldref]
                struct.pack_into("<III",new,entry,*newref)
                changed_index.add((idx,n))
            new[pos:pos+len(node)]=node
            new[pos+len(node):pos+align(len(node))]=b"\xff"*(align(len(node))-len(node))
            relocations.append((k,oldref,newref))
            pos+=align(len(node))
        if pos!=end:raise ValueError("Group changed capacity")
    i,n,_=ino
    struct.pack_into("<Q",new,i+48,len(port))
    struct.pack_into("<I",new,i+4,crc(new[i+8:i+n]))
    for i,n in changed_index:struct.pack_into("<I",new,i+4,crc(new[i+8:i+n]))
    new=bytes(new);newnodes,newmap=scan(new)
    if newmap!=mapping or len(newnodes)!=len(nodes):raise ValueError("UBIFS node count/mapping mismatch")
    restored,after,newino=reconstruct(new,newnodes)
    index_count=check_index(new,newnodes,newmap)
    if index_count!=original_index_count:raise ValueError("Index pointer count mismatch")
    if restored!=port:raise ValueError("Reconstructed ELF differs")
    newrefs=leaf_refs(new,newnodes)
    # All original leaf references outside edited blocks must remain unchanged.
    oldkeys={r[1] for r in relocations};newkeys={r[2] for r in relocations}
    if set(newrefs)!=(set(refs)-oldkeys)|newkeys:raise ValueError("Unexpected index reference changes")
    for k,_,r in relocations:
        i,n,l,_=after[k]
        if r!=(l,i-newmap[l]-DATA,n) or r not in newrefs:raise ValueError("Index/data mismatch")
    # Compare all non-target nodes byte-for-byte, except changed leaf index nodes and inode.
    excluded={blocks[k][0] for k in covered}|{ino[0]}|{i for i,n in changed_index}
    after_by_pos={i:(n,t,l) for i,n,t,l in newnodes}
    for i,n,t,l in nodes:
        if i in excluded:continue
        if after_by_pos.get(i)!=(n,t,l) or us[i:i+n]!=new[i:i+n]:
            raise ValueError("Unrelated UBIFS node changed")
    return new,{"image_sha256":sha(new),"app_sha256":sha(port),"nodes":len(newnodes),
                "leaf_references":len(newrefs),"validated_index_pointers":index_count,"relocated_or_reencoded_blocks":len(relocations),
                "changed_index_nodes":len(changed_index),
                "changed_pebs":[i//PEB for i in range(0,len(us),PEB) if us[i:i+PEB]!=new[i:i+PEB]]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--experimental-elf",type=Path,help="Write a laboratory US ELF ONLY; not installable")
    p.add_argument("--experimental-system",type=Path,help="Write a laboratory US system.ubi only; NOT validated for hardware installation")
    args=p.parse_args()
    found={}
    with zipfile.ZipFile(args.archive) as archive:
        names=archive.namelist()
    for region in (EU,US):
        if not any(n.endswith("/"+region+"/system.ubi") for n in names):continue
        data=image(args.archive,region);out=audit(data)
        if (out["image_sha256"],out["app_sha256"])!=EXPECTED[region]:
            raise ValueError("Unsupported regional build")
        print(region,json.dumps(out,indent=2))
        found[region]=data
    if not found:raise ValueError("No known region")
    if args.experimental_elf or args.experimental_system:
        if US not in found:raise ValueError("The experimental US image is required")
        for output in (args.experimental_elf,args.experimental_system):
            if output is not None and (output.exists() or output.is_symlink()):raise FileExistsError(output)
        if args.experimental_elf and args.experimental_system and args.experimental_elf.resolve()==args.experimental_system.resolve():
            raise ValueError("Output paths must differ")
        us=found[US]
        port=patch_app(reconstruct(us,scan(us)[0])[0],US)
        if args.experimental_system:
            candidate,report=build_experimental_system(us,port)
        if args.experimental_elf:
            with args.experimental_elf.open("xb") as f:f.write(port)
            print("EXPERIMENTAL ELF ONLY; not a verified USB firmware:",sha(port))
        if args.experimental_system:
            with args.experimental_system.open("xb") as f:f.write(candidate)
            print("EXPERIMENTAL SYSTEM IMAGE; DO NOT FLASH:",json.dumps(report,indent=2))
if __name__=="__main__":
    try:main()
    except (ValueError, OSError, KeyError, zipfile.BadZipFile, zlib.error) as exc:
        raise SystemExit("Refused: "+str(exc))
