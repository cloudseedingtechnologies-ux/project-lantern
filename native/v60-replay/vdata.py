from pathlib import Path
import importlib.util,numpy as np
s=importlib.util.spec_from_file_location('v',next(Path('.').glob('374*')))
v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
def traces():
 for i in v.json.loads(v.lzma.decompress(v.base64.b85decode(v.EMBEDDED_DISTILLED_REAL_LLM_TRACES_B85_LZMA))):
  def dec(k):
   a=v.base64.b85decode(i[k]);return np.array(v.f32_bytes_to_f32_list(a) if k.startswith('Q') else v.bf16_u16_bytes_to_f32_list(a)).reshape(-1,64)
  yield i['model']+'_'+str(i['layer']),dec('K_bf16_b85'),dec('V_bf16_b85'),dec('Q_f32_b85').reshape(2,-1,64)
