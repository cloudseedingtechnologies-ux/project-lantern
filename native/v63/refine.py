from pathlib import Path
s=Path('original.py').read_text()
s=s.replace('def decode(code,l,m,top,lut):','''def decode(code,l,m,top,lut,exc):
 if l>=6 and len(exc):
  code=code.copy()
  for j,b in exc:code.flat[j]|=b''').replace('if l==16:return d','if l==16 or (l==12 and exc is not None):return d')
s=s.replace('l>=6 and len(exc)','l>=6 and exc')
s=s.replace('  m=a.mean(0);caps=[]','''  exc=[(int(i),int(c.flat[i]&15)) for i in np.flatnonzero(c&15)]
  if len(exc)>8:exc=None
  m=a.mean(0);caps=[]''').replace('decode(partial,l,m,top,lut)','decode(partial,l,m,top,lut,exc)')
s=s.replace('  header=struct.pack(\'<I6I\',top,*map(zlib.crc32,parts))+np.concatenate((m,lut,np.ravel(caps))).astype(\'<f8\').tobytes()',"""  if exc is not None:parts[-1]=b''
  header=struct.pack('<BB6I',top,255 if exc is None else len(exc),*map(zlib.crc32,parts))+np.concatenate((m,lut,np.ravel(caps[:5]))).astype('<f8').tobytes()
  for j,b in (exc or []):header+=struct.pack('<HB',j,b)
  check(len(header)<=828)
  header=header.ljust(828,b'\\0')
  header+=struct.pack('<I',zlib.crc32(header))""")
s=s.replace("  top,*crc=struct.unpack_from('<I6I',b)","""  check(len(b)==832 and zlib.crc32(b[:828])==struct.unpack_from('<I',b,828)[0])
  top,nexc,*crc=struct.unpack_from('<BB6I',b)
  check(nexc<=8 or nexc==255)
  exc=None if nexc==255 else [struct.unpack_from('<HB',b,786+3*i) for i in range(nexc)]""")
s=s.replace("z=np.frombuffer(b,'<f8',98,28)","z=np.frombuffer(b,'<f8',95,26)").replace('z[80:].reshape(6,3)','np.vstack((z[80:].reshape(5,3),np.zeros(3))),exc').replace('m,_,caps)','m,_,caps,exc)').replace('m,lut,_)','m,lut,_,exc)').replace('lev[st[p]],m,top,lut)','lev[st[p]],m,top,lut,exc)')
s=s.replace('bits=np.unpackbits(np.frombuffer(fetch(p,s),\'u1\')).reshape(-1,128,64)',"""if s==5 and exc is not None:continue
    bits=np.unpackbits(np.frombuffer(fetch(p,s),'u1')).reshape(-1,128,64)""")
s=s.replace("  self.packets=packets","  self.packets=packets")
Path('wire.py').write_text(s)
