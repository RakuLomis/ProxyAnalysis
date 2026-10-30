"""Unmodified IT1 numerical/timing functions in the new runtime namespace."""
from common import *
import common as runtime
import ast
import builtins
import gc
import math
import types

_path = ROOT/'eval/c_mean_task_alignment_rr1_it1/timing.py'
_expected = read(IT1/'manifests/execution-code.json')['files'][rel(_path)]
require(sha(_path)==_expected, 'IT1 numerical source SHA mismatch')
_tree = ast.parse(_path.read_text(encoding='utf-8'))
_names = {'tasks','comparison_package','modules','engineering','_prepare','_sequence'}
_tree.body = [n for n in _tree.body if (
    isinstance(n, ast.FunctionDef) and n.name in _names) or (
    isinstance(n, ast.Assign) and any(isinstance(v, ast.Name) and v.id in {'ARMS','_MODULES'} for v in n.targets))]
require({n.name for n in _tree.body if isinstance(n,ast.FunctionDef)}==_names,
        'IT1 numerical definition coverage')
exec(compile(ast.fix_missing_locations(_tree),str(_path),'exec'),globals())
