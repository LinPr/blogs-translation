# 用 Istio 管理高流量服务

> 原文标题：Using Istio to manage high-traffic services
> 原文链接：https://www.cncf.io/blog/2026/01/06/using-istio-to-manage-high-traffic-services/
> 发布日期：2026-01-06
> 原文作者：Ihyeok Song（STCLab SRE 团队）

---

## 核心要点

- STCLab 的 SaaS 平台要扛住**数百万并发连接**并实时识别恶意 bot，Istio 在其中承担的是控制面角色：每一份 VirtualService、DestinationRule、AuthorizationPolicy 最终都被翻译成 Envoy 的原生配置。
- 流量过 AWS NLB 后源 IP 会丢，他们用 EnvoyFilter 开启 **Proxy Protocol** 找回真实客户端 IP；安全敏感场景优先读 `X-Envoy-External-Address` 而不是 `X-Forwarded-For`，因为前者由 Envoy 自己写入、外部无法伪造。
- 内网 API（如 Swagger 文档）用 AuthorizationPolicy 的 `DENY` + `notRemoteIpBlocks` 做成白名单，只允许办公网 IP 访问。
- 队列状态存在内存里的租户平台必须落到同一后端：他们用**查询参数显式路由**（客户端带 sticky 参数），一致性要求不高的辅助服务才用 **Consistent Hash** 按 `tenant_id` 自动分流。
- Outlier Detection 的阈值是「连续 5 次 5xx 就摘除、最少隔离 30 秒、最多摘 50%」，实测一次 crash loop 的 Pod 在 **50 秒内**被移出轮转，零人工介入。
- 长连接网关的硬性约束是 `terminationGracePeriodSeconds`（660s）必须大于 `terminationDrainDuration`（600s）；配上 `EXIT_ON_ZERO_ACTIVE_CONNECTIONS` 后，滚动更新期间连接零丢失。

## 导读

这不是一篇 Istio 功能巡礼，而是一份「哪些能力真在生产里用上了」的清单。作者来自韩国的 STCLab SRE 团队，他们的业务是实时流量控制与 bot 缓解，规模和时延要求都很苛刻。文章围绕五个具体问题展开：源 IP 怎么保住、内网接口怎么锁住、有状态租户怎么粘住、坏 Pod 怎么自动摘掉、十分钟的长连接怎么优雅关闭。每一项都给了取舍理由和可量化的结果，末尾还附了三条踩坑提醒——尤其是 Envoy 的指标基数能把 Prometheus 压垮这一条，值得在做 Istio 落地规划时提前算进去。

---

