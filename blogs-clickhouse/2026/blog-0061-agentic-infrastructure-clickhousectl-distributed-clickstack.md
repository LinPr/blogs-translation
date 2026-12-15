# 用 clickhousectl 做 agentic 基础设施：横跨三大洲的分布式 ClickStack

> 原文标题：Agentic infrastructure with clickhousectl: a distributed ClickStack across three continents
> 原文链接：https://clickhouse.com/blog/agentic-infrastructure-clickhousectl-distributed-clickstack
> 发布日期：2026-07-22
> 原文作者：Oussama Chakri

---

## 核心要点

- 上一篇文章用编码 agent 写应用代码（[ClickShop](https://clickhouse.com/blog/agentic-coding-app)）；这一篇反过来，用 agent **搭建并运维真实基础设施**：给 agent 一个命令行工具 `clickhousectl` 和一个目标，就能把多区域部署做完。
- 场景是 3 个 ClickHouse Cloud 服务：`us-east-1`、`eu-west-1`、`ap-northeast-1`，各自摄入本区域的 OpenTelemetry 数据；欧洲再提供一个**按需**读取的全局视图。
- 写入路径不出境，靠的是每个区域的本地 collector 直写同区域服务；全局视图只用了两个普通特性——`remoteSecure()` 指针表 + `Merge` 引擎，几行 SQL 就把三大洲拼成一张表。
- 查询 EU 数据完全留在欧洲，只有查询真正需要时才跨洋拉 US / JP 的行；ClickStack UI 对拓扑一无所知，运维看到的就是一个后端。
- 判断「CLI 为什么重要」的三条标准：**默认安全**（浏览器登录只有读权限，创建/删除要显式发 API key）、**一个工具从笔记本到生产**（agent 不切换上下文）、**能消失进自动化**（手敲的命令就是流水线凌晨三点能跑的命令）。
- 告警做了两种形态：一组 SQL 规则（区域错误率、支付失败、延迟、缺货尖峰、以及区域静默的 dead-man switch）配一个小脚本供 cron/CI 调用，以及同样规则的原生 ClickStack 告警、每分钟执行。

## 导读

这篇文章回答的是一个很具体的运维问题：应用已经按区域分布式部署、每个区域又必须把遥测留在本地时，值班工程师怎么还能有一块屏幕回答「整套系统在所有地方都健康吗」。作者的答案不是新建一套中心化汇聚管道，而是在欧洲建一个 `otel_global` 库，用 `remoteSecure` 指针加上 `Merge` 引擎把三地拼成一张逻辑表。更重要的是过程：整件事由 agent 通过 `clickhousectl` 完成——建服务、轮询到 running、取连接信息、执行 SQL、写告警，每一步都是一条能返回 JSON 的命令。读完你能判断这种「CLI + agent」的运维方式适合什么规模的任务，以及它对工具设计提出了哪些要求。

---

上一篇文章里，我用一个编码 agent 加上 ClickHouse 技术栈，做出了全栈零售应用 [ClickShop](https://clickhouse.com/blog/agentic-coding-app)。那个项目的重点是写应用代码。这一篇的重点不一样：**从零搭建并运维真实的基础设施**。

我给了 agent 一个命令行工具 [`clickhousectl`](https://clickhouse.com/docs/interfaces/cli)，和只有一个目标：一个多区域可观测平台，在美东、欧洲和日本各有一个 ClickHouse Cloud 服务，各自摄入 OpenTelemetry 的日志、链路和指标，欧洲再提供一个全局视图。

我想分享的与其说是结果，不如说是把它建出来的体验。当你的平台有一套干净的 CLI，agent 操作它的方式就和它改代码一样：跑一条命令，读回来的 JSON，决定下一步。正是这一点，把多区域部署变成一个下午的工作量。

## 用例

作为 SA，我在客户那里反复看到同一个起点：应用早就是分布式的了。为了延迟、也常常为了合规，你在美东、欧洲、亚洲都跑着离用户近的实例。而应用一旦散开，它的遥测也就跟着散开。把东京的每一行日志都运到一个中心集群，既慢又贵，而且往往不被允许。

于是你活在一个张力里：每个区域都必须把日志、链路、指标留在产生地，而值班工程师仍然需要一块屏幕回答一个问题——整套系统在**所有地方**都健康吗？

这个项目的要点就是想说明你不必二选一。我的场景是刻意做小的：

* 一个 ClickHouse Cloud 服务在美东（`us-east-1`）、一个在欧洲（`eu-west-1`）、一个在日本（`ap-northeast-1`）。
* 每个服务摄入本区域的 OpenTelemetry 数据。
* 欧洲承载一个覆盖三者的合并视图，并且只在这个视图真正被查询时才去访问其他区域。

![image2.png](https://clickhouse.com/uploads/image2_36e14dcc08.png)

*图 1. 分布式存储，一个全局视图。每个区域把遥测留在本地，欧洲暴露一个按需查询、由 ClickStack UI 读取的单一视图。*

## 架构

摄入是按区域自给自足的。每个区域里，应用把 OTel 数据发给本地 collector，collector 写入紧挨着它的 ClickHouse 服务。写入路径上没有任何东西跨越国界。

欧洲多做一件事。它承载一个小的 `otel_global` 数据库，把三个区域呈现为一组表，ClickStack UI 从那里读取。所有活儿由两个普通的 ClickHouse 特性完成：

* `remoteSecure()` 是指向另一个服务上某张表的安全指针。它自己什么都不存；当你透过它读取时，ClickHouse 在查询时从远端区域把行取过来。
* `Merge` 引擎把若干张表暴露成一张。在欧洲我把本地的 EU 表和两个远程指针合并起来，于是一条 `SELECT` 就能横跨三大洲。

对 EU 数据的查询完全留在欧洲；只有在查询确实需要时，才会去连 US 和 JP 的服务。

{{< figure src="/images/posts/clickhouse/blog-0061-agentic-infrastructure-clickhousectl-distributed-clickstack/01-flow.svg" caption="写入路径不出境：每个区域的微服务把 OTLP 数据发给本地 collector，collector 自动建表后写入同区域的 ClickHouse 服务，日志/链路/指标就地留存。" >}}

![image1.png](https://clickhouse.com/uploads/image1_f6618db4eb.png)

*图 2. 完整部署。每个区域通过自己的 OpenTelemetry collector 摄入到本地 ClickHouse 服务，欧洲用 remoteSecure 和 Merge 引擎把三者联合在 ClickStack UI 之后。*

{{< figure src="/images/posts/clickhouse/blog-0061-agentic-infrastructure-clickhousectl-distributed-clickstack/02-read-federation.svg" caption="读取路径：otel_global 里的 Merge 表把 EU 本地表与 US/JP 两个 remoteSecure 指针并成一张逻辑表，读到哪一行才拉哪一行，ClickStack UI 因此不必知道拓扑。" >}}

## 立即开始

想看看 ClickHouse 在你的数据上表现如何？几分钟内就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-1363-get-started-today-sign-up&utm_blogctaid=1363)

## 让 `clickhousectl` 干活

`clickhousectl` 是 [ClickHouse local 和 cloud 的 CLI](https://clickhouse.com/blog/introducing-clickhousectl-official-cli-for-clickhouse-local-and-cloud)，让 agent 既能在你的笔记本上本地做原型，也能在 ClickHouse Cloud 上立起生产基础设施。

一个服务我也许会在 Cloud 控制台里点一遍。但三个区域三个服务，每个都有自己的连接信息和要执行的 SQL——点鼠标就是错的工具。有 CLI 的 agent 能把整个流程跑得快得多。这次构建需要的每一步——建服务、等它就绪、读连接信息、跑 SQL、全部拆掉——都是一条命令，而每条命令都能用 JSON 作答。

```shell
# Install the ClickHouse Agent Skills to give agents a headstart
clickhousectl skills
# authenticate (an API key is what an agent or a CI job uses)
clickhousectl cloud auth login --api-key <KEY> --api-secret <SECRET>

# create, inspect, and query a service, each able to answer in JSON
clickhousectl cloud service create --org-id <ORG_ID> --name otel-eu \
  --provider aws --region eu-west-1 --num-replicas 1 --json
clickhousectl cloud service get <SERVICE_ID> --json
clickhousectl cloud service query --name otel-eu --query "SELECT count() FROM otel_logs"
```

> 💡 **译注**：为什么「每条命令都能返回 JSON」是 agent 可用性的门槛，而不是锦上添花？agent 没有眼睛，它没法从一屏彩色表格里判断服务是不是 running——它只能解析结构化字段。所以 `--json` 实际上决定了「下一步」这件事能不能由 agent 自己决定：能拿到 `.service.id` 和 `.service.endpoints[]`，它就可以拼下一条命令；只能拿到人类可读的输出，它就得靠正则去猜，而猜错一次就要多几轮往返和成倍的 token。这也是后面「CLI 为什么重要」那一节的底层原因：agent 的产出质量，很大程度上等于你的接口有多容易被机器无歧义地读取。

## 一步步建起来

下面是我用的 prompt，已按要点精简。和之前一样，诀窍是像交代同事那样交代 agent，把领域知识直接写进要求里。

### 开通三个服务

> 「用 `clickhousectl` 建三个 Cloud 服务，分别在美东、欧西和日本，并把每个服务的 ID 和连接信息保留下来，供后续步骤复用。」

agent 写了一个遍历三个区域的短循环，调用 `service create`，再用 `jq` 解析响应，精确取出它接下来要用的字段：

```shell
out=$(clickhousectl cloud service create \
  --org-id "$ORG_ID" --name "$name" --provider aws --region "$region" \
  --num-replicas 1 --json)

sid=$(echo  "$out" | jq -r '.service.id')
host=$(echo "$out" | jq -r '.service.endpoints[] | select(.protocol=="https") | .host')
```

然后它轮询 `service get`，直到每个服务都报告 `running` 才继续，这样下游不会有任何东西对着一个还没就绪的服务启动。脚本本身成了文档：再跑一遍，你得到的是同样三个服务。

### 向每个区域发送 OpenTelemetry

> 「在每个区域，用 OpenTelemetry 给应用埋点，把它的 collector 指向该区域的 ClickHouse 服务。应用由一组微服务（frontend、cart、payment）构成，产出相互关联的日志、链路和指标，每个服务都带上自己的区域标记，比如 `frontend-us`。」

collector 会自己把 OTel 表建好。每个服务都发出规范的 client span 和 server span，服务地图因此能渲染出来；日志携带同样的 trace ID；指标的标签也彼此对得上。各区域的行为也并不一致：每个区域跑在自己的错误率上，这种差异刚好足够让数据讲出一个值得告警的故事。

### 全局视图

> 「在 EU 服务上建 `otel_global`。对每张 OTel 表，给 US 和 JP 的服务各加一个 `remoteSecure` 包装，然后在本地 EU 表加上这些包装之上建一张 `Merge` 表。」

agent 把整件事都通过 `clickhousectl cloud service query` 执行：

```sql
CREATE TABLE otel_global.otel_logs_us AS
  remoteSecure('<US_HOST>:9440', 'default', 'otel_logs', 'default', '<US_PASSWORD>');

CREATE TABLE otel_global.otel_logs_jp AS
  remoteSecure('<JP_HOST>:9440', 'default', 'otel_logs', 'default', '<JP_PASSWORD>');

CREATE TABLE otel_global.otel_logs_all
  ENGINE = Merge(REGEXP('^(default|otel_global)$'), '^otel_logs(_us|_jp)?$');
```

查询 `otel_logs_all` 时，ClickHouse 在本地读 EU 的行，同时当场通过安全连接把另外两个区域拉过来。数据驻留和一个全局视图，几行朴素 SQL 就够。

### 一块屏幕看三大洲

我把欧洲的 ClickStack UI 指向 `otel_global.*_all` 这些表。因为这些表已经把区域合并好了，UI 根本不需要知道拓扑。对值班工程师来说，它看起来就是一个后端：一次搜索返回三个区域的日志，服务地图把 `frontend-us`、`cart-eu`、`payment-jp` 一起画出来，而一条起始于某个区域的链路能被端到端跟下去。

然后我要求两种形态的告警：一组 SQL 规则（每个区域的错误率、支付失败、延迟、缺货尖峰，以及针对某个区域突然静默的 dead-man switch），配一个小脚本供 cron 或 CI 求值；以及同样规则的原生 [ClickStack](https://clickhouse.com/docs/use-cases/observability/clickstack/overview) 告警，每分钟跑一次。因为有一个区域是刻意做得比其他区域更吵的，告警一上线就会触发——在演示里这恰恰是你想要的。

## 为什么 CLI 很重要

你的平台暴露什么接口，决定了 agent 能替你分担多少。Web 控制台是为「人只做一次某件事」设计的。agent 没法在上面循环、没法读一个按钮、也没法把一次点击写进脚本。一旦任务变成三个区域、而且这套配置下周你还想再跑一遍，控制台就成了瓶颈。

让 `clickhousectl` 容易交接的有三件事。**它默认是安全的**：agent 通过浏览器登录能拿到读权限，但要创建或删除任何东西，必须先有我授予的 API key。**它是我从笔记本到生产的同一个工具**，所以 agent 在本地工作和云端工作之间从不需要切换上下文。**它能消失进自动化**，因为它手动跑的那些命令，跟流水线凌晨三点能跑的是同一批，中间不需要重写任何东西。

这就是让 agent 能把基础设施当作代码库的又一部分来对待的原因：可以脚本化、可以 review、可以反复重跑而不出意外。

## 从终端开始构建

这件事起初是为了给客户展示一个分布式架构，最后留下一个提醒：最好的 agent 体验往往不是一个精致的 UI，而是一个设计良好的命令行工具——它返回干净的 JSON 和清晰的错误。

按你最顺手的方式安装 [`clickhousectl`](https://clickhouse.com/docs/interfaces/cli)：

```
curl https://clickhouse.com/cli | sh
# or
npm install -g clickhousectl
# or
pip install clickhousectl
# or
pipx install clickhousectl
# or
uv tool install clickhousectl
# or
cargo install clickhousectl
```

然后用 API key 认证，让你的 agent 去建一个服务。看着它跑命令、读 endpoint、连上去——全程不用打开浏览器；之后把它指向真实的东西，剩下的交给它脚本化。

---

## 总结

- **多区域可观测不一定要建中心汇聚管道。** 写入留在区域内的本地 ClickHouse，读取侧用 `remoteSecure()` + `Merge` 引擎做联合，就同时满足了数据驻留和「一块屏幕看全局」。代价是跨洋只在查询发生时才产生，所以对「全量扫三个区域」这种查询要提前想清楚。
- **`Merge` 表依赖命名约定。** 例子里的 `REGEXP('^(default|otel_global)$'), '^otel_logs(_us|_jp)?$'` 要求各区域的表名严格对齐；新增一个区域时，正则和 `remoteSecure` 指针都要同步改，否则新区域会静默地不出现在全局视图里。
- **agent 能不能 DevOps，取决于接口不是 UI。** 控制台是一次性人工操作的产物，CLI + JSON 才是可循环、可解析、可进流水线的产物。评估一个平台「agent 友不友好」，看它有没有带 `--json` 的命令、稳定的错误码和幂等的 create/delete。
- **默认安全的边界要落在凭据上。** 浏览器登录给读、API key 才给写/删，这样 agent 在探索阶段不可能误删服务；这是把「agent 会犯错」当成前提来设计，而不是事后靠 prompt 约束。
- **可重复性是这套流程最大的副产品。** 「重跑脚本得到同样三个服务」意味着环境可以重建、演示可以复现、故障可以重放——这比省下来的那点点击时间重要得多。
- 一句话概括：当基础设施的每一步都是一条会返回 JSON 的命令时，agent 就能把它当成代码来写、来 review、来重跑。
