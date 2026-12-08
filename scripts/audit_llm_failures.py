"""One synthetic-only replay audit; original rejected bodies were not retained."""
from collections import Counter
from copy import deepcopy
import json,os
from pathlib import Path
from time import sleep,perf_counter
from jsonschema import Draft202012Validator
from src.local_settings import configuration
from src.llm_runtime import Settings,PROMPT,response_schema,format_request,request_json,content,ground_quotes,validate,token_usage,ProviderFailure
from src.annotations_v3 import validate_result
from src.detection_v3 import aggregate
from src.synthetic_challenges import challenges
from src.annotations import atomic_json


def main():
    target=Path('results/private/release_failure_replay.json')
    if target.exists():raise ValueError('AUDIT_EXISTS_NO_OVERWRITE')
    old=json.loads(Path('results/private/llm_phase6_09.json').read_text())
    failed={r['case_id'] for r in old['synthetic_records'] if r['methods']['llm']['status']!='ok'}
    settings=Settings.from_env(configuration());records=[]
    for case in [c for c in challenges() if c['case_id'] in failed]:
        if records:sleep(30)
        start=perf_counter();codes=[];categories=[];raw=None
        try:
            body=format_request(settings.provider.model,response_schema(),[{'role':'system','content':PROMPT},{'role':'user','content':json.dumps(case['call'])}],5000)
            raw=request_json(settings,'POST','/chat/completions',body);value=content(raw)
            codes=['JSON_SCHEMA_INVALID'] if list(Draft202012Validator(response_schema()).iter_errors(value)) else []
            if codes:categories.append('structured_output_schema')
            try:
                grounded=ground_quotes(value,case['call']);base={k:v for k,v in grounded.items() if k!='explanations'}
                base_errors=validate_result(base,case['call']);codes+=base_errors
                if base_errors==['LABEL_TEMPORAL_AGGREGATION_CONFLICT']:
                    computed=aggregate(case['call'],deepcopy(base))
                    categories.append('redundant_metadata_validator' if computed['labels']==base['labels'] and computed['evidence']==base['evidence'] else 'rubric_or_temporal_decision')
                for code in base_errors:
                    if 'ROLE' in code or 'SPEAKER' in code:categories.append('speaker_attribution')
                    elif 'CHRONOLOGY' in code:categories.append('chronological_inconsistency')
                    elif 'IDS' in code or 'SPAN' in code or 'EVIDENCE' in code:categories.append('evidence_reference')
                    elif 'ACCEPTANCE_TEXT' in code:categories.append('restrictive_acceptance_anchor')
                    elif 'RELEVANCE' in code:categories.append('rubric_interpretation')
                try:validate(grounded,case['call'])
                except ValueError as error:
                    code=str(error);codes.append(code)
                    if code.startswith('EXPLANATION_'):categories.append('redundant_explanation_reference')
            except (ValueError,KeyError,TypeError,AttributeError) as error:
                codes.append(str(error) if isinstance(error,ValueError) else 'MALFORMED_FIELDS');categories.append('evidence_reference')
            if not codes:categories=['valid_on_replay']
        except ProviderFailure as error:codes=[error.code];categories=['provider_or_transport']
        record={'case_id':case['case_id'],'codes':sorted(set(codes)),'categories':sorted(set(categories)),
                'response':raw,'latency_ms':(perf_counter()-start)*1000,'usage':token_usage(raw) if raw else {}}
        records.append(record)
        atomic_json(Path('results/private/release_failure_replay_partial.json'),records)
        print(json.dumps({k:record[k] for k in ('case_id','codes','categories')}),flush=True)
    summary={'scope':'Replay diagnosis, not recovery of original missing response bodies','cases':len(records),
             'categories':dict(Counter(c for r in records for c in r['categories'])),'codes':dict(Counter(c for r in records for c in r['codes']))}
    atomic_json(target,dict(summary,records=records));print(json.dumps(summary))


if __name__=='__main__':main()
