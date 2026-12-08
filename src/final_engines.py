"""Selected frozen ML configuration with deployment-specific resource loading."""
import os

NLI_THRESHOLDS = dict(verification_request=.8, verification_response=.8,
    verification_acceptance=.8, verification_failure=.8,
    customer_specific_financial_disclosure=.65, generic_financial_discussion=.5)


def local_models(checkpoint_setting='',tokenizer_setting='',cache_setting=''):
    # Compatibility helper for local tooling; the app loads only requested resources.
    from src.model_resources import provision, toxicity_model, nli_model
    env={k:v for k,v in os.environ.items() if k.startswith('APP_')}
    for key,value in [('APP_DETOXIFY_CHECKPOINT',checkpoint_setting),('APP_DETOXIFY_HF_PATH',tokenizer_setting),('APP_NLI_CACHE',cache_setting)]:
        if value:env[key]=value
    return toxicity_model(*provision('toxicity',env)), nli_model(*provision('nli',env))


def combine_local(call, toxicity_scores, nli_result):
    result = nli_result
    for endpoint, role in [('agent_profanity','Agent'),('customer_profanity','Customer')]:
        ids = [i for i, turn in enumerate(call)
               if turn['speaker']==role and toxicity_scores[i]['toxicity'] >= .5]
        result['labels'][endpoint] = 'present' if ids else 'absent'
        result['evidence'][endpoint] = ids
    return result


def predict(call,env=None,endpoints=None):
    from src.model_resources import provision, toxicity_model, nli_model
    from src.detection_v3 import empty_result
    config=env or {}
    requested=set(endpoints) if endpoints is not None else {'agent_profanity','customer_profanity','privacy_violation'}
    result=empty_result()
    scores=None
    if requested & {'agent_profanity','customer_profanity'}:
        toxicity=toxicity_model(*provision('toxicity',config))
        values=toxicity.predict([turn['text'] for turn in call])
        scores=[{'toxicity':float(x)} for x in values['toxicity']]
    if 'privacy_violation' in requested:
        from src.ml_nli_phase10 import predict as nli_predict
        result=nli_predict(call,nli_model(*provision('nli',config)),NLI_THRESHOLDS)
    if scores is not None:result=combine_local(call,scores,result)
    for endpoint in set(result['labels'])-requested:
        result['labels'][endpoint]='unavailable'
        result['evidence'][endpoint]=[]
    return result
