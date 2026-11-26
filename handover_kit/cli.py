"""命令行入口：

    python -m handover_kit examples/config.json --out handover/
"""
from __future__ import annotations

import argparse
import sys

from .render import build_all
from .schema import ConfigError, load_config


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="handover_kit",
        description="交付交接包生成器：一份配置生成交付清单 / 运维手册 / 验收单 / FAQ",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例：
  python -m handover_kit examples/config.json
  python -m handover_kit examples/config.json --out 交付文档/ --strict
""",
    )
    parser.add_argument("config", help="配置 JSON 路径")
    parser.add_argument("--out", default="handover", help="输出目录，默认 handover/")
    parser.add_argument("--strict", action="store_true",
                       help="配置有问题就不生成（默认是生成但打印警告）")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        cfg = load_config(args.config)
    except ConfigError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1

    problems = cfg.validate()
    if problems:
        print("配置检查发现问题：")
        for problem in problems:
            print(f"  ! {problem}")
        if args.strict:
            print("\n✗ --strict 模式下不生成文档，先补全配置", file=sys.stderr)
            return 2
        print("\n继续生成（缺失的地方会留空，交付前记得补）\n")

    written = build_all(cfg, args.out)
    print(f"✓ 已生成 {len(written)} 份文档 → {args.out}")
    for path in written:
        print(f"  · {path.name}")

    if problems:
        print(f"\n⚠ 有 {len(problems)} 项配置待补：影响 {args.out}/ 里的对应段落")
    return 0


if __name__ == "__main__":
    sys.exit(main())
