"""Streamlit collection-call review; content stays in per-session memory."""
from __future__ import annotations
import json
import os
from pathlib import Path
import streamlit as st
from src.deployment_config import runtime_configuration
from src.synthetic_challenges import challenges
from src.app_service import METHODS,ENDPOINTS,parse_upload,availability,run_method,evidence_rows
from src.partition import digest

st.set_page_config(page_title='Collection Review | FatakPay',layout='wide',initial_sidebar_state='expanded')

ERRORS={
    'EXTERNAL_CONSENT_REQUIRED':'Enable consent below to send this synthetic conversation to the selected provider.',
    'PRIVATE_EXTERNAL_PROCESSING_NOT_AUTHORIZED':'External processing is disabled for this upload. Regex and ML remain local.',
    'MISSING_CREDENTIALS_OR_MODEL':'Configure the provider key and model on the server.',
    'EXTERNAL_PROCESSING_DISABLED':'External inference is disabled in the server configuration.',
    'MODEL_UNAVAILABLE_OR_INVALID':'The model resources for this approach are unavailable or invalid. See model setup instructions.',
    'OUTPUT_VALIDATION_FAILED':'The model response did not pass evidence or chronology validation. No classification was substituted.',
    'RATE_LIMITED':'The provider rate limit was reached. Wait before explicitly trying again.',
    'CONNECTION_OR_TIMEOUT':'The provider could not be reached within the configured timeout.',
    'PROVIDER_GENERATION_FAILED':'The provider could not produce the required structured output. No classification was substituted.',
    'UPLOAD_TOO_LARGE':'Upload a JSON file smaller than 2 MB.',
    'INVALID_JSON':'The file is not valid UTF-8 JSON.',
    'INVALID_CONVERSATION_SCHEMA_OR_TIMESTAMPS':'Use Agent/Customer speakers, nonempty text and valid ordered start/end timestamps.',
    'INVALID_CALL_SIZE':'Upload a nonempty array with at most 200 utterances.',
}
LABELS={'present':'Present','absent':'Absent','ambiguous':'Ambiguous','unavailable':'Unavailable'}


def evaluation_tab():
    st.subheader('Measured evaluation')
    corpus=st.radio('Evaluation dataset',['Real grouped holdout','Independent synthetic challenges','Independent release verification','Phase 8 synthetic benchmark','Phase 10 balanced benchmark'],horizontal=True,key='evaluation_dataset')
    if corpus=='Phase 10 balanced benchmark':
        path=Path('results/public/phase10_completion_final.json')
        st.caption('85 frozen synthetic evaluation calls; 40 separate development calls. AI-authored expectations, no independent human gold. Conditional and end-to-end metrics remain separate.')
    elif corpus=='Real grouped holdout':
        path=Path('results/public/evaluation_v3.json')
        st.caption('20 held-out calls. Owner labels received AI assistance; rubric evolved after earlier results. Exploratory, not a blind benchmark.')
    elif corpus=='Phase 8 synthetic benchmark':
        path=Path('results/public/phase8_synthetic_evaluation.json')
        st.caption('60 authored synthetic cases, 35 development and 25 frozen evaluation cases. Independently authored expectations, not human gold.')
    elif corpus=='Independent release verification':
        path=Path('results/public/release_verification.json')
        st.caption('Eight new synthetic cases, separate from the original twelve correction cases. One bounded exploratory release verification; no paired improvement claim.')
    else:
        paths=sorted(Path('results/public').glob('llm_phase6_*.json'),reverse=True)
        if not paths:st.info('No synthetic run report is available yet.');return
        path=paths[0]
        st.caption('Independently authored synthetic expectations. Compare methods only on these same samples, not against real-data scores.')
    if not path.exists():st.info('No aggregate report is installed.');return
    try:report=json.loads(path.read_text())
    except (OSError,ValueError):st.warning('The evaluation report could not be loaded.');return
    metrics=report.get('methods') if corpus in ('Real grouped holdout','Phase 8 synthetic benchmark','Phase 10 balanced benchmark') else report.get('metrics')
    failed_release=corpus=='Independent release verification' and report.get('validated')!=report.get('cases')
    if corpus!='Real grouped holdout' and (failed_release or (corpus=='Independent synthetic challenges' and report.get('status')!='complete')):
        st.warning('This run did not yield valid predictions for every sample. Failures and unavailable samples are included in coverage.')
    if not metrics:st.info('Genuine LLM evaluation is not available for this report.');return
    rows=[]
    for method,values in metrics.items():
        for endpoint,m in values.items():
            rows.append({'Method':method,'Endpoint':endpoint.replace('_',' '),'Scored':m['scored'],'Eligible':m['eligible'],
                         'Accuracy':m['accuracy'],'Precision':m['precision'],'Recall':m['recall'],'F1':m['f1'],
                         'End-to-end positive detection':m.get('end_to_end_positive_detection_rate'),'Coverage':m.get('coverage'),'Abstained / unavailable':m['abstained_or_unavailable']})
    st.dataframe(rows,hide_index=True,width='stretch')
    st.caption('Scores exclude abstentions; review the denominators. Empty metrics are undefined, not zero. ML positive recall remains limited.')
    with st.expander('Report details'):
        st.json({k:report[k] for k in ('evaluation_design','design','status','cases','validated','smoke','usage','actual_usage','estimated_cost_usd','limitations') if k in report})


