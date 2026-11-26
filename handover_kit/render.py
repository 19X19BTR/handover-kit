"""从配置生成四份交付文档：交付清单 / 运维手册 / 验收单 / FAQ。"""
from __future__ import annotations

from datetime import date

from .schema import ProjectConfig


def _head(cfg: ProjectConfig, title: str) -> list[str]:
    lines = [f"# {cfg.project} · {title}", ""]
    if cfg.customer:
        lines.append(f"- 客户：{cfg.customer}")
    if cfg.owner:
        lines.append(f"- 交付负责人：{cfg.owner}　{f'联系方式：{cfg.contact}' if cfg.contact else ''}")
    if cfg.env_url:
        lines.append(f"- 访问地址：{cfg.env_url}")
    if cfg.servers:
        lines.append(f"- 服务器：{'、'.join(cfg.servers)}")
    lines.append(f"- 生成日期：{date.today():%Y-%m-%d}")
    lines.append("")
    return lines


def render_checklist(cfg: ProjectConfig) -> str:
    """交付清单：现场一项项勾。"""
    lines = _head(cfg, "交付清单")
    lines += ["## 一、环境与部署", ""]
    lines += ["- [ ] 服务器可登录，账号权限已确认",
              "- [ ] 依赖已安装" + (f"（{'、'.join(cfg.dependencies)}）" if cfg.dependencies else ""),
              "- [ ] 端口已放行（防火墙/安全组）",
              "- [ ] 数据库/存储已初始化并完成连通性验证"]
    lines += ["", "## 二、服务", ""]
    for service in cfg.services:
        line = f"- [ ] 服务 **{service.name}** 已启动"
        if service.port:
            line += f"（端口 {service.port}）"
        lines.append(line)
        if service.health_check:
            lines.append(f"  - 健康检查：`{service.health_check}`")
    lines += ["", "## 三、数据与备份", ""]
    lines.append(f"- [ ] 备份策略已配置：{cfg.backup or '（配置里没写，见下方警告）'}")
    lines.append("- [ ] 已完成一次手动备份并验证可恢复")
    if cfg.rollback:
        lines += ["", "## 四、回滚", "", f"- [ ] 回滚方案已演练：{cfg.rollback}"]
    lines += ["", "## 五、交付确认", "",
              "- [ ] 客户运维已完成一次独立操作（重启服务 + 查看日志）",
              "- [ ] 文档已交付：运维手册、验收单、FAQ",
              "- [ ] 遗留问题已登记并明确责任人", ""]
    return "\n".join(lines)


def render_runbook(cfg: ProjectConfig) -> str:
    """运维手册：客户运维日常要用的东西。"""
    lines = _head(cfg, "运维手册")
    lines += ["## 服务启停", ""]
    if cfg.services:
        lines += ["| 服务 | 启动 | 停止 | 重启 | 端口 |", "| --- | --- | --- | --- | --- |"]
        for service in cfg.services:
            lines.append(f"| {service.name} | `{service.start or '-'}` | `{service.stop or '-'}` | "
                         f"`{service.restart or service.stop or '-'}` | {service.port or '-'} |")
    else:
        lines.append("_配置里没有服务信息_")

    lines += ["", "## 日志", ""]
    if any(s.log for s in cfg.services):
        lines += ["| 服务 | 日志位置 |", "| --- | --- |"]
        for service in cfg.services:
            if service.log:
                lines.append(f"| {service.name} | `{service.log}` |")
    else:
        lines.append("_配置里没有日志路径_")

    lines += ["", "## 备份与恢复", "", f"- 策略：{cfg.backup or '（未填写）'}"]
    if cfg.rollback:
        lines += [f"- 回滚：{cfg.rollback}"]
    lines += ["", "## 常见故障处理", ""]
    if cfg.faq:
        for index, item in enumerate(cfg.faq, 1):
            if isinstance(item, dict):
                question = item.get("q", "")
                answer = item.get("a", "")
            else:
                question, answer = str(item), ""
            lines.append(f"### {index}. {question}")
            if answer:
                lines.append("")
                lines.append(answer)
            lines.append("")
    else:
        lines.append("_配置里没有 FAQ_")

    if cfg.notes:
        lines += ["## 补充说明", "", cfg.notes, ""]
    return "\n".join(lines)


def render_acceptance(cfg: ProjectConfig) -> str:
    """验收单：客户签字用。"""
    lines = _head(cfg, "验收单")
    lines += ["下表由交付方与客户共同确认，逐项通过后签字。", "",
              "| # | 验收项 | 结果 | 备注 |", "| --- | --- | --- | --- |"]
    items = cfg.acceptance or ["（配置里没有验收项）"]
    for index, item in enumerate(items, 1):
        lines.append(f"| {index} | {item} | ☐ 通过　☐ 不通过 |  |")
    lines += ["", "## 签署", "",
              "| 角色 | 姓名 | 签字 | 日期 |", "| --- | --- | --- | --- |",
              f"| 交付方 | {cfg.owner or ''} |  |  |",
              "| 客户方 |  |  |  |", "",
              "> 遗留问题（如有）：", "", "1. ", ""]
    return "\n".join(lines)


def render_faq(cfg: ProjectConfig) -> str:
    lines = _head(cfg, "常见问题")
    if not cfg.faq:
        lines.append("_暂无_")
        return "\n".join(lines)
    lines += ["| # | 问题 | 处理办法 |", "| --- | --- | --- |"]
    for index, item in enumerate(cfg.faq, 1):
        if isinstance(item, dict):
            question, answer = item.get("q", ""), item.get("a", "")
        else:
            question, answer = str(item), ""
        lines.append(f"| {index} | {question} | {answer} |")
    lines.append("")
    return "\n".join(lines)


def render_index(cfg: ProjectConfig) -> str:
    lines = _head(cfg, "交付文档索引")
    lines += ["| 文档 | 用途 |", "| --- | --- |",
              "| 交付清单.md | 现场逐项勾选，交付过程留痕 |",
              "| 运维手册.md | 客户运维日常操作：启停、日志、备份、故障处理 |",
              "| 验收单.md | 双方签字确认，交付结束的标志 |",
              "| FAQ.md | 高频问题速查 |", ""]
    return "\n".join(lines)


DOCS = {
    "README.md": render_index,
    "交付清单.md": render_checklist,
    "运维手册.md": render_runbook,
    "验收单.md": render_acceptance,
    "FAQ.md": render_faq,
}


def build_all(cfg: ProjectConfig, out_dir) -> list:
    """生成全部文档，返回写出的路径列表。"""
    from pathlib import Path

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for filename, render in DOCS.items():
        path = out / filename
        path.write_text(render(cfg), encoding="utf-8")
        written.append(path)
    return written
