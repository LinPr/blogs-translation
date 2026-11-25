# 为什么 Linkerd 不用 Envoy

> 原文标题：Why Linkerd doesn’t use Envoy
> 原文链接：https://www.cncf.io/blog/2020/12/11/why-linkerd-doesnt-use-envoy/
> 发布日期：2020-12-11
> 原文作者：William Morgan（Buoyant CEO，原文发布于 Linkerd 博客）

---

## 核心要点

- Linkerd 不用 Envoy，不是因为它不好，而是因为「做全世界最轻、最简单、最安全的 Kubernetes service mesh」这个目标与 Envoy 的通用性直接冲突。
- 体量差距是量级性的：截至 2020-11，Envoy 约 **172 KLOC** C++、复杂度评分 **19k**；Linkerd2-proxy 约 **30 KLOC** Rust、复杂度评分 **1.5k**——代码小 5 倍，复杂度约低 10 倍。
- 资源消耗差距同样可观：在 4000 RPS 入口流量下，Linkerd2-proxy 稳定在 **14–15 MB** 内存、**15ms** CPU/实例，Istio 侧的 Envoy 为 **135–175 MB**、**22–156ms**。
- 安全路径不同：Envoy 靠「足够多人用、尽早暴露、修 CVE」的传统流程；Linkerd2-proxy 用 Rust 的内存安全把一部分正确性交给编译器，减少对人的依赖。
- Linkerd2-proxy 被刻意设计成**实现细节**：没有用户可见的 YAML，注入时靠几个环境变量与 control plane 配置，不打算成为通用积木。
- 作者明确说这是当时的权衡结论，会周期性重新评估 Envoy；选型的正确姿势是按具体需求与工程取舍决策，而不是跟风向。

## 导读

这篇文章回答了一个在 2020 年被反复追问的问题：既然 Envoy 是 service mesh 事实上的数据面标准，Linkerd 为什么不直接用？作者的答案不是「Envoy 不行」，而是「Envoy 太行」——通用代理要覆盖 ingress、egress、sidecar 等多种场景，它的配置面与代码规模对「只做一个 Pod 的 sidecar」这个用途来说是净负担。文章用三组论证支撑：复杂度（KLOC 与复杂度评分）、资源占用（同一基准工具下的内存与 CPU）、以及安全模型（C++ 的手工审计 vs Rust 的编译器保证）。最后落到选型方法论上：忽略噪音，从问题出发。读完之后，你能分清「能力更强」与「更适合这个位置」这两件事，也能理解为什么 Linkerd 至今仍坚持自研 micro-proxy。

---

