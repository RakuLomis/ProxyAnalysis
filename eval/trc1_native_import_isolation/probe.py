"""Fresh-process native imports and synthetic-only checks. No real-data reader."""
import time
BOOT=time.perf_counter()
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import importlib
import json
import os
import traceback

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/native-import-isolation-01'
META=['visit_token','protocol','content_id','label_id']
ENV_KEYS=['CONDA_PREFIX','CONDA_DEFAULT_ENV','CONDA_SHLVL','PATH','PYTHONPATH','PYTHONHOME',
    'OMP_NUM_THREADS','MKL_NUM_THREADS','KMP_DUPLICATE_LIB_OK','CONDA_DLL_SEARCH_MODIFICATION_ENABLE',
    'CUBLAS_WORKSPACE_CONFIG','CUDA_PATH']
SEQUENCES={
    'I1':['pyarrow'],
    'I2':['pyarrow.dataset','pyarrow.parquet'],
    'I3':['pandas','pyarrow.dataset','pyarrow.parquet'],
    'I4':['torch'],
    'I5':['numpy','torch','pandas','pyarrow.dataset','pyarrow.parquet'],
    'I6':['numpy','pandas','pyarrow.dataset','pyarrow.parquet','torch'],
    'S1':['pandas','pyarrow.dataset','pyarrow.parquet'],
    'S2':['numpy','pandas','pyarrow.dataset','pyarrow.parquet','torch'],
    'S3':['numpy','pandas','pyarrow.dataset','pyarrow.parquet','torch'],
}
DIR=None

def write(name,value):
    p=DIR/name
    assert p.resolve().is_relative_to(OUT.resolve()),'Synthetic output escaped new root'
    temp=p.with_name(p.name+'.tmp')
    with temp.open('wb') as f:
        f.write(json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True).encode()+b'\n')
        f.flush();os.fsync(f.fileno())
    os.replace(temp,p)

def snapshot():
    native={}
    for name in ['numpy','pandas','torch','pyarrow','pyarrow.lib','pyarrow._dataset','pyarrow._parquet']:
        module=sys.modules.get(name)
        if module is not None:
            native[name]=dict(file=str(getattr(module,'__file__',None)),
                version=str(getattr(module,'__version__','')))
    return dict(environment={k:os.environ.get(k) for k in ENV_KEYS},modules=native)

def mark(stage,**fields):
    row=dict(fields,stage=stage,seconds=time.perf_counter()-BOOT,unix=time.time(),**snapshot())
    with (DIR/'boundaries.jsonl').open('ab') as f:
        f.write(json.dumps(row,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()+b'\n')
        f.flush();os.fsync(f.fileno())
    print('NATIVE_ISOLATION '+stage,flush=True)

def synthetic():
    """Eight invented META rows; projection and filter have exact answers."""
    pd=sys.modules['pandas']
    values=[dict(visit_token=f'synthetic-visit-{i}',protocol='synthetic-only',
        content_id='synthetic-content-'+str(i//4),label_id='synthetic-label-'+str(i//4)) for i in range(8)]
    expected=pd.DataFrame(values,columns=META)
    p=DIR/'synthetic-meta.parquet'
    mark('synthetic_write_started',rows=8,path=str(p),real_data=False)
    expected.to_parquet(p,engine='pyarrow',index=False)
    mark('synthetic_write_completed',rows=8)
    mark('synthetic_unfiltered_read_started',columns=META)
    full=pd.read_parquet(p,engine='pyarrow',columns=META)
    assert full.reset_index(drop=True).equals(expected),'Synthetic full META differs'
    mark('synthetic_unfiltered_read_completed',rows=len(full))
    mark('synthetic_filtered_read_started',columns=META,
         filters=[['content_id','in',['synthetic-content-0']]])
    filtered=pd.read_parquet(p,engine='pyarrow',columns=META,
        filters=[('content_id','in',['synthetic-content-0'])])
    assert filtered.reset_index(drop=True).equals(expected.iloc[:4].reset_index(drop=True))
    mark('synthetic_filtered_read_completed',rows=len(filtered))
    return dict(passed=True,fixture_rows=8,unfiltered_rows=len(full),filtered_rows=len(filtered),
        columns=META,source='new invented literals only',real_data_reads=0,
        same_pandas_parquet_API=True,exact_contents=True)

def cuda():
    """Single small CUDA64 arithmetic check, never gradients/optimizer/model."""
    torch=sys.modules['torch'];mark('synthetic_CUDA_started')
    assert torch.cuda.is_available(),'CUDA not available; no CPU execution substitute'
    aa=[[i*8+j for j in range(8)] for i in range(16)]
    bb=[[i*6+j-10 for j in range(6)] for i in range(8)]
    a=torch.tensor(aa,dtype=torch.float64,device='cuda:0')
    b=torch.tensor(bb,dtype=torch.float64,device='cuda:0')
    with torch.no_grad():
        value=a@b
        reference=torch.tensor([[sum(aa[i][k]*bb[k][j] for k in range(8))
            for j in range(6)] for i in range(16)],dtype=torch.float64,device='cuda:0')
        error=float((value-reference).abs().max())
    torch.cuda.synchronize()
    assert value.is_cuda and value.dtype==torch.float64 and bool(torch.isfinite(value).all()) and error<=1e-10
    result=dict(passed=True,shape=[16,6],device=str(value.device),dtype=str(value.dtype),
        GPU=torch.cuda.get_device_name(0),maximum_error=error,tolerance=1e-10,
        reference='independent integer Python summation',requires_grad=False,
        backward_calls=0,optimizer_calls=0,real_data_reads=0,model_fits=0)
    mark('synthetic_CUDA_completed',**result)
    return result

def main():
    global DIR
    case=sys.argv[1];repeat=int(sys.argv[2])
    assert case in SEQUENCES and repeat in [1,2] and (case.startswith('I') or repeat==1)
    DIR=OUT/'cases'/f'{case}-r{repeat}'
    assert DIR.exists() and not (DIR/'boundaries.jsonl').exists(),'One fresh probe per fixed case'
    mark('child_started',case=case,repeat=repeat,sequence=SEQUENCES[case],
        import_only=case.startswith('I'),no_manual_environment_changes=True,
        full_ER1_runtime_replayed=False)
    try:
        for module in SEQUENCES[case]:
            mark('import_started',module=module)
            importlib.import_module(module)
            mark('import_completed',module=module)
        result=dict(passed=True,case=case,repeat=repeat,imports=SEQUENCES[case],
                    real_data_reads=0,model_fits=0)
        if case=='S3':result['CUDA']=cuda()
        if case.startswith('S'):result['synthetic']=synthetic()
        mark('child_completed',case=case,repeat=repeat)
        write('result.json',dict(result,seconds=time.perf_counter()-BOOT))
        print('NATIVE_ISOLATION_DONE '+case,flush=True)
        return 0
    except BaseException as exc:
        value=dict(passed=False,case=case,repeat=repeat,error_type=type(exc).__name__,
            message=str(exc),traceback=traceback.format_exc(),seconds=time.perf_counter()-BOOT,
            real_data_reads=0,model_fits=0)
        write('result.json',value)
        mark('python_exception',error_type=value['error_type'],message=value['message'])
        traceback.print_exc()
        return 2

if __name__=='__main__':sys.exit(main())
