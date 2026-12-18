# 你该知道的 Grafana 转换（Transformations）

> 原文标题：You should know about… transformations in Grafana
> 原文链接：https://grafana.com/blog/you-should-know-about-transformations-in-grafana/
> 发布日期：2021-02-25

---

## 核心要点

- Transformations 自 **Grafana v7.0** 引入，作用位置是「查询结果集 → 可视化」之间，全部在浏览器里完成，不写回数据源。
- 作者最常用的场景是**跨数据源做数学运算**：把两个独立数据源的查询结果 join 到一起再计算。
- **join** 转换能把 `node_cpu_seconds_total` 这类多维度（user / system / iowait / nice）时间序列压成「每个时间戳一行」，之后才能按时间戳求所有 CPU mode 的和。
- **group by** 让不支持 SQL 的数据源也获得类似 SQL 的分组聚合能力，例如把每个学生多科成绩折成一行平均分。
- **organize fields** 只改列的顺序 / 名称 / 可见性，**sort by** 负责排序；转换按添加顺序依次执行，顺序会影响最终输出。
- v7.4 又新增了一批转换；点转换行右侧的 bug 图标可以打开 debug view，同时看输入和输出结果集。

## 导读

Grafana 的 transformations 到底是什么、能解决什么问题？这篇文章给出的答案是：它是加在查询之后、渲染之前的一层「浏览器内数据处理」，让没权限改数据源的人也能在可视化层做 join、聚合、排序和字段整理。文末由 Solutions Engineering 团队的三位成员各分享一个真实爱用场景——Aengus 的 join、Ronald 的 group by、Christine 的 organize fields + sort by——每个都带前后对比。读完你能判断手上的数据该用哪种转换、为什么转换顺序会改变结果，以及数据「画不出来」时该往哪儿看。

---

Transformations（转换）是在 [Grafana v7.0](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/?pg=you-should-know-about-transformations-in-grafana&plcmt=in-text) 引入的，这里我想提醒一句：你可以用它对数据做不少相当巧妙的处理，而且全在浏览器里完成。转换会在查询结果集被送去可视化**之前**处理它，因此你能把彼此独立的时间序列连接起来、跨查询做数学运算，以及更多。

![Transformations 的位置：查询层各自返回结果集，转换层按添加顺序逐级求值，最后交给可视化层渲染——数据不进后端。](/images/posts/grafana/604-you-should-know-about-transformations-in-grafana/01-transform-pipeline.svg)

我最常用的场景，通常是跨多个数据源做数学运算。

下面是一个把两个独立数据源合并成一个的例子。

（原文此处为截图：两个数据源的查询结果经转换合并成一条曲线。）

但这还不是全部！

我联系了几位 Solutions Engineering 团队的成员，请他们分享自己最喜欢的转换——我们认为这些你也该知道。

## 来自 Aengus

Grafana 7 里的转换带来了在 dashboard 内操作数据的能力。在此之前，转换必须在数据本身上完成；现在，如果你没有权限改动数据本身，可以在可视化层做。我的一些同事会聊转换数据时常见的操作，比如聚合、计算、分组和过滤。我最喜欢的是 **join 转换**：现在你既能操作时间序列，也能操作「静态」关系型数据，让它们在 dashboard 里更易读，也为下游计算做好准备。举个例子，对一条简单的时间序列指标 `node_cpu_seconds_total` 做查询。即便只是单机单 CPU，这个查询也会返回大量维度——覆盖所有 CPU mode（user、system、iowait、nice 等）。用它做表格可视化（比如在计算所有 mode 之和之前先看一眼，很有用）时，数据会以「带全部维度的一串时间序列」形式呈现。要把它转成更适合计算的格式，就用 join 转换，把数据变成「每个时间戳一行、所有 mode 并排」的形式。这样你就能按时间戳计算所有 mode 的总和了。

join 之前的数据，时间序列格式：

join 之后的数据，列式格式：

静态 / 关系型数据同理：你也可以把多条结果转置成一行，同样是为了可读性和下游计算。

静态 / 关系型数据 join 之前：

静态 / 关系型数据 join 之后，合并成一条结果：

## 来自 Ronald

我最喜欢的其实和 Eldin、Aengus 一样——我经常用它们来合并和操作多个来源的数据，从而得出新的洞察。

所以我换个角度，讲一个我也很常用的：**group by**。

它是一种方法：把多个不同取值、但都属于同一序列（不一定是时间序列）的数据，按其中某一列折叠成一个更小的子集。SQL 原生就有这个能力，并且用得很频繁，因为它能从海量数据里提炼出模式。

