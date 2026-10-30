"""Hash-verify and compile only two old metadata functions; never import them.

The old files remain immutable. Returned functions operate only in a supplied
namespace; CR1 synthetic tests use fake clock, filesystem and journal objects.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from interfaces import coordinator_record, progress_record


OLD_DIRECTORY = 'eval/c_mean_task_alignment_full_rr2_r1'
OLD_OUTPUT = 'outputs/c-mean-task-alignment-20261020/full-rr2-r1-01'


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _source(root, index, filename):
    relative = OLD_DIRECTORY+'/'+filename
    path = root/relative
    actual = _sha(path)
    if index['files'].get(relative) != actual:
        raise RuntimeError('Sealed source SHA mismatch: '+relative)
    return path, ast.parse(path.read_text(encoding='utf-8'), filename=str(path)), actual


def _compile(node, filename, namespace):
    environment = dict(namespace or {})
    environment.setdefault('__builtins__', __builtins__)
    environment['progress_record'] = progress_record
    environment['coordinator_record'] = coordinator_record
    module = ast.Module(body=[deepcopy(node)], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(filename), 'exec'), environment)
    return environment[node.name]


class _ProgressCall(ast.NodeTransformer):
    def __init__(self):
        self.count = 0

    def visit_Call(self, node):
        node = self.generic_visit(node)
        if (isinstance(node.func, ast.Name) and node.func.id == 'dict' and
                not node.args and any(k.arg is None and isinstance(k.value, ast.Name)
                                      and k.value.id == 'fields' for k in node.keywords)):
            expanded = [k for k in node.keywords if k.arg is None]
            names = {k.arg for k in node.keywords if k.arg is not None}
            if len(expanded) != 1 or names != {
                    'stage', 'pid', 'unix', 'continuation_seconds',
                    'activity_seconds', 'pilot_seconds'}:
                raise RuntimeError('Unexpected progress metadata-call shape')
            self.count += 1
            return ast.copy_location(ast.Call(func=ast.Name(id='progress_record', ctx=ast.Load()),
                args=[ast.Name(id='fields', ctx=ast.Load())],
                keywords=[k for k in node.keywords if k.arg is not None]), node)
        return node


class _CoordinatorCall(ast.NodeTransformer):
    def __init__(self):
        self.count = 0

    def visit_Call(self, node):
        node = self.generic_visit(node)
        if (isinstance(node.func, ast.Name) and node.func.id == 'dict' and
                not node.args and any(k.arg is None and isinstance(k.value, ast.Name)
                                      and k.value.id == 'msg' for k in node.keywords)):
            expanded = [k for k in node.keywords if k.arg is None]
            names = {k.arg for k in node.keywords if k.arg is not None}
            if len(expanded) != 1 or names != {'activity_seconds', 'cumulative_snapshot'}:
                raise RuntimeError('Unexpected coordinator metadata-call shape')
            self.count += 1
            return ast.copy_location(ast.Call(func=ast.Name(id='coordinator_record', ctx=ast.Load()),
                args=[ast.Name(id='msg', ctx=ast.Load())],
                keywords=[k for k in node.keywords if k.arg == 'activity_seconds']), node)
        return node


def load(root, progress_namespace=None, coordinator_namespace=None):
    """Return ``old/new_progress``, ``old/new_handle`` and the patch proof.

    No old module, torch, scientific data or experimental entry point is
    imported. The old functions are returned solely to reproduce the two
    known failures in a synthetic namespace, not to retry the old run.
    """
    root = Path(root).resolve()
    index_path = root/OLD_OUTPUT/'manifests/execution-code.json'
    index = json.loads(index_path.read_text(encoding='utf-8-sig'))
    common_path, common_tree, common_sha = _source(root, index, 'common.py')
    supervisor_path, supervisor_tree, supervisor_sha = _source(root, index, 'supervisor.py')
    progress = [n for n in common_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'progress']
    supervisors = [n for n in supervisor_tree.body if isinstance(n, ast.ClassDef) and n.name == 'Supervisor']
    if len(progress) != 1 or len(supervisors) != 1:
        raise RuntimeError('Expected exactly one sealed progress/Supervisor definition')
    handles = [n for n in supervisors[0].body if isinstance(n, ast.FunctionDef) and n.name == 'handle']
    if len(handles) != 1:
        raise RuntimeError('Expected exactly one sealed Supervisor.handle definition')
    old_progress, old_handle = progress[0], handles[0]
    progress_change, handle_change = _ProgressCall(), _CoordinatorCall()
    new_progress = progress_change.visit(deepcopy(old_progress))
    new_handle = handle_change.visit(deepcopy(old_handle))
    if progress_change.count != 1 or handle_change.count != 1:
        raise RuntimeError('CR1 must replace exactly the two registered collision calls')
    proof = dict(version='CMA1-closeout-CR1-metadata-call-revision-v1',
        source_index=index_path.relative_to(root).as_posix(), source_index_sha256=_sha(index_path),
        source_sha256={common_path.relative_to(root).as_posix():common_sha,
                       supervisor_path.relative_to(root).as_posix():supervisor_sha},
        extracted_only=['progress', 'Supervisor.handle'],
        replacements=dict(progress_dict_collision=1, coordinator_dict_collision=1),
        old_sources_modified=False, old_modules_imported=False,
        scientific_model_loss_permissions_numeric_gates_changed=False,
        new_progress_ast_sha256=hashlib.sha256(ast.dump(new_progress, include_attributes=False).encode()).hexdigest(),
        new_handle_ast_sha256=hashlib.sha256(ast.dump(new_handle, include_attributes=False).encode()).hexdigest())
    return dict(old_progress=_compile(old_progress, common_path, progress_namespace),
        new_progress=_compile(new_progress, '<CR1:progress>', progress_namespace),
        old_handle=_compile(old_handle, supervisor_path, coordinator_namespace),
        new_handle=_compile(new_handle, '<CR1:Supervisor.handle>', coordinator_namespace),
        proof=proof)
