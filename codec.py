"""SIH-inspired lossless pixel codec, custom LIC1 format."""
import heapq
import struct
import zlib
from collections import Counter
from itertools import count

HEADER = struct.Struct('>4sIIBBIIIII')
MODES = {1:'L', 3:'RGB', 4:'RGBA'}
MAX_PIXELS = 25_000_000
# Tags: literal, left, above, cache, small left delta, small above delta, run

def tree(freq):
    seq = count()
    q = [(n,next(seq),i) for i,n in enumerate(freq) if n]
    heapq.heapify(q)
    while len(q)>1:
        a,_,x=heapq.heappop(q); b,_,y=heapq.heappop(q)
        heapq.heappush(q,(a+b,next(seq),(x,y)))
    return q[0][2] if q else None

def pack_tags(tags):
    c=Counter(tags); freq=[c[i] for i in range(7)]; codes={}
    def walk(node,code=0,n=0):
        if isinstance(node,int): codes[node]=(code,n or 1)
        else: walk(node[0],code<<1,n+1); walk(node[1],(code<<1)|1,n+1)
    walk(tree(freq)); out=bytearray(); acc=bits=0
    for t in tags:
        code,n=codes[t]; acc=(acc<<n)|code; bits+=n
        while bits>=8:
            bits-=8; out.append((acc>>bits)&255); acc &= (1<<bits)-1
    if bits: out.append(acc<<(8-bits))
    return struct.pack('>7I',*freq)+out

def unpack_tags(blob,n):
    if len(blob)<28: raise ValueError('Missing Huffman table')
    freq=struct.unpack('>7I',blob[:28]); root=tree(freq)
    if sum(freq)!=n or root is None: raise ValueError('Invalid tag frequencies')
    result=[]; node=root
    for byte in blob[28:]:
        for shift in range(7,-1,-1):
            bit=(byte>>shift)&1
            if isinstance(root,int):
                if bit: raise ValueError('Invalid single-symbol code')
                node=root
            else: node=node[bit]
            if isinstance(node,int):
                result.append(node); node=root
                if len(result)==n:
                    if Counter(result)!=Counter({i:f for i,f in enumerate(freq) if f}): raise ValueError('Tag count mismatch')
                    return result
    raise ValueError('Truncated tag stream')

def slot(p): return sum((i*2+3)*v for i,v in enumerate(p))%64

def encode(raw,w,h,c):
    if c not in MODES or not 0<w*h<=MAX_PIXELS or w<=0 or h<=0 or len(raw)!=w*h*c: raise ValueError('Invalid image dimensions or mode')
    pixels=[raw[i:i+c] for i in range(0,len(raw),c)]
    tags=[]; data=bytearray(); cache=[None]*64; i=0
    while i<len(pixels):
        p=pixels[i]; left=pixels[i-1] if i%w else None; up=pixels[i-w] if i>=w else None
        if left==p:
            run=1
            while run<255 and i+run<len(pixels) and (i+run)%w and pixels[i+run]==p: run+=1
            if run>=2: tags.append(6); data.append(run); i+=run; cache[slot(p)]=p; continue
            tags.append(1)
        elif up==p: tags.append(2)
        elif cache[slot(p)]==p: tags.append(3); data.append(slot(p))
        else:
            for tag,base in ((4,left),(5,up)):
                if base is None: continue
                d=[a-b for a,b in zip(p,base)]
                if all(-2<=v<=1 for v in d):
                    tags.append(tag); data.append(sum((v+2)<<(2*j) for j,v in enumerate(d))); break
            else: tags.append(0); data.extend(p)
        cache[slot(p)]=p; i+=1
    t=pack_tags(tags); payload=t+data; flag=0
    if len(payload)>=len(raw): payload=raw; flag=1; t=b''; tags=[]; data=raw
    return HEADER.pack(b'LIC1',w,h,c,flag,len(tags),len(t),len(data),zlib.crc32(raw),zlib.crc32(payload))+payload

def decode(blob):
    if len(blob)<HEADER.size: raise ValueError('Truncated header')
    magic,w,h,c,flag,n,tl,dl,crc,packed_crc=HEADER.unpack_from(blob)
    payload=blob[HEADER.size:]; total=w*h
    if magic!=b'LIC1' or c not in MODES or not 0<total<=MAX_PIXELS or flag not in (0,1) or len(payload)!=tl+dl or zlib.crc32(payload)!=packed_crc: raise ValueError('Invalid or corrupted LIC1 file')
    if flag:
        if n or tl or dl!=total*c: raise ValueError('Invalid raw payload')
        raw=payload
    else:
        if not 0<n<=total: raise ValueError('Invalid tag count')
        tags=unpack_tags(payload[:tl],n); data=payload[tl:]; pos=0; pixels=[]; cache=[None]*64
        def take(k):
            nonlocal pos
            if pos+k>len(data): raise ValueError('Truncated pixel data')
            x=data[pos:pos+k]; pos+=k; return x
        for tag in tags:
            i=len(pixels)
            if i>=total: raise ValueError('Too many pixels')
            left=pixels[-1] if i%w else None; up=pixels[i-w] if i>=w else None; run=1
            if tag==0: p=take(c)
            elif tag in (1,2): p=left if tag==1 else up
            elif tag==3:
                ix=take(1)[0]
                if ix>=64: raise ValueError('Invalid cache index')
                p=cache[ix]
            elif tag in (4,5):
                base=left if tag==4 else up; v=take(1)[0]
                if base is None: raise ValueError('Invalid predictor')
                vals=[a+((v>>(2*j))&3)-2 for j,a in enumerate(base)]
                if any(not 0<=a<=255 for a in vals): raise ValueError('Invalid delta')
                p=bytes(vals)
            else:
                p=left; run=take(1)[0]
                if run<2 or run>w-i%w: raise ValueError('Invalid run')
            if p is None or i+run>total: raise ValueError('Invalid pixel reference')
            pixels.extend([p]*run); cache[slot(p)]=p
        if len(pixels)!=total or pos!=len(data): raise ValueError('Pixel count mismatch')
        raw=b''.join(pixels)
    if zlib.crc32(raw)!=crc: raise ValueError('Pixel checksum mismatch')
    return raw,w,h,c
