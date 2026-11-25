# 不为任何工作流文件动手，也能给 CI 管道做分布式追踪

> 原文标题：Distributed tracing for CI pipelines without touching a single workflow file
> 原文链接：https://www.cncf.io/blog/2026/09/08/distributed-tracing-for-ci-pipelines-without-touching-a-single-workflow-file/
> 发布日期：2026-09-08
> 原文作者：George Sims（downtherabbithole.dev）

---

## 核心要点

- 逐仓库加 tracing 步骤的做法不可扩展：每个团队都得主动 opt-in，新仓库在有人想起之前始终是盲区，最终你维护的是散落在全组织几十上百个 YAML 里的插桩代码。
- 正确做法是"读街口那一个水表"：GitHub 本身就会为每次运行和每个 job 发出 `workflow_run` 与 `workflow_job` 事件，一个组织级 webhook 接一次，全组织的仓库（包括还没建的）从此都有数据。
- 用的是 OpenTelemetry Collector 的 `githubreceiver` 组件，它把事件直接转成 OTLP span；该组件目前仍是 contrib 里的 **alpha** 稳定性，配置面随时可能变，所以要固定版本并读 changelog。
- span 与 trace ID 由 workflow run ID 和 job check run ID 哈希**确定性生成**，因此你自己的埋点也能算出同一个 ID，在不与 Collector 协调的情况下直接挂进同一条 trace。
- 上生产前必须先想的四件事：Collector 需要公网可达端点（做好 IP allowlist 或 GitHub webhook 源段 WAF）、组织级 webhook 需要 org admin 权限、GitHub Enterprise Server 需先验证行为一致，不要只把共享密钥当唯一防线。
- 容量评估的正确方法是看**活跃仓库**而不是仓库总数：活跃仓库数 × 平均运行数 × 平均 step 数 × 单 span 体积，得出日数据量；多数组织里 CI trace 量相比应用 trace 量只是零头，这也是说服预算持有者的关键论据。

## 导读

这篇文章回答的是一个很具体的问题：GitHub Actions 用量的增长远快于可观测性建设的速度，而 GitHub 自带的 insights 是按仓库、且很浅的——没有跨组织的 CI 健康视图，也没法按团队或工作流类型切片。作者的做法是绕开"每个工作流都加一个 tracing step"这条不可扩展的路，改用一个组织级的 GitHub webhook 加 OpenTelemetry Collector 的 `githubreceiver`，把 `workflow_run` / `workflow_job` 事件直接转成 OTLP span。文章不只给配置，还把上线前要拍板的事（网络暴露面、权限、GHES 兼容性、容量测算、归属）逐条讲清楚。读完你能拿到一条零插桩、覆盖未来仓库的 CI 可观测性路径，以及一套能通过预算评审的说服方法。

---

你大概已经有过这种体感：GitHub Actions 的使用量在整个组织里缓慢爬升，而你对它的实际可见性没跟上。哪些工作流慢？哪些时好时坏？job 在队列里等 runner 等了多久——还没开始干活就耗掉的时间？GitHub 自带的 insights 是按仓库维度的，而且很浅。没有跨组织的 CI 健康视图，没法按团队或工作流类型切片，也没法在情况悄悄变糟的时候告警。最终还是有人问起"昨天 CI 为什么跑了四十分钟"，而诚实的回答是"我去那个仓库看一眼再回你"。

那我们来真正把这件事解决掉，而且不需要任何一个团队去改任何一个工作流文件。

## 直觉方案扩展不了

本能反应是给每个工作流都插桩：加一个 tracing step，接入 SDK，在 YAML 里撒上 span。这在技术上可行。但它意味着每个团队都必须主动 opt-in，每个新仓库在有人想起来加之前都是盲的，而你最终要维护的插桩代码散落在全组织存在的那一堆工作流文件里。这种做法不随组织规模扩展，它只随"大家对自己本职之外的事有多上心"扩展。

## 真正的洞察

GitHub 已经知道几乎所有你想知道的东西。每次工作流运行、以及运行里的每个 job，都会发出一个事件：`workflow_run` 和 `workflow_job`。你不需要让每个仓库自己上报自己。你只需要在组织这一层、一次性地去听 GitHub 已经在说的事情。

*这就像你想统计一整栋公寓楼的用水量，却让每个住户自己报读数。大多数人会忘，新住户甚至不知道自己该报。更简单的答案是去读街口那一个总表——楼里每一根管道都在那里汇合，不管住户知不知道它的存在。*

