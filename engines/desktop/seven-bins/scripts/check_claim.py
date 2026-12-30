"""Local structural checks for this particular release. This is not the official validator."""
import datetime,hashlib,json
from pathlib import Path
from urllib.parse import urlparse
root=Path(__file__).resolve().parents[1]
def must(ok):
    if not ok:raise ValueError('claim card failed structural or scope checks')
def unique(pairs):
    d=dict(pairs)
    must(len(d)==len(pairs))
    return d
d=json.loads((root/"CLAIM.json").read_bytes(),object_pairs_hook=unique,parse_constant=lambda x:must(False))
must(d["schemaVersion"]=="evidence-gated-claim.v1")
must(all(type(d[k]) is str and d[k].strip() for k in ["claimId","claimText","claimCeiling"]))
must(datetime.date.fromisoformat(d["cutoffDate"])==datetime.date(2026,12,28))
must([d[k] for k in ("resultKind","scope","novelty","decision")]==["ALGORITHM","VARIANT","UNCERTAIN","HOLD"])
must(type(d["primarySources"]) is list and len(set(d["primarySources"]))==6 and
     all(urlparse(v).scheme=="https" and urlparse(v).netloc for v in d["primarySources"]))
s=d["statement"]
must(s["informal"]=="STATEMENT.md" and s["formalArtifact"] is None and s["fidelityReviewed"] is False)
must(s["statementHash"]==hashlib.sha256((root/s["informal"]).read_bytes()).hexdigest())
a=d["agency"]
must(type(a["aiRole"]) is str and a["aiRole"] and a["attemptsDisclosed"] is False)
must(all(type(a[k]) is list and all(type(x) is str for x in a[k]) for k in ("humanInputs","humanRepairs")))
for k in "formalKernel independentKernel exactChecker expertReview peerReview independentReplay".split():
    must(d["verification"][k] is (k=="exactChecker"))
must(type(d["unresolvedGates"]) is list and len(d["unresolvedGates"])>0 and all(type(x) is str and x for x in d["unresolvedGates"]))
print(json.dumps(dict(status="PASS",scope="Local structural and statement digest checks only. Official validator unavailable.",decision=d["decision"],statement=s["statementHash"]),sort_keys=True,indent=2))
