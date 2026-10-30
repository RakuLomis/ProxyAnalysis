"""Pure metadata encoding and progress keyword regression; no assets."""
from common import *
import common
from unittest.mock import patch
from contract import content_label

def run():
    require([content_label(i) for i in range(6)]==LABELS,'Historical integer class mapping')
    require([content_label(v) for v in LABELS]==LABELS,'Historical named business mapping')
    for bad in [-1,6,True,None,'unknown']:
        try:content_label(bad)
        except RuntimeError:pass
        else:raise RuntimeError('Invalid metadata label accepted')
    captured=[]
    with patch.object(common,'write',lambda p,v:captured.append(v)):
        common.progress('synthetic',actual_H_reads=0,target_U_training_numeric_reads=0,source_query_pre_reads=0)
        require(len(captured)==1 and captured[0]['actual_H_reads']==0,'Progress duplicate kwargs')
        try:common.progress('synthetic',actual_H_reads=1)
        except RuntimeError:pass
        else:raise RuntimeError('Forbidden progress read count accepted')
    return dict(passed=True,synthetic_only=True,class_index_and_label_equivalent=True,unknown_labels_rejected=True,
        duplicate_progress_flags_passed=True,nonzero_forbidden_reads_rejected=True,actual_asset_reads=0)
