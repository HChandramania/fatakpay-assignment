"""Download public pretrained resources explicitly; never reads conversations."""
from pathlib import Path
import os


def main():
    # Setup is separate from the inference path and needs an Internet connection.
    for key in ('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE'):
        os.environ.pop(key,None)
    from detoxify import Detoxify
    from huggingface_hub import snapshot_download
    from src.ml_nli_phase10 import load_model
    snapshot_download('bert-base-uncased',revision='86b5e0934494bd15c9632b12f734a8a67f723594',
        allow_patterns=['config.json','tokenizer_config.json','tokenizer.json','vocab.txt'])
    Detoxify('original',device='cpu')
    load_model(cache_dir=os.environ.get('APP_NLI_CACHE','results/private/phase10_hf_cache'))
    print('Public Detoxify/BERT/NLI resources provisioned. No conversations read or transmitted.')


if __name__=='__main__':main()
