# 用 Explore Logs 找到你的日志数据：不用写 LogQL！

> 原文标题：Find your logs data with Explore Logs: No LogQL required!
> 原文链接：https://grafana.com/blog/find-your-logs-data-with-explore-logs-no-logql-required/
> 发布日期：2024-04-10

---


## 核心要点

- 无论你需要它来确认一次发布是否顺利、调查一个延迟问题，还是处理凌晨 4 点的呼叫，你最不想干的事就是又去跟一门查询语言搏斗
- %3Aquality(90)%2F&w=3840&q=75)
- 1. 理解你的系统产出了哪些类型的日志行 2. 隐藏嘈杂或无关的行，快速聚焦到重要内容上 3. 通过过滤匹配一个或多个 pattern 的日志行，聚焦到特定趋势或异常
- 更快关掉那个 P1，更快知道该往生产推哪个 hotfix，更快回到床上
- 你也可以从仓库安装，并配合 Grafana 11 与 Loki 3.0 使用 Explore Logs —— 这两者都是在 GrafanaCON 2024 上宣布的

## 导读

无论你需要它来确认一次发布是否顺利、调查一个延迟问题，还是处理凌晨 4 点的呼叫，你最不想干的事就是又去跟一门查询语言搏斗；%3Aquality(90)%2F&w=3840&q=75)；1. 理解你的系统产出了哪些类型的日志行 2. 隐藏嘈杂或无关的行，快速聚焦到重要内容上 3. 通过过滤匹配一个或多个 pattern 的日志行，聚焦到特定趋势或异常。全文分 8 个小节展开。

---

> 注意：截至 2025 年 2 月 20 日，*Explore apps*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）现已更名为 *Drilldown apps*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

我们很高兴宣布 Explore Logs 的预览发布 —— 一种不写 LogQL 就能浏览日志的新方式。本文将介绍我们为什么要做 Explore Logs，并深入讲几个功能，包括按 label 的即时拆解、探测字段（detected fields），以及我们新的模式检测（pattern detection）。最后我们会告诉你怎么自己试一试。

不过我们先从头开始 —— 从老朋友 LogQL 讲起。

## 我们爱 LogQL

