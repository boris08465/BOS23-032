import pathlib,json,datetime,hashlib
from remote import P
out=P/'work/private_reference';out.mkdir(exist_ok=True)
for name,port in [('S1',18451),('S2',18452),('S3',18453)]:
    folder=out/name;folder.mkdir(exist_ok=True)
    if (folder/'plan.json').exists():raise RuntimeError('Plan exists')
    base='/home/user/bos41-study/'+name;log=base+'/case-journal.jsonl';hist=base+'/case-history';peer='192.168.41.'+('10' if name=='S1' else '20')+':'+str(port)
    ev=lambda op,obj:f'python3 {base}/event.py {log} {op} {obj}'
    a=[]
    def action(op,obj,cmd,hide=False,host='server'):a.append(dict(operation=op,object=obj,command=cmd,concealment=hide,host=host))
    if name=='S1':
        n=base+'/note.txt';d=base+'/staged.txt'
        action('create',n,f"printf 'BOS41 synthetic teaching note\\n' > {n} && "+ev('create',n))
        action('read',n,f'cat {n} && '+ev('read',n))
        action('copy',d,f'cp {n} {d} && '+ev('copy',d))
        action('listen',peer,f'python3 {base}/peer.py listen 192.168.41.10 {port} {log} &')
        action('connect',peer,f'python3 {base}/peer.py connect 192.168.41.10 {port} {log}',host='workstation')
        action('redact_log',log,f'''sed -i '/"operation": "read"/d; /"operation": "copy"/d' {log}''',True)
        action('clear_history',hist,f': > {hist} && unset HISTFILE',True)
    elif name=='S2':
        n=base+'/ledger.txt';archive=base+'/bundle.tar'
        action('create',n,f"printf 'row-one\\n' > {n} && "+ev('create',n))
        action('append',n,f"printf 'row-two\\n' >> {n} && "+ev('append',n))
        action('archive',archive,f'tar -cf {archive} -C {base} ledger.txt && '+ev('archive',archive))
        action('connect',peer,f'python3 {base}/peer.py once 192.168.41.20 {port} {log}')
        action('start_worker',archive,f'python3 {base}/peer.py hold {archive} {log} &')
        action('delete',archive,f'rm {archive}',True)
        action('filter_history',hist,f"sed -i '/^tar /d; /^rm /d' {hist}",True)
    else:
        n=base+'/payload.txt';d=base+'/renamed.txt'
        action('create',n,f"printf 'case-three-payload\\n' > {n} && "+ev('create',n))
        action('rename',d,f'mv {n} {d} && '+ev('rename',d))
        action('connect',peer,f'exec 9<>/dev/tcp/192.168.41.20/{port} && '+ev('connect',peer))
        action('send',d,f'cat {d} >&9 && '+ev('send',d))
        action('close_connection',peer,'exec 9>&- && '+ev('close_connection',peer))
        action('backdate',d,f'touch -d 2020-01-02T03:04:05Z {d}',True)
        action('redact_log',log,f'''sed -i '/"operation": "rename"/d; /"operation": "send"/d' {log}''',True)
    plan={'case':name,'base':base,'port':port,'peer':peer,'history_path':hist,'log_path':log,'actions':a,'order':[[i,j] for i in range(7) for j in range(i+1,7)],'prepared_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'seven main operations only; setup, helper logging, protocol handshake, Bash job-control and acquisition observations excluded'}
    (folder/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    (folder/'plan.sha256').write_text(hashlib.sha256((folder/'plan.json').read_bytes()).hexdigest())
print('Three distinct seven-action plans fixed before execution')
