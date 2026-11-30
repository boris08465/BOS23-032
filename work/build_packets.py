import pathlib,json,sys,datetime,math,hashlib,re,shutil
from remote import P
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def ts(s):return datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
name=sys.argv[1];root=P/'outputs/series'/name;raw=root/'raw';state=read(P/'work/private_reference'/name/'state.json');base=state['base'];capture=read(raw/'capture-manifest.json');lo=math.floor(ts(state['window_start']));hi=math.ceil(ts(capture['pause_before_utc']))
sources=[];redactions=[]
def source(id,kind,filename,rows,host='alt-server',raw_indices=None):
    data=[]
    for i,row in enumerate(rows):
        row=dict(row)
        for key in ['Command','command']:
            if key in row:
                # Completion suffix belongs to controller, not incident evidence.
                before=row[key];after=re.sub(r';?\s*printf "\\n__DONE__\d+ rc=%s\\n" "\$\?"\s*$','',before).rstrip()
                if before!=after:
                    redactions.append({'source':filename,'raw_index':raw_indices[i] if raw_indices else i+1,'before_sha256':hashlib.sha256(before.encode()).hexdigest(),'after_sha256':hashlib.sha256(after.encode()).hexdigest(),'rule':'remove controller-only completion printf suffix including ordinal and return code; preserve incident command'})
                    row[key]=after
        data.append({**row,'_raw_index':raw_indices[i] if raw_indices else i+1})
    return {'id':id,'kind':kind,'name':filename,'host':host,'rows':data}
for host in ['server','workstation']:
    f=raw/(host+'-case-journal.jsonl');rows=[json.loads(line) for line in f.read_text().splitlines() if line]
    # Listen on the workstation was preparation, removed using the common time window only.
    indices=[i+1 for i,r in enumerate(rows) if lo<=ts(r['time'])<=hi]
    sources.append(source('J'+('S' if host=='server' else 'W'),'journal',f.name,[rows[i-1] for i in indices],'alt-'+host,indices))
history=[];stamp=None
for i,line in enumerate((raw/'server-case-history').read_text().splitlines(),1):
    if re.fullmatch(r'#\d+',line):stamp=datetime.datetime.fromtimestamp(int(line[1:]),datetime.timezone.utc).isoformat();continue
    if line:history.append({'command':line,'time':stamp,'_raw_line':i})
sources.append(source('H','history','server-case-history',history))
sources.append(source('F','inventory','filesystem-observation-journal.json',read(raw/'filesystem-observation-journal.json')))
memory=[];bash=read(raw/'linux.bash.Bash.json');indices=[i+1 for i,r in enumerate(bash) if r.get('CommandTime') and lo<=ts(r['CommandTime'])<=hi]
selected_bash=[bash[i-1] for i in indices];pids={r['PID'] for r in selected_bash}
memory.append(source('B','bash','projected-linux.bash.Bash.json',[{k:r.get(k) for k in ['Command','CommandTime','PID','Process']} for r in selected_bash],raw_indices=indices))
socketrows=read(raw/'linux.sockstat.Sockstat.json');port=str(read(P/'work/private_reference'/name/'plan.json')['port'])
socket_indices=[i+1 for i,r in enumerate(socketrows) if port in [str(r.get('Source Port')),str(r.get('Destination Port'))]]
pids.update(socketrows[i-1]['PID'] for i in socket_indices)
openrows=read(raw/'linux.lsof.Lsof.json');file_indices=[i+1 for i,r in enumerate(openrows) if base in json.dumps(r)]
pids.update(openrows[i-1]['PID'] for i in file_indices)
processrows=read(raw/'linux.pslist.PsList.json');parents={r['PID']:r['PPID'] for r in processrows}
for pid in list(pids):
    parent=parents.get(pid)
    if parent is not None:pids.add(parent)
process_indices=[i+1 for i,r in enumerate(processrows) if r['PID'] in pids]
for id,kind,filename,rows,indices in [('P','processes','linux.pslist.PsList.json',processrows,process_indices),('S','sockets','linux.sockstat.Sockstat.json',socketrows,socket_indices),('O','open_files','linux.lsof.Lsof.json',openrows,file_indices)]:
    projected=[{k:v for k,v in rows[i-1].items() if k not in ['__children','File output','OFFSET (V)','Sock Offset','Filter','NetNS','TID','GID','EGID','EUID','UID']} for i in indices]
    memory.append(source(id,kind,'projected-'+filename,projected,raw_indices=indices))
ctx={'directory':base,'history_path':base+'/case-history','peer':('192.168.41.10' if name=='S1' else '192.168.41.20')+':'+port,'window_start':datetime.datetime.fromtimestamp(lo,datetime.timezone.utc).isoformat(),'capture_pause_utc':capture['pause_before_utc'],'scope':'Main operations on training files and scoped port; setup, helper logging, acquisition and automatic protocol handshake excluded. File inventory is a read-only observation after capture; it is not an action timeline.'}
manifest={'projection_version':2,'controller_suffix_redactions':redactions,'window_seconds':[lo,hi],'window_rounding':'include intervals overlapping 1-second Bash timestamp precision','memory_capture_sha256':capture['sha256'],'selection':'Bash by time; sockets by scoped port; open files by scoped directory; processes by selected PIDs plus their immediate parents','excluded_fields':['__children','File output','OFFSET (V)','Sock Offset','Filter','NetNS','TID','GID','EGID','EUID','UID'],'files':[]}
for condition in ['L','LM']:
    dest=root/condition;dest.mkdir(exist_ok=True)
    oldmanifest=root/'projection-manifest.json'
    if oldmanifest.exists() and read(oldmanifest).get('projection_version')!=2:
        archive=root/'technical_attempt_before_controller_suffix_removal'/condition;archive.mkdir(parents=True,exist_ok=True)
        for old in list(dest.glob('*')):
            if old.is_file():shutil.move(str(old),str(archive/old.name))
    packet={'context':ctx,'sources':sources+(memory if condition=='LM' else [])};f=dest/'packet.json';f.write_text(json.dumps(packet,ensure_ascii=False,indent=2),encoding='utf-8');manifest['files'].append({'path':str(f.relative_to(root)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size})
assert read(root/'L/packet.json')['sources']==read(root/'LM/packet.json')['sources'][:len(sources)]
assert '__DONE__' not in (root/'L/packet.json').read_text()+(root/'LM/packet.json').read_text()
(root/'projection-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(name,'packets frozen; memory Bash rows',len(selected_bash),'scoped PIDs',sorted(pids))
