import pathlib,json,datetime,hashlib,urllib.error,time
from gigachat_client import token,api
B=pathlib.Path(__file__).parent.resolve();O=B.parent/'outputs';D=O/'gigachat-protocols'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
pre=json.loads((D/'preflight.json').read_text())
assert pre['model'] in ('GigaChat-2','GigaChat-2-Pro')
access=token();balance,_,_=api(access,'balance')
usage_name='GigaChat-Pro' if pre['model']=='GigaChat-2-Pro' else 'GigaChat'
lite=next(x['value'] for x in balance['balance'] if x['usage']==usage_name)
assert lite>sum(x['input_tokens']+pre['settings']['max_tokens']+2048 for x in pre['conditions'].values())
(D/'balance-before-generation.json').write_text(json.dumps(balance,indent=2))
for condition in ['logs_only','logs_plus_memory']:
    folder=D/condition;raw_request=(folder/'request.json').read_bytes()
    assert hashlib.sha256(raw_request).hexdigest()==pre['conditions'][condition]['sha256']
    assert not (folder/'attempt.json').exists(),'Refusing repeated generation: '+condition
    request=json.loads(raw_request)
    attempt=dict(start_utc=now(),condition=condition,request_sha256=pre['conditions'][condition]['sha256'],model_requested=pre['model'],status='started')
    attempt_path=folder/'attempt.json';attempt_path.write_text(json.dumps(attempt,indent=2))
    print(condition,'generation started',attempt['start_utc'],flush=True)
    try:
        access=token()
        result,body,headers=api(access,'chat/completions',request,timeout=600)
        (folder/'response.json').write_bytes(body)
        (folder/'response-headers.json').write_text(json.dumps(headers,indent=2),encoding='utf-8')
        choice=result['choices'][0];content=choice['message']['content']
        (folder/'answer.txt').write_text(content,encoding='utf-8')
        attempt.update(end_utc=now(),model_returned=result.get('model'),finish_reason=choice.get('finish_reason'),usage=result.get('usage'),response_sha256=hashlib.sha256(body).hexdigest())
        if choice.get('finish_reason')!='stop':raise RuntimeError('Incomplete or filtered generation: '+str(choice.get('finish_reason')))
        cleaned=content.strip()
        if cleaned.startswith('```'):
            lines=cleaned.splitlines();cleaned='\n'.join(lines[1:-1]) if lines[-1].strip()=='```' else cleaned
        parsed=json.loads(cleaned)
        assert isinstance(parsed.get('timeline'),list),'Missing timeline'
        (folder/'answer.json').write_text(json.dumps(parsed,ensure_ascii=False,indent=2),encoding='utf-8')
        attempt['status']='complete'
        print(condition,'COMPLETE',attempt.get('usage'),flush=True)
    except urllib.error.HTTPError as e:
        (folder/'http-error.txt').write_bytes(e.read());attempt.update(status='http_error',http_code=e.code,end_utc=now());raise
    except Exception as e:
        attempt.update(status='failed',error=type(e).__name__+': '+str(e),end_utc=now());raise
    finally:attempt_path.write_text(json.dumps(attempt,ensure_ascii=False,indent=2),encoding='utf-8')
    time.sleep(2)
balance,_,_=api(access,'balance');(D/'balance-after-generation.json').write_text(json.dumps(balance,indent=2))
print('TWO INDEPENDENT GENERATIONS SAVED; SCORE SEPARATELY',flush=True)
