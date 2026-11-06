"""Pure RFD1 weighted-risk algebra, independent of I/O and old controllers.

Fraction coefficients authenticate the mathematical experiment.  Certified
float64 arrays authenticate historical corners separately.  In particular,
the builder never replaces old ``.9 * mass`` values with a newly rounded
rational quotient merely to make a manifest look exact.
"""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from fractions import Fraction
import hashlib
from itertools import product

import torch
import torch.nn.functional as F


M = 8
LP_CORNER = 'P-C1-D05-BOLD-MN'
FP_CORNER = 'P-C0-D50-BRR-MR'
REFERENCES = ('S-4', 'RR-0', 'OLD-0', 'G-LP4', 'G-FP')
MASS_TOLERANCE = 1e-12
NUMERIC_TOLERANCE = 1e-10
ROW_COUNTS = {'source': {'S':336, 'RR':96, 'native':1152, 'aligned':384,
                         'source':144, 'target_C':48, 'real_U':48, 'full_C':240},
              'outer': {'S':640, 'RR':160, 'native':2304, 'aligned':768,
                        'source':288, 'target_C':64, 'real_U':96, 'full_C':448}}


def require(ok, message):
    if not bool(ok): raise RuntimeError('RFD1 risk builder: ' + str(message))


def _fraction(value):
    require(isinstance(value, (str, int)) and not isinstance(value, bool), 'explicit rational manifest coefficient')
    return Fraction(value)


def _expected_coefficients(c, d, b, m):
    rho = Fraction(1,20) if d == 0 else Fraction(1,2)
    C = {'X_C':Fraction(1,4), 'A_C':Fraction(1,4)-Fraction(c,40), 'T_C':Fraction(1,2)}
    if c: C['P_N_C'] = Fraction(1,40)
    U = {'P_%s_U' % m:rho}
    if b == 'OLD': U.update(X_U=(1-rho)*Fraction(10,19), A_U=(1-rho)*Fraction(9,19))
    else: U['R_U'] = 1-rho
    return C, U


