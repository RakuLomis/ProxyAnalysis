"""Verified stdlib durable journal shared with the accepted IT1-RR1 runtime."""
from pathlib import Path
import ast
import hashlib
import json
_root=Path(__file__).resolve().parents[2]
_index=json.loads((_root/'outputs/c-mean-task-alignment-20261020/it1-rr1-05/manifests/execution-code.json').read_text(encoding='utf-8'))
_name='eval/c_mean_task_alignment_it1_rr1/audit.py'
_source=_root/_name
assert hashlib.sha256(_source.read_bytes()).hexdigest()==_index['files'][_name]
exec(compile(ast.parse(_source.read_text(encoding='utf-8')),str(_source),'exec'),globals())

class ReceiptVerifier:
    """Incrementally verify an append-only prefix, then full-scan at closeout.

    Each byte and each intervening hash-link is checked once. This avoids
    re-reading an ever-growing full journal twice per progress boundary.
    Receipt acceptance rules and final full hash-chain validation are retained.
    """
    def __init__(self,path,run_id):
        self.path=Path(path)
        self.run_id=str(run_id)
        self.offset=0;self.count=0;self.previous=ZERO_HASH;self.last_prev=ZERO_HASH

    def verify(self,receipt):
        try:
            if not (receipt.get('durably_committed') is True and
                    receipt['run_id']==self.run_id and
                    Path(receipt['journal_path'])==self.path and
                    isinstance(receipt['byte_end'],int) and receipt['byte_end']>=self.offset):
                return False
            if receipt['byte_end']==self.offset:
                return (receipt['event_id']==self.count and receipt['entry_hash']==self.previous
                        and receipt['prev_hash']==self.last_prev)
            with self.path.open('rb') as stream:
                stream.seek(self.offset)
                raw=stream.read(receipt['byte_end']-self.offset)
            if len(raw)!=receipt['byte_end']-self.offset or not raw.endswith(b'\n'):return False
            previous=self.previous;count=self.count;last=None
            for line in raw.splitlines(keepends=True):
                if not line.endswith(b'\n'):return False
                value=json.loads(line)
                material={k:v for k,v in value.items() if k!='hash'}
                if not (value['id']==count+1 and value['run_id']==self.run_id and
                        value['prev_hash']==previous and
                        hashlib.sha256(_encoded(material)).hexdigest()==value['hash']):return False
                previous=value['hash'];count+=1;last=value
            if not (last and receipt['event_id']==count and receipt['entry_hash']==previous and
                    receipt['prev_hash']==last['prev_hash']):return False
            self.offset=receipt['byte_end'];self.count=count;self.previous=previous;self.last_prev=last['prev_hash']
            return True
        except (OSError,ValueError,TypeError,KeyError):return False

def run_incremental_test(out,run_id):
    testroot=Path(out)/'engineering/incremental-journal-test'
    journal=Journal(testroot,run_id+'-synthetic')
    check=ReceiptVerifier(journal.path,run_id+'-synthetic')
    first=journal.append(dict(type='synthetic_first'))
    assert check.verify(first)
    journal.append(dict(type='synthetic_intervening'))
    third=journal.append(dict(type='synthetic_final'))
    assert check.verify(third) and check.count==3
    assert not check.verify(dict(third,entry_hash='0'*64))
    assert not check.verify(dict(third,prev_hash='0'*64))
    assert validate_receipt(third) and verify_prefix(journal.path,run_id+'-synthetic')['complete']
    result=dict(passed=True,synthetic_only=True,actual_fsync=True,
        intermediate_records_validated=True,tampered_receipt_rejected=True,
        final_independent_full_chain_verified=True,new_scientific_fits=0,
        same_receipt_hash_and_byte_end_rules=True)
    write_json(Path(out)/'engineering/incremental-audit-tests.json',result)
    return result
