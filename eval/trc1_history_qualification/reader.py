"""Exact inherited SHA authority, authenticated same-buffer control parsing."""
import hashlib
import json
import os
from pathlib import Path
import time
from path_authority import Authority

def require(ok, message):
    if not ok: raise RuntimeError(message)

def digest(value):
    require(isinstance(value,str) and len(value)==64 and
            all(c in '0123456789abcdef' for c in value), 'Invalid exact SHA authority')
    return value

class Reader:
    def __init__(self,root,controls=None,payloads=None,sources=None,guard=lambda:None):
        self.root=Path(os.path.abspath(root));self.guard=guard
        self.authority=Authority(self.root,guard)
        self.audit=[];self.parse_count=0;self.open_count=0
        self.controls={};self.payloads={};self.sources={};self.integrity={}
        self.add(controls or {},'control');self.add(payloads or {},'payload')
        self.add(sources or {},'source')

    def path(self,path):
        raw=str(path)
        p=Path(raw)
        # Validate original spelling before Windows abspath removes dot suffixes.
        require('..' not in p.parts and all(not part.endswith((' ','.'))
            for part in p.parts if part not in (p.anchor,'/','\\')), 'Invalid lexical path')
        if not p.is_absolute():p=self.root/p
        p=Path(os.path.abspath(p))
        require(p.is_relative_to(self.root),'Read escaped workspace')
        parts=[x.lower().replace('_','-') for x in p.relative_to(self.root).parts]
        require('datasets' not in parts and p.suffix.lower() not in ('.pcap','.pcapng','.cap'),
                'Dataset/raw capture forbidden')
        require(not any(x.startswith(('h-pre','hpre','target-u','u-training','source-query-pre'))
                for x in parts),'Forbidden H-pre/U/source-query-pre path')
        return p

    def key(self,p):return os.path.normcase(str(self.path(p)))

    def add(self,mapping,channel):
        target={'control':self.controls,'payload':self.payloads,'source':self.sources,
                'integrity':self.integrity}[channel]
        for name,sha in mapping.items():
            p=self.path(name);key=self.key(p);sha=digest(sha)
            if channel=='control':require(p.suffix.lower() in ('.json','.md','.log','.jsonl'),'Control type')
            elif channel=='source':require(p.suffix=='.py' and p.is_relative_to(self.root/'eval'),'Source type')
            elif channel=='payload':
                require(p.is_relative_to(self.root/'outputs/task-risk-consistency-control-20261022/full-rr1-01')
                        and p.suffix.lower() in ('.pt','.parquet'),'Payload authority outside original stopped worker')
            require(key not in target or target[key][1]==sha,'Exact authority conflict')
            target[key]=(p,sha)

    def read(self,path,channel='control',expected=None):
        self.guard();p=self.path(path);key=self.key(p)
        table={'control':self.controls,'payload':self.payloads,'source':self.sources,
               'integrity':self.integrity}[channel]
        require(key in table,'Unpinned exact path rejected before open: '+str(p))
        pinned,sha=table[key]
        require(expected is None or digest(expected)==sha,'Conflicting requested digest')
        start=time.perf_counter()
        entry=dict(path=p.relative_to(self.root).as_posix(),channel=channel,expected_sha256=sha,
                   numeric_deserialization=False,started=start,opened=False)
        self.audit.append(entry)
        try:
            raw=self.authority.read(p);self.open_count+=1;entry['opened']=True
            actual=hashlib.sha256(raw).hexdigest();entry.update(bytes=len(raw),sha256=actual)
            require(actual==sha,'Pinned SHA mismatch: '+str(p))
            entry['passed']=True
            return raw
        except Exception as exc:
            entry.update(passed=False,error=f'{type(exc).__name__}: {exc}');raise
        finally:entry['seconds']=time.perf_counter()-start

    def read_json(self,path,expected=None):
        require(self.path(path).suffix=='.json','Only control JSON may be parsed')
        raw=self.read(path,'control',expected)
        def nonfinite(value):raise RuntimeError('Nonfinite control JSON: '+value)
        value=json.loads(raw.decode('utf-8-sig'),parse_constant=nonfinite)
        self.parse_count+=1
        return value

    def __call__(self,path):return self.read_json(path)
    def read_text(self,path):return self.read(path,'control').decode('utf-8-sig')
    def read_source(self,path,expected):return self.read(path,'source',expected)
    def hash_control(self,path,expected=None):
        self.read(path,'control',expected);return self.audit[-1]
    def hash_payload(self,path,expected=None):
        self.read(path,'payload',expected);return self.audit[-1]
