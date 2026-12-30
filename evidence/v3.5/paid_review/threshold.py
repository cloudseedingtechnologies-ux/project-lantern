"""Fee sensitivity at fixed FIFO and batch cap. The unrestricted witness never drops."""
import runpy
from pathlib import Path

predict = runpy.run_path(str(Path(__file__).resolve().with_name('clock.py')))['run']
for opening in (129,139):
    for surcharge in range(8):
        c = 1+surcharge
        # A non-blocked trigger cannot exceed 128. A partial predecessor
        # bounds a blocked successor by c+61. A full one adds at most c.
        A = [max(128,opening-1)+c*(i//32) for i in range(3072)]
        queue = max(min(3072-i,1+a//2) for i,a in enumerate(A))
        latency = max(a+c+1+2*min(32,3072-i) for i,a in enumerate(A))
        _, r = predict(range(0,6144,2),opening,lambda:None,c)
        if (r[2],r[4])!=(queue,latency) or (queue<=384)!=(surcharge<=6):
            raise ValueError((opening,surcharge,queue,latency,r))
        print('opening',opening,'toll',surcharge,'FIFO',queue,'latency',latency)
