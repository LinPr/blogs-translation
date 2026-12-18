# 把 Grafana Loki 用偏门：搭一套低成本的 Twitter 分析

> 原文标题：Going off-label with Grafana Loki: How to set up a low-cost Twitter analysis
> 原文链接：https://grafana.com/blog/going-off-label-with-grafana-loki-how-to-set-up-a-low-cost-twitter-analysis/
> 发布日期：2022-02-08

---

## 核心要点

- 「off-label」指把产品用在设计目的之外；Loki 因为**不索引日志内容、只索引标签**，天然适合存任意纯文本，不限于日志。
- 项目只用一个标签 `source=twitter`，所有查询都以 `{source="twitter"}` 开头，再接 LogQL 管道做过滤与聚合。
- 四条够用的查询：`|=` 精确子串、`|~ "(?i)bitcoin"` 大小写不敏感正则、`count_over_time((...)[1m])` 计数、`rate(...[60m])` 求速率。
- 因为推文永不停止，需要的后端必须能横向扩展；作者用 Bearer token 从 Twitter API 拉流，写进 Grafana Cloud Logs、Grafana Enterprise Logs 或开源自建 Loki 都可以。
- 同一套方法可复用到 Reddit 评论、stocktwits、Mastodon、Salesforce Chatter、JIRA 更新等任何能落成纯文本的流式数据。

## 导读

这篇文章是 Loki 的一次「非常规用法」实验：作者想证明 Grafana Loki 不只能当日志后端。论证的起点是 Loki 的索引模型——它不建全文索引，只索引标签，正文以压缩块存放，所以任何纯文本都能塞进去。接下来他用 Twitter API 拉流、写入 Loki，再用 LogQL 做子串搜索、正则搜索、计数和求速率，全程只用一个标签。读完你会知道这套做法为什么成立、查询怎么写，以及它适合什么样的数据。

---

「off-label」这个词用来描述一个产品被成功地用在原本设计目的之外的场景。这在制药行业相当常见，但在软件世界里也会发生。

