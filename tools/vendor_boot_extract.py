import struct,sys,subprocess,gzip,os
src=sys.argv[1]; out=sys.argv[2] if len(sys.argv)>2 else "."
d=open(src,'rb').read()
assert d[:8]==b'VNDRBOOT', "not a vendor_boot image"
ver,page=struct.unpack_from('<II',d,8); rsz=struct.unpack_from('<I',d,24)[0]
hsz,dtbsz=struct.unpack_from('<II',d,2096)
up=lambda x:(x+page-1)//page*page
base=up(hsz); frags=[]
if ver>=4:
    tsz,num,esz=struct.unpack_from('<III',d,2112)
    t=base+up(rsz)+up(dtbsz)
    for i in range(num):
        s,o,ty=struct.unpack_from('<III',d,t+i*esz); nm=d[t+i*esz+12:t+i*esz+44].split(b'\0')[0].decode()
        frags.append((nm or f"frag{i}",d[base+o:base+o+s]))
else: frags=[("ramdisk",d[base:base+rsz])]
print("vendor_boot v%d page %d, %d ramdisk(s)"%(ver,page,len(frags)))
def dec(b):
    if b[:2]==b'\x1f\x8b': return gzip.decompress(b)
    if b[:4] in (b'\x02\x21\x4c\x18',b'\x04\x22\x4d\x18'):
        return subprocess.run(["lz4","-dc"],input=b,capture_output=True).stdout
    if b[:6]==b'070701': return b
    raise SystemExit("unknown compression %s"%b[:4].hex())
os.makedirs(out,exist_ok=True); found=0
for nm,b in frags:
    c=dec(b); p=0
    while p+110<=len(c) and c[p:p+6]==b'070701':
        f=lambda i:int(c[p+6+8*i:p+14+8*i],16)
        fsz,nsz=f(6),f(11); n=c[p+110:p+110+nsz-1].decode(); q=(p+110+nsz+3)&~3
        data=c[q:q+fsz]; p=(q+fsz+3)&~3
        if n=="TRAILER!!!": break
        b2=os.path.basename(n)
        if b2.endswith(".ko") and "80211" in b2 or b2 in("modules.load","modules.dep") :
            dst=os.path.join(out,(nm+"-" if b2.startswith("modules.") else "")+b2)
            open(dst,"wb").write(data); found+=1; print("saved",n,"->",dst,len(data))
print("done,",found,"files")
