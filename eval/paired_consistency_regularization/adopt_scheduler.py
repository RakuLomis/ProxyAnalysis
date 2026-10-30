"""Document engineering-only stream adoption after fixed exact-replay pilot."""
from common import *
import shutil

def run():
    started=time.perf_counter()
    old=read(OUT/'manifests/contract.json')
    oldseal=read(OUT/'manifests/seal.json')
    require(sha(OUT/'manifests/contract.json')==oldseal['sha256'],'Prior contract seal')
    require((OUT/'stages/P1_fixed_engineering.json').exists(),'Pilot must finish')
    pilot=read(OUT/'pilot/concurrency.json')
    require(pilot['passed'] and pilot['microbenchmark_winner']==8 and
            all(x['error']<1e-10 for x in pilot['replay']),'Eight-stream numerical compatibility')
    require(not (OUT/'stages/P2_all_source_selection.json').exists(),'No retrospective source selection change')
    archive=OUT/'manifests/revisions/scheduler-v2'
    require(not archive.exists(),'Scheduler revision immutable')
    archive.mkdir(parents=True)
    for name in ['contract.json','seal.json']:
        shutil.copyfile(OUT/'manifests'/name,archive/name)
    require(sha(archive/'contract.json')==oldseal['sha256'],'Prior contract archived exactly')
    changed=[]
    for key,expected in old['source_sha256'].items():
        current=sha(ROOT/key)
        if current!=expected: changed.append(key)
    require(changed==['eval/paired_consistency_regularization/selection.py'],'Only scheduler implementation may change')
    c=dict(old)
    c['source_sha256']={rel(p):sha(p) for p in Path(__file__).parent.glob('*.py')}
    c['engineering_revision']=dict(name='independent-stream-scheduler-v2',prior_contract=rel(archive/'contract.json'),
         prior_contract_sha256=oldseal['sha256'],scientific_fields_unchanged=True,
         numerical_solver_unchanged=True,data_permissions_unchanged=True,accepted_P0_P1_reused=True)
    # Freeze the complete adopted authoring sources without replacing v1.
    snapshot=OUT/'source-snapshot/scheduler-v2'; snapshot.mkdir(parents=True)
    for source in Path(__file__).parent.glob('*.py'):
        shutil.copyfile(source,snapshot/source.name)
    write(OUT/'manifests/contract.json',c)
    write(OUT/'manifests/seal.json',dict(sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'production-scheduler.json',dict(streams=8,
          policy='independent_same_objective_LR_endpoints',
          serial_seconds=pilot['serial_baseline_seconds'],parallel8_seconds=pilot['parallel8_seconds'],
          parameter_replay_max=max(x['error'] for x in pilot['replay']),
          pilot_receipt=rel(OUT/'pilot/concurrency.json'),pilot_sha256=sha(OUT/'pilot/concurrency.json'),
          no_loss_or_weight_change=True))
    write(archive/'adoption.json',dict(passed=True,changed_existing_sources=changed,
          new_sources=['eval/paired_consistency_regularization/adopt_scheduler.py'],
          current_contract_sha256=sha(OUT/'manifests/contract.json'),all_previous_artifacts_preserved=True))
    ledger=read(OUT/'cost-ledger.json'); seconds=time.perf_counter()-started
    ledger['activity_seconds']+=seconds
    ledger['stages'].append(dict(stage='engineering_scheduler_adoption',status='complete',seconds=seconds,unix=time.time()))
    write(OUT/'cost-ledger.json',ledger)
    print('Adopted 8 independent CUDA streams; all scientific inputs and original P0/P1 records preserved.')

if __name__=='__main__': run()
