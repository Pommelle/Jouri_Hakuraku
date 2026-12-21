# 常理剥落 · Jouri Hakuraku

**中文** | [English](README.en.md)

![Jouri Hakuraku](jh_logo.jpeg)

**跨领域红蓝对抗开源情报（OSINT）与异常信号研判引擎**

常理剥落不直接用大模型“拍脑袋”回答自然语言问题，而是把任意领域的重大事件假设（宏观金融、商业并购/违约、监管政策、科技产品发布、供应链异动、地缘安全等）拆解为可观测、可证伪的物理与数据指标，经异构信源归一化、北约海军部 6×6 评级、红蓝双盲辩论，最终由后端确定性硬规则引擎输出可审计的研判结论。

---

## 核心研判流程

1. **01 拆解指标（Planner + HITL）**
   - 输入研判议题与观测窗口，由 `Master` 模型动态生成 8–12 项专属可观测指标，按四类通用信号分层。
   - 支持人工裁剪、新增自定义指标、绑定数据源与一键「重新拆解」。
2. **02 收集证据（Collector + Tagger）**
   - 拉取绑定信源的观测记录，自动完成 **北约海军部 6×6 评级（A–F × 1–6）**、信号属性分类与 **反常静默反转（Silence Flip）** 标记，并追踪无响应的数据缺口（Intelligence Gaps）。
3. **03 红蓝辩论（Adversarial Arena）**
   - 红方与蓝方共享同一证据池进行两轮结构化交锋，所有核心论点强制绑定可点击核验的证据 ID。
4. **04 最终结论（Purple Arbiter）**
   - 仅在后端执行确定性规则裁决，输出四联仪表盘、言行背离度（Say–Do Gap）、常态化脱敏预警、未来 48 小时重点追踪项及可导出的 Markdown 简报。

---

## 通用四维信号体系与裁决规则

| 信号类型 | 简码 | 定义 | 裁决权重逻辑 |
| :--- | :--- | :--- | :--- |
| **前置筹备（存量）** | `STOCK` | 事件落地必需的资源积累、资金/头寸归集、产能排期或制度铺垫 | 未撤回前势能持续有效；持续 ≥21 天提示**常态化脱敏** |
| **临界触发（异动）** | `TRIGGER` | 短期高沉没成本、不可逆的临门动作，或日常惯例信号的**反常中断（Silence Flip）** | 决定事件是否跨过相变阈值（`I_trigger ≥ 2`） |
| **刚性阻断（否决）** | `BLOCKER` | 法律、监管、财务、技术或物理上的硬性门槛 | **一票否决**（`B_blocker ≥ 1` 即排除短期落地） |
| **舆论表态（叙事）** | `NARRATIVE` | 低成本官方声明、辟谣或市场口头预期 | 严格降权，不抵消硬信号；仅用于测算**言行背离度** |

三条硬规则（阈值集中配置于 `backend/app/config/settings.py`）：

- **Rule A（临界触发 · 即将落地）**：`R_stock ≥ 60%` 且 `I_trigger ≥ 2` 且 `B_blocker == 0`
- **Rule B（条件蓄势 · 悬而未决）**：`R_stock ≥ 60%` 且 `I_trigger == 0` 且 `B_blocker == 0`
- **Rule C（常态波动 · 条件未满）**：`R_stock < 60%` 或 `B_blocker ≥ 1`

---

## 外部数据源接入通道

在前端 **「⌘ 模型与数据源」** 中提供三类专用标准化通道（支持直接粘贴 JSON 或填写接口 URL / 本地文件路径），以及通用 URL / RSS / API / File 接入：

- **`social_feed`（Discord / X / Telegram 社交信息流）**：按信源层级与独立交叉印证数自动映射 `B2–D4` 评级。
- **`gis_sensor`（GIS 地理围栏 / ADS-B / AIS / SAR）**：对比当前目标数与 14 天基线均值，自动检测归零静默并触发 `SILENCE_FLIP`。
- **`market_l2`（金融市场 L2 盘口 / 预测市场异动）**：基于盘口撤单率与 `Z-Score` 自动标记高置信度异动（`A1/A2`）。

---

## 项目结构

```text
jouri/
├── backend/                 # FastAPI + Pydantic v2 + SSE + Postgres/Redis 持久化
│   ├── app/
│   │   ├── agents/          # Planner / Collector / Red & Blue Team / Purple Arbiter
│   │   ├── api/             # REST 接口与 SSE 事件流
│   │   ├── config/          # 环境变量与裁决阈值
│   │   ├── schemas/         # Pydantic 数据契约
│   │   ├── services/        # 模型网关、异构信源适配器、持久化
│   │   └── workflow/        # 运行时状态机编排
│   └── tests/               # 单元测试、API 契约测试与端到端冒烟测试
├── frontend/                # React 18 + TypeScript + Vite + Zustand + TailwindCSS
│   └── src/
│       ├── api/             # HTTP 客户端与 SSE 订阅
│       ├── components/      # 设置面板与四阶段交互组件
│       ├── pages/           # 主工作台
│       └── store/           # Zustand 状态管理
└── docker-compose.yml       # 一键容器编排（前端 7300 / 后端 7301 / Postgres / Redis）
```

---

## 快速启动

默认端口：**前端 `7300`**（Vite 自动将 `/api` 与 `/health` 反向代理至后端），**后端 `7301`**。

### 1. 配置环境变量

复制环境变量模板并按需填入 OpenAI-compatible 端点与密钥（不填也可使用 `mock://` 本地规则模式运行）：

```bash
cp backend/.env.example backend/.env
```

### 2. 启动后端（端口 `7301`）

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 7301
```

### 3. 启动前端（端口 `7300`）

```bash
cd frontend
npm install
npm run dev
```

启动后访问：`http://localhost:7300`

### 4. Docker Compose 一键启动

```bash
docker compose up --build
```

---

## 测试与检查

```bash
# 后端单元测试与全链路冒烟测试
cd backend
pytest -v tests/

# 前端类型检查与构建
cd frontend
npm run build
```
