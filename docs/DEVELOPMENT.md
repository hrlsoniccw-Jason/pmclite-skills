# pmclite-skills 开发与工程化改造文档

- **仓库**：`hrlsoniccw-Jason/pmclite-skills`
- **基线提交**：`dc9177d`（`main`）
- **文档目的**：在不改变现有核心业务口径与写操作安全门禁的前提下，解决技能路由冲突、资源断链、重复维护、工具版本漂移和缺少自动化校验等工程化问题，提升终端用户使用效率与团队迭代效率。

---

## 1. 背景与现状诊断

当前仓库包含 8 个面向 **轻排 MRP-PMC**（DuMate 规范）的技能，但两批提交的工程规范不一致：

| 问题类别 | 现状事实（基于 `dc9177d` 扫描） | 影响 |
| :--- | :--- | :--- |
| **资源断链** | 前 4 个技能均缺少 `SKILL.md` 中引用的 `assets/` 或 `references/` 文件（`pmclite-scheduler` 缺 3 个，其余 3 个各缺 4 个） | 未安装用户无法完成“先演示再引导”，本地文件读取易报错 |
| **重复拷贝** | 4 个新技能中的 `references/install.md`、`references/style.md`、`assets/mcp.json` 经 MD5 校验**字节级完全一致** | 改一处规范需同步 4~8 份，维护成本高 |
| **文档漂移** | `install.md` 仍写“五个轻排技能”“15 个工具”，但新技能已引用 `explain_delay`、`suggest_purchase`（共 17 个工具）；根目录缺少 `README.md` | 装了旧版 MRP-PMC 的用户容易把“版本过低”误判为“未安装” |
| **路由重叠** | `pmclite-scheduler` 触发词覆盖了“这单能不能接”“缺什么料”“插个单”“今天生产怎么样”，与 4 个专项技能直接冲突 | 隐式调用时路由不稳定，口径和输出格式漂移 |
| **命名不统一** | `pmclite-scheduler/SKILL.md` 的 `name` 为 `pmclite-scheduler@zhengjinfa33`，其余 7 个技能无后缀 | 技能索引、文档与校验规则需要额外特判 |
| **缺少自动化校验** | 新技能已有 `tests/cases.json`，但仓库无校验脚本与 CI | 断链、工具名拼错、触发词冲突只能靠人工审查 |

### 改造目标

1. **零断链**：所有 `SKILL.md` 引用的本地文件 100% 存在。
2. **单一事实来源**：公共文档与配置模板只在 `shared/` 维护一份，通过脚本分发到各技能目录（保持 DuMate 单目录自包含特性）。
3. **路由清晰**：每个高频意图有唯一主入口技能，总入口不再抢专项技能流量。
4. **可自动验证**：每次 PR/push 自动完成 frontmatter、断链、JSON、工具注册表与同步一致性检查。

---

## 2. 目标目录结构

```text
pmclite-skills/
├── README.md                          # [新增] 仓库总览、8 技能路由表、工具兼容矩阵、开发说明
├── shared/                            # [新增] 公共资产单一事实来源（禁止直接改子技能里的副本）
│   ├── tools.json                     # [新增] MCP 工具契约注册表（17 个工具）
│   ├── assets/
│   │   ├── icon.png                   # 默认兜底图标（各技能也可覆盖）
│   │   └── mcp.json                   # MCP stdio 配置模板
│   └── references/
│       ├── install.md                 # 更新为 8 技能 / 17 工具说明与版本升级指引
│       └── style.md                   # 视觉与输出规范（统一 8 技能口径）
├── scripts/                           # [新增] 工程化脚本（纯 Python 3 标准库，零外部依赖）
│   ├── sync_shared.py                 # 将 shared/ 同步分发到各技能目录，支持 --check
│   └── validate_skills.py             # 静态校验脚本（frontmatter/断链/工具名/JSON/路由词）
├── .github/
│   └── workflows/
│       └── ci.yml                     # [新增] 自动执行 sync --check + validate_skills.py
├── pmclite-scheduler/                 # 补齐 assets/、references/、tests/cases.json
├── pmclite-kit-readiness/             # 补齐 assets/、references/、tests/cases.json
├── pmclite-insertion-assessment/      # 补齐 assets/、references/、tests/cases.json
├── pmclite-schedule-explainer/        # 补齐 assets/、references/、tests/cases.json
├── pmclite-order-review/              # 既有结构完整，纳入 shared 同步
├── pmclite-delay-explain/             # 既有结构完整，纳入 shared 同步
├── pmclite-purchase-suggest/          # 既有结构完整，纳入 shared 同步
└── pmclite-daily-report/              # 既有结构完整，纳入 shared 同步
```

