#!/usr/bin/env python3
"""Static screening of the host patch chain's literal anchors. Nothing is applied or executed.

The workflow step "Link optimized ARM64 engine and physics" runs the host patch scripts in one fixed
order, and a single anchor that does not match fails the whole step (CI run 47208364468 failed in
that step, in the V83 script). This tool reads the scripts and the unpatched sources as text and
lists the anchors it cannot explain, so a suspicious chain can be looked at before a build is spent.

    tools/screen_host_chain.py [--ref REF | --root CHECKOUT] [--only REGEX] [--strict]

Every host-mode script is walked in source order by a small flow-sensitive AST reader that tracks
string constants, path expressions and which variable holds the text of which file. Each literal
`edit(target, old, new[, n])` / `text.replace(old, new)` becomes an anchor on its target file. Text a
script appends (`open("a")` + `write`) or writes from a literal (`write_text`) counts as replacement
text that later anchors may use. A script that applies `host.patch` through `git apply` contributes
the hunks of that file (context and removed lines are the anchor, context and added lines the new
text). Per target file, in chain order, every anchor is compared with the unpatched base file and
with the `new` texts of EARLIER edits on the same file:

  ok          anchor text is contiguous in the base file or in one earlier replacement and no later
              edit removed part of it (see STALE)
  COMPOSED    not contiguous anywhere, but every non-blank line of the anchor is part of the base
              file, part of an earlier replacement, or contains a line (>= 12 chars) of an earlier
              replacement. Typical for an anchor that straddles an earlier edit. Only applying the
              edits one after the other could prove it, which this tool deliberately does not do:
              a warning, not an error
  UNRESOLVED  some line of the anchor is in neither. It only matches if text is produced by
              something this tool cannot see (regex edits, computed strings, earlier workflow steps)
  UNVERIFIABLE like UNRESOLVED, but an earlier `re.sub`/`re.subn` or computed edit of the same file
              exists, so that unchecked edit may have produced the missing text. The report names it
              (a warning; check that edit by hand)
  COUNT       the first edit of a file; the anchor is in the base file but edit()'s count check
              (`count != n`, n defaults to 1) would not accept the number of occurrences
  STALE       the anchor text exists in the base file or in an earlier replacement, but a LATER edit
              of the same file removed a block of at least two consecutive anchor lines (its `old`
              text has the block, its `new` text no longer does) and nothing produced the whole
              anchor again. The anchor most likely finds nothing when the chain runs. The report
              names the removing edit. Indentation must match, and a block that occurs in the text
              holding the anchor more often than the anchor needs it is ignored, so that lines
              repeated elsewhere in the file (a lock_guard, a frame counter) do not count
  OVERLAP     the anchor shares a long line with an earlier edit's `old` text that is not part of
              that edit's `new` text: the earlier edit may have rewritten the anchor (warning)

`--strict` exits 1 on UNRESOLVED, STALE, COUNT and TARGET-NOT-IN-BASE (an edited file that is
neither a source file of the repository nor produced by an earlier copy).

It is a triage list, not a proof. Regex edits and computed strings are counted as "unchecked" and
generated sources (build/recomp/**) cannot be read at all. An anchor reported ok can still fail if
an unchecked edit rewrote its text first. STALE compares lines, not positions: it misses a removal
of text that repeats in the file, and it can name the wrong edit when identical lines come from
several edits. Nothing here replaces running the real chain.
"""
import argparse
import ast
import difflib
import posixpath
import re
import subprocess
import sys
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = "Sasky828373/mafia2-android"
REF = "performance/v20-final-aio"
WORKFLOW = ".github/workflows/v20-engine.yml"
STEP = "Link optimized ARM64 engine and physics"
BASE_PREFIXES = ("src/", "third_party/")
MIN_FRAGMENT = 12  # shortest replaced line that may explain a part of a later anchor
MIN_RUN_LINES, MIN_RUN_CHARS = 2, 40  # smallest block of removed anchor lines that makes an anchor STALE

Row = namedtuple("Row", "script status anchors unresolved stale unverifiable composed regex_ops unchecked")
# `missing` is the first anchor line that no known text explains (STALE: the first removed line) and
# `touched` the earlier regex or computed edits (script:line) that rewrite the same file (STALE: the
# edit that removed the text).
Finding = namedtuple("Finding", "script line target status anchor missing touched", defaults=("", ()))
Overlap = namedtuple("Overlap", "script line target earlier earlier_line text")
Earlier = namedtuple("Earlier", "script line old new")