Grafana Loki 是 Grafana Labs 的[开源日志聚合项目](https://github.com/grafana/loki)，它提供了一门强大的查询语言 [LogQL](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text)。站点可靠性工程师（SRE）与其他 Loki 专家喜欢用它来按关键词过滤日志、通过选择特定 label 降低噪声，以及执行其他操作，从而得到理解系统的答案。

日志可以生成指标，指标被放进仪表盘来可视化关键洞察。还能设置告警并接入 [Grafana Incident Response & Management](https://grafana.com/products/cloud/irm/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text)（IRM）—— 里面包含 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text) 与 [Grafana Incident](https://grafana.com/products/cloud/incident/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text)，这样在出问题时你能确保及早收到预警。

这些同样的查询也可以用来驱动 [Grafana 仪表盘可视化](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text)，让你读懂自己的日志。LogQL 真的很强大！只是有一个前提……

## 「可我不会 LogQL！」

如果你不是每天都钻研日志，可能一直没有理由去学 LogQL。也许你偶尔钻一下，或者只在事故期间才看。而即便在那些时刻，还得记着某门查询语言的细节，也会拖慢响应速度。

关键在于，你来到日志平台不是因为你爱日志，而是因为你*需要*日志来完成工作。无论你需要它来确认一次发布是否顺利、调查一个延迟问题，还是处理凌晨 4 点的呼叫，你最不想干的事就是又去跟一门查询语言搏斗。

要是不用学 LogQL，就能享受 Loki + Grafana 带来的所有好处，那该多好。嗯，你猜对了：现在可以了！

## 介绍 Explore Logs —— 一个新的 OSS 应用

Explore Logs 是我们新的 OSS 应用，它让你浏览日志时，就好像这些日志已经提前替你整理好了。你可以在 [GitHub 上找到源码](https://github.com/grafana/explore-logs)，但在你跑去试之前，先让我们带你快速逛一圈。

进入 Explore Logs（在导航里前往 **Explore** > **Logs**），你会看到一份侦测到的 service 或 app 列表。工程师不必再为和组织里其他团队统一到某一种命名约定而纠缠。取而代之，我们拥抱混乱。

Service 会和它们的日志量、最近日志行的预览一起呈现，这样你一眼就能看出哪些 service 最话痨、它们在输出什么类型的日志。

%3Aquality(90)%2F&w=3840&q=75)

没看到你要找的 service？用搜索栏搜一下就行（纯文本搜索，不是 LogQL）。

好像自动侦测 service 还不够妙，当你选中一个 service 时，事情才真正开始有意思。

## 如何拆解一个 service 的日志

Explore Logs 提供工具，按 label、探测字段与 pattern 进一步可视化和拆解某个 service 的日志，同时确保日志行本身永远只差一次点击。

- **Label（标签）**是可以附加到日志行上的键值对，例如：`level=error`、`environment=prod`、`app=nginx`、`team=loki`
- **探测字段（detected fields）**是在查询时从日志行中自动提取出来的结构化键值对。
- **Pattern（模式）**是从日志流中自动推导出的模板，用于匹配同类型的日志行。这方面的新创新带来了下面描述的一些强大能力。

让我们逐个探索（懂这个梗吧？），看看 Explore Logs 如何让使用这些功能变得前所未有的简单。

### Label

在 Loki 中，[label](https://grafana.com/docs/loki/latest/get-started/labels/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text) 是用来组织和标识日志流的键值对。Label 被附加到日志流上，帮助用户高效地查询、过滤和聚合日志。它们类似于其他日志系统里的 tag 或元数据。

Explore Logs 会为每个 label 生成一张日志量图表，让你轻易看出哪些最活跃。

%3Aquality(90)%2F&w=3840&q=75)

选中一个 label 会显示按取值拆解的日志分布。例如 log level 会被拆成 debug、info、warning、error、critical。

%3Aquality(90)%2F&w=3840&q=75)

选中一个取值会应用该过滤条件（在后台替你写 LogQL），并立刻跳到一个精心安排的视图，显示相关的日志行。

%3Aquality(90)%2F&w=3840&q=75)

### 探测字段

Loki 中的探测字段指的是在日志被摄取时从日志消息里自动提取出来的字段。Loki 不索引日志行的内容，但它可以在查询时解析并提取字段。这个特性让用户能更高效地查询日志 —— 用这些字段，而不必把每一个可能的属性都标成 label，那样代价高昂且低效。

Explore Logs 在处理探测到的元数据时提供了无缝的体验。一部分字段会自动以网格视图展开，你可以从这里进一步过滤日志。

对最终用户来说，操作 label 与操作探测字段的机制几乎完全一致，这降低了要记住哪个是哪个（以及各自对应查询语法）的认知负担。

%3Aquality(90)%2F&w=3840&q=75)

### 模式匹配

Loki 会提取日志 pattern，帮你理解 service 产出的不同类型的日志行。Pattern 提取发生在过滤之后。为了获得最佳效果，我们建议你先用已知的取值（例如 label、探测字段与时间范围）过滤，缩小搜索空间，让 pattern 更有用。

你可以用模式匹配来：

1. 理解你的系统产出了哪些类型的日志行
2. 隐藏嘈杂或无关的行，快速聚焦到重要内容上
3. 通过过滤匹配一个或多个 pattern 的日志行，聚焦到特定趋势或异常

Explore Logs 让你轻松地为过滤器添加多个 pattern，此时会包含匹配任一所选 pattern 的日志行。你也可以排除某个 pattern，隐藏那一类日志行。

#### 模式匹配的示例用例

假设你在一大堆 HTTP 流量日志里找错误。要挑出你想要的个别行很难。有了 pattern，你只要一键排除那一类行，就能把碍事的行静音掉。

