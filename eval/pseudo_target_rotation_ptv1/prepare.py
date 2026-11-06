"""PTV1 P0 only: authenticated JSON metadata and synthetic scope checks.

No numerical dependency, model decoder or query payload reader is imported.
"""
from __future__ import annotations
import argparse
import traceback

try:
    from . import common as c, inventory, scopes
except ImportError:
    import common as c, inventory, scopes


def run():
    clock=c.Clock();c.initialize(clock)
    try:
        c.immutable(c.OUT/'origin.json',dict(experiment='PTV1',start=c.START,
            scope='fixed-four-arm-pseudo-target-rotation',source_tasks=360,pilot_tasks=36,
            numerical_pilot_authorization_pending=True,full_round_authorized=False,
            old_results_unchanged=True,actual_H_allowed=False,query_pre_allowed=False,
            target_U_training_numeric_allowed=False))
        with clock.phase('P0-synthetic-scope-contract'):
            engineering=scopes.engineering()
            c.immutable(c.OUT/'engineering/scope-synthetic.json',engineering)
        with clock.phase('P0-authenticated-metadata-inventory'):
            value=inventory.stage()
            c.immutable(c.OUT/'P0/inventory.json',value)
            c.immutable(c.OUT/'P0/summary.json',dict(passed=True,experiment='PTV1',
                counts=value['counts'],permissions=value['permissions'],
                known_audit_gaps=value['known_audit_gaps'],
                numeric_kernel_reuse_verified=False,new_core_or_scale_fitted=False,
                pilot_authorization_pending=True,full_round_authorized=False))
        files=[c.OUT/'origin.json',c.OUT/'P0/inventory.json',c.OUT/'P0/summary.json',
            c.OUT/'engineering/scope-synthetic.json',c.PLAN,
            c.CODE/'common.py',c.CODE/'scopes.py',c.CODE/'inventory.py',c.CODE/'prepare.py']
        c.seal(c.OUT/'P0/complete.json',files,experiment='PTV1',stage='P0',
            metadata_only=True,numerical_payload_decodes=0,new_fits=0,
            source_query_decodes=0,actual_H_reads=0,
            target_U_training_numeric_reads=0,query_pre_reads=0,
            numeric_kernel_reuse_verified=False,pilot_authorization_pending=True)
        c.progress('P0-complete',counts=value['counts'],activity_seconds=clock.activity(),
            numerical_pilot_authorization_pending=True)
        clock.checkpoint('P0-complete')
    except BaseException as exc:
        clock.closing=True
        c.write(c.OUT/'stops'/('prepare-'+c._SESSION+'.json'),dict(stopped=True,
            exception=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),
            numerical_payload_decodes=0,new_fits=0,old_results_unchanged=True))
        clock.checkpoint('P0-stopped')
        raise


if __name__=='__main__':
    argparse.ArgumentParser(description=__doc__).parse_args();run()
