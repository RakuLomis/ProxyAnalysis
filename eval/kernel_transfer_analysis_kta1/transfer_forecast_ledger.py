"""Pure work-unit forecast for the approved KTA1 36h/28.8h continuation.

This ledger never opens files, arrays or model parameters. It does not issue
an experiment permission. The scheduler authenticates the new budget and
source-only contract, tracks actual active time, and enforces these numbers.
Original stopped records and their old 24h flags are retained unchanged.
"""
from __future__ import annotations
from collections import Counter
from copy import deepcopy
import math

VERSION='KTA1-dynamic-role-head-work-units-v1'
SAFETY=1.5
HARD=129600.
GATE=103680.
RESERVE=300.
REGISTERED_TRANSFER_ALLOCATED=(47721.350288612506-5604.536244012415)*SAFETY+900.


def require(value,message):
    if not bool(value):raise ValueError('KTA1 transfer ledger: '+str(message))


def number(value,name):
    require(isinstance(value,(int,float)) and not isinstance(value,bool)
        and math.isfinite(float(value)) and value>=0,'finite nonnegative '+name)
    return float(value)


class TransferForecastLedger:
    def __init__(self,profile,currentunitforecast,head_registry,registered_roles=None,
                 *,hard_seconds=HARD,forecast_gate_seconds=GATE,closeout_reserve_seconds=RESERVE):
        require(hard_seconds==HARD and forecast_gate_seconds==GATE and closeout_reserve_seconds==RESERVE,
            'explicit newly approved36h hard/28.8h forecast, no silent old gate override')
        require(profile.get('passed') is True and currentunitforecast.get('fixed_profile_version')==
            'KTA1-eight-head-cold-aware-unit-forecast-v1','accepted fixed profile and cold-aware estimate')
        heads=dict(head_registry)
        roles=set(heads.values()) if registered_roles is None else set(registered_roles)
        require(len(heads)==960 and len(roles)==120 and set(heads.values())==roles
            and set(Counter(heads.values()).values())=={8},'registered120 roles/eight heads each')
        self.head_registry=heads;self.roles=roles;self.hard=float(hard_seconds);self.gate=float(forecast_gate_seconds)
        self.reserve=float(closeout_reserve_seconds)
        self.seed_profile=deepcopy(profile);self.old_unit_forecast=deepcopy(currentunitforecast)
        fixed=list(currentunitforecast['fixed_head_ids']);prior=list(currentunitforecast['prior_completed_head_ids'])
        prepared=set(currentunitforecast['prepared_role_ids'])
        require(len(fixed)==len(set(fixed))==8 and len(prior)==1 and not set(fixed)&set(prior)
            and len(prepared)==5,'exact nine prior completed heads/five complete role startups')
        require(set(fixed+prior)<=set(heads) and prepared<=roles
            and {heads[h] for h in fixed+prior}<=prepared,'initial completion identities belong to source scope')
        observations=profile['head_measurements'];role_observations=profile['role_preparations']
        require(len(observations)==8 and {v['head_id'] for v in observations}==set(fixed)
            and len(role_observations)==4,'fixed eight-head/four-role seed observations')
        require({v['role_id'] for v in role_observations}<=prepared,'profile role startup identities')
        self.seed_content=[];self.seed_noncontent=[]
        for row in observations:
            content=number(row['content_duration_total'],'seed complete content duration')
            overhead=number(row['noncontent_seconds'],'seed noncontent duration')
            require(abs(content+overhead-number(row['seconds'],'seed head wall'))<1e-5
                and row['all_three_contents_numerically_executed'] is True,'seed full head wall reconciliation')
            self.seed_content.append(content);self.seed_noncontent.append(overhead)
        self.cold_head_floor=number(currentunitforecast['pool_cache_accounting']['cold_noncontent_floor_from_old_head'],
            'registered cold noncontent floor')
        self.seed_role_floor=number(currentunitforecast['rates']['future_role_preparation_seconds'],'seed role wall floor')
        expected=sum(self.seed_content)/8+max(sum(self.seed_noncontent)/8,self.cold_head_floor)
        require(abs(expected-currentunitforecast['rates']['future_head_seconds'])<1e-8,
            'initial head estimate exactly replays cold-aware fixed-profile formula')
        require(self.seed_role_floor>=max(number(v['seconds'],'seed role wall') for v in role_observations),
            'future cold roles cannot be faster merely because profile probes were cached')
        self.completed=set(fixed+prior);self.prepared=set(prepared)
        self.role_records={};self.head_records={};self.cold_roles={};self.fresh_heads={}

    def record_role(self,role_id,seconds,*,new_fits,reused,probe_count=12,
                    fully_cached=False,eligible_full_cold_observation=False,
                    partial_reference_observation=False,query_deployment=None):
        require(role_id in self.roles,'registered source role')
        elapsed=number(seconds,'role preparation controller wall')
        require(probe_count==12 and isinstance(new_fits,int) and isinstance(reused,int)
            and min(new_fits,reused)>=0 and new_fits+reused==12,'all twelve probe slots accounted once')
        require(bool(fully_cached)==(reused==12) and bool(partial_reference_observation)==(0<reused<12),
            'explicit fully cached/partial role accounting')
        require(not eligible_full_cold_observation or (new_fits==12 and reused==0),
            'only twelve newly solved probes form a full cold role rate sample')
        row=dict(role_id=role_id,seconds=elapsed,new_fits=new_fits,reused=reused,probe_count=12,
            fully_cached=bool(fully_cached),eligible_full_cold_observation=bool(eligible_full_cold_observation),
            partial_reference_observation=bool(partial_reference_observation),query_deployment=query_deployment)
        if role_id in self.role_records:
            require(self.role_records[role_id]==row,'role work-unit callback cannot mutate a prior record')
            return dict(passed=True,already_recorded=True,prepared_roles=len(self.prepared),rate_observation_added=False)
        already=role_id in self.prepared
        self.role_records[role_id]=row;self.prepared.add(role_id)
        observe=bool(eligible_full_cold_observation) and not already
        if observe:self.cold_roles[role_id]=deepcopy(row)
        return dict(passed=True,already_complete_at_start=already,prepared_roles=len(self.prepared),
            rate_observation_added=observe,actual_time_still_charged_by_scheduler=True)

    def record_head(self,head_id,seconds,*,reused_current_all,role_id,family,query_deployment,
                    content_duration_total,noncontent_seconds,new_Ridge_centers=0,fresh_contents=0,
                    eligible_full_head_observation=False,target_input_connections=0,source_input_connections=0,
                    input_parent_visits=36,parent_forecast_rows=252,paired_connection_events=0):
        require(head_id in self.head_registry and self.head_registry[head_id]==role_id
            and role_id in self.prepared,'registered head requires its prepared source role')
        elapsed=number(seconds,'head wall');content=number(content_duration_total,'three-content call wall')
        overhead=number(noncontent_seconds,'head noncontent wall')
        require(abs(elapsed-content-overhead)<1e-5,'head wall excludes the separately measured role preparation')
        require(isinstance(fresh_contents,int) and 0<=fresh_contents<=3 and isinstance(new_Ridge_centers,int)
            and 0<=new_Ridge_centers<=20,'finite fresh content and Ridge-center counts')
        require(bool(reused_current_all)==(fresh_contents==0), 'all-reference head cannot masquerade as fresh work')
        require(not eligible_full_head_observation or (fresh_contents==3 and not reused_current_all),
            'partial content/replay cannot lower the full head rate')
        require(family in ('MIX','LOBO') and input_parent_visits==36 and parent_forecast_rows==252,
            'same three held contents, T4/S8 and seven outputs')
        row=dict(head_id=head_id,role_id=role_id,family=family,query_deployment=query_deployment,
            seconds=elapsed,content_duration_total=content,noncontent_seconds=overhead,
            new_Ridge_centers=new_Ridge_centers,fresh_contents=fresh_contents,
            reused_current_all=bool(reused_current_all),eligible_full_head_observation=bool(eligible_full_head_observation),
            target_input_connections=number(target_input_connections,'target exposure'),
            source_input_connections=number(source_input_connections,'source exposure'),
            input_parent_visits=input_parent_visits,parent_forecast_rows=parent_forecast_rows,
            paired_connection_events=number(paired_connection_events,'paired connection score exposure'))
        if head_id in self.head_records:
            require(self.head_records[head_id]==row,'head work-unit callback cannot mutate a prior record')
            return dict(passed=True,already_recorded=True,completed_heads=len(self.completed),rate_observation_added=False)
        already=head_id in self.completed
        self.head_records[head_id]=row;self.completed.add(head_id)
        observe=bool(eligible_full_head_observation) and not already
        if observe:self.fresh_heads[head_id]=deepcopy(row)
        return dict(passed=True,already_complete_at_start=already,completed_heads=len(self.completed),
            rate_observation_added=observe,actual_time_still_charged_by_scheduler=True)

    def project(self,activity_seconds):
        activity=number(activity_seconds,'cumulative active seconds')
        fresh=list(self.fresh_heads.values())
        content=self.seed_content+[v['content_duration_total'] for v in fresh]
        overhead=self.seed_noncontent+[v['noncontent_seconds'] for v in fresh]
        mean_content=sum(content)/len(content);mean_overhead=sum(overhead)/len(overhead)
        head_rate=mean_content+max(mean_overhead,self.cold_head_floor)
        role_rate=max([self.seed_role_floor,*[v['seconds'] for v in self.cold_roles.values()]])
        remaining_heads=960-len(self.completed);remaining_roles=120-len(self.prepared)
        raw_heads=remaining_heads*head_rate;raw_roles=remaining_roles*role_rate
        floor=REGISTERED_TRANSFER_ALLOCATED*remaining_heads/960
        observed=SAFETY*(raw_heads+raw_roles);remaining=max(floor,observed)
        projected=activity+remaining+self.reserve
        maximum=max(c+max(o,self.cold_head_floor) for c,o in zip(content,overhead))
        stress=activity+max(floor,SAFETY*(remaining_heads*maximum+raw_roles))+self.reserve
        return dict(passed=True,version=VERSION,activity_seconds=activity,hard_seconds=self.hard,
            forecast_gate_seconds=self.gate,closeout_reserve_seconds=self.reserve,evaluation_remaining_seconds=0.,
            source_evaluation_already_complete=True,safety_multiplier=SAFETY,
            completed_heads=len(self.completed),total_heads=960,remaining_heads=remaining_heads,
            prepared_roles=len(self.prepared),total_roles=120,remaining_roles=remaining_roles,
            mean_full_content_seconds=mean_content,mean_noncontent_seconds=mean_overhead,
            cold_noncontent_floor_seconds=self.cold_head_floor,future_head_seconds=head_rate,
            future_role_preparation_seconds=role_rate,head_rate_observations=len(content),
            fresh_full_head_rate_observations=len(fresh),cold_role_rate_observations=len(self.cold_roles),
            remaining_head_raw_seconds=raw_heads,remaining_role_raw_seconds=raw_roles,
            registered_remaining_floor_seconds=floor,measured_remaining_seconds=observed,
            remaining_transfer_seconds=remaining,projected_cumulative_seconds=projected,
            projected_cumulative_hours=projected/3600.,diagnostic_full_gate_passed=projected<=self.gate,
            full_gate_excess_seconds=max(0.,projected-self.gate),full_resume_authorization_issued=False,
            max_head_stress_projected_seconds=stress,max_head_stress_report_only=True,
            original_24h_profile_flag=self.old_unit_forecast['diagnostic_full_gate_passed'],
            old_reports_and_stop_flags_unchanged=True,
            user_approved_budget_change_only=True,models_losses_permissions_numerical_gates_unchanged=True,
            replayed_completed_work_not_used_as_fast_rate=True,role_setup_not_repeated_for_every_head=True)

    def state(self):
        return deepcopy(dict(version=VERSION,hard_seconds=self.hard,forecast_gate_seconds=self.gate,closeout_reserve_seconds=self.reserve,
            seed_profile=self.seed_profile,old_unit_forecast=self.old_unit_forecast,
            head_registry=self.head_registry,registered_roles=sorted(self.roles),
            completed_head_ids=sorted(self.completed),prepared_role_ids=sorted(self.prepared),
            role_records=self.role_records,head_records=self.head_records,
            cold_role_observations=self.cold_roles,fresh_head_observations=self.fresh_heads))

    to_dict=state

    @classmethod
    def from_state(cls,state):
        require(state.get('version')==VERSION,'recognized work-unit ledger state')
        result=cls(state['seed_profile'],state['old_unit_forecast'],state['head_registry'],state['registered_roles'],
            hard_seconds=state['hard_seconds'],forecast_gate_seconds=state['forecast_gate_seconds'],
            closeout_reserve_seconds=state['closeout_reserve_seconds'])
        # Replay metadata callbacks to validate their relationships instead of
        # trusting independently mutable count/rate sets in a saved dictionary.
        for row in state['role_records'].values():
            values=deepcopy(row);role=values.pop('role_id');seconds=values.pop('seconds')
            result.record_role(role,seconds,**values)
        for row in state['head_records'].values():
            values=deepcopy(row);head=values.pop('head_id');seconds=values.pop('seconds')
            result.record_head(head,seconds,**values)
        require(result.state()==state,'saved work counts and eligible rate observations reconcile')
        return result
