# 正式发布 clickhousectl：ClickHouse 本地与云端的官方 CLI（beta）

> 原文标题：Introducing clickhousectl: the CLI for ClickHouse local and cloud (beta)
> 原文链接：https://clickhouse.com/blog/introducing-clickhousectl-official-cli-for-clickhouse-local-and-cloud
> 发布日期：2026-04-09
> 原文作者：Al Brown

---

## 核心要点

- `clickhousectl` 是 ClickHouse 官方 CLI，同时管理本地安装、本地 server 实例与 ClickHouse Cloud，设计目标是人（尤其是 agent）都能用。
- 安装一条命令：`curl https://clickhouse.com/cli | sh`；目前处于 **beta**，功能与行为可能变化。
- 本地侧是一个版本管理器，思路借鉴 `uv` 与 `pnpm`：二进制集中存放在 `~/.clickhouse/versions/`，跨项目复用、不重复占空间。
- 每个本地 server 有独立且持久化的数据目录，可并行跑多个；默认端口被占用时会自动探测空闲端口。
- 云端命令覆盖组织、service、备份、API key、团队成员、邀请与活动日志，且**每个命令都支持 `--json`**，方便 agent 和脚本解析。
- 权限模型分两级：OAuth 走设备流且**只读**，API key 可读写但被限制在创建它的 organization 内。

## 导读

这篇文章解释 ClickHouse 为什么要专门做一条官方 CLI，而不是继续让 agent 直接拼 `curl` 和 `clickhouse-client`。答案是 agentic 开发改变的不只是「谁来写代码」，而是「谁来操作基础设施」——agent 需要一个可预测、可解析、不依赖交互式 UI 的接口，既能 `local install` 一个版本跑原型，也能 `cloud service create` 把服务开出来。文中给了完整的命令示例、项目脚手架结构、破坏性操作的风险提示，以及一套从 OAuth 只读到 API key 读写的权限分级思路，值得在把 agent 接到生产资源之前仔细读一遍。

---

`clickhousectl` 是 ClickHouse 的官方 CLI。它管理本地安装、运行本地 server，并操作 ClickHouse Cloud。它的设计既面向人类，也面向 AI agent。从今天起它进入 beta。

```shell
curl https://clickhouse.com/cli | sh
```

> **Beta：** clickhousectl 目前处于 beta。功能与行为可能变化。

## 为什么需要一条 CLI，为什么是现在

Agentic 开发是几十年来软件构建方式最大的一次转变，它正在从根本上改变 ClickHouse 这类平台被使用的方式。高质量、强大的基础设施比以往更重要，但它必须适应一种新的工作方式：agent 代表用户去交互。

Agentic Experience 现在已经是 Developer Experience 不可分割的一部分。

ClickHouse 是开源的，是单个二进制，在笔记本上跑得很好。本地开发体验一直是 ClickHouse 众多优势之一。但那套体验是为人类设计的。在帮助 LLM 用 ClickHouse 开发这件事上，我们还能做更多。

无论 agent 是在构建本地原型，还是往 ClickHouse Cloud 上部署生产，`clickhousectl` 都为它提供了一个精简、可预测的接口，以支撑 agentic 开发。

## 本地开发

### 版本管理

`clickhousectl` 可以当作 ClickHouse 的版本管理器使用，灵感来自 `uv` 和 `pnpm` 这类工具。这条 CLI 帮你发现并下载可用的 ClickHouse 版本。安装好的二进制存放在全局仓库 `~/.clickhouse/versions/`，因此可以在多个项目之间复用，而不必重复占用存储。

```shell
# See what's available
clickhousectl local list --remote

# Install the latest stable release
clickhousectl local install stable

# Set the active version (installs it if needed)
clickhousectl local use stable
```

{{< figure src="/images/posts/clickhouse/blog-0572-introducing-clickhousectl-official-cli-for-clickhouse-local-and-cloud/01-flow.svg" caption="clickhousectl 的两段生命周期：本地先用全局版本库装出 server 实例跑原型，同一套子命令风格再延伸到 Cloud 上的 service 管理，中间那一步切换的只是子命令前缀。" >}}

### 项目脚手架

`clickhousectl` 可以为你的 ClickHouse SQL 文件搭建一套标准的项目结构。这是可选的（如果你更喜欢自己的结构，尽管用），但对 agent 来说，有一致的约定意味着在编写与组织 SQL 时歧义更少。

```shell
clickhousectl local init
```

它会创建：

```
clickhouse/
├── tables/                 # CREATE TABLE statements
├── materialized_views/     # Materialized view definitions
├── queries/                # Saved queries
└── seed/                   # Seed data and INSERT statements
```

### 运行本地 server

`clickhousectl` 可以创建、管理并查询本地 ClickHouse server 实例。每个 server 都有自己独立的、持久化的数据目录，因此你可以为不同项目并行运行多个 server。如果默认端口已被占用，它会自动探测并分配空闲端口。

