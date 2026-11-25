# 不改任何 workflow 文件，给 CI 流水线做分布式追踪

> 原文标题：Distributed tracing for CI pipelines without touching a single workflow file
> 原文链接：https://www.cncf.io/blog/2026/10/21/distributed-tracing-for-ci-pipelines-without-touching-a-single-workflow-file-2/
> 发布日期：2026-10-21
> 原文作者：George Sims（Proton.me）

---

## 核心要点

- GitHub 本来就在发 `workflow_run` 和 `workflow_job` 事件；在**组织级**配一个 webhook，用 OTel Collector 的 `githubreceiver` 把它们直接转成 OTLP span，全组织的仓库一次性覆盖。
- 层级是 workflow → job → step；span/trace ID 由 run ID 和 check run ID **确定性哈希**生成，所以 step 内自埋点无需协调即可拼上同一条 trace。
- 配置坑：即使只想要 tracing，`scrapers` 块也必须留一个 dummy 条目，否则校验失败；`githubreceiver` 是 contrib、alpha 组件，要固定 Collector 版本。
- 容量估算的方法比数字重要：丢掉仓库总数，用「一周内真有 workflow 活动的仓库数 × 平均运行数 × 平均 step 数 × 典型 payload」推算，多数组织里 CI trace 量相对应用 trace 只是四舍五入误差。
- 前置条件：Collector 需要公网可达端点（用 IP allowlist 或 WAF 限制到 GitHub 的 webhook 源段）、org admin 权限；GHE Server 需先验证 webhook 行为一致。
- ARC 的 runner 指标与这套 CI trace **不重叠**，一个看 runner 队列，一个看 workflow 内部耗时，两个都要留。

## 导读

组织里的 GitHub Actions 用量在涨，可见性却没跟上：哪些 workflow 慢、哪些 flaky、job 在 runner 上排了多久，GitHub 自带的 insights 只有单仓库视角。这篇文章给出的方案是「不插桩」：不要求任何团队改 workflow 文件，而是在组织级挂一个 webhook，让 OTel Collector 把 GitHub 已经在发的事件转成 trace。作者按「为什么逐仓库插桩不可扩展 → githubreceiver 怎么工作 → 部署前要定的事 → 怎么算容量 → 怎么说服人」推进，最后还划清了它和 ARC 指标的边界。适合正在为 CI 可观测性找方案、但不想推动几十个团队改 YAML 的平台工程师。

---

你大概已经感受过这件事：GitHub Actions 的用量在整个组织里慢慢爬升，而你对它的实际可见性并没有跟上。哪些 workflow 慢？哪些不稳定？job 在 runner 上排了多久才真正开始干活？GitHub 自带的 insights 是按仓库的，而且很浅。没有跨组织的 CI 健康视图，没法按团队或 workflow 类型切片，也没法在情况悄悄变坏时告警。最后总有人问「昨天 CI 为什么跑了四十分钟」，而诚实的回答是「我去那个仓库看一下再回复你」。

那我们就认真把这个修好，而且不需要任何一个团队去碰任何一个 workflow 文件。

## 显而易见的做法扩展不了

直觉上的答案是给每个 workflow 插桩：加一个 tracing step、接上 SDK、在 YAML 里撒满 span。技术上可行。但这意味着每个团队都得主动选择加入，每个新仓库在有人想起来加之前都是盲的，最后你要维护的插桩散落在组织里所有 workflow 文件里。这种做法的扩展性取决于你的组织有多大，而是取决于每个人对一件**不属于他们本职工作**的事能保持多认真。

## 真正的洞察

GitHub 已经知道几乎所有你想知道的东西。每一次 workflow run 以及其中的每个 job 都会发出事件：`workflow_run` 和 `workflow_job`。你不需要让每个仓库自报状态。你只需要在组织层级、在一个地方，去听 GitHub 已经在告诉你的事。

*这就像想统计一整栋公寓楼的用水量，却让每个住户自己上报读数。大多数人会忘。新住户甚至不知道有这回事。更简单的答案是去读街上那一个水表——楼里每一根管子都已经汇到那里，无论住户知不知道它存在。*

## 它实际是怎么工作的

