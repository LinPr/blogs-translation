# Grafana 全新的统一告警系统：你需要知道的一切

> 原文标题：The new unified alerting system for Grafana: Everything you need to know
> 原文链接：https://grafana.com/blog/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/
> 发布日期：2021-06-15

---

## 核心要点

- Grafana 8 把 Grafana 面板告警与 Prometheus 风格告警合并到同一套引擎、同一个 API 之上，Grafana OSS、Grafana Cloud、Grafana Enterprise 三个发行版的行为完全一致。
- 告警管理从多个页面收敛到一个页面：规则可以创建、编辑、查看、批量更新都在同一处完成，告警也不再被绑死在 Graph 面板上。
- 新的 Grafana 告警规则支持多维度：一条规则配一条或多条查询/表达式，可以产出多个 alert instance、返回多条 series，表达式可用 classic 也可用 math、reduce 这类新算子。
- 通知模型被拆成两层：Contact Points（发到哪里）与 Notification Policies（怎么匹配路由），前者必须先建好，才能在后者里被引用。
- Grafana 8 里这套系统是 Feature Preview：OSS 用户必须手动 opt-in 并跑一次迁移；变成默认体验要等后续 8.x 小版本，届时旧告警自动迁移、Enterprise 与 Cloud 的旧告警插件将被废弃。
- Loki 日志告警没有丢：仍然可以通过 Cortex/Loki 托管告警类型创建，并完整接入新系统。

## 导读

这篇讲的是 Grafana 8 里改动最大、也最容易让人踩坑的一块：统一告警。它回答的问题是「我原来那套面板告警和 Prometheus 告警，升级之后会变成什么样」。结论是两者被合并成一个引擎、一个界面、一套 API，界面上只剩「告警类型」这一个区分维度；代价是所有旧告警都要迁移，而且通知配置的模型变了——原来的 notification channel 被拆成 contact point 与 notification policy 两个必须先想清楚再动手的对象。读完你会知道这次合并为什么不是换个皮肤（底层 API 被共用）、新规则能表达什么旧规则表达不了的东西、以及 OSS / Enterprise / Cloud 三条路径各自在什么时候需要动手迁移。

---

> [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt) 已随 Grafana 9 的发布做了更新。想了解全新改进的告警体验，请看 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=the-new-unified-alerting-system-for-grafana-everything-you-need-to-know&plcmt=in-text) 以及这篇梳理最新告警更新的[博客文章](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=the-new-unified-alerting-system-for-grafana-everything-you-need-to-know&plcmt=in-text)。

告警是 Grafana 开源项目里收到功能与改进请求最多的部分。很长一段时间里，这部分的变化都很小，但我们一直在听社区的声音。到了 Grafana 8，我们在告警上的投入终于落地了。

