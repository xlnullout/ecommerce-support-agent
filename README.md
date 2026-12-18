# 电商智能客服与工单协同 Agent

一个面向电商客服场景的 AI 应用工程项目，覆盖政策问答、订单查询、退款资格判断和
人工工单协同。项目基于 LangGraph、FastAPI、Qwen、Chroma 与 MySQL 构建，并重点
验证 RAG 效果、工具调用可靠性、写操作安全和容器化交付。

> 项目用于本地学习、测试和作品展示，未在真实生产环境上线，也不包含真实客户数据。

## 项目亮点

- 使用 LangGraph 和 Qwen Function Calling 编排政策检索、订单查询、退款判断、工单创建
  4 类工具，支持多轮对话、Checkpoint、Human-in-the-loop 确认与中断恢复。
- 构建覆盖 16 类电商政策的 BGE + Chroma 混合 RAG，融合词法检索和向量检索，并加入
  相关度拒答机制。
- 在 72 条分层评测用例上，hybrid Hit@1 为 93.75%、Hit@3 为 100%、MRR@3 为
  96.61%，8 条越界问题全部正确拒答，P95 检索延迟为 13.47 ms。
- 将 99,441 笔 Olist 匿名公开订单和 112,650 条订单明细迁移至 MySQL，使用外键、索引、
  批量写入与源文件 SHA-256 实现可重复、幂等的数据迁移。
- 对订单查询统一身份校验失败响应；工单写入同时使用 HITL 和幂等键，降低越权查询与
  重复写入风险。
- 使用 Docker Compose 编排 MySQL、一次性数据迁移、FastAPI、Streamlit 和只读数据库
  浏览器 5 个组件。

## 架构

```mermaid
flowchart LR
    U["用户 / Streamlit"] --> API["FastAPI · JWT 鉴权 / SSE"]
    API --> G["LangGraph · 用户会话隔离"]
    G -. 可选 .-> LLM["Qwen"]
    G --> MOCK["本机默认 Mock"]
    G --> RAG["政策 RAG"]
    G --> TOOLS["校验订单授权与尾号 · 工单需确认"]
    RAG --> BGE["BGE Embedding"]
    RAG --> CHROMA["Chroma"]
    TOOLS --> MYSQL["MySQL"]
    G --> CP["SQLite Checkpoint"]
```

## 评测结果

### RAG 检索

| 方法 | Hit@1 | Hit@3 | MRR@3 | 越界拒答率 | P95 延迟 |
| --- | ---: | ---: | ---: | ---: | ---: |
| lexical | 87.50% | 96.88% | 91.67% | 75.00% | 3.99 ms |
| dense | 87.50% | 100.00% | 93.49% | 100.00% | 13.09 ms |
| hybrid | **93.75%** | **100.00%** | **96.61%** | **100.00%** | 13.47 ms |

评测集包含 64 条相关问题和 8 条越界问题，详细结果见
[`data/evaluation/rag_report.json`](data/evaluation/rag_report.json)。这些指标来自项目构造的
固定评测集，只代表本项目实验结果，不能外推为线上业务准确率。

### Agent 业务验收

路由、退款规则、身份校验和工单幂等共 34 条确定性验收用例，当前为 34/34 通过。详细
结果见 [`data/evaluation/agent_report.json`](data/evaluation/agent_report.json)。

## Windows 本地版快速开始

此工作区使用 **Mock 客服 + MySQL 8.4.13 + BGE/Chroma 混合检索**。SQLite 保留会话检查点。无需 Docker 或 Qwen 密钥。以下步骤适用于已配置好的本机工作区，公共仓库原始版本不含这些本地改动。