看看下面这些示例日志行。你可以清楚地看到两种不同的 pattern：


```
code=200 method=get path=/page1 trace_id=123
code=500 method=post path=/page2 trace_id=124
err: code=500 msg=”db connection error” trace_id=124
code=201 method=post path=/page2 trace_id=125
code=200 method=get path=/page1 trace_id=126
code=500 method=post path=/page2 trace_id=127
err: code=500 msg=”db connection error” trace_id=127
code=200 method=get path=/page2 trace_id=128
code=200 method=get path=/page2 trace_id=129
code=500 method=post path=/page2 trace_id=130
err: code=500 msg=”db connection error” trace_id=130
```

第一种 pattern 描述 HTTP 请求：


```
code=<_> method=<_> path=/<_> trace_id=<_>
```

第二种 pattern 描述错误行：


```
err: code=<_> msg=”<_>” trace_id=<_>
```

具体的值被剥掉，只留下组成模板（也就是 pattern）的字符串常量与 LogQL 占位符。

> **你知道吗？** 在 [Loki 3.0](https://github.com/grafana/loki) 里，你可以用 [pattern filter](https://grafana.com/docs/loki/latest/query/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text#pattern-match-filter-operators) 替代 RegExp，从而获得更快的查询速度。

## 还能用 Explore Logs 做什么？

除了上面讲的内容，还有几个值得点出的 Explore Logs 功能：

### 搜索

也许 LogQL 很难，但文本搜索不难。当你的搜索范围已经缩得足够小，对渲染出的日志行做区分大小写的纯文本搜索会很方便。

### 复制 URL

轻松把你的 Explore Logs 当前上下文分享给同事，方便团队环境里一起排查。

### 在 Explore 中打开

Explore 里有没有一个你很喜欢、但 Explore Logs 里还没有的功能？这时候 LogQL 对你是不是真的很有用？你可以轻松跳到 [Explore](https://grafana.com/docs/grafana/latest/explore/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text) —— 我们用于探索数百种数据源（包括 Loki）的 UI —— 同时保留你当前的上下文。

## Explore Logs 是怎么工作的

我们大概都能同意，这看起来很酷，而且体验与 Explore 相当不同。但它究竟怎么帮到开发者？

嗯，更快解决可观测性问题，听起来如何？更快关掉那个 P1，更快知道该往生产推哪个 hotfix，更快回到床上。我们演示给你看。

假设你需要找出某个 service 里行为异常的那个 pod。你当然可以用 LogQL 和 Explore 拿到这个信息 —— 构造一条 LogQL 指标查询，按 service 统计错误，看看哪个冒出来。但这是*最省事*的方式吗？

不再是了！现在你可以：

- 先选中你的 service
- 选择 `level` label 选择器，然后把 `level=error` 加进过滤条件
- 选择 `pod` label 选择器，然后看到所有受影响的 pod 及其错误率
- 再点一次，就能看到与这些 pod 关联的日志行

只需几次点击，每一步都有视觉提示，而且 —— 再强调一次 —— *完全不用写 LogQL*。

下图对比了「写 LogQL」与「点 Explore Logs」两条路径：

```
  以前：LogQL + Explore

   ① 想清楚要统计什么
   ② 写出 metrics query（按 service 统计 error）
        sum by (service) (count_over_time({env="prod"} |= "error" [5m]))
   ③ 跑查询，看哪个 service 冒头
   ④ 再写一条查询，按 pod 分组
   ⑤ 再改一次，只留 error
   ⑥ 才看到具体日志行
        → 4–5 次改写查询，每次都要求你记得语法

  现在：Explore Logs 点选

   ┌──────────────────────────────────────────────┐
   │ Explore > Logs                               │
   │  ① 选 service（列表里带日志量 + 预览）          │
   │  ② 选 label: level → 值 error                 │
   │  ③ 选 label: pod → 看各 pod 错误率            │
   │  ④ 点一次 → 看这些 pod 的日志行                │
   └──────────────────────────────────────────────┘
        → 每步都有图表提示，LogQL 在后台自动生成

  背后：所有选择都会被翻译成 LogQL 发往 Loki
```

两种路径最终发出的查询是一样的，差别只在于**谁负责写查询** —— 你自己，还是应用替你写。

> 💡 **译注**：几个概念要分清。第一，**label 与探测字段的区别是 Loki 的核心设计**：label 在写入时就被索引，是日志流的身份标识，基数（cardinality）必须低；探测字段是在查询时用解析器（如 `| json`、`| logfmt`）从日志正文里抽出来的，不进索引，所以可以有高基数。文中反复强调「不必把每个属性都标成 label」，说的就是这个成本差异。第二，**pattern 提取在过滤之后**，这点很关键：pattern 是针对已经筛过的结果算的，所以先按 label / 字段收窄范围，pattern 才有意义；否则你会拿到一堆无关模板。第三，**`<_>` 是 Loki pattern 里的通配占位符**，pattern filter `|>` 就是基于它做匹配的运算符，比正则快得多，因为不需要回溯。第四，文中那句「Note」是 2025 年才加的改名说明 —— Explore apps 后来统一叫 Drilldown apps，读老文档时会看到两种叫法。

## 特别感谢

Explore Logs 是共情、创造力与辛勤工作的成果。我们要感谢迄今为止所有 Explore Logs 的贡献者：

- [cyriltovena](https://github.com/cyriltovena)
- [gtk-grafana](https://github.com/gtk-grafana)
- [ivanahuckova](https://github.com/ivanahuckova)
- [L2D2grafana](https://github.com/L2D2grafana)
- [matryer](https://github.com/matryer)
- [matyax](https://github.com/matyax)
- [sandeepsukhani](https://github.com/sandeepsukhani)
- [shantanualsi](https://github.com/shantanualsi)
- [svennergr](https://github.com/svennergr)
- [trevorwhitney](https://github.com/trevorwhitney)
- [zizzpudding](https://github.com/zizzpudding)

## 自己试一试！

Explore Logs 今天就可以预览。你可以在 [Explore Logs GitHub 仓库](https://github.com/grafana/explore-logs)里了解更多。你也可以从仓库安装，并配合 [Grafana 11](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text) 与 [Loki 3.0](https://grafana.com/blog/2024/04/09/grafana-loki-3.0-release-all-the-new-features/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text) 使用 Explore Logs —— 这两者都是在 [GrafanaCON 2024 上宣布的](https://grafana.com/blog/2024/04/09/grafanacon-2024-a-guide-to-all-the-announcements-from-grafana-labs/?pg=find-your-logs-data-with-explore-logs-no-logql-required&plcmt=in-text)。

或者你也可以在 [Grafana Play 环境](https://play.grafana.org/a/grafana-lokiexplore-app/explore?mode=start&patterns=&var-patterns=&logId=&var-filters=)里试试 Explore Logs。

请通过 Explore Logs 里的 **Give Feedback** 按钮告诉我们你希望改进或增加什么，或者你也可以更深入地参与到仓库本身中来！

---

## 总结

**关键结论**

- 无论你需要它来确认一次发布是否顺利、调查一个延迟问题，还是处理凌晨 4 点的呼叫，你最不想干的事就是又去跟一门查询语言搏斗
- %3Aquality(90)%2F&w=3840&q=75)
- 1. 理解你的系统产出了哪些类型的日志行 2. 隐藏嘈杂或无关的行，快速聚焦到重要内容上 3. 通过过滤匹配一个或多个 pattern 的日志行，聚焦到特定趋势或异常

**行文脉络**

- 我们爱 LogQL
- 「可我不会 LogQL！」
- 介绍 Explore Logs —— 一个新的 OSS 应用
- 如何拆解一个 service 的日志
- 还能用 Explore Logs 做什么？
- Explore Logs 是怎么工作的
- 特别感谢
- 自己试一试！

*（本段由正文结构与核心要点自动整理。）*
