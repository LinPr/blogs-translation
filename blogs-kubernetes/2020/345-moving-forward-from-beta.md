# 从 Beta 继续向前

> 原文标题：Moving Forward From Beta
> 原文链接：https://kubernetes.io/blog/2020/08/21/moving-forward-from-beta/
> 发布日期：2020-08-21
> 原文作者：Tim Bannister（The Scale Factory）

---

## 核心要点

- Kubernetes 特性的生命周期是 alpha → beta → GA（stable）：alpha 默认关闭、靠 feature gate 打开；**beta 默认开启**，但 feature flag 仍保留以便集群运维者退出；GA 承诺在当前大版本内保留。
- 长期以来「从 beta 到 GA」缺少激励：一旦默认启用用户就会用起来，而且 Kubernetes 的 API 约定保证未来 stable API 与最新 beta API 兼容，所以对象不会因为毕业而失效，谁都没有动力继续推——Ingress 早在 2015 年就进入 beta，直到 1.19 才 GA。
- 从 v1.20 起，SIG Architecture 引入硬性规则：**REST API 一旦进入 beta 就启动倒计时，三个版本（约 9 个月）内必须毕业到 GA 或发布新 beta 并弃用旧 beta**。
- 三个版本仍未毕业的 beta API，将在这个窗口结束后的第一个 Kubernetes 版本中被弃用；不存在「继续留在同一 beta 版本」的选项。
- 这条规则**只作用于 REST API**：`APIListChunking` 是 beta 特性但不是 REST API，目前没有自动弃用它的计划。
- 弃用的 API 在弃用后**再过 9 个月**会被移除，所以使用 beta API 的用户实际有约 18 个月完成迁移。

## 导读

这是一篇解释 Kubernetes 特性毕业机制为何要改的文章。它先讲清楚 alpha、beta、GA 三个阶段的默认行为差异，再指出一个激励错配：beta 默认开启意味着用户已经在用，而 API 兼容性承诺又保证对象不会因毕业而失效，于是把特性从 beta 推到 GA 变成一件没人着急的事——Ingress 在 beta 状态下待了五年就是证据。为此 SIG Architecture 定下规则：REST API 进入 beta 即启动三个版本的倒计时，不毕业就弃用。文章最后分别说明这对用户、贡献者和生态意味着什么。

---

