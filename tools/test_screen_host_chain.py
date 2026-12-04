#!/usr/bin/env python3
"""Tests for screen_host_chain.py. Synthetic fixtures only: no network, no repository access.

    python3 -m unittest tools/test_screen_host_chain.py
"""
import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "screen_host_chain", Path(__file__).with_name("screen_host_chain.py"))
shc = importlib.util.module_from_spec(_spec)
sys.modules["screen_host_chain"] = shc
_spec.loader.exec_module(shc)

MAIN = "src/native/main.cpp"
BASE_MAIN = """int a;
if (SettingInt("big_cores", 1) && cond) go();
void f() { work(); }
int tail_line_that_stays_unchanged = 1;
"""

PATH_HELPER = '''
from pathlib import Path
def edit(p, old, new, n=1):
    s = p.read_text()
    if s.count(old) != n:
        raise RuntimeError("anchor")
    p.write_text(s.replace(old, new))
def host(root):
'''

TEXT_HELPER = '''
from pathlib import Path
def edit(s, old, new, n=1):
    if s.count(old) != n:
        raise RuntimeError("anchor")
    return s.replace(old, new)
def host(root):
    p = root / "src/native/main.cpp"
    s = p.read_text()
'''


class DictReader:
    def __init__(self, files):
        self.files = files

    def read(self, path):
        return self.files.get(path)


def path_script(*edits, target=MAIN):
    body = "".join(f"    edit(root / {target!r}, {old!r}, {new!r}{extra})\n" for old, new, extra in edits)
    return PATH_HELPER + body


def run(scripts, files, chain=None):
    files = dict(files)
    files.update(scripts)
    return shc.screen(chain or list(scripts), DictReader(files))


class ChainFromWorkflow(unittest.TestCase):
    def test_only_the_named_step_in_order_without_duplicates(self):
        wf = (
            "jobs:\n  b:\n    steps:\n"
            "      - name: Earlier step\n        run: python3 native-v10/apply.py host .\n"
            "      - name: Link optimized ARM64 engine and physics\n"
            "        run: |\n"
            "          python3 native-v20/optimize-host.py\n"
            "          python3 native-v36/apply.py host .\n"
            "          python3 native-v20/optimize-host.py\n"
            "      - name: Later step\n        run: python3 native-v99/apply.py host .\n")
        self.assertEqual(shc.chain_from_workflow(wf),
                         ["native-v20/optimize-host.py", "native-v36/apply.py"])


