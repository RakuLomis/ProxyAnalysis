"""All whitelisted fields with prefix ancestors, root, and the upstream virtual sink."""
from .contract import EXPERT_FIELDS


def build_graphs():
    import torch
    result={}
    for expert,fields in EXPERT_FIELDS.items():
        nodes={'root','__VIRTUAL_SINK__'}; edges=set()
        for field in fields:
            parts=field.split('.')
            prefixes=['.'.join(parts[:i]) for i in range(1,len(parts)+1)]
            nodes.update(prefixes)
            edges.add(('root',prefixes[0]))
            edges.update(zip(prefixes[:-1],prefixes[1:]))
        ordered=sorted(nodes); indices={node:i for i,node in enumerate(ordered)}
        directed=set()
        for a,b in edges:
            directed.add((indices[a],indices[b]));directed.add((indices[b],indices[a]))
        sink=indices['__VIRTUAL_SINK__']
        for node,index in indices.items():
            if index!=sink:directed.add((sink,index));directed.add((index,sink))
        result[expert]=dict(all_nodes=ordered,real_nodes=sorted(fields),field_to_node_idx=indices,
                           edge_index=torch.tensor(sorted(directed),dtype=torch.long).T.contiguous())
    return result
