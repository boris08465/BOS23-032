import pathlib,json,hashlib,datetime,re
from remote import P,OLD
out=P/'outputs/S0-audit';out.mkdir(exist_ok=True)
for name in ['results/recall-results.json','blind-codex-results/assessment.json']:
    f=OLD/'outputs'/name
    data=json.loads(f.read_text(encoding='utf-8-sig'));(out/f.name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(name,json.dumps(data,ensure_ascii=False)[:3000])
calls=P/'work/archive/S0/agent_call_audit';checks=[]
for f in calls.glob('*.tool-calls.json'):
    s=f.read_text();data=json.loads(s)
    checks.append({'file':str(f.relative_to(P)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'calls':len(data),'contains_private_ground_truth_path':bool(re.search('private-ground-truth|ground-truth.jsonl|experiment_plan.json',s)),'assessment':'Explicit recorded commands read intended input packets and write answers/audits. This is not a complete OS file-access audit; interpreter imports, indirect reads and accessible shared disk were not audited.'})
inventory=json.loads((P/'work/archive/S0/inventory.json').read_text());print('inventory structure',str(inventory)[:120])
result={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'old_scores_preserved':True,'old_codex_scores':{'L':'3/7; concealment 0/2','LM':'7/7; concealment 2/2'},'old_gigachat_pro':'Both completed pairs L=LM=0/7; concealment 0/2','score_interpretation':'Recognition of operations only. 7/7 does not establish seven independently confirmed successful results. No numerical replacement of original recall.','tool_audit':checks,'isolation_limitation':'Old agents used fresh contexts but ran as Boris on shared unrestricted disk. Ground truth was technically accessible. No comprehensive file I/O audit exists. Equal packet hashes do not prove absence of other reads.','locality':'Codex client and tool processing ran on Windows; language model inference was remote. No local LLM loaded.'}
(out/'audit-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
