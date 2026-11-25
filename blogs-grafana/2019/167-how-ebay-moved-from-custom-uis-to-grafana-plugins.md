# 从自建 UI 到 Grafana 插件：eBay 的可视化迁移之路

> 原文标题：How eBay Moved from Custom UIs to Grafana Plugins
> 原文链接：https://grafana.com/blog/how-ebay-moved-from-custom-uis-to-grafana-plugins/
> 发布日期：2019-04-09

---

## 核心要点

- eBay 早期给开发者发的是自建 API：日志一套、指标一套，各业务团队自己写查询 UI，UI 质量完全取决于写它的人。
- 转机出现于 2019 年初的 Grafana v3.x 时代：团队把开源版 Grafana master 分支上改出来的一个 PoC，重写成正式的数据源插件，并补上 Docker 与 Kubernetes 部署方式。
- SRE 团队（Satish Sambasivan 带队）放弃自建 UI 后把 Grafana 用出了新层次——把站点变更作为 annotation 压到图上，于是 DNS 切换引发的错误尖峰能被直接看见。
- 后端也随之转向 cloud native：日志改走文件采集，指标改成 Prometheus 埋点，Kubernetes 上只留几条 annotation 声明指标端口，不再维护自建的投递 API。
- 亲手做过图的 Samuel 说，如今建一个 dashboard 很轻松，eBay 的自定义数据源插件只用一天就写完了。

## 导读

这篇是 Vijay Samuel 在 GrafanaCon 演讲的整理稿，讲的不是 Grafana 的功能，而是一家大公司内部监控平台的组织演进：从"发 API 让业务自己画图"，到"插件化 + SRE 共建 + cloud native 采集"。结论并不玄妙——真正让工具活下来的不是技术选型，而是把定制能力收敛到一个通用插件里，再把通用能力回馈给社区。读完你能看到一条典型路径：PoC 很脏没关系，只要有人真的用它；一旦 SRE 把它接入值班流程，需求就会从"再画一个图"变成"能不能标注变更、能不能托管"。

---

在 GrafanaCon 上讲述 eBay 使用 Grafana 插件的历程时，Vijay Samuel 说，最初 eBay 日志与监控团队的使命很简单："把 API 发出去，让公司里的开发者可以用它们给应用做埋点，从而把日志送出来。我们有自己的开发者，他们做出 UI 来搜索、查看和排查问题。指标也是一样，我们发了一堆 API 让人去埋点代码。"

Samuel 说，问题在于"UI 的质量完全取决于写 UI 的那个人"。其中一部分 UI 的活落到了 Samuel 头上，大约四年前，他觉得加一个新图表实在太痛苦，于是决定基于 Grafana 做一个概念验证（PoC）。

"第一次尝试就是一次字面意义上的 hack，"这位监控团队成员说，"我拿了 Grafana 的 master 分支，把 OpenTSDB 数据源改成能理解我们内部 API 的样子。然后我们搭了一些 dashboard，主要是 scripted dashboard，但它们没有 templating、annotation 这些复杂特性。"

当时 Grafana 还停留在 v3.x，"这是一次脏得不能再脏的 hack"。这个 PoC 被部分 on-call 团队用了起来，之后就搁置了，直到 Database Ops 团队的人过来，要求 Grafana 支持 eBay 内部的 TSDB。

## 编写数据源插件

Samuel 的老 PoC 被重新捡了起来，Database Ops 团队的 Steven West 和 Auston McReynolds "把这个脏 hack 改成了一个专门的数据源插件，但代码还是 grunt 生成的"，Samuel 说，"他们还给插件加了 Docker 支持。"

Samuel 拿着这个插件继续推进，补了一些 Kubernetes 部署脚本。"每次有人要 Grafana 支持，我就把这些 Kube spec 甩给他们，说'拿去跑'，"他回忆道，"每次他们要新功能，我就用业余时间给他们做。"

真正的突破发生在若干 eBay SRE——由 Satish Sambasivan 带队——决定放弃自建 UI、改用 Grafana 的时候。"他们把它推到了下一层，"Samuel 说，"他们开始在图上叠加大量数据。比如站点上发生的任何变更，他们都作为 annotation 打到图上。于是像 DNS 切换导致错误尖峰这类有意思的问题，就能被抓住，而且就摆在那块 dashboard 上。他们还开始提供托管方案。"