class Anchors(unittest.TestCase):
    def test_anchor_in_base_is_ok(self):
        s = {"native-v1/apply.py": path_script(("work();", "work2();", ""))}
        rows, findings, composed, overlaps = run(s, {MAIN: BASE_MAIN})
        self.assertEqual((rows[0].anchors, rows[0].unresolved), (1, 0))
        self.assertEqual((findings, composed, overlaps), ([], [], []))

    def test_missing_anchor_is_unresolved(self):
        s = {"native-v1/apply.py": path_script(("not in the source", "x", ""))}
        rows, findings, _, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual([f.status for f in findings], ["UNRESOLVED"])
        self.assertEqual(rows[0].unresolved, 1)

    def test_anchor_may_use_text_from_an_earlier_script(self):
        s = {"native-v1/apply.py": path_script(("work();", "work_fast_path();", "")),
             "native-v2/apply.py": path_script(("work_fast_path();", "work_final();", ""))}
        _, findings, composed, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual((findings, composed), ([], []))

    def test_anchor_straddling_an_earlier_edit_is_composed_not_unresolved(self):
        # The V20 -> V23 pattern: V20 flips a constant, V23's anchor spans the flipped text.
        s = {"native-v1/apply.py": path_script(('SettingInt("big_cores", 1)', 'SettingInt("big_cores", 0)', "")),
             "native-v2/apply.py": path_script(
                 ('int a;\nif (SettingInt("big_cores", 0) && cond) go();\nvoid f()', "x", ""))}
        rows, findings, composed, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual(findings, [])
        self.assertEqual([c.status for c in composed], ["COMPOSED"])
        self.assertEqual(rows[1].composed, 1)

    def test_one_foreign_line_makes_a_straddling_anchor_unresolved(self):
        s = {"native-v1/apply.py": path_script(('SettingInt("big_cores", 1)', 'SettingInt("big_cores", 0)', "")),
             "native-v2/apply.py": path_script(
                 ('int a;\nif (SettingInt("big_cores", 0) && cond) go();\nthis line never existed', "x", ""))}
        _, findings, composed, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual([f.status for f in findings], ["UNRESOLVED"])
        self.assertEqual(composed, [])

    def test_first_edit_with_wrong_occurrence_count(self):
        base = BASE_MAIN + "void g() { work(); }\n"
        s = {"native-v1/apply.py": path_script(("work();", "w();", ""))}
        _, findings, _, _ = run(s, {MAIN: base})
        self.assertEqual([f.status for f in findings], ["COUNT"])
        s = {"native-v1/apply.py": path_script(("work();", "w();", ", 2"))}
        _, findings, _, _ = run(s, {MAIN: base})
        self.assertEqual(findings, [])

    def test_later_edits_are_not_count_checked(self):
        base = BASE_MAIN + "void g() { work(); }\n"
        s = {"native-v1/apply.py": path_script(("int a;", "int a2;", "")),
             "native-v2/apply.py": path_script(("work();", "w();", ""))}
        _, findings, _, _ = run(s, {MAIN: base})
        self.assertEqual(findings, [])

    def test_unknown_target_without_base_is_reported(self):
        s = {"native-v1/apply.py": path_script(("a", "b", ""), target="build/recomp/part_0.c")}
        _, findings, _, _ = run(s, {})
        self.assertEqual([f.status for f in findings], ["TARGET-NOT-IN-BASE"])

    def test_earlier_edit_that_rewrote_a_long_line_is_an_overlap(self):
        long1 = "alpha line that is long enough to be a marker;"
        long2 = "beta line that is also long enough to count;"
        base = f"{long1}\n{long2}\ngamma\n"
        s = {"native-v1/apply.py": path_script((long1, "ALPHA;", "")),
             "native-v2/apply.py": path_script((f"{long1}\n{long2}", "x", ""))}
        _, findings, _, overlaps = run(s, {MAIN: base})
        self.assertEqual(findings, [])
        self.assertEqual(len(overlaps), 1)
        self.assertEqual((overlaps[0].script, overlaps[0].earlier), ("native-v2/apply.py", "native-v1/apply.py"))


    REWRITE = PATH_HELPER + ('    import re\n'
                             '    p = root / "src/native/main.cpp"\n'
                             '    s = p.read_text()\n'
                             '    s, n = re.subn("work", "work2", s)\n'
                             '    p.write_text(s)\n')

    def test_text_that_only_a_regex_rewrite_can_have_made_is_unverifiable(self):
        # The V38 -> V83 pattern: V38 rewrites text with re.subn, V83 anchors on the rewritten text.
        s = {"native-v1/apply.py": self.REWRITE,
             "native-v2/apply.py": path_script(("int a;\nvoid f() { work2(); }", "x", ""))}
        rows, findings, composed, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual(findings, [])
        self.assertEqual([c.status for c in composed], ["UNVERIFIABLE"])
        self.assertEqual(composed[0].missing, "void f() { work2(); }")
        self.assertEqual(len(composed[0].touched), 1)
        self.assertTrue(composed[0].touched[0].startswith("native-v1/apply.py:"))
        self.assertEqual((rows[1].unverifiable, rows[1].composed, rows[1].unresolved), (1, 0, 0))

    def test_a_regex_rewrite_of_another_file_does_not_excuse_an_anchor(self):
        other = self.REWRITE.replace("src/native/main.cpp", "src/native/other.cpp")
        s = {"native-v1/apply.py": other,
             "native-v2/apply.py": path_script(("void f() { work2(); }", "x", ""))}
        _, findings, composed, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual(([f.status for f in findings], composed), (["UNRESOLVED"], []))

    def test_a_regex_probe_that_cannot_change_text_does_not_excuse_an_anchor(self):
        probe = PATH_HELPER + ('    import re\n'
                               '    s = (root / "src/native/main.cpp").read_text()\n'
                               '    re.search("work", s)\n')
        s = {"native-v1/apply.py": probe,
             "native-v2/apply.py": path_script(("void f() { work2(); }", "x", ""))}
        _, findings, composed, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual(([f.status for f in findings], composed), (["UNRESOLVED"], []))

    def test_a_computed_edit_of_the_same_file_also_makes_a_missing_anchor_unverifiable(self):
        computed = PATH_HELPER + ('    p = root / "src/native/main.cpp"\n'
                                  '    edit(p, "work" + suffix(), "work2")\n')
        s = {"native-v1/apply.py": computed,
             "native-v2/apply.py": path_script(("void f() { work2(); }", "x", ""))}
        _, findings, composed, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual((findings, [c.status for c in composed]), ([], ["UNVERIFIABLE"]))

    def test_unresolved_names_the_first_line_nothing_explains(self):
        s = {"native-v1/apply.py": path_script(("int a;\nfirst gone line\nsecond gone line", "x", ""))}
        _, findings, _, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual(findings[0].missing, "first gone line")

    def test_report_lists_unverifiable_anchors_with_the_earlier_edit(self):
        s = {"native-v1/apply.py": self.REWRITE,
             "native-v2/apply.py": path_script(("void f() { work2(); }", "x", ""))}
        rows, findings, composed, overlaps = run(s, {MAIN: BASE_MAIN})
        lines = []
        shc.report(list(s), rows, findings, composed, overlaps, out=lines.append)
        text = "\n".join(lines)
        self.assertIn("UNRESOLVED anchors: 0", text)
        self.assertIn("1 unverifiable", text)
        self.assertIn("not found: void f() { work2(); }", text)
        self.assertIn("earlier unchecked edits of this file: native-v1/apply.py:", text)


