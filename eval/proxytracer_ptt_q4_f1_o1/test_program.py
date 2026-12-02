"""Synthetic final90 schedules and class/URL risk mass, no real values."""
from collections import Counter
import math
from eval.proxytracer_stage1.splits import weights
from eval.proxytracer_ptt_full.schedules import stage_a_schedule,stage_b_schedule


def fixture():
    classes=['bing.com','developer.mozilla.org','github.com','wikipedia.org','youtube.com']
    contents=[(domain, f'https://{domain}/synthetic-{i}') for domain in classes for i in range(10 if domain=='youtube.com' else 5)]
    rows=[dict(session_id=f'synthetic-{i}-r{rep}',content_id=url,url=url,domain=domain,
        protocol='vless',repetition=rep) for i,(domain,url) in enumerate(contents) for rep in (2,3,4)]
    return rows,classes


def synthetic_acceptance():
    rows,classes=fixture();y,mass=weights(rows,classes,'domain')
    a=stage_a_schedule(rows,20261112+400000,100);b=stage_b_schedule(rows,20261112+410000,100)
    assert len(rows)==90 and len(a)==100 and len(b)==300
    for batch in a:
        assert len(batch['indices'])==90 and Counter(batch['indices'])==Counter(range(90))
        assert batch['mass_multiplier']==1
    for first in range(0,len(b),3):
        assert Counter(j for row in b[first:first+3] for j in row['indices'])==Counter(range(90))
        for row in b[first:first+3]:
            assert len(row['indices'])==30 and row['mass_multiplier']==3
            assert len({rows[i]['content_id'] for i in row['indices']})==30
            assert math.isclose(sum(float(mass[i])*3 for i in row['indices']),1.,abs_tol=1e-6)
            for k in range(5):
                assert math.isclose(sum(float(mass[i])*3 for i in row['indices'] if y[i]==k),.2,abs_tol=1e-6)
    return dict(passed=True,synthetic_only=True,training_parents=90,contents=30,A100_updates=100,
        B100_updates=300,B_batches_per_epoch=3,each_parent_once_per_epoch=True,
        each_class_batch_mass=.2,real_data_reads=0,optimizer_updates=0)


def test_final_program_mass():
    assert synthetic_acceptance()['passed']
