import argparse
from pathlib import Path
from PIL import Image
from codec import encode, decode, MODES

def load(path):
    with Image.open(path) as im:
        if im.mode not in MODES.values() or getattr(im,'n_frames',1)!=1:
            raise ValueError('Only single-frame 8-bit L, RGB and RGBA images supported')
        return im.tobytes(), im.width, im.height, len(im.getbands())

def main():
    parser=argparse.ArgumentParser(description='SIH-inspired lossless image compression')
    parser.add_argument('command',choices=['compress','decompress','verify'])
    parser.add_argument('input',type=Path); parser.add_argument('output',type=Path)
    a=parser.parse_args()
    if a.input.resolve()==a.output.resolve(): parser.error('Input and output must differ')
    if a.command=='compress':
        raw,w,h,c=load(a.input); blob=encode(raw,w,h,c); a.output.write_bytes(blob)
        print(f'Raw pixels: {len(raw)} bytes | LIC: {len(blob)} bytes | ratio: {len(raw)/len(blob):.3f}x')
    elif a.command=='decompress':
        raw,w,h,c=decode(a.input.read_bytes()); Image.frombytes(MODES[c],(w,h),raw).save(a.output,format='PNG'); print('Decoded PNG saved')
    else:
        if load(a.input)!=load(a.output): parser.exit(1,'Pixel mismatch\n')
        print('Exact pixel match')
if __name__=='__main__': main()