[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 最初是作为——并且现在也是以——一个简单、对 [Prometheus](https://grafana.com/oss/prometheus/?pg=blog&plcmt=body-txt) 友好、总拥有成本极低的日志后端而写的。它在设计目的上表现出色，但它的架构也让它成为「偏门用法」的富矿。

原因如下：Loki 不索引日志的内容。它只索引你附加到日志上的标签——和 Prometheus 一样。也正因为如此，它接受所有日志格式。事实上，Loki 真正做的事情是存储纯文本片段，并为随附的元数据建索引。想清楚这些，就很容易意识到：Grafana Loki 完全可以不用来存日志。

一旦我意识到 Loki 如此灵活，就想找点合适的数据流进 Loki 来验证这个想法。十多年来 Twitter 一直是个有意思的地方，而人们分析推文流的时间也一样长。这个 API 足够直白，可定制性也很强。

如果你想分析任意时间段内的推文，就需要把它们存进一个可查询的后端。你可能还想跟踪关于推文的数值型指标，比如某个词被用了多少次。而由于推文根本不会停，你还需要能扩展。Grafana Loki 当然可以轻松搞定这一切。

## 开始上手

整条链路很朴素：脚本用 Bearer token 从 Twitter API 拉流，把每条推文连同 `source=twitter` 这一个标签写进 Loki，之后所有分析都在 Explore 里用 LogQL 完成。下图是这条数据流：

![推文流的处理链路：loki-twitter 脚本从 Twitter API 取流并写入 Loki，Loki 只索引标签、正文按块存储，查询端用 LogQL 在 Explore 里做过滤与聚合。](/images/posts/grafana/853-going-off-label-with-grafana-loki-how-to-set-up-a-low-cost-twitter-analysis/01-flow.svg)

我为这个项目用的示例代码在[这里](https://github.com/techgnosis/loki-twitter)。它通过 Bearer token 访问 Twitter API，把推文流式写入你想要的任意 Loki 后端（[Grafana Cloud Logs](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)、[Grafana Enterprise Logs](https://grafana.com/products/enterprise/logs/?pg=blog&plcmt=body-txt)，或[开源 Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)）。

要开始，你只需打开 Grafana，点左侧的「Explore」图标（那个指南针）。在页面顶部的下拉框里选中你的 Loki 数据源，然后就可以用 LogQL 分析推文了。

所有 LogQL 查询都由两部分组成：日志流选择器和日志管道。当你把数据推给 Loki 时，必须同时推送描述这些数据的元数据。这些元数据被定义为键值对，称为标签（label）。本文用到的 Python 代码只用一个标签，`source=twitter`。你做的任何查询都会始终使用同一个标签选择器：`{source="twitter"}`

![Explore 模式中分析推文所需的日志流选择器](https://a-us.storyblok.com/f/1022730/4600002c65/twitteranalysis1.png/m/filters:format(webp):quality(90)/)

*Explore 模式中分析推文所需的日志流选择器*

接下来你需要日志管道。它定义了你希望在日志里搜索什么。举例来说，如果你想在所有推文里搜索 “@elonmusk”，就要这样写：

`{source="twitter"} |= "@elonmusk"`

> 💡 **译注**：这种「标签选择器 + 管道」的分工是 Loki 成本结构的关键。选择器命中的是索引，决定要读哪些块；管道表达式（`|=`、`|~`）则在读出来的块上做过滤，是**按需扫描**而非提前建索引。所以写法上有个隐含规则：能放进标签（低基数、有固定取值）的条件放标签，别为了查得快把每个词都做成标签——那会让索引膨胀，Loki 也就失去了相对 Elasticsearch 的成本优势。

**提示：** 在 Grafana 里使用 Explore 模式时，在查询框中按 “Enter” 会插入换行。你可以按 Shift+Enter 触发查询，而不是插入换行。

你也可以使用完整的 RE2 正则引擎（规则见[这里](https://github.com/google/re2/wiki/Syntax)）。对于需要特殊规则的查询，可以用「flags」。`i` flag 让查询大小写不敏感。所以如果你想对 `bitcoin`、`Bitcoin`、`BITCOIN` 等等做大小写不敏感搜索，就要这样写：

`{source="twitter"} |~ "(?i)bitcoin"`

![对 “bitcoin” 做大小写不敏感查询](https://a-us.storyblok.com/f/1022730/beeb48de0b/twitteranalysis2.png/m/filters:format(webp):quality(90)/)

*对 “bitcoin” 做大小写不敏感查询*

Grafana Loki 允许你从 LogQL 查询中生成指标。举例来说，我们不只是查找推文中特定的内容，还可以统计特定内容出现的次数。

你可以用 `count_over_time` 函数统计某个词在一段时间内出现的次数。如果你好奇人们多久说一次 “NFT”（剧透：比 “bitcoin” 频繁得多），可以这样写：

`count_over_time(({source="twitter"} |~ "(?i)nft")[1m])`

![按一分钟区间统计大小写不敏感的 “nft” 出现次数](https://a-us.storyblok.com/f/1022730/6a635625f9/twitteranalysis3.png/m/filters:format(webp):quality(90)/)

*按一分钟区间统计大小写不敏感的 “nft” 出现次数*

大多数时候，理解某件事发生的**速率**比理解它的绝对次数更有意思。Grafana Loki 让这件事同样简单。如果你想得到 “interest rate” 这个短语在一小时区间内的发生速率，可以这样快速得出：

`rate({source="twitter"} |~ "(?i)interest rate"[60m])`

![人们每 60 分钟说一次 “interest rate” 的频率](https://a-us.storyblok.com/f/1022730/c1124df8cf/twitteranalysis4.png/m/filters:format(webp):quality(90)/)

*人们每 60 分钟说一次 “interest rate” 的频率*

## 无尽的可能性

我可以花一整天编 LogQL 查询来探索数据，但这篇博客还是保持简单。

你可以把同样的流程用在任何其他流式数据源上：Reddit 评论、stocktwits、Mastodon、Salesforce Chatter、JIRA 更新，随便你说。任何你能以纯文本捕获的东西，都可以轻松存进 Loki 做分析。去文档里探索 LogQL（见[这里](https://grafana.com/docs/loki/latest/logql/log_queries/?pg=blog&plcmt=body-txt)），然后看看世界在想什么。查询愉快！

*Grafana Cloud 是上手 metrics、logs、traces 和仪表盘最省事的方式。我们提供慷慨的永久免费额度，并有适配各种场景的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

## 总结

- **成立的前提**：Loki 只索引标签、不索引正文。这一点既是它便宜的原因，也是它能存任意纯文本的原因——对 Loki 来说，一条推文和一行应用日志没有本质区别。
- **查询结构**：`{标签选择器}` 决定读哪些块，管道 `|=` / `|~` 在这之上过滤，`count_over_time` 与 `rate` 把过滤结果变成可画的指标序列。
- **标签越少越好**：本文全程只用 `source=twitter`。如果把每条推文的词汇都做成标签，索引会爆，成本优势立刻消失。
- **适用边界**：这套做法适合「写入量大、按时间范围检索、容忍扫描」的场景；如果主要需求是按任意字段做精确检索与聚合，传统全文索引后端仍更合适。
- **迁移成本**：任何能落成纯文本 + 少量标签的流式数据（评论、工单更新、聊天记录）都能复用同一条链路，代码只需换数据源。
