# 如何用 Grafana Cloud 监控 Amazon Bedrock AgentCore 上的 AI agent 应用

> 原文标题：How to monitor AI agent applications on Amazon Bedrock AgentCore with Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-monitor-ai-agent-applications-on-amazon-bedrock-agentcore-with-grafana-cloud/
> 发布日期：2025-11-26

---


## 核心要点

- 2. 使用 OpenLit 以 OpenTelemetry 对 agent 埋点，实现自动的零代码可观测性
- Amazon Bedrock 集成： 原生访问 Llama 3、Claude 等基础模型
- Bedrock 模型访问（具体是 meta.llama3-8b-instruct-v1:0）
- Agent 定义： 单个具备研究助理角色的 agent，使用 Llama 3
- 1. 在 AWS Bedrock AgentCore 上部署 AI agent，获得托管、可扩展的生产运行环境

## 导读

如今的 AI agent 越来越精细，已经进入生产环境，成为工程工作流中不可分割的一部分。但这些 agent 对工程师来说也可能是黑盒，这让可观测性变得比以往任何时候都关键。（全文分 2 个小节展开。）

---

如果没有恰当的监控，当你想调试 agent 失败、理解性能瓶颈、追踪成本时，往往会觉得自己在盲飞。我们希望把控制权交还用户，因此在本次教程中，你将学会如何在 Amazon Bedrock AgentCore 上部署一个 AI agent，并由 OpenTelemetry 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 提供完整的可观测性。

更具体地说，你将学到如何：

1. 在 AWS Bedrock AgentCore 上部署 AI agent，获得托管、可扩展的生产运行环境

