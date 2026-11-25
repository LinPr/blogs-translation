# Linkerd 基准测试

> 原文标题：Linkerd benchmarks
> 原文链接：https://www.cncf.io/blog/2019/06/17/linkerd-benchmarks/
> 发布日期：2019-06-17
> 原文作者：William Morgan

---

## 核心要点

- 2019 年 5 月，Linkerd 委托 Kinvolk 做第三方独立压测，对比对象是「不用服务网格」的基线与 Istio 1.1.6，被测版本为 Linkerd 2.3-edge-19.5.2。
- 500rps 下 Linkerd 的 p99 是 6.7ms（基线 3.1ms），Istio 的 p99 是 643ms，约为 Linkerd 的 100 倍；600rps 下 Istio 的 p99 是 4.4 分钟，p50 也有 17.6 秒。
- 内存差异最明显：500rps 下 Linkerd 总内存约 1GB（数据面 517MB、控制面近 500MB），Istio 约 5.5GB（数据面 4307MB、控制面 1305MB），Istio 用掉 5.5 倍内存。
- CPU 基本持平：500rps 下 Linkerd 总计 1700mc、Istio 2100mc（多 23%）；但 600rps 下 Linkerd 反而比 Istio 多 15%，不过 Istio 在该条件下已无法真正返回 600rps。
- 两个网格在 500rps 的 p999 上都明显劣化：Linkerd 比基线高 675ms，说明引入网格的代价值得在尾部延迟口径下单独评估。
- 5 月 30 日 Kinvolk 依据 Istio 团队反馈重跑后，Istio 的 p99 从 Linkerd 的 100 倍降到 26–59 倍，p999 降到 1 秒以内——但仍是 Linkerd 的两倍。

## 导读

这篇是 Linkerd 官方对一次第三方基准测试的解读，作者是 Linkerd 作者 William Morgan。它回答的问题很具体：引入一个服务网格，究竟要付多少延迟、多少内存、多少 CPU？文章最有价值的部分不是「Linkerd 更快」这个结论，而是它把测量方法摆了出来——从负载生成器侧测端到端延迟、区分 stock 与 tuned 两种 Istio 配置、并公开可复现的压测框架。读的时候要留意两点：这是委托方自己发布的解读，且 600rps 条件下 Istio 已经无法完成请求，因此那一组数字只能说明「撑不住」，不能当作同负载下的效率对比。

---

