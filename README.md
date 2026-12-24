# pmclite-skills

轻排桌面程序 **MRP-PMC**（广州轻排信息科技有限公司，官网：https://www.pmclite.com）的 AI 技能簇仓库（DuMate 规范）。通过本地 `stdio` MCP（`MRP-PMC.exe mcp-server`）连接用户本机加密数据库，提供排产、评审、齐套、插单、解释、归因、采购缺口与车间日报能力。

## 技能路由矩阵（共 8 个技能）

| 技能目录 | 名称 | 核心职责 | 写操作 | 关键工具 |
| :--- | :--- | :--- | :--- | :--- |
| [pmclite-scheduler](./pmclite-scheduler/SKILL.md) | 轻排生产排产 | 排程预演与落库、滚动重排、报工、异常上报、批量导入（总执行入口） | 有（强制确认） | `preview_schedule`、`apply_schedule`、`reschedule_from_actuals`、`report_progress`、`report_incident`、`import_data` |
| [pmclite-order-review](./pmclite-order-review/SKILL.md) | 接单可行性评审 | 新询单/已有工单三色结论、交期来源（警示 `fallback`）、影响面与缺料 | 无（只读） | `assess_insertion`、`evaluate_order`、`estimate_hours`、`check_readiness` |
| [pmclite-insertion-assessment](./pmclite-insertion-assessment/SKILL.md) | 插单评估 | 预演急单插入对现有排程的顺延天数影响，给出插/换线/拆批/不插建议 | 无（只读） | `assess_insertion`、`check_readiness`、`preview_schedule` |
| [pmclite-kit-readiness](./pmclite-kit-readiness/SKILL.md) | 齐套检查 | 逐单、逐工序查物料齐套与缺口，判断明天能否开工 | 可选 `report_incident` | `check_readiness`、`query_work_orders`、`query_master_data` |
| [pmclite-schedule-explainer](./pmclite-schedule-explainer/SKILL.md) | 排产结果解释 | 拆解产线来源、`flow`/`batch` 工时模型、降级标记与顺延原因 | 无（只读） | `estimate_hours`、`preview_schedule`、`query_master_data` |
| [pmclite-delay-explain](./pmclite-delay-explain/SKILL.md) | 延期原因归因 | 基于固定优先级规则判定逾期主因与数值证据 | 无（只读） | `explain_delay`\*、`check_readiness` |
| [pmclite-purchase-suggest](./pmclite-purchase-suggest/SKILL.md) | 采购缺口与下单建议 | 按未完工工单 BOM 一层展开计算净缺口，标出赶不上的在途 | 无（只读） | `suggest_purchase`\*、`query_master_data` |
| [pmclite-daily-report](./pmclite-daily-report/SKILL.md) | 车间日报 | 汇总在制、应开工、完工、报工量、逾期与异常，输出可直接发群模板 | 无（只读） | `get_dashboard`、`query_records`、`query_work_orders` |

> \* 标注的工具属于 **扩展工具**（完整清单见 [shared/tools.json](./shared/tools.json)）。旧版 MRP-PMC 若未包含扩展工具，请在官网升级客户端，而非误判为“未安装”。
>
> 注：`pmclite-scheduler/SKILL.md` 的 `name` 当前保留历史发布标识 `pmclite-scheduler@zhengjinfa33`（在 `scripts/validate_skills.py` 白名单中显式声明）。

## 仓库目录与单一事实来源

- `shared/`：公共资产单一事实来源（`tools.json`、`references/install.md`、`references/style.md`、`assets/mcp.json`、`assets/icon.png`）。
- **不要直接修改各技能目录下的公共文件副本**，请在 `shared/` 修改后运行同步脚本：

```bash
# 同步 shared/ 到所有技能目录
python3 scripts/sync_shared.py

# 校验同步一致性（CI 会自动执行）
python3 scripts/sync_shared.py --check

# 校验 frontmatter、断链、JSON 格式、测试集与工具注册表
python3 scripts/validate_skills.py
```

## 开发文档

详细的工程化改造设计与规范见 [docs/DEVELOPMENT.md](./docs/DEVELOPMENT.md)。
