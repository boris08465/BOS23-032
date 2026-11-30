import pathlib,json,hashlib,shutil,sys,datetime
P=pathlib.Path(__file__).resolve().parents[1];OLD=P.parent/'41-llm-23-02-bos23-032'
sys.path.insert(0,str(OLD/'work/pythonlibs'));import zstandard
out=P/'work/archive/S0/agent_call_audit';out.mkdir(parents=True,exist_ok=True)
paths=sorted(pathlib.Path('C:/Users/Boris/.codex/sessions/2026/11/21').glob('rollout-2026-11-21T00-19-*.jsonl.zst'))
summary=[]
for source in paths:
    shutil.copy2(source,out/source.name)
    with source.open('rb') as f:
        with zstandard.ZstdDecompressor().stream_reader(f) as r:text=r.read().decode('utf-8')
    events=[json.loads(line) for line in text.splitlines() if line.strip()]
    calls=[]
    for e in events:
        p=e.get('payload',{})
        if p.get('type') in ['function_call','custom_tool_call']:
            calls.append(dict(timestamp=e.get('timestamp'),name=p.get('name'),arguments=p.get('arguments',p.get('input'))))
    (out/(source.stem+'.tool-calls.json')).write_text(json.dumps(calls,ensure_ascii=False,indent=2),encoding='utf-8')
    summary.append(dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),events=len(events),tool_calls=len(calls),tool_names=sorted(set(str(x['name']) for x in calls))))
report=dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sessions=summary,scope='Recorded tool invocations, not OS-level complete file access auditing. The old sessions shared Boris credentials and an unrestricted filesystem. The ground-truth folder was technically accessible; matching input hashes cannot disprove other reads.',limitations=['No retained OS access-denial/canary test for S0.','Tool command logs can show explicit accesses, but not every imported module, indirect library read or unlogged OS operation.','Original self-reported audit.txt files retained unchanged.'])
(out/'audit-summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