def validate_manifest(manifest):
    """No trusted static_checks flag substitutes for an exact formula replay."""
    require(isinstance(manifest, dict) and manifest.get('M') == 8 and manifest.get('classes') == 6
            and manifest.get('dimensions') == 167 and manifest.get('t') == 4
            and _fraction(manifest.get('lambda_x')) == Fraction(1,400)
            and manifest.get('bias_regularized') is False, 'fixed M8/x167/six-class/t4 original objective')
    rows = manifest.get('arms')
    require(isinstance(rows, list) and len(rows) == 21, 'exact21 fixed rules')
    names = [row.get('arm') for row in rows]
    require(len(set(names)) == 21, 'unique rule identities')
    lookup = {row['arm']:row for row in rows}
    expected_core = {}
    for c,d,b,m in product((0,1),(0,1),('OLD','RR'),('N','R')):
        name = 'P-C%d-D%s-B%s-M%s' % (c,'05' if d == 0 else '50',b,m)
        expected_core[name] = (c,d,b,m)
    require(set(names) == set(expected_core) | set(REFERENCES), 'complete four-factor grid and five references')
    expected_references = {
        'S-4': ({'X_C':Fraction(1,4),'A_C':Fraction(1,4),'T_C':Fraction(1,2)},
                {'X_U':Fraction(1,2),'A_U':Fraction(1,2)}),
        'RR-0': ({'X_C':Fraction(1,4),'A_C':Fraction(1,4),'T_C':Fraction(1,2)}, {'R_U':Fraction(1)}),
        'OLD-0': ({'X_C':Fraction(1,4),'A_C':Fraction(1,4),'T_C':Fraction(1,2)},
                  {'X_U':Fraction(10,19),'A_U':Fraction(9,19)}),
        'G-LP4': ({'X_C':Fraction(1,4),'A_C':Fraction(9,40),'G_N_C':Fraction(1,40),'T_C':Fraction(1,2)},
                  {'X_U':Fraction(1,2),'A_U':Fraction(9,20),'G_N_U':Fraction(1,20)}),
        'G-FP': ({'X_C':Fraction(1,4),'A_C':Fraction(1,4),'T_C':Fraction(1,2)},
                 {'R_U':Fraction(1,2),'G_R_U':Fraction(1,2)})}
    for name, row in lookup.items():
        coefficients = tuple({key:_fraction(value) for key,value in row[field].items()}
                             for field in ('C_class_coefficients','U_class_coefficients'))
        expected = _expected_coefficients(*expected_core[name]) if name in expected_core else expected_references[name]
        require(coefficients == expected and all(sum(part.values()) == 1 and min(part.values()) > 0
                for part in coefficients), 'rule rational coefficients: '+name)
        if name in expected_core:
            c,d,b,m = expected_core[name]
            factor = row.get('factors')
            require(factor == dict(C=c,D=d,B=b,M=m,rho='1/20' if d == 0 else '1/2'), 'factor code matches coefficients')
        for level in ('source','outer'):
            n = ROW_COUNTS[level]['source']//6
            ct = ROW_COUNTS[level]['target_C']//4
            count = 0
            for domain, part in zip(('C','U'), coefficients):
                for atom, coeff in part.items():
                    perclass = ct if atom == 'T_C' else n*M if atom.startswith(('P_','G_')) else n
                    count += (4 if domain == 'C' else 2)*perclass
                    require(_fraction(row['per_equal_row_mass'][level][domain][atom]) == coeff/(6*perclass),
                            'manifest equal-row mathematical mass: '+name+'/'+atom)
            require(row['positive_row_counts'][level] == count, 'positive-row scope count: '+name)
        C,U = coefficients
        generated = sum(value for key,value in C.items() if key.startswith(('P_','G_')))*Fraction(4,6)
        generated += sum(value for key,value in U.items() if key.startswith(('P_','G_')))*Fraction(2,6)
        require(_fraction(row['global_generation_mass']) == generated, 'global generated loss quality')
    contrasts = manifest.get('primary_contrasts')
    require(isinstance(contrasts,list) and len(contrasts) == 7
            and {row['name'] for row in contrasts} == {'E_C','E_D','E_B','E_M','I_CD','I_DB','I_BM'},
            'four main effects plus three fixed interactions')
    for contrast in contrasts:
        actual = {key:_fraction(value) for key,value in contrast['coefficients'].items()}
        expected = {}
        for name,(c,d,b,m) in expected_core.items():
            signs = dict(C=2*c-1,D=2*d-1,B=1 if b=='RR' else -1,M=1 if m=='R' else -1)
            letters = contrast['name'].split('_')[1]
            expected[name] = Fraction(signs[letters],8) if len(letters)==1 else Fraction(signs[letters[0]]*signs[letters[1]],4)
        require(actual == expected and sum(actual.values()) == 0, 'manifest contrast coefficients/units')
    boot = manifest.get('bootstrap',{})
    require(boot.get('draws') == 10000 and boot.get('per_layer_comparisons') == 7
            and _fraction(boot.get('coverage')) == Fraction(139,140)
            and _fraction(boot.get('tail_probability')) == Fraction(1,280)
            and boot.get('separate_layer_families') is True, 'separate seven-effect bootstrap contracts')
    return lookup


def _scope(scope):
    level = scope.get('level',scope.get('kind'))
    require(level in ROW_COUNTS and scope.get('kind') == level, 'explicit original source/outer scope')
    sizes = ROW_COUNTS[level]
    require(isinstance(scope.get('id'),str) and scope['id'] and len(scope.get('missing',[])) == 2
            and len(set(scope['missing'])) == 2 and set(scope['missing']) <= set(range(6))
            and len(scope.get('sources',[])) == len(set(scope['sources'])) == (2 if level=='source' else 3)
            and scope.get('target') not in scope['sources'], 'registered deployment/label mask')
    require(len(scope['train_contents']) == (18 if level=='source' else 24)
            and len(scope['C_contents']) == (12 if level=='source' else 16)
            and len(scope['U_contents']) == (6 if level=='source' else 8)
            and set(scope['C_contents']).isdisjoint(scope['U_contents'])
            and set(scope['C_contents']) | set(scope['U_contents']) == set(scope['train_contents'])
            and len(scope['validation_contents']) == 6
            and set(scope['train_contents']).isdisjoint(scope['validation_contents']), 'whole-content training isolation')
    return level,sizes


