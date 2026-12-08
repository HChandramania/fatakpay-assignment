"""Local rules/ML command; writes private findings without printing conversation content."""
import argparse
import json
from pathlib import Path
import joblib
from src.annotations import atomic_json
from src.detection import rules
from src.ml import predict


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('--method',choices=('rules','ml'),default='rules')
    parser.add_argument('--output',type=Path,default=Path('results/private/analysis.json'))
    args=parser.parse_args()
    if not args.output.resolve().is_relative_to(Path('results/private').resolve()):
        raise ValueError('PRIVATE_OUTPUT_REQUIRED')
    if args.input.stat().st_size>2_000_000:
        raise ValueError('INPUT_TOO_LARGE')
    call=json.loads(args.input.read_text(encoding='utf-8-sig'))
    result=rules(call) if args.method=='rules' else predict(call,joblib.load('models/weak_tfidf_v2.joblib'))
    atomic_json(args.output,result)
    print(json.dumps({'method':args.method,'labels':result['labels']}))


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,KeyError,TypeError):
        raise SystemExit('Analysis failed; validate local input/model/output configuration.') from None
