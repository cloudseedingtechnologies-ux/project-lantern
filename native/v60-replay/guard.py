from audit import *
for binary,expected in [('orig',1),('fix',0)]:
 rows=run(binary,witness())[1::2]
 if len(rows)!=6:raise ValueError()
 for r in rows:
  accepted,opened,_,_,sound,upper,budget,reported,observed=r[-1][0]
  if not (accepted==expected and sound==1-expected and opened==1 and observed>150*budget and abs(observed-reported)<1e-12 and (upper<=budget)==bool(expected)):raise ValueError(r)
print("Append regression controls passed")
