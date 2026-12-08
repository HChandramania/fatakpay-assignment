"""Privacy-safe deployment audit; never exports learned vocabulary or model bytes."""
from pathlib import Path
from collections import Counter
import json,re,subprocess,hashlib,zipfile,argparse
import joblib
from src.local_settings import configuration
from src.annotations import atomic_json
from scripts.check_public_files import public_path


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--package',action='store_true');parser.add_argument('--phase10',action='store_true');args=parser.parse_args()
    paths=[Path(p) for p in subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z']).decode().split('\0') if p]
    output=Path('output/release/submission_phase10.zip' if args.phase10 else 'output/release/submission_source.zip')
    paths=[p for p in paths if p.suffix!='.zip']
    if any(not public_path(p.as_posix()) for p in paths):raise ValueError('PUBLIC_PATH_NOT_APPROVED')
    secret_values=[v for k,v in configuration().items() if ('KEY' in k or 'SECRET' in k) and len(v)>12]
    findings=Counter()
    for path in paths:
        raw=path.read_bytes()
        if any(s.encode() in raw for s in secret_values):findings['credential_value_matches']+=1
        if path.suffix=='.pdf':
            from pypdf import PdfReader
            extracted='\n'.join(page.extract_text() or '' for page in PdfReader(path).pages)
            if any(s in extracted for s in secret_values):findings['pdf_credential_value_matches']+=1
        if path.suffix in ('.joblib','.pkl','.pickle') or any(x in path.parts for x in ('data','private','models','loan-collection-conversational-data')):findings['forbidden_artifact_paths']+=1
        if path.suffix=='.json':
            value=json.loads(raw)
            def inspect(v):
                if isinstance(v,dict):
                    for k,x in v.items():
                        if k in ('synthetic_records','proposals','annotations','vocabulary_','training_call_ids'):findings['private_or_record_level_json_fields']+=1
                        inspect(x)
                elif isinstance(v,list):
                    for x in v:inspect(x)
            if 'results/public' in path.as_posix():inspect(value)
    models=[]
    frozen=json.loads(Path('results/private/accepted_v3_freeze.json').read_text())['files']
    for path in sorted(Path('models').glob('weak_tfidf*.joblib')):
        if frozen.get(path.as_posix())!=hashlib.sha256(path.read_bytes()).hexdigest():raise ValueError('MODEL_NOT_TRUSTED_FOR_AUDIT')
        artifact=joblib.load(path);word=chars=number=0
        for model in artifact['models'].values():
            if model is None:continue
            for name,vectorizer in model.named_steps['features'].transformer_list:
                n=len(vectorizer.vocabulary_)
                if name=='words':word+=n;number+=sum(bool(re.search(r'\d',term)) for term in vectorizer.vocabulary_)
                else:chars+=n
        models.append({'artifact':path.as_posix(),'bytes':path.stat().st_size,'word_features_summed':word,
            'character_features_summed':chars,'word_features_containing_digits':number,
            'app_requires':path.name=='weak_tfidf_v3.joblib' and not args.phase10,
            'needed_for_baseline_option':path.name=='weak_tfidf_v3.joblib',
            'distribution_approval':'not provided; excluded from all public deployment contents',
            'risk':'Learned vocabulary may retain private names/phrases; digit counts are candidates, not a privacy guarantee.'})
    other_models=[{'artifact':p.as_posix(),'bytes':p.stat().st_size,
        'distribution_approval':'required; excluded from public package',
        'selected_phase10_app_requires':False,
        'risk':'Privately fitted coefficients and serialized encoder; no model contents exported.'}
        for p in Path('models').glob('*.joblib') if not p.name.startswith('weak_tfidf')]
    summary={'public_candidates':len(paths),'findings':dict(findings),'model_artifacts':models,
             'other_learned_models':other_models,
             'private_models_in_package':False,'checks':'Known credential values, artifact paths and record-level fields; not an exhaustive DLP certification.'}
    if findings:raise ValueError('RELEASE_CONTENT_AUDIT_FAILED')
    atomic_json(Path('results/public/phase10_content_audit.json' if args.phase10 else 'results/public/release_content_audit.json'),summary)
    if args.package:
        if output.exists():raise ValueError('RELEASE_ARCHIVE_EXISTS_NO_OVERWRITE')
        output.parent.mkdir(parents=True,exist_ok=True)
        if Path('results/public/phase10_content_audit.json' if args.phase10 else 'results/public/release_content_audit.json') not in paths:paths.append(Path('results/public/phase10_content_audit.json' if args.phase10 else 'results/public/release_content_audit.json'))
        with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
            for path in paths:z.write(path,path.as_posix())
        with zipfile.ZipFile(output) as z:
            assert not any(x.endswith(('.joblib','.pkl','.env','secrets.toml')) or '/private/' in x for x in z.namelist())
        atomic_json(Path('results/private/phase10_archive_manifest.json' if args.phase10 else 'results/private/submission_archive_manifest.json'),{'files':len(paths),'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'bytes':output.stat().st_size})
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
