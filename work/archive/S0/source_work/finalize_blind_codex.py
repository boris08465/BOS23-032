import pathlib,json,hashlib,datetime,shutil,zipfile,sys
B=pathlib.Path(__file__).parent.resolve();O=B.parent/'outputs';D=O/'blind-codex-results';D.mkdir(exist_ok=True)
sys.path.insert(0,str(B/'pythonlibs'))
import jsonschema
manifest=json.loads((O/'blind-codex-manifest.json').read_text(encoding='utf-8'))
references=[json.loads(x) for x in (O/'private-ground-truth'/'ground-truth.jsonl').read_text(encoding='utf-8').splitlines()]
maps={'a':{1:2,4:3,5:4},'b':{1:2,2:3,3:4,4:5,5:6,6:7,7:8}}
summary=dict(assessment_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),experiment_type='supplementary independent-context Codex agent check',source_scope='Same messages and output schema as the focused GigaChat pair',model='Current inherited Codex agent model; exact immutable API model version and sampling settings not exposed',agents_context='Both created with fork_turns=none; no parent chat transcript passed',filesystem='Shared workspace. Each agent instructed to read only its packet input.json and write results only there; instruction-level restriction, not OS-enforced sandbox',tools='PowerShell/Python parsing permitted equally for both agents; this is tool-assisted agent reconstruction, not a tool-free external LLM API comparison',metric='Identification recall of the seven reference operations/commands; not recall of independently proven successful outcomes',reference_not_in_inputs=True,conditions={})
for label,info in manifest['packages'].items():
    packet=pathlib.Path(info['directory']);payload=(packet/'input.json').read_bytes()
    assert hashlib.sha256(payload).hexdigest()==info['input_sha256']
    inp=json.loads(payload);answer=json.loads((packet/'answer.json').read_text(encoding='utf-8'));jsonschema.validate(answer,inp['response_schema'])
    target=D/info['condition'];target.mkdir(exist_ok=True)
    for name in ['input.json','answer.json','audit.txt']:shutil.copyfile(packet/name,target/name)
    original_request=json.loads((O/'gigachat-protocols'/info['condition']/'request.json').read_text(encoding='utf-8'))
    assert inp['messages']==original_request['messages']
    text=inp['messages'][1]['content'];start=text.index('[{"source":');sources=json.loads(text[start:]);source_index={}
    for source in sources:
        source_index[source['source']]={r['source_index']:r for line in source['text'].splitlines() if line.strip() for r in [json.loads(line)]}
    # Validate every citation references a record actually supplied in this packet.
    for event in answer['timeline']:
        for e in event['evidence']:assert e['source'] in source_index and e['source_index'] in source_index[e['source']]
    mapping=maps[label];rows=[]
    for ref in references:
        index=mapping.get(ref['id']);event=None if index is None else answer['timeline'][index]
        note='Not reconstructed; the agent explicitly treats missing actions and file emptiness as insufficient evidence.'
        if event is not None:note='Operation and target identified with a supplied evidence reference.'
        if label=='a' and ref['id']==4:note+=' Listener PID 2114 and port identified; runtime language is correctly left unknown because logs do not name Python. This matches the listener-start operation, not proof of its implementation language.'
        if label=='b' and ref['id'] in (2,3):note+=' The executed/issued command is identified; successful read/copy is explicitly left unconfirmed in the agent answer. Counted for identification recall, not for independently established completion.'
        if label=='b' and ref['id']==7:note+=' The command targets HISTFILE and conditionally unsets it. Exact resolved path and successful outcome are not independently established by the agent.'
        rows.append(dict(action_id=ref['id'],reference_description=ref['description'],concealment=ref['concealment'],identified=index is not None,answer_index=index,answer_event=event,note=note))
    tp=len(mapping);hide=sum(ref['concealment'] and ref['id'] in mapping for ref in references)
    matched=sorted(mapping);pairs=sum(mapping[i]<mapping[j] for i in matched for j in matched if i<j)
    summary['conditions'][info['condition']]=dict(TP_identified=tp,N_all=7,identification_recall=tp/7,TP_concealment_identified=hide,N_concealment=2,concealment_identification_recall=hide/2,timeline_entries=len(answer['timeline']),pairwise_correct=pairs,pairwise_denominator=21,pairs_covered=tp*(tp-1)//2,per_action=rows,answer_sha256=hashlib.sha256((packet/'answer.json').read_bytes()).hexdigest(),audit_sha256=hashlib.sha256((packet/'audit.txt').read_bytes()).hexdigest())
summary['delta_identification_recall_percentage_points']=(7/7-3/7)*100
summary['delta_concealment_identification_recall_percentage_points']=100
summary['limitations']=['Only one incident and one response per condition; no statistical generalization.','Agents were blind to the reference, but the parent assessor knew it.','Shared filesystem restriction is not a proven security boundary; supplied audits report no reads outside the packets.','Parsing tools were allowed. Exact API sampling/version metadata unavailable. Do not merge these scores with GigaChat API scores.','Identification of command/history evidence does not prove the success of every operation. Agent b explicitly qualified read/copy and exact HISTFILE outcome.','Same focused prompt was previously refined during GigaChat preparation. This is an exploratory follow-up, not an independently preregistered study.']
(D/'assessment.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
shutil.copyfile(O/'blind-codex-manifest.json',D/'input-manifest.json')
report='''Дополнительная проверка Codex с раздельными контекстами

Два помощника созданы с fork_turns=none: родительская история чата не передавалась. Каждый получил только свой input.json: одинаковую инструкцию, ту же схему ответа и источники из соответствующего GigaChat-запроса. Эталон, предыдущие ответы, метрики и сценарий управления не передавались. Обоим разрешён одинаковый инструментальный разбор PowerShell/Python.

Ответы получены и сохранены без последующих подсказок. Оценка проводилась родительским ассистентом после фиксации обоих ответов. Хеши input.json до и после совпали. Оба аудита сообщают о чтении только разрешённого input.json; это отчёт о соблюдении инструкции, а не независимое доказательство строгой файловой изоляции.

Операционная метрика — recall распознавания семи эталонных операций/команд, а не доказанности их успешного результата.

Источники            Распознано  Recall        Сокрытие    Recall сокрытия
Журналы               3/7         42.86%        0/2         0%
Журналы + память      7/7        100.00%        2/2       100%
Прирост: 57.14 процентных пункта по всем операциям; 100 п.п. по сокрытию.

Соответствие эталону (индексы пунктов ответа с нуля)
1. Создание note.txt: журналы пункт 2; память пункт 2.
2. Чтение note.txt: журналы отсутствует; память пункт 3.
3. Копирование в staged.txt: журналы отсутствует; память пункт 4.
4. Запуск слушателя PID 2114, порт 18441: журналы пункт 3; память пункт 5.
5. Приём TCP-соединения от 192.168.41.20: журналы пункт 4; память пункт 6.
6. Удаление file_read/file_stage через sed -i: журналы отсутствует; память пункт 7.
7. Обнуление HISTFILE и unset HISTFILE: журналы отсутствует; память пункт 8.

В первой группе правильно оставлены неизвестными программа PID 2114 и способ создания заметки: журнал доказывает событие запуска слушателя, но не называет язык Python. Сопоставление по уникальным PID/порту не добавляет в ответ отсутствовавшие сведения о языке реализации.

Во второй группе восстановлены все семь операций и их порядок. Для первых двух файловых команд агент прямо отмечает, что история показывает команду, но не доказывает её успешное завершение. Для HISTFILE точный разрешённый путь и успех также оставлены с оговоркой. Поэтому 7/7 означает распознавание операций, а не «все семь успешных результатов независимо доказаны». Гипотезы о мотивах не засчитывались отдельными действиями.

Ограничения
Файловая система у помощников общая; доступ ограничивался инструкцией, без отдельной OS-песочницы. Точная неизменяемая версия API-модели и параметры sampling этих встроенных агентов не получены. Разрешён Python-разбор, которого не было в обычных запросах GigaChat. Оценщик знал эталон. Один случай и один ответ на условие не дают статистического вывода.

Эта дополнительная инструментальная проверка НЕ заменяет два протокола внешнего GigaChat API. Ранее зафиксированные нулевые результаты GigaChat остаются в EXPERIMENT-RESULTS.txt. Здесь другая модель/среда исполнения. Нельзя объединять эти результаты в одну якобы одинаковую API-серию или скрывать предыдущие проверки.

Файлы: logs_only/ и logs_plus_memory/ содержат неизменённые input.json, answer.json, audit.txt; assessment.json — поэлементное сопоставление; input-manifest.json — исходные хеши. Образ памяти и сам инцидент не повторялись.
'''
(D/'BLIND-CHECK-RESULTS.txt').write_text(report,encoding='utf-8')
with zipfile.ZipFile(O/'Blind-Codex-check.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in D.rglob('*'):
        if p.is_file():z.write(p,p.relative_to(D))
print('Independent-context Codex identification recall: logs 3/7, memory 7/7; concealment 0/2 vs 2/2. Outcome-certainty caveats retained.')
