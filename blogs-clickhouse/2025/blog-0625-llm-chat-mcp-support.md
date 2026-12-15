# 支持 MCP 的 LLM 聊天界面盘点

> 原文标题：LLM chat UIs that support MCP
> 原文链接：https://clickhouse.com/blog/llm-chat-mcp-support
> 发布日期：2025-08-07

---

## 核心要点

- 横向对比四款开源 ChatGPT 风格应用对 **MCP（Model Context Protocol）** 的支持度：**LibreChat**、**AnythingLLM**、**Open WebUI**、**Chainlit**。
- **LibreChat** 是首批完整实现 MCP Server 支持的平台之一，支持 stdio / SSE / Streamable HTTP 传输、多用户隔离和 YAML 配置，企业级特性最全，代价是配置最复杂。
- **AnythingLLM** 用一份 `anythingllm_mcp_servers.json` 就能挂 MCP Server，但 MCP 只在 **Agent 模式**下可用——消息需要以 `@agent` 前缀触发，且无法按会话粒度控制可用 Server。
- **Open WebUI** 有超过 **100,000** GitHub stars，但**没有原生 MCP 支持**，必须用 `mcpo`（MCP-to-OpenAPI proxy）把 MCP Server 转成 REST 端点，多一层进程。
- **Chainlit** 是 Python 框架而非成品应用，原生支持 SSE 与 stdio，通过 `@cl.on_mcp_connect` / `@cl.on_mcp_disconnect` 处理连接，灵活性最高，但需要写代码。
- 四者都能接 ClickHouse MCP Server；选型的分水岭是「要成品还是要可控性」以及「能否接受额外一个代理进程」。

## 导读

MCP 正在成为 LLM 应用接外部工具的通用插座，但「宣称支持 MCP」和「能顺手用起来」是两件事。这篇文章逐一手把手跑通四个开源聊天前端，把四条路径的配置成本、传输方式、以及各自的坑（比如 AnythingLLM 的 `@agent` 模式、Open WebUI 的 `mcpo` 中转）都摆出来。读完你能按团队的技术栈和运维能力直接选定一个，也知道每种方案在哪一步最容易卡住。

---

随着开源 LLM 聊天应用不断演进，对 **Model Context Protocol（MCP）** 这类新兴标准的支持正变得越来越重要——尤其是对那些在构建数据丰富、工具增强型 AI 体验的开发者。

本文将从 MCP 兼容性的角度，考察四款流行的开源 ChatGPT 风格应用：**LibreChat**、**AnythingLLM**、**Open WebUI** 和 **Chainlit**。

无论你是要接入外部工具、编排服务端推理，还是单纯好奇怎么让聊天应用更懂上下文，这份指南都会带你过一遍各平台的优缺点和配置步骤。

我们开始吧！

## LibreChat

LibreChat 是一款领先的、面向企业的开源 ChatGPT 替代品。它提供像素级还原的界面，可与原版比肩，同时加入了多项强化的能力：多模型供应商支持、对话分叉、以及高级搜索。

LibreChat 是首批完整实现 Model Context Protocol（MCP）Server 支持的平台之一，这让它站在通用 AI 工具集成的前沿。它支持 stdio / SSE / Streamable HTTP 传输、多用户隔离，以及通过 YAML 配置的灵活部署方式——这使它成为最具企业就绪度的 MCP 实现之一。