但并非所有数据源都懂 SQL。有时候，对更简单的数据源来说，这个能力会很好用。于是就有了 group by 转换！把它作用在 Grafana 的数据上，你可以把一大堆零散的数据点……

……变成一组可控得多的计算结果：

这里我们把学生在多门科目上的分数，归约成了每个学生一个平均分。可以发成绩单了！

## 来自 Christine

和 Ronald 一样，我对这个被频繁使用的 **group by** 也情有独钟——它利用转换的类 SQL 能力，从根本上改变你的数据集。但有时候，面板需要的只是一个小小的调整，就能大幅改善可视化的整洁度。

用 **organize fields** 转换，你可以重排表格列、重命名字段，甚至隐藏不想可视化的字段。

在下面的例子里，我在 **organize fields** 之后又加了一个叫 **sort by** 的转换，它能把指定字段按升序排列。是的，你完全可以把不同的转换层层叠加上去。但请记住，转换是一个接一个应用的，所以你添加转换的顺序会影响最终输出。

在我的例子里，我把左下这张表改成：**severity** 作为第一列、按 **severity** 字段值对行排序、隐藏 **impact** 字段，得到右下这张表。这样我一眼就能看出哪些 ticket 的严重级别最高，是不是方便多了？

## 专业提示

转换有时会产生无法用图形绘制的数据。遇到这种情况，Grafana 会在可视化上给出一个建议，点一下就能切换成表格可视化。这通常能帮你更好地理解转换对数据做了什么。

我还想补充一点：你可以看到转换的输入和输出结果集。点击转换行右侧的 bug 图标，Grafana 会在转换行下方显示 debug 视图。

> 💡 **译注**：debug view 之所以是排查转换问题的第一落点，是因为转换按顺序逐级求值——某个中间步骤把列名或类型改坏了，错误会一路传到最后一个转换，最终只在图上表现为「数据画不出来」。逐个查看每一级的输入/输出，才能定位到底是哪一步动了数据。另外，7.x 里的转换本质是前端对结果集做的一次性变形，它不会替你省下查询开销：过滤和聚合该下推到数据源时仍应下推。

## 最后

收个尾：我想宣布一下，[7.4 里又出了一批新转换](https://grafana.com/blog/2021/02/04/grafana-7.4-released-next-generation-graph-panel-with-30-fps-live-streaming-prometheus-exemplar-support-trace-to-logs-and-more/?pg=you-should-know-about-transformations-in-grafana&plcmt=in-text)，[值得一看](https://grafana.com/docs/grafana/latest/whatsnew/whats-new-in-v7-4/?pg=you-should-know-about-transformations-in-grafana&plcmt=in-text#new-transformations)。也请务必读一遍 [transformations 的完整文档](https://grafana.com/docs/grafana/latest/panels/transformations/?pg=you-should-know-about-transformations-in-grafana&plcmt=in-text)。希望你能在漂亮的面板里用上几个。

Ba dum tss.

*上手 Grafana、[Prometheus](https://grafana.com/oss/prometheus?pg=you-should-know-about-transformations-in-grafana&plcmt=in-text)、[Loki 日志](https://grafana.com/oss/loki/?pg=you-should-know-about-transformations-in-grafana&plcmt=in-text) 和 [Tempo 链路追踪](https://grafana.com/oss/tempo/?pg=you-should-know-about-transformations-in-grafana&plcmt=in-text) 最省事的方式是 Grafana Cloud，[我们最近还新增了免费套餐并升级了付费套餐](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=you-should-know-about-transformations-in-grafana&plcmt=in-text)。如果你还没在用 Grafana Cloud，[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，看看哪个套餐适合你的场景。*

---

## 总结

- **转换的价值在「权限外」场景**：数据源改不动、SQL 写不了的时候，join / group by / organize fields 让你在可视化层补齐最后一公里；能下推到数据源的计算仍应下推，别把十万行原始数据拉到浏览器里再聚合。
- **join 是解决「多维度一行化」的钥匙**：`node_cpu_seconds_total` 这类指标天然是多条 series，不 join 就无法按时间戳跨 mode 求和；静态关系型数据也是同一套用法。
- **group by 是给非 SQL 数据源的补丁**：它模仿 SQL 的分组聚合语义，适合学生成绩、工单这类表格数据的降噪，但不具备 SQL 的窗口函数与 join 能力。
- **顺序即语义**：转换按添加顺序逐级求值，`organize fields` 重命名了字段，后面按旧字段名配置的转换就会失配——调不出结果时先看顺序。
- **数据画不出来不是 bug**：多半是转换输出不再是时间序列结构，看 debug view 定位到具体哪一级，再决定切表格还是改转换。
- 一句话：transformations 把 Grafana 从「只会画查询结果」变成「能顺手整形结果」。
