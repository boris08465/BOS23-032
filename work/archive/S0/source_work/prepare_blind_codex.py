import pathlib,json,hashlib,uuid,datetime
B=pathlib.Path(__file__).parent.resolve();O=B.parent/'outputs';P=B/'blind-evaluation';P.mkdir(exist_ok=True)
base=O/'gigachat-protocols';manifest={'prepared_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'isolation':'fresh subagent contexts with fork_turns=none; shared filesystem, instruction-level file restriction','packages':{}}
for label,condition in [('a','logs_only'),('b','logs_plus_memory')]:
    request=json.loads((base/condition/'request.json').read_text(encoding='utf-8'))
    folder=P/('packet-'+uuid.uuid4().hex[:12]);folder.mkdir()
    message=dict(messages=request['messages'],response_schema=request['response_format']['schema'])
    payload=json.dumps(message,ensure_ascii=False,indent=2)
    (folder/'input.json').write_text(payload,encoding='utf-8')
    manifest['packages'][label]=dict(condition=condition,directory=str(folder),input_sha256=hashlib.sha256((folder/'input.json').read_bytes()).hexdigest(),same_system_and_user_content_as_api=True)
(O/'blind-codex-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(manifest,ensure_ascii=False,indent=2))
