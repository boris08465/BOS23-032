import pathlib,json,shlex,time
from sshops import connect,run
B=pathlib.Path(__file__).parent.resolve();state=json.loads((B/'run-state.json').read_text());R=state['remote'];S=state['session'];q=shlex.quote
assert state['phase']=='preparation'
s,_=connect('server');w,j=connect('workstation')
def check(c,cmd,root=False):
    code,out=run(c,cmd,root);print(out,end='',flush=True)
    if code:raise RuntimeError((code,cmd))
    return out
try:
    check(s,'test ! -s '+q(R+'/demo-journal.jsonl')+' && : > '+q(R+'/bash_history'))
    base='systemd-run --property=User=user --property=Group=user --property=WorkingDirectory=/home/user --setenv=HOME=/home/user --setenv=TERM=xterm-256color --service-type=forking --remain-after-exit --unit='
    check(s,base+q(S+'-shell')+' /bin/tmux new-session -d -s '+q(S)+' '+q('bash --noprofile --rcfile '+q(R+'/bashrc')+' -i'),True)
    check(w,base+q(S+'-ssh')+' /bin/screen -dmS '+q(S)+' bash '+q(R+'/bos41-run-v2.sh'),True)
    time.sleep(1)
    check(w,'screen -S '+q(S)+' -p 0 -X hardcopy '+q(R+'/setup-terminal.txt'))
    text=check(w,'cat '+q(R+'/setup-terminal.txt'))
    assert 'password:' in text.lower(),text
    check(w,'screen -S '+q(S)+' -p 0 -X stuff '+q('<REDACTED_LAB_PASSWORD>\n'))
    time.sleep(1)
    check(s,'tmux list-clients -t '+q(S)+'; tmux capture-pane -p -t '+q(S))
finally:s.close();w.close();j.close()
time.sleep(2)
s,_=connect('server');w,j=connect('workstation')
try:
    check(s,'systemctl is-active '+q(S+'-shell')+'; tmux list-clients -t '+q(S))
    check(w,'systemctl is-active '+q(S+'-ssh')+'; screen -ls')
finally:s.close();w.close();j.close()
state['session_persistence']='transient systemd units as user; survives SSH control logout'
(B/'run-state.json').write_text(json.dumps(state,indent=2))
print('PERSISTENCE VERIFIED AFTER CONTROL SSH LOGOUT')