def main():
    try:
        try:secrets=st.secrets.to_dict()
        except (FileNotFoundError,st.errors.StreamlitSecretNotFoundError):secrets={}
        env=runtime_configuration(secrets)
    except (ValueError,OSError):env={}
    state=availability(env)
    cloud_profile=env.get('APP_DEPLOYMENT_PROFILE')=='community_cloud'
    method_names={'Regex':'phase8_rules','Machine learning':'ml_final','LLM':'llm_final'} if cloud_profile else METHODS
    approach_names=['Compare selected Phase 10',*method_names] if cloud_profile else ['Compare all approaches','Compare selected Phase 10',*method_names]
    st.title('Collection Review')
    st.write('Review collection conversations with traceable evidence across three analysis methods.')
    analysis,evaluation,methodology=st.tabs(['Analyze conversation','Evaluation','Method & privacy'])
    with st.sidebar:
        st.subheader('Conversation')
        source=st.radio('Input source',['Synthetic demo','Upload JSON'],key='source')
        if st.button('Clear conversation',key='clear',width='stretch'):
            for key in ('analysis_results','analysis_fingerprint','consent','previous_input'):st.session_state.pop(key,None)
            st.session_state['upload_generation']=st.session_state.get('upload_generation',0)+1
            st.rerun()
        st.divider()
        st.subheader('Runtime')
        st.caption('Regex: ready')
        if not cloud_profile:st.caption('Baseline TF-IDF: '+('available' if state['ml'] else 'model unavailable'))
        st.caption('Selected ML: local Detoxify + NLI; cached resources are verified when inference starts.')
        st.caption('LLM: '+(state['provider']+' configured' if state['llm'] else 'configuration required'))
        if state.get('model'):st.caption('Model: '+state['model'])
        st.caption('Selected engines: temporal Regex, local Detoxify toxicity 0.5 + NLI, and split LLM with the configured provider/model.' if cloud_profile else 'Baseline engines remain available. Phase 10 selection: Detoxify toxicity 0.5 + local NLI; split LLM uses the explicitly configured provider/model.')
    with analysis:
        call=None
        st.info('Use synthetic data for public demonstrations. Do not upload real customer identifiers or sensitive financial information.')
        if source=='Synthetic demo':
            cases=challenges();names={c['case_id'].replace('_',' ').capitalize():c for c in cases}
            selected=st.selectbox('Demonstration conversation',list(names),key='demo')
            call=names[selected]['call']
            st.download_button('Download synthetic JSON',json.dumps(call,indent=2),file_name='synthetic_conversation.json',mime='application/json')
        else:
            uploaded=st.file_uploader('Conversation JSON',type=['json'],key=f"upload_{st.session_state.get('upload_generation',0)}")
            st.caption('Maximum 2 MB and 200 utterances. Uploads are processed in memory and are not written to disk.')
            if uploaded is not None:
                try:call=parse_upload(uploaded.getvalue())
                except ValueError as error:st.error(ERRORS.get(str(error),'The conversation could not be validated.'))
        if call is None:
            st.info('Choose a synthetic demonstration or upload a conversation to begin.')
        else:
            fingerprint=digest(call)
            if st.session_state.get('previous_input')!=fingerprint:
                st.session_state['previous_input']=fingerprint
                st.session_state.pop('analysis_results',None)
                st.session_state['consent']=False
            controls=st.columns([1.1,1])
            with controls[0]:method=st.selectbox('Approach',approach_names,key='approach')
            with controls[1]:task=st.selectbox('Detection task',['All three endpoints',*ENDPOINTS],key='task')
            methods=['rules','ml','llm'] if method=='Compare all approaches' else ['phase8_rules','ml_final','llm_final'] if method=='Compare selected Phase 10' else [method_names[method]]
            endpoints=list(ENDPOINTS.values()) if task=='All three endpoints' else [ENDPOINTS[task]]
            if any(m in methods for m in ('llm','llm_final')):
                st.checkbox('I consent to send this conversation to the configured external provider for this analysis.',key='consent')
                st.caption('Consent alone does not authorize private uploads. Synthetic fixtures or a separately reviewed, exact-payload server permission are required.')
            with st.expander('Conversation preview'):
                st.dataframe([{'Utterance':i,'Speaker':u['speaker'],'Start (s)':u['stime'],'End (s)':u['etime'],'Text':u['text']} for i,u in enumerate(call)],hide_index=True,width='stretch')
            if st.button('Analyze conversation',type='primary',key='analyze',width='stretch'):
                with st.spinner('Running selected approaches…'):
                    outcomes={m:run_method(call,m,env,st.session_state.get('consent',False),endpoints=endpoints) for m in methods}
                st.session_state['analysis_results']=outcomes
                st.session_state['analysis_fingerprint']=fingerprint
            outcomes=st.session_state.get('analysis_results',{}) if st.session_state.get('analysis_fingerprint')==fingerprint else {}
            if outcomes:
                st.subheader('Analysis results')
                columns=st.columns(len(methods))
                for column,m in zip(columns,methods):
                    with column:
                        with st.container(border=True):
                            st.subheader(next(name for name,key in method_names.items() if key==m))
                            value=outcomes.get(m)
                            if value is None:st.info('Run analysis to include this approach.');continue
                            timing='Not run' if value.get('attempts')==0 else f"{value.get('latency_ms',0):.1f} ms"
                            st.caption(f"{value.get('provider','Local')} | {timing}")
                            if value['status']!='ok':
                                st.warning('Unavailable')
                                st.caption(ERRORS.get(value.get('error'), 'Inference could not complete safely. '+value.get('error','UNKNOWN_ERROR')))
                                for e in endpoints:st.write(e.replace('_',' ').capitalize()+': Unavailable')
                                continue
                            result=value['result']
                            for task_name,task_result in value.get('tasks',{}).items():
                                if task_result['status']!='ok':st.warning(task_name+': '+ERRORS.get(task_result.get('error'),'Inference failed validation or provider request.'))
                            for e in endpoints:
                                label=result['labels'][e];st.markdown('**'+e.replace('_',' ').capitalize()+'**')
                                (st.error if label=='present' else st.warning if label=='ambiguous' else st.success if label=='absent' else st.info)(LABELS.get(label,'Unavailable'))
                                explanation=result.get('explanations',{}).get(e)
                                if explanation:st.write(explanation['text'])
                                rows=evidence_rows(call,result,e)
                                if rows:st.dataframe(rows,hide_index=True,width='stretch')
                                elif label=='absent':st.caption('No positive evidence detected. This is not a guarantee.')
                            triples=result.get('events',{}).get('verification_completion',[])
                            if 'privacy_violation' in endpoints and triples:
                                with st.expander('Verification sequence'):
                                    st.dataframe([{'Request':t['request_id'],'Response':t['response_id'],'Acceptance':t['completion_id'],'Kind':t['acceptance_kind']} for t in triples],hide_index=True)
                            if value.get('usage'):st.caption('Provider token usage: '+str(value['usage'].get('total_tokens','unavailable')))
                            if value.get('estimated_cost_usd') is not None:st.caption(f"Estimated cost: ${value['estimated_cost_usd']:.6f}")
            else:st.caption('Select approaches and run analysis. External requests occur only after you click Analyze.')
    with evaluation:evaluation_tab()
    with methodology:
        st.subheader('Evidence first, uncertainty visible')
        st.write('Name-only confirmation is insufficient. A relevant identity response needs explicit or contextual acceptance. Clear acknowledgement before disclosure in the same utterance counts; later verification never erases an earlier violation.')
        st.write('Regex uses patterns. Baseline ML uses frozen word and character TF-IDF. Selected Phase 10 ML uses local Detoxify toxicity and pretrained NLI events. LLM uses genuine structured provider inference; failures never fall back to another approach.')
        st.warning('ML recall is limited. Development labels are weakly supervised. This prototype is not legal certification or an automated enforcement decision.')
        st.subheader('Privacy controls')
        st.write('No conversation persistence, content logging or shared result cache. Clearing the conversation removes application session results. Streamlit temporarily holds uploads in server memory. Keys remain server-side. External consent is off for each new conversation.')
        st.caption('Public deployments should use synthetic fixtures. Selected ML requires cached public pretrained resources. Private baseline artifacts require approved provisioning and remain excluded from the repository.')


if __name__=='__main__':main()
