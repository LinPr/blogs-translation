# Agent 现在可以在 ClickHouse Cloud 上直接开通 ClickHouse 与 Postgres

> 原文标题：Agents can now provision ClickHouse and Postgres on ClickHouse Cloud
> 原文链接：https://clickhouse.com/blog/stripe-projects
> 发布日期：2026-06-10

---

## 核心要点

- ClickHouse 已进入 **Stripe Projects**（Stripe 新的 CLI 工作流），开发者与 AI agent 不用离开命令行就能开通真实的云基础设施。
- 一条命令即可在 ClickHouse Cloud 上开通 **ClickHouse** 或 **Postgres（public beta）** 服务，把可用凭据写回你的环境，再交给为 agent 设计的 `clickhousectl` 继续操作。
- 凭据直接落到 `.env`（agent 可直接读取），全程无 UI 交互、无手工粘贴，**要求 `clickhousectl` 版本高于 v0.3.0**。
- ClickHouse Cloud 上的托管 Postgres 基于本地 NVMe 存储，官方口径是微秒级延迟、I/O 密集型负载最高快 **10 倍**。
- 该集成目前是**开发者预览（developer preview）**，官方正在征集 agent 辅助工作流的反馈。

## 导读

让 agent 帮你搭一个应用，卡点往往不在写代码，而在「把数据库开出来」这一步：注册账号、点完一串初始化向导、再把主机名和密码抄进配置文件——这些都是 agent 做不了的 UI 操作。这篇文章介绍 ClickHouse 与 Stripe Projects 的集成如何把这段流程压成一条 CLI 命令，以及凭据怎样以机器可读的形式交接给 `clickhousectl`。读完后你会知道能开通哪两种服务、凭据如何流转，以及这个「agent 优先」的开通路径目前处在什么成熟度。

---

ClickHouse 现已进入 [Stripe Projects](https://projects.dev/)——Stripe 新的 CLI 工作流，让开发者和 AI agent 不用离开命令行就能开通真实的基础设施。

从今天起，一条命令即可在 ClickHouse Cloud 上开通 ClickHouse 或 Postgres 服务，把可用的凭据返回给你的环境，然后交接给 [`clickhousectl`](https://clickhouse.com/blog/introducing-clickhousectl-official-cli-for-clickhouse-local-and-cloud)——一个为 agent 打造的新 ClickHouse CLI，让 agent 能继续往下搭建。

## 我们为什么做这个 {#why-we-built-this}

Agent 没法注册账号、点完设置向导，也没法把凭据粘贴进配置文件。我们做这个集成，就是为了让「在 ClickHouse Cloud 上开一个 ClickHouse 或 Postgres 服务」成为 agent 能完整独立完成的事：真实凭据落进环境，全程不需要任何 UI 交互。

Stripe Projects 是把这些串起来的 CLI 工作流。运行 `stripe projects init my-app`，选择你需要的服务，Stripe Projects 就会在你自己的服务商账号里开通真实资源、把凭据同步进 `.env`，并且让所有操作在终端里可审计。凭据无需任何手工步骤就进了你的环境，而且无论执行者是人还是 agent，工作流完全一致。

这是一个开发者预览版。我们希望听到来自两类团队的反馈：正在搭建 agent 辅助工作流的团队，以及只是想缩短「新建仓库 → 应用跑起来」这段时间的团队。

## 你能开通什么？ {#what-can-you-provision}

ClickHouse Cloud 通过 Stripe Projects 提供两种服务：

**ClickHouse** 是实时分析数据库。ClickHouse 以这些特性著称：高摄入、高并发、毫秒级查询数十亿行。如果你的应用需要查询事件流、支撑面向用户的分析，或者做大规模聚合，这就是对的服务。

**Postgres（public beta）** 是 ClickHouse Cloud 上的全托管 Postgres 服务，构建在本地 NVMe 存储之上，带来微秒级延迟，I/O 密集型负载最高快 10 倍。对于需要在分析层旁边再有一个事务型存储的团队，这两种服务都通过同一条 CLI 工作流开通、落在同一个账号下，并共享凭据。

## 凭据如何流向 agent {#how-credentials-flow-to-the-agent}

开通完成后，凭据会以 agent 可读的格式直接写入你的 `.env` 文件。agent 从那里取用凭据，之后的所有操作都通过 ClickHouse CLI `clickhousectl` 完成，不需要手工处理凭据，也不需要切换上下文。

> **Note**：要求 `clickhousectl` 版本高于 v0.3.0。

## 试一试 {#try-it}

ClickHouse 目前已在 Stripe Projects 开发者预览中提供。

```bash
# Create a project
stripe projects init my-app

# Add a ClickHouse service
stripe projects add clickhouse/clickhouse

# Or add a managed Postgres service (public beta)
stripe projects add clickhouse/postgres
```

安装 Stripe CLI，运行 `stripe projects init my-app`，然后按你的技术栈加上合适的服务。凭据会自动同步到 `.env`。接着 `clickhousectl` 接手：用 ClickPipes 搭好数据摄入、查询你的服务，然后继续开发，全程不用离开终端。

想了解更多，请访问 [clickhouse.com/cloud](https://clickhouse.com/cloud) 或 [Stripe Projects 文档](https://docs.stripe.com/projects)。

> 💡 **译注**：这件事看起来只是「多了一个开通入口」，真正的变化在凭据交接。人来做开通，凭据可以靠人眼识别、手工粘贴来弥补；agent 做开通，凭据必须落到一个它自己能解析的位置（这里是 `.env`），而且必须是可重复、可审计的——否则重跑一次就不知道环境里多了什么。文章强调「agent 不能点 UI」，本质是在说 agent 时代的基础设施接口应当是 CLI + 文件，而不是控制台页面。也正因为凭据是真实写进环境变量的，这个集成目前只标 developer preview：便利性和凭据外泄的风险是同一枚硬币的两面。

---

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟就能上手 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-850-get-started-today-sign-up&utm_blogctaid=850)

---

## 总结

- **交付物是一条命令**：`stripe projects add clickhouse/clickhouse` 或 `clickhouse/postgres`，在 ClickHouse Cloud 上开出真实服务，凭据自动写入 `.env`，无需控制台交互。
- **两种服务、一套流程**：实时分析的 ClickHouse 与 public beta 的托管 Postgres 走同一条 CLI、落同一个账号、共享凭据，适合「事务 + 分析」并存的架构。
- **agent 是主要使用者，也是主要约束**：`clickhousectl`（要求 > v0.3.0）承接开通之后的所有操作，人才是次要使用者。
- **成熟度是 developer preview**：接口与流程仍可能调整，适合评估与实验，上生产前需自行评估凭据落盘的安全边界。
- 一句话：ClickHouse 把「开数据库」从一次 UI 向导，变成了 agent 可以完整执行、且全程可审计的一步命令。
