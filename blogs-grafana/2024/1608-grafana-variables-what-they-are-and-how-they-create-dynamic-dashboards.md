# Grafana 变量：它们是什么，以及如何用它做出动态仪表盘

> 原文标题：Grafana variables: what they are and how they create dynamic dashboards
> 原文链接：https://grafana.com/blog/grafana-variables-what-they-are-and-how-they-create-dynamic-dashboards/
> 发布日期：2024-10-31

---


## 核心要点

- 世界上有 195 个国家，算上属地与保护地就更多了
- 在这个例子里，你会看到「Cart Service」这个名字，但查询用的是实际的应用代号，例如「CRTS005Q」
- 默认情况下，变量一次只有一个值
- 不过你可以把变量配置为允许多选，Grafana 随后会以适配你数据源的格式把这些值传下去
- 同样默认地，变量的写法是 $varname

## 导读

构建 Grafana 仪表盘时一个常见模式是「一次展示许多对象的数据」，比如同时监控几百台服务器。但如果其中*某一台*服务器出了问题呢？你希望能快速定位到那一台，然后钻进去看细节，而不被其他系统的噪声淹没。在 Grafana 里，仪表盘*变量*是过滤数据、聚焦到你最关心的信息的绝佳方式。（全文分 4 个小节展开。）

---

[变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt)让你的 Grafana 仪表盘从静态变成动态。它让你过滤和搜索最关心的数据，而不必修改查询或重建仪表盘。它是 Grafana 最强大的功能之一，让找到所需数据变得又快又轻松。

我们来探究 Grafana 变量的工作原理，以及何时、何地、如何使用它们。

## 什么是 Grafana 变量？

变量让你设定一些值，这些值可以被传入[查询](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/?pg=blog&plcmt=body-txt)或[转换](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=blog&plcmt=body-txt)。

回到前面服务器的例子：为每一台你想监控的服务器都建一个仪表盘，会非常痛苦。用变量，你可以建一个通用仪表盘，然后从下拉列表里挑选要监控的那台服务器。

