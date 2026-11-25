# 复测 Linkerd 与 Istio：2021 年版

> 原文标题：Benchmarking Linkerd and Istio: 2021 redux
> 原文链接：https://www.cncf.io/blog/2021/12/17/benchmarking-linkerd-and-istio-2021-redux/
> 发布日期：2021-12-17
> 原文作者：William Morgan

---

## 核心要点

- 即便 Linkerd 2.11 引入了 authorization policy 这一可能影响性能的大特性，在 2,000 RPS 下 Linkerd 中位延迟只增加 6ms（基线 6ms），Istio 增加 17ms；最大延迟 Linkerd 增加 42ms，Istio 增加约 350ms，约为 8 倍。
- 数据面资源差距同样明显：Linkerd proxy 最大内存平均 26.3mb，Istio 的 Envoy proxy 为 156.2mb（约 6 倍）；最大 proxy CPU 时间分别是 36ms 与 67ms（Istio 多约 85%）。
- 控制面在 2,000 RPS 下 Istio 平均占用 597mb 内存、5 秒 CPU，Linkerd 为 365mb 与 212ms——CPU 相差一个数量级以上。
- 与 6 个月前的 2.10.1 对比，Linkerd 中位延迟在每一档负载下还降低了 3ms；但数据面反而变重了（最大 CPU 从 11ms 升到 36ms，最大内存从 18mb 升到 26mb），主因是 proxy 切换到 jemalloc 分配器。
- 差距的根源是 Linkerd2-proxy 这个 Rust 写的专用「微代理」，而选它的初衷其实是运维负担而非性能：用 Envoy 就得先成为 Envoy 运维专家。

## 导读

这篇文章回答的是「Linkerd 加了一套授权策略之后，还比 Istio 快多少、省多少」。作者用同一套 Kinvolk 开源的 benchmark harness，在 Equinix Metal 裸机上以 20 / 200 / 2,000 RPS 三档持续压测 Linkerd 2.11.1 与 Istio 1.12.0，测的是客户端视角的延迟与水军式的资源占用，而不是 proxy 内部计时。结论是差距没有被新特性吃掉：最大负载下数据面内存约为 Istio 的 1/6、CPU 为 55%，额外中位延迟为 1/3、额外最大延迟为 1/8。读完你会知道这些数字该怎么读（它们是相对值而非绝对值）、为什么 Linkerd 能省下这些开销，以及这套测试方法在什么条件下才可信。

---

