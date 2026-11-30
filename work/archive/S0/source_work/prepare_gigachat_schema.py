def bounded_schema():
    s = lambda n: {'type': 'string', 'maxLength': n}
    evidence = {'type': 'object', 'properties': {'source': s(100), 'source_index': {'type': 'integer', 'minimum': 0}}, 'required': ['source', 'source_index'], 'additionalProperties': False}
    fields = {'time': s(80), 'host': s(80), 'action': s(150), 'object': s(160), 'evidence': {'type': 'array', 'maxItems': 2, 'items': evidence}, 'confidence': {'type': 'number', 'minimum': 0, 'maximum': 1}}
    event = {'type': 'object', 'properties': fields, 'required': list(fields), 'additionalProperties': False}
    fields = {'timeline': {'type': 'array', 'maxItems': 30, 'items': event}, 'hypotheses': {'type': 'array', 'maxItems': 5, 'items': s(200)}, 'limitations': {'type': 'array', 'maxItems': 5, 'items': s(200)}}
    return {'type': 'object', 'properties': fields, 'required': list(fields), 'additionalProperties': False}
