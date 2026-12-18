# Prometheus monitoring mixins 如何让有效的可观测性策略惠及所有人

> 原文标题：How Prometheus monitoring mixins can make effective observability strategies accessible to all
> 原文链接：https://grafana.com/blog/how-prometheus-monitoring-mixins-can-make-effective-observability-strategies-accessible-to-all/
> 发布日期：2021-01-15

---

## 核心要点

- Prometheus monitoring mixins 是一套基于 jsonnet 的分发格式，把逻辑相关的 Grafana dashboard 与 Prometheus 告警/记录规则打成一个可复用包。
- 它最关键的机制是「变量注入与覆盖」：上游作者不必先假定你的 etcd 集群是 3 节点还是 5 节点，同一份 mixin 可以适配不同部署形态。
- Kubernetes mixin 证明了这条路能撑住极复杂的系统；Grafana Labs 自己用 Tanka 管理云平台的大量 o11y 对象，Grafana Cloud integrations 也由 mixin 驱动。
- 问题在于 mixin 的「长尾」没有自然生长：大多数 mixin 仍出自 Tom Wilkie、Frederic Branczyk 及其圈子，社区贡献远未形成规模。
- 三个具体障碍：jsonnet 是纯文本工作流、缺乏即时反馈；消费方要在脑子里把 jsonnet 编译成 JSON/YAML 再预测效果；通用面板终究要本地知识来调，而复制面板就脱离了上游更新。
- Grafana Labs 给出的方向是原型化改进，目标是打通 mixin 全生命周期、把大颗粒产物拆成可复用零件，并可能考虑换掉 jsonnet（例如 CUE）。

## 导读

这篇文章回答的是：mixin 这个已经存在三年的想法，为什么没有像预期那样被广泛采用，以及要让它真正承担起「对抗云原生复杂度爆炸」的角色还需要做什么。文章从 mixin 的设计初衷、已经验证的成功案例（Kubernetes mixin）讲到三个具体的落地障碍，态度相当直白。读完你会明白 mixin 的变量注入点为什么是它的灵魂，也会明白为什么「inline 一段 JSON」在实践中总是打败「维护一个 mixin」。

---

