from copy import deepcopy
import json
import pytest
from src.llm_release import adapt,infer,OutputFailure,response_schema
from src.llm_runtime import Settings
from src.detection_v3 import rules
from src.synthetic_challenges import challenges
from src.partition import digest


def provider_value(call):
    r=rules(call);r.pop('ambiguity_reasons');r['events'].pop('ambiguous')
    for spans in r['event_spans'].values():
        for s in spans:
            i=s['utterance_id'];quote=call[i]['text'][s['start']:s['end']];s.clear();s.update(utterance_id=i,quote=quote)
    for t in r['events']['verification_completion']:
        s=t.pop('acceptance_span');t['acceptance_quote']=call[t['completion_id']]['text'][s[0]:s[1]]
    r['explanations']={e:'Synthetic evidence supports this conclusion.' for e in r['labels']}
    return r


def test_derive_only_redundant_fields_and_explanation_references():
    c=challenges()[2]['call'];v=provider_value(c);result=adapt(v,c)
    assert result['labels']['agent_profanity']=='present'
    assert result['explanations']['customer_profanity']['utterance_ids']==[]
    assert result['explanations']['agent_profanity']['utterance_ids']==[0]
    assert 'ambiguity_reasons' not in response_schema()['properties']


def test_punctuation_anchor_keeps_same_grounded_acceptance():
    c=challenges()[5]['call'];v=provider_value(c)
    v['events']['verification_completion'][0]['acceptance_quote']='Thank you.'
    v['event_spans']['verification_completion'][0]['quote']='Thank you.'
    r=adapt(v,c);assert r['labels']['privacy_violation']=='absent'
    assert r['events']['verification_completion'][0]['acceptance_span']==[0,9]


def test_substantive_wrong_speaker_and_false_privacy_still_fail():
    c=challenges()[1]['call'];v=provider_value(c);v['evidence']['agent_profanity']=[0];v['labels']['agent_profanity']='present'
    with pytest.raises(OutputFailure):adapt(v,c)
    c=challenges()[3]['call'];v=provider_value(c);v['labels']['privacy_violation']='absent';v['evidence']['privacy_violation']=[]
    with pytest.raises(OutputFailure,match='LABEL_TEMPORAL'):adapt(v,c)


def test_bounded_feedback_retry_reports_exact_error_and_accumulated_usage():
    c=challenges()[2]['call'];good=provider_value(c);bad=deepcopy(good);bad['explanations']['agent_profanity']=''
    s=Settings.from_env(dict(LLM_PROVIDER='groq',LLM_MODEL='synthetic',LLM_API_KEY='synthetic',LLM_EXTERNAL_ENABLED='true',LLM_MAX_RETRIES='1'))
    p=dict(owner_authorized=True,deidentification_reviewed=True,provider='groq',model='synthetic',base_url=s.provider.base_url,approved_payload_sha256=[digest(c)],approved_by='synthetic',reference='synthetic')
    seen=[]
    def transport(settings,method,path,body):
        seen.append(deepcopy(body))
        return {'choices':[{'message':{'content':json.dumps(bad if len(seen)==1 else good)}}],'usage':{'prompt_tokens':10,'completion_tokens':5,'total_tokens':15}}
    r=infer(c,s,p,transport)
    assert r['status']=='ok' and r['attempts']==2 and r['usage']['total_tokens']==30
    assert r['attempt_history'][0]['status']=='validation_error'
    assert 'EXPLANATION' in seen[1]['messages'][-1]['content']
