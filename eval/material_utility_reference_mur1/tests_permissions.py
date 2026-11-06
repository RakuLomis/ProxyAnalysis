"""Synthetic permission and selection grouping checks; no evaluation readers."""
from __future__ import annotations
import common as c

class PilotCapabilities:
    def training(self,scope,protocols,contents,columns):
        c.require(set(protocols)==set(scope['sources']),'source-only scope')
        c.require(set(contents)==set(scope['train_contents']),'training contents exact')
        c.require(set(columns)<={'session_id','protocol','content_id','label_id','repetition','fold'},'metadata only')
        return True
    def query(self,*a,**kw):raise PermissionError('META query unavailable in P0-P2')
    def H(self,*a,**kw):raise PermissionError('actual H unavailable in pilot')

def run(cfg):
    groups={}
    for s in cfg['scopes']:
        if s['level']=='source':groups.setdefault((s['outer'],s['excluded_deployment']),[]).append(s)
    c.require(len(groups)==20 and all(len(v)==6 for v in groups.values()),'20 closed groups x6')
    for (fold,target),tasks in groups.items():
        for t in tasks:
            c.require(t['outer']==fold and t['excluded_deployment']==target and target not in t['sources']+[t['target']],'actual target excluded')
            c.require(not set(t['train_contents'])&set(t['validation_contents']),'META own train/query content disjoint')
    cap=PilotCapabilities();s=next(t for t in cfg['scopes'] if t['level']=='source')
    cap.training(s,s['sources'],s['train_contents'],['session_id','protocol','content_id'])
    rejected=0
    for fn in [lambda:cap.query(),lambda:cap.H(),lambda:cap.training(s,[s['excluded_deployment']],s['train_contents'],['session_id']),lambda:cap.training(s,s['sources'],s['train_contents'],['pre_x000'])]:
        try:fn()
        except (PermissionError,RuntimeError):rejected+=1
    c.require(rejected==4,'all forbidden synthetic routes rejected')
    return dict(passed=True,policy_groups=20,source_tasks_per_group=6,forbidden_synthetic_reads_rejected=rejected,actual_payload_reads=0)
