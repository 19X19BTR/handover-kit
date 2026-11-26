"""交付配置：定义 + 校验。

用 JSON 而不是 YAML，是为了零依赖（标准库 json）。配置里的字段就是交付时
必须交代清楚的东西，缺了哪个，客户运维接手时就会来问你哪个。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


class ConfigError(ValueError):
    """配置缺失或格式不对，带出具体是哪个字段。"""


@dataclass
class Service:
    """一个需要客户运维知道怎么启停的服务。"""

    name: str
    start: str = ""
    stop: str = ""
    restart: str = ""
    port: int | None = None
    log: str = ""
    health_check: str = ""


@dataclass
class ProjectConfig:
    project: str
    customer: str = ""
    owner: str = ""
    contact: str = ""
    env_url: str = ""
    servers: list[str] = field(default_factory=list)
    services: list[Service] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    backup: str = ""
    rollback: str = ""
    faq: list[dict] = field(default_factory=list)
    acceptance: list[str] = field(default_factory=list)
    notes: str = ""

    # ---- 校验 ----
    def validate(self) -> list[str]:
        """返回问题列表（空 = 合格）。不抛异常，方便一次报全部问题。"""
        problems: list[str] = []
        if not self.project.strip():
            problems.append("缺少 project（项目名）")
        if not self.customer.strip():
            problems.append("缺少 customer（客户名）——交付文档里没法署名")
        if not self.services:
            problems.append("缺少 services：客户运维至少要能启停服务")
        for index, service in enumerate(self.services, 1):
            if not service.name.strip():
                problems.append(f"services 第 {index} 项缺少 name")
            if not (service.start or service.stop):
                problems.append(f"服务 {service.name or index} 没有 start/stop 命令")
        if not self.acceptance:
            problems.append("缺少 acceptance：没有验收项，交付就没有结束标志")
        if not self.backup.strip():
            problems.append("缺少 backup：备份策略不写清楚，出事没人能救")
        return problems


def load_config(path: str | Path) -> ProjectConfig:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"找不到配置文件：{path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"配置文件不是合法 JSON：{exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError("配置文件顶层必须是对象")

    services = []
    for item in raw.get("services", []) or []:
        if isinstance(item, str):
            services.append(Service(name=item))
            continue
        if not isinstance(item, dict):
            raise ConfigError("services 每一项必须是对象或字符串")
        services.append(Service(
            name=str(item.get("name", "")).strip(),
            start=str(item.get("start", "")),
            stop=str(item.get("stop", "")),
            restart=str(item.get("restart", "")),
            port=item.get("port"),
            log=str(item.get("log", "")),
            health_check=str(item.get("health_check", "")),
        ))

    return ProjectConfig(
        project=str(raw.get("project", "")).strip(),
        customer=str(raw.get("customer", "")).strip(),
        owner=str(raw.get("owner", "")).strip(),
        contact=str(raw.get("contact", "")).strip(),
        env_url=str(raw.get("env_url", "")).strip(),
        servers=[str(s) for s in raw.get("servers", []) or []],
        services=services,
        dependencies=[str(d) for d in raw.get("dependencies", []) or []],
        backup=str(raw.get("backup", "")).strip(),
        rollback=str(raw.get("rollback", "")).strip(),
        faq=list(raw.get("faq", []) or []),
        acceptance=[str(a) for a in raw.get("acceptance", []) or []],
        notes=str(raw.get("notes", "")).strip(),
    )
