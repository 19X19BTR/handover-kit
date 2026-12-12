# 交付交接包生成器（handover-kit）

[![CI](https://github.com/19X19BTR/handover-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/19X19BTR/handover-kit/actions/workflows/ci.yml)

交付最难的部分不是把系统跑起来，而是**交付之后客户运维能不能自己接手**。文档写得含糊，三个月后半夜出故障，电话还是打给你。

这个工具用一份 JSON 配置，生成四份客户能直接用的文档：

| 文档 | 谁看 | 作用 |
|---|---|---|
| `交付清单.md` | 你 + 客户 | 现场逐项勾选，交付过程留痕 |
| `运维手册.md` | 客户运维 | 服务启停、日志位置、备份恢复、常见故障处理 |
| `验收单.md` | 双方 | 逐项打勾签字，交付结束的标志 |
| `FAQ.md` | 客户运维 | 高频问题速查 |

再加一份 `README.md` 索引。

## 效果

```bash
$ python -m handover_kit examples/config.json --out 交付文档/
✓ 已生成 5 份文档 → 交付文档/
  · README.md
  · 交付清单.md
  · 运维手册.md
  · 验收单.md
  · FAQ.md
```

生成的 `交付清单.md` 长这样（节选）：

```markdown
# 直播间数据看板 · 交付清单

- 客户：某护肤品牌电商部
- 交付负责人：唐瑞　联系方式：13000000000
- 访问地址：https://bi.example.com
- 服务器：10.0.1.21（应用）、10.0.1.22（数据库）

## 二、服务

- [ ] 服务 **bi-api** 已启动（端口 8080）
  - 健康检查：`curl -s localhost:8080/health`
- [ ] 服务 **bi-web** 已启动（端口 80）

## 三、数据与备份

- [ ] 备份策略已配置：每天 02:00 全量备份 MySQL 到 /data/backup，保留 14 天
- [ ] 已完成一次手动备份并验证可恢复
```

生成的 `运维手册.md` 会自动把服务整理成表格：

```markdown
| 服务 | 启动 | 停止 | 重启 | 端口 |
| --- | --- | --- | --- | --- |
| bi-api | `systemctl start bi-api` | `systemctl stop bi-api` | `systemctl restart bi-api` | 8080 |
| bi-web | `systemctl start nginx` | `systemctl stop nginx` | `systemctl stop nginx` | 80 |
```

## 配置怎么写

见 [`examples/config.json`](examples/config.json)，最小可用版本：

```json
{
  "project": "直播间数据看板",
  "customer": "某护肤品牌电商部",
  "owner": "唐瑞",
  "services": [
    {"name": "bi-api", "start": "systemctl start bi-api", "stop": "systemctl stop bi-api", "port": 8080}
  ],
  "backup": "每天 02:00 全量备份，保留 14 天",
  "acceptance": ["能通过域名登录", "核心指标与后台一致"]
}
```

| 字段 | 必需 | 说明 |
|---|---|---|
| `project` | ✅ | 项目名 |
| `customer` | ✅ | 客户名（文档里要署名） |
| `services` | ✅ | 服务列表；每项至少要有 `start` 或 `stop` |
| `backup` | ✅ | 备份策略 |
| `acceptance` | ✅ | 验收项（一项一行，会生成勾选表） |
| `owner` / `contact` | 建议 | 交付负责人与联系方式 |
| `env_url` / `servers` | 建议 | 访问地址与服务器清单 |
| `dependencies` | 可选 | 依赖清单，会写进交付清单 |
| `rollback` | 建议 | 回滚方案，会单独生成一节 |
| `faq` | 可选 | `[{"q": "...", "a": "..."}]` |
| `notes` | 可选 | 补充说明（比如客户网络限制） |

## 校验：缺东西会告诉你缺什么

```bash
$ python -m handover_kit examples/半成品.json
配置检查发现问题：
  ! 缺少 services：客户运维至少要能启停服务
  ! 缺少 backup：备份策略不写清楚，出事没人能救
  ! 缺少 acceptance：没有验收项，交付就没有结束标志

继续生成（缺失的地方会留空，交付前记得补）
```

校验项不是随便定的——**每一个都对应一种真实的售后电话**：

- 没有 `services` → 客户不知道怎么重启
- 没有 `backup` → 出事没人能恢复数据
- 没有 `acceptance` → 交付没有终点，会被无限追加需求

`--strict` 模式下，配置有问题直接不生成（返回码 2），适合放进 CI 或交付流程里做闸门。

## 用法

```bash
# 生成到默认目录 handover/
python -m handover_kit examples/config.json

# 指定输出目录
python -m handover_kit examples/config.json --out 交付文档/

# 配置不全就不许生成
python -m handover_kit examples/config.json --strict
```

退出码：`0` 正常、`1` 配置读不了、`2` 校验不通过（strict）。

## 测试

```bash
python -m unittest discover -s tests -t .
```

19 个用例，零依赖：

- **配置**：字符串形式的服务、文件不存在、非法 JSON、顶层不是对象
- **校验**：完整配置零问题、缺项目名/客户、缺服务/验收/备份、服务缺启停命令
- **渲染**：交付清单要素、运维手册表格、验收单逐项、FAQ 表格、索引四份文档、缺字段留占位
- **生成**：五份文件落盘、内容含项目名
- **CLI**：正常返回 0、strict 返回 2、配置坏了返回 1

## 已知限制

- 只输出 Markdown，没做 Word/PDF（客户要盖章的话可以再转）
- 不做多语言（中文模板）
- 一台机器多个环境（测试/生产）要各写一份配置

## License

MIT