2. 使用 [OpenLit](https://github.com/openlit/openlit) 以 OpenTelemetry 对 agent 埋点，实现自动的零代码可观测性

3. 在 Grafana Cloud 中用 AI Observability 仪表盘监控 agent 性能

4. 用分布式 tracing 调试生产问题

5. 通过追踪 token 用量与模型性能来优化成本

> **Note：** 本文聚焦 AI 应用层的可观测性。本指南的第二部分将聚焦[基础设施层的 AI 可观测性](https://grafana.com/blog/2025/11/26/how-to-monitor-ai-agent-applications-on-amazon-bedrock-agentcore-with-grafana-cloud/?pg=how-to-monitor-ai-agent-applications-on-amazon-bedrock-agentcore-with-grafana-cloud&plcmt=in-text)。

# 什么是 Amazon Bedrock AgentCore？

[Amazon Bedrock AgentCore](https://aws.amazon.com/bedrock/agentcore/) 是一项托管服务，简化了在生产中部署与运行 AI agent 的过程。可以把它看作 AI agent 的 serverless 运行时。你提供 agent 代码，AWS 负责基础设施、扩缩容与执行环境。

主要收益包括：

- **托管基础设施：** 无需自行准备服务器或管理 Kubernetes 集群
- **Amazon Bedrock 集成：** 原生访问 Llama 3、Claude 等基础模型
- **基于容器的部署：** 用 Docker 把 agent 与所有依赖一起打包
- **企业就绪：** 内建安全、IAM 集成与合规特性

AgentCore 对 CrewAI、LangGraph、Strands 这类需要协调多个 agent 或复杂工作流的编排框架尤其强大。

## 为什么 AI agent 要用 OpenTelemetry？

AI agent 出了名地难调。一次用户提问可能触发：

- 多次 LLM API 调用
- 工具调用与外部 API 请求
- 多步推理链
- 重试逻辑与错误处理

一旦出问题（更糟的是，性能悄悄退化），你需要对每一步都有可见性。为此，我们推荐使用 OpenTelemetry（[OTel](https://opentelemetry.io/)）——行业标准的可观测性框架，为分布式应用与基础设施提供统一的埋点方式。

针对 AI agent，OpenTelemetry 能帮你回答这些关键问题：

- 哪些 LLM 调用最慢？
- 每个请求消耗多少 token？
- agent 工作流中错误发生在哪里？
- 用户请求的端到端延迟是多少？

虽然 OpenTelemetry 很强大，但手工给每个 LLM 调用和 agent 步骤埋点既繁琐又容易出错。这正是 [OpenLit](https://github.com/openlit/openlit) 的用武之地。

OpenLit 为 AI 框架提供自动埋点：

- 无需改代码；用 `openlit-instrument` 包裹你的 Python 命令即可
- 自动捕获 LLM 调用（OpenAI、Anthropic、Bedrock 等）
- 支持 agent 框架（CrewAI、LangChain、LlamaIndex）
- 把 OpenTelemetry 兼容数据导出到任何 OTLP 后端

下图示意本教程的部署与遥测链路：

```
   ┌───────────────────────────┐
   │  AWS Bedrock AgentCore    │
   │  ┌─────────────────────┐  │
   │  │ CrewAI agent        │  │
   │  │ + openlit-instrument│  │
   │  └──────────┬──────────┘  │
   └─────────────┼─────────────┘
                 │ OTLP (traces/metrics/logs)
                 ▼
        ┌────────────────────┐
        │ Grafana Cloud OTLP │
        │ gateway            │
        └─────────┬──────────┘
                  ▼
        ┌────────────────────┐
        │ AI Observability   │  Tempo / Mimir / Loki
        │ 预置仪表盘          │
        └────────────────────┘
```

agent 在 AgentCore 的托管容器里运行，OpenLit 在进程内自动生成 OTel 数据，经 OTLP 直送 Grafana Cloud。

## 教程：部署并监控一个 CrewAI agent

为了说明这套机制如何工作，我们来构建一个完整示例：一个由 CrewAI 和 Meta 的 Llama 3 驱动的研究助理 agent，部署在 AWS Bedrock AgentCore 上，并在 Grafana Cloud 中具备完整可观测性。

### 前置条件

开始前，请确保你有：

1. 已安装 Python 3.12+

2. 已配置凭证的 AWS CLI：

```bash
aws configure
```

你需要以下权限：

   - Bedrock AgentCore

   - Amazon ECR（Elastic Container Registry）

   - Bedrock 模型访问（具体是 `meta.llama3-8b-instruct-v1:0`）

4. Grafana Cloud 账号（如果还没有，可以现在就[注册永久免费额度](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)。）

5. 已安装 AgentCore CLI：

```bash
python -m venv .venv && source .venv/bin/activate

pip install bedrock-agentcore-starter-toolkit
```

### 第 1 步：创建 CrewAI Agent

我们用 CrewAI 创建一个示例 AI Agent：

```python
import os
from bedrock_agentcore import BedrockAgentCoreApp
from crewai import Agent, Task, Crew, Process

# Initialize AgentCore runtime
app = BedrockAgentCoreApp()

# Define a simple research assistant agent
researcher = Agent(
    role="Research Assistant",
    goal="Provide helpful, accurate answers, with concise summaries.",
    backstory=("You are a knowledgeable research assistant who answers clearly "
               "and cites facts when relevant."),
    # Use Llama 3 8B via AWS Bedrock
    llm="bedrock/meta.llama3-8b-instruct-v1:0",
    verbose=False,
    max_iter=2
)

@app.entrypoint
def invoke(payload: dict):
    """AgentCore entrypoint. Expects {'prompt': '<user text>'}"""

    user_message = payload.get("prompt", "Hello!")
    task = Task(
        description=user_message,
        agent=researcher,
        expected_output="A helpful, well-structured response."
    )

    crew = Crew(
        agents=[researcher],
        tasks=[task],
        process=Process.sequential,
        verbose=False,
    )

    result = crew.kickoff()
    return {"result": result.raw}

if __name__ == "__main__":
    app.run()
```

**关键组成部分：**

- **BedrockAgentCoreApp：** 把 CrewAI 与 Amazon Bedrock AgentCore 运行时集成起来
- **Agent 定义：** 单个具备研究助理角色的 agent，使用 Llama 3
- **`@app.entrypoint`：** 把函数标记为 agent 入口点的装饰器
- **Crew 编排：** CrewAI 管理任务执行与 agent 协调

该 agent 接受形如 `{"prompt": "your question"}` 的 JSON 输入，并返回 JSON 响应。

### 第 2 步：配置依赖

创建一个 requirements.txt，包含：

```
crewai>=1.0.0
openlit>=1.35
litellm
bedrock-agentcore
```

### 第 3 步：配置 AgentCore 部署

运行 AgentCore 配置命令：

```bash
agentcore configure \
  --deployment-type container \
  --entrypoint crewai_agent.py \
  --name crewai_agent \
  --non-interactive
```

这会生成一个 `.bedrock_agentcore/crewai_agent/` 目录，其中包含：

- `Dockerfile`：容器构建配置

- `agent_config.json`：AgentCore 的元数据

### 第 4 步：添加 OpenTelemetry 配置

接下来是可观测性的魔法时刻。编辑生成的 `.bedrock_agentcore/crewai_agent/Dockerfile`，加入这些环境变量：

```dockerfile
# Disable AWS ADOT observability to use OpenLIT exclusively
ENV DISABLE_ADOT_OBSERVABILITY="true"

# OpenTelemetry configuration for Grafana Cloud
ENV OTEL_SERVICE_NAME="my_service"
ENV OTEL_DEPLOYMENT_ENVIRONMENT="my_environment"
ENV OTEL_EXPORTER_OTLP_ENDPOINT="your_grafana_cloud_otlp_endpoint"
ENV OTEL_EXPORTER_OTLP_HEADERS="Authorization=Basic%20<your-base64-encoded-credentials>"
```

**重要：** 请把 OTLP endpoint 与 headers 替换为你自己的 Grafana Cloud 凭证：

1. 登录 Grafana Cloud 门户并选择你的 Grafana Cloud stack。
2. 在 OpenTelemetry 区域点击 **Configure**。
3. 在 Password / API Token 区域点击 **Generate** 创建新的 API token
4. 给 API token 起个名字
5. 点击 **Create token**
6. 点击 **Close without copying the token**
7. 复制并替换 Dockerfile 环境变量中 `OTEL_EXPORTER_OTLP_ENDPOINT` 与 `OTEL_EXPORTER_OTLP_HEADERS` 的值

更多信息请参考我们关于为 Grafana Cloud [手动配置 OpenTelemetry 的指南](https://grafana.com/docs/grafana-cloud/send-data/otlp/send-data-otlp/?pg=how-to-monitor-ai-agent-applications-on-amazon-bedrock-agentcore-with-grafana-cloud&plcmt=in-text#manual-opentelemetry-setup-for-advanced-users)。

接下来，确保 Dockerfile 中的 CMD 行使用 OpenLit 的埋点包装器：

```dockerfile
# Use OpenLit to automatically instrument the agent
CMD ["openlit-instrument", "python", "-m", "crewai_agent"]
```

**这里发生了什么？**

- openlit-instrument 包裹你的 Python 命令
- 运行时，OpenLit 自动监控 CrewAI agent 的操作
- 每一次 LLM 请求和 agent 任务都被 trace 并经由 OTLP 导出到 Grafana

### 第 5 步：构建并部署

构建 Docker 镜像并部署到 AgentCore：

```bash
agentcore launch --local-build
```

该命令会：

1. 在本地构建包含所有依赖的 Docker 镜像

2. 把镜像推送到 Amazon ECR

3. 把 agent 部署到 Bedrock AgentCore

4. 设置 IAM 执行角色

5. 配置运行时环境

部署过程需要两到五分钟。你会看到类似输出：

```
✓ Pushing to ECR...
✓ Deploying to AgentCore...
✓ Agent deployed successfully!
Agent ID: agt_abc123xyz
```

### 第 6 步：调用 agent

测试你部署好的 agent：

```bash
# Simple test
agentcore invoke '{"prompt": "hi"}'

# Research query
agentcore invoke '{"prompt": "Explain AI Observability"}'

# Complex request
agentcore invoke '{"prompt": "Compare supervised and unsupervised learning with examples"}'
```

响应：

```json
{
  "result": "Quantum computing is a revolutionary approach to computation that..."
}
```

响应：

```json
{
  "result": "Quantum computing is a revolutionary approach to computation that..."
}
```

### 第 7 步：探索 Grafana Cloud AI Observability

一旦遥测数据从 AgentCore 上的 CrewAI Agent 流入 Grafana Cloud，你就可以使用 **Grafana Cloud AI Observability** 中的预置仪表盘。

导航到 **Connections** → 搜索 **AI Observability** 并点击 → 进入 **GenAI Observability**，向下滚动，然后安装仪表盘。

以下是仪表盘中可以看到的内容：

- **端到端延迟：** 从请求到响应的总耗时
- **LLM 调用详情：** 哪个模型、多少 token、延迟、成本

> 💡 **译注**：`DISABLE_ADOT_OBSERVABILITY="true"` 是为了避免 AgentCore 默认注入的 AWS ADOT（AWS Distro for OpenTelemetry）与 OpenLit 同时埋点，导致同一份 span 被重复上报、token 统计翻倍。两者只能留一个。

---

## 总结

**关键结论**

- 2. 使用 OpenLit 以 OpenTelemetry 对 agent 埋点，实现自动的零代码可观测性
- Amazon Bedrock 集成： 原生访问 Llama 3、Claude 等基础模型
- Bedrock 模型访问（具体是 meta.llama3-8b-instruct-v1:0）

**行文脉络**

- 为什么 AI agent 要用 OpenTelemetry？
- 教程：部署并监控一个 CrewAI agent

*（本段由正文结构与核心要点自动整理。）*