***注意：**要在 Grafana 中创建和管理变量，你需要[编辑者或管理员权限](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/?pg=blog&plcmt=body-txt/#organization-roles)。*

除了下拉列表，变量也可以在仪表盘顶部以文本框形式显示，便于访问（当然也可以选择隐藏）。

Grafana 中的变量就像计算机程序或数学公式里的变量。它们是你可以放进查询里的占位符，查询运行时会被替换成变量的实际值。

默认情况下，变量一次只有一个值。不过你可以把变量配置为允许多选，Grafana 随后会以适配你数据源的格式把这些值传下去。例如，如果你用 SQL 数据源，Grafana 会用逗号分隔多个值；如果你用 Prometheus，Grafana 会用竖线（|）分隔，等等。

同样默认地，变量的写法是 `$varname`。还有更高级的用法，超出本文范围。更多信息请查阅我们的 [Grafana 变量文档](https://grafana.com/docs/grafana/latest/dashboards/variables/variable-syntax/?pg=blog&plcmt=body-txt)。

## 变量的类型以及何时使用

Grafana 中的变量主要有两类：**全局变量**与**用户自定义变量**。

[全局变量](https://grafana.com/docs/grafana/latest/dashboards/variables/add-template-variables/?pg=blog&plcmt=body-txt/#global-variables)是内置的、自动填充的。例如 `${__user}` 包含当前登录用户名。它们对所有仪表盘都存在，你不需要做任何特别的事来创建它们。

用户自定义变量是你自己创建并设定值的变量。下面所有例子都是用户自定义变量，也能在 [play.grafana.org](https://play.grafana.org/d/ddvzyhqvzw83kf/dashboard-variables) 上找到。

### 查询变量（Query variables）

能从一份你确认存在于数据中的值列表里做选择，是很有用的。例如在一个展示服务器信息的仪表盘上，你也许想按服务器名过滤，但总有打错字的风险。那不如用一个装着真实服务器名的下拉列表。

查询变量让你用数据源直接返回的值来填充下拉列表。做法是写一条返回这些值的查询。具体写什么查询取决于你的数据源——比如 SQL 查询与 PromQL、Influx 查询长得完全不同。

> *在我们的文档里，谈到变量时会看到* *[template](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt/#templates)* *这个词。template 就是任何使用了变量的查询。例如，如果你要管理一个监控多台服务器的场景，你可以给每台服务器各建一个仪表盘；也可以只建一个仪表盘，用带 template 查询的面板。*

### 自定义变量（Custom variables）

自定义变量与查询变量相似，同样提供一个下拉列表供你选择。区别在于，它不是从数据源取值，而是由你手动设定列表中的值。

你可以用几种方式来定义自定义变量。最简单的是直接写出一份以逗号分隔的、你希望能选择的值列表。

你也可以提供键/值对，这能给出更友好的数据视图。例如，你可能有难以记住的内部应用代号。这时你可以用更友好的名字作键，用应用代号作值。

键/值对用 `:` 分隔。所以对于一份应用列表，你可能会写成：

```
    Cart Service : CRTS005Q , Checkout Service : CK614 , Review Service : RV115T
```

在这个例子里，你会看到「Cart Service」这个名字，但查询用的是实际的应用代号，例如「CRTS005Q」。

### 文本框变量（Textbox variables）

文本框变量在仪表盘顶部创建一个可输入文本的框。它适合日志中的自定义搜索，或类似的、你事先不知道自己要找什么的场景。

例如，你也许有一个包含公司全部员工信息的数据库，以及一个查看员工信息的仪表盘。姓名可能有几万个，用查询变量做下拉列表就不太实用了。这时你可以放一个文本框，在里面输入姓名，由 SQL 查询用它去找你要的那位员工。

### 常量变量（Constant variables）

常量变量的独特之处是：它不显示在仪表盘上，其值只能由管理员或编辑者在仪表盘设置面板里修改。于是你可能会问：既然这些变量既不可见也不可改，那为什么还要有？

当你有一个通常静态、但偶尔需要变更的值时，常量就很有用。例如，你可能正在多个区域逐步上线某个服务。在一个展示该服务基础设施的仪表盘里，你会想排除那些服务尚未上线的区域。把区域过滤条件手动写进每一条查询既繁琐又易错，所以你可以改用常量。当你新增区域时，只需在一处把区域加进常量，所有查询就都会立刻跟着更新。

### 数据源变量（Data source variables）

有时你的数据分布在多个仓库/后端里。你可能有开发与生产两套环境，各自有独立的 Prometheus 后端；或者你运行的每个服务各有一个 SQL 数据库。你希望有一个仪表盘能同时支持这些，但允许你在查看时切换后端数据库。

数据源变量让这成为可能。你选择作为目标的数据源类型（例如 MySQL、Influx 或 Prometheus），然后在仪表盘里切换它们。任何把该数据源变量作为后端数据源的面板，都会在你改变变量时自动更新。

定义变量时你可以用正则做更高级的过滤。例如你可能想排除无关的数据源。如果你有一个应用仪表盘，其中所有应用数据库都以「APP」开头，你可以用 `^APP.*` 这样的正则把不以「APP」开头的东西都过滤掉。

注意这只在数据源类型相同时才可行。你不能混合不同种类的数据源，比如 Prometheus 与 PostgreSQL，因为它们的查询语言不同（且互不兼容）。

### 间隔变量（Interval variables）

间隔变量的行为类似仪表盘上默认的时间选择器。它让你在仪表盘默认时间范围之外，再选一个时间段。与其他变量一样，凡是查询里适合放时间范围的地方都能用它——它不会覆盖仪表盘上的[默认时间选择器](https://grafana.com/docs/grafana/latest/dashboards/use-dashboards/?pg=blog&plcmt=body-txt/#time-units-and-relative-ranges)。

间隔变量适合比较两个时间段的数据。例如你可能想看当前数据，但同时也想看同一环境在一小时前、一天前或一周前的样子。有了间隔变量，你可以轻松地在某些查询上切换历史时段，而不改变仪表盘的主时间范围。

### Ad hoc 过滤变量

某些数据源支持类似查询变量的自动过滤，但不需要你真的写查询。如果你用的是 Prometheus、Grafana Loki、InfluxDB、Elasticsearch 这类数据源，ad hoc filter 就是过滤数据的简便方式——同样不必写查询。

如果数据源不支持 ad hoc filter，Grafana 会提示你。

### 链式变量（Chained variables）

有时你想在一个变量的查询里使用另一个变量的值。例如你可能想先选区域，再选应用，以此来过滤数据。如果并非所有应用都在所有区域可用，你就只想显示在你所选区域中可用的应用。

要做到这点，你可以在应用变量的查询里使用区域变量；这通常被称为链式（chaining）或链式变量。它的用法与在仪表盘面板里使用变量完全一样——直接引用变量名，比如 `$region`。

想了解更多，请查阅我们的 [Grafana 变量文档](https://grafana.com/docs/grafana/latest/dashboards/variables/add-template-variables/?pg=blog&plcmt=body-txt/#chained-variables)。

下图示意几种变量之间的依赖与作用位置：

```
   ┌────────────────────────────────────────────────────────────┐
   │ Dashboard 顶部变量栏                                        │
   │  [region ▼] ──┐                                             │
   │               │ 被引用                                      │
   │  [app ▼] ◀────┘  （链式变量：app 的可选值随 region 收窄）    │
   │  [interval ▼]  [country ▼]  [log search: ______ ]           │
   └───────┬──────────────┬───────────────┬─────────────────────┘
           │              │               │
           ▼              ▼               ▼
   ┌──────────────────────────────────────────────────────────┐
   │ 面板查询                                                   │
   │  PromQL:  up{region="$region", app=~"$app"}               │
   │  SQL:     WHERE country LIKE '$country' AND t > now()-$interval │
   └───────┬──────────────────────────────────────────────────┘
           │
           ▼
   ┌──────────────────────────────────────────────────────────┐
   │ 数据源 / 转换 → 面板渲染                                   │
   │  数据源变量还可动态切换整个面板的后端                       │
   └──────────────────────────────────────────────────────────┘
```

## 配合 data link 使用变量

如我们所说，变量以一组下拉列表或文本框的形式显示在仪表盘顶部。但过滤仪表盘时，你往往要在很长的列表里翻找。

如果能直接点击面板里的某个值就快速过滤数据，岂不美哉？不必在长列表里翻，看到数据时直接点你关心的那个值就行。这正是 [data link](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/?pg=blog&plcmt=body-txt) 的用武之地。

设想我们有一个展示各国概况的仪表盘：语言、主要城市、人口结构。世界上有 195 个国家，算上属地与保护地就更多了。在那么长的下拉列表里滚动要花不少时间。换一种做法：用 data link 让这些国家变得可点击，直接在仪表盘里改变量。

本节我们走一遍怎么做，你也可以在 [play.grafana.org](https://play.grafana.org/d/edvi435reeio0c/clickable-values-to-set-variables) 上看一个示例仪表盘。

### 用 data link 设置变量

我们先从 MySQL 里的一些数据开始，不过这对任何数据源都适用。

这个仪表盘展示国家与城市的人口数据。数据很多，所以我们希望一次只聚焦一个国家来看。我们来加一个仪表盘变量来过滤这个视图。

这给了我们一份所有国家代码的列表，可以用来过滤仪表盘上的查询。（注意我们为「All」选项加了一个自定义的 `%` 值。这是因为 SQL 把 `%` 当作可匹配任何内容的通配符。这样，如果我们仍想一次看到所有国家，就可以用它来实现。）

我们可以在查询里使用这个变量，按所选内容过滤。

到目前为止都很标准：下拉框里有一份国家代码列表，我们选想要的那个。但国家太多了！理想情况下，我们希望能直接点大表格里相关的条目，立刻过滤到那个国家。

那我们就用 data link 来设置这个变量。首先选一个 table 面板，在国家代码字段上添加一个 [field override](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-overrides/?pg=grafana-variables-what-they-are-and-how-they-create-dynamic-dashboards&plcmt=in-text)。

在这个 override 里，我们添加一个 data link，它会让该字段的内容变成可点击的 URL。

接下来是妙处所在：作为 URL，我们使用当前正在编辑的这个仪表盘的 URL，并把变量的值加到请求里。变量会叫「var-country」，因为我们的仪表盘变量名叫「country」。（Grafana URL 里的变量总是在你起的名字前面加 `var-`。）

> *你可能已经注意到，变量变化时会被写进 URL。如果没有，打开一个带变量的仪表盘试试改变量。看向地址栏，你会看到选择时变量在那里变化。你可能需要点一下地址栏才能看到完整 URL，因为有些浏览器默认会隐藏它。*

我们想把变量设为浏览者正在点击的那个值。所以按 **control+space**（Mac 上是 **command+space**）唤出变量选择器，选 CountryCode 字段。

做完之后，我们的变量会是这个样子：

然后我们在仪表盘的所有面板上重复这些步骤。

完成后，我们就会有一批指向同一仪表盘的可点击链接，点表格就能让仪表盘更新变量。

现在我们就能用这个仪表盘放大到关心的数据，而不必在长列表里翻找。

## 进一步学习

变量是 Grafana 的强大功能。使用变量能让仪表盘变得可交互，让你用一个仪表盘展示多种信息。添加变量也让仪表盘浏览者能聚焦到对自己重要的数据上，把无关内容排除在外。

想进一步了解变量，请查阅我们的[文档](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=blog&plcmt=body-txt)，也可以访问我们的 [Grafana 社区论坛](https://community.grafana.com/c/support/33?pg=grafana-variables-what-they-are-and-how-they-create-dynamic-dashboards&plcmt=in-text)。

> 💡 **译注**：文中「data link 设置变量」的做法依赖 Grafana 的一个隐式约定：仪表盘 URL 里的 `var-<name>` 参数会在页面加载时被读取并覆盖同名变量的当前值。因此把「当前仪表盘 URL + `var-country=${__field.labels.CountryCode}`」做成 data link，本质上就是「用点击改写 URL，再用 URL 改写变量」。注意 `%` 那个技巧只对 SQL 数据源成立，Prometheus 场景下对应的做法是留空或使用正则匹配符。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace 与仪表盘的最简单方式。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 世界上有 195 个国家，算上属地与保护地就更多了
- 在这个例子里，你会看到「Cart Service」这个名字，但查询用的是实际的应用代号，例如「CRTS005Q」
- 默认情况下，变量一次只有一个值

**行文脉络**

- 什么是 Grafana 变量？
- 变量的类型以及何时使用
- 配合 data link 使用变量
- 进一步学习

*（本段由正文结构与核心要点自动整理。）*
