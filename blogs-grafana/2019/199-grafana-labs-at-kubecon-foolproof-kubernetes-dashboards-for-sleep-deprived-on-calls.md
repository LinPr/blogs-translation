# KubeCon 上的 Grafana Labs：给睡眠不足的 on-call 工程师的无懈可击 Kubernetes 仪表盘

> 原文标题：Grafana Labs at KubeCon: Foolproof Kubernetes Dashboards for Sleep-Deprived On Calls
> 原文链接：https://grafana.com/blog/grafana-labs-at-kubecon-foolproof-kubernetes-dashboards-for-sleep-deprived-on-calls/
> 发布日期：2019-05-30

---

## 核心要点

- Grafana Labs UX 总监 David Kaltschmidt 在 KubeCon 2019 提出「仪表盘成熟度模型」（Dashboarding Maturity Model，DMM），把团队的仪表盘实践分成低、中、高三个层级，用来对齐团队、让组织内的仪表盘趋于一致。
- 低成熟度的三个信号：仪表盘克隆失控（一直开着 copy tags 导致标签语义漂移）、没有版本控制、靠翻文件夹「浏览」找仪表盘。
- 中成熟度的抓手是模板变量加有章法的建模方法：服务用 RED（请求率、错误率、耗时），资源用 USE（利用率、饱和度、错误），再用树状汇总或对数下钻把问题定位到层级。
- 表达力靠两件事：按数据量级把同一个服务拆到不同仪表盘（避免 1000 倍的差异把错误淹没），以及用颜色和按 Y 轴归一化让人一眼判断「有没有问题、还剩多少余量」。
- 高成熟度靠「设计上的一致性」：用 grafonnet（Jsonnet）、grafanalib（Python）这类脚本库把面板样式编码进高阶函数，变更集也从巨大的 JSON 变成几条查询的 diff。
- 最终底线只有一句：仪表盘实践应当降低认知负荷，而不是增加它。

## 导读

这篇是 KubeCon 2019 一场分享的整理稿，回答的问题是：值班（on-call）时明明有一堆仪表盘，为什么排查 Kubernetes 问题还是那么痛苦？Kaltschmidt 的答案不是「再多画几个面板」，而是把仪表盘实践本身分成三级成熟度，并逐级给出可落地的做法：从克隆失控、无版本控制这类坏习惯，到模板变量与 RED/USE 方法，再到用代码生成仪表盘。读完你能拿到一套自评清单——你的团队卡在哪一级，下一级该做什么——以及「为什么层级化仪表盘能在半夜三点帮上忙」的具体理由。

---

我们都遇到过这种情况：突然之间，所有人都联系不上了，只剩你一个人在值班。

Grafana Labs 的 UX 总监 David Kaltschmidt 就碰上过——他当时的合伙人、Grafana Labs 产品副总裁 Tom Wilkie，那个周末去看音乐节了。

「Tom 和我几年前一起创办了一家公司，我更像是个前端的人，后端和 devops 的活儿都是 Tom 干的，」Kaltschmidt 回忆道。「然后有个周末 Tom 说：『David，我要去一个重金属音乐节，服务器就归你看了。』」

「我当时慌得不行，」他承认。「一次轻松的值班，才有余地做调试和跟进，比如写点新功能、减少些重复劳动。而一次艰难的值班会把开发者逼成防御姿态，基本上只是在响应事故，每一分钟都很要命。」

「我当时就一个念头：千万别在 Tom 睡在某个帐篷里的时候出事，」Kaltschmidt 说。

