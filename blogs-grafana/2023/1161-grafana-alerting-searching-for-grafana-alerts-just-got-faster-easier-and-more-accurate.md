# Grafana Alerting：告警搜索变得更快、更简单、更准确了

> 原文标题：Grafana Alerting: Searching for Grafana alerts just got faster, easier, and more accurate
> 原文链接：https://grafana.com/blog/grafana-alerting-searching-for-grafana-alerts-just-got-faster-easier-and-more-accurate/
> 发布日期：2023-04-14

---

## 核心要点

- 问题规模是「数百到数千条告警规则」：Grafana Alerting 里规则按 folder → evaluation group → rule 三层嵌套，逐层点开去找某一条规则已不现实
- 每条规则还带 state、health、type 以及数据源自动生成或用户自定义的 label，这些属性都应该是可检索维度，而不是只能当装饰
- 新搜索引擎采用 `key:value` 语法（如 `label:severity`、`health:error`、`rule:"High CPU usage"`），带空格的值必须用引号包裹
- 解析器用的是 Lezer——Grafana 已经在 PromQL、LogQL 的前端解析上验证过的 JavaScript 语法解析框架，并借助其 dialect 特性做成可裁剪复用的语法
- UI 上只暴露一部分过滤器，靠「搜索串 ↔ 过滤状态」双向绑定保持同步；重写查询时会保留用户已有过滤器的先后顺序
- 与正则相比，语法解析器产出的是语法树（terminal / non-terminal），比一长串难维护的正则更容易扩展；Lezer 本身底层也是自动生成的大正则

## 导读

Grafana Alerting 把告警规则做成了可复用的独立实体，好处是能挂到任意面板上，代价是规模一大就难找。这篇来自 Grafana Alerting 团队的文章交代了他们怎么解决「在几千条规则里定位一条」的问题：先拆解三类难点（层级结构、属性太多、label 语法特殊），再说明为什么最终选了 GitHub 风格的搜索框而不是一排下拉框，以及如何用 Lezer 写语法、如何让 UI 开关和搜索串保持双向同步。文中还专门用一节解释「为什么不用正则」。对正在设计内部检索功能的人，这是一篇难得的取舍记录。

---

