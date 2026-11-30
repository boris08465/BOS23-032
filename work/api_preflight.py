import sys,pathlib,json,datetime
from remote import OLD,P
sys.path.insert(0,str(OLD/'work'))
from gigachat_client import token,api
out=P/'work/protocols';access=token()
for endpoint in ['models','balance','models/GigaChat-2-Pro']:
    data,raw,h=api(access,endpoint)
    (out/('api-'+endpoint.replace('/','-')+'.json')).write_bytes(raw)
    print(endpoint,json.dumps(data,ensure_ascii=False),flush=True)
data,raw,h=api(access,'chat/completions',{'model':'GigaChat-2-Pro','messages':[{'role':'user','content':'Return only the JSON object {"ready":true}.'}],'temperature':0.2,'max_tokens':32,'repetition_penalty':1.1})
(out/'api-calibration-response.json').write_bytes(raw)
print('calibration',json.dumps(data,ensure_ascii=False))
