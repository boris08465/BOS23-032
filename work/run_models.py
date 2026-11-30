import pathlib,json,sys,time,datetime,hashlib,urllib.error,subprocess
from remote import P,OLD
sys.path.insert(0,str(OLD/'work'));from gigachat_client import token,api
manifest=json.loads((P/'work/protocols/request-manifest.json').read_text());access=token();actual=0
protocol=json.loads((P/'work/protocols/protocol.json').read_text())
def parse(s):
    s=s.strip()
    if s.startswith('```'):s='\n'.join(s.splitlines()[1:]);s=s.rsplit('```',1)[0]
    data=json.loads(s)
    if not isinstance(data,dict) or not isinstance(data.get('events'),list):raise ValueError('Required events array missing')
    return data
for n,job in enumerate(manifest['jobs'],1):
    req=P/job['request'];body=req.read_bytes();assert hashlib.sha256(body).hexdigest()==job['sha256'];payload=json.loads(body);root=req.parent;tag=f'{job["method"]}-{job["rep"]}'
    response_file=root/(tag+'-response.json');final=root/(tag+'-final.json')
    if final.exists():continue
    if not response_file.exists():
        for attempt in range(3):
            start=datetime.datetime.now(datetime.timezone.utc).isoformat()
            try:
                result,raw,headers=api(access,'chat/completions',payload,timeout=180)
                response_file.write_bytes(raw);(root/(tag+'-transport.json')).write_text(json.dumps({'request_sha256':job['sha256'],'started_utc':start,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'headers':headers,'attempt':attempt+1,'exact_wire_body_serialization':'gigachat_client.request json.dumps ensure_ascii=False; saved body byte-identical'},indent=2))
                break
            except Exception as e:
                failure={'started_utc':start,'attempt':attempt+1,'type':type(e).__name__,'message':str(e),'request_sha256':job['sha256']}
                if isinstance(e,urllib.error.HTTPError):failure['status']=e.code;failure['body']=e.read().decode('utf-8','replace')
                (root/(tag+f'-transport-failure-{attempt+1}.json')).write_text(json.dumps(failure,indent=2))
                retry=not isinstance(e,urllib.error.HTTPError) or e.code==429 or e.code>=500
                if not retry or attempt==2:raise
                time.sleep(min(5*(attempt+1),10));access=token()
    result=json.loads(response_file.read_text(encoding='utf-8'));assert result['model']==protocol['expected_version'],'Model version changed; series paused'
    actual+=result.get('usage',{}).get('total_tokens',0)
    if actual>protocol['budget_ceiling_tokens']:raise RuntimeError('Budget ceiling reached')
    try:
        choice=result['choices'][0]
        if choice.get('finish_reason')!='stop':raise ValueError('Non-complete finish reason '+str(choice.get('finish_reason')))
        answer=parse(choice['message']['content']);(root/(tag+'-parsed.json')).write_text(json.dumps(answer,ensure_ascii=False,indent=2),encoding='utf-8')
        if job['method']=='M3':
            r=subprocess.run([sys.executable,'-X','utf8',str(P/'work/run_isolated.py'),job['case'],job['source'],'verify',tag],capture_output=True,text=True,encoding='utf-8');assert r.returncode==0,r.stdout+r.stderr
            answer=json.loads((root/(tag+'-verified.json')).read_text(encoding='utf-8'))
    except (ValueError,KeyError,IndexError) as e:
        answer={'events':[],'technical_failure':str(e),'original_response':response_file.name}
    final.write_text(json.dumps(answer,ensure_ascii=False,indent=2),encoding='utf-8')
    print(n,'/',len(manifest['jobs']),job['case'],job['source'],tag,'tokens',result.get('usage',{}).get('total_tokens'),'events',len(answer.get('events',[])),'failure',answer.get('technical_failure'),flush=True)
    time.sleep(.3)
balance,raw,_=api(access,'balance');(P/'work/protocols/api-balance-after.json').write_bytes(raw)
print('MODEL SERIES COMPLETE; actual tokens this invocation',actual,flush=True)