Grafana Alerting 让用户把告警规则创建并定制成独立实体，再把它们关联到 Grafana 面板上。它还支持带内置告警引擎的多种数据源，例如 [Prometheus](https://grafana.com/oss/prometheus/)、[Grafana Mimir](https://grafana.com/oss/mimir/) 和 [Grafana Loki](https://grafana.com/oss/loki/)，用户可以直接在 Grafana UI 里管理告警规则。借助 [Grafana Alerting](https://grafana.com/products/alerting/)，用户可以轻松设计并管理告警工作流，确保潜在问题被及时处理，从而提升系统可靠性与可用时间。

但 [Grafana](https://grafana.com/blog/2023/02/28/grafana-9-4-release/) 提供的功能面非常宽，再加上我们的[大帐篷（big tent）理念](https://vmblog.com/archive/2022/05/12/grafana-s-big-tent-more-than-just-choosing-your-own-observability-strategy.aspx#.ZDN0exXMI-Q)，给 Grafana Alerting 团队带来了一组新的挑战。我们很快发现，管理数百乃至数千条告警规则是常见情况——而且对 Grafana 用户来说正变得越来越笨重。

为解决这个问题，我们实现了**一个新的搜索引擎**，帮助用户快速在告警中找到特定信息，简化大量告警规则与复杂告警工作流的管理。

## 在 Grafana 告警规则中搜索的难点

### 1. 层级结构

Grafana Alerting 与 Prometheus 里的告警规则都按层级结构组织。

最顶层是 folder（在 Prometheus 里叫 namespace），folder 里包含 evaluation group，group 里面才是告警规则。

- Folder/Namespace

  - Evaluation Group 1

    - Alert rule 1
    - Alert rule 2
  - Evaluation Group 2

    - Alert rule 3
    - Alert rule 4

这种做法给了用户很大的组织自由度，但当你想在这个结构里找某个具体对象时，就产生了麻烦。

### 2. 每条告警规则的属性太多

按 folder、evaluation group、告警规则名来过滤，只是冰山一角。

每条告警规则还有多个重要属性，例如 state（状态）、health（健康度）和 type（类型）。此外，label 既可以由数据源自动生成，也可以由用户打在告警规则上，方便更有效地分类与组织。这些 label 之后还能当作过滤器来找特定规则。

说到底，每条 Grafana 告警规则都有太多不同属性需要筛选。

### 3. Label 语法与特殊字符

Grafana Alerting 里的 label 在传递问题信息的过程中扮演关键角色，从告警规则一直到 contact point（邮件、Slack 等）。它们是描述时序数据的键值对。

虽然 *key* 只能包含特定字符，但 *value* 宽松得多，连 emoji 都允许。

此外，旧的搜索语法支持所谓的 label matcher 过滤。几个例子：

```
foo=~ba.* // Regex label matcher. Matches e.g., foo=bar, foo=baz, foo=baa
foo!=baz // Negative label matcher. Matches all foo labels not equal baz
foo!~ba.* // Negative regex matcher. Matches foo labels not matching ba.* regex
```

最终，我们希望保留这套 label 过滤能力的灵活性，这给新的 Grafana Alerting 搜索方案提出了更多要求。

## 走进 Grafana Alerting 新的灵活搜索引擎

### 支持多重过滤条件的搜索

设计新搜索引擎时，有两个主要因素在驱动我们的决策：

- 易用
- 通用

如上所述，告警规则是复杂的对象，用户想按各种属性过滤它们。但另一方面，一长串输入框、下拉菜单和开关会很快让人不堪重负。

怎样才能既拿到两种方案的好处，又不把它们最大的坑一起带进 Grafana Alerting？GitHub 的搜索框吸引了我们的注意，我们决定在 Grafana Alerting 里试试这个路子。它一开始极其简单：一个纯文本框。但配上简单的查询语言之后，它就成了能按不同数据属性搜索的强大工具。

确定新搜索该怎么工作之后，就可以动手写代码了。

### 为搜索语法写自定义语法解析器

这段搜索之旅最重要的一步，是设计一套查询语法并为它写解析器。

#### 语法

我们的过滤表达式遵循简单的 `key:value` 模式。左边是过滤类型，冒号是分隔符，右边是你要找的值。

为了支持由多个词组成的过滤值，我们给语法加上了引号：如果用户想在过滤值里用不止一个词，就必须用引号包起来。

几个例子：

`label:severity` `health:error` `rule:"High CPU usage"`

#### 用 Lezer 做解析

从零开发一个自定义语法解析器可能很复杂。好在已有现成工具可以简化「写文法 + 构建配套解析器」的过程。

[Lezer](https://github.com/lezer-parser) 是一个基于 JavaScript 的解析系统，在 Grafana 之前的项目中被证明非常有效。例如 PromQL 就把 Lezer 用作前端解析器。同样地，Grafana 也用它为 Loki 的 [LogQL 查询语言](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/)构建了前端解析器。

Lezer 在 PromQL 与 LogQL 上的成功，进一步印证了它适合我们的需求。于是我们着手用 Lezer 为告警规则搜索的查询语法构建文法。

#### 编写文法

处理文本输入时，文法解析器会依据预定义的文法规则构建一棵语法树。语法树由语法节点组成，每个节点可以归为 terminal（终结符）或 non-terminal（非终结符）。*终结符*代表输入表达式中最小的独立成分，而*非终结符*则是由终结符按特定文法规则组合而成。简单说，文法解析器分析文本输入，把它拆成最小的可辨识单元，再依据它们之间的关系把这些单元组装成更大的规则。

Lezer 的[文档](https://lezer.codemirror.net/docs/guide/)把文法词汇描述得很清楚：「文法是一组规则，规则定义 term。term 可以是 token——直接匹配一段输入文本；也可以是 nonterminal——匹配由其他 term 构成的表达式。」

这套搜索的文法为每一种可用过滤器定义了过滤类型 token：

- datasource
- namespace
- label
- group
- rule
- state
- type
- health

这些 token 与冒号、过滤值 token 组合，产生一个过滤项。Lezer 文法里定义的过滤项如下：

`<Filter Type>:<Filter Value>`

此外，告警规则搜索文法还支持自由文本搜索。用户可以随便输入内容，文法会把它解释为若干词，用作按名称过滤告警规则的查询。这一行为让用户在定义搜索查询时有了更多灵活性。

> **为什么不用正则？**
>
> 正则表达式（regex）可以很强大，但有局限，并不总是每个场景的最佳解。例如复杂的正则难以理解和维护，追踪被解释表达式的上下文也可能很麻烦。
>
> 这正是文法解析器的用武之地。它们提供语法树、终结符与非终结符，以及更灵活的表达方式，减轻了正则的负担。有意思的是，我们在 Grafana 里用的 Lezer 解析器，其内核本身就是一个规模不小的自动生成的正则表达式。

> 💡 **译注**：为什么值得费劲写文法而不是用正则？关键差别是**结构**。正则只能回答「匹配 / 不匹配」，匹配完你还得自己再切开字符串才知道 `state:alerting` 里的 `state` 是过滤类型。语法解析器直接产出带类型的语法树，新增一个过滤维度只需在文法里加一个 token 规则，UI、校验、高亮都能复用同一棵树。文中提到的 dialect 特性更进一步：同一套文法可以裁掉某些分支，给不同页面（比如静默、contact point 搜索）复用，不必维护多份几乎相同的文法。

#### 让文法可复用到其他过滤器

构建查询语法和解析器要花不少力气。做到某个阶段，我们开始琢磨能不能把这套解析器复用到其他过滤器上。

翻 Lezer 文档时，[dialect 特性](https://lezer.codemirror.net/docs/guide/#dialects)看起来很有希望。对文法做少量修改，我们就构建出了一个能有条件地开关某些表达式的解析器。这一改进让我们未来可以毫不费力地在 Grafana Alerting 的其他部分提供更好的搜索体验。

### UI 与搜索的连接

#### 让 UI 开关与搜索表达式同步

拥有丰富的过滤能力是一回事，让它们易于发现又不至于压垮用户，是另一回事。

为保持 UI 干净简单，我们只对全部可用过滤器中的一部分提供了 UI 组件。这意味着我们需要把 UI 过滤器开关的状态与搜索查询表达式连接起来。

为解决这个问题，我们实现了双向的过滤状态绑定。过滤状态可以从搜索查询生成，搜索查询也可以从过滤状态拼出来。

当用户在 UI 里切换某个过滤器开关时，过滤状态改变，搜索查询也随之改变；相应地，当搜索框里的查询输入变化时，改动也会反映到过滤状态以及 UI 元素上。

![搜索串与 UI 开关的双向绑定：任何一侧的改动都要先过 Lezer 解析成过滤状态，再按原有顺序拼回搜索串，UI 只负责呈现状态的一个子集。](/images/posts/grafana/1161-grafana-alerting-searching-for-grafana-alerts-just-got-faster-easier-and-more-accurate/01-search-state-sync.svg)

#### 过滤器的稳定顺序

我们还想实现的一点，是保持过滤器的顺序稳定。设想你已经在搜索框里敲了几个表达式，类似这样：

这里有三个过滤器，后面跟一段自由文本。现在假设你从 UI 开关改了 state 过滤器，state 过滤器会在搜索查询中保持它原来的位置。

为做到这一点，我们在用 UI 状态构建新查询之前会先解析已有查询，提取出过滤器的顺序，然后按原查询中的同一顺序应用更新后的过滤器。这提升了 UI 的可预期性，也让新的搜索体验易于使用。

### 进一步了解 Grafana Alerting

总而言之，在 Grafana Alerting 里管理多条告警规则可能很有挑战，但有了新的过滤能力，用户可以高效管理复杂的告警工作流。新搜索引擎的灵活性确保你能快速准确地找到需要的信息。归根结底，借助 Grafana Alerting，你可以及时处理潜在问题，提升系统的可靠性与可用时间。

想了解更多，请查阅 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/)，或访问我们的 [Grafana Incident & Response Management 页面](https://grafana.com/irm/)。你也可以点播观看 GrafanaCON 2022 上的入门演讲「[Alerting in Grafana 9](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/)」。

---

## 总结

- **搜索框胜过多控件面板。** 全部维度都摆成下拉框，会让界面立刻不可用；`key:value` 加自由文本的组合让「简单默认」和「强大按需」共存，这也是 GitHub、Jira 一类产品的共同选择。
- **语法必须能表达带空格的值。** 引号支持不是装饰：告警规则名里出现空格是常态，`rule:"High CPU usage"` 这类写法是可用性底线。
- **解析器是可复用的资产。** 借助 Lezer 的 dialect，同一套文法可以按需开关分支，扩展到 Grafana Alerting 的其他搜索场景，而不必重写一遍。
- **双向绑定要防循环与顺序抖动。** 从 UI 改状态、从搜索串改状态是两条路径，实现时必须先解析既有查询、保留过滤器顺序，否则用户每点一次开关，搜索框里的条件就会重排。
- **正则不是银弹。** 对需要理解结构、需要错误提示、需要按维度扩展的输入，文法 + 语法树比正则更可维护——尽管 Lezer 生成的解析器底层仍是正则。
