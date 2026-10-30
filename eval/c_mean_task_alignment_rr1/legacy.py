"""Compile hash-verified legacy definitions into an independent RR1 namespace."""
import ast
import common

def install(filename, namespace, names=None):
    path = common.ROOT/'eval/c_mean_task_alignment'/filename
    expected = common.read(common.LEGACY/'manifests/execution-code.json')['files'][common.rel(path)]
    common.checked(path,expected,'RR1-verified-legacy-definitions')
    tree = ast.parse(path.read_text(encoding='utf-8'))
    tree.body = [n for n in tree.body if not (isinstance(n,ast.ImportFrom) and n.module=='common')]
    if names is not None:
        tree.body = [n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom)) or
                     isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names or
                     isinstance(n,ast.Assign)]
    namespace.update({k:v for k,v in vars(common).items() if not k.startswith('__')})
    exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),namespace)
    return expected
