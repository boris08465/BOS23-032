import pathlib,json,shlex,time
from sshops import connect,run
B=pathlib.Path(__file__).parent.resolve();state=json.loads((B/'run-state.json').read_text());R=state['remote'];S=state['session'];q=shlex.quote
s,_=connect('server');w,j=connect('workstation')
def check(c,cmd,root=False):
    code,out=run(c,cmd,root)
    if code:raise RuntimeError((code,out,cmd))
    return out
try:
    wf=w.open_sftp()
    with wf.open(R+'/control-input.txt','w') as f:f.write('printf \'TRANSPORT_OK value=%s\\n\' "$BOS41_DIR"\n')
    check(w,'screen -S '+q(S)+' -p 0 -X readbuf '+q(R+'/control-input.txt'))
    check(w,'screen -S '+q(S)+' -p 0 -X paste .')
    time.sleep(.5)
    pane=check(s,'tmux capture-pane -p -S -100 -t '+q(S))
    print(pane)
    assert 'TRANSPORT_OK value='+R in pane
    assert not check(s,'cat '+q(R+'/demo-journal.jsonl')).strip()
    assert check(s,'test ! -e '+q(R+'/note.txt'))==''
    deviation=dict(run=state,classification='aborted pilot before first successful incident action',reason='screen stuff expanded variables and escape sequences; attempt to write /note.txt denied; no intended incident file created; buffer transport validated afterward',exclude_from_model=True)
    P=B.parent/'outputs'/'private-ground-truth';(P/'aborted-pilot.json').write_text(json.dumps(deviation,ensure_ascii=False,indent=2),encoding='utf-8')
    check(w,'systemctl stop '+q(S+'-ssh.service'),True)
    check(s,'systemctl stop '+q(S+'-shell.service'),True)
finally:s.close();w.close();j.close()
(B/'run-state.json').rename(B/'aborted-run-state.json')
print('TRANSPORT VALIDATED; ABORTED PILOT PRESERVED; NO REBOOT')