后来，SRE 团队反过来找监控团队，要求把这一整套都支撑起来。"他们有四个黄金信号（four golden signals），基本上用这四个信号来分诊站点上发生的所有问题，而他们搭的 dashboard 非常多，"Samuel 说，"监控团队于是决定把 Grafana 提升为我们产品里的一等公民。随之而来的是一次彻底的翻新。"

有了经验丰富的 UI 开发者参与，改动很多：首先，grunt 生成的文件成为历史；加了查看日志和事件的 widget；整体变成更健壮的托管方案；Grafana 里也塞进了更多特性，比如能用内部 API 做认证、数据源插件支持 annotation。

## Cloud Native 化的做法

在后端，过去用于把日志、指标和事件送进平台的自建 API，被"更 cloud native 的机制"取代，目的是让日志和指标更简单。日志方面，用户只要告诉监控团队日志文件在哪，团队负责采集投递。指标方面，Samuel 说："用 Prometheus 给代码埋点；如果你跑在 Kubernetes 上，就写几条 annotation 说明我们在哪个端口暴露指标。剩下的采集和投递交给我们。"

{{< figure src="/images/posts/grafana/167-how-ebay-moved-from-custom-uis-to-grafana-plugins/01-flow.svg" caption="eBay 迁移前后的采集链路对比：原先每条信号都要经过自建投递 API，迁移后日志走文件采集、指标走 Prometheus 抓取，Grafana 只作为统一的可视化与标注层。" >}}

一路走来，eBay 的监控团队开始更多投入开源。"如果你发现一个产品值得投，又发现它有缺口，我们就开始往里贡献，"Samuel 说。（他们贡献很多的一个项目是 [Elastic Beats](https://github.com/elastic/beats)。）

到这个阶段，Samuel 说："我们可以说，我们正在慢慢改变 eBay 内部监控的形态，而 Grafana 在其中扮演了重要角色。"

他们学到的最大的教训是："成为社区的一部分永远是好事，"他说，"每当我们发现缺一个特性，都会很努力地把它做成通用的形式，再回馈给社区。"

{{< figure src="/images/posts/grafana/167-how-ebay-moved-from-custom-uis-to-grafana-plugins/02-compare.svg" caption="同一个诉求（给开发者一套画图能力）的两种交付方式：左侧是把画图责任推给业务团队，右侧是把定制收敛进一个插件、由平台团队维护。" >}}

对比他最初做图时的痛苦经历，他说："现在建 dashboard 很容易。"事实上，eBay 的自定义数据源插件一天就写完了。"这对 Grafana 是很好的证明，"他补充道，"如果像我这样一个不算资深的 UI 人员都能一天做完，那你可以想象这个产品给了每个开发者多大的能力……从自建 API 转向更 cloud native 的构造，让我们接入了远超想象数量的用例。"

想看更多 GrafanaCon 演讲？[点这里](https://www.grafanacon.org/2019/videos)。

> 💡 **译注**：为什么"一天写完一个数据源插件"值得单独拎出来讲？因为数据源插件在 Grafana 里就是一条很窄的接缝：它只负责把前端的查询表达式翻译成后端 API 调用，再把返回结果填成 Grafana 认识的 frame 结构，图表渲染、变量、annotation、告警这些都在插件之外。这条接缝窄，意味着业务方接入自家 TSDB 的成本低；反过来也意味着，一旦你想在 Grafana 里做图表本身做不了的事（比如新的可视化范式），改插件是没用的——那得回到前端核心，这也是下文 eBay 需要"有经验的 UI 开发者"参与翻新的原因。

## 总结

- 这套演进的关键转折不是选了 Grafana，而是把"定制"从每个业务团队的 UI 里抽出来，收敛到一个插件中维护；插件成了唯一需要跟着内部 API 变的东西。
- PoC 阶段的代码质量不重要，重要的是有没有真实用户（这里是 on-call 团队）。一旦 SRE 把工具接进值班与分诊流程，需求自然会从"再画个图"升级为"托管、认证、annotation"。
- 把站点变更作为 annotation 打到指标图上，是这次迁移里性价比最高的一个动作：它把"错误尖峰"和"我们刚刚改了什么"放进同一个视野，排障不再依赖记忆和聊天记录。
- 后端同时做减法：自建的日志/指标投递 API 换成文件采集与 Prometheus 抓取后，接入成本从"调 API 埋点"降到"写几条 Kubernetes annotation"，这是后来用例数量暴涨的直接原因。
- 这条路径有前提：需要有人愿意长期维护插件与托管方案，也需要上游产品本身留出足够窄的扩展接缝。缺了任何一条，自建 UI 的诱惑都会回来。
