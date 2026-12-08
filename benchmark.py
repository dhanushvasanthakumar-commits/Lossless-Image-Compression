import argparse, io, time
from PIL import Image
from main import load
from codec import encode, decode, MODES

def main():
    p=argparse.ArgumentParser(); p.add_argument('images',nargs='+'); args=p.parse_args()
    for path in args.images:
        raw,w,h,c=load(path); im=Image.frombytes(MODES[c],(w,h),raw)
        print(path, 'raw bytes:',len(raw))
        start=time.perf_counter(); blob=encode(raw,w,h,c); enc=time.perf_counter()-start
        start=time.perf_counter(); restored=decode(blob); dec=time.perf_counter()-start
        assert restored==(raw,w,h,c)
        print(f'LIC1: {len(blob)} bytes, encode {enc:.4f}s, decode {dec:.4f}s')
        for fmt in ['PNG','QOI']:
            if fmt=='QOI' and c==1: continue
            buf=io.BytesIO(); start=time.perf_counter()
            try: im.save(buf,format=fmt)
            except (KeyError, OSError): print(fmt,'unavailable'); continue
            enc=time.perf_counter()-start; start=time.perf_counter()
            with Image.open(io.BytesIO(buf.getvalue())) as restored: exact=restored.mode==im.mode and restored.tobytes()==raw
            dec=time.perf_counter()-start
            print(f'{fmt}: {len(buf.getvalue())} bytes, encode {enc:.4f}s, decode {dec:.4f}s, exact={exact}')
if __name__=='__main__': main()