在 Kubernetes 中，特性遵循一条[定义好的生命周期](https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/#feature-stages)。最初，它只是某个感兴趣的开发者眼中一闪的灵光。然后也许在线上讨论中被草草勾画，画在相当于「咖啡馆餐巾纸」的线上版本上。这些粗糙的工作通常会变成一份 [Kubernetes Enhancement Proposal](https://github.com/kubernetes/enhancements/blob/master/keps/sig-architecture/0000-kep-process/README.md#kubernetes-enhancement-proposal-process)（KEP），从那之后通常就变成了代码。

从 Kubernetes v1.20 及之后，我们会把重点放在帮助这些代码毕业为稳定特性上。

我提到的那个生命周期是这样的：

通常 alpha 特性默认不启用。你通过设置 feature gate 来打开它，通常是给每一个使用该特性的组件设置一个命令行参数。

（如果你通过 AKS、EKS、GKE 之类的托管服务使用 Kubernetes，那么运行该服务的厂商可能已经替你决定了启用哪些 feature gate。）

把一个已有的 alpha 特性提升到 beta 阶段有一套定义好的流程。这一点很重要，因为**beta 特性默认启用**，同时 feature flag 仍然保留，这样集群运维者想退出时可以退出。

一套类似但更彻底的毕业标准，管理着走向 general availability（GA，也叫「stable」）的过渡。GA 特性是 Kubernetes 的一部分，承诺在当前大版本内始终保留。

让 beta 特性默认开启，能让 Kubernetes 及其贡献者获得宝贵的真实世界反馈。但这里存在激励错配。一旦某个特性默认启用，人们就会用它。即便可能还有些细节需要收拾，Kubernetes 的 REST API 和约定决定了：任何未来的 stable API 都会与最新的 beta API 兼容——当某个 beta 特性毕业为 GA 时，你的 API 对象不会停止工作。

特别对于 API 及其资源来说，把特性从 beta 推到 GA 的动力，远弱于从 alpha 推到 beta。想要某个特性的厂商有充分理由帮忙把代码推进到「默认启用」这一步，而再往后这条路就没那么清晰了。

KEP 跟踪的不只是代码改进。本质上，任何需要向更广泛社区传达的事情都值得写一份 KEP。话虽如此，大多数 KEP 还是覆盖 Kubernetes 特性（以及实现它们的代码）。

你可能知道 [Ingress](https://kubernetes.io/docs/concepts/services-networking/ingress/) 已经在 Kubernetes 里待了一段时间，但你是否意识到它其实在 2015 年就进入 beta 了？为了推动事情向前走，Kubernetes 架构特别兴趣小组（SIG Architecture）有一个新思路。

## 避免「永久 beta」

对于 Kubernetes 的 REST API，当某个新特性的 API 进入 beta 时，倒计时就开始了。这个 beta 质量的 API 现在有**三个版本**（约 9 个自然月）的时间来：

- 毕业到 GA，并弃用这个 beta 版本；或者
- 推出一个新的 beta 版本（*并弃用上一个 beta*）。

需要明确的是，在这一点上**只有 REST API 受影响**。举例来说，*APIListChunking* 是一个 beta 特性，但它本身并不是 REST API。目前并没有计划自动弃用 *APIListChunking*，也没有计划弃用其他任何非 REST API 的特性。

如果某个 beta API 在三个 Kubernetes 版本之后仍未毕业到 GA，那么下一个 Kubernetes 版本将弃用该 API 版本。在发布窗口之后的第一个 Kubernetes 版本之后，REST API 没有继续停留在同一 beta 版本的选项。

![beta 倒计时的四个节点：进入 beta 即开始计时，三个版本内必须毕业或出新 beta；窗口后的第一个版本弃用，再过 9 个月移除。](/images/posts/kubernetes/345-moving-forward-from-beta/01-beta-countdown.svg)

### 对你意味着什么

如果你在用 Kubernetes，那么你很可能正在用某个 beta 特性。就像我说的，这类东西到处都是。除了 Ingress，你可能还在用 [CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/)、[PodSecurityPolicy](https://kubernetes.io/docs/concepts/policy/pod-security-policy/)，或者别的。还有更大的可能：你所在的控制平面至少启用了一个 beta 特性。

如果你在使用或生成使用 Ingress 这类 beta API 的 Kubernetes 清单，就需要计划修订它们。当前的 API 会按时间表被弃用（就是我前面提到的 9 个月），再经过 9 个月，那些被弃用的 API 会被移除。到那时，如果想跟 Kubernetes 保持同步，你应该已经完成迁移了。

### 对 Kubernetes 贡献者意味着什么

这里的动机相当清楚：让特性变稳定。保证 beta 特性终将被弃用，是一个相当大的额外动力，会促使想要这个特性的人继续投入，直到代码、文档和测试都准备好让该特性毕业为 stable，并且有几个 Kubernetes 版本的真实使用证据作为支撑。

### 对生态意味着什么

在我看来，这些看起来严厉的措施很有道理，对 Kubernetes 会有好处。通过一条适用于所有不同特别兴趣小组（SIG）的规则来弃用既有 API，有助于避免停滞并鼓励修复。

假设某个 API 进入 beta，而真实世界的经验表明它就是不对——从根本上说，这个 API 有缺陷。随着 9 个月倒计时在走，参与者就有手段也有正当理由去修订并发布一个能处理这些问题的 API。任何想继续用被弃用 API 的人当然可以——Kubernetes 是开源的——但他们的需求不必拖住该特性前进的步伐。

> 💡 **译注**：为什么偏偏要拿 REST API 开刀，而不是所有 beta 特性？因为 REST API 一旦发布就有兼容性包袱：Kubernetes 承诺 GA API 在当前大版本内不删除，而 beta API 虽然没有同样强的承诺，用户也已经把对象写进 etcd 了。特性（比如某个调度算法）可以在下一版悄悄换个实现，API 版本号（`networking.k8s.io/v1beta1`）却必须显式弃用、逐步移除——否则 etcd 里那些对象在升级后就成了无人能读的孤儿。所以倒计时机制只能施加在「有版本号、有存储形态」的 REST API 上。

## 总结

- **三个阶段的行为差异**：alpha 默认关闭、靠 feature gate；beta 默认开启但 flag 仍在；GA 承诺在当前大版本内保留。
- **问题不在技术而在激励**：beta 默认开启 + API 兼容性承诺，让「毕业到 GA」变成可做可不做，Ingress 从 2015 年的 beta 拖到 1.19 才 GA。
- **新规则是一段倒计时**：REST API 进入 beta 后有三个版本（约 9 个月）完成毕业或换新 beta，否则窗口后的第一个版本将其弃用。
- **迁移总时间约 18 个月**：9 个月弃用窗口 + 9 个月移除窗口；照此规划清单升级，就不会在版本跳跃时被卡住。
- **作用范围严格限定**：只对 REST API 生效，`APIListChunking` 等非 REST API 的 beta 特性暂时不受影响——不要把它误读成「所有 beta 都会自动弃用」。
- **对生态的长期收益**：跨所有 SIG 统一适用的弃用规则，既能逼出修复，也给「API 设计错了」留出一条体面的重来路径。