今年早些时候，我们发布过 [Linkerd vs Istio 基准测试](https://linkerd.io/2021/05/27/linkerd-vs-istio-benchmarks/)，在多个负载档位上比较了两种 service mesh 在同一个简单微服务应用上的性能与资源消耗。借助一套开源的 benchmark harness，我们当时展示了 Linkerd 显著快于 Istio，同时数据面内存与 CPU 消耗低一个数量级。

随着 [Linkerd 2.11 中 authorization policy](https://linkerd.io/2021/09/30/announcing-linkerd-2.11/) 的发布，我们想重新评估 Linkerd 的性能。毕竟这是该项目的一个重要新特性，可能带来性能影响。最新版本的 Linkerd 表现如何？

为了弄清楚，我们用两个项目的最新版本重跑了基准测试。结果说明：**即便加上了 policy，Linkerd 依然显著快于 Istio，而系统资源消耗只占后者的一小部分。** 在我们测试的最高负载档位上，Linkerd 引入的额外尾延迟比 Istio 少将近一个数量级。

下面展开讲。

## 背景

2019 年，Kinvolk 公布了[比较 Linkerd 与 Istio 的公开基准数据](https://linkerd.io/2019/05/18/linkerd-benchmarks/)。这项工作不仅说明 Linkerd 显著更快更轻，还产出了一套[开源 service mesh 基准测试 harness](https://github.com/kinvolk/service-mesh-benchmark)，让任何人都能复现结果。这套 harness 模拟「真实场景」：向一个简单微服务应用持续施压，同时使用 gRPC 与 HTTP 调用，并以内存、CPU 消耗以及增加的延迟来衡量使用 service mesh 的成本。关键在于，延迟是从客户端视角测量的，给出的是用户可感知的数字，而不是 proxy 内部计时。

今年早些时候，我们[针对 Linkerd 2.10 与 Istio 1.10.0 重做了这组对比](https://linkerd.io/2021/05/27/linkerd-vs-istio-benchmarks/)，显示 Linkerd 依然显著更快，且数据面内存与 CPU 消耗低一个数量级。

此后两个项目都发布了新版本，其中最值得注意的是 [Linkerd 2.11 引入 authorization policy](https://linkerd.io/2021/09/30/announcing-linkerd-2.11/)——这是该项目的一个重要新特性，可能带来性能影响。

## 实验设置

在这些实验中，我们把同一套 Kinvolk 基准测试套件应用到两个项目的最新稳定版上：Linkerd 2.11.1（默认安装）与 Istio 1.12.0（「minimal」配置）。我们在一个 Kubernetes v1.21.4 集群上运行 benchmark harness，使用该 harness 所用的 Lokomotive Kubernetes 发行版，跑在 [Equinix Metal](https://www.equinix.com/) 慷慨提供给 CNCF 项目的裸金属硬件上。

从之前的工作中我们已知，最重要的第一步是找到一个能给出**一致**延迟结果的环境。云环境的表现会在不同时刻剧烈变化，网络方面尤其如此。而这对这类对比实验是**关键**：基线延迟的方差会降低结果质量。

我们的设置与早先实验保持一致：所有代码都跑在 [Equinix Metal `dfw2` 数据中心](https://metal.equinix.com/developers/docs/locations/facilities/#core-sites)，这里再次给出了我们所找到的最低方差表现。集群由 6 个 `s3.xlarge.x86` 配置的工作节点（Intel Xeon 4214，24 个物理核 @ 2.2GHz，192GB 内存）组成，基准应用跑在上面；另加 1 个同配置的负载生成节点，再加 1 个 c2.medium.x86 配置的 K8s master 节点。

与之前一样，我们在 20 RPS、200 RPS 和 2,000 RPS 三档上评估两种 service mesh。每一档我们都跑了多轮独立的 10 分钟持续负载，分别对应 Linkerd、Istio 以及不加 service mesh 的基线场景。每轮之间会重新安装所有 benchmark 与 mesh 资源。20 与 200 RPS 的档位各跑 8 轮，并按最大基线延迟丢弃最差的 3 轮。2,000 RPS 档位受时间限制跑了 7 轮，对 Istio 与 Linkerd 各自手工丢弃了最大延迟最差的那一轮。（我们的[原始数据](https://docs.google.com/spreadsheets/d/1dUxCCreoJBenuxbuXMhu9XS2RLVsNAxxd4veHvBIm2c/edit#gid=1648960077)可以查阅。）

有一点需要强调：Kinvolk 框架[以非常特定的方式测量 service mesh 的行为](https://linkerd.io/2021/05/27/linkerd-vs-istio-benchmarks/#experiment-setup)，我们没有对该框架做任何修改。另外要注意，这套基准测试给出的数字是 service mesh **和** harness 及其环境共同作用的结果。换句话说，它们不是绝对分数，而是相对分数——只能跟同一环境、同一方法下测得的其他方案相比较。<sup>[1]</sup>

下图是这套 harness 的测量路径：

{{< figure src="/images/posts/cncf/174-benchmarking-linkerd-and-istio-2021-redux/01-harness.svg" caption="Kinvolk harness 的测量点：延迟在负载生成器一侧、按客户端视角统计，因此反映的是用户真正感知到的端到端开销，而非 proxy 内部计时。" >}}

## 测了哪些 service mesh 特性

虽然每种 service mesh 都提供大量特性，但这些实验中真正起作用的只是其中一部分：

- 两种 mesh 都启用了 [mutual TLS](https://buoyant.io/mtls-guide/)，并在所有应用 pod 之间加密流量、校验身份。
- 两种 mesh 都在上报指标，包括 L7 指标，不过这些指标在本实验中并未被消费。
- 两种 mesh 默认都会以 INFO 级别记录各类消息。我们没有配置日志。
- 没有显式启用重试、超时、分布式追踪、多集群通信或其他特性。

## 结果

实验结果见下面的图表。图中每个点都是五轮运行的均值，误差棒表示相对该均值的一个标准差。柱条分别代表 Linkerd（蓝）、Istio（橙）以及不加 service mesh 的基线（黄）。

### 20 RPS 下的延迟

从相对平缓的 20 RPS 档开始，我们已经看到用户侧延迟的巨大差异：Linkerd 的中位延迟为 14ms，比 6ms 的基线高 8ms。相比之下 Istio 的中位延迟是 26ms，超过 Linkerd 额外延迟的两倍。在最大值上，Linkerd 在 18ms 基线上增加了 39ms，而 Istio 的最大延迟增加了 232ms，接近 Linkerd 额外延迟的六倍。

看百分位，Istio 的延迟分布在 P99 处急剧跳到约 240ms，而 Linkerd 在高百分位上只是平缓上升到 57ms。

**胜者**：Linkerd（中位 8ms vs 26ms；最大 39ms vs 232ms）

### 200 RPS 下的延迟

200 RPS 的数字讲的几乎是同一个故事，中位延迟数值几乎相同：Linkerd 中位延迟 14ms，相对 6ms 的基线中位值高出 8ms；Istio 中位延迟 26ms，高出 20ms。在最大值上，Istio 的 280ms 比 30ms 基线高出 250ms，而 Linkerd 的最大延迟 119ms 约高出 90ms，不到 Istio 额外延迟的一半。我们同样看到 Istio 的延迟在 P99 处跳到接近 250ms 的用户侧延迟，而 Linkerd 是到 P99.9 之后才平缓上升。

**胜者**：Linkerd（中位 8ms vs 26ms；最大 90ms vs 250ms）

### 2,000 RPS 下的延迟

最后，在 2,000 RPS 下两个 mesh 的差距最戏剧化：中位数上，Linkerd 在 6ms 基线上额外引入 6ms，Istio 额外引入 17ms；最大值上，Linkerd 在 84ms 基线上额外引入 42ms，Istio 则额外引入约 350ms，是前者的 8 倍。总体而言，在报告的每一个百分位上，Istio 引入的额外延迟都比 Linkerd 多 130% 到 850%。

**胜者**：Linkerd（中位 6ms vs 17ms；最大 42ms vs 350ms）

## 资源消耗

接下来看资源使用，两种 service mesh 的 CPU 与内存消耗见下图。这些数字在各吞吐档位之间相当一致，所以我们聚焦最高负载的 2,000 RPS 场景。

先看控制面：Istio 控制面平均占用 597mb，比 Linkerd 控制面的 365mb 内存高出约 50%。Linkerd 的 CPU 使用则小一个数量级以上——控制面 CPU 时间 212ms，Istio 为 5 秒。

然而比控制面更重要的是数据面。毕竟这部分才是必须随应用一起横向扩展的。这里我们又看到一个巨大的差异：Linkerd proxy 消耗的最大内存平均为 26.3mb，而 Istio 的某个 Envoy proxy 消耗的最大内存为 156.2mb——相差 6 倍。同样，Linkerd 记录到的最大 proxy CPU 时间为 36ms，Istio 为 67ms，约多 85%。

**胜者：** Linkerd（内存 26mb vs 156mb；CPU 36ms vs 67ms）。

下图是两种数据面的构成差异：

{{< figure src="/images/posts/cncf/174-benchmarking-linkerd-and-istio-2021-redux/02-data-plane.svg" caption="数据面构成：Istio 侧每个 pod 注入一个通用的 Envoy sidecar，Linkerd 侧是只做 service mesh 这一件事的 Rust 微代理，后者即为资源与延迟差距的主要来源。" >}}

## 小结与讨论

在这组旨在模拟真实场景行为的基准测试中，我们再次看到最新版 Linkerd 大幅超过最新版 Istio，同时资源成本显著更低。在评估的最高吞吐下，Linkerd 数据面内存消耗为 Istio 的 1/6、CPU 为 55%，而额外中位延迟为 1/3、额外最大延迟为 1/8。

值得注意的是，Linkerd 在 200 RPS 下的最差延迟反而比 2,000 RPS 下更差。这可能是实验过程中网络干扰导致的。未来我们也许会调整离群值检测的判定标准；目前为了透明起见，我们按原样报告这些结果。

把这些结果与近 6 个月前的实验相比，有几个亮点值得一说：

- 即便加上了 policy，Linkerd 的中位延迟相比 2.10.1 实际上**改善了**。在我们评估的每一档流量下，Linkerd 的额外中位延迟都稳定地降低了 3ms。（最大延迟在某些轮次上升、某些轮次下降。）
- Istio 的数据面 CPU 使用改善了：2,000 RPS 下从 88ms 降到 67ms；但 Istio 的最大延迟看起来明显变差了，在 20、200、2,000 RPS 下分别增加了 44ms、59ms 和 97ms。
- Linkerd 的数据面比 2.10 更重了：报告的最大 CPU 使用为 36ms（此前为 11ms），最大内存使用为 26mb（此前为 18mb）。内存占用尤其明显地在 Linkerd 2.11.0 与 2.11.1 之间发生了变化，很可能是由于 [proxy 迁移到 jemalloc 分配器](https://github.com/linkerd/linkerd2/blob/main/CHANGES.md#edge-21111)。事实上，用 2.11.0（早一个补丁版本）重跑这组基准，数据面平均内存占用为 17mb，相差 9mb。一个假设是：选择 jemalloc 是为了在极高连接数下降低内存消耗，并让 proxy 在突发负载时更容易释放内存；按这些基准的测法，这可能以最大内存消耗为代价。我们仍在继续调查这个变化。

## 为什么 Linkerd 快这么多、也轻这么多

与之前一样，Linkerd 与 Istio 在性能和资源成本上的巨大差异主要归结于一件事：[Linkerd 基于 Rust 的「微代理」Linkerd2-proxy](https://linkerd.io/2020/12/03/why-linkerd-doesnt-use-envoy/)。这个微代理支撑着 Linkerd 的整个数据面，基准结果在很大程度上反映的就是它的性能与资源消耗。

我们[写过很多关于 Linkerd2-proxy 的内容](https://linkerd.io/2020/07/23/under-the-hood-of-linkerds-state-of-the-art-rust-proxy-linkerd2-proxy/)，也写过[当年决定采用 Rust 的动机](https://www.infoq.com/articles/linkerd-v2-production-adoption/)——那还是 2018 年的「黑暗时代」。有趣的是，构建 Linkerd2-proxy 的首要原因并不是性能，而是**运维**：运维一套基于 Envoy 的 service mesh（例如 Istio）往往要求你成为 Envoy 运维专家，而我们并不乐意把这种门槛强加给 Linkerd 用户。<sup>[3]</sup>

令人高兴的是，构建 Linkerd2-proxy 这个选择同时带来了显著的性能与效率收益。只解决「service mesh sidecar proxy」这一个非常具体的问题，我们就能在数据面层面做到极致高效。而用 Rust 构建 Linkerd2-proxy，让我们得以借力这个生态中投入巨大的技术积累：[Tokio](https://github.com/tokio-rs/tokio)、[Hyper](https://github.com/hyperium/hyper)、[Tower](https://github.com/tower-rs) 这类库正凝聚着世界上最优秀的系统思维与设计。

Linkerd2-proxy 不只是极快、极轻、安全，它代表的是整个 CNCF 版图中最前沿的技术之一。

> 💡 **译注**：这里「微代理」的含义要落在职责上才说得通。Envoy 是一个通用的 L7 代理，配置面包括 listener、filter chain、cluster、route、各种 HTTP filter，能力全但也意味着每个请求都要过一层层可组合的 filter，且调优需要理解这套模型。Linkerd2-proxy 则把 mTLS、HTTP/2、gRPC 负载均衡、指标这几件事直接编进代码，没有运行时配置语言、没有插件链，所以单请求开销和常驻内存都小。代价是它不能像 Envoy 那样当通用网关用——这正是它省下资源的直接原因，也是选型时必须先划清的边界。

## 如何复现这些结果

如果你想自己复现这些实验，请按[基准测试说明](https://github.com/linkerd/linkerd2/wiki/Linkerd-Benchmark-Setup)操作。

如果你要试，请先看我们[上面关于实验方法的说明](https://linkerd.io/2021/11/29/linkerd-vs-istio-benchmarks-2021/#experimental-setup)。关键是要找到一个能给出稳定结果的环境，尤其是最大延迟这类对网络流量、资源争抢非常敏感的量。另外请记住，你得到的数字是相对的测量值，不是绝对值。

也欢迎告诉我们你的发现！

## 致谢

特别感谢 Equinix 的朋友们提供让这一切成为可能的 Kubernetes 环境；感谢 CNCF 让 Linkerd 项目得以运行这些实验；感谢 Kinvolk，尤其是 Thilo Fromm，提供了出色的 benchmark harness。

## Linkerd 属于每个人

Linkerd 是 [Cloud Native Computing Foundation](https://www.cncf.io/) 的[毕业项目](https://linkerd.io/2021/07/28/announcing-cncf-graduation/)。Linkerd [承诺开放治理](https://linkerd.io/2019/10/03/linkerds-commitment-to-open-governance/)。如果你有功能需求、问题或意见，欢迎加入我们快速成长的社区！Linkerd 托管在 [GitHub](https://github.com/linkerd/)，我们在 [Slack](https://slack.linkerd.io/)、[Twitter](https://twitter.com/linkerd) 与[邮件列表](https://linkerd.io/2/get-involved/)上都有活跃社区。来一起玩吧！

（图片作者 [Emerson Peters](https://unsplash.com/@spemble?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText) / [Unsplash](https://unsplash.com/s/photos/dog-in-a-car?utm_source=unsplash&utm_medium=referral&utm_content=creditCopyText)。）

## 脚注

1. 举例来说，本报告里「Linkerd 在中位延迟上增加了 Xms」这类说法，并不意味着 Linkerd 会给*你的*应用带来 Xms 的中位延迟，也不意味着单个 Linkerd proxy 会带来 Xms 延迟（事实上，对多数类型的流量，单个 Linkerd proxy 的中位延迟不到 1 毫秒）。[[返回]](https://linkerd.io/2021/11/29/linkerd-vs-istio-benchmarks-2021/#fnref:1)
2. 报告这些数字的诱惑极大！但「最新版本」就是最新版本，在这个案例里意味着 Linkerd 2.11.1。[[返回]](https://linkerd.io/2021/11/29/linkerd-vs-istio-benchmarks-2021/#fnref:2)
3. 从技术角度看 proxy 也许是 service mesh 中最有趣的部分，但从用户角度看它是最**不**有趣的部分。我们相信 service mesh 的 proxy 应该是实现细节，并努力确保这一点——抛开博客文章不谈，大多数 Linkerd 用户几乎不必了解 Linkerd2-proxy。[[返回]](https://linkerd.io/2021/11/29/linkerd-vs-istio-benchmarks-2021/#fnref:3)

---

## 总结

- **结论对版本敏感，务必带版本号读。** 这组数字对应 Linkerd 2.11.1 默认安装 vs Istio 1.12.0 minimal 配置，K8s v1.21.4。两年后拿别的版本套用这组倍数关系，结论不成立。
- **数字是相对值，不是绝对值。** 作者反复强调「中位延迟增加 8ms」不等于给你的应用加 8ms，单个 proxy 的中位延迟其实不到 1ms。基线环境（`dfw2` 裸机、低方差网络）换掉，秩次都可能变。
- **加特性没有吃掉性能优势。** 2.11 引入了 authorization policy，Linkerd 的额外中位延迟反而比 2.10.1 每档低 3ms；但它的数据面确实变重了（最大 CPU 11ms→36ms、最大内存 18mb→26mb），2.11.0 到 2.11.1 之间的 jemalloc 切换是主因，作者自己还在查。
- **瓶颈在数据面而不是控制面。** 控制面差距（212ms vs 5s CPU）看着惊人，但它不随应用规模增长；真正决定成本的是一 pod 一 sidecar 的数据面，26.3mb vs 156.2mb 才是容量规划要用的数字。
- **测法本身限制结论边界。** 只启用了 mTLS 与 L7 指标，没开重试、超时、追踪、多集群；延迟取客户端视角。想评估这些特性开启后的开销，这份数据帮不上忙。
- 一句话概括：Linkerd 快在「只做一件事」，代价是它做不了 Envoy 那样的通用代理——选型先看你要的是专用 sidecar 还是通用数据面。