APPLY_RE = re.compile(r"""["']git["']\s*,\s*["']apply["']""")


class ApiReader:
    """Reads single files of one branch through `gh api`, in memory only."""

    def __init__(self, repo=REPO, ref=REF):
        self.repo, self.ref, self.cache = repo, ref, {}

    def read(self, path):
        if path not in self.cache:
            try:
                out = subprocess.check_output(
                    ["gh", "api", "-H", "Accept: application/vnd.github.raw",
                     f"repos/{self.repo}/contents/{path}?ref={self.ref}"],
                    stderr=subprocess.DEVNULL)
                self.cache[path] = out.decode("utf-8", "replace")
            except subprocess.CalledProcessError:
                self.cache[path] = None
        return self.cache[path]


class FsReader:
    def __init__(self, root):
        self.root = Path(root)

    def read(self, path):
        p = self.root / path
        return p.read_text(errors="replace") if p.is_file() else None


def chain_from_workflow(text, step=STEP):
    """Ordered, de-duplicated patch scripts of one workflow step."""
    if step == STEP and "name: Apply cumulative host optimizations" in text:
        step = "Apply cumulative host optimizations"
    start = text.index("name: " + step)
    m = re.search(r"\n\s*-\s+name:", text[start + 1:])
    block = text[start:start + 1 + m.start()] if m else text[start:]
    seen, chain = set(), []
    for script in re.findall(r"python3\s+(native-v\d+/[\w.\-]+\.py)", block):
        if script not in seen:
            seen.add(script)
            chain.append(script)
    return chain


def parse_unified_diff(text):
    """Hunks as (target, line in the diff, old image, new image); context belongs to both images."""
    lines = text.split("\n")
    hunks, target, cur, i = [], None, None, 0
    while i < len(lines):
        raw = lines[i]
        if raw.startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ "):
            name = lines[i + 1][4:].split("\t")[0].strip()
            target = name[2:] if name.startswith("b/") else name
            cur = None
            i += 2
            continue
        if raw.startswith("@@") and target:
            cur = {"target": target, "line": i + 1, "old": [], "new": []}
            hunks.append(cur)
        elif cur is not None and (raw[:1] in (" ", "-", "+") or (raw == "" and i + 1 < len(lines))):
            tag, body = (raw[0], raw[1:]) if raw else (" ", "")  # git accepts an empty line as blank context
            if tag != "+":
                cur["old"].append(body)
            if tag != "-":
                cur["new"].append(body)
        i += 1
    return [(h["target"], h["line"], "\n".join(h["old"]), "\n".join(h["new"])) for h in hunks]


def const_str(node, env):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        v = env.get(node.id)
        return v if isinstance(v, str) else None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = const_str(node.left, env), const_str(node.right, env)
        return a + b if a is not None and b is not None else None
    return None


