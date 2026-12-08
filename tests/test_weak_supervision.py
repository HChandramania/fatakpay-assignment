from copy import deepcopy
import pytest
from src.weak_supervision import generate,validate_provisional
from src.partition import make_partition,digest


def setup():
    rows=[dict(call_id=f'SYN_{i}',source=f'syn{i}.json',sha256=digest(i)) for i in range(4)]
    manifest=make_partition(rows,[[0,1,2],[3]],'policy',target=1)
    dev=[r for r in manifest['records'] if r['partition']=='development']
    calls={r['call_id']:[dict(speaker='Agent',text=f'Your outstanding balance is {100+i}',stime=0,etime=1)] for i,r in enumerate(dev)}
    return manifest,dev,calls


def test_exact_template_propagation_and_individual_alignment():
    m,rows,calls=setup()
    bundle=generate(rows,calls,m,'v2')
    assert bundle['template_count']==1
    assert len(bundle['review_queue'])==1
    for row in rows:
        p=bundle['proposals'][row['call_id']]
        assert p['human_reviewed'] is False
        assert p['annotation']['evidence']['privacy_violation']==[0]
        assert p['structural_validation']['passed']
        bad=deepcopy(p);bad['annotation']['evidence']['privacy_violation']=[8]
        assert validate_provisional(bad,row,calls[row['call_id']],m)


def test_group_does_not_imply_same_labels():
    m,rows,calls=setup()
    calls[rows[0]['call_id']][0]['text']='This is about a loan'
    b=generate(rows,calls,m,'v2')
    assert b['template_count']==2
    assert b['proposals'][rows[0]['call_id']]['annotation']['labels']['privacy_violation']=='absent'


def test_heldout_generation_forbidden():
    with pytest.raises(ValueError,match='DEVELOPMENT_ONLY'):
        generate([{'partition':'test'}],{}, {},'v2')
