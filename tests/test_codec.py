import random, unittest
from codec import encode,decode,HEADER,pack_tags,unpack_tags
class CodecTests(unittest.TestCase):
    def test_roundtrips(self):
        rng=random.Random(42)
        for c in (1,3,4):
            for w,h in ((1,1),(1,300),(300,1),(23,47)):
                for raw in (bytes(w*h*c),rng.randbytes(w*h*c),bytes((i%w)%256 for i in range(w*h) for _ in range(c))):
                    self.assertEqual(decode(encode(raw,w,h,c)),(raw,w,h,c))
    def test_vertical(self):
        row=bytes(range(100)); blob=encode(row*100,100,100,1)
        self.assertLess(len(blob),2000); self.assertEqual(decode(blob)[0],row*100)
    def test_corruption(self):
        blob=encode(bytes(1000),100,10,1)
        with self.assertRaises(ValueError): decode(blob[:-1])
        with self.assertRaises(ValueError): decode(blob[:-1]+bytes([blob[-1]^1]))
    def test_huffman(self):
        for tags in ([2]*99,list(range(7))*10,[0]*100+[1]*30+[2]*3):
            self.assertEqual(unpack_tags(pack_tags(tags),len(tags)),tags)
    def test_raw_fallback(self):
        raw=random.Random(1).randbytes(3000); blob=encode(raw,100,10,3)
        self.assertEqual(HEADER.unpack_from(blob)[4],1); self.assertEqual(decode(blob)[0],raw)
if __name__=='__main__': unittest.main()
