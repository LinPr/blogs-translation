# Grafana 1.8.0-rc1 发布！

> 原文标题：Grafana 1.8.0-rc1 Released!
> 原文链接：https://grafana.com/blog/grafana-1-8-0-rc1-released/
> 发布日期：2014-09-12

---

## 核心要点

- v1.8.0-rc1 是 Grafana 自首个版本以来最大的一次发布：templating 系统全部重写、Graphite 查询编辑器支持引用其它查询、InfluxDB 编辑器补上 `fill()` 与 group by time 下界。
- 原来的 filtering 正式改名为 templating，语法从 `[[variable]]` 换成 `$variable`，但旧写法在 1.8 里仍然可用，升级不会让老 dashboard 的变量失效。
- Graphite 侧可以用 `#A`、`#B` 这样的字母把别的查询当作函数参数，于是一张图里能同时画出总量和它所占的百分比。
- InfluxDB 侧有两处不兼容变更：raw query 必须自带 `$timeFilter`，否则时间范围和 zoom 都不工作；1.7 那个「下拉选列 + 操作 + 值」的 where 条件被换成一个自由文本框。
- `fill(0)` 必须配 group by time 的下界（`>10s` 语法）一起用，否则桶比写入还细时会填进并不存在的 0，堆叠图凭空多出一块。
- 新功能的文档当时还没写，作者下一周专门补文档；完整的 share（连当前时间范围一起分享）功能没赶上这一版。

## 导读

这篇是 1.8.0-rc1 的发布说明，同时充当了当时唯一可用的新功能文档。它回答的是「这次大改到底动了什么、升级会不会把我的 dashboard 弄坏」，结论分两半：可视化与查询编辑器是纯增量（混合样式、`#A` 引用查询、`fill()` 与 group by time 控制），而 InfluxDB 用户要付一次迁移成本，所有带 where 子句或 raw query 的面板都得改。templating 的重写是全文分量最重的一节，它把 1.7 的 filtering 变成了一套真正能跨数据源复用的变量体系。读完你能判断自己该不该在 rc 阶段升级、要改哪些查询，以及为什么 `fill(0)` 单独用是危险的。

---

新版本来了！v1.8.0-rc1 现在可以[下载](/get?pg=grafana-1-8-0-rc1-released&plcmt=in-text)。