class ScriptShapes(unittest.TestCase):
    def test_text_bound_edit_resolves_its_target_through_read_text(self):
        src = TEXT_HELPER + '    s = edit(s, "work();", "w();")\n    p.write_text(s)\n'
        s = {"native-v1/apply.py": src}
        rows, findings, _, _ = run(s, {MAIN: BASE_MAIN})
        self.assertEqual((rows[0].anchors, findings), (1, []))

    def test_str_replace_on_a_file_text_is_an_anchor(self):
        src = PATH_HELPER + ('    p = root / "src/native/main.cpp"\n'
                             '    s = p.read_text()\n'
                             '    s = s.replace("no such anchor", "x")\n')
        _, findings, _, _ = run({"native-v1/apply.py": src}, {MAIN: BASE_MAIN})
        self.assertEqual([f.status for f in findings], ["UNRESOLVED"])

    def test_regex_and_computed_edits_are_counted_but_not_checked(self):
        src = PATH_HELPER + ('    import re\n'
                             '    p = root / "src/native/main.cpp"\n'
                             '    s = re.sub("a", "b", p.read_text())\n'
                             '    name = compute()\n'
                             '    edit(p, "x" + name, "y")\n')
        rows, findings, _, _ = run({"native-v1/apply.py": src}, {MAIN: BASE_MAIN})
        self.assertEqual((rows[0].anchors, rows[0].regex_ops, rows[0].unchecked, findings), (0, 1, 1, []))

    def test_helper_function_edits_use_the_text_passed_in(self):
        src = TEXT_HELPER + ('    s = optimize(s)\n'
                             '    p.write_text(s)\n'
                             'def optimize(s):\n'
                             '    return edit(s, "gone", "x")\n')
        # `host` is defined before `optimize`, which is fine for the reader: functions are collected first.
        _, findings, _, _ = run({"native-v1/apply.py": src}, {MAIN: BASE_MAIN})
        self.assertEqual([f.status for f in findings], ["UNRESOLVED"])

    def test_appended_literal_is_available_to_later_anchors(self):
        # The V35 -> V39/V41 pattern: V35 appends a function to a file, later scripts anchor inside it.
        appender = ('from pathlib import Path\n'
                    'def host(root):\n'
                    '    p = "src/native/main.cpp"\n'
                    '    with Path(p).open("a") as out:\n'
                    '        out.write("""int appended_function(int x) { return x + 1; }\\n""")\n')
        later = path_script(("int appended_function(int x)", "int g(int x)", ""))
        _, findings, _, _ = run({"native-v1/apply.py": appender, "native-v2/apply.py": later}, {MAIN: BASE_MAIN})
        self.assertEqual(findings, [])
        _, findings, _, _ = run({"native-v2/apply.py": later}, {MAIN: BASE_MAIN})
        self.assertEqual([f.status for f in findings], ["UNRESOLVED"])

    def test_literal_written_through_a_module_constant_creates_a_target(self):
        writer = ('from pathlib import Path\n'
                  'HEADER = "inline int made_by_script() { return 7; }\\n"\n'
                  'def host(root):\n'
                  '    Path("src/native/made.h").write_text(HEADER)\n')
        later = path_script(("inline int made_by_script()", "inline int renamed()", ""), target="src/native/made.h")
        rows, findings, _, _ = run({"native-v1/apply.py": writer, "native-v2/apply.py": later}, {})
        self.assertEqual((findings, rows[0].anchors), ([], 0))

    def test_literals_passed_to_a_helper_keep_their_path_meaning(self):
        writer = ('from pathlib import Path\n'
                  'def put(path, text):\n'
                  '    Path(path).write_text(text)\n'
                  'def host(root):\n'
                  '    put("src/native/made.h", "inline int via_helper() { return 1; }\\n")\n')
        later = path_script(("inline int via_helper()", "inline int renamed()", ""), target="src/native/made.h")
        _, findings, _, _ = run({"native-v1/apply.py": writer, "native-v2/apply.py": later}, {})
        self.assertEqual(findings, [])

    def test_helper_called_twice_keeps_both_anchors(self):
        src = TEXT_HELPER + ('    s = rename(s, "work();", "w1();")\n'
                             '    s = rename(s, "no such text", "w2();")\n'
                             '    p.write_text(s)\n'
                             'def rename(s, old, new):\n'
                             '    return edit(s, old, new)\n')
        rows, findings, _, _ = run({"native-v1/apply.py": src}, {MAIN: BASE_MAIN})
        self.assertEqual(rows[0].anchors, 2)
        self.assertEqual([f.status for f in findings], ["UNRESOLVED"])

    def test_copied_file_becomes_the_base_of_later_edits(self):
        src = ('import shutil\nfrom pathlib import Path\nHERE = Path(__file__).resolve().parent\n'
               'def edit(p, old, new, n=1):\n    pass\n'
               'def host(root):\n'
               '    shutil.copyfile(HERE / "work.hpp", root / "src/native/work.hpp")\n'
               '    edit(root / "src/native/work.hpp", "inline int one()", "inline int uno()")\n')
        files = {"native-v1/work.hpp": "inline int one() { return 1; }\n"}
        _, findings, _, _ = run({"native-v1/apply.py": src}, files)
        self.assertEqual(findings, [])


