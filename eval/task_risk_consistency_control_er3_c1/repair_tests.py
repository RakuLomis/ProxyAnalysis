"""Source-only and invented-marker checks for ER3; no native/runtime imports."""
import ast
import copy
import hashlib
import json
from pathlib import Path


def run(root, code, guard):
    root, code = Path(root), Path(code)
    records, sources = [], {}

    def check(ok, message):
        if not ok:
            raise RuntimeError("ER3 repair test: " + message)

    def source(path):
        guard()
        path = Path(path)
        check(path.suffix == ".py", "source-only read boundary")
        raw = path.read_bytes()
        sources[str(path.relative_to(root)).replace("\\", "/")] = hashlib.sha256(raw).hexdigest()
        return raw.decode("utf-8-sig")

    helper_source = source(code / "metadata_authority.py")
    helper_tree = ast.parse(helper_source)
    allowed_imports = {"copy", "hashlib", "json", "pathlib"}
    for node in ast.walk(helper_tree):
        if isinstance(node, ast.Import):
            check(all(v.name in allowed_imports for v in node.names), "helper native import")
        if isinstance(node, ast.ImportFrom):
            check(node.module in allowed_imports, "helper nonstdlib import")
        if isinstance(node, ast.Call):
            check(not (isinstance(node.func, ast.Name) and node.func.id in {"open", "eval", "exec", "compile"}),
                  "helper external execution or I/O")
            check(not (isinstance(node.func, ast.Attribute) and node.func.attr in
                       {"read_bytes", "read_text", "load", "save", "write_bytes", "write_text"}),
                  "helper filesystem or tensor I/O")
    namespace = {}
    exec(compile(helper_tree, "<ER3-pure-stdlib-helper>", "exec"), namespace)
    resolve = namespace["resolve_full_metadata"]
    role = "source/f0/synthetic/G0/i0/synthetic-target"
    contents = ["a" * 64, "b" * 64]
    base_path = "outputs/invented/kernels/" + role + "/"

    def fixture(K="P"):
        marker = base_path + K + "/complete.json"
        payload = base_path + K + "/pool.pt"
        value = dict(passed=True, task_id=role, kind=K, input_sha256="c" * 64,
                     scope=dict(contents=contents, donor_loco_fits=2, forbidden_query_reads=0),
                     files={payload: "d" * 64, base_path + K + "/legacy-model.pt": "e" * 64})
        return value, dict(role_id=role, K=K, expected_contents=contents,
            marker_path=marker, payload_path=payload, registered_payload_sha256="d" * 64,
            authority_chain=[dict(path="invented-trusted-index.json", sha256="f" * 64,
                                  source="synthetic-memory-only")])

    io = dict(marker_reads=0, sidecar_reads=0, sidecar_hashes=0, payload_reads=0)

    def invoke(value, kwargs, raw_override=None, digest_override="generated"):
        guard()
        raw = json.dumps(value, sort_keys=True).encode() if raw_override is None else raw_override
        digest = hashlib.sha256(raw).hexdigest() if digest_override == "generated" else digest_override
        # Only an invented in-memory marker exists. Any sidecar dependency has no callback.
        io["marker_reads"] += 1
        return resolve(raw, digest, **kwargs)

    for K in ("P", "G"):
        value, kwargs = fixture(K)
        metadata, authority = invoke(value, kwargs)
        check(metadata["kind"] == K and metadata["sha256"] == "d" * 64 and
              metadata["scope"]["contents"] == contents and authority["sidecar"] is None and
              authority["sidecar_sha256"] is None and
              authority["metadata_source"] == "authenticated-complete-marker", "positive marker")
        records.append(dict(name="valid-" + K + "-no-sidecar", expected="accept", passed=True))
    value, kwargs = fixture()
    kwargs["registered_payload_sha256"] = None
    _, authority = invoke(value, kwargs)
    check(authority["payload_registration"] == "inherited-authenticated-marker", "parent inheritance")
    records.append(dict(name="authenticated-parent-payload-inheritance", expected="accept", passed=True))

    negatives = []

    def negative(name, change=None, kwargs_change=None, raw=None, digest="generated"):
        value, kwargs = fixture()
        if change:
            change(value, kwargs)
        if kwargs_change:
            kwargs.update(kwargs_change)
        negatives.append((name, value, kwargs, raw, digest))

    negative("unregistered-marker", digest=None)
    negative("missing-parent-anchor", kwargs_change={"authority_chain": []})
    negative("marker-byte-SHA-mismatch", digest="0" * 64)
    negative("not-passed", change=lambda v, k: v.update(passed=False))
    negative("passed-not-boolean", change=lambda v, k: v.update(passed=1))
    negative("wrong-task", change=lambda v, k: v.update(task_id=role + "-foreign"))
    negative("wrong-kind", change=lambda v, k: v.update(kind="G"))
    negative("missing-input", change=lambda v, k: v.pop("input_sha256"))
    negative("bad-input-SHA", change=lambda v, k: v.update(input_sha256="not-a-digest"))
    negative("missing-scope", change=lambda v, k: v.pop("scope"))
    negative("foreign-content", change=lambda v, k: v["scope"].update(contents=["f" * 64]))
    negative("missing-files", change=lambda v, k: v.pop("files"))
    negative("missing-exact-payload", change=lambda v, k: v["files"].pop(k["payload_path"]))
    negative("bad-payload-digest", change=lambda v, k: v["files"].update({k["payload_path"]: "BAD"}))
    negative("payload-index-conflict", kwargs_change={"registered_payload_sha256": "e" * 64})
    negative("wrong-marker-name", kwargs_change={"marker_path": base_path + "P/pool.json"})
    negative("wrong-payload-name", kwargs_change={"payload_path": base_path + "P/other.pt"})
    negative("foreign-role-path", kwargs_change={"marker_path": base_path.replace(role, "foreign") + "P/complete.json",
                                               "payload_path": base_path.replace(role, "foreign") + "P/pool.pt"})
    negative("foreign-K-path", kwargs_change={"marker_path": base_path + "G/complete.json",
                                            "payload_path": base_path + "G/pool.pt"})
    negative("path-traversal", kwargs_change={"payload_path": base_path + "P/../pool.pt"})
    negative("absolute-path", kwargs_change={"payload_path": "/" + base_path + "P/pool.pt"})
    negative("backslash-path", kwargs_change={"payload_path": (base_path + "P/pool.pt").replace("/", "\\")})
    negative("unsorted-content-expectation", kwargs_change={"expected_contents": list(reversed(contents))})
    negative("nonfinite-JSON", raw=b'{"passed":NaN}')
    negative("invalid-JSON", raw=b'{not-json')
    for name, value, kwargs, raw, digest in negatives:
        try:
            invoke(value, kwargs, raw, digest)
        except (RuntimeError, ValueError, TypeError) as exc:
            records.append(dict(name=name, expected="reject", passed=True,
                                error_type=type(exc).__name__, reason=str(exc)))
        else:
            raise RuntimeError("ER3 repair test accepted negative: " + name)

    old_dir = root / "eval/task_risk_consistency_control_er2"
    frozen = ["fold_materials.py", "frozen.py", "student.py", "objectives.py",
              "engineering.py", "cuda_probe.py"]
    frozen_checks = []
    for name in frozen:
        before, after = source(old_dir / name), source(code / name)
        old_key = str((old_dir / name).relative_to(root)).replace("\\", "/")
        new_key = str((code / name).relative_to(root)).replace("\\", "/")
        check(before == after and sources[old_key] == sources[new_key], "frozen source changed: " + name)
        frozen_checks.append(dict(name=name, byte_identical=True,
                                  sha256=sources[new_key]))

    def functions(text):
        return {n.name: n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)}

    def dump(value):
        return ast.dump(value, include_attributes=False)

    old_inventory, new_inventory = source(old_dir / "inventory.py"), source(code / "inventory.py")
    old_tree, new_tree = ast.parse(old_inventory), ast.parse(new_inventory)
    old_record = functions(old_inventory)["_pool_record"]
    new_record = functions(new_inventory)["_pool_record"]
    allowed_kwargs = {"sidecar", "sidecar_sha256", "metadata_source", "metadata_path",
                      "metadata_sha256", "payload_sha256", "authority_chain"}

    def normalize_inventory(tree, is_new):
        tree = copy.deepcopy(tree)
        record = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_pool_record")
        if is_new:
            assignments = [n for n in record.body if isinstance(n, ast.Assign)
                           and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                           and n.targets[0].id == "authority"]
            check(len(assignments) == 1 and isinstance(assignments[0].value, ast.Call) and
                  dump(assignments[0].value.func) == dump(ast.Attribute(value=ast.Name(id="c", ctx=ast.Load()),
                                                                 attr="pool_authority", ctx=ast.Load())) and
                  [dump(n) for n in assignments[0].value.args] ==
                  [dump(ast.Name(id=n, ctx=ast.Load())) for n in ("r", "K", "fold")],
                  "unexpected inventory authority assignment")
            record.body.remove(assignments[0])
        assignments = [n for n in record.body if isinstance(n, ast.Assign)
                       and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                       and n.targets[0].id == "record"]
        check(len(assignments) == 1 and isinstance(assignments[0].value, ast.Call), "record source")
        call = assignments[0].value
        removed = [n.arg for n in call.keywords if n.arg in allowed_kwargs]
        check(set(removed) == (allowed_kwargs if is_new else {"sidecar", "sidecar_sha256"}),
              "unexpected inventory source-field exception")
        call.keywords = [n for n in call.keywords if n.arg not in allowed_kwargs]
        return tree

    check(dump(normalize_inventory(old_tree, False)) == dump(normalize_inventory(new_tree, True)),
          "inventory changed outside permitted provenance statements")

    old_common, new_common = source(old_dir / "common.py"), source(code / "common.py")
    old_functions, new_functions = functions(old_common), functions(new_common)
    guard_names = ["require", "contract", "_role", "_active"]
    for name in guard_names:
        check(dump(old_functions[name]) == dump(new_functions[name]), "capability guard changed: " + name)
    old_pool, new_pool = old_functions["pool"], new_functions["pool"]
    check([dump(n) for n in old_pool.body[:3]] == [dump(n) for n in new_pool.body[:3]],
          "pool capability prefix changed")
    check(isinstance(old_pool.body[3], ast.If) and isinstance(new_pool.body[3], ast.If) and
          dump(old_pool.body[3]) == dump(new_pool.body[3]), "original folder/fold branch changed")
    old_fold_read = [n for n in ast.walk(old_pool) if isinstance(n, ast.Call) and
                     isinstance(n.func, ast.Name) and n.func.id == "read_json" and
                     any(isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and
                         v.func.attr == "with_suffix" for v in n.args)]
    new_fold_reads = [n for n in ast.walk(new_pool) if isinstance(n, ast.Call) and
                      isinstance(n.func, ast.Name) and n.func.id == "read_json" and
                      any(isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and
                          v.func.attr == "with_suffix" for v in n.args)]
    check(len(old_fold_read) == len(new_fold_reads) == 1 and
          dump(old_fold_read[0]) == dump(new_fold_reads[0]), "fold sidecar read changed")
    metadata_branches = [n for n in new_pool.body if isinstance(n, ast.If) and
                         any(isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and
                             v.func.id == "resolve_full_metadata" for v in ast.walk(n))]
    check(len(metadata_branches) == 1, "unique full-C metadata branch missing")
    metadata_branch = metadata_branches[0]
    check(dump(metadata_branch.test) == dump(ast.Compare(left=ast.Name(id="fold", ctx=ast.Load()),
          ops=[ast.Is()], comparators=[ast.Constant(value=None)])), "metadata branch condition changed")
    check(len(metadata_branch.orelse) >= 1 and isinstance(metadata_branch.orelse[0], ast.Assign) and
          dump(metadata_branch.orelse[0].value) == dump(old_fold_read[0]),
          "fold sidecar read no longer confined to fold branch")
    full_C_metadata_tree = ast.Module(body=metadata_branch.body, type_ignores=[])
    check(not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and
                  n.func.attr == "with_suffix" for n in ast.walk(full_C_metadata_tree)),
          "full-C metadata branch acquires a sidecar path")
    check(not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and
                  n.func.id in {"read_json", "sha", "checked", "_register"}
                  for n in ast.walk(full_C_metadata_tree)),
          "full-C metadata helper adds an unauthenticated read/hash/registration route")
    suffix_message = "Pool metadata authority mismatch"

    def suffix(nodes):
        for position, node in enumerate(nodes):
            if suffix_message in dump(node):
                return [dump(n) for n in nodes[position:]]
        raise RuntimeError("Original metadata/downstream checks absent")

    check(suffix(old_pool.body) == suffix(new_pool.body), "numerical/payload/LOCO suffix changed")

    extracted = [copy.deepcopy(new_functions[name]) for name in guard_names]
    prefix = copy.deepcopy(new_pool)
    prefix.body = prefix.body[:3] + [ast.Return(value=ast.Constant(value=True))]
    extracted.append(prefix)
    module = ast.fix_missing_locations(ast.Module(body=extracted, type_ignores=[]))
    scope = {"_CONTRACT": {"source_tasks": [{"id": "synthetic-source"}],
                           "roles": [{"id": "synthetic-role"}]},
             "_ACTIVE": None, "_PHASE": "P0"}
    exec(compile(module, "<ER3-fixed-AST-capability-prefix>", "exec"), scope)
    capability_cases = [
        ("P0-full", "P0", None, {"id": "synthetic-role"}, "P", None, True),
        ("P0-fold", "P0", None, {"id": "synthetic-role"}, "G", 0, True),
        ("P1-fold", "P1", dict(role_id="synthetic-role", fold=0, K="P", released=False),
         {"id": "synthetic-role"}, "P", 0, True),
        ("P1-full", "P1", dict(role_id="synthetic-role", fold=0, K="P", released=False),
         {"id": "synthetic-role"}, "P", None, False),
        ("P1-cross-fold", "P1", dict(role_id="synthetic-role", fold=0, K="P", released=False),
         {"id": "synthetic-role"}, "P", 1, False),
        ("P1-cross-K", "P1", dict(role_id="synthetic-role", fold=0, K="P", released=False),
         {"id": "synthetic-role"}, "G", 0, False),
        ("P1-cross-role", "P1", dict(role_id="synthetic-source", fold=0, K="P", released=False),
         {"id": "synthetic-role"}, "P", 0, False),
        ("P1-released", "P1", dict(role_id="synthetic-role", fold=0, K="P", released=True),
         {"id": "synthetic-role"}, "P", 0, False),
        ("foreign-role", "P0", None, {"id": "foreign"}, "P", None, False),
        ("modified-role", "P0", None, {"id": "synthetic-role", "extra": True}, "P", None, False),
        ("unregistered-K", "P0", None, {"id": "synthetic-role"}, "Z", None, False),
        ("wrong-phase", "P2", None, {"id": "synthetic-role"}, "P", None, False),
    ]
    capability_records = []
    for name, phase, active, r, K, fold, accept in capability_cases:
        guard()
        scope.update(_PHASE=phase, _ACTIVE=active)
        try:
            outcome = scope["pool"](r, K, fold)
        except RuntimeError as exc:
            check(not accept, "legal synthetic capability rejected: " + name)
            capability_records.append(dict(name=name, expected="reject", passed=True, reason=str(exc)))
        else:
            check(accept and outcome is True, "illegal synthetic capability accepted: " + name)
            capability_records.append(dict(name=name, expected="accept", passed=True))
    guard()
    return dict(passed=True, synthetic_marker_cases=records, synthetic_marker_case_count=len(records),
        capability_cases=capability_records, capability_case_count=len(capability_records),
        synthetic_io_counts=io, no_real_marker_or_payload_reads=True,
        full_C_sidecar_reads=0, full_C_sidecar_hashes=0, new_whitelist_entries=0,
        frozen_sources=frozen_checks, inventory_AST_equal_after_explicit_source_field_normalization=True,
        inventory_allowed_source_fields=sorted(allowed_kwargs),
        pool_prefix_AST_unchanged=True, fold_branch_AST_unchanged=True,
        fold_sidecar_call_AST_unchanged=True, payload_and_LOCO_suffix_AST_unchanged=True,
        full_C_metadata_branch_has_no_sidecar_path_or_hash=True,
        extracted_guard_functions=guard_names,
        extracted_prefix_statement_count=3,
        extracted_prefix_AST_sha256=hashlib.sha256(ast.dump(module, include_attributes=False).encode()).hexdigest(),
        capability_test_scope="synthetic extracted guard logic only; not production runtime acceptance",
        source_SHA256=sources, native_imports=0, tensor_loads=0, model_fits=0)
