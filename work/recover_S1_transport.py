"""Recover completed action after a read-only verification pattern failed; never replay it."""
import json,shlex
from remote import P,connect,run
folder=P/'work/private_reference/S1';truth=json.loads((folder/'truth.json').read_text());assert len(truth)==4
plan=json.loads((folder/'plan.json').read_text());c,j=connect('workstation')
try:
    rc,out=run(c,'ss -tn | grep 18451');assert rc==0
    rc,out=run(c,'date -u -d "$(systemctl show bos41-study-S1-client.service -p ExecMainStartTimestamp --value)" +%Y-%m-%dT%H:%M:%S.%N%:z',root=True);assert rc==0
    start=out.strip()
    sf=c.open_sftp();rows=[json.loads(x) for x in sf.open('/home/user/bos41-study/S1/case-journal.jsonl').read().decode().splitlines()];sf.close();record=next(x for x in rows if x.get('operation')=='connect')
    r=dict(plan['actions'][4]);r.update(guest_start=start,guest_end=record['time'],verified_execution='existing TCP connection verified; NOT repeated',timing_limitation='start recovered from transient service timestamp and end from application journal after controller grep erroneously required trailing whitespace; not original pre-execution clock interval')
    truth.append(r);(folder/'truth.json').write_text(json.dumps(truth,indent=2))
    (folder/'transport-recovery.json').write_text(json.dumps({'completed_actions_not_replayed':5,'failure':'missing workstation tmux handled using preinstalled screen; TCP grep trailing-whitespace error corrected','actual_client_creations':1,'timing_recovery':r},indent=2))
    print('Recovered completed connection without replay',start,record['time'])
finally:c.close();j.close()