PATCH = """diff --git a/src/native/main.cpp b/src/native/main.cpp
--- a/src/native/main.cpp
+++ b/src/native/main.cpp
@@ -2,3 +2,4 @@
 if (SettingInt("big_cores", 1) && cond) go();
-void f() { work(); }
+void f() { work2(); }
+void patched_by_git_apply();
 int tail_line_that_stays_unchanged = 1;
"""

APPLY_V36 = ('import subprocess\n'
             'def host(root):\n'
             '    subprocess.check_call(["git", "apply", "native-v1/host.patch"], cwd=root)\n')


class UnifiedDiff(unittest.TestCase):
    def test_parse_gives_old_and_new_images_per_target(self):
        [(target, line, old, new)] = shc.parse_unified_diff(PATCH)
        self.assertEqual(target, MAIN)
        self.assertEqual(old, 'if (SettingInt("big_cores", 1) && cond) go();\nvoid f() { work(); }\n'
                              'int tail_line_that_stays_unchanged = 1;')
        self.assertEqual(new, 'if (SettingInt("big_cores", 1) && cond) go();\nvoid f() { work2(); }\n'
                              'void patched_by_git_apply();\nint tail_line_that_stays_unchanged = 1;')
        self.assertGreater(line, 1)

    def test_empty_line_inside_a_hunk_is_blank_context(self):
        patch = ("--- a/src/native/main.cpp\n+++ b/src/native/main.cpp\n@@ -1,3 +1,3 @@\n"
                 " int a;\n\n-void f() { work(); }\n+void f() { work2(); }\n")
        base = "int a;\n\nvoid f() { work(); }\n"
        scripts = {"native-v1/apply.py": APPLY_V36}
        _, findings, composed, _ = run(scripts, {"native-v1/host.patch": patch, MAIN: base})
        self.assertEqual((findings, composed), ([], []))

    def test_new_file_hunk_is_text_not_an_anchor(self):
        patch = ("--- /dev/null\n+++ b/src/native/brand_new.h\n@@ -0,0 +1,2 @@\n"
                 "+inline int brand_new_a() { return 1; }\n+inline int brand_new_b() { return 2; }\n")
        later = path_script(("inline int brand_new_a()", "inline int renamed()", ""), target="src/native/brand_new.h")
        scripts = {"native-v1/apply.py": APPLY_V36, "native-v2/apply.py": later}
        rows, findings, _, _ = run(scripts, {"native-v1/host.patch": patch})
        self.assertEqual((findings, rows[0].anchors), ([], 0))

    def test_patch_text_explains_the_anchor_of_a_later_script(self):
        later = path_script(("void patched_by_git_apply();", "void patched();", ""))
        files = {"native-v1/host.patch": PATCH, MAIN: BASE_MAIN}
        scripts = {"native-v1/apply.py": APPLY_V36, "native-v2/apply.py": later}
        rows, findings, composed, _ = run(scripts, files)
        self.assertEqual((findings, composed), ([], []))
        self.assertEqual((rows[0].anchors, rows[0].unresolved), (1, 0))

    def test_without_the_patch_the_same_anchor_is_unresolved(self):
        later = path_script(("void patched_by_git_apply();", "void patched();", ""))
        _, findings, _, _ = run({"native-v2/apply.py": later}, {MAIN: BASE_MAIN})
        self.assertEqual([f.status for f in findings], ["UNRESOLVED"])

    def test_patch_hunk_that_does_not_match_is_reported_with_the_patch_name(self):
        stale = PATCH.replace(' if (SettingInt("big_cores", 1) && cond) go();\n', " int stale_context;\n")
        scripts = {"native-v1/apply.py": APPLY_V36}
        _, findings, _, _ = run(scripts, {"native-v1/host.patch": stale, MAIN: BASE_MAIN})
        self.assertEqual([(f.script, f.status) for f in findings], [("native-v1/host.patch", "UNRESOLVED")])


