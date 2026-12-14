import json
import subprocess
import urllib.parse
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "transweb_ai.py"


def run(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(ROOT),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
    )


class CliTests(unittest.TestCase):
    def test_help(self):
        result = run("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("selftest", result.stdout)
        self.assertIn("agent", result.stdout)
        self.assertIn("skill", result.stdout)

    def test_selftest_json(self):
        result = run("selftest", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["skill"], "transweb-ai")

    def test_version(self):
        result = run("--version")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1.8.0", result.stdout)

    def test_help_lists_demo(self):
        result = run("--help")
        self.assertIn("demo", result.stdout)
        self.assertIn("selftest", result.stdout)

    def test_demo_json_offline(self):
        result = run("demo", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["sample"])
        self.assertFalse(payload["created"])
        self.assertFalse(payload["network"])
        self.assertEqual(len(payload["preview"]["workflow"]), 3)

    def test_demo_subcommands_offline(self):
        for kind in ("list", "run", "ppt"):
            with self.subTest(kind=kind):
                result = run("demo", kind, "--json")
                self.assertEqual(result.returncode, 0, result.stderr)
                payload = json.loads(result.stdout)
                self.assertEqual(payload["command"], kind)
                self.assertTrue(payload["sample"])

    def test_list_dry_run_offline(self):
        result = run("list", "--dry-run", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["command"], "list")
        self.assertTrue(payload["sample"])
        self.assertGreaterEqual(len(payload["apps"]), 1)

    def test_ppt_dry_run_offline(self):
        result = run("ppt", "--input", "做一份季度汇报 PPT", "--dry-run", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["command"], "ppt")
        self.assertGreaterEqual(len(payload["preview"]["slideOutline"]), 5)
        self.assertIsNone(payload["preview"]["link"])

    def test_run_dry_run_offline(self):
        result = run("run", "--ids", "11111111111111111111111111111111",
                     "--input", "先写大纲", "--dry-run", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["command"], "run")
        self.assertTrue(payload["sample"])

    def test_selftest_checks_offline_preview(self):
        result = run("selftest", "--json")
        payload = json.loads(result.stdout)
        names = {c["name"] for c in payload["checks"]}
        self.assertIn("offline-preview", names)
        self.assertIn("version-match", names)
        self.assertIn("frontmatter:author", names)

    def test_create_agent_help_via_unified_entry(self):
        result = run("agent", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--file", result.stdout)
        self.assertIn("--publish", result.stdout)

    def test_create_skill_help_via_unified_entry(self):
        result = run("skill", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--stdin", result.stdout)

    def test_create_skill_requires_source(self):
        result = run("skill")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("required", result.stderr)

    def test_create_module_version_matches(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "transweb_create.py"), "--version"],
            cwd=str(ROOT),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1.8.0", result.stdout)

    def test_app_help_via_unified_entry(self):
        result = run("app", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--app-id", result.stdout)
        self.assertIn("--pull", result.stdout)
        self.assertIn("--out-dir", result.stdout)
        self.assertIn("--publish", result.stdout)


class AppPairTests(unittest.TestCase):
    """组件 + 提示词的落盘与校验（不联网）。"""

    @classmethod
    def setUpClass(cls):
        import importlib.util

        path = ROOT / "scripts" / "transweb_create.py"
        spec = importlib.util.spec_from_file_location("transweb_create_mod", path)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def test_write_pair_creates_id_folder_and_overwrites(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            paths = self.mod.write_app_files(tmp, "abc123", "<template/>", "# Role\nA")
            self.assertEqual(paths["component"].name, "appCode.vue")
            self.assertEqual(paths["prompt"].name, "appPrompt.md")
            self.assertEqual(paths["dir"].name, "abc123")
            self.assertTrue(paths["component"].exists())
            # 再次写入覆盖，目录里仍只有一对文件
            self.mod.write_app_files(tmp, "abc123", "<template/>v2", "# Role\nB")
            files = sorted(p.name for p in paths["dir"].iterdir())
            self.assertEqual(files, ["appCode.vue", "appPrompt.md"])
            self.assertIn("v2", paths["component"].read_text())

    def test_validate_component_rejects_missing_structure(self):
        with self.assertRaises(self.mod.SkillError):
            self.mod._validate_app_component("<template></template>")

    def test_inject_default_template(self):
        code = '<script>export default { data: function () { return { defaultTemplate: "", accountData: {} }; } }</script>'
        out = self.mod._inject_default_template(code, "# Role\n测试")
        self.assertNotIn('defaultTemplate: ""', out)
        self.assertIn(urllib.parse.quote("# Role\n测试", safe=""), out)

    def test_parse_component_from_wrapper(self):
        wrapper = 'transweb_abc({"content":[{"content":{"code":"<template><div/></template>"}}]});'
        code = self.mod.parse_app_component(wrapper, "abc")
        self.assertEqual(code, "<template><div/></template>")

    def test_prompt_from_component_decodes_default_template(self):
        code = '<script>export default { data(){ return { defaultTemplate: "%23%20Role%0A%E6%B5%8B%E8%AF%95" } } }</script>'
        self.assertEqual(self.mod.prompt_from_component(code), "# Role\n测试")

    def test_inject_default_template_replaces_non_empty(self):
        code = '<script>export default { data(){ return { defaultTemplate: "%E6%97%A7", accountData: {} } } }</script>'
        out = self.mod._inject_default_template(code, "新提示词")
        self.assertIn(urllib.parse.quote("新提示词", safe=""), out)
        self.assertNotIn("%E6%97%A7", out)

    def test_js_escape_round_trip(self):
        text = "<template>中文 (括号) 😀</template>\n<script>export default {}</script>"
        escaped = self.mod._js_escape(text)
        self.assertNotIn(")", escaped)
        self.assertEqual(self.mod._js_unescape(escaped), text)

    def test_parse_component_decodes_escaped_code(self):
        code = "<template><div>中文</div></template>"
        body = json.dumps({"content": [{"content": {"code": self.mod._js_escape(code)}}]})
        wrapper = "transweb_abc(" + body + ");"
        self.assertEqual(self.mod.parse_app_component(wrapper, "abc"), code)

    def test_pull_requires_app_id(self):
        result = run("app", "--pull", "--json")
        self.assertEqual(result.returncode, 2, result.stderr)
        payload = json.loads(result.stdout)
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["code"], "missing_id")

    def test_app_requires_input_without_pull(self):
        result = run("app", "--json")
        self.assertEqual(result.returncode, 2, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["code"], "bad_input")

    def test_validate_rejects_static_import(self):
        code = '<template><div/></template><script>import axios from "axios"; export default { data(){ return { defaultTemplate: "", accountData: {} } } }</script>'
        with self.assertRaises(self.mod.SkillError):
            self.mod._validate_app_component(code)

    def test_validate_rejects_require(self):
        code = '<template><div/></template><script>var x = require("y"); export default { data(){ return { defaultTemplate: "", accountData: {} } } }</script>'
        with self.assertRaises(self.mod.SkillError):
            self.mod._validate_app_component(code)

    def test_validate_allows_dynamic_script_loader(self):
        code = '<template><div/></template><script>export default { data: function(){ return { defaultTemplate: "", accountData: {} } }, methods: { loadScript: function(src){ var el = document.createElement("script"); el.src = src; document.head.appendChild(el); } } }</script>'
        self.mod._validate_app_component(code)


    def test_build_app_component_embeds_template(self):
        template = (
            "<template>\n"
            "  <div class=\"wizard-input-panel\">{{ title }} {{ content }}</div>\n"
            "</template>\n"
            "<script>\n"
            "export default {\n"
            "  data: function () {\n"
            "    return {\n"
            "      exampleList: [\n"
            "        { name: \"a\", description: \"b\" },\n"
            "      ],\n"
            "      inputPlaceholder: \"...\",\n"
            "      query: {\n"
            "        documentId: \"7d866c16505b8c1f60e731835fa287e8\",\n"
            "      },\n"
            "      defaultTemplate: \"\",\n"
            "      title: \"...\",\n"
            "      introduce: \"...\",\n"
            "      icon: \"...\",\n"
            "    };\n"
            "  },\n"
            "};\n"
            "</script>\n"
        )
        custom = "<template><div>{{ accountData.title }}</div></template>"
        code = self.mod.build_app_component(
            template,
            custom,
            document_id="a" * 32,
            title="测试应用",
            introduce="一句话介绍",
            prompt="# Role\n测试",
            icon="🧩",
        )
        self.assertIn("wizard-input-panel", code)
        self.assertIn("data:text/plain;charset=utf-8;base64,", code)
        self.assertIn(urllib.parse.quote("# Role\n测试", safe=""), code)
        self.assertNotIn("7d866c16505b8c1f60e731835fa287e8", code)
        self.assertEqual(self.mod.extract_embedded_component(code), custom)
        self.assertEqual(self.mod.extract_embedded_component(custom), "")

    def test_build_app_component_uses_doc_id(self):
        template = (
            "<template><div>{{ content }}</div></template>\n<script>\n"
            "export default { data: function () { return {\n"
            "  exampleList: [\n    { name: \"a\", description: \"b\" },\n  ],\n"
            "  inputPlaceholder: \"...\",\n"
            "  query: {\n    documentId: \"7d866c16505b8c1f60e731835fa287e8\",\n  },\n"
            "  defaultTemplate: \"\",\n  title: \"...\",\n  introduce: \"...\",\n  icon: \"...\",\n"
            "}; } };\n</script>\n"
        )
        code = self.mod.build_app_component(
            template, "<template><div/></template>", document_id="b" * 32,
            title="t", introduce="i", prompt="# Role\nx",
        )
        self.assertIn("b" * 32, code)
        self.assertNotIn("7d866c16505b8c1f60e731835fa287e8", code)

class GenerateTests(unittest.TestCase):
    """generate: 记录保存 payload 与 record.html 链接（不联网）。"""

    @classmethod
    def setUpClass(cls):
        import importlib.util

        path = ROOT / "scripts" / "transweb_ai.py"
        spec = importlib.util.spec_from_file_location("transweb_ai_mod", path)
        cls.mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.mod)

    def test_record_viewer_link(self):
        self.assertEqual(
            self.mod.record_viewer_link("https://transweb.cn", "abc123"),
            "https://transweb.cn/bucket/assets/html/record.html?id=abc123",
        )
        self.assertEqual(
            self.mod.record_viewer_link("https://transweb.cn/", "abc123"),
            "https://transweb.cn/bucket/assets/html/record.html?id=abc123",
        )

    def test_build_question_item_private(self):
        item = self.mod.build_question_item(
            "824995b8d94446a7811d45314246d39f", "结果内容", record_id="6b1fd926277410d337b29faf"
        )
        self.assertEqual(item["type"], "uploadText")
        self.assertEqual(item["result"], "结果内容")
        self.assertEqual(item["documentId"], "824995b8d94446a7811d45314246d39f")
        self.assertEqual(item["isShare"], "false")
        self.assertEqual(item["recordId"], "6b1fd926277410d337b29faf")
        self.assertEqual(item["baseId"], "default")

    def test_build_question_item_shared_without_record_id(self):
        item = self.mod.build_question_item("a" * 32, "x", share=True)
        self.assertEqual(item["isShare"], "true")
        self.assertNotIn("recordId", item)

    def test_generate_help(self):
        result = run("generate", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--app-id", result.stdout)
        self.assertIn("--share", result.stdout)

    def test_generate_help_has_record_id(self):
        result = run("generate", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--record-id", result.stdout)

    def test_build_modify_context(self):
        ctx = self.mod.build_modify_context('{"a":1}', "把 a 改成 2")
        self.assertIn('{"a":1}', ctx)
        self.assertIn("把 a 改成 2", ctx)

    def test_generate_record_id_format_checked_before_key(self):
        result = run("generate", "--record-id", "not-an-object-id", "--input", "x", "--json")
        self.assertEqual(result.returncode, 2, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["code"], "bad_input")

    def test_generate_requires_app_or_record(self):
        result = run("generate", "--input", "x", "--json")
        self.assertEqual(result.returncode, 2, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["code"], "bad_input")

    def test_generate_help_has_new_version(self):
        result = run("generate", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--new-version", result.stdout)

    def test_new_version_requires_record_id(self):
        result = run("generate", "--new-version", "--input", "x", "--json")
        self.assertEqual(result.returncode, 2, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["code"], "bad_input")

    def test_build_question_item_base_id(self):
        item = self.mod.build_question_item("a" * 32, "x", base_id="4297869c147206596c8a2213e31c8afd")
        self.assertEqual(item["baseId"], "4297869c147206596c8a2213e31c8afd")
        default_item = self.mod.build_question_item("a" * 32, "x")
        self.assertEqual(default_item["baseId"], "default")


if __name__ == "__main__":
    unittest.main()
