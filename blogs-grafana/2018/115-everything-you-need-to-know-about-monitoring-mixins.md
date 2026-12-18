# Monitoring Mixins 完全指南

> 原文标题：Everything You Need to Know About Monitoring Mixins
> 原文链接：https://grafana.com/blog/everything-you-need-to-know-about-monitoring-mixins/
> 发布日期：2018-09-14

---

## 核心要点

- Monitoring Mixin 解决的是「导入了 dashboard 却跑不起来」：标签对不上导致同一个面板在别人的集群里直接失效，Prometheus 告警同样如此。
- 核心主张是「dashboard 和 alert 不应对标签持有观点」：标签应当是配置，能在渲染时动态注入，而不是写死在查询里。
- 语言选型上排除了 YAML/JSON（不够动态）、jinja 与 Go 模板字符串替换（不理解配置结构）、Go/Python 生成配置（太像写程序），最终选了 Jsonnet。
- Jsonnet 的关键能力是 merge：递归合并语义让「mixin 提供模板 + 你的 config 提供特化」成为可能，这也是整套方案的基础。
- 一个 mixin 只有四个顶层键：`config`、`dashboards`、`alerts`、`rules`；后两个沿用 Prometheus YAML 的结构，`dashboards` 则是一个装着 Grafana JSON 的字典。
- 分发靠 Jsonnet-bundler（建模自 go get 的 vendor 树）：`jb install` 递归拉取依赖，Grafana 面板可用 grafonnet 库以 `newpanel`/`newdashboard` 之类的方式生成。

## 导读

这篇是 Tom Wilkie 在慕尼黑 PromCon 演讲的整理稿，回答一个很具体的痛点：社区里明明有大量好用的 dashboard，为什么一导入就废。答案是标签耦合——面板与告警把 `job`、`namespace` 这些标签写死在 PromQL 里，换一个环境就对不上。文章给出的解法是把 dashboard 和 alert 做成「mixin」：只描述结构、不描述标签，标签通过一份 config 在渲染时注入。为了做到「可注入 + 可合并」，作者逐一淘汰了 YAML、字符串模板和代码生成，最后落到 Jsonnet，并用 Kubernetes mixin 做了现场演示，还介绍了 Jsonnet-bundler 这个包管理器。读完你能理解 mixin 的四段结构、为什么会选 Jsonnet、以及这套东西在 2018 年的生态里已经跑到了什么程度。

---

## 从 dashboard 导入失败说起

