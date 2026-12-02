"""Training-post-only scalar preprocessing, preserving upstream field widths."""
from pathlib import Path
import numpy as np
import yaml
from . import common as c
from .contract import FIELDS, ENUMS


def embedding_config():
    raw = yaml.safe_load(c.fs(c.UPSTREAM/'Data/fields_embedding_configs_v1.yaml').read_text(encoding='utf-8'))
    config = {f:dict(raw['field_embedding_config'][f]) for f in FIELDS}
    c.require(all(v['type'] in ('numerical','categorical') and v['embedding_dim'] > 0 for v in config.values()),
              'exact safe upstream scalar embedding types')
    return config


def matrix(records):
    values = np.zeros((len(records),len(FIELDS)),dtype=np.float64)
    observed = np.zeros(values.shape,dtype=bool)
    for i,row in enumerate(records):
        c.require(set(row['values']) <= set(FIELDS), 'no undeclared numeric input')
        for j,field in enumerate(FIELDS):
            if field in row['values']:
                value = row['values'][field]
                c.require(np.isfinite(value) and value >= 0, 'finite nonnegative header value')
                values[i,j] = value; observed[i,j] = True
    return values,observed


def fit(post_packages, train_ids):
    c.require(post_packages and set(post_packages) == set(train_ids), 'only exact registered train-post packages')
    config = embedding_config()
    arrays = [matrix(post_packages[sid]['records']) for sid in sorted(train_ids)]
    values = np.concatenate([a[0] for a in arrays]); obs = np.concatenate([a[1] for a in arrays])
    from .contract import definition
    codec = dict(schema=definition()['schema'], train_post_ids=sorted(train_ids),config=config,
                 numerical={},vocab={},raw_training_rows=len(values))
    for j,field in enumerate(FIELDS):
        v = values[obs[:,j],j]
        if config[field]['type'] == 'numerical':
            transformed = np.log1p(v)
            mean = float(transformed.mean()) if len(v) else 0.
            scale = float(transformed.std()) if len(v) else 1.
            codec['numerical'][field] = dict(mean=mean,scale=scale if scale > 1e-12 else 1.,observed_rows=len(v))
        else:
            entries = list(ENUMS[field]) if field in ENUMS else sorted(set(v.astype(np.int64).tolist()))
            codec['vocab'][field] = {'__OOV__':0,**{str(value):i+1 for i,value in enumerate(entries)}}
    return codec


def transform(records, codec, *, device='cuda:0'):
    import torch
    from .contract import EXPERT_FIELDS
    values,obs = matrix(records)
    out = {}
    for j,field in enumerate(FIELDS):
        if codec['config'][field]['type'] == 'categorical':
            vocab=codec['vocab'][field]
            a=np.asarray([vocab.get(str(int(v)),0) if present else 0
                          for v,present in zip(values[:,j],obs[:,j])],dtype=np.int64)
            out[field]=torch.as_tensor(a,device=device)
        else:
            norm=codec['numerical'][field]
            a=np.where(obs[:,j],(np.log1p(values[:,j])-norm['mean'])/norm['scale'],0.).astype(np.float32)
            out[field]=torch.as_tensor(a[:,None],device=device)
    names=sorted(EXPERT_FIELDS)
    presence=np.column_stack([obs[:,[FIELDS.index(f) for f in EXPERT_FIELDS[name]]].any(1) for name in names])
    return out, torch.as_tensor(presence,device=device,dtype=torch.float32),torch.as_tensor(obs,device=device)


def write_model_files(codec, folder):
    folder=Path(folder); c.fs(folder).mkdir(parents=True,exist_ok=True)
    config_path,vocab_path=folder/'field-embedding.yaml',folder/'vocabulary.yaml'
    for path,data in ((config_path,{'field_embedding_config':codec['config']}),(vocab_path,codec['vocab'])):
        c.fs(path).write_text(yaml.safe_dump(data,sort_keys=True),encoding='utf-8')
    return config_path,vocab_path