def _arrays(data, rows, *, weighted=False):
    require(isinstance(data,dict) and {'x','y'} <= set(data), 'explicit fixed feature/label atoms')
    x,y = data['x'],data['y']
    require(isinstance(x,torch.Tensor) and isinstance(y,torch.Tensor) and x.is_cuda and y.is_cuda
            and x.dtype==torch.float64 and y.dtype==torch.long and x.device==y.device
            and x.shape==(rows,167) and y.shape==(rows,) and bool(torch.isfinite(x).all())
            and bool(((y>=0)&(y<6)).all()), 'finite CUDA64 x167 and six-class long labels')
    if weighted:
        mass=data.get('mass')
        require(isinstance(mass,torch.Tensor) and mass.is_cuda and mass.device==x.device
                and mass.dtype==torch.float64 and mass.shape==(rows,) and bool(torch.isfinite(mass).all())
                and bool((mass>0).all()), 'positive same-device original float64 mass')
        total=abs(float(mass.sum())-1.)
        classes=F.one_hot(y,6).to(mass.dtype).T@mass
        error=float((classes-1/6).abs().max())
        require(total<=MASS_TOLERANCE and error<=MASS_TOLERANCE, 'original total1/class1/6 risk')
        return dict(rows=rows,total_mass_error=total,class_mass_error=error)
    return dict(rows=rows)


def _slice(data, index):
    result={key:data[key][index] for key in ('x','y','mass') if key in data}
    ix = torch.arange(len(data['x']),device=data['x'].device)[index].detach().cpu().tolist()
    old=data.get('members')
    if old is not None:
        require(isinstance(old,list) and len(old)==len(data['x']), 'complete original member ledger')
        result['members']=[deepcopy(old[i]) for i in ix]
    return result


def _u(y, scope):
    return torch.isin(y,torch.tensor(scope['missing'],dtype=y.dtype,device=y.device))


def _same(actual, expected, message):
    require(all(torch.equal(actual[key],expected[key]) for key in ('x','y','mass')),message)


def _numeric(actual,expected,message):
    require(actual.shape==expected.shape,message+' shape')
    error=float((actual-expected).abs().max())
    require(error<=NUMERIC_TOLERANCE*max(1.,float(expected.abs().max())),message)
    return error


def _identity(member):
    parent=member.get('parent_token',member.get('visit_token'))
    require(parent is not None and str(parent) and isinstance(member.get('view'),int), 'parent/view identity')
    return str(parent),int(member['view'])


def _lineage(data,scope,parents_per_class, *, only_U=False):
    members=data.get('members')
    require(isinstance(members,list) and len(members)==len(data['x']), 'native/aligned views require complete members')
    ys=data['y'].detach().cpu().tolist();groups=defaultdict(list);seen=set()
    allowed=set(scope['U_contents'] if only_U else scope['train_contents'])
    for i,(member,label) in enumerate(zip(members,ys)):
        require(isinstance(member,dict) and member.get('class_id')==label
                and member.get('content_id') in allowed
                and member.get('source_deployment',member.get('protocol')) in scope['sources'],
                'generated lineage is legal source training content/class')
        key=_identity(member);require(key not in seen,'duplicate original parent/view');seen.add(key)
        groups[key[0]].append(i)
    counts=defaultdict(int);content_classes=defaultdict(set);classes=defaultdict(int)
    for parent,indices in groups.items():
        rows=[members[i] for i in indices]
        require(len(rows)==8 and sorted(row['view'] for row in rows)==list(range(8))
                and all(len({row.get(key) for row in rows})==1 for key in ('class_id','content_id'))
                and len({row.get('source_deployment',row.get('protocol')) for row in rows})==1,
                'same-class/content/source complete M8 parent')
        row=rows[0];label=row['class_id'];classes[label]+=1
        counts[(row.get('source_deployment',row.get('protocol')),row['content_id'])]+=1
        content_classes[row['content_id']].add(label)
    labels=set(scope['missing']) if only_U else set(range(6))
    require(set(classes)==labels and all(classes[label]==parents_per_class for label in labels)
            and set(counts)=={(source,content) for source in scope['sources'] for content in allowed}
            and all(count==4 for count in counts.values())
            and all(len(value)==1 for value in content_classes.values()), 'complete parent/repetition/source support')
    return dict(parents=len(groups),rows=len(members),identity_keys=seen)