**2019 年 5 月 30 日更新：** 根据 Istio 团队反馈，Kinvolk 重新跑了一部分 Istio 基准（[issue 讨论](https://github.com/kinvolk/service-mesh-benchmark/issues/5#issuecomment-496482381)）。结果与之前大体相似，Linkerd 在延迟、内存占用以及可能在 CPU 上仍保持*显著*优势。下文在适用处标注了 Istio 的新数字。

Linkerd 的目标是成为世界上最快的、最轻的、最简单的服务网格。为此，几周前我们请 [Kinvolk](https://kinvolk.io/) 的伙伴做了一次独立基准测试。我们希望由一个具备扎实系统功底、有压测历史的第三方来做不带偏见的评估。Kinvolk 完全符合这个描述，他们同意接下这个挑战。

我们向 Kinvolk 提出了几项要求：

- 一个测量尾部延迟（tail latency）、CPU 使用量与内存消耗的基准——我们认为这三项指标最能反映运行一个服务网格的成本。
- 与「完全不使用服务网格」的基线做对比。
- 与另一个服务网格 Istio 做对比。（我们经常被问到两者怎么比。）
- 一套真实的测试环境，覆盖应用「有负载」与「上规模」两种状态，包括特性之间 apples-to-apples 的对比，以及对波动和测量误差的控制。
- 一个可下载的框架来复现这些测试，让任何人都能验证他们的工作。

今天，Kinvolk 公布了结果。完整报告见：[Kubernetes Service Mesh Benchmarking](https://kinvolk.io/blog/2019/05/kubernetes-service-mesh-benchmarking/)。Kinvolk 测量的是 Linkerd 2.3-edge-19.5.2 与 Istio 1.1.6，即测试时可得的最新版本。他们在两种条件下测量性能：「500rps」与「600rps」，对测试夹具（test harness）来说分别相当于「高」与「非常高」负载。

以下是他们结果的汇总。（注意：对 Istio，Kinvolk 测了两种配置——「stock」与「tuned」。下面我们只看「tuned」配置。）

## 延迟

延迟可以说是服务网格最重要的数字，因为它衡量的是服务网格对*用户*（而不是对运维者）的影响。延迟也是最难推理的，因为它最好以分布的形式来衡量。

Kinvolk 是从负载生成器的视角测量延迟的，这意味着这些延迟数字是被测应用的函数——如果调用图更深，我们就会看到额外的延迟；如果更浅，这些数字就会更小。因此，绝对值不如对比重要：Linkerd 相对基线如何，相对 Istio 又如何？

在 500rps 条件下，Linkerd 的 p99 延迟是 6.7ms，比「无服务网格」基线 p99 的 3.1ms 高 3.6ms。（换句话说，99% 的情况下，不带服务网格的请求耗时小于 3.1ms；99% 的情况下，带 Linkerd 的请求耗时小于 6.7ms。）在 p999 层面（第 99.9 百分位），Linkerd 的延迟明显更差，比基线 p999 的 4ms 高出 675ms。整个测试中 Linkerd 观察到的最差响应时间是整整 1.8s，而基线的最差情况是 972ms。

相比之下，Istio 在 500rps 情况下的 p99 延迟是 643ms，几乎是 Linkerd p99 的 100 倍。它的 p999 远超一秒，而 Linkerd 是 679ms；最差情况是整整 5s 延迟，是 Linkerd 实测值的 2.5 倍。

（**更新**：Kinvolk 重新调优后的 Istio 基准把 Istio 的 p99 从 Linkerd 的 100 倍降到两次运行中的 26 倍与 59 倍。它还把 Istio 的 p999 降到略低于一秒，但仍*是* Linkerd p999 的两倍。）

在 600rps 条件下，两个服务网格之间的差距被放大了。Linkerd 的 p99 从 6.7ms 升到 7ms，比「无服务网格」基线高 4ms；而 Istio 的 p99 是整整 4.4 分钟（！）。Linkerd 的 p999 攀升到 850ms（基线为 3.8ms），Istio 的 p999 则接近 6 分钟。连 Istio 的 p50（中位数）延迟都是不可接受的 17.6 秒。简言之，Istio 在 Kinvolk 的 600rps 条件下无法有效工作。

（**更新**：Kinvolk 重新调优后的 Istio 基准在 600rps 条件下表现类似，Istio 的 p99 延迟仍以分钟计，中位数延迟在 10 到 20 秒之间。）

***小结：Linkerd 在延迟上优于 Istio。在 500rps 条件下，Istio 的 p99 是 Linkerd 的 100 倍；在 600rps 条件下，Istio 的延迟全程不可接受。不过，在 500rps 条件下，两个网格相对基线都在 99.9 百分位引入了显著延迟。***

下图示意延迟数字是在哪一段路径上测出来的——这决定了「6.7ms」到底包含了几次代理转发：

{{< figure src="/images/posts/cncf/043-linkerd-benchmarks/01-flow.svg" caption="Kinvolk 从负载生成器侧测量端到端延迟：一次请求要穿过负载生成器、数据面 sidecar、被测应用三段，因此绝对值随调用图深度变化，只有同一夹具下的对比才有意义。" >}}

## 内存消耗

在 500rps 下，Linkerd 所有数据面代理的内存占用是 517MB（平均每个代理 5.7MB），控制面本身略低于 500MB，总计约 1GB 内存。相比之下，Istio 所有数据面代理的内存占用是 4307MB（平均每个代理 47MB），控制面 1305MB，总计接近 5.5GB。

在 600rps 条件下情况几乎相同。当然，与基线使用的 0MB 相比，两个网格都相形见绌！

（顺便说一句，这些运行中 Linkerd 控制面内存占用的 25% 是它的 Prometheus 实例，它临时存储聚合后的指标结果，用来支撑 Linkerd 的 dashboard 与 CLI。严格说这部分应该被排除，因为 Istio 那边把 Prometheus 关掉了。）

***小结：Linkerd 有明确的内存优势。Istio 消耗的内存是 Linkerd 的 5.5 倍。特别是 Linkerd 的数据面，消耗的 RAM 不到 Istio 的八分之一。***

## CPU 消耗

测量 CPU 消耗时，两个网格的结果相当。在 500rps 运行中，Linkerd 的数据面代理累计占用 1618mc（millicores），控制面消耗 82mc，总计 1700mc。Istio 的数据面代理消耗 1723mc，控制面消耗 379mc，总计 2100mc，比 Linkerd 高 23%。然而在 600rps 运行中结果反转了，Linkerd 为 1951mc，Istio 为 1985mc。这一次运行中，Linkerd 的数据面在 600rps 条件下比 Istio 多消耗了 15% 的 CPU。（不过要注意，由于 Istio 实际上没能返回 600rps，这对 Linkerd 并不完全公平。）

***小结：Linkerd 与 Istio 的 CPU 使用量相近。在 600rps 条件下 Linkerd 的数据面 CPU 使用率高于 Istio，但由于 Istio 在该条件下无法充分发挥，这个结果有多真实很难判断。***

（**更新**：Kinvolk 重新调优后的 Istio 基准显示「Istio 的代理 sidecar CPU 使用量大幅上升」。虽然没有报告具体数字，但从这个描述可以清楚看出，在该配置下 Linkerd 的 CPU 使用量低于 Istio。）

> 💡 **译注**：读这类压测要盯住「谁在什么负载下完成了多少请求」。600rps 那组数字里 Istio 的 p99 是 4.4 分钟，意味着它根本没在 600rps 上稳定服务，此时比较 CPU 或内存的绝对值就失去了分母一致性——分母不同，比值就没有意义。这也是为什么文章自己在 CPU 小结里主动加了限定语。

## 结论

总体而言，我们对 Linkerd 在这次测试中的表现满意，也很高兴看到「引入服务网格的相对成本」被彻底量化，并且有了一个[公开可获取、可复现的测试夹具](https://github.com/kinvolk/service-mesh-benchmark)来跑这些基准。

我们很高兴看到 Linkerd 在延迟与内存消耗上相对 Istio 有非常显著的优势。虽然 CPU 使用量相当，但我们觉得 Linkerd 可以做得更好。我们怀疑 linkerd-proxy 里还有低垂的果实（low-hanging fruit），也很想知道在接下来几个版本里，一点 profiling 和调优能否降低 CPU 消耗。（我们也非常欢迎你的帮助——来 [Linkerd Slack](https://slack.linkerd.io/) 吧。）

将来，我们希望像 [Meshery](https://layer5.io/meshery/) 这样的项目能为这类基准提供行业标准做法。这对用户有好处，对项目也有好处。

Kinvolk 测试的彻底程度令我们印象深刻，也要感谢他们承担了这项不小的工作。[完整报告](https://kinvolk.io/blog/2019/05/kubernetes-service-mesh-benchmarking/)记录了他们为构建准确的测试条件、降低波动、生成有统计意义的结果所付出的巨大努力，非常值得一读！

最后，我们还要向 [Packet](https://www.packet.com/) 的伙伴致以巨大感谢，他们允许 Kinvolk 使用 [CNCF 社区集群](https://github.com/cncf/cluster)来做这些实验。Linkerd 社区欠你们一份感激。

Linkerd 是一个社区项目，由[云原生计算基金会](https://www.cncf.io/)托管。如果你有功能请求、问题或意见，欢迎加入我们快速成长的社区！Linkerd 托管在 [GitHub](https://github.com/linkerd/)，我们在 [Slack](https://slack.linkerd.io/)、[Twitter](https://twitter.com/linkerd) 和[邮件列表](https://linkerd.io/2/get-involved/)上有活跃的社区。来一起玩吧！

## 总结

- 这次压测的可信度来自方法而非结论：第三方执行、与「无网格」基线对比、区分 stock/tuned 配置、公开可复现的夹具，这四点让它比厂商自测更值得引用。
- 延迟与内存是 Linkerd 的明确优势（500rps 下 p99 6.7ms vs 643ms、总内存约 1GB vs 5.5GB），CPU 则基本持平，且 600rps 下 Linkerd 数据面反而更高。
- 适用边界：延迟是端到端、从负载生成器视角测的，绝对值取决于调用图深度；换一个应用、换一个夹具，绝对数字会变，只有同夹具下的相对比较可迁移。
- 容易踩的坑：600rps 那组里 Istio 未能完成请求（p99 以分钟计），此时任何 CPU/内存的横向比较都不同量，不要把「撑不住」读成「更省资源」。
- 网格不是免费的：即使是最优的 Linkerd，500rps 下 p999 也比基线高出 675ms，尾部延迟敏感的业务必须自己按 p999 口径复测。
