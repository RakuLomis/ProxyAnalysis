"""RR1 reads already sealed pilot clouds; never refits a C kernel."""
from legacy import install
install('c_oof.py',globals(),names={'_folds','_pack','_unpack','_accepted','prepare'})

def directory(r):
    return LEGACY/'C-oof'/r['id']

_legacy_prepare = prepare

def prepare(r):
    require((directory(r)/'complete.json').exists(),'RR1 pilot cannot create missing C scopes')
    return _legacy_prepare(r)

def target_frames(r,kind):
    require(False,'RR1 target provider requires explicit target_mode, not kernel kind')
