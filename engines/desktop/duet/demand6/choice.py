"""Select a schedule once. No query information is needed for Safe102."""
import branch
def select(mask,count,horizon=1):
    if type(horizon)is not int or not 1<=horizon<=32:raise ValueError('horizon')
    # Fixed thresholds are calculated before any requests, independent of stream content.
    # At H=1 this is 35. The remaining settings are analytical diagnostics only.
    limit=35 if horizon==1 else (896*horizon-508)//(7*horizon+4)
    if mask==15:return 'Line102',1
    return ('Branch102' if count<=limit else 'Line102'),2
def seal(raw,horizon=1):
    entries=branch._used(branch.relay._group(raw))
    z,p=branch._masks(entries)
    kind,charge=select(z,len(entries),horizon)
    plans=branch._schedule(entries)if kind=='Branch102'else ([],[])
    return branch._encode(entries,z,p,plans),kind
