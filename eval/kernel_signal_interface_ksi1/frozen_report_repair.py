"""Report-only repair: preserve stopped run, reuse its sealed full120 outputs."""
import importlib.util,sys,time,traceback
import common as c
import frozen_runtime as rt

def main():
    rt.authorize();clock=rt.Clock();clock.closing=True;c.initialize(clock);clock.guard()
    output=rt.DIR/'report-repair-r1';started=time.perf_counter()
    old=c.verify_receipt(rt.DIR/'stopped-complete.json')
    proof=c.read(rt.DIR/'independent-verification.json')
    oldsummary=c.read(rt.DIR/'summary.json')
    c.require(old['execution_passed'] is False and proof['passed'] and oldsummary['passed']
        and proof['completed_query_roles']==120,'only report failed, all frozen numerical results already passed')
    for role in oldsummary['roles']:
        c.verify_receipt(c.ROOT/role['barrier']['path'])
        for key in ('training','query'):c.checked(c.ROOT/role[key]['path'],role[key]['sha256'],'sealed frozen120 output reuse')
    c.verify_receipt(c.ROOT/oldsummary['P1']['complete']['path'])
    c.immutable(output/'contract.json',dict(passed=True,repair_only='report role_id merge and closeout',
        original_stop=c.descriptor(rt.DIR/'stopped-complete.json'),original_error=c.descriptor(rt.DIR/'report-error.json'),
        original_summary=c.descriptor(rt.DIR/'summary.json'),reused_roles=120,new_training=0,new_inference=0,
        new_diagnostics=0,new_predictions=0,new_bootstrap=0,model_loss_mass_permissions_thresholds_unchanged=True))
    source=c.CODE/'frozen_report.py';digest=c.sha(source);snapshot=output/'source'/digest/'frozen_report.py'
    if not c.fs(snapshot).exists():c.atomic(snapshot,c.fs(source).read_bytes())
    c.checked(snapshot,digest,'report-only source freeze')
    module=c.load_module('ksi1_frozen_report_rr1',snapshot,digest)
    c.immutable(output/'engineering.json',dict(passed=True,source=c.descriptor(snapshot),
        synthetic=module.engineering(),closeout=module.synthetic_closeout()))
    c.immutable(output/'summary.json',dict(oldsummary,report_repair_only=True,
        original_summary=c.descriptor(rt.DIR/'summary.json'),original_stop_preserved=True,activity_seconds=clock.activity()))
    rendered=module.render(output/'summary.json');c.immutable(output/'report-index.json',rendered)
    files=[output/'contract.json',output/'engineering.json',output/'summary.json',output/'report-index.json',
        snapshot,c.CODE/'frozen_report_repair.py',c.ROOT/rendered['report']['path'],
        *[c.ROOT/d['path'] for d in rendered.get('attachments',[])],rt.DIR/'stopped-complete.json']
    c.seal(output/'complete.json',files,execution_passed=True,source_frozen_diagnostics_completed=True,
        reused_roles=120,new_training=0,new_inference=0,new_diagnostics=0,old_stop_preserved=True,
        activity_seconds=clock.activity(),seconds=time.perf_counter()-started)
    clock.checkpoint('frozen120-report-repaired-closed')
    print(c.data_bytes(dict(passed=True,report=rendered['report'],reused_roles=120,
        new_training=0,new_inference=0,old_stop_preserved=True,activity_seconds=clock.activity())).decode())

if __name__=='__main__':main()
