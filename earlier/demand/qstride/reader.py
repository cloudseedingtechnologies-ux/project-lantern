"""Small metered interface. One immutable program per public policy, one seal per stream."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import common
import stride
from stride import branch,need

PIN='8e9c1495a0d7e3688dbde5168c55ab3eb19a773af6e0ca5aa53bad2a3448e864'


def image(table):
    """Offline comparison only. Regenerate the canonical public data before use."""
    base=b''.join(x.to_bytes(83,'little')for x in branch._STEPS)
    if table.policy=='Common':
        data=base+table.directory+table.anchors
    else:
        data=base+b''.join(table.arrays)
    need(len(data)==table.size,'public size')
    return data


@dataclass(frozen=True,init=False)
class Program:
    table: object

    def __init__(self,policy='First2',archive=None):
        if policy=='Common':
            layout=(HERE/'slots.bin').read_bytes()
            need(hashlib.sha256(layout).hexdigest()==PIN,'public shape')
            table=common.initialize(layout)
        else:
            need(policy in stride.POLICIES,'policy')
            table=stride.initialize(policy)
        if archive is not None:
            need(type(archive)is bytes and archive==image(table),'public image')
        object.__setattr__(self,'table',table)

    def bind(self,raw,packet=None):
        client=branch.Client(raw,'Branch102',packet)
        table=self.table
        fn=common.charged if table.policy=='Common' else stride.charged
        def ask(q,cap=24576):
            return fn(client.packet,q,table,cap=cap)
        return ask
