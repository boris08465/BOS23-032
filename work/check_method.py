import sys,pathlib,json,datetime,hashlib
from remote import P
sys.path.insert(0,str(P/'work/scripts'));from analyzer import normalize,rules,verify
from evaluate import score
# Synthetic unit controls check semantic rejection and zero denominators, not incident results.
packet={'context':{'history_path':'/case/history'},'sources':[{'id':'X','kind':'journal','name':'synthetic.json','rows':[{'operation':'read','object':'/case/a','time':'2020-01-01T00:00:00Z'}]}]}
e=normalize(packet)
bad={'events':[{'operation':'delete','object':'/case/a','status':'result_confirmed','evidence_ids':['X:1']},{'operation':'read','object':'/case/a','status':'result_confirmed','evidence_ids':['X:999']},{'operation':'read','object':'/case/a','status':'result_confirmed','evidence_ids':['X:1']}]}
v=verify(bad,packet,e);assert len(v['verification']['rejected'])==2 and v['events'][0]['status']=='command_detected'
t=[{'operation':'read','object':'/case/a','concealment':True,'guest_start':'2020-01-01T00:00:00Z','guest_end':'2020-01-01T00:00:01Z'}]
r=score({'events':[]},t,set());assert r['precision'] is None and r['order_accuracy'] is None and r['point_time_median_abs_error_seconds'] is None
r=score({'events':[dict(v['events'][0],status='result_confirmed')]},t,set());assert r['recall']==1 and r['confirmed_recall']==0 and r['unsupported_confirmation_n']==1
out={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'synthetic_controls_passed':True,'verifier_control':v,'outcome_evaluation_clarification':'All methods use the same frozen independent-state rule support when scoring claimed result confirmation. Raw M2 assertions are preserved; unsupported result claims counted separately. Clarification made after S1 execution but before any new model answers or held-out metrics were inspected. Original freeze retained.','evaluator_sha256':hashlib.sha256((P/'work/evaluate.py').read_bytes()).hexdigest()}
(P/'work/protocols/evaluation-clarification-and-controls.json').write_text(json.dumps(out,indent=2),encoding='utf-8');print('Semantic verifier and metric controls passed')
