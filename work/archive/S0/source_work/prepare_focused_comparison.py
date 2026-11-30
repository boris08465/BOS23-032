import pathlib,json,hashlib,datetime,shutil
from gigachat_client import token,api
B=pathlib.Path(__file__).parent.resolve();O=B.parent/'outputs';D=O/'gigachat-protocols'
# Preserve the completed first Pro pair and its zero-recall result before prompt revision.
archive=O/'gigachat-pro-comparison-broad-prompt'
assert not archive.exists()
shutil.move(str(D),str(archive))
ref=[json.loads(x) for x in (O/'private-ground-truth'/'ground-truth.jsonl').read_text(encoding='utf-8').splitlines()]
assessment=dict(label='completed Pro pair with broad chronology prompt',conditions={})
for condition in ['logs_only','logs_plus_memory']:
    a=json.loads((archive/condition/'answer.json').read_text(encoding='utf-8'))
    assessment['conditions'][condition]=dict(recall_all=0,TP_all=0,N_all=7,recall_concealment=0,TP_concealment=0,N_concealment=2,timeline_entries=len(a['timeline']),rationale='Manual review: only SSH authentication, sessions and preparation systemd events; none of the seven reference operations is described. Starting bos41 shell service is preparation, not the incident Python listener.',per_action=[dict(id=r['id'],description=r['description'],concealment=r['concealment'],recovered=False,answer_indices=[]) for r in ref])
(archive/'assessment.json').write_text(json.dumps(assessment,ensure_ascii=False,indent=2),encoding='utf-8')
D.mkdir();shutil.copytree(archive/'readable-sources',D/'readable-sources')
pre=json.loads((archive/'preflight.json').read_text(encoding='utf-8'));pre['comparison_label']='exploratory focused-incident prompt, after broad-prompt zero-recall result';pre['prior_completed_comparison']='gigachat-pro-comparison-broad-prompt';pre['frozen_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
extra='\n\nЦель — хронология значимых действий учебного инцидента в пределах указанного окна, а не перечень всех строк журнала. Приоритет: операции с файлами, запуск и поведение процессов, установление сетевых соединений, изменение журналов или истории команд, если такие действия доказаны источниками. Авторизацию SSH, открытие/закрытие сеансов, запуск служебных scope, настройку оболочки и проверочные команды объединяй кратко как фон; не заполняй ими весь ответ. Сопоставь сведения ВСЕХ предоставленных файлов перед формированием хронологии. Не придумывай отсутствующие действия, не угадывай их число; если нет доказательств, прямо укажи пробел. Пустой файл сам по себе не доказывает преднамеренную очистку. Названия конкретных целевых файлов и правильная последовательность заранее не заданы.'
access=token()
for condition in ['logs_only','logs_plus_memory']:
    request=json.loads((archive/condition/'request.json').read_text(encoding='utf-8'))
    request['messages'][0]['content']+=extra
    folder=D/condition;folder.mkdir()
    counts,raw,_=api(access,'tokens/count',dict(model=pre['model'],input=[m['content'] for m in request['messages']]))
    n=sum(x['tokens'] for x in (counts if isinstance(counts,list) else counts['data']))
    assert n+request['max_tokens']+4096<128000
    (folder/'tokens-count.json').write_bytes(raw)
    (folder/'request.json').write_text(json.dumps(request,ensure_ascii=False,indent=2),encoding='utf-8')
    pre['conditions'][condition]['sha256']=hashlib.sha256((folder/'request.json').read_bytes()).hexdigest();pre['conditions'][condition]['input_tokens']=n
    print(condition,n,'tokens, focused prompt',flush=True)
pre['limitations']+=' A completed broad-prompt Pro comparison scored 0/7 in both conditions; it is retained and reported. This focused comparison changes only the common system instruction after inspecting that earlier result. It is exploratory, not an independent confirmatory experiment.'
(D/'preflight.json').write_text(json.dumps(pre,ensure_ascii=False,indent=2),encoding='utf-8')
print('First completed comparison retained with its zero scores. Focused pair prepared, no reference data sent.')
