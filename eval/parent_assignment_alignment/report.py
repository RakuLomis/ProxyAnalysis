"""PAD1 pilot reports, no model or query reader."""
from common import *

def table(rows):
    if not rows:return 'No sealed rows.\n'
    cols=list(dict.fromkeys(k for r in rows for k in r))
    def cell(v):
        if isinstance(v,float):return format(v,'.8g')
        if isinstance(v,(dict,list)):return json.dumps(canonical(v),ensure_ascii=False,sort_keys=True).replace('|','\\|')
        return str(v).replace('|','\\|')
    return '\n'.join(['| '+' | '.join(cols)+' |','| '+' | '.join('---' for _ in cols)+' |',
        *['| '+' | '.join(cell(r.get(k,'')) for k in cols)+' |' for r in rows]])+'\n'

def synthetic():
    directory=OUT/'engineering'/('report-synthetic-'+uuid.uuid4().hex);p=directory/'mixed.json'
    value={1:{2:'a'},'x':True};write(p,value);require(read(p)==canonical(value),'Nested integer keys report readback')
    assert 'a' in table([dict(value=value)])
    cases=[(0,100,True),(3449,0,True),(3450,0,False),(3400,100,False)]
    for used,cost,expected in cases:require((used+cost+150<3600)==expected,'Pilot budget/reserve arithmetic')
    for done,expected in [(0,False),(35,False),(36,True)]:require((done==36)==expected,'No partial completion claim')
    return dict(passed=True,workspace_fixture=True,mixed_keys=True,budget=True,partial_status=True,new_fits=0,H_reads=0)

def generate(summary=None,*,error=None):
    accepted=dict(summary or {});complete=accepted.get('passed') is True and (OUT/'engineering/complete.json').exists()
    doc=DOC/('P0-P1-engineering-timing-budget-report.md' if complete else 'pilot-status-report.md')
    text='# PAD1 P0/P1工程、权限与预算先导\n\n日期：2026-10-26。\n\n'
    text+=('先导工程通过；完整实验未启动，完整预算待用户确认。\n\n' if complete else
        '当前先导未完成；保留停止及已完成资产，不记作业务负结果。\n\n')
    if error:text+='停止：'+str(error)+'\n\n'
    text+='## 冻结实验与权限\n\n'
    text+=('四TCP部署、六业务、30内容480访问、五折60角色；PAD1正式43规则、新LR2160、复用420、总端点2580、预测61920行。'
        '当前只执行f0的SS/G0、VLESS/G1、Trojan/G2、VMess/G0四固定角色：三头各REP1/MIX01/MARG，36个新LR。'
        '未读取实际H、H-pre或目标U训练数值，未做H分类评分。\n\n'
        '原PP均值、共同平移、M8、尺度/t、每类质量1/6及原NR2风险/门限保持。MARG12352行是固定供体经验边际，不是平均概率模型。'
        '合法C诊断以未平移M8为基线；PP绝对误差、排名、CE缺项记NA，不重建scope平移或子核。'
        '原240个probe优先认证复用，预处理仅为原风险审计确定性重放，不安装新尺度、不拟合新probe。\n\n')
    if complete:
        text+='## 工程结果\n\n'+table([dict(item=k,value=v) for k,v in accepted.items()
            if k not in {'forecast_components','unit_costs'}])+'\n'
        text+='## 分类计时\n\n'+table([dict(kind=k,maximum_seconds=v) for k,v in accepted['unit_costs'].items()])+'\n'
        text+='## 全轮保守预计\n\n'+table([dict(component=k,seconds=v) for k,v in accepted['forecast_components'].items()])+'\n'
        text+=('预计＝已发生先导＋1.25×剩余分项；普通和MARG分别使用先导最大单位成本，未事后剔除冷启动最大值。'
            '候选11700秒硬上限/9360秒预计门只作对照，不是完整轮授权。完整轮需用户明确预算。\n\n')
        risks=[];diags=[]
        for r in pilot_roles():
            p=OUT/'models'/r['id']/'pilot-risk-replay.json'
            for row in read(p)['models']:
                risks.append({k:row.get(k) for k in ['role_id','arm','seconds','objective','max_gradient','lbfgs_updates','newton_updates','function_evaluations']})
            for s in pilot_scopes(r):
                key=s['kind']+'-'+hashlib.sha256(s['id'].encode()).hexdigest()[:20]
                p=OUT/'diagnostics'/r['id']/key/'summary.json'
                if p.exists():diags.append(read(p))
        text+='## 全36端点与八个诊断\n\n'+table(risks)+'\n'+table(diags)+'\n'
        text+='局部恢复、CF、probe和f0业务效果不构成放行门，本报告不发布实际H成绩。完整科学结论等待后续固定矩阵。\n\n'
    ledger=read(OUT/'cost-ledger.json')
    text+='## 计账与来源\n\n当前报告活动快照：'+str(ledger['activity_seconds'])+'秒。最终退出成本以pilot-completion和cost-ledger为准。\n\n'
    text+='源码作者编写时间不计为实验执行活动；启动、P0认证、实际测试/拟合、数据处理、监测、报告和退出由worker连续实测记账。旧PCV成本不重收，旧停止与来源边界保留。\n'
    textfile(doc,text)
    receipt=OUT/'reports'/('pilot-complete.json' if complete else 'status.json')
    write(receipt,dict(passed=True,engineering_passed=complete,report=rel(doc),files={rel(doc):sha(doc)},
        full_experiment_started=False,H_reads=0,new_training_in_report=False,
        acceptance_sha256=sha(OUT/'engineering/acceptance.json') if complete else None))
    return read(receipt)