在 [STCLab](https://cloud.stclab.com)，我们运营着需要实时流量控制和 bot 缓解的高流量 SaaS 平台。要处理数百万并发连接并实时识别恶意 bot，基础设施的稳定性必须过硬。为此，我们依赖 [**Istio**](https://istio.io)。

Istio 的功能生态非常庞大，但本文只聚焦其中少数几项在生产环境里被证明最关键的能力。无论你正在评估是否采用 Istio，还是在寻找实际的用例，希望这些挑选出来的经验能成为有用的参考。

## 为什么选 Istio

Istio 以控制面的形式运作，管理着与你的容器一起部署的 Envoy 代理。每一份 Istio 配置（VirtualService、DestinationRule、AuthorizationPolicy）都会被翻译成 Envoy 的原生配置。

这一点重要，原因有两个：Istio 的抽象能优雅地覆盖大多数场景；而当抽象不够用时，EnvoyFilter 提供了直达 Envoy 能力的通道。我们在整个基础设施里两者都用。

## 用 Proxy Protocol 保住真实客户端 IP

对我们的 bot 缓解平台来说，准确的客户端 IP 就是一切。没有它，bot 检测的准确率会显著下降。

问题在于：流量经过 AWS NLB 之后，原始的客户端 IP 就丢了。我们通过 EnvoyFilter 启用 Proxy Protocol 解决了这个问题：

下图是入口链路上源 IP 传递的位置：

{{< figure src="/images/posts/cncf/1381-using-istio-to-manage-high-traffic-services/01-traffic-path.svg"
    caption="源 IP 在 AWS NLB 之后就不可见了，因此由 NLB 在 TCP 连接前面加一段 PROXY protocol 头，把原始地址带给后面的 Envoy 网关。" >}}

**说明：** 想深入了解源 IP 保留与网络拓扑配置，我们强烈推荐参考 Istio 官方博客的这篇文章：[Configuring Gateway Network Topology](https://istio.io/latest/blog/2020/show-source-ip/)。

对于安全敏感的操作，我们还优先使用 `X-Envoy-External-Address` 而不是 `X-Forwarded-For`。与 XFF 不同，这个头由 Envoy 自己写入，外部客户端无法伪造。

## 基于 IP 的访问控制

像 Swagger 文档这类内部 API 需要保护起来。我们用 AuthorizationPolicy 把访问限制在办公网 IP：

使用 `DENY` 动作配合 `notRemoteIpBlocks`，就形成了一个白名单：只有被显式允许的 IP 才能访问。简单且有效。

> 💡 **译注**：这里为什么用 `DENY` + `notRemoteIpBlocks` 而不是 `ALLOW` + `remoteIpBlocks`？两者语义等价，但排障时的可观测性不同：Istio 的 `ALLOW` 规则一旦存在，就会把其他所有隐式放行的路径一并收紧（同一 workload 上多条规则是「或」关系，但一旦出现 ALLOW 就默认拒绝），极易误伤健康检查等旁路流量；而 `DENY` 只在命中条件时拒绝，未命中的流量保持原有策略不变，因此更适合「在已有策略之上再加一道网段围栏」这种增量加固。代价是它只挡 IP，不表达「这个接口只给这类人」的业务语义——真正的鉴权仍要落在应用层。

## 基于查询参数的路由

我们的内部流量管理平台把队列状态保存在内存中。每个租户的请求必须打到同一个后端实例，才能维持一致性。

我们用查询参数实现了显式路由：

**为什么选这个方案而不是自动哈希：**

这需要与应用团队协同。客户端通过 sticky 参数指定自己要去哪个实例，由此获得：

- **确定性路由：** 客户端清楚地知道是哪个实例在处理自己的请求
- **调试隔离：** 把有问题的租户路由到指定实例上单独排查
- **平滑迁移：** 维护期间可以在实例之间搬移租户

**备选方案：一致性哈希（Consistent Hash）**

对于没有严格一致性要求的服务，我们使用 Consistent Hash：

这会把带同样 `tenant_id` 的请求自动路由到同一个后端。我们的虚拟等候室平台，核心队列服务用显式路由，辅助服务用 Consistent Hash。

## 用 Outlier Detection 做自动故障隔离

单个不健康的 Pod 就能拖垮整个服务。我们用 Outlier Detection 自动摘除出故障的实例：

**工作方式：**

- 连续 5 次 5xx 响应后摘除该 Pod
- 被摘除的 Pod 至少隔离 30 秒
- 最多摘除 50% 的 Pod（可用性保护）

**真实效果：** 最近一次发布问题中，一个 Pod 进入了 crash loop，Outlier Detection 在 50 秒内把它移出了轮转。流量切到健康 Pod 上，全程零人工干预。

> 💡 **译注**：`maxEjectionPercent: 50` 这个上限是保命开关，不是可调参数。如果把它设成 100%，一个集群级别的故障（比如所有 Pod 同时依赖的下游超时）会让 Envoy 把所有实例都判定为异常并全部摘除，服务从「部分降级」直接变成「完全不可用」——这比放着一部分坏实例继续转发要糟糕得多。因此 Outlier Detection 的定位始终是「吃掉个别坏实例」，而不是「兜住系统性故障」，后者要靠重试预算和熔断来分层处理。

## 长连接场景的优雅关闭

我们的网关要处理持续十分钟以上的连接。发布时如果直接掐断，测试就会失败。

关键规则是：`terminationGracePeriodSeconds` 必须大于 `terminationDrainDuration`。

**关闭时序：**

1. Pod 收到终止信号
2. Envoy 停止接受新连接，健康检查开始失败
3. 已有连接继续可用，最长持续 `terminationDrainDuration`（600s）
4. 启用 `EXIT_ON_ZERO_ACTIVE_CONNECTIONS` 后，如果连接很快排空，Pod 会提前退出
5. Kubernetes 在 `terminationGracePeriodSeconds`（660s）之后发送 SIGKILL

下图把这五个阶段放在同一条时间轴上：

{{< figure src="/images/posts/cncf/1381-using-istio-to-manage-high-traffic-services/02-shutdown.svg"
    caption="优雅关闭时序：两个超时的关系必须留出 60 秒余量，否则 SIGKILL 会在 Envoy 还在排空连接时就把进程杀掉，之前的所有等待都白费。" >}}

结果是：

- 发布期间零连接丢失
- 滚动更新期间的负载测试能正常跑完

## 生产环境的关键经验

以下是在用 Istio 扩展规模时值得记住的几条运维建议：

- **从简开始：** 不要第一天就把所有功能都打开。只有当业务收益能撑起技术成本时，才引入 mTLS、tracing 这类复杂度。
- **盯住指标基数（cardinality）：** Envoy 会产生海量遥测数据，足以把 Prometheus 压垮。把配置调成只采集真正重要的指标。
- **谨慎对待 EnvoyFilter：** 它能释放很强的能力，但升级时非常脆弱。严格的文档记录与兼容性测试没有商量余地。

## 结论

Istio 有学习曲线，但对于我们的高流量平台来说，它提供的控制力值得这份投入。我们分享的这些能力——用 Proxy Protocol 拿客户端 IP、用 AuthorizationPolicy 做访问控制、灵活的路由策略、用 Outlier Detection 提升韧性、以及优雅关闭的协同——已经成为我们基础设施中不可或缺的部分。

如果你运行的服务对流量管理、安全性和可靠性有要求，Istio 值得一试。

---

## 总结

- **Istio 的价值在「翻译层」而非「功能清单」**：它的抽象覆盖八成场景，剩下两成交给 EnvoyFilter；但 EnvoyFilter 是升级时的脆弱点，原文明确说要靠严格文档和兼容性测试兜住，别把它当成常规手段。
- **源 IP 是 bot 检测的前置条件**：丢了真实 IP，后面的检测模型再准也没用；安全判定要读 `X-Envoy-External-Address` 而不是 XFF，因为前者只能由 Envoy 写入。
- **粘性路由要选对粒度**：显式参数路由换来确定性和可调试性，代价是要客户端配合；Consistent Hash 零改造，但节点增减时会重新分布，只适合没有严格一致性要求的服务。
- **两个超时的关系是硬约束**：`terminationGracePeriodSeconds` > `terminationDrainDuration`，并且要留余量；`EXIT_ON_ZERO_ACTIVE_CONNECTIONS` 只是提前退出的优化，不能替代这个不等式。
- **最容易低估的成本是遥测**：Envoy 的指标基数会直接压垮 Prometheus，这应该在规划阶段就按「只采关键指标」来设计，而不是等出问题再删。
- 一句话概括：Istio 在高流量场景的收益，主要来自它能对一个请求的每一个环节（源地址、准入、落点、摘除、退出）都提供可编程的控制点。