一个带 `githubreceiver` 组件的 [OpenTelemetry Collector](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/githubreceiver) 挂在**单个组织级** GitHub webhook 后面，把进来的 `workflow_run` 和 `workflow_job` 事件直接转成 OTLP span。有件事值得先说清楚：它是一个 contrib 组件，稳定性还在 alpha，所以配置面会变。固定一个具体的 Collector 版本，而不是跟 latest，升级前先扫一眼 changelog——这是廉价的保险，防止某个配置字段在你脚下悄悄换了形状。如果你对 tracing 还不熟，这个映射看一遍就懂：一个 workflow 变成一个外层 span，其中每个 job 是一个子 span，job 里的每个 step 又是它的子 span，于是你拿到的是能真正下钻的东西，而不是一堆平铺的事件。

一个不错的细节：span 和 trace ID 是**确定性**生成的，由 workflow 的 run ID 和每个 job 的 check run ID 哈希得出。如果你以后想从某个 step 内部发出自己的遥测，有工具可以做这件事——它能算出匹配的 ID 并直接挂到同一条 trace 上，完全不需要和 collector 协调。

> 💡 **译注**：为什么「确定性 ID」比「随机 ID」重要得多？OTel 默认的 trace/span ID 是随机生成的，父子关系靠进程内的 context 传递。但 CI 的采集是**旁路**的：recevier 在后端推断整棵 trace 的形状，而 step 内部的 SDK 在 runner 上跑，两边没有任何 context 传递通道。如果 ID 随机，那两批 span 永远拼不到一起，只能靠时间戳勉强关联。确定性哈希把「协调」这件事变成了「计算」：任何知道 run ID 和 check run ID 的进程，都能独立算出同一个 trace ID，于是自埋点变成纯粹的加法而不是集成工作。

下图是这条链路：

{{< figure src="/images/posts/cncf/1639-distributed-tracing-for-ci-pipelines-without-touching-a-single-workflow-file-2/01-ingest.svg"
    caption="组织级 webhook 只配一次：GitHub 把每个 workflow_run / workflow_job 推到 Collector 的 githubreceiver，由它转成 OTLP span 送后端，仓库侧零改动。" >}}

