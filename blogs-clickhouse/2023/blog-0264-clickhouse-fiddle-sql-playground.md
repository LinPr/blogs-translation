# ClickHouse Fiddle——一个 ClickHouse 专用的 SQL 演练场

> 原文标题：ClickHouse Fiddle — A SQL Playground for ClickHouse
> 原文链接：https://clickhouse.com/blog/clickhouse-fiddle-sql-playground
> 发布日期：2023-01-20
> 原文作者：Igor Baliuk

---

## 核心要点

- [ClickHouse Fiddle](https://fiddle.clickhouse.com/) 让用户在**任意版本的 ClickHouse** 上跑多条 SQL（包括 DDL 与写入），并生成一条唯一链接把执行结果分享出去。
- 与只读型演练场（如 [ClickHouse Play](https://sql.clickhouse.com)）不同，Fiddle 允许建表、插数据、再在上面查询，靠 Docker 容器实现两次执行之间的隔离。
- 在「热」版本（最近刚被用过、镜像已拉取）上跑一条简单查询通常只要**几秒**，p90 约 **2 秒**。
- 每次请求都会为指定版本拉起一个 Docker 容器，执行完即销毁；负载均衡会优先选已有镜像的 runner，以省掉拉镜像的延迟。
- 作者没有用 Kubernetes 之类的编排系统，而是自己写了一个更简单的 coordinator——换取的是速度与更少的资源占用。
- 单台 runner 就足以支撑不高频的使用，这是它与「每个版本常驻一个实例」方案的核心成本差异。

## 导读

在线 SQL 演练场大多面向 OLTP 场景：要么开事务跑完回滚，要么只开放对既有数据集的只读查询。这两种做法都没法覆盖「新建一张表、插入几行、再查它」这类真实需求，也没法覆盖「我想验证这个 bug 在某个特定版本上是否复现」这类需求。ClickHouse Fiddle 的解法是把每次执行放进一个按需拉起的 Docker 容器里，版本、DDL、写入全都不受限制，执行完容器即销毁。本文由 Fiddle 的作者撰写，讲清了它的动机、能力边界与内部架构。读完你会知道它的 7 步执行流程、为什么自己写 coordinator 而不用 K8s，以及这类设计在延迟与资源之间做的取舍。

---

> 本文是 Igor Baliuk 的客座博客。Igor 正在莫斯科高等经济学院攻读计算机科学学士学位，计划于 2023 年毕业。他是一名 Golang 软件工程师，对 service mesh 与遥测特别感兴趣。

## 引言

有时候我们想在线跑一些 SQL 查询——为了验证它们、为了分享给别人，或者纯粹因为懒得在本地装一个数据库。在线 SQL 演练场能帮上忙。

演练场允许用户从浏览器里跑 SQL 查询，而不需要在用户侧持有一个数据库实例。本文介绍一个专为 ClickHouse 打造的新开源 SQL 演练场——[ClickHouse Fiddle](https://fiddle.clickhouse.com/)。我们会讲它的动机与内部架构。

## 动机

如果你从没用过在线演练场，一个合理的问题会冒出来：这类平台的使用场景是什么？

设想你需要执行几个查询、看看执行结果。比如你想知道你最爱的数据库怎么看表达式 `0.1 + 0.2 == 0.3` 的真假。如果你已经有一个跑着的数据库实例，连上去执行一条简单查询就行，搞定。但假如你没有跑着的实例呢？或者你手上实例的版本恰好不是你想要的那个……

那你就得下载目标版本的二进制、用合适的参数把它跑起来，最后再执行 `SELECT (0.1 + 0.2) == 0.3`……在现代的云世界里，我们甚至可以在控制面板上按一下按钮，几分钟（甚至几秒）内就拿到一个托管的数据库实例。

但我们都同意：对于这种没有上下文负担的查询，打开一个网页、敲进去、等几秒看结果，要简单快速得多。这正是演练场提供的——一种从浏览器里执行 SQL 查询的快速、易达的方式：

![clickhouse-fiddle.png](https://clickhouse.com/uploads/clickhouse_fiddle_3339a19d73.png)
_现在我们知道了，`0.1 + 0.2 != 0.3`。浮点数……_

总的来说，在线 SQL 演练场在以下场景里有帮助：

- 数据库维护者想验证某个 bug 在特定版本上是否能复现。
- 工程师读到一个很棒的新 SQL 构造，想知道自己用（或打算用）的数据库版本是否支持它。
- 朋友问你某个 SQL 该怎么写，你想把一段 SQL 代码连同执行结果一起分享给他。
- 以及很多很多其他场景……

好，现在我们看到演练场的价值了。但既然已经有若干个演练场（甚至 ClickHouse 专用的也有），为什么还需要另一个？简短的回答是：现有平台有局限。

多数 SQL 演练场是为模拟 OLTP 数据库而设计的：开一个事务来执行一批查询，执行完把事务回滚，从而回到初始的数据库状态。另一种实现在线演练场的方式是只允许对既有数据集做只读查询（[ClickHouse Play](https://sql.clickhouse.com) 就是这么做的）。这类做法下，有时候很难（甚至不可能）实现你想要的 SQL 逻辑。

此外，这两种做法都意味着要为每一个受支持的数据库版本常驻一个数据库实例。

## 能力

简而言之，ClickHouse Fiddle 允许在**任意版本**的 ClickHouse 上执行多条 SQL 查询，并提供一条唯一链接来分享执行结果。

写入与 DDL 查询也是允许的！这意味着你可以建一张表、插入一些行、然后在这些数据上执行查询。一次执行产生的数据在另一次运行里不可访问，隔离是通过容器化实现的（详见设计一节）。

![fiddle-pros.jpg](https://clickhouse.com/uploads/fiddle_pros_6a60e155a9.jpg)

对最大执行时长和输入/输出体积有一些合理的限制，但都不算严格。用户可以做一些基础操作，去理解某组 SQL 查询的逻辑。

请记住，演练场不是用来衡量数据库性能的。如果你想了解一条查询有多快，我们建议你在生产级实例上跑基准测试。

目前，在一个**热**版本上执行一条简单查询通常需要**几秒**（p90 约 2 秒）。我们把最近刚被用于其他查询的版本称为**热**版本。下面是运行时长第 90 百分位的一个示例：

![fiddle-execution-time.png](https://clickhouse.com/uploads/fiddle_execution_time_e300083f31.png)

## ClickHouse Fiddle 的设计

我们来讨论这个演练场是如何实现的。Fiddle 的设计可以装进一张图里：

![clickhouse-fiddle-design.svg](https://clickhouse.com/uploads/clickhouse_fiddle_design_cf5ff37109.svg)

用户的入口是一个简单的 Web 应用，位于 [fiddle.clickhouse.com](https://fiddle.clickhouse.com)。用户通过 HTTP API 与平台交互。所有请求都被发往系统的主组件——playground core。

对于每个用户请求，都会创建一个带有目标 ClickHouse 版本的 Docker 容器。Playground 的核心把进来的负载分发到可用机器上，并在每台机器上运行 Docker 容器。

为了优化查询执行的延迟，playground 会向 runner 发送存活探针，并收集哪些镜像已被拉取的信息。负载均衡时，优先选择已经拉取了镜像的 runner。

![clickhouse-fiddle-coord-runner-communication.jpg](https://clickhouse.com/uploads/clickhouse_fiddle_coord_runner_communication_ee8888c23d.jpg)

我们更仔细地看一下，当用户要求平台执行一条查询时会发生什么：

1. Playground core 使用负载均衡算法挑一台可用机器。
2. 如果选中的机器上没有目标 ClickHouse 版本的 Docker 镜像，就从 registry 拉取。
3. 创建并运行一个 Docker 容器。
4. 在容器里运行用户提供的 SQL 查询。
5. 等待查询执行完毕，然后杀掉容器。
6. 把执行结果保存到查询存储里（以便通过链接分享）。
7. 把取到的数据作为响应返回给用户。

临时容器通过 cgroups 机制把不同的运行相互隔离。与常驻数据库实例相比，这种方案有拉镜像和创建容器的延迟，但运行整个平台所需的资源显著更少（不高频使用时一台 runner 就够了）。

{{< figure src="/images/posts/clickhouse/blog-0264-clickhouse-fiddle-sql-playground/01-flow.svg" caption="Fiddle 的单次执行链路：coordinator 挑 runner、必要时拉镜像、起容器跑完整套查询后立即销毁，结果另存一份以支持链接分享；隔离靠 cgroups，而不是靠常驻实例。" >}}

但编排系统有很多：Kubernetes、各种云服务等等。为什么还要再写一个容器管理器？现成的编排服务提供了海量与容器相关的能力，而代价是它们的复杂度和（就演练场的目的而言的）缓慢。这里写出来的 coordinator 因为简单，比编排系统更快，而且需要的计算资源更少。

> 💡 **译注**：为什么自己写 coordinator 在这种场景下是合理的？Kubernetes 的调度周期、Pod 生命周期管理和控制面开销是以「分钟级」和「长期运行」为假设设计的，而 Fiddle 的核心诉求是「几秒内把一个一次性容器跑起来、跑完就扔」。用 K8s 意味着要在一次 2 秒的查询外面套上几十个组件的协调，光 API server 的往返就可能吃掉大半。反过来，自研 coordinator 只需要做三件事——挑机器、拉镜像、起容器——把复杂度留给不了别处，于是延迟和资源占用都降下来了。代价是它不具备 K8s 的自愈、滚动升级、多租户隔离等能力，但这些对一个内部演练场来说并不必需。

## 后续工作与反馈

Fiddle 有很多可以改进的地方：

- 前端功能，例如 SQL 语法高亮
- coordinator 的分发算法
- 带预加载数据集的数据库实例
- 通过提前启动容器来降低延迟
- 以及很多很多其他改进……

如果你想提议新的改进或给出其他反馈，请在 [Github 仓库](https://github.com/lodthe/clickhouse-playground)里开一个 issue。非常感谢！

而 [fiddle.clickhouse.com](https://fiddle.clickhouse.com) 正等着你的查询 :)

---

## 总结

- **定位差异在「可写」与「任意版本」**：只读演练场（ClickHouse Play）能查既有数据集但不能建表插数据；事务回滚型演练场受限于单个 OLTP 引擎。Fiddle 靠「一请求一容器」同时解决了版本覆盖与写操作两个问题。
- **延迟的主要来源是镜像拉取**：热版本上简单查询几秒内返回（p90 约 2 秒），冷版本则要加上拉镜像的时间。这也解释了为什么负载均衡要优先选已拉取镜像的 runner——它是这套架构里最有效的延迟优化。
- **资源模型完全不同**：常驻实例方案要为每个受支持版本准备一台数据库，Fiddle 则只需要一台 runner 就能支撑不高频的使用；代价是每次执行都有容器创建开销。
- **不要用它测性能**：容器化 + 冷启动 + 共享 runner 意味着延迟和吞吐都不具代表性。要比较查询快慢，应该在接近生产的实例上做基准。
- **simplicity 换速度**：不用 K8s 而自研 coordinator，是因为演练场的生命周期假设（秒级、一次性）与编排系统的假设（分钟级、长期）不匹配。这是一个「按场景裁剪」而非「技术选型优劣」的决策。
- 一句话概括：Fiddle 用一次性容器把「任意版本 + 可写 + 可分享」三件事凑齐了，代价是冷启动延迟，收益是几乎为零的常驻成本。
