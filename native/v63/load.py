from pathlib import Path
import importlib.util,base64,json,lzma,numpy as np,struct
s=importlib.util.spec_from_file_location('c',next(Path('.').glob('379*')))
c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
fixtures=json.loads(lzma.decompress(base64.b85decode(c.EMBEDDED_DISTILLED_REAL_TRACES_LZMA_B85)))
def data():
 for fx in fixtures:
  def ar(x):return np.frombuffer(base64.b85decode(fx[x+'_b64_f32']),dtype='<f4').reshape(-1,64)
  yield fx['label'],ar('K'),ar('V'),ar('Q').reshape(-1,fx['g_gqa'],64)
if __name__=='__main__':
 for t,k,v,q in data():print(t,k.shape,q.shape)
