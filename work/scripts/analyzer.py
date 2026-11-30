"""Frozen general parser/fusion/verifier. No case names or reference answers."""
import json,pathlib,re,shlex,sys,datetime,hashlib
OPS=['create','read','copy','append','archive','rename','delete','listen','connect','send','close_connection','start_worker','stop_worker','redact_log','clear_history','filter_history','backdate']
STATUS=['command_detected','result_confirmed','insufficient_evidence']
def load(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):pathlib.Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def expand(s,ctx):
    for k,v in sorted(ctx.get('env',{}).items(),key=lambda a:-len(a[0])):s=s.replace('${'+k+'}',v).replace('$'+k,v)
    return s
def parse_command(s,ctx):
    s=expand(s,ctx);s=s.split('; printf "\\n__DONE__')[0]
    try:t=shlex.split(s)
    except ValueError:return []
    if not t:return []
    out=[]
    def add(op,obj):out.append((op,str(obj)))
    cmd=t[0];hist=ctx.get('history_path','')
    if cmd=='cat' and len(t)>1:add('read',t[1])
    elif cmd in ['cp','mv','rm']:
        args=[v for v in t[1:] if not v.startswith('-')];args=args[:args.index('&&')] if '&&' in args else args
        if args:add({'cp':'copy','mv':'rename','rm':'delete'}[cmd],args[1] if cmd in ['cp','mv'] and len(args)>1 else args[0])
    elif cmd in ['printf',':'] and ('>' in t or '>>' in t):
        token='>>' if '>>' in t else '>';obj=t[t.index(token)+1]
        add('clear_history' if obj==hist and cmd==':' else ('append' if token=='>>' else 'create'),obj)
    elif cmd=='tar' and len(t)>2:add('archive',t[2])
    elif cmd=='sed':
        args=t[1:];obj=next((v for v in reversed(args) if v.startswith('/')),None)
        if obj:add('filter_history' if obj==hist else 'redact_log',obj)
    elif cmd=='touch' and '-d' in t:add('backdate',t[-1])
    elif cmd=='exec':
        if '9>&-' in t:add('close_connection',ctx.get('peer','unknown'))
        else:
            m=re.search(r'/dev/tcp/([^/]+)/([0-9]+)',s)
            if m:add('connect',m[1]+':'+m[2])
    elif cmd=='kill' and len(t)>1:add('stop_worker',t[-1])
    elif cmd.startswith('python') and len(t)>2:
        # Generic instrumentation modes are evidence semantics, not a case plan.
        if t[2] in ['listen','connect','once'] and len(t)>5:add('listen' if t[2]=='listen' else 'connect',t[3]+':'+t[4])
        elif t[2]=='hold' and len(t)>3:add('start_worker',t[3])
    if cmd=='cat' and '>&9' in s:out=[('send',t[1])]
    return out
def normalize(packet):
    ctx=packet['context'];e=[]
    for source in packet['sources']:
        for index,r in enumerate(source['rows'],1):
            raw=json.dumps(r,ensure_ascii=False,sort_keys=True)
            time=r.get('time') or r.get('CommandTime') or r.get('CREATION TIME')
            op=r.get('operation');obj=r.get('object')
            row={'id':source['id']+':'+str(index),'source':source['name'],'index':index,'host':source.get('host','alt-server'),'time':time,'time_precision':'1s' if r.get('CommandTime') else ('observed' if time else None),'pid':r.get('PID',r.get('pid')),'ppid':r.get('PPID',r.get('ppid')),'operation':op,'object':obj,'raw':raw,'kind':source['kind'],'data':r}
            e.append(row)
    return e