1. 双击 [start_local.cmd](start_local.cmd)，等待 Demo started。访问 [就绪检查](http://127.0.0.1:8080/ready)，应显示 mysql 和 99441。
2. 打开 [客服网页](http://127.0.0.1:8501)。初始密码在项目上一级受限目录 `support-mysql/登录账号.txt`。请勿分享或投屏。
3. 用 `alice` 查询“订单 OL099422，手机号后四位 3623”，应返回“运输中”。退出并换用 `bob` 重试，应收到统一校验失败提示。用 bob 查询 OL099415、尾号 4882 应显示“已签收”。
4. 停止整个实例用 [stop_local.cmd](stop_local.cmd)。仅停止应用用 `scripts/stop_demo.cmd`。

|要了解的内容|入口|
|---|---|
|从网页体验到 API、SQL 实验|[从零学习](从零学习.md)|
|登录、授权、账号分配与会话隔离|[JWT 权限隔离](JWT权限隔离.md)|
|独立数据库、数据来源及连接方式|[MySQL 本地部署](MySQL本地部署.md)|
|工单确认与词法缓存的前后对照|[优化说明](优化说明.md)|
|项目介绍、技术追问与验证演示|[面试实战手册](面试实战手册.md)|

## 本地改动与验证

- **访问控制**　通过 `POST /auth/login` 获取有效期 30 分钟的 JWT。调用、流式输出、历史接口均按登录账号隔离。普通账号仅可操作明确分配的订单，管理员可浏览业务表。授权检查覆盖查询、退款和工单写入。旧匿名会话不会自动归属新账号。
- **写操作**　Mock 将“我不确认”识别为取消，“确认后收费吗？”保留待办。只有白名单中的整句肯定回复才进入写入流程。数据库唯一键负责重复请求去重。
- **数据与检索**　独立 MySQL 仅监听 `127.0.0.1:13306`。实测 99,441 个唯一 Olist 订单、112,650 条明细、0 条孤儿明细。ONNX Runtime 1.27.0 已恢复，16 个政策分块完成建库。
- **测量口径**　上表是仓库报告。本机同一套 72 题混合检索 Hit@1 为 93.75%，Hit@3 为 100%，MRR@3 为 96.61%，越界拒答 8/8，预热后 P95 为 9.37 ms。另一组 360 次纯词法调用中，缓存优化让中位耗时从 1.0089 ms 降到 0.2274 ms，返回结果摘要一致。两组均不含端到端模型响应时间。

在项目根目录运行以下命令。客服模块最近一次为 **39 项通过**。账号联测需要运行中的 API 和初始账号文件，会创建测试会话并取消待办。

~~~powershell
.\.venv\Scripts\python.exe -m pytest tests/customer_support -q
.\.venv\Scripts\python.exe scripts/check_auth_local.py
.\.venv\Scripts\python.exe scripts/benchmark_local.py
~~~

## 在新环境中使用

[上游安装说明](START_HERE.md)适用于原始示例。迁移本地版还需同步本地源码改动、单独配置账号、MySQL 和模型缓存，参见[从零学习第五课](从零学习.md)。保留现有 `.env` 的数据库字段，切换 Qwen 时只补充所需模型参数。本机未验证真实 Qwen 调用。

## Docker + MySQL（可选）

[上游 Compose 说明](docs/deployment/docker-mysql.md)介绍容器编排和[数据准备](docs/data/olist-dataset.md)。JWT 版后端启动时读取工作目录中的 `.env.accounts`。该文件已排除构建上下文，需以只读方式单独挂载。调用业务接口的旧验证脚本也需要携带令牌。本轮验证范围为 Windows 独立实例。

## 主要目录

```text
src/customer_support/    RAG、业务规则、订单与工单数据访问
src/agents/              LangGraph 客服 Agent 与工具路由
src/service/             FastAPI、SSE、鉴权与就绪检查
scripts/                 数据迁移、评测和部署验收脚本
tests/customer_support/  客服场景单元测试
data/evaluation/         固定评测集与结果
data/policies/           示例政策知识库
docs/                    数据、部署和问题排查记录
```

## 安全与边界

- `.env`、数据库、原始数据、模型缓存、Chroma 数据和本地日志均被 Git 忽略。
- Olist 数据为匿名公开数据；演示手机号后四位由匿名 ID 确定性生成，不是真实手机号。
- 业务接口要求 Bearer JWT。登录、健康与就绪探针可匿名访问。退出清除当前客户端会话，已复制的令牌在过期前仍有效。直接连接 MySQL 不受应用层 JWT 限制。
- 当前尚未完成独立标注集验证、并发压测、线上监控和灾难恢复演练。

## 上游项目与许可证

本项目基于 Joshua Carroll 的
[`JoshuaC215/agent-service-toolkit`](https://github.com/JoshuaC215/agent-service-toolkit)
进行业务化二次开发。原项目及本项目继续遵循仓库中的 MIT License，并保留原版权声明。
