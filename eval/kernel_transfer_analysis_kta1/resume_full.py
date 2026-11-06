"""Explicit full-r2 I/O recovery entry; never reopens the stopped namespace."""
import os
from pathlib import Path
os.environ['KTA1_WORKSPACE_ROOT']=os.environ.get('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))
os.environ['KTA1_OUTPUT_RELATIVE']='outputs/kernel-transfer-analysis-kta1/run-01/full-r2'
os.environ['KTA1_FULL_NAMESPACE']='full-r2'
os.environ['KTA1_EXECUTION_STAGE']='source-full'
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
if __name__=='__main__':
    import run_full
    raise SystemExit(run_full.launch())