def path_expr(node, env):
    """root/"a"/"b", Path("a"), p.parent, "a", or a name bound to one of these. The root is ''."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name):
        if ("path", node.id) in env:
            return env[("path", node.id)]
        return "" if node.id == "root" else None
    if isinstance(node, ast.Attribute):
        if node.attr == "root":
            return ""
        if node.attr == "parent":
            inner = path_expr(node.value, env)
            return posixpath.dirname(inner) if inner is not None else None
        return None
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        left, right = path_expr(node.left, env), path_expr(node.right, env)
        if left is None or right is None:
            return None
        return posixpath.join(left, right) if left else right
    if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Path" and node.args:
        return path_expr(node.args[0], env)
    return None


def append_target(call, env):
    """Path that `Path(x).open("a")` / `x.open("a")` opens for appending, else None."""
    if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == "open":
        mode = call.args[0] if call.args else next((k.value for k in call.keywords if k.arg == "mode"), None)
        if isinstance(mode, ast.Constant) and isinstance(mode.value, str) and "a" in mode.value:
            return path_expr(call.func.value, env)
    return None


class Interp:
    """Collects literal edits of one script without executing it."""

    def __init__(self, source, script):
        self.tree = ast.parse(source)
        self.script = script
        self.funcs = {n.name: n for n in self.tree.body if isinstance(n, ast.FunctionDef)}
        self.edits, self.copies, self.appends = {}, [], []
        self.regex_ops = []  # every re.* call: {"line", "target", "rewrites"}
        self.unchecked = {}  # line -> target (None if unknown) of every non-literal edit
        self.stack = []
        self.here = posixpath.dirname(script)
        self.module_env = {}

    def run(self):
        env = self.module_env
        for stmt in self.tree.body:
            if not isinstance(stmt, (ast.FunctionDef, ast.If)):
                self.visit(stmt, env)
        if "host" in self.funcs:
            self.call_func("host", {}, entry=True)
        else:
            for stmt in self.tree.body:
                if isinstance(stmt, ast.If):
                    self.visit(stmt, env)
        return sorted(list(self.edits.values()) + self.appends, key=lambda e: e["line"])

    def call_func(self, name, params, entry=False):
        if name in self.stack or len(self.stack) > 5:
            return
        fn = self.funcs[name]
        env = {**self.module_env, **params}  # module-level constants are visible inside functions
        if entry and fn.args.args:
            env[("path", fn.args.args[0].arg)] = ""  # the source root, whatever the parameter is called
        self.stack.append(name)
        for stmt in fn.body:
            self.visit(stmt, env)
        self.stack.pop()

    def text_binding(self, v, env):
        """Path of the file whose text the expression `v` holds, if known."""
        if isinstance(v, ast.Name):
            return env.get(("text", v.id))
        if isinstance(v, ast.Call):
            f = v.func
            if isinstance(f, ast.Attribute) and f.attr == "read_text":
                return path_expr(f.value, env)
            if isinstance(f, ast.Attribute) and f.attr in ("replace", "strip", "rstrip", "lstrip"):
                return self.text_binding(f.value, env)
            if v.args:
                got = self.text_binding(v.args[0], env)
                if got is not None:
                    return got
        return None

    def target_of(self, first, env):
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            return first.value
        t = self.text_binding(first, env)
        if t is not None:
            return t
        if isinstance(first, ast.Name):
            if ("path", first.id) in env:
                return env[("path", first.id)]
            s = env.get(first.id)
            if isinstance(s, str) and ("/" in s or "." in s):
                return s
        return path_expr(first, env)

    def visit(self, node, env):
        if isinstance(node, ast.FunctionDef):
            return
        if isinstance(node, ast.With):
            for item in node.items:
                self.visit(item.context_expr, env)
                target = append_target(item.context_expr, env)
                if target is not None and isinstance(item.optional_vars, ast.Name):
                    env[("append", item.optional_vars.id)] = target
            for stmt in node.body:
                self.visit(stmt, env)
            return
        if isinstance(node, ast.For):
            # A loop variable is unknown inside the body (e.g. `for p in dir.glob(...)`).
            for sub in ast.walk(node.target):
                if isinstance(sub, ast.Name):
                    for key in (sub.id, ("path", sub.id), ("text", sub.id)):
                        env.pop(key, None)
        if isinstance(node, ast.Assign):
            self.visit(node.value, env)
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
                for key, value in ((name, const_str(node.value, env)),
                                   (("path", name), path_expr(node.value, env)),
                                   (("text", name), self.text_binding(node.value, env))):
                    if value is not None:
                        env[key] = value
                    else:
                        env.pop(key, None)
            return
        if isinstance(node, ast.Call):
            for child in ast.iter_child_nodes(node):
                self.visit(child, env)
            self.on_call(node, env)
            return
        for child in ast.iter_child_nodes(node):
            self.visit(child, env)

    def on_call(self, node, env):
        f = node.func
        # Text a script appends to a file or writes from a literal becomes available to later anchors.
        if isinstance(f, ast.Attribute) and f.attr in ("write", "write_text") and node.args:
            if f.attr == "write":
                target = env.get(("append", f.value.id)) if isinstance(f.value, ast.Name) else None
            else:
                target = path_expr(f.value, env)
            text = const_str(node.args[0], env)
            if target and text is not None:
                self.appends.append({"line": node.lineno, "target": target, "new": text})
            return
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "re" \
                and f.attr in ("sub", "subn", "search", "findall", "match", "fullmatch"):
            rewrites = f.attr in ("sub", "subn")
            subject = node.args[2 if rewrites else 1] if len(node.args) > (2 if rewrites else 1) else None
            target = self.text_binding(subject, env) if subject is not None else None
            self.regex_ops.append({"line": node.lineno, "target": target, "rewrites": rewrites})
            return
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "shutil" \
                and f.attr in ("copyfile", "copy", "copy2") and len(node.args) >= 2:
            src = node.args[0]
            sp = path_expr(src, {**env, ("path", "HERE"): self.here})
            if isinstance(src, ast.BinOp) and getattr(src.left, "id", "") == "HERE":
                right = path_expr(src.right, env)
                sp = posixpath.join(self.here, right) if right else None
            dp = path_expr(node.args[1], env)
            if sp and dp:
                self.copies.append({"src": sp, "dst": dp, "line": node.lineno})
            return
        if isinstance(f, ast.Name) and f.id in self.funcs and f.id != "edit":
            params, fn = {}, self.funcs[f.id]
            for arg, param in zip(node.args, fn.args.args):
                tb = self.text_binding(arg, env)
                if tb is not None:
                    params[("text", param.arg)] = tb
                sv = const_str(arg, env)
                if sv is not None:
                    params[param.arg] = sv
                    params[("path", param.arg)] = sv
            self.call_func(f.id, params)
            return
        n = 1
        if isinstance(f, ast.Name) and f.id == "edit" and len(node.args) >= 3:
            first, old_node, new_node = node.args[0], node.args[1], node.args[2]
            if len(node.args) >= 4 and isinstance(node.args[3], ast.Constant):
                n = node.args[3].value
            for kw in node.keywords:
                if kw.arg in ("n", "count") and isinstance(kw.value, ast.Constant):
                    n = kw.value.value
        elif isinstance(f, ast.Attribute) and f.attr == "replace" and len(node.args) >= 2 \
                and self.text_binding(f.value, env) is not None:
            first, old_node, new_node = f.value, node.args[0], node.args[1]
            n = None
        else:
            return
        target = self.target_of(first, env)
        old, new = const_str(old_node, env), const_str(new_node, env)
        if target is None or old is None or new is None or old == "":
            self.unchecked[node.lineno] = target
            return
        self.edits[(node.lineno, target, old)] = {"line": node.lineno, "target": target,
                                                  "old": old, "new": new, "n": n}


def analyse_script(source, script="native-v0/apply.py"):
    """(literal edits and appended texts, file copies, regex operations, non-literal edits by line)."""
    it = Interp(source, script)
    edits = it.run()
    return edits, it.copies, it.regex_ops, it.unchecked


def stripped_lines(text, min_len=1):
    return {ln.strip() for ln in text.split("\n") if len(ln.strip()) >= min_len}


def line_list(text):
    # Indentation is kept: the same statement at another nesting level is another place in the file.
    return [ln.rstrip() for ln in text.split("\n") if ln.strip()]


def has_run(lines, run):
    return count_runs(lines, run) > 0


def count_runs(lines, run):
    return sum(lines[i:i + len(run)] == run for i in range(len(lines) - len(run) + 1))


def lost_run(anchor, earlier, reference, wanted):
    """A block of consecutive anchor lines that `earlier` removed: the block is a run of the edit's `old`
    text and no longer a run of its `new` text. A single shared line never counts, and neither does a
    block that occurs in `reference` more often than the anchor needs it (`wanted`): then the removal
    may have happened at a different place of the file."""
    a, o, n = line_list(anchor), line_list(earlier.old), line_list(earlier.new)
    ref = line_list(reference)
    for blk in difflib.SequenceMatcher(None, a, o, autojunk=False).get_matching_blocks():
        run = a[blk.a:blk.a + blk.size]
        if (len(run) >= MIN_RUN_LINES and sum(map(len, run)) >= MIN_RUN_CHARS and not has_run(n, run)
                and count_runs(ref, run) <= wanted):
            return run
    return []


def removed_since_produced(anchor, prior, base_text, wanted):
    """(earlier edit, removed lines) when an edit after the last text that held the whole anchor
    (an earlier replacement, else the base file) removed a block of it."""
    last = max((i for i, p in enumerate(prior) if anchor in p.new), default=-1)
    reference = prior[last].new if last >= 0 else base_text or ""
    for p in prior[last + 1:]:
        run = lost_run(anchor, p, reference, wanted)
        if run:
            return p, run
    return None


def screen(chain, reader, base_prefixes=BASE_PREFIXES):
    """Returns (rows, findings, composed, overlaps). Findings are the anchors that need a look:
    UNRESOLVED, STALE, COUNT and TARGET-NOT-IN-BASE. `composed` holds the warnings COMPOSED and UNVERIFIABLE."""
    with ThreadPoolExecutor(max_workers=6) as ex:
        sources = dict(zip(chain, ex.map(reader.read, chain)))
    history, base = {}, {}
    rows, findings, composed, overlaps = [], [], [], []

    def base_of(target):
        if target not in base:
            base[target] = reader.read(target) if target.startswith(base_prefixes) else None
        return base[target]

    def unexplained(old, base_text, prior):
        """Non-blank anchor lines (in order) that neither the base text nor an earlier replacement explains."""
        fragments = set()
        for p in prior:
            fragments |= stripped_lines(p.new, MIN_FRAGMENT)
        lines = [ln.strip() for ln in old.split("\n") if ln.strip()]
        return [ln for ln in lines if ln not in (base_text or "") and not any(ln in p.new for p in prior)
                and not any(f in ln for f in fragments)]

    touched = {}  # target -> ["script:line"] of regex rewrites and non-literal edits seen so far

    def rewrites_of(target, script, own_ops, line):
        found = list(touched.get(target, []))
        return found + [f"{script}:{ln}" for ln, t in own_ops if t == target and ln < line]

    for script in chain:
        text = sources[script]
        if text is None:
            rows.append(Row(script, "unreadable", 0, 0, 0, 0, 0, 0, 0))
            continue
        try:
            edits, copies, regex_ops, unchecked = analyse_script(text, script)
        except SyntaxError as exc:
            rows.append(Row(script, f"syntax error: {exc}", 0, 0, 0, 0, 0, 0, 0))
            continue
        own_ops = sorted([(o["line"], o["target"]) for o in regex_ops if o["rewrites"] and o["target"]]
                         + [(ln, tgt) for ln, tgt in unchecked.items() if tgt])
        hunks = []
        if APPLY_RE.search(text):
            patch = posixpath.join(posixpath.dirname(script), "host.patch")
            body = reader.read(patch)
            if body is not None:
                hunks = [{"label": patch, "target": t, "line": n, "old": o, "new": w} if o else
                         {"label": patch, "target": t, "line": n, "new": w}  # a pure addition
                         for t, n, o, w in parse_unified_diff(body)]
        events = [(0, c["line"], c) for c in copies] + [(1, h["line"], h) for h in hunks] \
            + [(2, e["line"], e) for e in edits]
        unresolved = stale_here = unverifiable_here = composed_here = 0
        for kind, _, item in sorted(events, key=lambda x: (x[0], x[1])):
            if kind == 0:
                if item["dst"] not in base:
                    base[item["dst"]] = reader.read(item["src"])
                continue
            label, t, new = item.get("label", script), item["target"], item["new"]
            if "old" not in item:  # text the script appends or writes from a literal
                history.setdefault(t, []).append(Earlier(label, item["line"], "", new))
                continue
            old = item["old"]
            base_text = base_of(t)
            prior = history.setdefault(t, [])
            in_base = base_text is not None and old in base_text
            in_prior = any(old in p.new for p in prior)
            missing, rewrites = [], []
            if base_text is None and not prior:
                status = "TARGET-NOT-IN-BASE"
            elif in_base and not prior and item.get("n") is not None and base_text.count(old) != item["n"]:
                # The first edit of a file sees the unpatched text, so edit()'s count check is exact here.
                status = "COUNT"
            elif in_base or in_prior:
                status = "ok"
                # Hunks of one patch are all matched against the same text and cannot invalidate each other.
                others = [p for p in prior if p.script != label or label == script]
                gone = removed_since_produced(old, others, base_text, item.get("n") or 1)
                if gone:
                    status, missing, rewrites = "STALE", [gone[1][0]], [f"{gone[0].script}:{gone[0].line}"]
            else:
                missing = unexplained(old, base_text, prior)
                # Hunks of host.patch run before the edits of their script, so only earlier scripts count for them.
                rewrites = rewrites_of(t, script, own_ops if label == script else [], item["line"])
                status = "COMPOSED" if not missing else "UNVERIFIABLE" if rewrites else "UNRESOLVED"
            found = Finding(label, item["line"], t, status, old, missing[0] if missing else "", tuple(rewrites))
            if status == "COMPOSED":
                composed_here += 1
                composed.append(found)
            elif status == "UNVERIFIABLE":
                unverifiable_here += 1
                composed.append(found)
            elif status != "ok":
                if status == "STALE":
                    stale_here += 1
                else:
                    unresolved += 1
                findings.append(found)
            elif not in_prior:
                mine = stripped_lines(old, 30)
                for p in prior:
                    shared = mine & stripped_lines(p.old, 30)
                    if shared and not any(ln in p.new for ln in shared):
                        overlaps.append(Overlap(label, item["line"], t, p.script, p.line, sorted(shared)[0]))
                        break
            prior.append(Earlier(label, item["line"], old, new))
        for ln, tgt in own_ops:
            touched.setdefault(tgt, []).append(f"{script}:{ln}")
        anchors = sum("old" in e for e in edits + hunks)
        rows.append(Row(script, "ok", anchors, unresolved, stale_here, unverifiable_here, composed_here,
                        len(regex_ops), len(unchecked)))
    return rows, findings, composed, overlaps


def first_line(anchor):
    return anchor.strip().splitlines()[0][:110] if anchor.strip() else repr(anchor)


def report(chain, rows, findings, composed, overlaps, only=None, out=print):
    sel = re.compile(only) if only else None
    shown = lambda name: sel is None or sel.search(name)
    unverifiable = [f for f in composed if f.status == "UNVERIFIABLE"]
    composed = [f for f in composed if f.status == "COMPOSED"]
    stale = [f for f in findings if f.status == "STALE"]
    findings = [f for f in findings if f.status != "STALE"]
    out(f"chain scripts: {len(chain)}")
    out("script | literal anchors | unresolved | stale | unverifiable | composed | "
        "regex ops (unchecked) | non-literal edits (unchecked)")
    for r in rows:
        out(f"{r.script} | {r.status if r.status != 'ok' else r.anchors} | {r.unresolved} | {r.stale} | "
            f"{r.unverifiable} | {r.composed} | {r.regex_ops} | {r.unchecked}")
    total = sum(r.anchors for r in rows)
    out(f"\ntotals: {total} literal anchors, {len(composed)} composed, {len(unverifiable)} unverifiable, "
        f"{len(findings)} unresolved, {len(stale)} stale, {sum(r.regex_ops for r in rows)} regex operations and "
        f"{sum(r.unchecked for r in rows)} non-literal edits not checked")
    out(f"\nUNRESOLVED anchors: {len(findings)}")
    for f in findings:
        if shown(f.script):
            out(f"  {f.script}:{f.line} [{f.status}] {f.target}: {first_line(f.anchor)}")
            if f.missing:
                out(f"      not found: {f.missing[:110]}")
    out(f"\nSTALE anchors (an earlier edit removed part of the text the anchor needs): {len(stale)}")
    for f in stale:
        if shown(f.script):
            out(f"  {f.script}:{f.line} {f.target}: {first_line(f.anchor)}")
            out(f"      removed by {', '.join(f.touched)}: {f.missing[:110]}")
    out(f"\nUNVERIFIABLE anchors (text missing, but an earlier regex or computed edit rewrites the file): "
        f"{len(unverifiable)}")
    for f in unverifiable:
        if shown(f.script):
            out(f"  {f.script}:{f.line} {f.target}: {first_line(f.anchor)}")
            out(f"      not found: {f.missing[:110]}")
            out(f"      earlier unchecked edits of this file: {', '.join(f.touched)}")
    out(f"\nCOMPOSED anchors (not contiguous in one text): {len(composed)}")
    for f in composed:
        if shown(f.script):
            out(f"  {f.script}:{f.line} {f.target}: {first_line(f.anchor)}")
    out(f"\nOVERLAP hazards: {len(overlaps)}")
    for o in overlaps:
        if shown(o.script):
            out(f"  {o.script}:{o.line} {o.target} shares a line with {o.earlier}:{o.earlier_line}: {o.text[:100]}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="checkout to read from (default: GitHub API, read-only)")
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--ref", default=REF, help="branch to read through the API (default: %(default)s)")
    ap.add_argument("--workflow", default=WORKFLOW)
    ap.add_argument("--only", help="regex: print details only for matching scripts")
    ap.add_argument("--strict", action="store_true",
                    help="exit 1 if an anchor is UNRESOLVED, STALE, COUNT or TARGET-NOT-IN-BASE (COMPOSED, UNVERIFIABLE and OVERLAP only warn)")
    args = ap.parse_args(argv)
    reader = FsReader(args.root) if args.root else ApiReader(args.repo, args.ref)
    wf = reader.read(args.workflow)
    if wf is None:
        sys.exit("workflow not readable: " + args.workflow)
    chain = chain_from_workflow(wf)
    rows, findings, composed, overlaps = screen(chain, reader)
    report(chain, rows, findings, composed, overlaps, args.only)
    return 1 if args.strict and findings else 0


if __name__ == "__main__":
    sys.exit(main())
