"""Verify final submission integrity and saved scores with network disabled."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
REPRODUCE="""
import json,sys
def block(event,args):
    if event in ('socket.connect','socket.getaddrinfo'):raise RuntimeError('Network disabled for offline audit')
sys.addaudithook(block)
from scripts.report_contribution_release import audit
from pathlib import Path
results={'historical':audit(persist=False)}
if Path('data/calibrated_check/evidence.jsonl.gz').exists():
    from scripts.report_calibrated_check import audit as latest
    results['latest_saved_check']=latest(persist=False)
if Path('data/extractive_revision/evidence.jsonl.gz').exists():
    from scripts.report_extractive_revision import audit as revision
    results['extractive_revision']=revision(persist=False)
print(json.dumps(results))
"""
def verify():
    inventory=json.loads((ROOT/'submission-manifest.json').read_text())['files']
    for name,expected in inventory.items():
        relative=Path(name)
        if relative.is_absolute() or '..' in relative.parts:raise ValueError('Unsafe manifest path')
        path=ROOT/relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise ValueError('Submission checksum mismatch: '+name)
    run=subprocess.run([sys.executable,'-c',REPRODUCE],cwd=ROOT,capture_output=True,text=True,timeout=90)
    if run.returncode:raise RuntimeError(run.stderr[-2500:])
    audit=json.loads(run.stdout.splitlines()[-1])
    final=json.loads((ROOT/'reports/contribution_final.json').read_text())
    return {'files_verified':len(inventory),'saved_case_scores_recomputed':audit['historical']['case_scores_recomputed'],
        'historical_strict':final['current']['strict_success'],'historical_baseline_strict':final['keyword_baseline']['strict_success'],
        'historical_outreach_ready':final['current']['outreach_ready'],'historical_outreach_denominator':final['current']['outreach_denominator'],
        'latest_saved_check':audit.get('latest_saved_check'),
        'extractive_revision':audit.get('extractive_revision'),
        'delivery_scope':'Scores apply to their frozen versions. The extractive revision, when present, is a consumed-case development comparison, not an unseen final test.',
        'provider_calls':0,'network_disabled':True}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
