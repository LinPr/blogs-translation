# 每秒一百万请求：大规模下可靠且动态的分布式系统

> 原文标题：One million requests per second: Dependable and dynamic distributed systems at scale
> 原文链接：https://kubernetes.io/blog/2015/11/one-million-requests-per-second-dependable-and-dynamic-distributed-systems-at-scale/
> 发布日期：2015-11-11
> 原文作者：Brendan Burns（Google）

---

## 核心要点

- 作者的核心论点：做一个「可靠的」服务不难，难的是同时做到敏捷且可靠——能按可预期的方式响应变更、优雅地升级、把用户侧停机压到最小。
- 演示规模为一个 Container Engine 集群持续承受每秒 100 万次 HTTP 请求，且服务不中断。
- 真正的主角是升级过程：在**仍然扛着每秒 100 万请求**的同时，Kubernetes 完成了一次零停机的滚动升级。
- 这件事靠的是 Kubernetes 1.1 里的一批性能改进；同一版本还加入了 auto-scaler，可以按负载或内存压力自动扩缩，不必半夜起床手动调。
- 反例是作者反复吐槽的传统做法：每天午夜停服一小时当作升级窗口——「我的银行现在还是这么干的，这真的不酷」。

## 导读

这篇文章是 Brendan Burns 在 2015 年 11 月对 Kubernetes 1.1 的一次「实力展示」，篇幅很短，但把云原生要解决的核心矛盾讲清楚了：可靠性与敏捷性在过去是互斥的（于是有了午夜停机窗口），而声明式编排让它们不再互斥。文中那个 100 万 QPS 的数字其实不是重点，作者自己也说这在 2013 年就已经不稀奇；重点是升级发生在流量峰值期间且零停机。读完你能拿到三样东西：一句可用于说服人的论证（为什么静态可靠不等于产品可用）、一个可复现的 demo 入口（GitHub 上的负载测试框架），以及对 auto-scaler 这一新能力的定位。

---

最近我养成了一个习惯，跟人说：构建一个可靠的服务其实没那么难。如果我给你两台 Compute Engine 虚拟机、一个 Cloud Load balancer、supervisord 和 nginx，我能给你做出一个静态 Web 服务，让它提供一张静态网页，而且实际上可以永远跑下去。

真正的挑战在于构建既敏捷又可靠的服务。在软件开发的新世界里，拉起海量机器、把软件推上去，都是微不足道的事。而做出一个成功的产品还必须包含这些能力：以可预期的方式响应变化、优雅地处理升级、把用户侧停机时间降到最小。少了其中任何一项，得到的就是一个脆弱的、不可靠的**不成功**产品。我记得并不太久以前，网站每天午夜前后停服一小时、当作软件升级的安全窗口，还是很常见的事。我的银行现在还在这么干。这真的不酷。

幸运的是，对开发者来说，我们的基础设施正在随着我们对它提出的需求一起演进。Kubernetes 从设计之初就是为了让设计、开发和部署可靠且动态的服务变得简单，从而满足云原生世界苛刻的要求。

为了准确说明我们的意思，我做了个简单的演示：一个 Container Engine 集群，每秒处理 100 万次 HTTP 请求。老实说，每秒处理 100 万请求本身并没什么好兴奋的。事实上，这真的很[2013](http://googlecloudplatform.blogspot.com/2013/11/compute-engine-load-balancing-hits-1-million-requests-per-second.html)。

![](https://4.bp.blogspot.com/-eACCKAzuQFQ/VkO1rwW1DRI/AAAAAAAAAko/zKu-19QCCBU/s1600/image01.gif)

真正令人兴奋的是：在成功处理每秒 100 万次 HTTP 请求、可用性不中断的同时，我们让 Kubernetes 对服务执行了一次零停机的滚动升级，把它升级到新版本的软件——**而这期间我们仍然在扛着每秒 100 万请求**。

![](https://2.bp.blogspot.com/-_96_QwNRHLo/VkO1oDAyLLI/AAAAAAAAAkk/B_y5Uh5ngPU/s1600/image00.gif)

这之所以可能，靠的是进入 [Kubernetes 1.1 版本](https://kubernetes.io/blog/2015/11/Kubernetes-1-1-Performance-upgrades-improved-tooling-and-a-growing-community)的大量性能调优与增强。我为社区在这个版本里构建的所有功能感到无比自豪。确实，除了让每秒 100 万请求成为可能，我们还加入了 auto-scaler，这样你甚至不必为了应对负载或内存压力在半夜爬起来扩缩服务。

如果你想在自己的集群上试（或者用这套负载测试框架来测你自己的服务），[demo 的代码在 github 上](https://github.com/kubernetes/contrib/pull/226)。[完整视频](https://www.youtube.com/watch?v=7TOWLerX0Ps)也可以看了。

> 💡 **译注**：为什么「滚动升级 + 零停机」在 2015 年是个硬指标？因为在那之前，升级的典型做法是停掉整个服务、替换二进制、再启动，停机时长取决于部署脚本有多快。Kubernetes 的做法是把「期望状态」写进 API 对象，由 controller 反复对比实际状态并逐步收敛——ReplicationController 先起新 pod、等它 Ready 再杀旧 pod，Service 的 endpoints 同步摘除，于是流量永远有地方可去。换句话说，零停机不是某个功能，而是「声明式期望状态 + 控制器持续调谐」这套机制的自然结果。

<https://www.youtube.com/embed/7TOWLerX0Ps>

我希望我已经向你展示：Kubernetes 如何让分布式系统的开发者在大规模下同时获得可靠性与敏捷性。一如既往，如果你想了解更多，去 [kubernetes.io](http://kubernetes.io/) 或 [github](https://github.com/kubernetes/kubernetes)，并在我们的 [Slack](http://slack.kubernetes.io/) 频道上与社区交流。

## 总结

- 「可靠」和「敏捷」在传统运维里是矛盾的：越怕出问题越不敢动，越不敢动升级窗口越长。声明式编排把这对矛盾拆开了。
- 100 万 QPS 只是背景板，真正被验证的是「在满负载下完成变更」——这才是生产环境每天都要面对的场景。
- 支撑这次演示的是 1.1 的性能改进，而不是某个单点功能；同版本加入的 auto-scaler 把「按负载扩缩」从人工操作变成控制器行为。
- 容易被误读的一点：demo 用的是 Container Engine（托管 Kubernetes），但能力本身来自上游 Kubernetes，自建集群同样可用。
- 这篇文章没有给压测数字细节（副本数、机器规格、延迟分布），只有一个可复现的 GitHub PR 与视频，引用其结论时要注意这一边界。