---

## 3. 核心设计方案

### 3.1 技能路由边界规范

原则：**总入口 `pmclite-scheduler` 只承接“排产动作 / 写操作 / 综合操作”，纯查询与纯分析场景全部下放给专项技能。**

| 技能 | 建议唯一职责 | 典型触发词 | 必须写入 `不触发` 的移交对象 | 写操作 |
| :--- | :--- | :--- | :--- | :--- |
| `pmclite-scheduler` | 排程预演与落库、滚动重排、报工、异常上报、批量导入 | 帮我排产、把单排进系统、确认落库、滚动重排、报工 50 件、导入数据 | 接单评审→`order-review`；查缺料→`kit-readiness`；急单影响→`insertion-assessment`；解释日期→`schedule-explainer`；延期归因→`delay-explain`；采购清单→`purchase-suggest`；日报→`daily-report` | 有（强制确认） |
| `pmclite-order-review` | 新询单/未建单或已建单的交期承诺评估 | 这单能不能接、交期来得及吗、敢不敢承诺 | 排程落库→`scheduler`；纯缺料→`kit-readiness` | 无 |
| `pmclite-insertion-assessment` | 已有排程下测算急单插队代价 | 急单塞得进去吗、插单影响谁、顺延几天、换线能少推吗 | 排程落库→`scheduler`；新询单三色评审→`order-review` | 无 |
| `pmclite-kit-readiness` | 逐单/逐工序物料齐套与开工阻断判断 | 这单缺什么料、明天能开工吗、卡在哪道工序 | 全厂/多单采购净缺口→`purchase-suggest`；排程解释→`schedule-explainer` | 可选 `report_incident` |
| `pmclite-schedule-explainer` | 解释已有排程的产线、工时模型、降级与顺延 | 为什么排在这天、为什么变 106 天、降级是什么意思 | 重排/落库→`scheduler`；延期归因→`delay-explain` | 无 |
| `pmclite-delay-explain` | 基于 `explain_delay` 判定逾期主因与证据 | 这单为什么晚了、耽误在哪、逾期原因 | 接单评估→`order-review`；重排→`scheduler` | 无 |
| `pmclite-purchase-suggest` | 基于 `suggest_purchase` 计算多单 BOM 净缺口与在途风险 | 该买什么料、采购清单、再不下单来不来得及 | 单工单开工阻断→`kit-readiness`；创建采购单（不支持） | 无 |
| `pmclite-daily-report` | 今日生产/报工/逾期/异常汇总日报 | 今天生产怎么样、车间日报、写个发群日报 | 延期深度归因→`delay-explain`；月报/财务（不支持） | 无 |

### 3.2 MCP 工具契约注册表（`shared/tools.json`）

将所有技能引用的工具收敛到 `shared/tools.json` 作为唯一权威清单：

| 工具名 | 读写属性 | 协议代际 | 备注 |
| :--- | :--- | :--- | :--- |
| `get_dashboard` | 只读 | 基线 15 工具 | 全技能探活入口 |
| `query_work_orders` | 只读 | 基线 15 工具 | `include=["kit"]` 可作齐套降级源 |
| `query_master_data` | 只读 | 基线 15 工具 | 查产品/物料/BOM/路由/销售订单 |
| `query_records` | 只读 | 基线 15 工具 | 报工与异常记录 |
| `estimate_hours` | 只读 | 基线 15 工具 | 输出 `hoursModel`/`lineSource` |
| `preview_schedule` | 只读 | 基线 15 工具 | 预演不落库 |
| `evaluate_order` | 只读 | 基线 15 工具 | 交期评审 |
| `assess_insertion` | 只读 | 基线 15 工具 | `work_order` 与 `product` 二选一 |
| `check_readiness` | 只读 | 基线 15 工具 | 工序级齐套 |
| `get_import_schema` | 只读 | 基线 15 工具 | 批量导入前置 |
| `apply_schedule` | **写库** | 基线 15 工具 | 需用户明确确认 |
| `reschedule_from_actuals` | **写库** | 基线 15 工具 | 单张重排，需用户明确确认 |
| `report_progress` | **写库** | 基线 15 工具 | 需用户明确确认 |
| `report_incident` | **写库** | 基线 15 工具 | 需用户明确确认 |
| `import_data` | **写库** | 基线 15 工具 | 需用户明确确认 |
| `explain_delay` | 只读 | 扩展工具 | `pmclite-delay-explain` 核心依赖 |
| `suggest_purchase` | 只读 | 扩展工具 | `pmclite-purchase-suggest` 核心依赖 |

