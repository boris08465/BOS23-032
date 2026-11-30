"""Future response decoder; developed AFTER primary series, never retroactively primary."""
import json
def decode(content):
    text=content.strip()
    if text.startswith('```'):
        lines=text.splitlines()
        if len(lines)<3 or lines[-1].strip()!='```':raise ValueError('Incomplete JSON fence')
        text='\n'.join(lines[1:-1])
    obj=json.loads(text);wrapped=isinstance(obj,list)
    if wrapped:obj={'events':obj}
    if not isinstance(obj,dict) or not isinstance(obj.get('events'),list):raise ValueError('Expected object with events or top-level event array')
    for event in obj['events']:
        if not isinstance(event,dict) or not isinstance(event.get('operation'),str) or not isinstance(event.get('object'),str) or not isinstance(event.get('evidence_ids'),list):raise ValueError('Malformed event; no guessed field repair')
    return obj,{'lossless_top_level_array_wrapping':wrapped,'event_fields_changed':False}
if __name__=='__main__':
    sample={'operation':'read','object':'/training/a','evidence_ids':['X:1']}
    a,meta=decode(json.dumps([sample]));assert a=={'events':[sample]} and meta['lossless_top_level_array_wrapping']
    a,meta=decode(json.dumps({'events':[sample]}));assert a=={'events':[sample]} and not meta['lossless_top_level_array_wrapping']
    for bad in ['{broken}',json.dumps([{'operation':'read'}])]:
        try:decode(bad)
        except ValueError:pass
        else:raise AssertionError('Malformed data silently repaired')
    print('Future decoder lossless array/object and malformed-input controls passed; not primary-series validation')