## 它到底怎么工作

一个带着 `githubreceiver` 组件的 [OpenTelemetry Collector](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/githubreceiver) 挂在一个组织级 GitHub webhook 后面，把进来的 `workflow_run` 与 `workflow_job` 事件直接转成 OTLP span。

{{< figure src="/images/posts/cncf/1598-distributed-tracing-for-ci-pipelines-without-touching-a-single-workflow-file/01-collector-flow.svg"
    caption="采集路径：组织级 webhook 只配一次，githubreceiver 把事件转成 OTLP span，再由 exporter 送往任意 OTLP 后端。工作流文件完全不用改。" >}}

有一点值得提前知道：它是 contrib 里的组件，稳定性仍处于 alpha，所以配置面会变。固定一个具体的 Collector 版本而不是跟 latest，升级前先扫一遍 changelog——这是很便宜的保险，免得某个配置字段在你眼皮底下悄悄改了形状。如果你对 tracing 还不熟，这个映射关系一看就懂：一次 workflow 变成一个外层 span，其中的每个 job 是一个子 span，job 里的每个 step 又是该 job 的子 span，所以你得到的是一棵能真正下钻的树，而不是平铺的一堆事件。

{{< figure src="/images/posts/cncf/1598-distributed-tracing-for-ci-pipelines-without-touching-a-single-workflow-file/02-span-hierarchy.svg"
    caption="事件到 span 的层级映射：workflow_run → workflow_job → step，逐层成为子 span，因此可以按某次慢运行一路下钻到具体步骤。" >}}

还有个不错的细节：span 与 trace ID 是**确定性**生成的，由 workflow 的 run ID 和每个 job 的 check run ID 哈希而来。如果你以后想在某个 step 内部发出自己的 telemetry，有工具可以做这件事：它能算出匹配的 ID，直接挂进同一条 trace，完全不需要和 Collector 协调。

```
receivers:
  github:
    webhook:
      endpoint: 0.0.0.0:19418
      path: /events
      secret: ${env:GITHUB_WEBHOOK_SECRET}
    scrapers: # required even if you only want tracing, a dummy entry is enough
      scraper:
        github_org: ${env:GITHUB_ORG}

exporters:
  otlp:
    endpoint: ${env:TRACE_BACKEND_ENDPOINT}
    headers:
      authorization: ${env:TRACE_BACKEND_API_KEY}

service:
  pipelines:
    traces:
      receivers: [github]
      exporters: [otlp]
```

那个 `scrapers` 块看上去和 tracing 无关，它确实无关——它属于同一个 receiver 提供的另一套 GraphQL/REST 指标功能——但配置里如果没有至少一个 dummy 条目就通不过校验，哪怕你只想要 webhook 这一侧。第一次踩这个坑很容易耗掉二十分钟。

把 exporter 指向 Tempo、Jaeger、Datadog，或者你团队已经在付费的任何后端，它就能直接工作，这正是使用 OTLP 而不是厂商专有格式的实际意义。整个方案里，后端的选择实在是最不重要的一个决定。

> 💡 **译注**：这里"确定性 ID"的价值在于它打破了追踪系统的常规边界。通常只有被同一套 context 传播机制覆盖的进程才能共享 trace，而 CI 里的 step 是一个完全独立的 shell 进程，天然拿不到 trace context。当 span ID 可以从 `run_id` / `check_run_id` 推导出来时，任何能读到这两个 ID 的代码（比如 GitHub Actions 内置的 `GITHUB_RUN_ID` 环境变量）都能算出自己的父 span 并挂上去，无需 Collector 参与协调，也不需要注入任何 header。代价是这套 ID 生成规则成为隐式契约：receiver 改了哈希算法，你自己埋的点就会掉到另一条 trace 上。

## 部署之前

有几件事值得提前决定，因为光有配置不会强迫你去想它们。

Collector 需要一个公网可达的端点，因为 GitHub 必须能把 webhook 投递过来。所以要规划 IP allowlist，或者用只放行 GitHub webhook 源地址段的 WAF，而不是把共享密钥当作唯一的防线。如果你不想直接管一个共享密钥，还有一个 GitHub App 的选项；如果密钥轮换在你们团队已经是个跨多个服务的头痛问题，这值得一看。

配置组织级 webhook 需要 org admin 权限——早点确认，别在推广到一半时才发现。另外如果你用的是 GitHub Enterprise Server 而不是 github.com，我会建议先在你的环境里验证 webhook 投递行为一致，再假设它能直接套用。

