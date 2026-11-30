import pathlib,json,hashlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).parent/'pythonlibs'))
import jsonschema
O=pathlib.Path(__file__).parent.parent/'outputs';D=O/'gigachat-protocols';F=O/'frozen-sources'
requests={c:json.loads((D/c/'request.json').read_text(encoding='utf-8')) for c in ['logs_only','logs_plus_memory']}
a,b=requests.values()
for key in ['model','temperature','max_tokens','repetition_penalty','stream','response_format']:
    assert a[key]==b[key],key
assert a['messages'][0]==b['messages'][0]
def sources(r):
    text=r['messages'][1]['content'];pos=text.index('[{"source":')
    return json.loads(text[pos:]),text[:pos]
sa,pa=sources(a);sb,pb=sources(b);assert pa==pb and sb[:len(sa)]==sa
raw={}
for source in sb:
    p=F/pathlib.Path(source['source']);text=p.read_text(encoding='utf-8-sig')
    raw[source['source']]=([json.loads(x) for x in text.splitlines() if x.strip()] if p.suffix=='.jsonl' else json.loads(text)) if text else []
verification={'same_model_settings':True,'same_system_prompt':True,'same_common_user_instruction':True,'identical_log_views':True,'conditions':{}}
models=[]
for condition,r in requests.items():
    folder=D/condition;attempt=json.loads((folder/'attempt.json').read_text(encoding='utf-8'));assert attempt['status']=='complete'
    result=json.loads((folder/'response.json').read_text(encoding='utf-8'));models.append(result['model'])
    assert result['choices'][0]['finish_reason']=='stop'
    answer=json.loads((folder/'answer.json').read_text(encoding='utf-8'))
    jsonschema.validate(answer,r['response_format']['schema'])
    refs=[]
    allowed=set(x['source'] for x in sources(r)[0])
    for i,event in enumerate(answer['timeline']):
        for e in event['evidence']:
            valid=e['source'] in allowed and 0<=e['source_index']<len(raw.get(e['source'],[]))
            refs.append(dict(answer_index=i,**e,index_exists=valid))
    verification['conditions'][condition]=dict(model=result['model'],timeline_entries=len(answer['timeline']),json_schema_valid=True,evidence_references=refs,all_reference_indexes_exist=all(x['index_exists'] for x in refs),request_sha256=hashlib.sha256((folder/'request.json').read_bytes()).hexdigest(),response_sha256=hashlib.sha256((folder/'response.json').read_bytes()).hexdigest())
assert models[0]==models[1],'Model version changed between conditions'
verification['same_returned_model_version']=models[0]
(D/'pair-verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in verification.items() if k!='conditions'}))
for c,v in verification['conditions'].items():print(c,'timeline',v['timeline_entries'],'valid source indexes',v['all_reference_indexes_exist'])