三年前，Tom Wilkie 和 Frederic Branczyk [勾勒出](https://grafana.com/blog/2018/09/13/everything-you-need-to-know-about-monitoring-mixins/?pg=how-prometheus-monitoring-mixins-can-make-effective-observability-strategies-accessible-to-all&plcmt=in-text)了 [Prometheus monitoring mixins](https://monitoring.mixins.dev/) 的想法。这是一种基于 jsonnet 的包格式，用来把逻辑相关的 Grafana dashboard 与 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-prometheus-monitoring-mixins-can-make-effective-observability-strategies-accessible-to-all&plcmt=in-text) 告警和规则分组、分发。其[前提](https://docs.google.com/document/d/1A9xvzwqnFVSOZ5fD3blKODXfsat5fg6ZhnKu9LK3lB4/edit)[是](https://docs.google.com/document/d/1oXfthGcAOMriy7PEqrq_E8ecz1U_Jyn3QYqEWoHN7S8/edit#)：可观测性世界需要一种机制，让系统作者不仅能把指标吐出来，还能给出「怎么用这些指标正确监控这套系统」的指引。

为这个前提服务，mixin 引入的最重要的一件事，是借助 jsonnet 让用户能够通过注入和覆盖变量，即时定制 mixin。能注入、能覆盖，上游作者才可能做出有用的对象，而不必先替你决定——比如你的 etcd 集群到底该有 3 个还是 5 个节点。

这件事的重要性此后只增不减。云原生的爆发式增长仍在继续，随之而来的是生产系统复杂度和数量的单调增长。除了最大的那些玩家，这种增长把有效的可观测性策略推得越来越远，运维信心也一并远去。mixin 有潜力缓解甚至逆转这一趋势：把这份责任中属于开源的那部分交还给开源社区本身，而不是要求每个组织一遍又一遍地重复造同一批运维产物。

而且 mixin 是管用的！[Kubernetes mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 立下了 mixin 的水位线，证明这个方法从根本上能扛住 Kubernetes 那种高耸的复杂度。我们在 Grafana Labs 广泛使用 mixin。借助 [Tanka](https://grafana.com/oss/tanka/?pg=how-prometheus-monitoring-mixins-can-make-effective-observability-strategies-accessible-to-all&plcmt=in-text)，我们用 mixin 管理云平台上大量的 o11y 对象。它们也支撑着[让 Grafana Cloud 上的 metrics、logs、traces 能快速上手的那些集成](https://grafana.com/blog/2021/01/13/how-to-get-started-quickly-with-metrics-logs-and-traces-using-grafana-cloud-integrations/?pg=how-prometheus-monitoring-mixins-can-make-effective-observability-strategies-accessible-to-all&plcmt=in-text)——而且我们现在正以越来越快的节奏发布它们！

但 mixin 的「长尾」……嗯，既没有我们希望的那么长，也没有那么自然生长。我们知道的那些 mixin，大多出自 Tom、Fred，或者认识他们、和他们共事的人。如果 mixin 真要在现实意义上抵消云原生持续的复杂度爆炸，这一点必须改变。

所以，本着 Grafana Labs 对支撑我们的开源世界保持开放和诚实的精神，我们来聊点不确定的未来。

## mixin 面临的挑战

提升采用率这件事，大概更像艺术而非科学。哪些是最关键的制约因素，很少一目了然，因此该往哪里使劲也不清楚。不过我们在 Grafana Labs 内部已经密集讨论了好几个月，有几件事开始清晰起来。

第一，产出 mixin 既不算难到可怕，也谈不上轻松。[mixtool](https://github.com/monitoring-mixins/mixtool) 能帮忙做点脚手架和 CI 检查，但 jsonnet 大体上还是一个以文本为中心的工作流。用户得自己想办法搭出一个能跑的环境，在里面创建并测试规则、dashboard 和告警。如果要从 Jupyter notebook 这类交互式数据科学工具的关键作用里学到什么教训，那就是：我们不能指望人们在无法立即看到自己操作效果的情况下，还能愉快地查询、处理、操作数据。

![mixin 的生产与消费链路：作者写 jsonnet 库，mixtool 做 lint 与单元测试，消费方注入变量渲染成 dashboard JSON 与规则 YAML，最后落到 Grafana 与 Prometheus。链路越往右，越依赖本地知识。](/images/posts/grafana/577-how-prometheus-monitoring-mixins-can-make-effective-observability-strategies-accessible-to-all/01-mixin-lifecycle.svg)

消费 mixin 也有类似的麻烦。以文本为中心，意味着我们要求用户在脑子里把 jsonnet 求值成 dashboard JSON 和规则/告警 YAML，再预判把这些应用到 Grafana 和 Prometheus 之后会产生什么效果。哪怕对最懂行的人来说，这都是不小的认知负担；对我们其余人来说，真的需要在批准一个 PR 之前先看到应用后的效果，才敢说有信心。

这当然不是无解的——「跑一个 Grafana 和 Prometheus 的 dev 实例来测嘛！」但这会放大另一个工作流问题。mixin 默默假设你的组织已经梳理出一条顺畅、结构化的路径：把合适的变量注入 mixin 的 jsonnet，再把结果变换成运行中的 Grafana 与 Prometheus 对象。同样，我们在 Grafana Labs 靠 Tanka 处理这件事，但 Tanka 的范畴比这更宽，未必能和组织已经选定的其他基础设施管理工具严丝合缝地共处。

> 💡 **译注**：这段点出的是 mixin 的分发模型里一个隐含契约——mixin 只负责「产出 JSON/YAML」，而「怎么把变量喂进去、怎么 apply」被留给了消费方。所以同一个 mixin，用 Tanka、用 Helm、用 CUE、或者纯 `jsonnet` CLI 加 `kubectl apply`，体验完全不同。这正是 jsonnet 分发格式的软肋：它规范化了「产物」，却没有规范化「装配」。

最后，即便在最理想的情况下，来自某个上游的通用 dashboard/告警/规则终究是……通用的。无论 mixin 允许你传入多少变量，有些问题真的只能靠本地知识来回答。（我这个 dashboard 上该放哪些面板？为什么？）它们在你起步时可能很有用，甚至不可或缺，但人们通常会到达一个节点，需要做调整，甚至干脆自己写。jsonnet 允许你这么做，但从各处合并、覆盖配置会变得绕且乱，进一步加剧前面说的消费端难题。而虽然你随时可以复制一份 dashboard，这样的副本就与发布列车脱钩了，再也拿不到上游更新。

我的直觉是：正是日常使用与维护上的这些挑战，加上打造顺畅工作流的复杂度，让 mixin 的投资回报率变得可疑。又因为[内联一段 JSON/YAML](https://bit.ly/345SVpo)、或者[直接引用 Grafana marketplace 上的 dashboard](https://bit.ly/3768qzJ) 实在太容易，现实世界里通常发生的正是这个。

## 搅动一下

我们希望把这项工作上的过程公开——等它不再只是把人扔进一台「点子搅拌机」之后。为此，带着上面这些挑战，我们正准备开始做一些原型。和所有原型一样，我们无法确知它最终会落到哪里。但有两个总体目标：

- 把 mixin 的完整生命周期——从生产到消费——理顺并更好地管理，同时保持对「\*-as-code」精神的友好。
- 把 mixin 提供的相对大的东西（比如整块 dashboard）拆解，这样当人们走出 mixin 提供的默认值时，手上有真正能复用的零件，而不是只能复制粘贴。
- 让 mixin 的生产对内部系统和对开源系统一样有用。

这可能意味着要离开 jsonnet（[CUE](https://cuelang.org/)，有人要吗？）。也可能不是！我们会边做边学、边分享，并把这一切带给更广的开源 mixin 社区。毕竟 mixin 不是只属于我们、可以由我们单方面改变的。

就个人而言，我对一种可能性相当兴奋：我们新的 [Grafana Cloud](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text) [免费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=how-prometheus-monitoring-mixins-can-make-effective-observability-strategies-accessible-to-all&plcmt=in-text)能面向开源作者支撑起完整的 mixin 开发生命周期——「把 Grafana 当 IDE 用！」我们认为这里有巨大的潜力，既能减轻运维负担，也能让整个可观测性学科对每个写软件的人更可及。让我们[把指标民主化](https://grafana.com/blog/2015/09/30/democratize-metrics-what-does-it-mean?pg=how-prometheus-monitoring-mixins-can-make-effective-observability-strategies-accessible-to-all&plcmt=in-text)吧！

---

## 总结

- **mixin 的核心资产是变量注入点，不是面板本身**：面板谁都能抄，但「同一份 mixin 适配 3 节点与 5 节点 etcd」这种参数化能力，才是它能被上游统一维护的原因。
- **它已在大规模场景被验证**：Kubernetes mixin 与 Grafana Cloud integrations 都是活证据；问题不在可行性，而在扩散速度。
- **扩散慢的根因是反馈回路太长**：jsonnet → JSON/YAML → 应用到 Grafana/Prometheus，每一步都要在脑子里模拟，作者拿 Jupyter 的交互体验作对比，说明这不是「难」，而是「看不见效果」。
- **通用默认值有天花板**：变量再多也替代不了本地知识，用户迟早要改；而「复制一份面板」的做法会切断上游更新，这是 mixin 生态里最难调和的张力。
- **作者给出的方向是拆解而非替换**：把整块 dashboard 拆成可复用零件、公开改进过程、甚至评估 CUE，都比再造一个分发格式更对症。

> 💡 **译注**：三年后再回看这篇文章，作者担心的「长尾不足」基本应验了——mixin 生态仍以少数核心仓库为主，而 Grafana 自己的答案走向了另一条路：用 integrations（以及后来的 Alloy）把「采集 + 面板 + 告警」做成产品化的一键装配。也就是说，mixin 没输在理念，输在「装配体验」这件它本来就不打算负责的事上。
