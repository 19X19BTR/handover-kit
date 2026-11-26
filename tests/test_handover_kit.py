#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""handover-kit 的单元测试。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from handover_kit import cli, render  # noqa: E402
from handover_kit.schema import ConfigError, ProjectConfig, Service, load_config  # noqa: E402


def full_config() -> ProjectConfig:
    return ProjectConfig(
        project="看板项目",
        customer="客户A",
        owner="唐瑞",
        contact="13000000000",
        env_url="https://bi.example.com",
        servers=["10.0.0.1"],
        services=[
            Service(name="api", start="systemctl start api", stop="systemctl stop api",
                    port=8080, log="/var/log/api.log", health_check="curl localhost:8080/health"),
            Service(name="web", start="systemctl start nginx", port=80),
        ],
        dependencies=["Python 3.10", "MySQL 8.0"],
        backup="每天 02:00 全量备份，保留 14 天",
        rollback="切回 previous 目录并重启",
        faq=[{"q": "打不开", "a": "先看 health 再查日志"}],
        acceptance=["能登录", "指标与后台一致"],
    )


class TestConfig(unittest.TestCase):
    def test_字符串形式的服务也能读(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            path.write_text(json.dumps({"project": "P", "services": ["api", "web"]}), encoding="utf-8")
            cfg = load_config(path)
            self.assertEqual([s.name for s in cfg.services], ["api", "web"])

    def test_文件不存在(self):
        with self.assertRaises(ConfigError):
            load_config("/tmp/肯定不存在的配置.json")

    def test_非法JSON(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            path.write_text("{不是json", encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(path)

    def test_顶层必须是对象(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            path.write_text("[]", encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(path)


class TestValidate(unittest.TestCase):
    def test_完整配置没有问題(self):
        self.assertEqual(full_config().validate(), [])

    def test_缺项目名和客户(self):
        cfg = ProjectConfig(project="", customer="", services=[Service("api", start="x")],
                            acceptance=["a"], backup="b")
        problems = cfg.validate()
        self.assertTrue(any("project" in p for p in problems))
        self.assertTrue(any("customer" in p for p in problems))

    def test_缺服务和验收和备份(self):
        problems = ProjectConfig(project="P", customer="C").validate()
        self.assertTrue(any("services" in p for p in problems))
        self.assertTrue(any("acceptance" in p for p in problems))
        self.assertTrue(any("backup" in p for p in problems))

    def test_服务缺启停命令(self):
        cfg = full_config()
        cfg.services.append(Service(name="空服务"))
        problems = cfg.validate()
        self.assertTrue(any("start/stop" in p for p in problems))


class TestRender(unittest.TestCase):
    def test_交付清单包含关键要素(self):
        md = render.render_checklist(full_config())
        self.assertIn("# 看板项目 · 交付清单", md)
        self.assertIn("服务 **api** 已启动（端口 8080）", md)
        self.assertIn("健康检查", md)
        self.assertIn("每天 02:00 全量备份", md)
        self.assertIn("- [ ]", md)

    def test_运维手册有启停表(self):
        md = render.render_runbook(full_config())
        self.assertIn("| 服务 | 启动 | 停止 | 重启 | 端口 |", md)
        self.assertIn("`systemctl start api`", md)
        self.assertIn("/var/log/api.log", md)
        self.assertIn("常见故障处理", md)
        self.assertIn("打不开", md)

    def test_验收单逐项列出(self):
        md = render.render_acceptance(full_config())
        self.assertIn("| 1 | 能登录 |", md)
        self.assertIn("| 2 | 指标与后台一致 |", md)
        self.assertIn("客户方", md)

    def test_FAQ表格(self):
        md = render.render_faq(full_config())
        self.assertIn("| 1 | 打不开 | 先看 health 再查日志 |", md)

    def test_没有FAQ时给提示(self):
        cfg = full_config()
        cfg.faq = []
        self.assertIn("_暂无_", render.render_faq(cfg))

    def test_索引列四份文档(self):
        md = render.render_index(full_config())
        for name in ("交付清单.md", "运维手册.md", "验收单.md", "FAQ.md"):
            self.assertIn(name, md)

    def test_缺失字段时留占位提示(self):
        cfg = full_config()
        cfg.backup = ""
        self.assertIn("配置里没写", render.render_checklist(cfg))


class TestBuildAll(unittest.TestCase):
    def test_生成五份文件(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = render.build_all(full_config(), tmp)
            self.assertEqual(len(written), 5)
            names = sorted(p.name for p in written)
            self.assertIn("交付清单.md", names)
            self.assertIn("运维手册.md", names)
            self.assertIn("验收单.md", names)
            self.assertIn("FAQ.md", names)
            all_text = "".join(p.read_text(encoding="utf-8") for p in written)
            self.assertIn("看板项目", all_text)


class TestCli(unittest.TestCase):
    def _write(self, tmp, payload) -> str:
        path = Path(tmp) / "c.json"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        return str(path)

    def test_正常生成返回0(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._write(tmp, {"project": "P", "customer": "C",
                                    "services": [{"name": "api", "start": "s"}],
                                    "acceptance": ["a"], "backup": "b"})
            out = str(Path(tmp) / "out")
            self.assertEqual(cli.main([cfg, "--out", out]), 0)
            self.assertTrue((Path(out) / "交付清单.md").exists())

    def test_strict模式配置不全返回2(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self._write(tmp, {"project": "P"})
            self.assertEqual(cli.main([cfg, "--strict", "--out", str(Path(tmp) / "o")]), 2)

    def test_配置坏了返回1(self):
        self.assertEqual(cli.main(["/tmp/不存在的配置.json"]), 1)


if __name__ == "__main__":
    unittest.main()
