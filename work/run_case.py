import pathlib,json,datetime,time,shlex,re,sys,subprocess,hashlib
from remote import P,connect,run
name=sys.argv[1];private=P/'work/private_reference'/name;plan=json.loads((private/'plan.json').read_text());base=plan['base'];q=shlex.quote
resume='--resume' in sys.argv
if (private/'state.json').exists() and not resume:raise RuntimeError('Refusing repeat of started case')
s,_=connect('server');w,j=connect('workstation');session='bos41-study-'+name
def check(c,cmd,root=False):
    rc,out=run(c,cmd,root=root,timeout=120)
    if rc:raise RuntimeError(str(rc)+' '+out[-3000:])
    return out
def now(c):return check(c,"date -u +%Y-%m-%dT%H:%M:%S.%N%:z").strip()
def put(c,path,data):
    sf=c.open_sftp()
    with sf.open(path,'w') as f:f.write(data)
    sf.close()
def service(c,unit,command):
    launcher=('/bin/screen -dmS '+q(unit)+' bash -c '+q(command)) if c is w else ('/bin/tmux new-session -d -s '+q(unit)+' '+q(command))
    run(c,'systemctl reset-failed '+q(unit+'.service'),root=True)
    return check(c,'systemd-run --property=User=user --property=Group=user --property=WorkingDirectory=/home/user --setenv=HOME=/home/user --setenv=TERM=xterm --service-type=forking --remain-after-exit --unit='+q(unit)+' '+launcher,True)
def shell(cmd,index):
    token='__DONE__'+str(index)
    line=cmd+(' ' if cmd.endswith('&') else '; ')+f'printf "\\n{token} rc=%s\\n" "$?"\n'
    put(s,base+'/controller-input',line)
    check(s,'tmux load-buffer '+q(base+'/controller-input')+'; tmux paste-buffer -t '+q(session))
    for _ in range(150):
        pane=check(s,'tmux capture-pane -p -J -S -2000 -t '+q(session))
        found=re.search(r'^'+token+r' rc=(\d+)\s*$',pane,re.M)
        if found:
            if found[1]!='0':raise RuntimeError(pane)
            (private/f'action-{index}-terminal.txt').write_text(pane,encoding='utf-8');return
        time.sleep(.2)
    raise TimeoutError(pane)
try:
    assert (P/'outputs/series/C0/raw/linux.pslist.PsList.json').exists(),'Memory extraction preflight required'
    state={'phase':'preparing','case':name};(private/'state.json').write_text(json.dumps(state))
    for host,c in ([] if resume else [('server',s),('workstation',w)]):
        check(c,'test ! -e '+q(base)+' && mkdir -p '+q(base)+' && chmod 700 '+q(base))
        check(c,'rpm -qa > '+q(base+'/baseline.txt')+'; { hostname; uname -a; date -u --iso-8601=ns; timedatectl; ip -br a; free -b; } > '+q(base+'/setup.txt'))
        for file in ['event.py','peer.py']:put(c,base+'/'+file,(P/'work/scripts'/file).read_text())
        check(c,': > '+q(base+'/case-journal.jsonl')+'; : > '+q(base+'/case-history'))
    rc=f'''umask 077
export HISTFILE={q(base+'/case-history')}
export HISTSIZE=10000 HISTFILESIZE=10000 HISTCONTROL=''
HISTTIMEFORMAT='%F %T %z '
set -o history
shopt -s histappend
PROMPT_COMMAND='history -a'
PS1='study> '
cd {q(base)}
'''
    if name=='S3':rc+='unset HISTFILE\n'
    if not resume:
        put(s,base+'/bashrc',rc);service(s,session,'bash --noprofile --rcfile '+q(base+'/bashrc')+' -i')
    if name!='S1' and not resume:
        service(w,session+'-peer',f'python3 {base}/peer.py listen 192.168.41.20 {plan["port"]} {base}/case-journal.jsonl')
    time.sleep(1)
    truth=json.loads((private/'truth.json').read_text()) if resume else []
    start=truth[0]['guest_start'] if truth else now(s)
    for index,a in enumerate(plan['actions'],1):
        if index<=len(truth):continue
        c=w if a['host']=='workstation' else s;r=dict(a);r['guest_start']=now(c);r['host_start']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        (private/f'action-{index}-attempt.json').write_text(json.dumps(r,indent=2))
        if a['host']=='workstation':service(w,session+'-client',a['command'])
        else:shell(a['command'],index)
        time.sleep(.3)
        # Controller verification is private; it never becomes a model input.
        checks={'listen':f"ss -ltn | grep ':{plan['port']}'",'connect':f"ss -tn | grep ':{plan['port']}'",'create':f'test -s {q(a["object"])}','append':f'test -s {q(a["object"])}','copy':f'test -s {q(a["object"])}','archive':f'test -s {q(a["object"])}','rename':f'test -s {q(a["object"])}','delete':f'test ! -e {q(a["object"])}','clear_history':f'test ! -s {q(a["object"])}'}
        if a['operation'] in checks and not (name=='S2' and a['operation']=='connect'):check(c,checks[a['operation']])
        r['guest_end']=now(c);r['host_end']=datetime.datetime.now(datetime.timezone.utc).isoformat();r['verified_execution']='exit_zero_and_private_controller_checks';truth.append(r)
        (private/'truth.json').write_text(json.dumps(truth,ensure_ascii=False,indent=2),encoding='utf-8')
        print(name,'action',index,a['operation'],'complete',flush=True);time.sleep(1)
    state.update(phase='ready_for_capture',window_start=start,window_end=now(s),session=session,base=base)
    (private/'state.json').write_text(json.dumps(state,indent=2))
    print(name,'READY FOR CAPTURE',flush=True)
finally:s.close();w.close();j.close()
