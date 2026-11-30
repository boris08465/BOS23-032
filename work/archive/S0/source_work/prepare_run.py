import pathlib, json, shlex, datetime, time
from sshops import connect,run
B=pathlib.Path(__file__).parent.resolve(); O=B.parent/'outputs'
private=O/'private-ground-truth';private.mkdir(exist_ok=True)
statefile=B/'run-state.json'
if statefile.exists():raise RuntimeError('Run already prepared: do not duplicate')
runid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
session='bos41-main-'+runid
remote='/home/user/bos41-main/'+runid
state=dict(runid=runid,session=session,remote=remote,phase='preparation',capture_vm='alt-server',capture_count=0)
def checked(c,cmd,root=False):
    code,out=run(c,cmd,root)
    print(out,end='',flush=True)
    if code:raise RuntimeError((code,cmd))
    return out
s,_=connect('server');w,j=connect('workstation')
try:
    for c in [s,w]:
        checked(c,'test ! -e '+shlex.quote(remote)+' && mkdir -p '+shlex.quote(remote)+' && chmod 700 '+shlex.quote(remote))
        checked(c,'cp ~/bos41-preflight-20261120/baseline.txt '+shlex.quote(remote+'/baseline.txt')+'; { hostname; uname -a; date -u --iso-8601=ns; timedatectl; ip -br a; free -b; } > '+shlex.quote(remote+'/setup.txt'))
    sf=s.open_sftp();wf=w.open_sftp()
    old=wf.open('/home/user/bos41/run-41.sh').read()
    (private/'previous-run-41.sh').write_bytes(old)
    for f in ['peer.py','event.py']:
        sf.put(str(B/f),remote+'/'+f);sf.chmod(remote+'/'+f,0o600)
    wf.put(str(B/'peer.py'),remote+'/peer.py');wf.chmod(remote+'/peer.py',0o600)
    rc=f'''umask 077
export BOS41_DIR={shlex.quote(remote)}
export HISTFILE="$BOS41_DIR/bash_history"
export HISTTIMEFORMAT='%F %T %z '
export HISTSIZE=10000 HISTFILESIZE=10000 HISTCONTROL=''
set -o history
shopt -s histappend
PROMPT_COMMAND='history -a'
PS1='bos41:user@alt-server:\\w\\$ '
cd "$BOS41_DIR"
printf 'BOS41 dedicated teaching shell; UTC '; date -u --iso-8601=ns
'''
    with sf.open(remote+'/bashrc','w') as f:f.write(rc)
    checked(s,'test -z "$(ss -Htnl sport = :18441)"; : > '+shlex.quote(remote+'/demo-journal.jsonl')+'; : > '+shlex.quote(remote+'/bash_history'))
    service='systemd-run --property=User=user --property=Group=user --property=WorkingDirectory=/home/user --setenv=HOME=/home/user --setenv=TERM=xterm-256color --service-type=forking --remain-after-exit --unit='
    checked(s,service+shlex.quote(session+'-shell')+' /bin/tmux new-session -d -s '+shlex.quote(session)+' '+shlex.quote('bash --noprofile --rcfile '+shlex.quote(remote+'/bashrc')+' -i'),True)
    launcher=f'''#!/bin/bash
set -eu
test "$(id -un)" = user
exec ssh -tt -o StrictHostKeyChecking=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=5 user@192.168.41.10 {shlex.quote('tmux attach-session -t '+session)}
'''
    with wf.open(remote+'/bos41-run-v2.sh','w') as f:f.write(launcher)
    wf.chmod(remote+'/bos41-run-v2.sh',0o700)
    (O/'bos41-run-v2.sh').write_text(launcher,encoding='utf-8',newline='\n')
    checked(w,service+shlex.quote(session+'-ssh')+' /bin/screen -dmS '+shlex.quote(session)+' bash '+shlex.quote(remote+'/bos41-run-v2.sh'),True)
    time.sleep(1)
    checked(w,'screen -S '+shlex.quote(session)+' -p 0 -X hardcopy '+shlex.quote(remote+'/setup-terminal.txt'))
    terminal=checked(w,'cat '+shlex.quote(remote+'/setup-terminal.txt'))
    if 'password:' not in terminal.lower():raise RuntimeError('Expected SSH password prompt, inspect setup terminal')
    checked(w,'screen -S '+shlex.quote(session)+' -p 0 -X stuff '+shlex.quote('<REDACTED_LAB_PASSWORD>\n'))
    time.sleep(1)
    checked(s,'tmux list-clients -t '+shlex.quote(session)+'; tmux capture-pane -p -t '+shlex.quote(session))
    sf.close();wf.close()
    state['session_persistence']='transient systemd units as user; survives SSH control logout'
    statefile.write_text(json.dumps(state,indent=2),encoding='utf-8')
    (private/'predefined-plan.json').write_bytes((B/'experiment_plan.json').read_bytes())
    (private/'run-state.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
    print('PREPARED',json.dumps(state),flush=True)
finally:
    s.close();w.close();j.close()