我们把 LibreChat 选为 [AgentHouse](https://clickhouse.com/blog/agenthouse-demo-clickhouse-llm-mcp) 的基础，那是我们的交互式演示环境。这个环境通过 MCP 集成，把 ClickHouse 极快的实时分析能力与大语言模型无缝连起来。它展示了 LibreChat 可扩展的架构与前沿的协议支持，使它成为简单聊天界面之外、复杂数据驱动 AI 应用的理想选择。

你可以用 npm、Docker，或配合 Helm Chart 的 Kubernetes 直接运行 LibreChat。我选了 Docker，因为这是它们在 Quick Start 里推荐的方式！

### 配置 LibreChat

要安装 LibreChat，首先需要克隆仓库：

```bash
git clone https://github.com/danny-avila/LibreChat.git
cd LibreChat
```

顶层目录有一个 Docker compose 文件，里面包含 LibreChat 自身的服务，以及 MongoDB、MeiliSearch、PGVector 和一个 LibreChat RAG 镜像的服务。

在动其他东西之前，先复制示例占位文件，并为你想用的大模型加上 API key。

```bash
cp .env.example .env
```

接下来，对示例 LibreChat YAML 文件做同样的事：

```bash
cp librechat.example.yaml librechat.yaml
```

然后你需要加一个 `docker-compose.override.yaml` 文件，把那个文件挂载到 `api` 服务上：

```yaml
services:
  api:
    volumes:
      - ./librechat.yaml:/app/librechat.yaml
    depends_on:
      mcp-fetch:
        condition: service_healthy
      mcp-time:
        condition: service_healthy
```

### 在 LibreChat 里配置 MCP Server

在 LibreChat 里配置 MCP Server 有两种方式。你可以用常规办法，在配置文件（这里是 `librechat.yaml`）里给出 command 和 args：

例如，要加上 [fetch MCP Server](https://github.com/modelcontextprotocol/servers/tree/main/src/fetch)：

```yaml
mcpServers:
  fetch:
    command: uvx
    args: ["mcp-server-fetch"]
```

LibreChat 容器启动时，这些 server 会随之启动，生命周期与容器一致。

另一种做法是把 MCP Server 跑在它自己的容器里。这样做的话，你必须确保它能通过非本地传输机制通信（也就是不能走 stdio）。大多数 MCP Server 只支持 stdio，但你可以用 `mcp-proxy` 让 MCP Server 通过 SSE 暴露。为此，可以在 `docker-compose.override.yml` 里加上：

```yaml
services:
  mcp-fetch:
    image: python:3.11-slim
    container_name: mcp-fetch
    ports:
      - 8002:8080
    extra_hosts:
      - "host.docker.internal:host-gateway"
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8080/sse')"]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 30s
    command: >
      sh -c "
        pip install uv mcp-proxy &&
        mcp-proxy --port=8080 --host=0.0.0.0 --pass-environment uvx mcp-server-fetch
      "
```

以这种方式启动 MCP Server 时，LibreChat 会尝试在它还没就绪时就去连。因此我们需要让 LibreChat 容器等到健康检查通过，办法是在 `docker-compose.override.yaml` 里加上：

```yaml
services:
  api:
    depends_on:
      mcp-fetch:
        condition: service_healthy
```

然后我们在 `librechat.yaml` 里加上这一条：

```yaml
mcpServers:
  fetch:
    type: sse
    url: http://host.docker.internal:8002/sse
```

做完这些，就可以启动整个栈了：

```bash
docker compose up
```

我们应该会在日志里看到下面这些行，表示 MCP Server 已成功加载：

```text
LibreChat         | 2025-07-25 15:40:25 info: [MCP][fetch] Available tools: fetch
LibreChat         | 2025-07-25 15:40:28 info: [MCP] Initialized 1/1 app-level server(s)
LibreChat         | 2025-07-25 15:40:28 info: [MCP][fetch] ✓ Initialized
LibreChat         | 2025-07-25 15:40:28 info: MCP servers initialized successfully
```

然后我们可以打开 [http://localhost:3080](http://localhost:3080) 试试 LibreChat。在聊天框下方，应该能看到一个标题为「MCP Servers」的下拉菜单，`fetch` 工具会列在里面：

![0_mcpapps.png](https://clickhouse.com/uploads/0_mcpapps_deeab35222.png)

我们可以为下一轮对话启用某个 MCP Server，办法是选中它。只有被选中的 MCP Server 才会被使用——如果一个 MCP Server 在列表里但没被选中，它也不会被调用。

选中 fetch 之后，我们就可以问一个需要抓取 HTML 页面的问题。比如，我们可以问 [Postgres/ClickHouse 建模技巧那篇博客](https://clickhouse.com/blog/postgres-to-clickhouse-data-modeling-tips-v2)的主要要点是什么：

![1_mcpapps.png](https://clickhouse.com/uploads/1_mcpapps_b44a49d3c4.png)

它会先多次调用 MCP Server 取回页面内容：

![2_mcpapps.png](https://clickhouse.com/uploads/2_mcpapps_a73b6d1e18.png)

然后组织出一个答案：

![3_mcpapps.png](https://clickhouse.com/uploads/3_mcpapps_a86703fee3.png)

LibreChat 的亮点在于企业级认证特性、完整的 MCP 实现和大量自定义选项。代价是配置复杂度更高，最适合有技术资源、且有多用户需求的组织。

➡️ [了解如何在 LibreChat 中使用 ClickHouse MCP Server](https://clickhouse.com/docs/use-cases/AI/MCP/librechat)

## AnythingLLM

AnythingLLM 是一款面向文档的开源 AI 应用，在 RAG（检索增强生成）工作流上表现突出。它提供桌面应用和 Web 部署两种选择，并全面支持多家 LLM 供应商。

它的「workspace」体系把文档组织进隔离的上下文中，而向量缓存、多格式文档处理（PDF、代码库、YouTube 频道）等特性使它适合知识密集型应用。

AnythingLLM 通过它的 AI Agents 框架提供了扎实的 MCP 支持。stdio、SSE 和 Streamable HTTP 传输都可以在一个友好的配置界面里管理。

### 配置 AnythingLLM

如上所述，AnythingLLM 有桌面应用，但我们会用 Docker 镜像，因为那样有意思得多！

我们需要建一个目录来存它的元数据：

```bash
export STORAGE_LOCATION=$PWD/anythingllm &&
mkdir -p $STORAGE_LOCATION &&
touch "$STORAGE_LOCATION/.env"
```

### 在 AnythingLLM 里配置 MCP Server

接下来，我们创建一个 `plugins` 目录：

```bash
mkdir -p "$STORAGE_LOCATION/plugins"
```

再创建一个名为 `anythingllm_mcp_servers.json` 的文件。这次我们用 [`time`](https://playbooks.com/mcp/time) MCP Server，它可以查询任意地点的当前时间：

```json
{
  "mcpServers": {
    "time": {
      "command": "uvx",
      "args": ["mcp-server-time"]
    }
  }
}
```

现在我们就可以启动 AnythingLLM 容器了：

```bash
docker run -p 3001:3001
--cap-add SYS_ADMIN
-v ${STORAGE_LOCATION}:/app/server/storage
-v ${STORAGE_LOCATION}/.env:/app/server/.env
-e STORAGE_DIR="/app/server/storage"
mintplexlabs/anythingllm
```

启动之后，我们可以打开 http://localhost:3001/。

要在 AnythingLLM 里启动 MCP Server，需要进入设置菜单，然后选择 `Agent Skills`：

![4_mcpapps.png](https://clickhouse.com/uploads/4_mcpapps_f6ac99a6ae.png)

等 MCP Server 启动后，我们就可以进入 workspace。你也可以在这个页面控制哪些 MCP Server 在运行：

![5_mcpapps.png](https://clickhouse.com/uploads/5_mcpapps_a8b830413a.png)

MCP Server 只在 Agent 模式下可用，进入方式是给消息加上 `@agent` 前缀。你可以在应用级别选择启用哪些 MCP Server，但没办法在会话级别控制可用的那些。

我们让它帮忙安排一个跨时区的会议：

![6_mcpapps.png](https://clickhouse.com/uploads/6_mcpapps_ac0623690b.png)

它会算出每个地点的当前时间：

![7_mcpapps.png](https://clickhouse.com/uploads/7_mcpapps_769404a099.png)

然后给出一个建议的会议时间：

![8_mcpapps.png](https://clickhouse.com/uploads/8_mcpapps_8cf4b7fc2a.png)

AnythingLLM 用直白的 JSON 配置和内置管理界面，提供了更简单的 MCP 配置流程。不过我自己并没有第一时间意识到 MCP 功能需要 `@agent` 模式！

➡️ [了解如何在 AnythingLLM 中使用 ClickHouse MCP Server](https://clickhouse.com/docs/use-cases/AI/MCP/anythingllm)

## Open WebUI

Open WebUI 是最流行的开源 ChatGPT 替代品，GitHub star 超过 100,000。凭借与 Ollama 的深度集成和对 OpenAI 兼容 API 的广泛支持，它在本地模型部署上表现出色，并具备多模型对话、内置 RAG、语音/视频通话，以及一套用于自定义的完整 pipelines 框架。

然而，Open WebUI **没有**原生 MCP 支持。它需要借助其 [`mcpo`](https://github.com/open-webui/mcpo)（MCP-to-OpenAPI proxy）把 MCP Server 转成平台可消费的 REST API 端点。

`mcpo` 这条路把 MCP 基于 stdio 的通信转换成 HTTP REST 端点，使 MCP 工具能通过 Open WebUI 已有的工具集成体系访问。相比原生 MCP 实现，这多了一层，但它能把任意 MCP Server 转成标准化的 OpenAPI 服务，从而不只用于 Open WebUI，也能用在其他平台上。

### 配置 Open WebUI

要启动 Open WebUI，可以运行下面的命令：

```bash
uv run --with open-webui open-webui serve
```

然后我们可以打开 [http://localhost:8080/](http://localhost:8080/)。

Open WebUI 默认使用 Ollama 模型，但我们也可以加上 OpenAI 兼容端点。这些在设置菜单里配置，然后需要点开 **Connections** 标签页：

![9_mcpapps.png](https://clickhouse.com/uploads/9_mcpapps_b14ce9bc0f.png)

接着加上 OpenAI 端点和我们的 OpenAI API key：

![10_mcpapps.png](https://clickhouse.com/uploads/10_mcpapps_6ca0c66849.png)

### 在 Open WebUI 里配置 MCP Server

如上所述，我们必须把 MCP Server 转成 Open API 端点。这个例子里我们用 [ferdousbhai/investor-agent](https://github.com/ferdousbhai/investor-agent) MCP Server：

```bash
uvx mcpo --port 8000 --
uv run --with investor-agent --python 3.13 investor-agent
```

然后回到 Open WebUI，再进设置菜单，这次点开 `Tools`。我们可以点 `+` 按钮，把 localhost:8000 作为 URL 加进去：

![11_mcpapps.png](https://clickhouse.com/uploads/11_mcpapps_29fac60b73.png)

做完这一步，聊天栏上的工具图标旁会显示一个 **1**：

![20_mcpapps.png](https://clickhouse.com/uploads/20_mcpapps_949e1b9933.png)

点开扳手图标，就能看到可用工具的列表：

![12_mcpapps.png](https://clickhouse.com/uploads/12_mcpapps_e67d431fb9.png)

现在，我们让它比较 Tesla 和 Apple 的估值：

![13_mcpapps.png](https://clickhouse.com/uploads/13_mcpapps_1dac7fd27e.png)

这次我们先看到查询的答案，以及一些推荐的后续问题——这是个很棒的功能。工具调用作为引用列在下面。

点开工具调用，可以看到发出的查询和返回的响应：

![14_mcpapps.png](https://clickhouse.com/uploads/14_mcpapps_f02048b794.png)

Open WebUI 提供了最顺手的初始配置体验和最精致的界面，但它的 MCP 实现需要额外跑一个代理服务（mcpo）作为中间环节。相比原生 MCP 支持，这增加了复杂度，不过代理这条路确实让 MCP 工具能通过熟悉的 REST 端点被访问。

这个平台专注 OpenAI 兼容 API，意味着有些 LLM 集成不如 Ollama 原生方案那么顺滑。但随着业界向 OpenAI 的 API 格式收敛，这个限制正变得越来越不重要。像自动推荐后续问题这样的功能，则展示了平台在用户体验细节上的用心。

➡️ [了解如何在 Open WebUI 中使用 ClickHouse MCP Server](https://clickhouse.com/docs/use-cases/AI/MCP/open-webui)

## Chainlit

Chainlit 是一款面向开发者的开源 Python 框架，用来以最少的代码构建对话式 AI 应用和 LLM 驱动的聊天界面。与 AnythingLLM、Open WebUI、LibreChat 这类开箱即用的应用不同，Chainlit 需要写 Python 才能做出自定义聊天应用。

它适合那些需要对 AI 应用逻辑和用户体验有完全控制权的开发者。Chainlit 处理实时流式输出、会话管理和 WebSocket 通信这些复杂细节，让开发者专注于 AI 逻辑而不是 UI 实现。

Chainlit 通过 SSE 和 stdio 传输原生支持 MCP。它内置了用于 Server 管理的 UI 控件和专用 handler（`@cl.on_mcp_connect` 与 `@cl.on_mcp_disconnect`），实现无缝的工具集成。

### 配置 Chainlit

这个需要多一点配置，你得克隆 ClickHouse/examples 仓库：

```bash
git clone https://github.com/ClickHouse/examples.git
cd examples/ai/mcp/chainlit
```

你可以运行下面这条命令，跑一个不带 MCP Server 支持的基础 Chainlit 应用：

```bash
uv run --with anthropic --with chainlit chainlit run chat_basic.py -w -h
```

### 在 Chainlit 里配置 MCP Server

取决于你跑的是哪个 MCP Server，你可能需要更新 `.chainlit/config.toml` 文件，允许使用 `uv` 命令：

```toml
[features.mcp.stdio]
    enabled = true
    # Only the executables in the allow list can be used for MCP stdio server.
    # Only need the base name of the executable, e.g. "npx", not "/usr/bin/npx".
    # Please don't comment this line for now, we need it to parse the executable name.
    allowed_executables = [ "npx", "uvx", "uv" ]
```

[还有一些胶水代码用于让 MCP Server 在 Chainlit 里工作](https://github.com/ClickHouse/examples/blob/main/ai/mcp/chainlit/chat_mcp.py#L20)，所以我们需要改用下面这条命令来启动 Chainlit：

```bash
uv run --with anthropic --with chainlit chainlit run chat_mcp.py -w -h
```

然后我们可以打开 localhost:8000。Chainlit 里的 MCP Server 通过 UI 配置，点插头图标即可。

![15_mcpapps.png](https://clickhouse.com/uploads/15_mcpapps_dd2592e6ca.png)

接着输入我们 MCP Server 的命令，并在这个命令里带上所需的环境变量。Chainlit 会把 MCP server 的详情存在浏览器的 local storage 里。

例如，要安装 [/erithwik/mcp-hn](https://github.com/erithwik/mcp-hn)，我们在 `Command` 字段里输入 `uvx mcp-hn`。然后再就 Hacker News 提个问题：

![16_mcpapps.png](https://clickhouse.com/uploads/16_mcpapps_46b92de9ee.png)

Chainlit 已经识别出它需要调用 `get_stories`，接下来就照做：

![17_mcpapps.png](https://clickhouse.com/uploads/17_mcpapps_2ad0604f4e.png)

我们能看到工具调用的输出：

![18_mcpaps.png](https://clickhouse.com/uploads/18_mcpaps_b5a94b14d7.png)

最后是回答：

![19_mcpapps.png](https://clickhouse.com/uploads/19_mcpapps_ffa0c8e6b4.png)

Chainlit 代码优先的路子为构建自定义 AI 应用的开发者提供了最大灵活性。与其他平台不同，它需要 Python 编程知识和自定义代码来处理 MCP 集成。

这个框架只支持单一会话，而不支持持久化的聊天历史。不过它直接从 UI 启动 MCP server 的能力特别方便，而基于 local storage 的做法也简化了部署，不需要外部数据库或复杂配置。

➡️ [了解如何在 Chainlit 中使用 ClickHouse MCP Server](https://clickhouse.com/docs/use-cases/AI/MCP/open-webui)

{{< figure src="/images/posts/clickhouse/blog-0625-llm-chat-mcp-support/01-compare.svg" caption="两条接入 MCP 的路径：LibreChat、AnythingLLM、Chainlit 直接挂载 MCP Server，Open WebUI 则必须经 mcpo 把 MCP 转成 OpenAPI 端点。" >}}

## ClickHouse MCP Server

在评估支持 MCP 的聊天界面时，ClickHouse 提供了一个连接外部数据系统的实用范例。很多聊天界面在通用任务上表现良好，但 ClickHouse 的 MCP server 展示了这些工具如何与真实数据库和分析工作流集成。

如果你在比较支持 MCP 的聊天应用，ClickHouse 集成提供了一种直截了当的方式来测试每个界面对数据查询的处理能力、在多个问题间维持上下文的能力，以及呈现查询结果的能力。

它是一个有用的基准，因为它代表了一种常见的真实场景：把你的聊天界面接到既有数据基础设施上。无论你处理的是事件日志、用户分析还是业务指标，ClickHouse MCP server 都展示了让聊天 UI 连到实时数据源、而不只是依赖训练数据的实际价值。

ClickHouse MCP Server 能与本文讨论的所有聊天应用集成，详细的逐步教程都放在我们的 [MCP 指南文档](https://clickhouse.com/docs/use-cases/AI/MCP)里。

> 💡 **译注**：这里最值得注意的差异不是「支不支持 MCP」，而是**中间层放在哪**。LibreChat、AnythingLLM、Chainlit 都是把 MCP Server 当成自己直接管理的子进程（stdio）或远端端点（SSE/Streamable HTTP），工具列表由协议原生下发给模型；Open WebUI 则在中间插了一个 `mcpo`，把 MCP 的 stdio 通信翻译成 OpenAPI REST 端点。多出的这一层换来的是「任何平台都能复用同一个转换后的服务」，代价是多一个进程要运维、且工具调用要经过两次协议翻译。理解了这一点，选型就变成了一个纯粹的位置问题：你愿意把复杂度放在应用内部还是外部。

## 结论

本文覆盖的每个平台在易用性、灵活性和 MCP 支持上各有取舍。

LibreChat 凭借企业级特性和完整的原生 MCP 集成脱颖而出，是复杂多用户环境的极佳选择。AnythingLLM 提供了更引导式的配置流程，并且在基于文档的 RAG 场景中表现出色。Open WebUI 用原生支持换取 `mcpo` 带来的 OpenAPI 适配性，而 Chainlit 为构建自定义、代码优先的体验提供了最大的开发者控制权。

如果你在使用 ClickHouse 或要接入实时数据工作流，这些应用中的任何一个都可以充当 ClickHouse MCP Server 的前端——只是要为你的项目规模和复杂度挑对工具。

无论你是在本地部署还是在生产环境编排微服务，不断壮大的 MCP 生态都让把外部工具拉进对话回路变得前所未有的容易。

## 总结

- **原生支持 vs 代理转换**：LibreChat、AnythingLLM、Chainlit 走原生 MCP，链路短、工具由协议直接下发；Open WebUI 必须经 `mcpo` 转成 OpenAPI，多一层进程，但转换后的服务可跨平台复用。
- **企业场景优先 LibreChat**：stdio / SSE / Streamable HTTP 全支持、多用户隔离、YAML 化配置，代价是部署链路最长（MongoDB、MeiliSearch、PGVector、RAG 镜像一套齐上）。
- **文档型场景优先 AnythingLLM**：`anythingllm_mcp_servers.json` 一份 JSON 即可，但别忘了 MCP 只在 `@agent` 模式下生效，而且无法按会话粒度控制可用 Server。
- **要完全控制选 Chainlit**：以 Python 代码换取最大灵活性，`@cl.on_mcp_connect` / `@cl.on_mcp_disconnect` 让连接生命周期可控；代价是没有持久化聊天历史，只支持单会话。
- **容易踩的坑**：LibreChat 把 MCP Server 放进独立容器时必须改用非 stdio 传输（配合 `mcp-proxy`），并加上 `depends_on` 健康检查，否则容器会在 Server 就绪前就去连；Chainlit 则需要在 `.chainlit/config.toml` 的 `allowed_executables` 里放行 `uv`/`uvx`。
