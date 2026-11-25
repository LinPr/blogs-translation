# 唯快不破：优化 Kyverno 的性能

> 原文标题：The need for speed: optimizing Kyverno’s performance
> 原文链接：https://www.cncf.io/blog/2024/02/09/the-need-for-speed-optimizing-kyvernos-performance/
> 发布日期：2024-02-09

---

## 核心要点

- 用 17 条 Pod Security 策略压测拒绝路径，Kyverno 1.10 在 **100 vus / 1000 次迭代**下平均延迟 **430.43ms**、p95 **782.91ms**、最大 **2.07s**。
- pprof 火焰图定位到两个热点：**预条件检查时反复把 Context 做 JSON marshal/unmarshal**，以及**每个请求都新建一个 JMESPath 解释器**并为其分配大函数表。
- goroutine profile 显示每次压测 goroutine 涨到 **4000**，此后仅以**每秒 20 个**的速度回落，内存尖峰的来源是**每个 Event 都创建一个 goroutine 的 EventBroadcaster**。
- 四处修改后（Context 改用内存 map、换用 jsoniter、自研 Event Watcher、重构匹配顺序与 webhook 配置），同等负载下平均与 p95 延迟**改善约 8 倍**，100 vus 平均降到 **64.34ms**。
- 改动最初进入 Nirmata 企业版 N4K v1.10，随后**全部回馈到上游 OSS**，随 **v1.12** 发布。
- 性能已纳入 GitHub Actions + k6 的自动化回归：每轮改动都跑不合规 Pod、mutate 策略和 generate 策略三类场景。

## 导读

这是一篇典型的「先用数据找到瓶颈、再逐项改掉、最后用同一套压测证明收益」的性能工程复盘。起点是一个真实客户场景：把 Pod Security Policies 换成 Kyverno 策略后，大集群在高负载下延迟急剧恶化，加 CPU 和内存只能短暂缓解。作者用 k6 复现负载、用 pprof 定位热点，最终把问题收敛到三处——Context 的 JSON 序列化、JMESPath 解释器的重复构造，以及 client-go 默认 EventBroadcaster 的 goroutine 泄漏式增长。文中的压测数字和火焰图结论都可以直接对照，是理解「准入控制器性能该看哪些指标」的好样本。

---

## 关于 Kyverno

Kyverno 是一个为 Kubernetes 与云原生工作负载设计的策略引擎。策略可以像 Kubernetes 资源一样管理，编写策略不需要学习新语言。策略报告与例外同样是 Kubernetes 资源。这种方式让你可以用 `kubectl`、git、kustomize 这类熟悉的工具来管理策略和结果。Kyverno 策略可以校验（validate）、变更（mutate）、生成（generate）和清理 Kubernetes 资源，还可以验证镜像签名与制品以帮助保护软件供应链。Kyverno CLI 可用于在 CI/CD 管道中测试策略、校验资源。

由于 Kyverno 以准入控制器（admission controller）的身份运行，它必须非常安全、高度可扩展且可靠——高延迟或其他性能问题会影响集群运转。本文将详述在客户与社区帮助下我们对 Kyverno 做出的一些关键性能改进，以及我们如何为每个新版本做负载与性能测试。

## 之前的性能

一家大型跨国电商公司找到 Nirmata 团队，他们正在用 Kyverno 策略替换 Pod Security Policies。他们运营着世界上最大的若干集群，对负载与性能有极其严苛的要求。Kyverno 在正常条件下工作良好，但在高负载下表现很差。增加内存和 CPU 资源有点帮助，但一旦施加更大负载，性能很快又会退化。

大约同一时间，一家领先汽车公司的平台团队也在评估 Kyverno，其中一位工程师贡献了他们用 K6 做负载测试的方法。这个负载测试工具允许用 JavaScript 编写 API 测试。

团队模拟真实世界场景，评估系统在不同压力水平下的行为。这套方法论提供了关于 Kyverno 可扩展性的宝贵洞察，暴露出性能阈值与需要处理的潜在痛点。负载测试阶段成为确保 Kyverno 在处理不同工作负载时保持健壮的关键环节。

K6 有多种 executor，其中最流行的是 *shared-iterations*。这种 executor 会创建一批称为*虚拟用户*（virtual users）的并发连接，然后把总迭代次数分配给这些虚拟用户。