想进一步了解新的统一告警系统，可以在线观看我们的[《Grafana 统一告警入门》](https://grafana.com/go/webinar/intro-to-unified-alerting-in-grafana/?pg=blog&plcmt=in-text)回放。

## 统一优先

Grafana 8 的一大重心（[上周在 GrafanaCONline 上发布](https://grafana.com/blog/2021/06/08/grafana-8.0-unified-grafana-and-prometheus-alerts-live-streaming-new-visualizations-and-more/?pg=the-new-unified-alerting-system-for-grafana-everything-you-need-to-know&plcmt=in-text)），是打造一个真正统一的告警体验。我们想要的是在整个产品线里保持一致的东西，把 Grafana 面板告警和 Prometheus 风格的告警合到一起，不管你用的是哪个版本的 Grafana。**也就是说，无论你用的是 Grafana OSS、Grafana Cloud 还是 Grafana Enterprise，你看到的都是同一套告警系统，行为从一个产品到另一个产品完全一致。**

这话听起来可能理所当然、不值一提，但底下的告警引擎实际上经历了一次大改造。现在有一个公共 API 支撑着新的告警引擎，两种告警共享并复用同一个 API。这个改动之所以令人兴奋，是因为它为后续发展打好了地基，让我们能构建一大批以前不容易实现的新功能。所以可以期待未来还会有大量改进持续涌入告警这块！:)

当然，这也不意味着眼下没有一堆好东西在等着你。

## 一个页面管全部

Grafana 里为管理告警而存在多个页面的日子结束了。现在你只会看到一个页面，它把你所有的告警都收拢在一起，不管是传统的 Grafana 面板告警，还是更复杂的、由 Prometheus 支撑的告警。

对 Grafana 告警的老用户来说，你会遇到一个功能强得多的界面。你现在可以在查看告警的同一个地方创建、编辑、管理告警规则——不用再在告警页面和 dashboard 页面之间来回跳。这也意味着告警不再只能挂在 Graph 面板上。

对 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=the-new-unified-alerting-system-for-grafana-everything-you-need-to-know&plcmt=in-text) 和 [Grafana Cloud](https://grafana.com/products/cloud/?pg=the-new-unified-alerting-system-for-grafana-everything-you-need-to-know&plcmt=in-text) 的用户来说，新系统不仅带来了更多告警细节，还把它们包进了一个丰富得多的管理界面。这个更友好的界面，与大家在 Grafana 其余部分已经习惯的易用体验更为一致。以前很多交互严重偏向 YAML 式的文本框编辑器；现在统一告警体验会更好地引导你完成新建告警的流程，同时一路给出合理的默认值。

## 两全其美

两套告警系统之间的区别，现在完全由「告警类型」这一个维度来表达：新建告警时选类型，查看告警规则时可以按类型筛选。在新系统下，[一旦启用该功能](https://grafana.com/docs/grafana/latest/alerting/set-up/migrating-alerts/?pg=the-new-unified-alerting-system-for-grafana-everything-you-need-to-know&plcmt=in-text)，两种类型的所有历史告警都会被迁移，并可以在统一界面里查看。

在这之上，你可以期待以下增强：

- 现在可以创建**多维度**的 Grafana 告警规则：一条规则可以生成多个 alert instance，并从一个查询里返回多条 series。新规则可以用一条或多条查询或表达式构建，表达式既可选 classic，也可以选 math、reduce 这类新的。
- 查看告警时，主页面（列出你所有告警规则的那个页面）上会有多得多的相关信息。以前用户只能做基本的按名称搜索和按状态筛选；Grafana 8 增加了按 label 搜索、按数据源筛选、按 folder 分组。
- 你现在可以在查看告警的同一个页面里直接更新和编辑告警。这意味着不必再在告警和 dashboard 之间来回切换，而且可以用更少的点击一次性更新多条告警。花在找正确信息上的时间少了，知道告警在干什么的时间多了。
- 虽然 Grafana 托管的告警已经与 Graph 面板类型解耦，但把 dashboard 和面板关联到告警规则依然可行。做法是把 dashboard 和/或面板 ID 链接到告警规则上。这个能力还扩展到了 Time series、Table 和 Heatmap 面板，不再局限于最初的 Graph 面板类型。
- Silences（也叫 pause 或 mute）现在有了独立的区域，组织与可见性更好，你可以快速了解所有静默状态，而不会把主告警规则列表弄乱。
- 通知渠道被拆成 **Notification Policies** 与 **Contact Points** 两部分，组织方式也更清晰。以前 Grafana 用户在一个 notification channel 里同时定义这两类参数；现在两者必须独立定义。举例来说，像 email receiver 这样的 contact point 必须先创建出来，然后才能在 notification policy 里被引用。来自不同 alert instance 的通知，可以通过把特定 label 匹配到不同 notification policy，走不同的 contact point 发出。
- 基于 Loki 日志数据创建告警规则的能力仍然保留，并且完整接入新告警系统，入口是 Cortex/Loki 托管告警类型。

下图是统一告警从规则到通知的求值链路：

![统一告警的求值链路：规则在创建时选定类型，经查询/表达式求值后展开成多个 alert instance，再按 label 匹配 notification policy 路由到 contact point 发出。](/images/posts/grafana/679-the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/01-alerting-flow.svg)

> 💡 **译注**：把 notification channel 拆成 Contact Point + Notification Policy 是这次改动里最容易被低估的一处。旧的 channel 是「一个对象同时描述发到哪、以及在什么条件下发」，结果是每加一条告警就要复制一遍收件人配置，想调整收件人就得逐个改。拆开之后，Contact Point 是可复用的收件人定义，Notification Policy 是一棵树，按 label 匹配决定走哪个分支——这与 Prometheus Alertmanager 的 route 树是同一个模型。之所以要拆，是因为「一条规则产出多个实例」之后，不同的实例本来就应该发给不同的人（按 service、按 severity 的 label 分流），在一个扁平 channel 里表达不出来。代价是迁移时你必须先想清楚 label 约定，否则所有通知都会落到默认路由上。

## 什么时候能用

Grafana 8 的新告警目前处于 Feature Preview 模式。它上线即可试，但默认不启用。

**对 Grafana OSS 用户**，[需要手动 opt-in](https://grafana.com/docs/grafana/next/alerting/unified-alerting/opt-in/?pg=the-new-unified-alerting-system-for-grafana-everything-you-need-to-know&plcmt=in-text)、启用新告警系统才能使用。启用后会在 Grafana 启动前跑一次迁移，启动后就能看到新的告警界面。

预计新告警系统会在接下来的某个小版本里成为默认体验。到那个版本，所有告警都会在启动时自动迁移到新引擎，这是默认行为。

**对 Grafana Enterprise 和 Grafana Cloud 用户**，要等它正式成为默认、走出 Feature Preview 模式之后，在随后的某个 Grafana 8.x 版本里广泛开放。一旦正式铺开，所有告警都会自动迁移，企业版与云版旧的 Alerting 插件将被废弃。

---

## 总结

- **这是一次引擎合并，不是换皮**：判断依据是「有一个公共 API 支撑新引擎，两类告警共享它」。这意味着以后加功能只需加一次，也意味着两类告警的语义差异会持续收敛，别指望它们各自保留独立的行为。
- **告警与面板解耦是使用方式上的最大变化**：告警不再依附于 Graph 面板，规则本身可以独立存在、独立编辑；面板关联只是可选的「从面板跳回规则」入口，并且扩展到了 Time series / Table / Heatmap。
- **多维度规则是能力上限的跃升**：一条规则 + 多条查询/表达式 → 多个 alert instance，这才让「按 label 分流通知」有意义。反过来说，如果你的告警仍然是一条规则对应一个实例，新系统的这部分价值你暂时用不到。
- **迁移是绕不过去的一步，且时机不同**：OSS 用户自己点 opt-in 触发迁移；Enterprise / Cloud 用户等 8.x 正式铺开时被动迁移，届时旧插件废弃。要提前准备的是 label 约定，而不是规则本身——规则会被自动搬过去。
- **Feature Preview 意味着别急着上生产**：Grafana 8 里它默认关闭，这个默认值本身就是提示。先在非关键环境跑一遍迁移、验证通知路由，等它成为默认再全量切换。
- 一句话：Grafana 8 的统一告警把「告警」从一个面板附属功能，变成了一套有自己的规则、实例、路由和收件人的独立系统。
