"""Exact role-owned raw cache reader and differentiable packet ownership input."""
import numpy as np
from . import common as c, cache, field_codec
from .schedules import ReadCapability,require_read


class Reader:
    def __init__(self,book,scope_id,inner_repeat,arm,clock):
        self.book,self.clock,self.arm=book,clock,arm
        self.scope=next(s for s in book['scopes'] if s['id']==scope_id)
        byid={r['session_id']:r for r in book['visits']}
        if inner_repeat is not None:c.require(inner_repeat in self.scope['inner_repeats'],'legal inner repeat')
        self.train=[byid[s] for s in self.scope['train'] if inner_repeat is None or byid[s]['repetition']!=inner_repeat]
        self.validation=[byid[s] for s in self.scope['train'] if inner_repeat is not None and byid[s]['repetition']==inner_repeat]
        self.inner_repeat=inner_repeat
        self.capability=ReadCapability(arm,tuple(r['session_id'] for r in self.train),
            tuple(r['session_id'] for r in self.validation),tuple(self.scope['test']))
        self.packages={}
        self.encoded={}

    def get(self,row,side,*,split='train'):
        require_read(self.capability,arm=self.arm,side=side,session_id=row['session_id'],split=split)
        key=row['session_id'],side
        # Every projection, including in-memory hits, has a role check above.
        if key not in self.packages:
            package,certificate=cache.extract_authorized(self.book,row,side,self.capability,self.clock,
                            scope_id=self.scope['id'],inner_repeat=self.inner_repeat,split=split)
            c.require(certificate['passed'],'only quality-qualified raw packets enter model data')
            self.packages[key]=package
        return self.packages[key]

    def prepare_raw(self,require_pre=False):
        for row in self.train:
            self.clock.guard()
            self.get(row,'post')
            if require_pre:self.get(row,'pre')
            self.clock.progress('P2-role-fields',scope=self.scope['id'],inner_repeat=self.inner_repeat,
                                prepared_packages=len(self.packages),expected=len(self.train)*(2 if require_pre else 1))
        post={row['session_id']:self.get(row,'post') for row in self.train}
        return field_codec.fit(post,[r['session_id'] for r in self.train])

    def batch(self,indices,side,codec):
        return self.batch_rows([self.train[index] for index in indices],side,codec,split='train')

    def batch_rows(self,rows,side,codec,*,split,pipeline_state=None):
        import torch
        if split=='test':
            from dataclasses import replace
            from .pipeline import PipelineState
            c.require(side=='post' and isinstance(pipeline_state,PipelineState),'test post requires authenticated pipeline object')
            pipeline_state.authorize('test_post')
            configuration=pipeline_state.contract['configuration']
            allowed=configuration.get('scope_ids',[configuration.get('scope_id')])
            c.require(self.scope['id'] in allowed,'model barrier belongs to requested role')
            self.capability=replace(self.capability,models_sealed=True)
        c.require(codec['train_post_ids']==sorted(r['session_id'] for r in self.train),'same-role training-post preprocessing')
        values_out={};presences=[];observations=[];connections=[];parents=[]
        codec_key=c.digest(codec)
        for parent,row in enumerate(rows):
            package=self.get(row,side,split=split)
            key=row['session_id'],side,codec_key
            if key not in self.encoded:
                values,presence,observed=field_codec.transform(package['records'],codec)
                mapping={v:i for i,v in enumerate(sorted({r['conn_key'] for r in package['records']}))}
                local=torch.tensor([mapping[r['conn_key']] for r in package['records']],device='cuda:0',dtype=torch.long)
                self.encoded[key]=values,presence,observed,local,len(mapping)
            values,presence,observed,local,count=self.encoded[key]
            for name,value in values.items():values_out.setdefault(name,[]).append(value)
            presences.append(presence);observations.append(observed)
            connections.append(local+len(parents));parents.extend([parent]*count)
        return dict(field_values={name:torch.cat(v,dim=0) for name,v in values_out.items()},
                    presence=torch.cat(presences,dim=0),observed=torch.cat(observations,dim=0)),\
            torch.cat(connections,dim=0),\
            torch.tensor(parents,dtype=torch.long,device='cuda:0')


def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--scope',default='S1-DOM-shadowsocks-1')
    parser.add_argument('--inner',type=int,default=2);args=parser.parse_args()
    clock=c.Clock();clock.guard()
    book=c.read(c.OUT/'p0/inventory.json')
    reader=Reader(book,args.scope,args.inner,'Full-P',clock)
    try:
        codec=reader.prepare_raw(True)
        folder=c.OUT/'engineering/role-fields'/args.scope/f'i{args.inner}'
        ref=c.put(folder/'codec.json',codec)
        c.put(folder/'complete.json',dict(passed=True,scope=args.scope,inner_repeat=args.inner,
              train_ids=[r['session_id'] for r in reader.train],packages=len(reader.packages),codec=ref,
              test_pre_reads=0,validation_pre_reads=0,activity_seconds=clock.activity()))
    except BaseException as error:
        clock.closing=True
        from datetime import datetime
        c.put(c.OUT/'stops'/('role-fields-'+datetime.now().strftime('%Y%m%dT%H%M%S')+'.json'),
              dict(reason=str(error),scope=args.scope,activity_seconds=clock.activity(),
                   completed_packages=len(reader.packages),full_experiment_started=False))
        raise
    finally:clock.closing=True;clock.seal_events()


if __name__=='__main__':
    import sys
    sys.path.insert(0,str(c.ROOT/'src'))
    main()