建议 JSON 字段结构：

```json
{
  "schema_version": "1.0",
  "tools": [
    {
      "name": "explain_delay",
      "access": "read",
      "tier": "extended",
      "min_app_version": "TBD",
      "description": "按固定规则判定工单逾期主因与证据数值"
    }
  ]
}
```

### 3.3 公共资产同步机制（`scripts/sync_shared.py`）

- 同步映射表（默认对所有 8 个技能生效）：
  - `shared/assets/mcp.json` → `<skill>/assets/mcp.json`
  - `shared/references/install.md` → `<skill>/references/install.md`
  - `shared/references/style.md` → `<skill>/references/style.md`
  - `shared/assets/icon.png` → 仅当 `<skill>/assets/icon.png` 不存在时拷贝（保留各技能自定义图标）。
- 命令行模式：
  - `python3 scripts/sync_shared.py`：执行覆盖同步；
  - `python3 scripts/sync_shared.py --check`：只校验差异，存在不一致时以非 0 退出码失败（供 CI 使用）。

### 3.4 缺失资源补齐清单

| 技能 | 缺失文件 | 处理方式 |
| :--- | :--- | :--- |
| `pmclite-scheduler` | `assets/icon.png`、`assets/mcp.json`、`references/install.md` | 由 `sync_shared.py` 自动补齐（后续可替换专属图标） |
| `pmclite-kit-readiness` | `assets/icon.png`、`assets/demo.json`、`references/install.md`、`references/demo.md` | 公共文件由 `sync_shared.py` 补齐；新建 `assets/demo.json`；将 `references/demo.md` 引用收敛到 `assets/demo.json` 或补写说明文档 |
| `pmclite-insertion-assessment` | `assets/icon.png`、`assets/demo.json`、`references/install.md`、`references/demo.md` | 同上 |
| `pmclite-schedule-explainer` | `assets/icon.png`、`assets/demo.json`、`references/install.md`、`references/demo.md` | 同上 |

**命名统一**：将 `pmclite-scheduler/SKILL.md` 的 `name` 从 `pmclite-scheduler@zhengjinfa33` 调整为与目录名一致的 `pmclite-scheduler`（若发布平台强依赖 `@author` 后缀，则在 `validate_skills.py` 中通过白名单显式声明，并在 `README.md` 注明原因）。

### 3.5 “只读分析 → 确认执行”跨技能接力契约

当只读技能的分析结果需要落库（例如 `insertion-assessment` 建议换线插单、`kit-readiness` 建议登记缺料异常、`order-review` 确认接单后排产），在输出末尾附带**结构化交接行**：

```text
可执行接力：→ pmclite-scheduler | 动作=apply_schedule | 工单=WO-0031 | 产线=SMT产线B | 预计起止=11-17→11-21
```

约束：
- 只读技能仍**禁止**直接调用写工具；
- `pmclite-scheduler` 收到用户“按这个执行”时，直接提取接力字段进行预演核对与复述确认，减少用户重复输入。

### 3.6 双层降级规范（未安装 vs 版本过旧）

在 `shared/references/install.md` 和各技能中统一区分两类失败：

1. **`get_dashboard` 调用失败 / 服务未连接**：判定为“未安装 MRP-PMC 或未接入 MCP”，走 `assets/demo.json` 演示 + 官网下载引导。
2. **`get_dashboard` 成功，但专项工具（`explain_delay` / `suggest_purchase`）报工具不存在**：判定为“本机 MRP-PMC 版本过旧，缺少扩展工具”，明确提示用户前往 `https://www.pmclite.com` 升级客户端，**禁止**误导用户说“你还没安装”。

---

## 4. 自动化校验与测试方案

### 4.1 静态校验脚本（`scripts/validate_skills.py`）

CI 中执行以下检查，任一项失败则阻断合并：

1. **目录与 Frontmatter 校验**：
   - 每个 `pmclite-*/SKILL.md` 必须包含合法 YAML frontmatter，必填 `name`、`description`、`metadata.dumate.{displayName,summary,publisher,version,level,category,tags}`；
   - `name` 与目录名匹配（除非配置允许例外）。
2. **引用断链校验**：
   - 正则提取 `SKILL.md` 中所有 `assets/...`、`references/...`、`tests/...` 路径，验证文件真实存在。
