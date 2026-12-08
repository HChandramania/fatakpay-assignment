"""Selected Phase 10 local models; no downloads during conversation inference."""
from functools import lru_cache
from pathlib import Path
import os

NLI_THRESHOLDS = dict(verification_request=.8, verification_response=.8,
    verification_acceptance=.8, verification_failure=.8,
    customer_specific_financial_disclosure=.65, generic_financial_discussion=.5)


@lru_cache(maxsize=1)
def local_models(checkpoint_setting='',tokenizer_setting='',cache_setting=''):
    # Explicit setup downloads public weights separately; private inference is offline.
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    import torch
    from detoxify import Detoxify
    from src.ml_nli_phase10 import load_model
    torch.set_num_threads(2)
    checkpoint = Path(checkpoint_setting or os.environ.get('APP_DETOXIFY_CHECKPOINT',
        str(Path(torch.hub.get_dir())/'checkpoints/toxic_original-c1212f89.ckpt')))
    if not checkpoint.is_file():
        raise ValueError('DETOXIFY_CHECKPOINT_NOT_PROVISIONED')
    tokenizer_path=Path(tokenizer_setting or os.environ.get('APP_DETOXIFY_HF_PATH',str(Path.home()/'.cache/huggingface/hub/models--bert-base-uncased/snapshots/86b5e0934494bd15c9632b12f734a8a67f723594')))
    if not tokenizer_path.is_dir():
        raise ValueError('DETOXIFY_TOKENIZER_NOT_PROVISIONED')
    return Detoxify('original', checkpoint=str(checkpoint), device='cpu'), load_model(
        local_files_only=True, cache_dir=cache_setting or os.environ.get('APP_NLI_CACHE','results/private/phase10_hf_cache'))


def combine_local(call, toxicity_scores, nli_result):
    result = nli_result
    for endpoint, role in [('agent_profanity','Agent'),('customer_profanity','Customer')]:
        ids = [i for i, turn in enumerate(call)
               if turn['speaker']==role and toxicity_scores[i]['toxicity'] >= .5]
        result['labels'][endpoint] = 'present' if ids else 'absent'
        result['evidence'][endpoint] = ids
    return result


def predict(call,env=None):
    from src.ml_nli_phase10 import predict as nli_predict
    config=env or {}
    toxicity, nli = local_models(config.get('APP_DETOXIFY_CHECKPOINT',''),config.get('APP_DETOXIFY_HF_PATH',''),config.get('APP_NLI_CACHE',''))
    values = toxicity.predict([turn['text'] for turn in call])
    scores = [{'toxicity':float(x)} for x in values['toxicity']]
    return combine_local(call, scores, nli_predict(call,nli,NLI_THRESHOLDS))