```shell
# Start a server with the system default version (configured by `clickhousectl local use`)
clickhousectl local server start --name dev

# Connect and run a query
clickhousectl local client --name dev --query "CREATE DATABASE product"

# Run SQL from a file
clickhousectl local client --name dev --queries-file clickhouse/tables/events.sql

# Start a second server with a specific version
clickhousectl local server start --name dev-new --version 26.3
```

## ClickHouse Cloud

到了要上生产的时候，管理你本地开发的那条 CLI 现在开始管理你的云上基础设施。云端命令覆盖 organization、service、backup、API key、团队成员、邀请与活动日志。每个命令都支持 `--json` 输出，便于 agent 与脚本解析。

```shell
# Create with specific infrastructure
clickhousectl cloud service create --name my-service \
  --provider aws \
  --region us-east-1 \
  --min-replica-memory-gb 8 \
  --max-replica-memory-gb 32 \
  --num-replicas 2

# List services
clickhousectl cloud service list

# Scale a running service
clickhousectl cloud service scale <service-id> \
  --min-replica-memory-gb 24 \
  --max-replica-memory-gb 48 \
  --num-replicas 3
```

## 破坏性操作与权限

`clickhousectl` 支持破坏性操作——删除 server、删除数据、删除 Cloud service——就像你对一条 CLI 的预期那样。

把这条 CLI 交给 AI agent 使用，意味着那些 agent 也继承了执行破坏性操作的能力。我们仍在研究在这个场景下「好的 agent 护栏」长什么样，因此我们建议你在把 agent 与 `clickhousectl` 搭配用于生产资源时保持谨慎。

对 ClickHouse Cloud，`clickhousectl` 支持两种认证方式：OAuth 与 API key。OAuth 使用会打开浏览器的设备流。通过 OAuth 获得的凭据是**只读**的，也就是说你可以列出 service、运行查询、查看资源，但不能执行破坏性操作。要创建、扩缩容、删除或以其他方式修改 Cloud 资源，你必须用 API key 认证。

API key 是在 organization 层创建的，因此用某个 key 认证的 agent 被限定在那个 organization 内，无法越到另一个 organization。你负责创建这个 key 并选择它的权限——对所有 service 读写、对一部分只读而对另一部分读写，或者任何适合你环境的粒度。

> 💡 **译注**：为什么把「OAuth 只读」和「API key 可读写」做成硬性分界，而不是靠 agent 自己克制？因为对 LLM 来说，「不要执行破坏性命令」只是一条可以被后续上下文稀释的指令，而「你的凭据根本没有这个权限」是服务端拒绝——前者是软的，后者是硬的。默认用 OAuth 跑探查类任务（列服务、跑诊断查询），只在明确需要变更时才换 API key，等价于把最小权限原则落在凭据形态上，而不是落在提示词里。

## Agent skills

`clickhousectl` 还可以把官方的 [ClickHouse Agent Skills](https://github.com/ClickHouse/agent-skills) 直接装进你的编码 agent。除了已有的最佳实践技能，我们还新增了 2 个技能，帮助你的 agent 通过这条 CLI 在本地和云端使用 ClickHouse。

```shell
# Interactive: choose your agents
clickhousectl skills

# Non-interactive: install into all detected agents automatically
clickhousectl skills --detected-only
```

## 快速上手

`clickhousectl` 目前处于 beta，支持 macOS 与 Linux。

```shell
curl https://clickhouse.com/cli | sh
```

小提示：为方便起见，会自动创建一个 `chctl` 别名。

我们很希望听到反馈。如果你遇到问题，或者对这条 CLI 接下来该做什么有想法，[到 GitHub 上告诉我们](https://github.com/ClickHouse/clickhousectl)。

## 总结

- **一条 CLI 覆盖两段生命周期**：`local` 子命令管版本、脚手架与本地 server，`cloud` 子命令管 organization、service、backup 与 API key，风格一致，agent 不必学两套。
- **版本管理思路来自 `uv`/`pnpm`**：二进制集中放在 `~/.clickhouse/versions/`，多项目共享同一份安装，只有数据目录是每实例独立的。
- **面向 agent 的关键设计是 `--json`**：每个云端命令都能输出结构化结果，这是 agent 能可靠解析、而不是去正则匹配人类可读表格的前提。
- **权限分级的实质**：OAuth 只读、API key 读写，且 key 被锁在创建它的 organization 内——把最小权限落在凭据上，比写在提示词里可靠。
- **风险提示要当真**：CLI 天然支持删除 server、删数据、删 service，把 agent 接到生产资源之前，先用只读凭据把流程跑通。
- **还在 beta**：功能与行为可能变化，别把脚本硬绑在当前命令细节上。