class StaleAnchors(unittest.TestCase):
    # V104 in miniature: an early edit makes the text, a later one removes it, a still later anchor needs it.
    BLOCK = ("bool InArea(uint32_t target) {\n"
             "    return g_base && target - g_base < kSize;\n"
             "}\n"
             "bool Dispatch(Ctx* ctx, uint32_t target) {")
    BASE = f"int first_unrelated_line = 1;\n{BLOCK}\n    const auto index = target / kSlot;\n"

    def remover(self, new="bool Dispatch2(Ctx* ctx, uint32_t target) {"):
        return path_script((self.BLOCK, new, ""))

    def test_anchor_whose_text_a_later_edit_removed_is_stale(self):
        s = {"native-v1/apply.py": self.remover(),
             "native-v2/apply.py": path_script((self.BLOCK, "x", ""))}
        rows, findings, _, overlaps = run(s, {MAIN: self.BASE})
        self.assertEqual([(f.script, f.status) for f in findings], [("native-v2/apply.py", "STALE")])
        self.assertEqual(findings[0].missing, "bool InArea(uint32_t target) {")
        self.assertTrue(findings[0].touched[0].startswith("native-v1/apply.py:"))
        self.assertEqual((rows[1].anchors, rows[1].unresolved, rows[1].stale, overlaps), (1, 0, 1, []))

    def test_text_produced_again_after_the_removal_is_not_stale(self):
        s = {"native-v1/apply.py": self.remover(),
             "native-v2/apply.py": path_script(("bool Dispatch2(Ctx* ctx, uint32_t target) {", self.BLOCK, "")),
             "native-v3/apply.py": path_script((self.BLOCK, "x", ""))}
        _, findings, _, _ = run(s, {MAIN: self.BASE})
        self.assertEqual(findings, [])

    def test_edit_that_only_changes_the_line_before_the_block_does_not_make_it_stale(self):
        context = "bool InArea(uint32_t target) {\n    return g_base && target - g_base < kSize;"
        s = {"native-v1/apply.py": path_script(
                 (f"int first_unrelated_line = 1;\n{context}", f"int first_changed_line = 1;\n{context}", "")),
             "native-v2/apply.py": path_script((self.BLOCK, "x", ""))}
        _, findings, _, overlaps = run(s, {MAIN: self.BASE})
        self.assertEqual((findings, overlaps), ([], []))

    def test_a_single_shared_line_is_only_an_overlap_warning(self):
        line = "    return g_base && target - g_base < kSize;"
        s = {"native-v1/apply.py": path_script((line, "    return false;", "")),
             "native-v2/apply.py": path_script((self.BLOCK, "x", ""))}
        _, findings, _, overlaps = run(s, {MAIN: self.BASE})
        self.assertEqual(findings, [])
        self.assertEqual([o.script for o in overlaps], ["native-v2/apply.py"])

    def test_same_statements_at_another_indentation_are_another_place(self):
        # V27 makes CallImport (4 spaces) and rewrites the same statements elsewhere (8 spaces).
        four = "    value = LoadSomething(first_argument);\n    other = StoreSomething(second_argument);"
        eight = "\n".join("    " + ln for ln in four.split("\n"))
        base = f"int marker = 0;\nvoid b() {{\n{eight}\n}}\n"
        s = {"native-v1/apply.py": path_script(("int marker = 0;", f"int marker = 0;\n{four}", "")),
             "native-v2/apply.py": path_script((eight, "x", "")),
             "native-v3/apply.py": path_script((four, "y", ""))}
        _, findings, _, _ = run(s, {MAIN: base})
        self.assertEqual(findings, [])

    def test_block_that_occurs_elsewhere_in_the_file_is_not_attributed_to_the_edit(self):
        run_lines = "    std::lock_guard<std::mutex> lock(g_mutex);\n    const uint64_t frame = g_frames.load();"
        first, second = f"if (a) {{\n{run_lines}\n", f"if (b) {{\n{run_lines}\n"
        base = f"{first}}}\n{second}}}\n"
        s = {"native-v1/apply.py": path_script((first, "x", "")),
             "native-v2/apply.py": path_script((second, "y", ""))}
        _, findings, _, _ = run(s, {MAIN: base})
        self.assertEqual(findings, [])

    def test_block_that_occurs_exactly_as_often_as_the_anchor_expects_is_stale(self):
        block = "    if (InArea(target)) {\n        CallImport(ctx, target);\n        return;\n    }"
        base = f"void a() {{\n{block}\n}}\nvoid b() {{\n{block}\n}}\n"
        s = {"native-v1/apply.py": path_script((block, "    if (Dispatch(ctx, target)) return;", ", 2")),
             "native-v2/apply.py": path_script((block, "x", ", 2"))}
        _, findings, _, _ = run(s, {MAIN: base})
        self.assertEqual([f.status for f in findings], ["STALE"])

    PATCH_REMOVING_BLOCK = ("--- a/src/native/main.cpp\n+++ b/src/native/main.cpp\n@@ -1,6 +1,3 @@\n"
                            " int first_unrelated_line = 1;\n"
                            "-bool InArea(uint32_t target) {\n"
                            "-    return g_base && target - g_base < kSize;\n"
                            "-}\n"
                            "-bool Dispatch(Ctx* ctx, uint32_t target) {\n"
                            "+bool Dispatch2(Ctx* ctx, uint32_t target) {\n"
                            "     const auto index = target / kSlot;\n")

    def test_patch_hunk_that_removed_the_text_makes_a_later_anchor_stale(self):
        s = {"native-v1/apply.py": APPLY_V36, "native-v2/apply.py": path_script((self.BLOCK, "x", ""))}
        _, findings, _, _ = run(s, {"native-v1/host.patch": self.PATCH_REMOVING_BLOCK, MAIN: self.BASE})
        self.assertEqual([(f.script, f.status) for f in findings], [("native-v2/apply.py", "STALE")])
        self.assertTrue(findings[0].touched[0].startswith("native-v1/host.patch:"))

    def test_hunks_of_one_patch_do_not_invalidate_each_other(self):
        # V36: one script makes the first copy of the statements, one patch removes both copies hunk by hunk.
        stmts = "    Ctx* saved = tl_ctx;\n    tl_ctx = ctx;"
        base = ("int first_unrelated_line = 1;\nint marker_for_the_first_copy = 0;\n"
                "int between_the_hunks = 2;\nint more_between = 3;\nint even_more_between = 4;\nint last_between = 5;\n"
                f"{stmts}\nint last_line = 6;\n")
        patch = ("--- a/src/native/main.cpp\n+++ b/src/native/main.cpp\n@@ -1,3 +1,1 @@\n"
                 " int marker_for_the_first_copy = 0;\n-    Ctx* saved = tl_ctx;\n-    tl_ctx = ctx;\n"
                 "@@ -8,4 +6,2 @@\n"
                 " int last_between = 5;\n-    Ctx* saved = tl_ctx;\n-    tl_ctx = ctx;\n int last_line = 6;\n")
        scripts = {"native-v1/apply.py": path_script(("int marker_for_the_first_copy = 0;",
                                                       f"int marker_for_the_first_copy = 0;\n{stmts}", "")),
                   "native-v2/apply.py": APPLY_V36}
        _, findings, _, _ = run(scripts, {"native-v2/host.patch": patch, MAIN: base})
        self.assertEqual(findings, [])

    WORKFLOW = ("jobs:\n  b:\n    steps:\n"
                "      - name: Link optimized ARM64 engine and physics\n"
                "        run: |\n"
                "          python3 native-v1/apply.py host .\n"
                "          python3 native-v2/apply.py host .\n")

    def test_strict_exit_code_and_report_name_the_removing_edit(self):
        files = {".github/workflows/v20-engine.yml": self.WORKFLOW,
                 "native-v1/apply.py": self.remover(),
                 "native-v2/apply.py": path_script((self.BLOCK, "x", "")),
                 MAIN: self.BASE}
        with tempfile.TemporaryDirectory() as tmp:
            for rel, text in files.items():
                (Path(tmp) / rel).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / rel).write_text(text)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                strict, lenient = shc.main(["--root", tmp, "--strict"]), shc.main(["--root", tmp])
        self.assertEqual((strict, lenient), (1, 0))
        text = out.getvalue()
        self.assertIn("1 stale", text)
        self.assertIn("UNRESOLVED anchors: 0", text)
        self.assertIn("STALE anchors (an earlier edit removed part of the text the anchor needs): 1", text)
        self.assertIn("removed by native-v1/apply.py:", text)


class CommandLine(unittest.TestCase):
    WORKFLOW = ("jobs:\n  b:\n    steps:\n"
                "      - name: Link optimized ARM64 engine and physics\n"
                "        run: |\n"
                "          python3 native-v1/apply.py host .\n")

    def run_cli(self, anchor, *flags):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel, text in {".github/workflows/v20-engine.yml": self.WORKFLOW,
                              "native-v1/apply.py": path_script((anchor, "x", "")),
                              MAIN: BASE_MAIN}.items():
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(text)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = shc.main(["--root", tmp, *flags])
        return code, out.getvalue()

    def test_strict_fails_only_for_an_unexplained_anchor(self):
        code, out = self.run_cli("not in the source", "--strict")
        self.assertEqual(code, 1)
        self.assertIn("UNRESOLVED anchors: 1", out)
        self.assertIn("native-v1/apply.py", out)
        code, out = self.run_cli("work();", "--strict")
        self.assertEqual(code, 0)
        self.assertIn("UNRESOLVED anchors: 0", out)

    def test_without_strict_the_exit_code_is_zero(self):
        code, _ = self.run_cli("not in the source")
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