我要在这篇文章里说明，为什么 Linkerd 不是构建在 [Envoy](https://envoyproxy.io/) 之上的。

写这么一篇文章有点奇怪。毕竟有上百万个项目是 Linkerd *不用*的，这些决定没有一个值得写博客。但「Linkerd 不用 Envoy」这件事已经成了一个足够常见的话题，大概值得好好解释一下。

也让我先把话说在前面：这不是一篇「Envoy 很烂」的博客。Envoy 是一个出色的项目，显然是很多人的热门选择，我们对做这个项目的优秀同行只有敬意。我们每天都在向 Linkerd 用户推荐 Envoy——以 ingress controller（例如 [Ambassador](https://github.com/datawire/ambassador)）的形式；如今世界上有不少生产系统里能看到 Envoy 和 Linkerd 并肩工作。

但我们选择不在 Envoy 之上构建 Linkerd。我们造了一个专用的「micro-proxy」，就叫 [Linkerd2-proxy](https://github.com/linkerd/linkerd2-proxy)，专门针对 service mesh sidecar 这个用例做优化。在一堆名字听起来差不多的 service mesh 项目里越来越拥挤的赛道上，Linkerd 在这一点上是独特的。那我们为什么走这条路？

这个问题的完整答案本质上是细致且技术性的——恰恰是那种在云原生采用过程中由博客文章驱动的时髦风气里容易被冲掉的内容。[1] 所以这篇文章里我会尽力把原因讲清楚，用一种坦白、以工程为中心的方式。毕竟 Linkerd 是*由*工程师*为*工程师构建的；如果有一件事让我自豪，那就是我们基于工程取舍而不是市场压力来做决定。

简而言之：**Linkerd 不用 Envoy，是因为用 Envoy 就无法造出全世界最轻、最简单、最安全的 Kubernetes service mesh。**

成为最轻、最简单、最安全的 Kubernetes service mesh，是 Linkerd 对用户的承诺，这也是 Linkerd 在众多 service mesh 中独特的地方：它确实显著更简单、更轻、更安全。而之所以能做到这一点——你猜对了——是因为我们构建在 Linkerd2-proxy 而不是 Envoy 之上。不是因为 Envoy 不好，而是因为在「充当 Kubernetes sidecar proxy」这个非常具体、非常有限的用例上，Linkerd2-proxy *更好*。

我们来看看为什么。

### Linkerd2-proxy 是什么？

在深入细节之前，先多了解一点 Linkerd2-proxy 会有帮助。

Linkerd2-proxy 是一个专为 service mesh sidecar 用例设计的「micro-proxy」。它构建在 2020 年前后世界上最现代的网络编程环境之上，并且反过来推动了这个环境的许多需求：Rust 异步网络生态，包括 [Tokio](https://tokio.rs/)、[Tower](https://github.com/tower-rs) 与 [Hyper](https://github.com/hyperium/hyper) 这些库。单就技术先进程度而言，Linkerd2-proxy 是整个 CNCF 版图里最先进的技术产物之一。

和 Envoy 一样，Linkerd2-proxy 是一个 100% 开源、Apache v2 授权的 CNCF 项目，有定期的第三方审计、活跃的社区，并在全球关键业务系统里大规模生产使用。与 Envoy 不同的是，Linkerd2-proxy 只为一个用例设计：为单个 Kubernetes Pod 双向代理请求，同时从 Linkerd 控制面接收配置。也与 Envoy 不同，Linkerd2-proxy 被设计成一个*实现细节*：它不面向用户，不能当作通用积木使用，名字也很无聊。这意味着 Linkerd2-proxy 往往不被注意到，虽然我们最近试着通过[看内部实现](https://linkerd.io/2020/07/23/under-the-hood-of-linkerds-state-of-the-art-rust-proxy-linkerd2-proxy/)和[看路线图](https://linkerd.io/2020/09/02/the-road-ahead-for-linkerd2-proxy/)的文章给它多一点曝光。

那为什么叫「micro-proxy」？虽然我们极不愿意再往词典里塞一个新词，[2] 但「proxy」这个词配不上 Linkerd2-proxy。proxy 是像 Envoy、NGINX、Apache 或 httproxy 那样的东西。这些项目能做非常多的事情（「把路径匹配这个通配符的 HTTP 请求发到这个后端，同时重写这些 header、压缩其中所有 JavaScript 文件，并轮转访问日志」），它们有与之匹配的配置与调优面。在生产里用一个 proxy 需要显著的运维投入：如果你在跑 Apache，你家里迟早得有一个 Apache 专家。

但 Linkerd2-proxy 不一样。它被设计成一个实现细节，不需要专门知识或专职运维投入（当然，Linkerd 整体是需要的）。没有用户可见的 YAML；相反，Linkerd2-proxy 通过注入时设置的少数几个环境变量、以及运行时由 Linkerd 控制面下发的配置来自动配置。我们把 Linkerd2-proxy 的调优面压到了最低，最终用户很少需要直接碰它。简而言之：Linkerd2-proxy 被设计成待在幕后的实现细节，并且「就是能用」。

*Tl;dr*：Linkerd2-proxy 与 Envoy、NGINX、Apache 这类 proxy 有本质差别，「proxy」这个词配不上它。

### 复杂度

那我们为什么自己造 Linkerd2-proxy 而不用 Envoy？一大原因是复杂度。

Envoy 是一个灵活、通用的 proxy，这也是它流行的主要原因。你可以把 Envoy 用作 ingress、用作 egress、用作 service mesh sidecar，以及很多其他方式。但灵活性带来了复杂度。

做个对比：截至 2020 年 11 月，Envoy 仓库有 **172 KLOC** 的 C++ 代码，「复杂度评分」（按分支与循环衡量）为 **19k**。[3] 相比之下，Linkerd2-proxy 是 **30 KLOC**，复杂度评分 **1.5k**。换句话说：Linkerd2-proxy 的代码库比 Envoy 小 5 倍，按这个口径其复杂度比 Envoy 低 10 倍。[4]

当然这不是严格同口径的计算。它没有涵盖仓库之外的库与依赖；复杂度评分数字也不能严格跨语言平移；等等。但它应该能让你对这两个项目的相对体量有个大致感受：在内部，Linkerd2-proxy *比 Envoy 小好几个数量级、也简单得多*。

这种复杂度是 Envoy 的道德缺陷吗？不是。再说一遍，Envoy 有大量复杂代码，是因为它能做大量复杂的事。然而，对一个以简单（尤其是运维上的简单）为目标的项目来说，这个复杂度是一个非常难用的地基。[5]

*Tl;dr*：Envoy 是一把瑞士军刀，Linkerd2-proxy 是一根针。

下图把两种取舍并排放在一起：

{{< figure src="/images/posts/cncf/102-why-linkerd-doesnt-use-envoy/01-compare.svg" caption="同一类 sidecar 位置上，通用代理与专用 micro-proxy 的代价差异：能力面越宽，代码量、配置面与常驻内存一起上涨；而 sidecar 是按 Pod 复制的，单实例开销会被副本数放大成整个数据面的成本。" >}}

### 资源消耗

任何基于 sidecar 的 service mesh 都有一件事很清楚：你会有很多 proxy。

这意味着数据面消耗的 CPU 与内存总量，是运行 service mesh 的*成本*中的关键部分，尤其在应用规模扩大时。

用 Linkerd2-proxy 让我们能对 Linkerd 的资源消耗保持严格约束。例如在我们用 [Kinvolk 开源基准工具](https://github.com/kinvolk/service-mesh-benchmark)对 Linkerd 与 Istio 做的内部基准里，在 4000 RPS（每秒请求数）入口流量下，Linkerd2-proxy 实例的内存稳定在 **14mb** 到 **15mb** 之间，而 Istio 的 Envoy 在 **135mb** 到 **175mb** 之间——十倍。同样地，Linkerd2-proxy 在测试中每实例 CPU 用量稳定在 **15ms**（CPU 毫秒），而 Istio 的 Envoy 在 **22ms** 到 **156ms** 之间——从多 50% 到多 10 倍。

再次说明，这不是完全公平的对比。这是针对某一个应用、某一种配置的内部基准，毫无疑问 Istio 的一些设计决策在这里起了很大作用。但 Istio 是由世界级工程师构建的，要点在于：如果 Linkerd 构建在 Envoy 之上，我们就得自己做出许多同样的设计决策。

*Tl;dr*：在 service mesh 这个语境下，Linkerd2-proxy 实际使用的系统资源只是 Envoy 的一小部分。

### 安全

最后一点也许最偏理念：安全。数据面的安全对任何 service mesh 都是*巨大的*关切。例如 Linkerd 在全球生产环境里被用来处理极其敏感的数据，从健康信息到个人身份信息，再到金融交易。

我们没有理由认为 Envoy 不安全。但即便它*是*安全的（尤其是在 170+ KLOC 的 C++ 代码这个规模上），它的安全也来自一个手工的、昂贵的过程：让大量非常聪明的工程师使用它、审查它、提交 CVE、修 bug，然后重复。这是软件安全的「传统流程」，它确实有效——至少在足够长的时间里。它同时也很昂贵、困难，并且容易失败。即使对最有经验的程序员来说，C++ 代码也以[难以](https://www.vice.com/en/article/a3mgxb/the-internet-has-a-huge-cc-problem-and-developers-dont-want-to-deal-with-it)[保证](https://en.wikipedia.org/wiki/Buffer_overflow#Choice_of_programming_language)[安全](https://alexgaynor.net/2020/may/27/science-on-memory-unsafety-and-security/)著称。

更根本地说，这不是我们想为 Linkerd 依赖的安全模型，也不是我们相信的系统编程安全的未来。为 Linkerd2-proxy 选择 Rust 是有意的：Rust 的内存安全让我们能自信地在 Linkerd2-proxy 里写出安全的代码，从而把「靠人发现问题」的依赖降到最低。这当然不是说 Linkerd2-proxy 不可能有安全漏洞！而是说它会更少；我们会更少依赖自己那点微薄的才能去避免漏洞；也会更少需要逼用户为了保持安全而做关键升级。

*Tl;dr*：Linkerd2-proxy 的 Rust 基础让我们对 Linkerd 数据面的安全有信心。

> 💡 **译注**：为什么这里把「语言选择」当成安全论证而不是实现偏好？因为 service mesh 的 sidecar 处理的是**解密后的明文流量**——mTLS 在 sidecar 处终结，代理内部拿着完整的 HTTP 请求与响应。也就是说，一个内存越界写漏洞在 sidecar 里能直接读到别人的业务数据，而不只是让进程崩掉。C++ 的这类缺陷要靠 code review、fuzzing 与 CVE 流程在事后收敛；Rust 把「释放后使用」「缓冲区溢出」在编译期就挡掉。作者承认这不等于零漏洞，但把风险从「取决于审查覆盖度」变成「取决于编译器规则」，这是可预测性的差别。

## Linkerd 能不能用 Envoy？

简单、资源消耗与安全，是我们不采用 Envoy 的三个驱动因素。不过，我们确实相信 proxy 的选择归根到底是实现细节。虽然我们在 Linkerd2-proxy 上投入了巨量资源，我们也会周期性重新评估 Envoy。我可以明确地说：如果有一天对我们的用户而言权衡倒向了 Envoy，我们会毫不犹豫地采用它。

不过，对打算采用 service mesh 的人，我们的建议很简单：忽略噪音。你的工作不是「用一个 service mesh」，也不是「采用 Envoy」，甚至不是「只用 CNCF 技术」。你的工作是清楚理解你要解决的问题，然后挑出解决它最好的方案。而且无论你挑什么，你都得长期与它共处——所以确保你的决定基于具体需求和被充分理解的工程取舍，而不是时尚或潮流。

## FAQ

### 那为什么*那么*多 service mesh 用 Envoy？

因为自己写一个现代、可扩展、高性能的网络（micro-）proxy *很难*。是*真的很难*。构建 Linkerd2-proxy 以及让它成为可能的那些 Rust 网络库，是很多人过去几年投入的巨大努力。除非你的项目同时具备技术实力和*意愿*去接受这个挑战，否则直接用 Envoy 要容易得多。

### 但 Envoy 不就是 service mesh 的「标准」吗？

不是。[6] *标准*是互操作性所必需的东西。对 service mesh 而言真正重要的*标准*是 TCP、HTTP，或者像 [SMI](https://smi-spec.io/) 这样让工具能构建在 service mesh 之上的东西。（例如这个出色的例子：[Argo 通过 SMI 驱动 Linkerd 做金丝雀发布](https://argoproj.github.io/argo-rollouts/getting-started/smi/)。）

Envoy 作为 service mesh 数据面 proxy 的热门选择不是标准，只是共性。让 Envoy 成为「service mesh 标准」意味着什么？意味着我们可以保留数据面、只换控制面？意味着不同控制面能操作同一个数据面？这些往好了说也是牵强的用例。

### 但如果我们有「必须用 Envoy」的需求呢？

我认为那不是真实需求。你的工作不是采用某个特定技术，你的工作是解决一个问题。

如果你的问题是「我们需要构建一个可靠、安全、可观测的 Kubernetes 平台，又不愿付出疯狂的复杂度代价」，那我强烈建议你看看 Linkerd。

### 今天有哪些人在生产里用 Linkerd2-proxy？

所有用 Linkerd 的人都在用 Linkerd2-proxy。这意味着你能在 Nordstrom、Microsoft、H-E-B、Chase、Clover Health、HP 等公司的关键生产架构里找到 Linkerd2-proxy 在支撑。

### 其他 service mesh 项目能用 Linkerd2-proxy 吗？

不太能。但任何有兴趣构建高性能超轻量网络 proxy 的人，当然可以使用驱动 Linkerd 的那些底层 Rust 网络库。

### 听起来很棒！我该怎么上手 Linkerd？

我就知道你会问。你可以在大约 5 分钟内装好 Linkerd，包含 mutual TLS，零配置。从我们的[上手指南](https://linkerd.io/2/getting-started/)开始。

## Linkerd 属于所有人

Linkerd 是一个社区项目，由[云原生计算基金会](https://www.cncf.io/)托管。Linkerd [承诺开放治理](https://linkerd.io/2019/10/03/linkerds-commitment-to-open-governance/)。如果你有功能请求、问题或意见，我们很乐意你加入我们快速成长的社区！Linkerd 托管在 [GitHub](https://github.com/linkerd/)，我们有一个活跃的社区，在 [Slack](https://slack.linkerd.io/)、[Twitter](https://twitter.com/linkerd) 与[邮件列表](https://linkerd.io/2/get-involved/)上。来一起玩吧！

## 脚注

1. 而且，虽然 Envoy 很棒，最近那批低热量厂商——他们把自己挂在 Envoy 上、把 Envoy 宣传成通往 service mesh 的唯一正道、因为 Linkerd 不「支持」Envoy 就顺手踩一脚（好像那是什么必须项）——则绝对*不*棒。[↩︎](https://linkerd.io/2020/12/03/why-linkerd-doesnt-use-envoy/#fnref:1)
2. 毕竟「service mesh」这个词就是 Linkerd 发明的，看看它把我们带到了哪里。[↩︎](https://linkerd.io/2020/12/03/why-linkerd-doesnt-use-envoy/#fnref:2)
3. 使用出色的 [scc](https://github.com/boyter/scc) 工具，2020 年 11 月前后在 Envoy 仓库里运行 `scc source include` 测得。[↩︎](https://linkerd.io/2020/12/03/why-linkerd-doesnt-use-envoy/#fnref:3)
4. 同样地，2020 年 11 月前后在 linkerd2-proxy 仓库里运行 `scc linkerd linkerd2-proxy` 测得。[↩︎](https://linkerd.io/2020/12/03/why-linkerd-doesnt-use-envoy/#fnref:4)
5. 当然，代码复杂度不一定转化成用户可见的复杂度。有人会问：一个基于 Envoy 的 service mesh 能否成功地把 Envoy 的复杂度*包*起来，让最终用户不必发展运维专长？完整回答这个问题超出了本文范围（毕竟本文讲的是 Linkerd！），但翻一翻 [Istio 里 300+ 个提到 Envoy 的未关闭 issue](https://github.com/istio/istio/issues?q=is%3Aissue+is%3Aopen+envoy+sort%3Acomments-desc) 至少可以看出，这并不平凡。[↩︎](https://linkerd.io/2020/12/03/why-linkerd-doesnt-use-envoy/#fnref:5)
6. 我们听到这个说法通常来自基于 Envoy 的 service mesh 厂商，一般是因为他们没有好的技术论证可以退守。[↩︎](https://linkerd.io/2020/12/03/why-linkerd-doesnt-use-envoy/#fnref:6)

## 总结

- 本文的论证结构值得学：先承认对手优秀，再把问题重新定义为「在特定位置上谁更合适」，最后用可测量的三个维度（复杂度、资源、安全）分别给出证据。
- 复杂度与资源那两组数字都来自作者自家基准，原文也主动标注了「非同口径」「非公平对比」。引用这些数字时，务必带上这个限定，否则会变成营销素材。
- 「Envoy 是 service mesh 标准」这个说法在技术上站不住：真正需要标准的是互操作层（TCP/HTTP/SMI），数据面实现的热门程度只是共性。
- micro-proxy 路线的门槛常被低估：自研高性能网络代理需要多年投入与特定语言生态（Rust + Tokio/Tower/Hyper），这不是多数团队该走的路。
- 作者的自我修正机制值得注意——明确说会周期性重新评估 Envoy、权衡倒向就切换。这意味着「用不用 Envoy」在该项目里是实现细节，不是身份认同。