这些都不难，只是当你正为"零插桩"这件事兴奋时，很容易跳过。早点处理掉，它就是一次性成本：把一个组织级 webhook 指向 Collector，从此组织里每个仓库都被覆盖，包括还不存在的仓库。没有人需要记得去打开什么开关。

## 动手之前先估算规模

这里的测算方法值得走一遍，因为"给所有东西都开 tracing"是一条很好的通往意外账单、或者通往与追踪预算持有人进行一场不愉快对话的捷径。

先扫描组织得到仓库总数，然后立刻把这个数字丢掉。它单独看几乎没有意义。任何规模稍大的组织都拖着一长串休眠、fork、归档或废弃的仓库，它们把总数吹大了，却不产生任何真实的 CI 流量。真正要看的是活跃切片：在真实的一周里有多少仓库有真实的工作流活动，而不是存在多少仓库。

从这里往外推。活跃仓库数乘以每仓库平均运行次数，得到预期的工作流数量。工作流数量乘以每工作流平均 step 数，得到预期的 span 数量。span 数量乘以典型 payload 大小，得到预期的每日数据量。把它和你基础设施目前已经在处理的应用 trace 量对比一下——在多数组织里，CI trace 量相比它只是零头。

这个对比才是重点，而不是我能递给你的某个具体数字。可推广的是方法：衡量真实活动而不是仓库总数，然后带着一个对比进场，而不是一句断言。

## 争取支持

技术搭建是简单的部分。更难的部分是向追踪预算的持有人论证数据量，尤其是在关于那个后端的成本担忧已经四处流传的时候。带着一次真实的容量测算出现，而不是"相信我，它很小"，能把这场对话从拖沓变成五分钟。当对方能看到它和在付的追踪量摆在一起、而且完全不眨眼时，就不需要凭你的话去相信"它很小"。

另外值得记住的是：立一个新的可观测性项目，既是技术问题，也是归属问题。总得有人真正拥有这个 Collector、这个 webhook、以及后续的告警规则。早点理清这些，能省掉三个月后某样东西坏掉、而没人确定该谁 on-call 时的尴尬时刻。

## 为什么这件事值得做

零插桩是这里的全部价值。新仓库在被创建的那一刻就可观测，而不是在有人想起给它加 tracing 的那一刻。而且因为所有数据都以正规的 OTel trace 落地，CI 健康和你应用 trace 坐在同一个工具里，于是一次慢部署和一个慢的下游服务可以被关联起来看，而不是由两个互不沟通的人、在周四之前都不说话地、在两个不同仪表盘上分别调查。

如果你在用 Actions Runner Controller 跑自托管 runner，有一点要说清楚：这不替代 ARC 已经给你的东西，它完全在另一层。ARC 自己的指标告诉你 runner 集群的状态：有多少 pod、autoscaling 有没有跟上、队列积了多深。而这套东西告诉你工作流的状态：某次运行为什么慢、哪些时好时坏、时间到底花在哪。队列深度和队列时长基本上是同一个问题从两个不同视角问出来。两者都值得跑，而不是二选一。

---

*本文覆盖的是采集侧。它没有深入如何在 trace 数据之上构建好的告警——队列时长阈值、flaky 测试检测、以及这些告警在人们开始忽略它们之前能有多吵——那是一个真正独立的问题，大概值得单独一篇。*

---

## 总结

- **把探针放在入口，而不是每个出口。** 组织级 webhook 接一次，覆盖全部现状仓库与未来仓库；逐仓库插桩的成本随组织规模线性增长，而收益依赖每个人的自觉。
- **代价是接受 alpha。** `githubreceiver` 的配置面会变，固定 Collector 版本并把升级当成一次有意识的变更，是这个方案的运维前提。
- **确定性 ID 是关键设计。** 它让 CI 里的独立进程也能挂进同一条 trace，但同时也把哈希规则变成隐式契约，升级时要留意。
- **网络暴露面必须先规划。** Collector 必须有公网端点，共享密钥只是其中一层防线，IP allowlist / WAF / GitHub App 至少要用上一个。
- **用活跃仓库数做容量测算。** 仓库总数会被休眠、fork、归档的仓库严重高估；用"活跃仓库 × 运行数 × step 数 × 体积"这条链去算，再和已有应用 trace 量做对比。
- **它和 ARC 不是替代关系。** ARC 看 runner 集群（pod 数、autoscaling、队列深度），这套东西看工作流（哪次运行慢、为什么慢），两者回答的是同一个队列的两个侧面。