为了让大家再也不用为值班失眠，Kaltschmidt 在 KubeCon 2019 上分享了他打造无懈可击 Kubernetes 仪表盘的[技巧与窍门](https://youtu.be/YE2aQFiMGfY)。

在 Kubernetes 语境里值班，一开始是「让人懵的」，Kaltschmidt 说。「这个过程之所以难，是因为你必须在好几个维度、以及 Kubernetes 的所有概念之间做排查。」

而这种排查，一半是找到问题，一半是排除「问题不在的地方」——Kaltschmidt 的说法是，把那些「问题并不在此」的可能性一一消掉。

为了帮上忙，Kaltschmidt 提出了仪表盘成熟度模型（Dashboarding Maturity Model，DMM）：一个三层的方法论，既能帮团队对齐，也能让组织内部的仪表盘更一致；同时它还能给单个工程师一份成长路线图，告诉他要怎么进入下一级。

*（原文此处有一张标为「maturity levels」的配图）*

### 低成熟度

下面是低成熟度仪表盘的三个迹象，它们说明团队根本没有有效的策略。

**散乱增殖（Sprawl）**：仪表盘被随意复制，越滚越多，直到无法管理。「Grafana 让修改仪表盘变得非常容易，」Kaltschmidt 说。但也正因如此，很容易忘记关掉「copy tags」这个选项。

「你当初用它大概是出于好意。但后来别人克隆了这个仪表盘、开着 copy tags 没关，却又改动了某个在语义上正好对应你某个标签的东西，」Kaltschmidt 说。「于是这些仪表盘就分叉了。等你之后用那些标签去找东西，你会得到一长串仪表盘，而它们已经不再代表标签原本的含义。」

**没有版本控制**：改完仪表盘，不经过版本控制直接按保存，会发生什么？「如果你用的是标准的 Grafana 实例，既不备份数据、也不把仪表盘 JSON 放进版本控制，哪天 Grafana 没了，你就等着遭殃吧，」他说。

**靠浏览找仪表盘**：另一个同样属于低成熟度的症状是「浏览式查找」。「如果你发现自己总在到处翻——一层层进文件夹，来回跳着找那个对的东西——这种动作恰恰是成熟用户想摆脱的，」Kaltschmidt 说。

### 中等成熟度

下面这些是 Grafana 官方认可的管理监控仪表盘的方法。

**模板变量（Templated Variables）**：没必要给 Kubernetes 的每个节点都做一个仪表盘，因为被跟踪的那些量——比如 CPU 使用率或每核使用率——在所有节点上都出现在同一套面板布局里。

在 Grafana 里，节点可以注册成[模板变量](https://grafana.com/docs/reference/templating/?pg=grafana-labs-at-kubecon-foolproof-kubernetes-dashboards-for-sleep-deprived-on-calls&plcmt=in-text)，用户通过下拉框就能在所有实例之间切换。「如果你足够聪明，」Kaltschmidt 说，「还可以把这件事做成更高一层的模板变量，用来在多个数据源之间切换。这样你基本上就能访问一大堆不同的集群。」

**有章法的仪表盘（Methodical Dashboards）**：有几个仪表盘方法论，能帮你在 Kubernetes 的各个维度上理清「可能出什么问题」。

对服务而言，RED 方法衡量每个服务的请求率、错误率和耗时。可以看看 Tom Wilkie 对这套方法的[综述](https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/?pg=grafana-labs-at-kubecon-foolproof-kubernetes-dashboards-for-sleep-deprived-on-calls&plcmt=in-text)。

对资源而言，[USE 方法](http://www.brendangregg.com/usemethod.html)衡量利用率（utilization）、饱和度（saturation）和错误（errors）。在下面的例子里，这些仪表盘来自 [Kubernetes monitoring mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin)。

*（原文此处有一张标为「kube mixin1」的配图）*

上图展示的是一个节点代表什么，以及一个节点可能出哪些问题。

*（原文此处有一张标为「kube mixin2」的配图）*

上图是该仓库里一组关于持久卷（persistent volumes）的仪表盘，同时也能看到其他可用的仪表盘。

**层级化仪表盘（Hierarchical Dashboards）**：这类方法论擅长用聚合查询给出汇总视图，再借助树结构或者对数的下钻（logarithmic drilldown）精确定位问题所在。

「它们在排除法上真的很有用。你可以在高层的树状仪表盘里很快确认一切正常，然后直接跳到下一个，」Kaltschmidt 解释说。

*（原文此处有一张标为「hierarchical1」的配图）*

一个层级的例子是：集群 → 命名空间 → Pod。所有这些查询都得按某种方式组织，使得不管是下一层还是上一层，都能以有意义的方式把这些指标聚合起来。但接下来的问题就是：你如何在层级之间跳转？

*（原文此处有一张标为「hierarchical2」的配图）*

在 Grafana 内部，会有一个按命名空间拆解的集群视图。这些查询里的拆解维度永远指向下一层，所以你可以用表格里的下钻链接进入下一层。这也是 [Kubernetes monitoring mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 的一部分。

**服务层级（Service Hierarchies）**：用同一块仪表盘，你就能看到数据如何流经一个应用。

*（原文此处有一张标为「service」的配图）*

这是用 RED 方法做的视图，每个服务一行，左边是请求率和错误率，右边是延迟的耗时分布。

「这里特别有力的地方在于：你能在最上面看到『本地答案』——也就是对用户响应负责的那一层——它没有变红，说明用户不会看到错误。但明显有问题，因为下面的仪表盘是红的，」Kaltschmidt 解释说。

「如果我们看这个 app，它有点红。我们知道这个 app 依赖数据库的数据，而数据库也红，那就有了一个直觉：错误可能出在数据库，」他说。「所以这种纵向的层级，天然地把我引向『系统哪里不工作』的猜测。」

**有表达力的仪表盘（Expressive Dashboards）**：「有一件事要记住：有时候把一个服务或一个 app 拆成两块仪表盘是值得的，主要原因是量级可能差得很远，」Kaltschmidt 建议。

*（原文此处有一张标为「expressive split」的配图）*

例如，Grafana 跑在 Cortex 上，Cortex 是一个基于 Prometheus 的服务，数据吞吐很大。「如果量级一直在 1000 倍这种水平，那么读路径上任何错误，如果放在同一块仪表盘里、又被聚到一起，在视觉上就被淹没了，」Kaltschmidt 说。

**有表达力的图表（Expressive Charts）**：让你的仪表盘「真正有表达力」的一个窍门是用颜色，让人一眼得到关于状态的提示，Kaltschmidt 说。

*（原文此处有一张标为「expressive color」的配图）*

在上面的图里，200 秒是绿色、500 秒是红色，「这能帮你快速得出关于这个 app 状态的结论，」Kaltschmidt 说。

Kaltschmidt 还建议把图表按 Y 轴归一化，「这样你能立刻感觉到某个东西有多忙」。这对跟踪「资源被打满」这类情况的仪表盘特别有用，比如 CPU。

*（原文此处有一张标为「normalized」的配图）*

再举一个来自 [Kubernetes monitoring mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 的例子：上图是一个集群，每条线代表一个节点。但你没法从图上看出各节点有多少 CPU，因为机器规格可能不一样。

「如果我们按 CPU 数量、或者按整个集群来归一化，就能明确地说：集群里大量资源正在被使用，一路逼近 100%，」Kaltschmidt 指出。「这非常有力，因为你省掉了『还剩多少空间』这个推断过程带来的认知负担。」

**定向浏览（Directed Browsing）**：模板变量会让「随便翻翻」仪表盘这件事变得不那么方便——而这恰恰是好事。

「你其实就不该只是在仪表盘里到处点，尤其是当你有三级层级的时候，」Kaltschmidt 说。「这会促使你去用告警。」

**管理仪表盘（Managing Dashboards）**：最后一个问题：仪表盘的代码本身该存在哪里？「Grafana 内部正在推进几件事，其中最重要的是改进 provisioning 工作流，」Kaltschmidt 说。

感兴趣的开发者可以看 Grafana 的[设计文档](https://docs.google.com/document/d/1M28_aAZRb8EqZ5dXvmV1IJfwCa2NEbe7LhBXe7aCdeY/edit#heading=h.5x0d5h95i329)，或者到 [GitHub](https://github.com/grafana/grafana/issues/13823) 上的 issue #13823 留言。

### 高成熟度

在 devops 组织里，有时候大家明明知道好实践，却仍然会偏离它。下面这些做法能让一致性「由设计保证」。

**脚本库（Scripting Libraries）**：[grafonnet](https://github.com/grafana/grafonnet-lib)（Jsonnet）和 [grafanalib](https://github.com/weaveworks/grafanalib)（Python）这类脚本库提供高阶函数，用来生成特定类型的仪表盘，Kaltschmidt 说。

「重要的是，这些函数可以把某些东西编码进去，比如一个查询面板，」他说。「只要你用这个函数，就能保证所有被创建出来的行和仪表盘共享同一种风格。不再需要为『到底要不要用线填充』吵一架……而且你在整个组织范围内保证了面板足够相似，让人能快速找到答案。」

脚本库最大的好处之一是变更集更小。「用高阶函数，你就不用再对付那些巨大的 JSON 了，因为你只需要比较查询的改动。」

**Mixin 或其他经过同行评审的模板**：Mixin 是一组经过同行评审的仪表盘和告警，对任何组织来说都是很好的资源。

「我一直在展示的这些 mixin 是用 Jsonnet 写的，但你完全可以把里面的查询抽出来，用在你自己的仪表盘实践中。想看看别人怎么用 Prometheus 监控 Kubernetes，这是非常好的材料，」Kaltschmidt 说。

想了解更多关于 Kubernetes mixin 的信息，可以看[这篇博客](https://grafana.com/blog/2018/09/13/everything-you-need-to-know-about-monitoring-mixins/?pg=grafana-labs-at-kubecon-foolproof-kubernetes-dashboards-for-sleep-deprived-on-calls&plcmt=in-text)。

### 未来的辅助工具

Grafana 正在改进工作流，将来会在浏览器里提供一个可以直接实时编辑 JSON 的编辑器。「但那还是以后的事，」Kaltschmidt 说。

在那之前，「有一套仪表盘策略是好事。先从『有章法地使用仪表盘』这个目标开始，下一步再追求『一致性由设计保证』，」Kaltschmidt 说。

但永远别忘了：「你的仪表盘实践应当降低认知负荷——而不是增加它。」

> 💡 **译注**：为什么「层级化仪表盘」在半夜三点特别值钱？因为 on-call 时最稀缺的资源不是数据，而是注意力。低成熟度的做法是「把所有东西画在一起」，人需要靠肉眼在一堆面板里做模式匹配；层级化的做法相当于把排查变成一次二分查找：先用聚合查询确认「这一层是好的」，于是整棵子树都可以跳过，剩下的搜索空间就被砍掉一大半。Kaltschmidt 举的「顶层不红、下层红」的例子，本质上就是在用仪表盘的上下布局编码「用户可见的 SLI」与「内部依赖」之间的因果链，让你从「用户没受影响但系统有病」这个矛盾出发，顺着红色往下走。反过来说，如果你发现自己在仪表盘之间反复来回切，那通常不是仪表盘不够多，而是层级没设计对——这也是为什么他把「靠浏览找仪表盘」列为低成熟度的信号。

## 总结

- DMM 的价值不在「分级」本身，而在于它把「仪表盘好不好」从审美问题变成了组织问题：散乱增殖、无版本控制、浏览式查找，本质都是缺少约定与自动化。
- 中等成熟度的核心是两件事的组合——模板变量消除重复，RED/USE 提供建模的坐标系；没有坐标系，模板变量只会让你更快地在错误的面板间切换。
- 层级化仪表盘真正省的是注意力：聚合视图用来快速排除，下钻链接用来收敛范围，两者必须成对出现，否则就退化成「到处点」。
- 归一化（按 CPU 数、按集群）和语义化配色，是把「需要心算」的图表变成「可以直接下结论」的图表；代价是同一份数据不再适合做绝对值比较。
- 高成熟度的关键收益是变更集变小：用 grafonnet/grafanalib 把样式编码进函数后，review 的是查询 diff 而不是几百行 JSON——这是「一致性由设计保证」能落地的前提。
- 适用边界：这套模型假设你已经有 Grafana 和一定量的指标；对于刚开始做监控的团队，先补 RED/USE 所需的数据，再谈仪表盘治理，顺序反了会变成空转。

