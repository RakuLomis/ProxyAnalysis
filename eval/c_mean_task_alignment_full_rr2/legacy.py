"""Compile verified original/RR1 definitions into this independent runtime."""
import ast
import common


def _install(folder, index, filename, namespace, names=None):
    path = common.ROOT/'eval'/folder/filename
    expected = index['files'][common.rel(path)]
    common.checked(path, expected, 'full-verified-'+folder+'-definitions')
    tree = ast.parse(path.read_text(encoding='utf-8'))
    tree.body = [n for n in tree.body if not (
        isinstance(n, ast.ImportFrom) and n.module == 'common')]
    if names is not None:
        tree.body = [n for n in tree.body if
            isinstance(n, (ast.Import, ast.ImportFrom, ast.Assign)) or
            isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    namespace.update({k:v for k,v in vars(common).items() if not k.startswith('__')})
    exec(compile(ast.fix_missing_locations(tree), str(path), 'exec'), namespace)
    return expected


def install(filename, namespace, names=None):
    return _install('c_mean_task_alignment', common._execution, filename, namespace, names)


def install_rr1(filename, namespace, names=None):
    return _install('c_mean_task_alignment_rr1', common._rr_execution, filename, namespace, names)