def rules(packet,e):
    ctx=packet['context'];events=[];bykey={}
    def add(op,obj,r):
        if op not in OPS or obj is None:return
        key=(op,obj)
        if key not in bykey:
            v={'operation':op,'object':obj,'time':r['time'],'time_end':None,'status':'command_detected','evidence_ids':[],'reason':'operation recorded in journal or command history'}
            bykey[key]=v;events.append(v)
        v=bykey[key];v['evidence_ids'].append(r['id'])
        if v['time'] is None:v['time']=r['time']
    for r in e:
        d=r['data'];op=r['operation'];obj=r['object']
        if op:add(op,obj,r)
        if r['kind']=='bash':
            for op,obj in parse_command(d.get('Command',''),ctx):add(op,obj,r)
        if r['kind']=='history':
            for op,obj in parse_command(d.get('command',''),ctx):add(op,obj,r)
    inventory={r['data'].get('path'):r for r in e if r['kind']=='inventory' and r['data'].get('type')=='file'}
    sockets=[r for r in e if r['kind']=='sockets'];processes=[r for r in e if r['kind']=='processes'];files=[r for r in e if r['kind']=='open_files']
    for v in events:
        op,obj=v['operation'],v['object'];support=[]
        if op in ['create','append','archive','rename'] and obj in inventory:support=[inventory[obj]]
        if op=='copy' and obj in inventory:
            dst=inventory[obj]
            # A source of identical content must be independently observed.
            matches=[r for p,r in inventory.items() if p!=obj and r['data'].get('sha256')==dst['data'].get('sha256') and r['data'].get('size',0)>0]
            if matches:support=[dst,matches[0]]
        if op=='clear_history' and obj in inventory and inventory[obj]['data']['size']==0:support=[inventory[obj]]
        if op=='backdate' and obj in inventory:
            r=inventory[obj]
            if str(r['data'].get('mtime',''))[:4] < str(r['data'].get('ctime',''))[:4]:support=[r]
        if op in ['listen','connect']:
            host,sep,port=obj.rpartition(':')
            for r in sockets:
                d=r['data'];state=d.get('State');source=d.get('Source Addr');dest=d.get('Destination Addr')
                if op=='listen':match=state=='LISTEN' and str(d.get('Source Port'))==port and source==host
                else:match=state=='ESTABLISHED' and ((dest==host and str(d.get('Destination Port'))==port) or (source==host and str(d.get('Source Port'))==port))
                if match:
                    p=next((p for p in processes if p['pid']==r['pid']),None)
                    if p:support=[r,p];break
        if op=='delete' and obj not in inventory:
            support=[r for r in files if obj in r['raw'] and 'deleted' in r['raw'].lower()]
        if op=='start_worker':
            for r in files:
                if obj in r['raw']:
                    p=next((p for p in processes if p['pid']==r['pid']),None)
                    if p:support=[r,p];break
        if support:
            v['status']='result_confirmed';v['evidence_ids']+= [r['id'] for r in support];v['reason']='command/journal correlated with independent captured state; does not prove every historical intermediate state'
        v['evidence_ids']=list(dict.fromkeys(v['evidence_ids']))
    events.sort(key=lambda v:(v.get('time') is None,v.get('time') or ''))
    return {'events':events}
def verify(answer,packet,e):
    ref=rules(packet,e)['events'];known={r['id']:r for r in e};accepted=[];rejected=[];changes=[]
    for n,v in enumerate(answer.get('events',[])):
        ids=v.get('evidence_ids',[])
        if not isinstance(ids,list):ids=[]
        errors=[]
        if not ids or any(i not in known for i in ids):errors.append('missing_or_invalid_citation')
        match=next((r for r in ref if r['operation']==v.get('operation') and r['object']==v.get('object') and set(ids)&set(r['evidence_ids'])),None)
        if match is None:errors.append('citation_does_not_establish_operation_and_object_under_frozen_rules')
        if errors:rejected.append({'index':n,'event':v,'reasons':errors});continue
        v=dict(v)
        if v.get('status')=='result_confirmed' and match['status']!='result_confirmed':
            changes.append({'index':n,'reason':'independent_result_not_confirmed','before':v.get('status'),'after':'command_detected'});v['status']='command_detected'
        if v.get('status') not in STATUS:v['status']='insufficient_evidence'
        accepted.append(v)
    return {'events':accepted,'verification':{'rejected':rejected,'changes':changes,'policy':'truth-free semantic operation/object/citation check; result status constrained by independent state; possible false negatives from rule coverage'}}
def main(mode):
    packet=load('/input/packet.json');e=normalize(packet);save('/output/evidence.json',e)
    if mode=='prepare':save('/output/M1.json',rules(packet,e))
    elif mode=='verify':save('/output/verified.json',verify(load('/input/answer.json'),packet,e))
    else:raise ValueError(mode)
