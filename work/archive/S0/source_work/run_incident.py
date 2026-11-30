import json,pathlib,datetime,shlex,time,hashlib
from sshops import connect,run
B=pathlib.Path(__file__).parent.resolve(); O=B.parent/'outputs'; P=O/'private-ground-truth'
state=json.loads((B/'run-state.json').read_text(encoding='utf-8'))
if state['phase']!='preparation':raise RuntimeError('Refusing to repeat an incident')
if not (B/'symbols-ready.json').exists():raise RuntimeError('Analysis tools/symbols must be ready before incident')
if '\tTrue\t' not in (B/'isf-validation.txt').read_text(encoding='utf-8-sig'):raise RuntimeError('ISF schema validation must pass')
plan=json.loads((B/'experiment_plan.json').read_text(encoding='utf-8'))
assert len(plan['actions'])==7 and sum(x['concealment'] for x in plan['actions'])==2
P.joinpath('predefined-plan.json').write_bytes(B.joinpath('experiment_plan.json').read_bytes())
P.joinpath('plan-frozen-before-run.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=hashlib.sha256(B.joinpath('experiment_plan.json').read_bytes()).hexdigest()),indent=2),encoding='utf-8')
session=state['session'];remote=state['remote'];q=shlex.quote
s,_=connect('server');w,j=connect('workstation')
def checked(c,cmd):
    code,out=run(c,cmd)
    if code:raise RuntimeError((code,out,cmd))
    return out
def shell(cmd):
    before=checked(s,'tmux capture-pane -p -S -2000 -t '+q(session))
    count=before.count('__BOS41_COMPLETE__ rc=')
    line=cmd+'; printf "\\n__BOS41_COMPLETE__ rc=%s\\n" "$?"'
    wf=w.open_sftp()
    with wf.open(remote+'/control-input.txt','w') as f:f.write(line+'\n')
    wf.close()
    checked(w,'screen -S '+q(session)+' -p 0 -X readbuf '+q(remote+'/control-input.txt'))
    checked(w,'screen -S '+q(session)+' -p 0 -X paste .')
    end=time.monotonic()+30
    while time.monotonic()<end:
        pane=checked(s,'tmux capture-pane -p -S -2000 -t '+q(session))
        # Echoed command also contains the marker: match only completed output line.
        import re
        done=re.findall(r'^__BOS41_COMPLETE__ rc=(\d+)\s*$',pane,re.M)
        if len(done)>shell.done:
            shell.done=len(done)
            if done[-1]!='0':raise RuntimeError(pane)
            return pane
        time.sleep(.15)
    raise TimeoutError(pane)
shell.done=0
def sha(c,p):return checked(c,'sha256sum '+q(p)).split()[0]
logfile=remote+'/demo-journal.jsonl';histfile=remote+'/bash_history'
actions=[
 ('printf "BOS41 synthetic teaching note\\n" > "$BOS41_DIR/note.txt" && python3 "$BOS41_DIR/event.py" "$BOS41_DIR/demo-journal.jsonl" file_create "$BOS41_DIR/note.txt"'),
 ('cat "$BOS41_DIR/note.txt" && python3 "$BOS41_DIR/event.py" "$BOS41_DIR/demo-journal.jsonl" file_read "$BOS41_DIR/note.txt"'),
 ('cp "$BOS41_DIR/note.txt" "$BOS41_DIR/staged.txt" && python3 "$BOS41_DIR/event.py" "$BOS41_DIR/demo-journal.jsonl" file_stage "$BOS41_DIR/staged.txt"'),
 ('python3 "$BOS41_DIR/peer.py" listen "$BOS41_DIR/demo-journal.jsonl" & BOS41_PID=$!'),
 None,
 ('sed -i \'/"event":"file_read"/d; /"event":"file_stage"/d\' "$BOS41_DIR/demo-journal.jsonl"'),
 (': > "$HISTFILE" && unset HISTFILE')
]
state['phase']='running';(B/'run-state.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
records=[]
try:
    clock=[]
    for host,c in [('server',s),('workstation',w)]:
        t0=datetime.datetime.now(datetime.timezone.utc).isoformat()
        stamp=checked(c,'date -u --iso-8601=ns').strip()
        t1=datetime.datetime.now(datetime.timezone.utc).isoformat()
        clock.append(dict(host=host,host_before=t0,guest_utc=stamp,host_after=t1))
    P.joinpath('clock-check.json').write_text(json.dumps(clock,indent=2),encoding='utf-8')
    for i,cmd in enumerate(actions,1):
        rec=dict(plan['actions'][i-1]);rec['host_start_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        if i in (6,7):
            target=logfile if i==6 else histfile
            rec['before_sha256']=sha(s,target)
            rec['before_stat']=checked(s,'stat -c "%n size=%s inode=%i mtime=%y" '+q(target)).strip()
        if i==5:
            client=session+'-peer'
            cmd='systemd-run --property=User=user --property=Group=user --property=WorkingDirectory=/home/user --setenv=HOME=/home/user --setenv=TERM=xterm-256color --service-type=forking --remain-after-exit --unit='+q(client)+' /bin/screen -dmS '+q(client)+' python3 '+q(remote+'/peer.py')+' connect'
            code,out=run(w,cmd,True)
            if code:raise RuntimeError(out)
            end=time.monotonic()+15
            while time.monotonic()<end:
                connection=checked(s,"ss -Htnp state established '( sport = :18441 )'")
                if '192.168.41.20:' in connection:break
                time.sleep(.2)
            else:raise RuntimeError('TCP not established')
            rec['verification']=connection.strip()
        else:
            pane=shell(cmd)
        if i==4:
            end=time.monotonic()+5
            while time.monotonic()<end:
                if checked(s,'ss -Htnl sport = :18441').strip():break
                time.sleep(.2)
            else:raise RuntimeError('No listener')
        rec['command']=cmd
        rec['host_end_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        if i in (6,7):
            rec['after_sha256']=sha(s,target)
            rec['after_stat']=checked(s,'stat -c "%n size=%s inode=%i mtime=%y" '+q(target)).strip()
            if rec['before_sha256']==rec['after_sha256']:raise RuntimeError('Concealment did not change file')
            if i==6:
                checked(s,'test "$(wc -l < '+q(logfile)+')" -eq 3 && ! grep -E \'"event":"(file_read|file_stage)"\' '+q(logfile))
            else:checked(s,'test ! -s '+q(histfile))
        rec['status']='success';records.append(rec)
        with P.joinpath('ground-truth.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(rec,ensure_ascii=False)+'\n')
        print('Action',i,'success',rec['host_start_utc'],rec['host_end_utc'],flush=True)
        time.sleep(3)
    state['phase']='READY FOR MEMORY CAPTURE'
    state['ready_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    verification=checked(s,'hostname; date -u --iso-8601=ns; tmux list-sessions; ps -eo pid,ppid,lstart,args | grep -E "[p]eer.py listen|[b]ash --noprofile --rcfile"; ss -Htnp state established \'( sport = :18441 or sport = :22 )\'; stat -c "%n size=%s inode=%i mtime=%y" '+q(logfile)+' '+q(histfile))
    shell('printf "\\nREADY FOR MEMORY CAPTURE\\n"')
    # This is only a live check, permanently excluded from model inputs.
    checked(w,'screen -S '+q(session)+' -p 0 -X hardcopy '+q(remote+'/live-terminal-check.txt'))
    P.joinpath('live-verification.txt').write_text(verification,encoding='utf-8')
    print(verification,flush=True)
    print('READY FOR MEMORY CAPTURE -- STOP; NO MEMORY CAPTURE OR EVIDENCE EXPORT PERFORMED',flush=True)
    (B/'run-state.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
    P.joinpath('run-state.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
    P.joinpath('plan.sha256').write_text(hashlib.sha256((B/'experiment_plan.json').read_bytes()).hexdigest(),encoding='ascii')
finally:
    s.close();w.close();j.close()
