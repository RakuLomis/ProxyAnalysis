"""GCA1 full frozen analysis from explicit in-memory tables, no readers/fitting."""
from __future__ import annotations
import json
import math
import numpy as np
import pandas as pd
import common as c
import query_competition as query
import alignment

LABELS=('Bing search','MDN documents','GitHub repository','Wikipedia article','YouTube search','YouTube video')
REPLAY=(('C2','U',1,7,240,246),('C1','U',9,23,232,246),
    ('KSI1-K11-K00','U',9,17,232,240))

def _records(frame):
    return c.clean(frame.astype(object).where(pd.notna(frame),None).to_dict('records'))

def _content(part,fields):
    return dict(fields,events=len(part),distinct_visits=part.visit_id.nunique(),
        distinct_contents=part.content_id.nunique(),roles=part.role_id.nunique(),
        repaired=int(part.repair.sum()),new_error=int(part.new_error.sum()),
        both_wrong=int(part.both_wrong.sum()),both_correct=int(part.both_correct.sum()),
        wrong_to_wrong_changed=int(part.wrong_to_wrong_changed.sum()),
        delta_CE=None if len(part)==0 else float(part.delta_CE.mean()),
        delta_margin=None if len(part)==0 else float(part.actual_margin_change.mean()),
        gross_CE_benefit=float((-part.delta_CE).clip(lower=0).sum()),
        gross_CE_damage=float(part.delta_CE.clip(lower=0).sum()))

def _pressure_coverage(classes):
    rows=[]
    for key,part in classes.groupby(['diagnostic_type','kernel','receiver','is_U'],sort=False):
        positive=part[part.A_plus_total>0];ratios=positive.A_plus_total/positive.N_class_mass
        rows.append(dict(zip(['diagnostic_type','kernel','receiver','is_U'],key),business_groups=len(part),
            positive_groups=len(positive),zero_positive_groups=int(part.A_plus_total.eq(0).sum()),
            min_positive_total=None if positive.empty else float(positive.A_plus_total.min()),
            median_positive_total=None if positive.empty else float(positive.A_plus_total.median()),
            min_positive_relative_N_mass=None if positive.empty else float(ratios.min()),
            total_positive_pressure=float(part.A_plus_total.sum()),
            no_small_positive_pressure_threshold=True,no_pseudocount=True))
    return pd.DataFrame(rows)

def _pair_table(pair_alignment,class_errors,*,synthetic):
    """All30 K11 self/U pairs, with raw pressure and genuine endpoint facts."""
    pressure=pair_alignment[(pair_alignment.diagnostic_type=='self')&(pair_alignment.kernel=='K11P')&pair_alignment.is_U]
    errors=class_errors[(class_errors.comparison=='C2')&class_errors.is_U]
    rows=[]
    for y in range(6):
        total_errors=int(errors[errors.true_class==y].reference_error_count.sum())
        for k in range(6):
            if y==k:continue
            p=pressure[(pressure.true_class==y)&(pressure.competitor_class==k)]
            e=errors[(errors.true_class==y)&(errors.competitor_class==k)]
            valid=p[p.P_plus.notna()];margin=p.endpoint_pair_margin_change.dropna()
            rows.append(dict(true_class=y,true_business=LABELS[y],competitor_class=k,competitor_business=LABELS[k],
                training_role_pairs=len(p),P_plus_defined_role_pairs=len(valid),query_events=int(e.query_rows.sum()),
                positive_pressure_original_mass=float(p.A_plus.sum()),negative_pressure_original_mass=float(p.A_minus.sum()),
                P_plus_mean_common_cohort=None if valid.empty else float(valid.P_plus.mean()),
                Q_soft_mean_common_cohort=None if valid.empty else float(valid.Q_soft.mean()),
                reference_error_events=int(e.reference_error_count.sum()),alternative_error_events=int(e.alternative_error_count.sum()),
                reference_error_conditional_share=None if total_errors==0 else float(e.reference_error_count.sum()/total_errors),
                repaired_from_competitor=int(e.repaired_from_k.sum()),new_error_to_competitor=int(e.new_error_to_k.sum()),
                still_wrong_same_competitor=int(e.still_wrong_same_k.sum()),still_wrong_left_competitor=int(e.still_wrong_left_k.sum()),
                still_wrong_enter_competitor=int(e.still_wrong_enter_k.sum()),
                pair_margin_change_mean=None if margin.empty else float(margin.mean()),
                endpoint_comparison='C2',fixed_point_receiver='K11P_A0',not_causal=True))
    result=pd.DataFrame(rows);c.require(len(result)==30,'complete thirty directed business pairs')
    if not synthetic:c.require(result.training_role_pairs.eq(40).all(),'all40 U role/business pairs for each class')
    return result

