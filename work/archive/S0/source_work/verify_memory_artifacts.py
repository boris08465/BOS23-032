import pathlib,json
B=pathlib.Path(__file__).parent.resolve();O=B.parent/'outputs';D=O/'memory-artifacts'
def flatten(items):
    for r in items:
        yield r
        yield from flatten(r.get('__children',[]))
summary={}
for name in ['linux-pslist-PsList','linux-pstree-PsTree','linux-sockstat-Sockstat','linux-bash-Bash']:
    rows=list(flatten(json.loads((D/(name+'.json')).read_text(encoding='utf-8-sig'))))
    relevant=[r for r in rows if (r.get('PID') in [2063,2114]) or '18441' in json.dumps(r)]
    summary[name]=dict(rows=len(rows),relevant_rows=relevant)
    print(name,'rows',len(rows),'relevant',len(relevant))
    for r in relevant:
        print(json.dumps({k:v for k,v in r.items() if k!='__children'},ensure_ascii=False))
text=json.dumps(summary['linux-bash-Bash']['relevant_rows'])
assert 'sed -i' in text and 'unset HISTFILE' in text,'Expected concealment history absent'
assert any(r.get('PID')==2114 for r in summary['linux-pslist-PsList']['relevant_rows'])
assert any('18441' in json.dumps(r) for r in summary['linux-sockstat-Sockstat']['relevant_rows'])
(O/'memory-artifacts-verification.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print('VERIFIED PROCESS, TCP AND CONCEALMENT COMMANDS FROM THE CAPTURED IMAGE')
