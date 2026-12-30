"""Fresh packet and independent small controls. No calls to primary encoder."""
from verify import N,P,G,TOP,LEAF,opt,costs,checkpacket,WIDTHS
from fields import Invalid,digest,check,decode,fields
def controls(wires,pins,source_id,seed,groups,prices):
    reasons={}
    def reject(name,why,f,*args):
        try:f(*args)
        except Invalid as e:
            check(str(e)==why,'unexpected reason '+name+': '+str(e))
            reasons[name]=why
            return
        raise ValueError('accepted '+name)
    def flip(b,i):
        a=bytearray(b);a[i]^=1
        return bytes(a)
    def test(name,why,wire=None,pin=None,s=None,t=None,m=0):
        reject(name,why,checkpacket,wires[0] if wire is None else wire,
            pins[0] if pin is None else pin,source_id if s is None else s,
            seed if t is None else t,m,groups,prices)
    wire=wires[0]
    test('raw_binding','header context',s=flip(source_id,0))
    test('seed_binding','header context',t=flip(seed,-1))
    test('policy_binding','header context',m=32)
    test('wrong_external_root','top pin',pin=pins[32])
    test('root_and_file_agree_wrong_policy','header context',wires[32],pins[32])
    test('generation_magic','header context',flip(wire,0))
    test('generation_version','header context',flip(wire,4))
    test('wrong_group_count','header context',flip(wire,7))
    test('short_header','truncated',wire[:71])
    test('short_directory','top pin',wire[:TOP-1])
    test('short_wire','leaf extent',wire[:-1])
    test('extra_wire','trailing wire',wire+b'\0')
    test('bad_directory','top pin',flip(wire,TOP-1))
    test('damaged_first_leaf','leaf pin',flip(wire,TOP+5))
    test('damaged_first_body','body pin',flip(wire,TOP+LEAF+3))
    test('damaged_last_body','body pin',flip(wire,-1))
    # Re-bind a fixed-width layout as adaptive. A more specific first mismatch
    # might differ on an all-equal panel, so pick a width never selected at 0.
    bad=next(q for q in WIDTHS if q!=opt(prices[0]))
    alias=wires[bad][:5]+bytes([0])+wires[bad][6:]
    test('valid_rows_nonminimum','wrong width selection',alias,digest(alias[:TOP]))
    # All rows in a different archive, with the source ID retained and
    # all three digest layers recalculated. Flip a certificate bit in the
    # first record of a dense branch, or the first 13-bit header if sparse.
    z=bytearray(wires[32])
    first=TOP+LEAF
    last=first+int.from_bytes(z[TOP:TOP+2],'big')
    cert=first+2
    z[cert]^=8
    z[TOP+2:TOP+34]=digest(z[first:last])
    z[76:108]=digest(z[TOP:first])
    reject('valid_digests_mixed_source','fields differ',checkpacket,bytes(z),digest(z[:TOP]),source_id,seed,32,groups,prices)
    # Direct sparse and dense canonicality tests independent of directory shape.
    reject('redundant_dense','canonical storage',decode,bytes(6),1)
    reject('nonzero_high_padding','nonzero padding',decode,b'\x80\0',1)
    reject('redundant_patch','nonminimal exception',decode,bytes(4),1)
    reject('out_of_range_slot','patch order',decode,bytes(2)+b'\x01\x01',1)
    reject('unencodable_prediction','patch data',decode,bytes(2)+b'\0\x80',1)
    reject('truncated_patch','patch data',decode,bytes(2)+b'\0',1)
    reject('duplicate_slot','patch order',decode,bytes(4)+b'\0\x01\0\x02',2)
    reject('full_patch_constant','nonminimal exception',decode,bytes(4)+b'\x80'+bytes([1])*5,2)
    # An exact adaptive tie at widths four and eight.
    y=(1,1,True,1,2,3,4,5);z=(1,2,False,3,3,3,3,3)
    tie=costs([y]*12+[z]*20)
    check([tie[n][0] for n in WIDTHS]==[184,168,155,155,156,165] and opt(tie)==8,'tie')
    return reasons