3. **MCP 工具名校验**：
   - 提取 `SKILL.md` 与 `tests/cases.json` 中引用的工具名，验证均在 `shared/tools.json` 注册表中定义；
   - 标记为“只读”的技能，正文中不应把写工具列为可执行调用（允许在“禁区/不调用”中提及，脚本可区分 `readonly_skills` 白名单或人工复核提示）。
4. **JSON 结构校验**：
   - 校验所有 `assets/demo.json`、`assets/mcp.json`、`tests/cases.json` 语法合法且包含必填键（如 `demo.json` 必须含 `notice` 且标注“示例数据”）。

### 4.2 测试集补齐规范（`tests/cases.json`）

沿用现有 `pmclite-order-review/tests/cases.json` 格式（`happy_path` / `edge_case` / `boundary`），为前 4 个技能各补齐至少 5 条用例，重点覆盖核心口径：

- `pmclite-scheduler`：全量预演→确认落库、未确认不落库、`batch_serial_downgraded` 降级解释、`reschedule_from_actuals` 单张不感知队列提示、纯基础资料录入不触发。
- `pmclite-kit-readiness`：单工序齐套判断、半成品缺料追溯、`check_readiness` 失败降级 `include=["kit"]`、工单不存在不降级、在途未计入说明。
- `pmclite-insertion-assessment`：已有工单插单、新产品插单、`work_order` 与 `product` 二选一边界、料不齐先告警、不调用写库工具。
- `pmclite-schedule-explainer`：串行模式分到不同产线解释、`flow` 重叠工时不直接相加、3 天变 106 天降级解释、重排请求移交 `scheduler`。

### 4.3 GitHub Actions（`.github/workflows/ci.yml`）

```yaml
name: Validate Skills

on:
  push:
    branches: [main]
  pull_request:

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Check shared assets are in sync
        run: python3 scripts/sync_shared.py --check
      - name: Validate skills, references, JSON and tool registry
        run: python3 scripts/validate_skills.py
```

---

## 5. 分阶段实施计划

### P0（止血与基线对齐）

- [x] 新增 `shared/tools.json`、`shared/references/{install.md,style.md}`、`shared/assets/mcp.json`。
- [x] 更新 `install.md`（修正“五个技能 / 15 个工具”为最新 8 技能 / 17 工具，补充扩展工具升级提示）。
- [x] 编写 `scripts/sync_shared.py` 并运行一次，补齐前 4 个技能缺失的公共文件。
- [x] 为前 3 个缺失 `assets/demo.json` 的技能补写示例数据（并移除无效 `references/demo.md` 引用）。
- [x] 收窄 `pmclite-scheduler/SKILL.md` 触发词，明确移交规则，消除与 7 个专项技能的路由冲突。
- [x] 新增根目录 `README.md`（含 8 技能路由矩阵与工具兼容矩阵）。
- **验收标准**：`validate_skills.py` 对断链与 frontmatter 零报错。

### P1（自动化与质量保障）

- [x] 编写 `scripts/validate_skills.py` 与 `.github/workflows/ci.yml`。
- [x] 为前 4 个技能补齐 `tests/cases.json`。
- [x] 规范 `pmclite-scheduler` 的 `name` 字段校验（暂以白名单保留 `pmclite-scheduler@zhengjinfa33` 发布标识，待确认是否移除后缀）。
- **验收标准**：CI 绿色通过，8 个技能均具备 `tests/cases.json`。

### P2（体验增效）

- [x] 在只读技能末尾落地统一的“可执行接力”行格式，并在 `pmclite-scheduler` 中补充承接说明。
- [x] 在 `delay-explain`、`purchase-suggest` 中补充“工具不存在 → 提示升级版本”的独立降级分支。
- **验收标准**：抽样走查“分析→落库”与“旧版软件调新工具”两条链路均无断点。

---

## 6. 待确认决策项

1. **`pmclite-scheduler@zhengjinfa33` 后缀**：DuMate 平台发布时是否强制要求带 `@zhengjinfa33`？如果不要求，建议统一改为 `pmclite-scheduler`。
2. **`explain_delay` / `suggest_purchase` 最低客户端版本**：请确认对应的 MRP-PMC 桌面端版本号，以便写入 `shared/tools.json` 和 `install.md`。
3. **`shared/` 同步策略**：确认 DuMate 打包器是否要求每个技能目录独立包含 `references/install.md`、`references/style.md`、`assets/mcp.json`（本文按“必须自包含，通过脚本同步”设计）。
4. **`demo.md` 去留**：前 3 个老技能引用了 `references/demo.md`，是补写该文件，还是统一对齐新技能直接读取 `assets/demo.json`？