def _pressure_endpoint_crosstab(pairs):
    rows=[]
    for key,part in pairs.groupby(['diagnostic_type','kernel','receiver','is_U','endpoint_comparison'],dropna=False,sort=False):
        for error_status in ('all','observed_A0_error','no_observed_A0_error','A0_error_distribution_NA'):
            selected=part if error_status=='all' else part[part.Q_err.gt(0)] if error_status=='observed_A0_error' else \
                part[part.Q_err.eq(0)] if error_status=='no_observed_A0_error' else part[part.Q_err.isna()]
            for pressure_status in ('increased','no_increase'):
                take=selected[selected.A_plus.gt(0)] if pressure_status=='increased' else selected[selected.A_plus.eq(0)]
                valid=take.endpoint_pair_margin_change.dropna()
                rows.append(dict(zip(['diagnostic_type','kernel','receiver','is_U','endpoint_comparison'],key),
                    error_status=error_status,pressure_status=pressure_status,pair_groups=len(take),
                    role_count=take.role_id.nunique(),positive_pressure_original_mass=float(take.A_plus.sum()),
                    endpoint_defined=len(valid),endpoint_margin_up=int(valid.gt(0).sum()),
                    endpoint_margin_down=int(valid.lt(0).sum()),endpoint_margin_equal=int(valid.eq(0).sum()),
                    endpoint_margin_NA=int(take.endpoint_pair_margin_change.isna().sum()),
                    units='role/business/competitor groups; not independent samples',not_causal=True))
    return pd.DataFrame(rows)

