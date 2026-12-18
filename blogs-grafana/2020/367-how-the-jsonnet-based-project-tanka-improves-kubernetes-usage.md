# 基于 Jsonnet 的项目 Tanka 如何改善 Kubernetes 的使用方式

> 原文标题：How the Jsonnet-based project Tanka improves Kubernetes usage
> 原文链接：https://grafana.com/blog/how-the-jsonnet-based-project-tanka-improves-kubernetes-usage/
> 发布日期：2020-03-12

---

## 核心要点

- Tanka 是 Grafana Labs 用 Jsonnet 重做 Kubernetes 部署的工具，出发点是一句直白的抱怨：YAML 没有抽象能力，只是「排版整齐的数据」。
- YAML 的真正痛点不是啰嗦，而是**多环境**：dev 和 prod 几乎一样却不能复用，只能整目录复制，改动一旦漏传就会造成配置漂移。
- Jsonnet 提供四个关键能力：functions、patches、imports、packages，分别解决复用、局部修改、拆分与分发。
- Grafana Labs 已用 Jsonnet 库把 memcached、Loki 等应用打成「装完就自带监控」的包——库、mixins（dashboard、告警）一起交付。
- 实测效果：在空的 `k3d` 集群上，30 行 Jsonnet 就能部署一个带 dashboard 的 Grafana 实例，全程约 7 分钟。
- 团队评估过 Helm，但认为「在已经很脆弱的 YAML 上做字符串替换」可读性太差，离真正关心的问题太远。

## 导读

这篇文章记录的是 FOSDEM 2020 上的一场分享，回答的是「Kubernetes 部署为什么不该继续用裸 YAML，以及替代方案长什么样」。结论不是「YAML 不好看」，而是它在多环境复用上结构性失效：dev 与 prod 无法共享代码，只能复制目录，于是每次改动都变成一场关于「有没有同步到所有环境」的赌博——凌晨三点被叫起来修故障时最怕的就是这件事。Jsonnet 用函数、补丁、导入和包管理把这层抽象补了回来，Tanka 则是让它落地的封装。读完你会理解这四个能力各自解决了什么具体痛点，以及 Grafana Labs 自己怎么用它管理基础设施。

---