我们构造了一个测试：安装 Kyverno 策略，用 17 条策略强制执行 Kubernetes pod security standards；然后编写一个不合规 Pod 的测试，测量 Kyverno 拒绝该准入请求需要多长时间。

在 Kyverno 1.10 上，用 25 vus、250 次迭代运行上述测试，我们最初得到如下结果：

```
http_req_duration..........: avg=127.95ms min=65.63ms med=124.75ms max=245.33ms p(90)=177.64ms p(95)=190.64ms
```

**25 vus、500 次迭代：**

```
http_req_duration..........: avg=116.47ms min=60.68ms med=111.5ms  max=284.21ms p(90)=158.41ms p(95)=175.03ms
```

**25 vus、1000 次迭代：**

```
http_req_duration..........: avg=110.36ms min=55.69ms med=105.11ms max=292.46ms p(90)=146.54ms p(95)=161.88ms
```

**50 vus、1000 次迭代：**

```
http_req_duration..........: avg=222.59ms min=54.26ms med=211.25ms max=497ms    p(90)=326.33ms p(95)=351.39ms
```

**100 vus、1000 次迭代：**

```
http_req_duration..........: avg=430.43ms min=98.94ms med=382.43ms max=2.07s   p(90)=652.73ms p(95)=782.91ms
```

## 用 Golang 的 pprof 做性能剖析

为了更深入了解 Kyverno 的性能瓶颈，团队动用了 Golang 中强大的 pprof 工具。对应用做性能剖析，得以全面分析 CPU 与内存使用情况，帮助识别出需要关注的要害区域。

这种数据驱动的方法在引导性能优化方向上起到了关键作用，让团队能够就「把力气花在哪里收益最大」做出有依据的决定。

在 Kyverno 中启用 pprof 并生成火焰图之后，我们得到如下结果：

从图中可以清楚看到，检查预条件（preconditions）和拷贝 JSON 占用了大量时间。

{{< figure src="/images/posts/cncf/707-the-need-for-speed-optimizing-kyvernos-performance/01-admission-path.svg"
    caption="Kyverno 准入链路上的四个阶段：策略匹配早于变量求值，而 pprof 显示真正的开销集中在后者——Context 的 JSON 往返与解释器构造。" >}}

进一步排查后发现，它使用内部的「Context」来存储关于请求规则与流程变量的信息。这个 Context 以 JSON 结构存储，因此每次查询都需要一次 marshal 和 unmarshal 操作。

我们还发现，每个请求都会新建一个 JMESPath 解释器，而该解释器会为自定义 JMESPath filter 分配一张很大的函数表——这是浪费，因为这些东西在应用整个生命周期内都不会变化。

最后，我们还观察了 goroutine profile：每次做测试，它都会涨到 4000 个 goroutine，然后以每秒 20 个的迟缓速度回落。这造成了内存尖峰。进一步排查后，问题看起来来自 EventBroadcaster——它为每个 Event 都创建一个 goroutine。

## 做了哪些修改