[Grafana 官网](https://grafana.com/dashboards?pg=everything-you-need-to-know-about-monitoring-mixins&plcmt=in-text)上有大量社区构建的优秀 dashboard，我们也让分享和下载变得前所未有的容易。但用户导入一个 dashboard 之后发现它根本跑不起来，这种情况并不罕见——原因就是标签对不上。随 etcd 这类软件一起发布的 Prometheus 告警也有同样的问题。

那要怎么修？Tom Wilkie 是 [Prometheus](https://grafana.com/oss/prometheus/?pg=everything-you-need-to-know-about-monitoring-mixins&plcmt=in-text) 开发者、也是 Grafana 的产品副总裁，他最近在慕尼黑 [PromCon](http://promcon.io/) 上做了一场关于 monitoring mixins 的演讲。Mixin 是把某个特定软件相关的 Grafana dashboard 模板与 Prometheus 告警打包在一起的方案。前提很朴素：「Dashboard 和 alert 不应对标签持有观点；标签应当是配置，是你能喂给 dashboard 和 alert 的东西。」Wilkie 说，「我们需要一套流程：alert 和 dashboard 不仅不能假设查询里用到的标签集，还要能动态注入这些标签，同时能跟上上游的变更。」

下图是 mixin 从模板到产物的链路：

![mixin 只提供模板，标签由你的 config 覆盖，经 Jsonnet 渲染后输出 Prometheus 告警 YAML 与 Grafana 面板 JSON。](/images/posts/grafana/115-everything-you-need-to-know-about-monitoring-mixins/01-flow.svg)

## ~~Yaml~~~~JSON~~~~jinja~~~~Go~~~~Python~~ Jsonnet

构建 mixin 的第一步，是找到一门可配置、可扩展、能表达告警与 dashboard 的语言，从而让它们可复用。Wilkie 用排除法一路走过来：Prometheus 告警是用 yaml 写的，而 JSON 是 yaml 的子集。但这些配置语言「不太动态，甚至根本谈不上动态」，他说，「你没法按我想要的方式注入标签，甚至注入任何形式的配置都不行。」

下一个候选是字符串替换：把 yaml 配置文件当纯文本，用 jinja 或 Go 模板把东西替换进去。「问题在于你的替换并不真正理解所操作的配置结构，」他说，「比如你想给所有告警加一个 tag，怎么加？除非那个位置预留了替换点，否则做不到。」

接着 Wilkie 介绍了另一种越来越流行的策略：用 Go 或 Python 程序生成配置。「Weaveworks 那帮人写了个 Python 库叫 Grafana Lib，用 Python 生成他们的 dashboard，」他说，「这挺好，因为你可以写 Python 代码去修改 dashboard。」但这个方法也被他排除了：「这太像是在写程序了，而且一般来讲挺烦人的。」

而且，他说，「Google 内部不是这么干的。」

正如云原生社区在 Kubernetes（源自 Google 的 Borg）和 Prometheus（源自 Borgmon）上向 Google 取经，Wilkie 说他的方案是照着 Google 内部解决该问题的做法建模的。现有最接近的东西是数据模板语言 Jsonnet——JSON 的一个强大扩展，也更好写：「它感觉很像 JSON，但增加了变量、条件、算术、函数、import 和错误传播。」

## 拆解 Jsonnet

在 PromCon 的现场演示里，Wilkie 展示了 Jsonnet 有多强大，尽管它相当精简。

首先，你可以引用东西，这是「配置可被构建」的基础。你可以有一份中心 config，在各处被引用。

其次，你可以做 merge。「这才是 Jsonnet 的关键，」他说，「它有定义得非常清楚的合并语义。于是你可以想象：用这套系统把你的 config 合并进已有的那堆 dashboard。这就是所有 mixin 相关东西的基础。你拿一个 mixin，再合并进某些特化、某些配置。」

随后 Wilkie 演示了递归合并、隐藏字段（hidden fields）以及 Jsonnet 的字符串替换——他称之为「我们用来构建 mixin 的工具箱。你只需要记住三四个操作符，而且因为它们都是单字符操作符，乍看之下大家往往觉得这太疯狂了。」

> 💡 **译注**：Jsonnet 之所以能把「标签」变成配置，是因为它先求值再输出，而不是像 YAML 那样把文本直接交给下游。递归 merge（`+:`、`+::`）会把两棵对象树逐层合到一起，右边的值覆盖左边，所以 mixin 里那份「默认 dashboard」与你那份「只改了 namespace 前缀的 config」可以合成同一个对象，而 PromQL 里的 `%s` 占位是在最后一步才被替换成真实的 selector 字符串。换句话说，标签注入发生在渲染期而非查询期，这就是「不写死标签」能成立的技术原因；代价是排错链路变长——出问题时你要分清是 mixin 的默认值错了、还是自己的 config 覆盖歪了，最后还要看渲染出来的 YAML 到底长什么样。

### 观看现场演示：

[下载演讲幻灯片](https://promcon.io/2018-munich/slides/prometheus-monitoring-mixins.pdf)

## 构建一个 Mixin

一个 mixin 有四个顶层键：config、dashboards、alerts、rules。

alerts 与 rules 使用与 Prometheus yaml 相同的结构。dashboard 则是一个字典，里面每个条目都是一份装着 Grafana JSON 的文件。

以 [Kubernetes mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 为例，Wilkie 逐段走了一遍代码。「在 config 里，通常每个 mixin 都会把它想用来选中 job 的 selector 暴露成配置项，这里我们看的是一个 Kube state metric，」Wilkie 说，「我喜欢把 namespace 包进 job 名里，这能阻止我跨不同 namespace 的 job 做聚合。这就是我表达观点的方式，但你可以做得不一样，因为你可以覆盖它——因为它是 Jsonnet。」

能覆盖这一点，同时解决了上游标签变化带来的问题。Wilkie 举例说，Kubernetes mixin 里有默认 selector，但「你可以过来用另一套标签。这份就是我的 config，用来覆盖那些默认值。在我的 config 里，我说了我要让所有东西都带上它所在 namespace 的前缀，某些场景下我甚至把 namespace 也做成了可配置的。所以它住在我们的配置 monorepo 里，任何改动都会渲染到 Kubernetes 集群。为此我用 [ksonnet](https://ksonnet.io/)。」（Wilkie 在[KubeCon 演讲](https://www.youtube.com/watch?v=b7-DtFfsL6E)里进一步解释过。）

告警的定义「不像 yaml 那么漂亮，但比 JSON 好」，他说。「你把告警组搭起来，把规则列表搭起来，比如 pod crash looping，然后在查询里做那个大字符串替换。我喜欢用具名替换，所以我把整份 config 字典传进每个字符串，然后指定我要从 config 字典里取哪个字段。你当然可以直接用 `%s` 再接 `config.kubestateselector`。但具名替换在一种情况下更有用——这很常见：你可能会在同一条查询里多次引用同一个 selector，也可能要在一条查询里引用多个 selector。你会注意到 [`%s`] 是 Jsonnet 的一部分，而花括号是 PromQL 查询的一部分。我们就是这样把两种语言嵌在一起的。渲染时它会被替换成你期望的东西，最终输出为 yaml。」

## 让它们可复用

为了让人们能方便地下载、升级、管理这些 mixin，CoreOS 软件开发者、Prometheus 贡献者 Frederic Branczyk 写了一个 Jsonnet 包管理器，叫 [Jsonnet-bundler](https://github.com/jsonnet-bundler/jsonnet-bundler)。「非常直接，」Wilkie 说，「你把它拿到手，`init` 一下——也就是写出一个空的 log 文件——然后就能安装各种 mixin 了。它有点像照着 go get 做的：它建出一棵 vendor 树，装满你所有的 mixin，并递归抓取这些 mixin 依赖的其他 Jsonnet 库。所以 [Grafonnet](https://github.com/grafana/grafonnet-lib) 就是个用来构建 Grafana dashboard 的 Jsonnet 库，你不用自己管理 JSON，直接 `newpanel`、`newdashboard` 这样用就行。」

有了那棵装满 mixin 的 vendor 树，你就可以构建 Jsonnet 片段了。Kubernetes mixin 有一份 readme 讲怎么操作。

## 落地情况

有了这些信息，再加上包管理器和 mixin spec 的设计文档（都在线可得），Wilkie 希望更多人参与到最初那四个 mixin（[etcd](https://github.com/etcd-io/etcd/tree/master/Documentation/etcd-mixin)、[Consul](https://github.com/grafana/jsonnet-libs/tree/master/consul-mixin)、[Vault](https://github.com/grapeshot/vault_exporter/tree/master/vault-mixin) 和 Kubernetes）里来——这四个基本上都是他自己写的。

他和 Branczyk 一起写的 [Kubernetes mixin](https://github.com/kubernetes-monitoring/kubernetes-mixin) 获得的关注最多，如今已有另外九位来自不同公司的贡献者，包括 Google、MongoDB 和 San Diego Supercomputer Center。接下来，Kubernetes mixin 的告警与 dashboard 集合会被用在所有新版本的 [OpenShift](https://www.openshift.com/) 中。

现在还多了个 [Prometheus ksonnet mixin](https://github.com/grafana/jsonnet-libs/tree/master/prometheus-ksonnet)。「它定义了一组我们认为你在运行 Prometheus 时就应该开着的告警，」Wilkie 说，「我们还有 node\_exporter mixin，这个还在相当早期，目标是描述节点层面的标准告警与 dashboard。」

对 Wilkie 来说最激动的是，社区里似乎还有别人也在玩 mixin。「有个我从没见过的人，给某种地球之外的东西写了个 mixin，」Wilkie 说，「我还没看，是 NASA 空间天气之类的，里面带了一个 Jsonnet mixin。」

## 总结

- Mixin 的定位是「把 dashboard 与 alert 从环境里解耦」，它不消灭标签，而是把标签从模板里搬到 config 里，让同一份模板能适配多个集群。
- 语言选型的判断标准只有一条：能不能理解配置的**结构**并对其做合并。YAML/JSON 太静态，字符串模板不理解结构，通用编程语言能但太笨重，Jsonnet 正好卡在中间。
- 四个顶层键（`config`/`dashboards`/`alerts`/`rules`）就是 mixin 的全部契约，超出这个范围的东西不属于 mixin。
- 容易踩的坑：Jsonnet 的单字符操作符晦涩、排错要靠看渲染后的 YAML；`jb` 的 vendor 树需要纳入版本管理；上游 mixin 变更后，覆盖它的 config 可能要跟着改。
- 边界：本文描述的是 2018 年的生态（ksonnet、grafonnet、Jsonnet-bundler），这些工具此后各有演进，读的时候要把结论与具体工具版本分开看。