在 [FOSDEM 2020](https://fosdem.org/2020/) 上，Grafana Labs 的软件工程师 [Tom Braack](https://grafana.com/author/tombraack/?pg=how-the-jsonnet-based-project-tanka-improves-kubernetes-usage&plcmt=in-text) 和 [Malcolm Holmes](https://grafana.com/author/malcolm/?pg=how-the-jsonnet-based-project-tanka-improves-kubernetes-usage&plcmt=in-text) 讲解了团队为什么以及如何开发 [Tanka](https://github.com/grafana/tanka)——一个基于 Jsonnet、可扩展的 Kubernetes 基础设施部署与管理工具。

他们还分享了 Grafana Labs 如何借助这个项目管理和监控自家基础设施，并演示了 Tanka 如何让部署 Grafana 实例变得更快、更高效。

## 为什么 YAML 从来就不是答案

YAML 不是每位开发者都喜欢的语言。（用 Braack 的话说：「[YAML 很烂](https://grafana.com/blog/2020/01/09/introducing-tanka-our-way-of-deploying-to-kubernetes/?pg=how-the-jsonnet-based-project-tanka-improves-kubernetes-usage&plcmt=in-text#yet-another-misplaced-language)。」）

YAML 本质上是按数据的样子铺开的，因此「它比一张纸聪明不了多少。那些花哨编程语言能玩的把戏，你一个都用不上，」Braack 说。「它并不完全符合我们的需求。」

为了说明问题，Braack 在 FOSDEM 现场把一份 Grafana 的 Kubernetes deployment 逐行拆解给听众看——同场 Grafana Labs 的工程师还分享了[把 Grafana 当作代码来配置](https://grafana.com/blog/2020/02/26/how-to-configure-grafana-as-code/?pg=how-the-jsonnet-based-project-tanka-improves-kubernetes-usage&plcmt=in-text)以及 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-the-jsonnet-based-project-tanka-improves-kubernetes-usage&plcmt=in-text) histogram 的隐秘历史。

Braack 从一份等价于 `docker run` 命令的清单讲起。「这些行里大部分根本没有表达力，」Braack 说。「屏幕上出现了四次 Grafana 这个词。凭什么？！」

更要命的是，一个组织很少只部署一次对象。现实里总有开发环境和生产环境。YAML 的局限在于它不允许工程师把同一份代码同时用于开发和生产——尽管这两者实际上几乎一模一样。能做的只有把整个目录复制一份。

「然后一旦你想加点东西，就得把这些改动传播到所有目录里，」Braack 说。如果改动漏网，配置就会出现严重漂移。

「想象一下凌晨三点 on call、需要修点东西。你先得把之前已经打过的补丁一个个补到还没同步的那些环境上，」Braack 指出。

于是问题来了：能做点什么？

## 采用 Jsonnet

Grafana Labs 考察了此前给 Kubernetes 增加抽象层的各种尝试。Helm 用模板做到了，但对团队不适用：在一个本就脆弱的语法上做字符串替换，可读性很差。

总体而言，Helm「离我们真正关心的东西太远了」，Braack 说。

于是 Jsonnet 登场——它来自 Google，基本上就是 JSON，但加了注释、变量、隐藏字段和一大批通用语言特性。

Jsonnet 最有用的几个方面包括：

### Functions（函数）

函数接收参数、返回任意类型的 JSON 对象，比如字典、数组、整数或布尔值。

### Patches（补丁）

补丁是语言原生集成的特性。

如果现有的 YAML 文件里缺少某些值或 label，用户没法事后补上。而在 Jsonnet 里，可以用补丁的形式解决这个问题。

「我们不想整体覆盖 metadata 和 labels，只想往里注入单点改动。于是你可以在树上往下改而不影响其他部分，这确实体现了 Jsonnet 的灵活性，」Braack 说。「所以如果库里缺了点什么，库不会彻底让你失望——你只要把这些补丁写出来就行。」

> 💡 **译注**：这正是 Jsonnet 的补丁（`+:` 与 `+::` 深合并语法）与 Helm 模板字符串替换的分水岭。Helm 是在渲染前把 YAML 当文本拼，一旦你想改一个深层字段，往往得把整段结构复制过来再改；Jsonnet 的补丁是在**求值后的对象树**上做字段级合并，改 `spec.template.spec.containers[0].resources` 不需要重写 `containers`。代价是补丁的语义（哪些字段合并、哪些覆盖）需要先理解清楚，否则会出现「我以为改了、其实被上游覆盖」的情况。

### Imports（导入）

用 YAML 时最大的问题之一是：文件一变大就很难跟进。某个东西到底在哪定义的？为什么同一个东西要定义好几遍？为什么每换一个环境就得复制一遍文件？

相比之下，Jsonnet 支持导入。设想一个内容如幻灯所示的 `common.libsonnet` 文件、另一个 `main.jsonnet`，以及第三个导入前者并取出 `labels` 子键的文件。Jsonnet 运行时会把内容复制粘贴到对象上正确的位置。

「这能把一大堵代码墙压缩掉，最后几乎和 `docker run` 一样简洁。你指定名字、指定镜像，其余字段就都填好了，直接能跑，」Braack 说。「我不用再为了 prod 去复制整份 YAML。我可以做一个 `lib/grafana` 库然后导入它。只需要把 prod 的规则加到 Ingress 上，就齐了。」

### Packages（包）

「另一个很棒的特性是包，」Braack 说。「在 Jsonnet 里，东西不非得只放在你本机上。还有包管理器可用，你可以把 Jsonnet 文件共享到互联网上，让别人也能用。」

「你可以构建真正的库，可以有共享项目，别人也能构建自己的库，装上就能用，」Braack 解释道。

Grafana Labs 正是这么做的。「我们的 Jsonnet 库里有 memcached，也有 Loki 的库，」Braack 说。「我们为某些应用准备了模块，还有包含 Grafana dashboard、bot 和告警的 mixins。这一切让你往 Kubernetes 里装一个应用时，它开箱就是被监控的，我觉得这相当酷。」

## Tanka 是怎么工作的

随后 [Malcolm Holmes](https://grafana.com/blog/2020/02/07/meet-the-grafana-labs-team-malcolm-holmes/?pg=how-the-jsonnet-based-project-tanka-improves-kubernetes-usage&plcmt=in-text) 现场演示了如何用 [Tanka](https://grafana.com/categories/tanka/?pg=how-the-jsonnet-based-project-tanka-improves-kubernetes-usage&plcmt=in-text) 部署一个 Grafana 实例。

演示从一个空的 `k3d` 集群开始，作为一套最简的 Kubernetes 基础设施，加上一个没有任何 pod 的默认 namespace。在这些条件下，Holmes 演示了如何用 Tanka 轻松部署一个带示例 dashboard 的 Grafana。

「一个有 dashboard 的 Grafana 实例，用 30 行 Jsonnet 就能部署，而不是一堆 YAML 文件——整件事大约 7 分钟搞定，」Holmes 说。他还介绍过如何把 [ksonnet-prometheus](https://grafana.com/blog/2020/02/24/connecting-prometheus-ksonnet-to-grafana-cloud/?pg=how-the-jsonnet-based-project-tanka-improves-kubernetes-usage&plcmt=in-text) 库连接到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=how-the-jsonnet-based-project-tanka-improves-kubernetes-usage&plcmt=in-text)，以管理多个集群和长期存储需求。

![Tanka 的部署链路：Jsonnet 库提供默认值，环境文件只写差异补丁，Tanka 求值成完整清单后 apply 到集群——同一份 lib 同时服务 dev 与 prod。](/images/posts/grafana/367-how-the-jsonnet-based-project-tanka-improves-kubernetes-usage/01-deploy-flow.svg)

## 如何上手

想试试 Tanka 的人，可以去 <https://tanka.dev> 跟着教程走。「它会一步步带你走，并深入展示该怎么用，」Braack 说。

用起来之后，欢迎在 [Twitter](https://twitter.com/grafana) 上向 Grafana 社区分享你的经验，或者去 [Github](https://github.com/grafana/tanka) 给项目点个 star。

---

## 总结

- **痛点定位在「多环境复用」，不在「YAML 啰嗦」**：如果只有一个环境、一份清单，Tanka 带来的收益很有限；环境越多、差异越零碎，收益越明显。
- **抽象方式决定了可维护性上限**：Helm 在 YAML 文本上做模板替换，Jsonnet 在对象树上做字段级合并，后者对「只改一个深层字段」这类需求友好得多。
- **补丁是双刃剑**：它让你不必复制整段结构，但要求你清楚每个库的默认值在哪、自己的补丁覆盖了什么；不理解的补丁会在升级库版本时静默失效。
- **packages + mixins 是真正的杠杆**：把应用清单、dashboard、告警打包在一起交付，才让「装完即有监控」成立——这是裸 YAML 目录结构给不了的东西。
- **数字要放在上下文里读**：30 行 Jsonnet、约 7 分钟，指的是从一个空 `k3d` 集群部署单个 Grafana 实例，不代表把存量生产环境迁移过来的成本。
- 一句话：Tanka 不是让 YAML 变短，而是把「环境差异」从复制粘贴变成可求值的补丁。