我们做了一系列修改来提升 Kyverno 的整体性能。这些改动记录在 [issue #8260](https://github.com/kyverno/kyverno/issues/8260) 中，主要几项如下：

### 用内存中的 Golang map 承载 Context

一项重要的增强是把原本用于存储 context 的 JSON 结构替换为内存中的 Golang map。原先的做法涉及反复的 marshal 与 unmarshal，带来了不必要的开销。采用内存 map 后，Kyverno 减少了这些操作，得到一个更高效、性能更好的 context 管理系统。

### 引入 jsoniter

意识到需要更优的 JSON 处理方式后，团队从标准 Golang 库切换到 jsoniter。这个轻量且高性能的 JSON 库被证明是一个有战略意义的选择，显著提升了 Kyverno 内部与 JSON 相关操作的效率。采用 jsoniter 使涉及 JSON 结构的任务执行更为顺畅。

### 优化事件生成

在提升 Kubernetes 集群事件处理效率的过程中，我们遇到了 client-go 默认 EventBroadcaster 的一个瓶颈：为每个事件创建一个 goroutine，导致内存尖峰与控制器频繁关闭，破坏了应用的稳定性。

为了应对这个挑战，我们选择定制方案：用 client-go 实现了一个量身定制的 Watcher 函数。这一做法让我们对事件的创建与处理有了更强的控制力，从而绕开了 goroutine 过度生成带来的问题。

结果相当具有颠覆性——优化后的事件处理方案缓解了内存尖峰，消除了控制器关闭，提升了 Kubernetes 环境的整体稳定性与可靠性。这段历程说明了为具体 Kubernetes 需求定制方案的重要性，也展示了设计良好的 Watcher 函数在动态编排领域的影响。

### 优化策略匹配

Kyverno 维护一份策略的内存缓存，并把它们与每个进入的准入请求做匹配。一个优化点是重构匹配逻辑：先执行更简单的比较，把更复杂的 match 或 exclude 检查推迟。这减少了每个请求的耗时；虽然对单个请求而言只是很小的量，但在高负载下这部分处理时间会累积起来。

### 优化 webhook 配置

Kyverno 会自动管理 webhook 配置，以告知 Kubernetes API 哪些 API 请求应当被转发过来。webhook 配置按策略维护、粒度很细，以减少 Kyverno 需要处理的请求数量。我们做的一项优化是：把策略规则中的准入操作（例如 CREATE、UPDATE、DELETE 或 CONNECT）配置并传播到 webhook 配置上。这样一来，如果某条策略规则只应作用于 CREATE 和 UPDATE，那么 DELETE 或 CONNECT 时就不必调用 Kyverno。

## 当前的性能

这些改动叠加起来，让 Kyverno 的整体性能有了实质提升。指标与基准测试显示响应时间显著下降、资源消耗减少、系统稳定性提升。对 context 存储、JSON 处理和 EventBroadcaster 的优化，共同造就了一个响应更快、更可靠的 Kyverno，为终端用户和管理员带来了更好的体验。

```
http_req_duration..........: avg=15.52ms  min=6.87ms  med=15ms    max=36.81ms  p(90)=22.84ms  p(95)=25ms
```

如你所见，平均延迟与 p95 延迟都改善了将近 8 倍。此外，由于我们解决了 OOMKill 问题，更高迭代次数下也能得到稳定的性能结果。

```
http_req_duration..........: avg=15.41ms  min=6.37ms  med=14.98ms max=31.02ms  p(90)=21.44ms  p(95)=23.4ms
```

**25 vus、1000 次迭代：**

```
http_req_duration..........: avg=16.77ms  min=6.81ms  med=16.02ms max=47.92ms  p(90)=24.04ms  p(95)=26.61ms
```

**50 vus、1000 次迭代：**

```
http_req_duration..........: avg=31.39ms  min=7.16ms  med=28.83ms max=96.98ms  p(90)=49.58ms  p(95)=57.7ms
```

**100 vus、1000 次迭代：**

```
http_req_duration..........: avg=64.34ms  min=13.06ms med=51.61ms max=236.42ms p(90)=120.99ms p(95)=160.19ms
```

把平均请求延迟画成图，得到：

{{< figure src="/images/posts/cncf/707-the-need-for-speed-optimizing-kyvernos-performance/02-before-after.svg"
    caption="同一套 k6 压测下的前后对比：100 vus / 1000 次迭代时平均延迟从 430.43ms 降到 64.34ms，p95 从 782.91ms 降到 160.19ms。" >}}

从结果可以看出，即使在高负载下，Kyverno 的平均处理时间也远低于 100 毫秒。

## 自动化测试

认识到保持性能收益的重要性，Kyverno 团队建立了健全的自动化测试流程。这些自动化测试确保未来任何代码改动、更新或新增都会经过充分的性能验证。通过把测试流程自动化，团队建立了一种主动识别和应对潜在性能回归的机制，保证了已取得的性能改进能够长期保持。

我们的 GitHub Actions workflow 中包含一个自定义 K6 脚本，它会部署故意违反 Kubernetes Pod Security Policies（PSPs）的 Pod。这些「坏」Pod 会撞上 Kyverno 的策略，触发策略求值与执行。通过调整并发 Pod 的数量，我们观察 Kyverno 如何扩展，确保它在处理大规模部署时仍然有效。

但测试不止于此。我们不仅编写做简单校验的测试，还编写深入 Kyverno 各项能力的测试。我们运行额外场景来测试变更类（mutating）策略：K6 部署带有特定属性的 Pod，触发那些会修改资源配置的 Kyverno 策略，以此确保变更流程顺畅并观察它对性能的影响。我们也评估策略生成（generate）：模拟 Kyverno 基于预定义模板自动生成资源相关策略的场景，由 K6 检验这种动态策略生成的效率与准确性。

这套以 K6 驱动的做法有多方面收益：

- **尽早发现可扩展性问题**：我们在性能瓶颈影响生产环境之前就抓住它，保证 Kyverno 的使用体验顺畅可靠。
- **对 Kyverno 的健壮性有信心**：严格的测试让人相信 Kyverno 能够从容、高效地应对大规模部署。
- **持续改进**：K6 的数据会进入我们的 CI/CD 管道，使我们能持续打磨和优化 Kyverno 的性能。

通过把 K6 与 GitHub Actions 集成，我们让 Kyverno 能够从容扩展，并有信心处理复杂的策略执行场景。这种主动的方式确保即使基础设施持续增长与演进，我们的 Kubernetes 环境也保持安全与合规。

## 结论

总而言之，Kyverno 在性能优化上的历程展现了该项目为 Kubernetes 策略管理交付高性能、可靠解决方案的投入。我们感谢客户与社区的支持和帮助。

除了统一的治理方案之外，Nirmata 还提供 [Kyverno 的企业发行版（名为 N4K）](https://nirmata.com/kyverno-enterprise/)，为 Kyverno 与 Kubernetes 版本提供长期支持、针对 CVE 与关键修复的 SLA，以及企业所需的 7×24 支持——因为 Kyverno 已成为生产环境中的关键组件。

这些改动最初实现在 N4K v1.10 中，现在已全部回馈给上游 OSS 发行版，将在即将发布的 v1.12 中提供！

所面对的挑战、剖析过程中获得的洞察，以及实施的一系列策略性改动，共同促成了 Kyverno 的演进。随着项目继续扩展，这些经验都是宝贵的教训，塑造着我们在 CNCF 生态内持续提供安全高效策略引擎的承诺。

如果你还没试过 Kyverno，可以从 [https://kyverno.io](https://kyverno.io/) 开始。

如果你想轻松地跨集群管理策略与治理，可以看看 Nirmata 在构建的东西：<https://nirmata.com/>。

> 💡 **译注**：为什么「少一次 JSON marshal」能换来 8 倍延迟改善？准入控制器处在每个写请求的关键路径上——Kubernetes 会同步等待它的响应，这段时间直接叠加到 `kubectl apply`、控制器建 Pod、Deployment 滚动更新的耗时里。单次请求省下 100 微秒看似微不足道，但 (1) 一个 Context 里通常要往返序列化多次，(2) 高并发下 CPU 时间是被抢占的资源，序列化越多排队越长，(3) 分配的对象越多，Go 的 GC 压力越大，延迟分布长尾就越严重——文中 p(95) 从 782ms 降到 160ms，长尾改善幅度比平均值更能说明这一点。同理，EventBroadcaster 为每个 Event 起一个 goroutine 之所以致命，不是因为单个 goroutine 贵，而是它把「事件数量」变成了内存占用的线性函数，碰上集群抖动期事件暴增就会直接 OOMKill——对一个准入控制器来说，被杀掉意味着整个集群的写操作都被卡住。

---

## 总结

- **问题出在热路径上的重复工作**，而不是算法复杂度：Context 反复 JSON 序列化、每个请求重建 JMESPath 解释器、每个 Event 起一个 goroutine，三处都是「本可以只做一次或根本不必做」的开销。
- **先量化再动手**：k6 的 `shared-iterations` + 17 条 Pod Security 策略复现出 100 vus 下 430ms 的平均延迟，之后所有优化都用同一套压测对比，才有「约 8 倍」这个可核对的结论。
- **pprof 与 goroutine profile 要一起看**：火焰图给出 CPU 热点，goroutine profile 才能解释「内存为什么涨」——文中的 OOMKill 问题就属于后者。
- **webhook 配置本身就是一层优化**：把策略规则里的 operation（CREATE/UPDATE/DELETE/CONNECT）传播到 webhook 配置，等于在 API Server 侧就过滤掉了大部分请求，比在 Kyverno 内部再判断要省得多。
- **性能收益需要靠 CI 守住**：改进落地后如果不做自动化回归，很容易被后续 PR 悄悄吃掉；文中把 k6 挂进 GitHub Actions，并覆盖 validate / mutate / generate 三类场景。
- **采用者要注意版本**：优化最早进 N4K v1.10，OSS 侧要等 v1.12；如果你的集群曾出现 Kyverno 控制器反复重启，升级前值得先核对 goroutine 与内存曲线。
