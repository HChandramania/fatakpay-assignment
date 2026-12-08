"""Public pretrained resource provisioning, separate from conversation inference."""
from __future__ import annotations

import hashlib
from pathlib import Path
from threading import Lock
from typing import Mapping

from streamlit import cache_resource

BERT_ID = 'bert-base-uncased'
BERT_REVISION = '86b5e0934494bd15c9632b12f734a8a67f723594'
CHECKPOINT_URL = 'https://github.com/unitaryai/detoxify/releases/download/v0.1-alpha/toxic_original-c1212f89.ckpt'
CHECKPOINT_HASH_PREFIX = 'c1212f89'
_provision_lock = Lock()


def cache_root(env: Mapping[str, str]) -> Path:
    return Path(env.get('APP_MODEL_CACHE', '~/.cache/fatakpay-assignment')).expanduser().resolve()


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _snapshot(repo: str, revision: str, cache: Path, required: tuple[str, ...],
              patterns: list[str], allow_download: bool) -> Path:
    from huggingface_hub import snapshot_download
    from huggingface_hub.errors import LocalEntryNotFoundError
    kwargs = dict(repo_id=repo, revision=revision, cache_dir=str(cache), token=False)
    try:
        path = Path(snapshot_download(**kwargs, local_files_only=True))
        if all((path / name).is_file() for name in required):
            return path
    except LocalEntryNotFoundError:
        pass
    if not allow_download:
        raise ValueError('PUBLIC_MODEL_PROVISIONING_DISABLED')
    path = Path(snapshot_download(**kwargs, allow_patterns=patterns))
    if not all((path / name).is_file() for name in required):
        raise ValueError('PUBLIC_MODEL_FILES_INCOMPLETE')
    return path


def provision(kind: str, env: Mapping[str, str]) -> tuple[str, ...]:
    """Download only fixed public resources, and only with operator authorization."""
    root = cache_root(env)
    allow_download = env.get('APP_PROVISION_PUBLIC_MODELS', 'false').casefold() == 'true'
    with _provision_lock:
        if kind == 'toxicity':
            checkpoint = Path(env.get('APP_DETOXIFY_CHECKPOINT', str(root / 'checkpoints/toxic_original-c1212f89.ckpt'))).expanduser()
            if not checkpoint.is_file():
                if not allow_download:
                    raise ValueError('PUBLIC_MODEL_PROVISIONING_DISABLED')
                import torch
                checkpoint.parent.mkdir(parents=True, exist_ok=True)
                temporary = checkpoint.with_suffix('.download')
                torch.hub.download_url_to_file(CHECKPOINT_URL, str(temporary),
                                              hash_prefix=CHECKPOINT_HASH_PREFIX, progress=False)
                temporary.replace(checkpoint)
            # Checksums are checked once by the cached loader, not on every utterance.
            tokenizer_override = env.get('APP_DETOXIFY_HF_PATH')
            tokenizer = Path(tokenizer_override).expanduser() if tokenizer_override else _snapshot(
                BERT_ID, BERT_REVISION, root / 'huggingface', ('config.json', 'vocab.txt'),
                ['config.json', 'tokenizer_config.json', 'tokenizer.json', 'vocab.txt', 'LICENSE', 'README.md'], allow_download)
            if not (tokenizer / 'config.json').is_file() or not (tokenizer / 'vocab.txt').is_file():
                raise ValueError('PUBLIC_TOKENIZER_FILES_INCOMPLETE')
            return str(checkpoint.resolve()), str(tokenizer.resolve())
        if kind == 'nli':
            from src.ml_nli_phase10 import MODEL_ID, MODEL_REVISION
            cache = Path(env.get('APP_NLI_CACHE', str(root / 'huggingface'))).expanduser().resolve()
            path = _snapshot(MODEL_ID, MODEL_REVISION, cache, ('config.json', 'model.safetensors', 'spm.model'),
                ['config.json', 'model.safetensors', 'tokenizer*', 'special_tokens_map.json',
                 'spm.model', 'added_tokens.json', 'LICENSE', 'README.md'], allow_download)
            if not any((path / name).is_file() for name in ('tokenizer.json', 'spm.model')):
                raise ValueError('PUBLIC_TOKENIZER_FILES_INCOMPLETE')
            return (str(cache),)
    raise ValueError('UNKNOWN_PUBLIC_MODEL')


@cache_resource(show_spinner=False, max_entries=1)
def toxicity_model(checkpoint: str, tokenizer: str):
    """Use the original Detoxify prediction method with an entirely local loader."""
    import torch
    from detoxify import Detoxify
    from transformers import BertConfig, BertForSequenceClassification, BertTokenizer

    if not _digest(Path(checkpoint)).startswith(CHECKPOINT_HASH_PREFIX):
        raise ValueError('PUBLIC_CHECKPOINT_HASH_MISMATCH')
    torch.set_num_threads(2)

    class OfflineDetoxify(Detoxify):
        def __init__(self):
            loaded = torch.load(checkpoint, map_location='cpu', weights_only=True)
            arch = loaded['config']['arch']['args']
            if arch != dict(num_classes=6, model_type=BERT_ID,
                            model_name='BertForSequenceClassification', tokenizer_name='BertTokenizer'):
                raise ValueError('PUBLIC_CHECKPOINT_ARCHITECTURE_MISMATCH')
            config = BertConfig.from_pretrained(tokenizer, num_labels=6, local_files_only=True)
            self.model = BertForSequenceClassification.from_pretrained(
                None, config=config, state_dict=loaded['state_dict'], local_files_only=True)
            self.tokenizer = BertTokenizer.from_pretrained(tokenizer, local_files_only=True)
            aliases = dict(toxic='toxicity', identity_hate='identity_attack', severe_toxic='severe_toxicity')
            self.class_names = [aliases.get(name, name) for name in loaded['config']['dataset']['args']['classes']]
            self.device = 'cpu'
            self.model.to('cpu').eval()

    return OfflineDetoxify()


@cache_resource(show_spinner=False, max_entries=1)
def nli_model(cache: str):
    from src.ml_nli_phase10 import load_model
    return load_model(local_files_only=True, cache_dir=cache)