这大概是自第一个版本发布以来最大的一次发布。新功能、增强和整体 UI 改进太多，这篇博文恐怕会很长。[play.grafana.org](https://play.grafana.org) 已经更新到 1.8.0-rc1，现在带上了 InfluxDB 的演示 dashboard。上面还有一块 [New features in v1.8](https://play.grafana.org/#/dashboard/db/new-features-in-v18) dashboard，专门展示这一版的部分新特性。

### 发布亮点

#### 1) 混合图形样式

你可以针对某一条 series，用它的名字或者正则表达式覆盖任意显示设置。柱状和折线可以混着画，右侧 y 轴可以单独关掉堆叠，你想得到的组合基本都能拼出来！

这些选项在 display styles 下面。

> 💡 **译注**：这是后来 Grafana「overrides（字段/系列覆盖）」的雏形。在此之前，样式是整张图的全局属性——要么全是柱状，要么全是折线；而运维面板里最常见的需求恰恰是「把阈值或者容量画成线、把实际写入量画成柱」。1.8 允许按 series 名或正则挑出子集单独设样式，等价于把「一张图」变成「一组共用一个坐标轴但各自渲染的 series」，这也是为什么它能和右侧 y 轴、堆叠开关随意组合。

#### 2) 改进的 templating 系统

templating 系统被完全重写。这个功能以前叫 filtering，从 1.8 起改名为 templating。templating 让你可以创建变量，并在 metric query、annotation query 和 panel title 里使用它们，从而做出通用、可复用的 dashboard。新的 templating 系统使用 `$variable` 语法，但旧的 `[[variable]]` 依然有效。

{{< figure src="/images/posts/grafana/007-grafana-1-8-0-rc1-released/01-templating.svg" caption="templating 的三段式：变量在 dashboard 里定义、向数据源取候选值，最后在查询发出之前被替换成展开后的表达式。" >}}

> 💡 **译注**：改名不是文字游戏，而是把「过滤」这层含混的说法换成准确机制：变量本质上是一个在渲染期做字符串替换的占位符，dashboard 里存的是 `$host`，真正发给数据源的是 `host1|host2`。理解这一点就能解释两件事——为什么正则截取（从 metric 名里抠出实例名）属于变量定义的一部分，以及为什么「All」选项的格式必须按数据源分开配：InfluxDB 认 `regex wildcard` / `regex values`，Graphite 认 `glob` / `wildcard`，填错了拼出来的查询语法就是非法的。

***新的 templating 编辑器***

新的 templating 系统现在完整支持 InfluxDB。你可以用正则从一个 metric 名里提取出需要的部分。对于「All」选项该怎么格式化，你也有完全的控制权，好让它适配不同的数据源。

InfluxDB 用户应该把 `All` 选项的格式设为 `regex wildcard` 或 `regex values`，Graphite 用户则应该用 `glob` 或 `wildcard`。

**Graphite 函数参数里的变量**现在函数参数也可以用模板变量了。有一个特殊的模板变量类型叫 `interval`，它包含一个自动计算的值，这个间隔是根据当前时间范围算出来的。

**模板变量的选择**现在选择模板变量时，你会得到一个文本框和一个自动补全下拉框。当一个变量有很多可能取值时，这很有用。

#### 3) UI 改进

**不再有模态框**所有编辑器现在都显示在菜单下方的编辑面板里。这感觉自然得多，也更快。所有编辑器也都做过打磨，整体看起来好了一些。

**改进的搜索与标签**搜索结果视图做了一次改版，现在带彩色标签。

你可以用上下方向键在搜索结果里移动。第一条结果始终处于高亮状态，按回车打开该 dashboard。你可以在 dashboard 设置的编辑面板里添加标签。按 tab 键可以把焦点移到标签链接上，再按一次回车就能看到所有标签的概览，点击某个标签即可按该标签过滤。

#### 4) 改进的 Graphite 查询编辑器

很多 Graphite 函数可以接受其它 series 作为参数，这是旧的查询编辑器做不到的。新的改进版查询编辑器允许你把其它查询当作函数参数。要引用另一个查询，用一个字母即可，比如 `#A`。

或者用同一件事的更短写法：

这非常强大，因为它让你可以在复杂表达式里复用查询——比如同时画出总量和百分比。如果某个查询只是给另一个查询当参数、本身不需要画出来，用眼睛图标把它隐藏即可。

> 💡 **译注**：`#A` 这类引用在 Graphite 里对应 `target` 别名的概念，但 1.8 把它做成了编辑器内的一等公民：每个查询槽位自动带一个字母，函数参数里写 `#A` 就等于把 A 的完整表达式内联进去。意义在于 Graphite 的很多函数（`asPercent`、`divideSeries`、`scale`）本来就要求输入是 series 列表，此前只能手写完整表达式，改一处名字要同步改好几处；有了引用之后，一份查询可以被多个表达式共享，面板里还能把它隐藏掉只留计算结果。

#### 5) InfluxDB 查询编辑器增强

InfluxDB 的查询编辑器升级了。现在每个查询占两行，给可能很长的 series 名留出更多空间。另外新增了添加 `fill(null)` 或 `fill(0)` 的选项。这两个选项非常重要、值得弄懂并用起来，因为它们解决了困扰许多 InfluxDB 用户的一些关键场景。

与 `fill(0)` 配合极其重要的一个设置，是查询下方新增的 group by time 选项。这个选项可以让你为所有查询设一个固定的 group by time，但更重要的是，它允许你为自动计算的 group by time 设一个下限。使用 `fill(0)` 时你并不希望在真实测量之间插入零，所以你的 group by time 绝不能小于写入频率。

自动 group by time 的下限用 `>10s` 这样的语法设置。这个特性与 `fill(0)` 配合，在堆叠多条 series 时很重要，它能保证每条 series 在每个时间点上都有值。

{{< figure src="/images/posts/grafana/007-grafana-1-8-0-rc1-released/02-fill-and-groupby.svg" caption="同一个写入节奏下，group by 桶比写入更细时 fill(0) 会填出假零（左），用 >10s 设下界后每个桶里都有真实值（右）。" >}}

> 💡 **译注**：`fill(0)` 补的是「这个桶确实没有写入」，语义上等价于「计数为零」。但 InfluxDB 的自动 group by 是按时间范围除以像素宽度算出来的，面板拉宽、时间范围缩短，桶就可能细到比采集间隔还小——这时桶里的空不是「零次写入」，而是「还没到下一次写入」，补 0 就变成了伪造数据。堆叠图会把这类假零叠加成一块并不存在的面积，看着像流量掉到 0，实际只是采样不足。设下界（`>10s`）等于告诉 Grafana：桶不许切得比写入节奏更细。

#### 6) InfluxDB 的不兼容变更

很抱歉，1.8 对 InfluxDB 用户有一些不兼容变更。所有用过 where 子句的查询和 raw query 都需要更新。

**Raw Queries**

```
select mean(value) from "app.status" where $timeFilter group by time($interval) fill(0) order asc
```

现在 raw query 必须包含 `$timeFilter` 变量，时间范围和 zoom 才能工作。以前 Grafana 会尝试解析查询、把时间范围过滤注入到正确的位置，但这很脆弱，而且如果查询里本来就有时间条件，可能拼出重复的 where 条件。raw query 现在还可以选择性地使用 `$interval` 变量，它会被替换成自动计算出的 group by time 间隔。

{{< figure src="/images/posts/grafana/007-grafana-1-8-0-rc1-released/03-raw-query-timefilter.svg" caption="时间过滤的责任从 Grafana 的字符串猜测转交给写查询的人：左侧是 1.7 的注入式做法与它可能拼出重复条件的结果，右侧是 1.8 的纯字符串替换。" >}}

> 💡 **译注**：这是典型的「把魔法换成契约」。1.7 的做法是 Grafana 猜 where 该插在哪，猜对的收益很小（用户少写一段），猜错的代价很大——子查询、引号里的 where、已有时间条件都会让注入位置出错，而失败表现是一张空图，没有任何报错。1.8 改成强制要求 `$timeFilter`，把责任交给写查询的人，换来的是「要么正确、要么明显不工作」的确定性。`$timeFilter` 和 `$interval` 都不是 InfluxDB 语法，而是 Grafana 渲染前做的字符串替换。

**Where 条件**

在 1.7.0 里你只能加一个 where 条件，用下拉框分别选列、操作符和值。这过于复杂，现在被替换成单个 where 条件文本框，你可以在里面写任意数量的 where 条件。如果你以编辑模式打开一张图，编辑器会尝试（用旧的模型）修补查询、替你构造出 where 条件。但只有进入编辑模式，这个「修补」过程才会发生。

#### 6) 其它改进

- panel 编辑与全屏模式有了 URL 状态：复制 URL，再打开就会直接进入该 panel 的编辑或全屏视图
- from 和 to 时间范围过滤可以通过 URL 传入，详见 [Issue #787](https://github.com/grafana/grafana/issues/787)

完整的分享功能——把 panel 或 dashboard 连同当前时间范围一起分享——没能赶上这一版，但很快就会来。

#### 7) 文档

新功能与变更的文档还没写，那将是下周的重点。在此之前，只能先靠这篇博文和 [play.grafana.org](https://play.grafana.org) 上的演示 dashboard 了。

#### 8) 下载

虽然我已经有两个项目赞助商，但这还不足以让我长期全职投入 Grafana。所以请[按你认为它值多少来付费](/donate?pg=grafana-1-8-0-rc1-released&plcmt=in-text)，并前往[下载](/get?pg=grafana-1-8-0-rc1-released&plcmt=in-text)页面获取下载链接和完整的 changelog。

### 10 月 8 日纽约 Grafana + InfluxDB Meetup

我 10 月 5 日飞纽约，会待两周。我的项目赞助商 [Squarespace](http://www.squarespace.com/) 将在 10 月 8 日举办一场 meetup，我和 InfluxDB 的 Paul Dix 都会去讲。[报名参加](http://www.meetup.com/Monitoring-NYC/events/205947512/)！

### Meetup、会议，以及公司演讲与辅导

如果你想请我去讲 Grafana、应用指标、build measure learn（构建—度量—学习）或者 Graphite，请发邮件到 [torkel@grafana.org](mailto:contact@grafana.org)。我住在瑞典斯德哥尔摩，所以差旅可能是个问题，但我很灵活，随时可以安排 :)

干杯，继续画图！Torkel

**非常感谢我的赞助商**

- [Sponsored by Squarespace](http://www.squarespace.com)
- [Sponsored by Dreamhost](http://www.dreamhost.com)

---

## 总结

- **templating 的重写是这一版真正的分水岭**：变量从「过滤某一列取值」升级成一套能作用于 metric query、annotation query、panel title 和 Graphite 函数参数的通用机制，`[[variable]]` 保持兼容意味着升级本身不会破坏已有 dashboard。
- **InfluxDB 用户要为升级付一次迁移成本**：raw query 必须补 `$timeFilter`（可选 `$interval`），旧的单条 where 下拉条件要重写成文本框；这两处都属于「不兼容」，先读 changelog 再升。
- **`fill(0)` 与 group by time 下界是一对，不能拆开用**：桶切得比写入细时，补零会把采样不足伪装成流量为零，堆叠图尤其明显。
- **适用边界**：这是 rc1，不是正式版；文档尚缺、分享功能未完成，生产环境建议等 1.8.0 正式版。Graphite 的 `#A` 引用只在 Graphite 数据源内有效，不能跨数据源。
- **容易踩的坑**：where 条件从旧模型迁移必须进入编辑模式触发「修补」；「All」选项的格式按数据源不同（InfluxDB 用 `regex wildcard` / `regex values`，Graphite 用 `glob` / `wildcard`），配错会拼出非法查询。
- 一句话：1.8.0 把 Grafana 从「画 Graphite 图的前端」推进成「能对不同数据源做同一套变量抽象的面板工具」，代价是 InfluxDB 用户要动手改查询。
