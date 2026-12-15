# 用 ClickHouse MCP 与 CopilotKit 构建 Agentic 应用

> 原文标题：Building an agentic app with ClickHouse MCP and CopilotKit
> 原文链接：https://clickhouse.com/blog/building-an-agentic-application-with-clickhouse-mcp-server-and-copilotkit
> 发布日期：2025-06-11
> 原文作者：Lionel Palacin

---

## 核心要点

- 用 **ClickHouse MCP Server + CopilotKit + Claude Sonnet 3.7** 三件套，做一个面向英国房产市场的「自建分析看板」：用户一句话，模型写 SQL 查 ClickHouse，再调用前端 action 渲染图表。
- 架构只有四条关键跳：prompt → CopilotKit runtime → LLM（生成 SQL）→ MCP Client → ClickHouse MCP Server → 数据回填上下文 → 调用 `generateChart`。
- 模型必须接 ClickHouse 的原因是**参数化记忆不等于数据**：房价数据虽然公开、可能进过预训练，但存在权重里的是模糊印象，问具体房价时模型可能编数字。
- MCP Server 用 `fastmcp` 以 **SSE** 传输跑在本地 8000 端口，通过 `uv` 装依赖；示例库用 ClickHouse [SQL Playground](https://sql.clickhouse.com) 的 `demo` 用户（只读）。
- 前端只写两个 hook：`useCopilotAction` 定义 `generateChart` 动作，`useCopilotReadable` 把 `charts` 状态共享给模型，剩下交给 `DynamicGrid` 循环渲染。
- 安全边界靠 ClickHouse 的 **RBAC + quota**：`demo` 用户只读、限定库，再叠加配额与 profile，防止模型用昂贵查询把服务打爆。

## 导读

Agentic 应用最容易讲成概念，这篇文章反过来给了一份能跑的最小实现：一个 Next.js 前端、一个本地 MCP Server、一个 LLM，把「用自然语言问数据」这件事拆成可逐段复现的步骤。真正值得读的不是脚手架命令，而是它划出的三条边界——为什么模型必须通过 MCP 拿数据而不能只靠权重、为什么要把「画图」定义成一个显式 action 而不是让模型输出 HTML、以及为什么权限控制必须落在数据库侧而不是 prompt 里。读完你能判断这套栈在什么场景下值得上、以及它默认的安全假设是什么。

---

找新房时，你正试着搞清某个街区的价格走势。想象一下：你不必翻看预先做好的图表、点开一个个筛选器和下拉框去找自己关心的信息，而只需要问：

**「给我看看曼彻斯特过去 10 年的价格演变。」**

然后它就回你一张图、一段解释，甚至可能还有几个追问。

![agentic-application-animation-2.gif](https://clickhouse.com/uploads/agentic_application_animation_2_6098bb8a92.gif)

这就是 Agentic 应用所承诺的东西。这类应用由大语言模型（LLM）驱动，能推理复杂任务、调用 API、从单条用户 prompt 出发构建完整工作流，从而带来智能、可交互的用户体验。

在这段视频里，可以看我们的客户座谈讨论 MCP 在实时分析应用中的潜力。

原文此处嵌入了一段 YouTube 视频：[MCP 在实时分析应用中的潜力](https://www.youtube.com/embed/-K64C-iKHwM?si=lcMZ_9joFDa7z2y_)。

这篇博客里，我们来动手建一个。我们会用 [ClickHouse MCP Server](https://github.com/ClickHouse/mcp-clickhouse) 和 [CopilotKit](https://www.copilotkit.ai/)，为英国房产市场打造一个「自己搭分析看板」的体验。这个示例用 React 与 Next.js 实现，但同样的思路可以用于任何现代应用框架。

## Agentic 应用的组成

先从拆解一个 agentic 应用的组件开始。

### 大语言模型

任何 agentic 应用的内核都是[大语言模型](https://en.wikipedia.org/wiki/Large_language_model)（LLM）。LLM 解析用户 prompt、理解上下文、生成响应，并决定要采取什么动作。

为了得到顺滑、响应及时的体验，使用一个能力强、性能快、上下文窗口足够大的模型至关重要。Agentic 应用经常要处理复杂的 prompt、与外部工具交互、使用第三方系统的数据。随着上下文里信息越来越多，模型必须高效处理并快速响应——这正是端用户能获得交互式、自然体验的前提。

在我们的示例里，用的是 [Anthropic](https://docs.anthropic.com/en/docs/about-claude/models/overview) 的 Claude Sonnet 3.7。写这篇博客时，它在 [TAU-bench](https://arxiv.org/abs/2406.12045) 的[航空](https://hal.cs.princeton.edu/taubench_airline)和[零售](https://hal.cs.princeton.edu/taubench_retail)用例上都是表现最好的模型之一；这个基准用于给 LLM 与人类用户交互、以及遵循领域特定规则的能力排名。

### ClickHouse MCP Server

我们的 agentic 应用要帮用户分析英国房产市场数据，并搭建他们自己的看板。虽然市场数据是[公开的](https://www.gov.uk/government/statistical-data-sets/price-paid-data-downloads)，模型也可能在预训练中见过，但那些信息存在模型的权重里，而不是精确的记录。这意味着即便模型见过部分数据，当我们问英国房产相关问题时，它仍有可能编出一些数字。很多情况下，模型需要访问实时或专有的数据源，才能给出准确、有用的洞察。

这正是 [Model Context Protocol](https://www.anthropic.com/news/model-context-protocol)（MCP）服务器存在的目的——一个开放标准，让开发者能在自己的数据源与 AI 驱动的工具之间建立安全、双向的连接。

[ClickHouse MCP server](https://github.com/ClickHouse/mcp-clickhouse) 让开发者能把 ClickHouse 集成进自己的 agentic 应用，从而让应用直接查询数据。

### CopilotKit

这套组合里第三个核心组件是 [CopilotKit](https://www.copilotkit.ai/)，一个旨在简化 agentic 应用开发的 UI 框架。

我在这个项目里选 CopilotKit，是因为它抽象掉了架构中好几个复杂方面：它内建聊天界面支持，能方便地连接不同 LLM，并管理模型可能决定执行的工具调用或 UI 动作。

接下来我们看看这几个组件如何协同工作。

## 整体架构

我们走一遍由用户请求触发的流程。这个例子说明各组件如何交互，把一段自然语言 prompt 变成一张完整渲染出来的图表。

![agentic-application-diagram-1.png](https://clickhouse.com/uploads/agentic_application_diagram_1_8a6a2d7d2a.png)

1. 用户发送如下 prompt：「给我看看曼彻斯特过去 10 年的价格演变。」
2. 这个 prompt 连同可用动作列表和状态变量一起被发送到 CopilotKit runtime。
3. CopilotKit 把 MCP 资源列表补充进 prompt，再转发给 LLM。LLM 分析 prompt 和可用资源，判断自己需要取数据，并生成一条打向 ClickHouse 的 SQL 查询。
4. CopilotKit runtime 用 MCP client 发出查询请求。
5. MCP Client 调用 ClickHouse MCP Server，传入 SQL 查询，取回曼彻斯特地区过去 10 年的价格数据。
6. 数据连同当前上下文一起返回给 LLM。模型识别出 `generateChart` 动作，并按期望的图表参数格式化数据、准备响应。

{{< figure src="/images/posts/clickhouse/blog-0134-building-an-agentic-application-with-clickhouse-mcp-server-and-copilotkit/01-flow.svg" caption="一次「给我看曼彻斯特 10 年房价」请求的完整链路：CopilotKit runtime 负责编排，LLM 只产出 SQL 与动作调用，真正的取数由 MCP Client 经 ClickHouse MCP Server 完成，图表则由前端预定义的 action 渲染。" >}}

这个流程展示了 agentic 应用各部分如何协作：模型解析用户 prompt，通过 MCP Server 从 ClickHouse 取数，再调用预定义动作更新 UI。

## 如何构建这个 Agentic 应用

高层原理讲完了，接下来一步步从零把它建起来。

本节只聚焦实现中的关键部分。完整可运行的示例见[这个 GitHub 仓库](https://github.com/ClickHouse/examples/tree/main/ai/mcp/copilotkit)。

### 初始化应用

我们从创建一个新的 React 应用开始，并用 CopilotKit 框架初始化它。为此我们用 [npx helper](https://docs.npmjs.com/cli/v8/commands/npx) 来引导项目。当被问到应用将如何与模型交互时，务必选择 MCP 选项。

```bash
npx create-next-app@latest
cd agentic-app
npx copilotkit@latest init
```

### 带上你自己的 LLM

默认情况下 CopilotKit 配置的是 OpenAI。如果愿意，我们可以换成别的模型，CopilotKit 支持的模型列表在[这里](https://docs.copilotkit.ai/direct-to-llm/guides/bring-your-own-llm)。

与 LLM 的连接发生在服务端；默认情况下 CopilotKit 暴露一个 API 路由，客户端与它集成来和 LLM 交互。

编辑 `./app/api/copilotkit/routes.ts` 来切换模型。

```javascript
import { AnthropicAdapter } from "@copilotkit/runtime";

// const serviceAdapter = new OpenAIAdapter()
const serviceAdapter = new AnthropicAdapter({model: "claude-3-7-sonnet-latest"});
```

别忘了以环境变量方式提供 API key（`ANTHROPIC_API_KEY`）。

### 部署 ClickHouse MCP Server

这个示例里我们在本地部署 ClickHouse MCP Server，不过也可以远程部署，让多个 MCP 客户端连过去。

> 不久后，ClickHouse Cloud 会提供一个远程 MCP server 作为默认接口。这意味着任何 MCP 客户端都能直接连到你的云实例，无需额外的本地配置。
>
> 想抢先体验？[到 clickhouse.ai 报名 AI 功能等待列表](http://clickhouse.ai)。

```bash
# Clone the ClickHouse MCP Server repository
git clone https://github.com/ClickHouse/mcp-clickhouse
# Install dependencies
python3 -m venv .venv && source .venv/bin/activate && uv sync && uv add fastmcp
# Configure connection to ClickHouse database
export CLICKHOUSE_HOST="sql-clickhouse.clickhouse.com"
export CLICKHOUSE_USER="demo"
export CLICKHOUSE_SECURE="true"
export CLICKHOUSE_PORT="8443"
# Run the MCP server and expose SSE transport protocol
fastmcp run mcp_clickhouse/mcp_server.py:mcp --transport sse
```

这个演示里我们用的是 ClickHouse [SQL Playground](https://sql.clickhouse.com)，它包含[英国市场数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)。

最后，我们用 [fastmcp](https://gofastmcp.com/deployment/running-server#the-fastmcp-cli) 命令启动 MCP server，并用 SSE 传输暴露它，默认端口 8000。

### 配置 MCP Client

CopilotKit 内建[支持](https://docs.copilotkit.ai/direct-to-llm/guides/model-context-protocol?cli=do-it-manually) MCP client，我们只需要配置好连接，让它能访问到。

编辑 `./app/copilotkit/page.tsx`，加上 ClickHouse MCP Server 的连接。

```javascript
 useEffect(() => {
    setMcpServers([
      { endpoint: "http://localhost:8000/sse" },
    ]);
 }, []);
```

### 创建 agent 动作

Agentic 应用的核心承诺，是它能沿着对话的引导，代替用户采取动作。

在我们的场景里，目标是让应用根据用户的描述生成自定义图表。这就是我们需要描述清楚、好让 LLM 能执行的动作。

为此我们使用 CopilotKit 的 hook [useCopilotAction](https://docs.copilotkit.ai/reference/hooks/useCopilotAction)。这个 hook 让开发者定义模型可以调用的自定义动作。在我们的示例里，动作就是「添加一份新的图表配置」。

我们还会利用另一个 hook：[useCopilotReadable](https://docs.copilotkit.ai/reference/hooks/useCopilotReadable)，它允许我们把应用里的某个状态变量共享给模型。这里我们就是把图表配置数组开放给模型。

要完成设置，编辑 `./app/copilotkit/page.tsx`，定义新动作并把 charts 状态变量开放给模型。

```javascript
// Chart configuration array
const [charts, setCharts] = useState<Chart[]>([]);

// Share the charts state variable with LLM
useCopilotReadable({
  description: "These are all the charts props",
  value: charts,
});

// Create a new action generateChart that will be used by the LLM to create the correct chart configuration and add it to the state variable.
useCopilotAction({
    name: "generateChart",
    description: "Generate a chart based on the provided data. Make sure to provide the data in the correct format and specify what field should be used a x-axis.",
    parameters: [
        {
            name: "data",
            type: "object[]",
            description: "Data to be used for the chart. The data should be an array of objects, where each object represents a data point.",
        },
        {
            name: "chartType",
            type: "string",
            description: "Type of chart to be generated. Lets use bar, line, area, or pie.",
        },
        {
            name: "title",
            type: "string",
            description: "Title of the chart. Cant be more than 30 characters.",
        },
        { name: "xAxis", type: "string", description: "x-axis label" }
    ],

    handler: async ({ data, chartType, title, xAxis }) => {
        const newChart = {
            data,
            chartType,
            title,
            xAxis
        };
        setCharts((charts) => [...charts, newChart] );
    },
    render: "Adding chart...",
});
```

然后我们需要加一个 `DynamicGrid` 组件，遍历图表配置数组并为每一项构建图表。

```javascript
function DynamicGrid({ charts }: { charts: Chart[] }) {
return (
      charts.map((chart, index) => (
      <div className="flex flex-col gap-4" key={index}>
              <p className="text-white whitespace-nowrap overflow-hidden text-overflow-ellipsis text-xl leading-[150%] font-bold font-inter">{chart.title}</p>
              <GenericChart {...chart} />
          </div>
      ))
  )
}
```

`GenericChart` 组件用的是 React 图表库 [echart](https://echarts.apache.org/examples/en/index.html)，但你也可以轻松换成自己偏好的库。`GenericChart` 组件的代码见[这里](https://github.com/ClickHouse/examples/blob/copilotkit/ai/mcp/copilotkit/components/GenericChart.tsx)。

### 最终结果

我们已经覆盖了实现的关键部分。剩下的主要就是加点样式让应用看起来更精致。完整源码见 [Github](https://github.com/ClickHouse/examples/tree/main/ai/mcp/copilotkit)。

## 在 Agentic 应用里用 ClickHouse 的好处

### 实时分析数据库

对这类 agentic 应用来说，使用像 ClickHouse 这样的实时分析数据库是必不可少的。

![benefit-db-ai-agents.png](https://clickhouse.com/uploads/benefit_db_ai_agents_c7a5f47245.png)

实时分析数据库具备一些特性，使它很适合 agentic 应用的工作负载。它们处理的是接近实时的数据，让系统能在最新信息到达时就纳入进来；这支撑了那些需要做出及时决策、或为及时决策提供依据的 agent。

这类数据库也是为复杂分析任务而生的，比如大规模数据集上的聚合、趋势分析和异常检测。与运维型数据库不同，它们针对的是提取洞察，而不只是存储或取回原始记录。

最后，它们支持高频率、高并发下的交互式查询。这保证了对话式交互和探索性数据工作中的稳定性能，从而带来更顺滑、更响应的用户体验。

### 细粒度权限与配额

构建 agentic 应用时的主要挑战之一，是控制 LLM 能以你的名义做什么。当模型通过 MCP server 拿到查询生产数据库的能力时，这一点尤其重要。

幸运的是，ClickHouse 提供了丰富的[权限](https://clickhouse.com/docs/operations/access-rights)和[配额](https://clickhouse.com/docs/operations/quotas)机制，可以很直接地控制 MCP server 到底能向模型暴露什么。

这个示例里我们用 SQL Playground 托管英国市场数据集，并配置 MCP Server 用 `demo` 用户认证到 Playground。这个用户的配置可以看[这里](https://github.com/ClickHouse/sql.clickhouse.com/blob/main/setup.sql)。

`demo` 用户有只读访问权限，且被限制在一组特定的数据库上。这让我们能限定 LLM 能触达的数据范围。在此之上，我们再施加配额设置、给这个用户指定一个受限的 profile，防止模型用过多或过贵的查询把服务器压垮。这套设置让我们既能控制模型能做什么的范围，也能控制它的成本。

## 结论

这篇博客里，我们探讨了如何用 ClickHouse MCP Server 与 CopilotKit 构建一个 agentic 应用。

借助 LLM 的能力，我们做出了一个让用户能在英国市场数据上搭建自己分析看板的应用。

使用像 ClickHouse 这样一个快速、可伸缩且安全的分析数据库，对这类应用的效率和效果至关重要。这条路径为构建 AI 驱动的工具打开了新的可能，能提供更深的洞察和更好的用户体验。

---

## 总结

- **「模型 + MCP + UI 动作」是这类应用的最小可行结构。** 模型的职责被拆成三件事：理解 prompt、生成 SQL、选择动作；取数交给 MCP，渲染交给前端预定义动作。把「渲染」也交给模型（比如让它输出 HTML）会让结果不可控，这是设计里最关键的一条分工。
- **接数据库不是为了「数据更新」，而是为了「不要编」。** 文章点得很直接：公开数据即使进过预训练，也只是以权重形式存在的模糊印象，问具体房价时仍可能编造。MCP 的价值是把「事实」从权重里拿出来。
- **`useCopilotAction` 的参数 schema 实际上就是模型的行为契约。** `data` / `chartType` / `title` / `xAxis` 四个参数加描述，决定了模型输出的形状；`render: "Adding chart..."` 则提供执行期间的 UI 反馈。写得含糊，模型就会给出结构不对的结果。
- **权限不能靠 prompt 兜底。** 示例里 `demo` 用户只读、限定库、叠加配额与受限 profile——这是数据库侧的硬约束。如果只靠系统提示词说「不要查询敏感表」，任何一次 prompt 注入都可能绕过。
- **这套方案有明确的适用形态。** 适合「探索式、可容忍几百毫秒到几秒」的交互分析场景；涉及写操作、需要严格审计或确定性输出的流程，不应把执行权交给模型。
- **模型选择看的是工具调用能力，不只看通用能力。** 文章选 Sonnet 3.7 的理由是它在 TAU-bench 的航空与零售用例上表现靠前——这两个用例考的正是与用户多轮交互、遵循领域规则的能力，和 agentic 场景直接对应。

> 💡 **译注**：这里要分清 MCP 与「给模型一个 SQL 工具」的区别，否则容易觉得多此一举。直接让模型对数据库执行 SQL，意味着凭据、schema 知识和允许的操作范围都散落在 prompt 与客户端代码里；MCP 把这些收进一个由服务端控制的标准接口——它暴露哪些资源、以什么粒度暴露，是由 server 侧决定的，客户端只看到一个能力清单。代价是多一跳进程间通信和一套协议实现，收益是权限边界从「靠约定」变成「靠部署形态」。