```yaml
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

那个 `scrapers` 块看起来和 tracing 无关，它确实无关——它属于同一个 receiver 提供的另一个 GraphQL/REST 指标功能——但没有至少一个 dummy 条目，配置就过不了校验，即使你只想要 webhook 那一侧。第一次配的时候很容易在这上面丢掉二十分钟。

把 exporter 指向 Tempo、Jaeger、Datadog，或者你们团队已经在付费的任何东西，它就能工作——这正是用 OTLP 而不是某家厂商私有格式的意义所在。后端在这整套配置里确实是最不重要的一个决定。

下图是对应的 span 层级：

{{< figure src="/images/posts/cncf/1639-distributed-tracing-for-ci-pipelines-without-touching-a-single-workflow-file-2/02-span-tree.svg"
    caption="一个 workflow run 是一个根 span，每个 job 是子 span，job 内的每个 step 再往下挂一层；ID 由 run ID / check run ID 确定性哈希，自埋点可以无协调地对齐到同一条 trace。" >}}

## 部署之前

有几件事值得提前定下来，因为光靠配置不会强迫你思考它们。

Collector 需要一个公网可达的端点，GitHub 必须能把 webhook 投递到它，所以要么做 IP allowlist，要么用 WAF 只放行 GitHub 的 webhook 源地址段，而不是把共享密钥当成唯一防线。另外还有一个 GitHub App 选项，如果你不想直接管理共享密钥，值得一看——尤其是当密钥轮转在你们团队已经是个头疼事的时候。

配置组织级 webhook 需要 org admin 权限，早点确认，别在推行到一半才发现。如果你用的是 GitHub Enterprise Server 而不是 github.com，我会建议先在你的环境里验证 webhook 投递行为一致，再假设它可以原样套用。

这些都不难，只是在你为「零插桩」这个点兴奋的时候很容易跳过。早点解决就是一次性成本：把**一个**组织级 webhook 指向 collector，从那一刻起组织里每个仓库都被覆盖，包括还不存在的仓库。没有人需要记得去打开什么开关。

## 动手之前先估算体量

这里值得把实际的方法走一遍，因为「给所有东西都开 tracing」很容易换来一张不受欢迎的账单，或者一场和 tracing 预算负责人之间不受欢迎的对话。

先扫一遍组织的仓库总数，然后立刻把那个数字丢掉。它单独看几乎没有意义。任何有点规模的组织都拖着一条长长的尾巴：休眠的、fork 来的、归档的、被放弃的仓库，它们把总数撑大却不产生任何真实的 CI 流量。真正重要的是**活跃切片**：有多少仓库在一个真实的一周里有过真正的 workflow 活动，而不是有多少仓库存在。

从这里向外推。活跃仓库数乘以每仓库平均运行数，得到预期 workflow 量。workflow 量乘以每 workflow 平均 step 数，得到预期 span 量。span 量乘以典型 payload 大小，得到每天的数据量。把这个数字和你的基础设施目前为应用 trace 处理的量做对比——在多数组织里，CI trace 的量相对它只是个四舍五入的误差。

那个对比才是重点，而不是我能给你的任何具体数字。可以推广的是方法：度量真实活动而不是仓库总数，然后带着一个对比去沟通，而不是一个断言。

## 拿到支持

技术实现是容易的那部分。更难的是向 tracing 预算的负责人论证数据量，尤其是当关于那个后端的成本担忧已经在传的时候。带着一次真正的容量估算出现，而不是「相信我，它很小」，能让这场对话从拖沓变成五分钟。当对方能看见这个量和他们已经在毫不犹豫付费的 tracing 量放在一起，就不必只听你一句「它很小」。

也值得记住：搭一个新的可观测性项目，既是一个所有权问题，也是一个技术问题。得有人真正长期拥有这个 collector、这个 webhook、以及后续的告警规则。早点把这些理清，能省掉三个月后出问题、没人确定该谁 on-call 的那个尴尬时刻。

## 为什么值得做

零插桩这部分就是全部价值所在。新仓库在创建的那一刻就可观测，而不是在有人想起来给它加 tracing 的那一刻。而且因为所有东西都以正规的 OTel trace 落地，CI 健康和你应用 trace 坐在同一个工具里，于是一次慢部署和一个慢的下游服务可以被关联起来分析，而不是由两个互不沟通的人在两块不同的看板上分别调查、直到周四才对上话。

如果你在 Actions Runner Controller 上跑自托管 runner，需要说清楚一点：这并不取代 ARC 已经提供的东西，它坐在完全不同的层上。ARC 自己的指标告诉你 runner 集群的状态：有多少 Pod、自动扩缩容有没有跟上、队列有多深。这个方案告诉你 workflow 的状态：某次运行为什么慢、哪些不稳定、时间到底花在哪。队列深度和队列时间实际上是同一个问题从两个视点问出来的。两个都值得跑，而不是二选一。

---

*这篇讲的是采集侧。它没有涉及如何在 trace 数据之上构建好的告警——那是队列时间阈值、flaky 测试检测，以及这些告警在人们开始忽略它们之前会变得多吵，那确实是一个独立的问题，大概值得单独写一篇。*

---

## 总结

- **在组织级采集，而不是仓库级插桩**。一个 webhook + 一个 receiver 就覆盖全部现有和未来的仓库，这是唯一能随组织规模扩展、又不依赖每个团队自觉做法的路径。
- **alpha 组件要固定版本**。`githubreceiver` 的配置面还会变，跟 latest 等于把升级变成随机故障；`scrapers` 必须留 dummy 条目这个坑也属于同一类。
- **确定性 ID 是可组合性的关键**。因为 span/trace ID 由 run ID 和 check run ID 哈希得出，团队可以在 step 里自埋点并直接挂到同一条 trace 上，不需要 collector 配合。
- **容量沟通用方法不用数字**。仓库总数没有意义，活跃仓库 × 运行数 × step 数 × payload 才有；落到「相对现有应用 trace 占比」这个对比上，采购讨论会快得多。
- **和 ARC 指标是互补而非替代**。ARC 回答「runner 集群健康吗、队列深不深」，CI trace 回答「这次运行为什么慢、时间花在哪一步」。
- **安全前置项别后置**。公网端点必然存在，IP allowlist / WAF 限到 GitHub 源段、org admin 权限、GHE Server 的投递行为验证，都该在推行前确认。