def run(scored,training_pairs,roles,*,synthetic=False):
    """Caller must seal training and authenticate old scores before calling."""
    registered=query.registry(roles);count=len(registered)
    if not synthetic:
        c.require(count==120 and len(scored)==20160 and len(training_pairs)==54000,'full source120/scored20160/training54000')
        c.require(all(r.get('kind')==r.get('level')=='source' for r in registered.values()),'source-only roles, no H')
    c.require({'role_id','row_subset'}<=set(training_pairs),'explicit training pair scope/subset metadata')
    c.require(set(training_pairs.role_id)==set(registered) and len(training_pairs)==count*450,'all450 training pair rows per role')
    c.require(set(training_pairs.row_subset)=={'all','correct','wrong'},'fixed three training row subsets')
    c.require(training_pairs.groupby('role_id').size().eq(450).all(),'every role has complete450 training rows')
    filtered=training_pairs[training_pairs.row_subset.eq('all')]
    c.require(len(filtered)==count*150,'five physical combos times30 pairs after all filtering')
    q=query.derive(scored,roles,synthetic=synthetic)
    a=alignment.derive(training_pairs,q,roles,synthetic=synthetic)
    endpoints=q['endpoint_rows'];replay=[]
    for comparison,subset,repairs,new_errors,old_u_to_c,new_u_to_c in REPLAY:
        take=endpoints[(endpoints.comparison==comparison)&endpoints.is_U]
        observed=[int(take.repair.sum()),int(take.new_error.sum()),
            int((~take.reference_pred_is_U).sum()),int((~take.alternative_pred_is_U).sum())]
        expected=[repairs,new_errors,old_u_to_c,new_u_to_c]
        match=observed==expected
        if not synthetic:c.require(match,'exact old classification count replay '+comparison)
        replay.append(dict(comparison=comparison,subset=subset,observed_repairs=observed[0],expected_repairs=repairs,
            observed_new_errors=observed[1],expected_new_errors=new_errors,observed_reference_U_to_C=observed[2],
            expected_reference_U_to_C=old_u_to_c,observed_alternative_U_to_C=observed[3],
            expected_alternative_U_to_C=new_u_to_c,passed=match,real_gate_exempt_synthetic=synthetic))
    if not synthetic:
        c.require(q['summary']['distinct_contents']==18 and q['summary']['distinct_visits']==288,'original18 content/288 visit support')
        c.require(len(endpoints)==14400 and len(q['pairwise_margin_rows'])==72000,'five endpoint comparisons and all five rivals')
        c.require(len(a['class_alignment'])==3600 and len(a['pair_alignment'])==18000,'all alignment groups complete')
    tables={**{'q_'+name:frame for name,frame in q.items() if isinstance(frame,pd.DataFrame)},
        **{'a_'+name:frame for name,frame in a.items() if isinstance(frame,pd.DataFrame)}}
    tables['frozen_count_replay']=pd.DataFrame(replay)
    tables['pressure_denominator_coverage']=_pressure_coverage(a['class_alignment'])
    tables['K11_self_U_all30pairs']=_pair_table(a['pair_alignment'],q['class_pair_errors'],synthetic=synthetic)
    tables['pressure_endpoint_crosstab']=_pressure_endpoint_crosstab(a['pair_alignment'])
    content=[]
    for key,part in endpoints.groupby(['comparison','content_id','is_U'],sort=False):
        content.append(_content(part,dict(zip(['comparison','content_id','is_U'],key))))
    tables['full_content_ledger']=pd.DataFrame(content)
    main=a['overall_alignment'];common=a['common_valid_overall']
    tables['primary_U_alignment']=main[(main.subset=='U')&(main.metric=='overlap_plus_soft')].copy()
    tables['primary_U_common_valid_differences']=common[(common.subset=='U')&(common.metric=='overlap_plus_soft')].copy()
    # Complete six-class matrices are descriptive and retain the full30-pair table.
    visual=tables['K11_self_U_all30pairs'][['true_class','competitor_class','P_plus_mean_common_cohort',
        'Q_soft_mean_common_cohort','reference_error_events','new_error_to_competitor','pair_margin_change_mean']].copy()
    tables['K11_self_U_visual_matrices']=visual
    keyerrors=tables['K11_self_U_all30pairs'].sort_values(['new_error_to_competitor','reference_error_events',
        'true_class','competitor_class'],ascending=[False,False,True,True])
    summary=dict(passed=True,experiment='GCA1',full_source_completed=not synthetic,synthetic_only=synthetic,
        source_roles=count,scored_prediction_rows=len(scored),training_pair_rows=len(training_pairs),
        all_subset_training_pair_rows=len(filtered),query_endpoint_comparison_rows=len(endpoints),
        query_pairwise_margin_rows=len(q['pairwise_margin_rows']),class_alignment_rows=len(a['class_alignment']),
        pair_alignment_rows=len(a['pair_alignment']),distinct_query_contents=q['summary']['distinct_contents'],
        distinct_query_visits=q['summary']['distinct_visits'],physical_training_combos=5,
        frozen_count_replay_passed=all(r['passed'] for r in replay) if not synthetic else None,
        source_only=True,actual_H_completed=False,query_pre_reads=0,target_U_training_numeric_reads=0,H_reads=0,
        new_training=0,new_generation=0,new_query_inference=0,new_F1=0,new_bootstrap=0,
        training_query_same_visit_pairing=False,causal_effect_identified=False,
        primary_alignment='Overlap(normalized A_plus, all-A0-query Qsoft)',primary_subset='U',
        hierarchy='role U2 equal -> query_deployment/mask roles equal -> mask equal -> deployment equal; all12 cells required',
        JS_logarithm='natural',zero_denominator='NA; no epsilon or pressure threshold',
        near_tie_abs=dict(training=1e-10,query=1e-12,direct_count_comparison_valid=False),
        all_views_same_wrong_parents_is_not_per_competitor_count=True,
        endpoint_comparison_by_receiver_policy=dict(self='own A1-A0',commonK00_K11='K11 A0-K00 A0',commonK00_PERM=None),
        endpoint_summary=_records(q['endpoint_summary']),primary_U_alignment=_records(tables['primary_U_alignment']),
        primary_U_common_valid_differences=_records(tables['primary_U_common_valid_differences']),
        pressure_denominator_coverage=_records(tables['pressure_denominator_coverage']),
        all30_K11_U_pairs=_records(keyerrors),all_tables_and_unfavorable_pairs_retained=True,
        no_automatic_new_training=True,table_rows={name:len(frame) for name,frame in tables.items()})
    return dict(summary=c.clean(summary),tables=tables)

def engineering():
    """Wrapper checks use artificial tables only; fixed real replay is never faked."""
    # Both frozen dependencies already exercise full categorical calculations.
    q=query.engineering();a=alignment.engineering()
    c.require(q['passed'] and a['passed'],'frozen dependency synthetic checks')
    fake=pd.DataFrame([dict(role_id='artificial',diagnostic_type='self',kernel='K11P',receiver='K11P',is_U=True,
        A_plus_total=1e-250,N_class_mass=1/120),dict(role_id='artificial2',diagnostic_type='self',kernel='K11P',
        receiver='K11P',is_U=True,A_plus_total=0.,N_class_mass=1/120)])
    coverage=_pressure_coverage(fake).iloc[0]
    c.require(coverage.positive_groups==1 and coverage.zero_positive_groups==1 and coverage.min_positive_total==1e-250,
        'tiny positive pressure retained, zero denominator separately reported')
    return dict(passed=True,synthetic_only=True,no_real_query=True,no_model_or_feature_reads=True,
        no_training=True,no_new_F1_or_bootstrap=True,tiny_pressure_not_thresholded=True,
        dependency_interfaces_verified=True)
