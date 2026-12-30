from pathlib import Path
s=Path('value_only.py').read_text()
i=s.index('def seal')
s=s[:i]+'''def keypack(k):
 z=raw(k).astype(int);e=(z>>7)&255
 r=e.max()-e
 exc=np.flatnonzero(r>15)
 if len(exc)>20:return raw(k).tobytes()
 b=struct.pack('<BB',int(e.max()),len(exc))
 for i in exc:b+=struct.pack('<HB',int(i),int(r.flat[i]>>4))
 # 8 sign+fraction bits per coordinate plus packed 4-bit exponent offsets
 return b.ljust(64,b'\\0')+((z>>8&128)|(z&127)).astype('u1').tobytes()+((r[:,::2]&15)|((r[:,1::2]&15)<<4)).astype('u1').tobytes()
def keyunpack(b):
 if len(b)==16384:return np.frombuffer(b,'<u2').reshape(128,64)
 check(len(b)==12352 and b[1]<=20)
 z=np.frombuffer(b,'u1',8192,64).astype(int)
 d=np.frombuffer(b,'u1',4096,8256).astype(int)
 r=np.stack([d&15,d>>4],1).ravel()
 for i in range(b[1]):
  j,v=struct.unpack_from('<HB',b,2+3*i);r[j]|=v<<4
 check(r.max()<=b[0])
 return (((z&128)<<8)|((b[0]-r)<<7)|(z&127)).astype('<u2').reshape(128,64)
'''+s[i:]
s=s.replace("parts=[raw(k[start:start+128]).tobytes()]","parts=[keypack(k[start:start+128])]\n  check(np.array_equal(keyunpack(parts[0]),raw(k[start:start+128])))").replace("val(np.frombuffer(fetch(p,0),'<u2')).reshape(128,64)","val(keyunpack(fetch(p,0)))")
Path('wire.py').write_text(s)