def _aligned_to(data, template):
    lookup={_identity(row):i for i,row in enumerate(data['members'])}
    require(len(lookup)==len(data['x']) and set(lookup)=={_identity(row) for row in template['members']},
            'native/aligned complete identical parent-view set')
    indices=torch.tensor([lookup[_identity(row)] for row in template['members']],device=data['x'].device)
    result=_slice(data,indices)
    require(torch.equal(result['y'],template['y']), 'native/aligned parent labels')
    for actual,expected in zip(result['members'],template['members']):
        require(actual['content_id']==expected['content_id'] and
                actual.get('source_deployment',actual.get('protocol'))==expected.get('source_deployment',expected.get('protocol')),
                'native/aligned identity attributes')
    return result


def _mean(data,label):
    selected=data['y']==int(label)
    require(bool(selected.any()),'nonempty class')
    weight=data.get('mass')
    if weight is None:return data['x'][selected].mean(0)
    mass=weight[selected];return (mass/mass.sum())@data['x'][selected]


def _sha(value):
    return hashlib.sha256(value.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def _attach(block,name):
    """Own member copies; never rewrite a producer's row metadata."""
    result={key:block[key] for key in ('x','y','mass')}
    old=block.get('members')
    require(old is None or len(old)==len(block['x']),'atom member coverage')
    result['members']=[]
    for index in range(len(block['x'])):
        row={} if old is None else deepcopy(old[index])
        row.update(source_atom=name,source_atom_row=index)
        result['members'].append(row)
    return result


def _join(blocks):
    require(bool(blocks),'nonempty positive-mass risk')
    result={key:torch.cat([block[key] for block in blocks]) for key in ('x','y','mass')}
    members=[]
    masses=result['mass'].detach().cpu().tolist();ys=result['y'].detach().cpu().tolist()
    for block in blocks:
        for old in block['members']:
            row=deepcopy(old);i=len(members)
            if 'within_class_mass' in row:row['producer_within_class_mass']=row['within_class_mass']
            row.update(row_index=i,class_id=ys[i],sample_mass=masses[i],within_class_mass=6*masses[i])
            members.append(row)
    result['members']=members
    return result


def _weight(block,mass,name):
    require(mass.shape==block['y'].shape and bool((mass>0).all()),'positive atom-slot mass')
    return _attach(dict(block,mass=mass),name)


def _native_lp(strong,native,n,nc,scope):
    """Canonical old .9/.1 expression, used only if caller has no corner."""
    source=_slice(strong,slice(0,n));aux=_slice(strong,slice(n,2*n));target=_slice(strong,slice(2*n,2*n+nc))
    masses=torch.empty_like(native['y'],dtype=torch.float64)
    for label in range(6):
        take=source['y']==label;base=source['mass'][take]
        require(bool(take.any()) and bool(torch.eq(base,base[:1]).all()),'canonical source parent quality within class')
        masses[native['y']==label]=.1*base[0]/8
    return _join([_attach(source,'X'),_weight(aux,.9*aux['mass'],'A'),_weight(native,masses,'native-M8'),_attach(target,'T')])


def _check_corner(corner,expected_count):
    _arrays(corner,expected_count,weighted=True)
    require(isinstance(corner.get('members'),list) and len(corner['members'])==expected_count,
            'canonical ordered corner member coverage')


def _canonical_split(lp,n,nc,native,scope):
    source=_slice(lp,slice(0,n));aux=_slice(lp,slice(n,2*n))
    generated=_slice(lp,slice(2*n,2*n+n*8));target=_slice(lp,slice(2*n+n*8,2*n+n*8+nc))
    aligned=_aligned_to(generated,native)
    require(torch.equal(aligned['x'],native['x']) and torch.equal(aligned['y'],native['y']),
            'canonical native M8 values match by own parent/view identity')
    return dict(X=source,A=aux,N=aligned,N_original=generated,T=target)


def _actual_manifest_quality(data,row,scope,slots):
    """Check math class coefficients independently of rounded canonical bytes."""
    missing=set(scope['missing']);total=defaultdict(float)
    require(len(slots)==len(data['x']),'every row has an independent atomic risk-slot label')
    for slot,y,w in zip(slots,data['y'].detach().cpu().tolist(),data['mass'].detach().cpu().tolist()):
        total[(int(y),slot)]+=w
    maximum=0.
    for label in range(6):
        coefficients=row['U_class_coefficients'] if label in missing else row['C_class_coefficients']
        for atom,coefficient in coefficients.items():
            error=abs(total.get((label,atom),0.)-float(_fraction(coefficient)/6))
            maximum=max(maximum,error)
        require({atom for y,atom in total if y==label}==set(coefficients), 'exact atomic support per class')
    require(maximum<=MASS_TOLERANCE,'actual per-slot f64 matches rational class coefficients')
    return maximum


def _canonical_slots(key,data,n,nc,scope,sizes):
    """Read-only row→atom map; no metadata is written back into a corner."""
    ys=data['y'].detach().cpu().tolist();missing=set(scope['missing'])
    if key=='canonical_S':
        return [('X_' if i<n else 'A_')+('U' if ys[i] in missing else 'C')
                if i<2*n else 'T_C' for i in range(len(ys))]
    if key in ('canonical_LP','canonical_GLP'):
        kind='P' if key=='canonical_LP' else 'G'
        return [('X_' if i<n else 'A_' if i<2*n else kind+'_N_')+('U' if ys[i] in missing else 'C')
                if i<2*n+n*8 else 'T_C' for i in range(len(ys))]
    csource=4*(n//6)
    cslots=['X_C']*csource+['A_C']*csource+['T_C']*nc
    require(len(cslots)==sizes['full_C'],'canonical full C row-slot counts')
    if key=='canonical_FRR':return cslots+['R_U']*sizes['real_U']
    kind='P' if key=='canonical_FP' else 'G'
    return cslots+['R_U']*sizes['real_U']+[kind+'_R_U']*sizes['aligned']


@torch.no_grad()
def build(scope,atoms,manifest):
    """Return 21 frozen risks and independent math/float/canonical audits."""
    definitions=validate_manifest(manifest);level,sizes=_scope(scope)
    require(isinstance(atoms,dict) and {'S','RR','P_N','G_N','P_R','G_R','mu','scale'}<=set(atoms),
            'all fixed scope atom capabilities')
    n,nc=sizes['source'],sizes['target_C'];missing=scope['missing']
    strong,rr=atoms['S'],atoms['RR']
    input_quality={'S':_arrays(strong,sizes['S'],weighted=True),'RR':_arrays(rr,sizes['RR'],weighted=True)}
    for key in ('mu','scale'):
        value=atoms[key]
        require(isinstance(value,torch.Tensor) and value.shape==(167,) and value.is_cuda
                and value.dtype==torch.float64 and value.device==strong['x'].device
                and bool(torch.isfinite(value).all()) and (key!='scale' or bool((value>0).all())),
                'one finite frozen post coordinate')
    require(all(data['x'].device==strong['x'].device for data in (rr,atoms['P_N'],atoms['G_N'],atoms['P_R'],atoms['G_R'])),
            'same device for all original atoms')
    require(torch.equal(strong['y'][:n],strong['y'][n:2*n]) and not bool(_u(rr['y'][:nc],scope).any())
            and bool(_u(rr['y'][nc:],scope).all()), 'original source/main/CORAL and RR C/U order')
    source=_slice(strong,slice(0,n));aux=_slice(strong,slice(n,2*n));target=_slice(strong,slice(2*n,2*n+nc))
    real_u=_slice(rr,slice(nc,None))
    require(torch.equal(target['x'],rr['x'][:nc]) and torch.equal(target['y'],rr['y'][:nc])
            and torch.equal(target['mass']*2,rr['mass'][:nc]), 'S/RR exact targetC input and distinct old quality')
    for label in range(6):
        require(int((source['y']==label).sum())==n//6,'balanced original source business support')
    full_c=_slice(strong,~_u(strong['y'],scope))
    require(len(full_c['x'])==sizes['full_C'],'original full C support')
    canonical={};native={};aligned={};translation=[];lineage={};lp_parts={}
    for kind in ('P','G'):
        native[kind]=atoms[kind+'_N'];raw_aligned=atoms[kind+'_R']
        _arrays(native[kind],sizes['native']);_arrays(raw_aligned,sizes['aligned'])
        lineage[kind+'_N']=_lineage(native[kind],scope,n//6)
        lineage[kind+'_R']=_lineage(raw_aligned,scope,n//6,only_U=True)
        native_u=_slice(native[kind],_u(native[kind]['y'],scope))
        aligned[kind]=_aligned_to(raw_aligned,native_u)
        for label in missing:
            take=native_u['y']==label;delta=aligned[kind]['x'][take]-native_u['x'][take]
            mean_native=native_u['x'][take].mean(0);mean_aligned=aligned[kind]['x'][take].mean(0)
            rrmean=_mean(real_u,label)
            constant_error=_numeric(delta,delta[:1].expand_as(delta),'stop_material_not_pure_translation')
            centered_error=_numeric(aligned[kind]['x'][take]-mean_aligned,native_u['x'][take]-mean_native,
                                    'stop_material_not_pure_translation centered')
            center_error=_numeric(mean_aligned,rrmean,'old aligned U mean differs from legal RR')
            translation.append(dict(kind=kind,class_id=label,constant_translation_error=constant_error,
                centered_error=centered_error,RR_center_error=center_error,
                native_centered_sha256=_sha(native_u['x'][take]-mean_native),
                aligned_centered_sha256=_sha(aligned[kind]['x'][take]-mean_aligned),
                bitwise_centered_identity_claimed=False))
        key='canonical_LP' if kind=='P' else 'canonical_GLP'
        lp=atoms.get(key)
        if lp is None:lp=_native_lp(strong,native[kind],n,nc,scope)
        _check_corner(lp,2*n+n*8+nc);parts=_canonical_split(lp,n,nc,native[kind],scope)
        _same(parts['X'],source,'canonical LP raw-source rows/quality')
        require(torch.equal(parts['A']['x'],aux['x']) and torch.equal(parts['A']['y'],aux['y'])
                and torch.equal(parts['A']['mass'],.9*aux['mass']), 'canonical LP .9 original auxiliary quality')
        _same(parts['T'],target,'canonical LP target rows/quality')
        for label in range(6):
            take=parts['N']['y']==label
            expected=.1*source['mass'][source['y']==label][0]/8
            require(torch.equal(parts['N']['mass'][take],expected.expand(int(take.sum()))),
                    'canonical LP .1 times original parent mass per M8')
        canonical[key]=lp;lp_parts[kind]=parts
    # Full-C old exact objects, not a new reconstruction of their f64 bytes.
    canonical['canonical_S']=atoms.get('canonical_S',strong)
    _same(canonical['canonical_S'],strong,'canonical S exact old risk')
    frr=atoms.get('canonical_FRR')
    if frr is None:frr=_join([_attach(full_c,'Full-C'),_attach(real_u,'R_U')])
    _check_corner(frr,sizes['full_C']+sizes['real_U'])
    _same(_slice(frr,slice(0,sizes['full_C'])),full_c,'canonical F-RR complete C')
    _same(_slice(frr,slice(sizes['full_C'],None)),real_u,'canonical F-RR unchanged RR-U')
    canonical['canonical_FRR']=frr
    gen_high={};rr_high={}
    for kind in ('P','G'):
        name='canonical_FP' if kind=='P' else 'canonical_FG';fp=atoms.get(name)
        if fp is None:
            mass=torch.empty_like(aligned[kind]['y'],dtype=torch.float64)
            for label in missing:mass[aligned[kind]['y']==label]=float(Fraction(1,12)/int((aligned[kind]['y']==label).sum()))
            fp=_join([_attach(full_c,'Full-C'),_weight(real_u,.5*real_u['mass'],'R_U'),_weight(aligned[kind],mass,kind+'_R_U')])
        _check_corner(fp,sizes['full_C']+sizes['real_U']+sizes['aligned'])
        offset=sizes['full_C'];_same(_slice(fp,slice(0,offset)),full_c,'canonical F-P/G complete C')
        real=_slice(fp,slice(offset,offset+sizes['real_U']))
        require(torch.equal(real['x'],real_u['x']) and torch.equal(real['y'],real_u['y'])
                and torch.equal(real['mass'],.5*real_u['mass']), 'canonical half-RR positive slot')
        gen=_aligned_to(_slice(fp,slice(offset+sizes['real_U'],None)),aligned[kind])
        require(torch.equal(gen['x'],aligned[kind]['x']) and torch.equal(gen['y'],aligned[kind]['y']),
                'canonical F-P/G retains original aligned generated values')
        for label in missing:
            take=gen['y']==label
            _numeric(gen['mass'][take].sum(),gen['mass'].new_tensor(1/12),'canonical half-generated class quality')
        canonical[name]=fp;gen_high[kind]=gen;rr_high[kind]=real
    # Shared C blocks: C1 is extracted from the original LP expression. A
    # historical LP corner retains its whole original row order separately.
    cblocks={0:[_attach(_slice(source,~_u(source['y'],scope)),'X_C'),
                _attach(_slice(aux,~_u(aux['y'],scope)),'A_C'),_attach(target,'T_C')],
             1:[_attach(_slice(lp_parts['P']['X'],~_u(lp_parts['P']['X']['y'],scope)),'X_C'),
                _attach(_slice(lp_parts['P']['A'],~_u(lp_parts['P']['A']['y'],scope)),'A_C'),
                _attach(_slice(lp_parts['P']['N_original'],~_u(lp_parts['P']['N_original']['y'],scope)),'P_N_C'),
                _attach(lp_parts['P']['T'],'T_C')]}
    ubasis={};u_blocks={}
    xlow=_slice(lp_parts['P']['X'],_u(lp_parts['P']['X']['y'],scope))
    alow=_slice(lp_parts['P']['A'],_u(lp_parts['P']['A']['y'],scope))
    p_low=_slice(lp_parts['P']['N'],_u(lp_parts['P']['N']['y'],scope))
    for d,b,m in product((0,1),('OLD','RR'),('N','R')):
        rho=Fraction(1,20) if d==0 else Fraction(1,2)
        rows=[]
        if b=='OLD':
            multiplier=1. if d==0 else float(Fraction(10,19))
            rows += [_weight(xlow,xlow['mass']*multiplier,'X_U'),_weight(alow,alow['mass']*multiplier,'A_U')]
        else:
            mass=(rr_high['P']['mass'] if d==1 else float(1-rho)*real_u['mass'])
            rows += [_weight(real_u,mass,'R_U')]
        gen=p_low if m=='N' else aligned['P']
        gen_mass=p_low['mass'] if d==0 else gen_high['P']['mass']
        rows += [_weight(gen,gen_mass,'P_%s_U'%m)]
        u_blocks[(d,b,m)]=rows
    # The two certified corners can have different historical row ordering.
    # Use each corner's own ordered U rows at both levels of C, rather than
    # silently permuting only its C=0/1 partner during an otherwise fixed-C
    # comparison. M-geometry itself is checked by explicit parent/view maps.
    native_original=lp_parts['P']['N_original']
    u_blocks[(0,'OLD','N')]=[_attach(xlow,'X_U'),_attach(alow,'A_U'),
        _attach(_slice(native_original,_u(native_original['y'],scope)),'P_N_U')]
    fp=canonical['canonical_FP'];offset=sizes['full_C']
    u_blocks[(1,'RR','R')]=[_attach(_slice(fp,slice(offset,offset+sizes['real_U'])),'R_U'),
        _attach(_slice(fp,slice(offset+sizes['real_U'],None)),'P_R_U')]
    risks={};canonical_aliases={LP_CORNER:'canonical_LP',FP_CORNER:'canonical_FP',
        'G-LP4':'canonical_GLP','G-FP':'canonical_FG','RR-0':'canonical_FRR','S-4':'canonical_S'}
    quality={};math_error={};row_slots={}
    for row in manifest['arms']:
        name=row['arm']
        if name in canonical_aliases: risk=canonical[canonical_aliases[name]]
        elif row['factors'] is not None:
            factor=row['factors'];risk=_join(cblocks[factor['C']]+u_blocks[(factor['D'],factor['B'],factor['M'])])
        else:
            require(name=='OLD-0','unhandled predeclared reference')
            risk=_join(cblocks[0]+[_weight(xlow,xlow['mass']*float(Fraction(20,19)),'X_U'),
                                  _weight(alow,alow['mass']*float(Fraction(20,19)),'A_U')])
        quality[name]=_arrays(risk,row['positive_row_counts'][level],weighted=True)
        slots=(_canonical_slots(canonical_aliases[name],risk,n,nc,scope,sizes) if name in canonical_aliases
               else [member['source_atom'] for member in risk['members']])
        row_slots[name]=slots
        math_error[name]=_actual_manifest_quality(risk,row,scope,slots)
        risks[name]=risk
    # Canonical semantic checks use shared blocks, not a fingerprint made from
    # newly rounded fractions or a rewritten/reordered historical object.
    for kind,key in [('P','canonical_LP'),('G','canonical_GLP')]:
        generated=lp_parts[kind]['N']
        for label in range(6):
            total=float(generated['mass'][generated['y']==label].sum())
            expected=Fraction(1,120) if label in missing else Fraction(1,240)
            require(abs(total-float(expected))<=MASS_TOLERANCE,'canonical native LP generated class loss')
    require(risks[LP_CORNER] is canonical['canonical_LP'] and risks[FP_CORNER] is canonical['canonical_FP']
            and risks['G-LP4'] is canonical['canonical_GLP'] and risks['G-FP'] is canonical['canonical_FG']
            and risks['RR-0'] is canonical['canonical_FRR'] and risks['S-4'] is canonical['canonical_S'],
            'historical canonical objects preserved')
    return dict(risks=risks,row_slots=row_slots,audit=dict(passed=True,scope_id=scope['id'],level=level,arms=list(risks),rules=21,
        rows={name:len(risk['x']) for name,risk in risks.items()},quality=quality,
        actual_float_slot_mass_error=math_error,input_quality=input_quality,
        manifest_rational_replayed=True,canonical_object_aliases=canonical_aliases,
        caller_canonical_supplied={key:key in atoms for key in canonical_aliases.values()},
        original_corner_bytes_and_order_preserved=True,source_LP_is_new_recipe_extension=level=='source',
        float_quality_not_replaced_by_rational_division=True,translation=translation,
        native_parent_counts={name:value['parents'] for name,value in lineage.items()},
        C_blocks_shared_across_U_factors=True,U_blocks_shared_across_C_factor=True,
        OLD_real_weight_ratio='10/9',rho_values=['1/20','1/2'],new_generation=0,new_kernel_fits=0,
        target_U_training_numeric_reads=0,source_query_pre_reads=0,actual_H_reads=0))
