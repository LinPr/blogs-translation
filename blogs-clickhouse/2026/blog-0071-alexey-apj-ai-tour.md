# 5 个国家、12 天、一个 ClickHouse：Alexey 的 APJ AI 之旅

> 原文标题：5 countries, 12 days, one ClickHouse: inside Alexey's APJ AI Tour
> 原文链接：https://clickhouse.com/blog/alexey-apj-ai-tour
> 发布日期：2026-07-28
> 原文作者：Siddhant Agarwal

---

## 核心要点

- ClickHouse 的 CTO 兼创造者 Alexey Milovidov 用 **12 天**跑完 **5 个国家、6 座城市**：孟买、班加罗尔、新加坡、雅加达、首尔、东京。
- 行程含 **3 场 Confluent Data Streaming World Tour**（孟买、班加罗尔、雅加达）、**4 场 ClickHouse meetup**、**10 场以上**企业客户会议，以及大量媒体采访与高管圆桌。
- 在雅加达一天之内落地、入住、主持 meetup；在首尔只停留一天，仍安排了 2 场大型韩企会议加 1 场 meetup。
- 日本站以 **4 月 27 日的 ClickHouse Japan Launch Event** 收尾，标志着正式进入日本市场。
- 文章的核心论点是「亲自到场」：面对面收获的问题、10AM 周六 meetup 里的对话，与 Zoom 或销售 deck 完全不同。
- APJ 是 ClickHouse 增长最快的区域之一，客户的反馈回路只有在「数据库的创造者在现场」时才真正成立。

## 导读

这是一篇行程复盘，不是技术文章。作者把 Alexey 从 4 月 12 日凌晨落地孟买，到 4 月 27 日东京发布会收尾的十二天，按城市切成四段，逐段列出会议、发布会、圆桌、采访和 meetup。第二半段给出数字化总结，并解释了为什么这种高强度出差对 ClickHouse 这个项目是有意义的：数据库在开放中构建、由真正使用它的人构建，而 APJ 的客户正在用它把引擎推向新的方向。读完你能拿到一份 APJ 社区活动的现场记录，也能理解官方对「社区优先」这件事的具体投入方式。

---

当写下 ClickHouse 的人决定飞越半个地球，去面对面见客户时，你会为这件事在日历上腾出位置。而当他决定用十二天跑五个国家时，你开始怀疑他是不是偷偷跑在自己造的那个查询引擎上。

上个月，我们的 CTO、ClickHouse 的创造者 [Alexey Milovidov](https://clickhouse.com/authors/alexey-milovidov) 踏上了一趟疯狂的 12 天 APJ 之旅，这个强度足以把大多数凡人累垮。孟买、班加罗尔、新加坡、雅加达、首尔、东京。客户会议、主题演讲、高管圆桌、媒体采访、meetup——常常是同一天里，有时在一座城市的两头，偶尔在一片大陆的两头。

事情是这样展开的。

## 第一站：印度——孟买与班加罗尔（4 月 13–18 日）

Alexey 在 4 月 12 日星期天刚过午夜降落孟买，刚从阿姆斯特丹飞来的 KLM 航班上下来。首站是在 Jio World Convention Centre 举办的 [Confluent Data Streaming World Tour](https://events.confluent.io/dswt2026mumbai)，Alexey 上台讲了客户实际在跑的规模下的实时分析。30 分钟的演讲，接着是 ET 高管圆桌，接着是[媒体采访](https://etedge-insights.com/resources/in-conversation/the-case-for-simplicity-how-clickhouses-alexey-milovidov-wants-to-rewire-enterprise-data-thinking/)。欢迎来到 APJ。

![孟买 DSWT](https://clickhouse.com/uploads/1_10f8d8016a.png)
![孟买 DSWT](https://clickhouse.com/uploads/2_b1824e82a2.png)

接下来两天在孟买是连轴转的客户会议，横跨非常不同的行业、不同的负载、不同的规模问题，但底层需求是一样的：真正跟得上的实时分析。

然后 4 月 16 日星期四，Alexey 和常驻澳大利亚的高级现场市场经理 Chris Rodrigues 飞往班加罗尔，参加 [Confluent Data Streaming World Tour 班加罗尔站](https://events.confluent.io/dswt2026bangalore)。又一场演讲、又一次圆桌、又一轮媒体曝光。当晚是在 [PeakXV（原 Sequoia India）高管圆桌](https://luma.com/efm38aln)度过，满屋子是印度科技生态里的创始人和操盘者。

![班加罗尔 DSWT](https://clickhouse.com/uploads/3_23c2d0a73c.png)
![PeakXV 圆桌](https://clickhouse.com/uploads/4_75e68cff30.png)

星期五又加了两场客户会议，这一周以星期六在 Awfis Residency Square 举办的[班加罗尔 ClickHouse Meetup](https://www.meetup.com/clickhouse-bangalore-user-group/events/313739871/) 收尾。如果你参加过 ClickHouse 的 meetup，就知道这类活动通常都会拖得很长。这次也不例外。

![班加罗尔 ClickHouse Meetup](https://clickhouse.com/uploads/5_b88a10eddf.png)
![班加罗尔 ClickHouse Meetup](https://clickhouse.com/uploads/6_71bec921b3.png)

## 下一站：新加坡 → 雅加达（4 月 19–20 日）

星期天早上，IndiGo 1091 飞新加坡。到星期一，Alexey 已经在全城跑客户的 brown-bag 技术座谈，然后又直接回到樟宜机场，搭新加坡航空飞雅加达。落地、入住，然后在 The Glasshouse（Ritz Carlton Pacific Place）主持[雅加达 ClickHouse Meetup](https://www.meetup.com/clickhouse-indonesia-user-group/events/314050152/)——全都在同一天里完成。

![新加坡 / 雅加达](https://clickhouse.com/uploads/7_4c0d4e51f6.png)
![新加坡 / 雅加达](https://clickhouse.com/uploads/8_5eee54a0a1.png)

雅加达的星期二安排了 [Data Streaming World Tour Jakarta](https://events.confluent.io/dswt2026jakarta)，Alexey 与 Confluent 的 Field CTO Nick 做了一场 fireside chat。之后是面向潜在客户与现有客户的[高管午餐会](https://clickhouse.com/company/events/202604-APJ-Jakarta-ExecutiveLuncheon)，最后以一趟晚间飞往首尔的航班收尾。

![新加坡 / 雅加达](https://clickhouse.com/uploads/9_e3969841d7.png)
![新加坡 / 雅加达](https://clickhouse.com/uploads/10_2c5dc11079.png)
![新加坡 / 雅加达](https://clickhouse.com/uploads/11_eea50f26f3.png)
![新加坡 / 雅加达](https://clickhouse.com/uploads/12_e6dcce693f.png)

## 前往首尔（4 月 22 日）

首尔只有一天，但很重——与韩国大型企业开了两场客户会议，话题从互联产品到工业规模的分析。

接着是一场[媒体采访](https://www.dt.co.kr/article/12059938)，然后是 DreamPlus Gangnam 的[首尔 ClickHouse Meetup](https://www.meetup.com/clickhouse-seoul-user-group/events/314064921/)——韩国社区一直增长很快，Alexey 想亲自到场支持他们。

![首尔 ClickHouse Meetup](https://clickhouse.com/uploads/13_ed70ccd4f6.png)
![首尔 ClickHouse Meetup](https://clickhouse.com/uploads/14_e6f96cb589.png)

## 最后一站：日本（4 月 23–27 日）

日本这一段由两件事锚定：与日本大型企业的客户会议，以及 4 月 27 日星期一的 ClickHouse Japan Launch Event——这是我们正式在日本市场插旗的里程碑时刻。

在客户对话之间，还有与合作伙伴的 [Langfuse Night](https://langfuse.connpass.com/event/387257/)、媒体、团队晚餐，以及发布会本身，为这十二天的奔波画上了一个恰当的句号。

![日本](https://clickhouse.com/uploads/15_7cea5505e8.png)
![日本](https://clickhouse.com/uploads/16_e9ab8dd82a.png)
![日本](https://clickhouse.com/uploads/17_994af07fd1.png)
![日本](https://clickhouse.com/uploads/18_249f1716c4.png)

## 12 天用数字来看

- **5 个国家：** 印度、新加坡、印尼、韩国、日本
- **6 座城市：** 孟买、班加罗尔、新加坡、雅加达、首尔、东京
- **6 趟航班**，横跨三周
- **3 场大型行业活动：** Confluent Data Streaming World Tour 的孟买、班加罗尔、雅加达站
- **4 场 ClickHouse meetup：** 班加罗尔、雅加达、首尔，以及 Langfuse Night
- **10 场以上企业客户会议**，覆盖广泛的行业
- **一次市场发布：** ClickHouse 正式进入日本

## 为什么这件事重要

Alexey 完全可以用一个摄像头就把这些事做完。他没有。而这正是重点。

ClickHouse 一直是在开放中构建的，由真正在使用它的人构建。亲自到场——在孟买的 Jio Convention Centre、在雅加达的台上、在班加罗尔 Awfis Residency Square 的 meetup 上、在首尔客户的办公室里——这就是那种文化如何扩展到 GitHub 贡献之外的方式。你从数据工程师那里当面收到的问题，和你在 Zoom 通话里收到的问题不是同一批。

> 💡 **译注**：为什么 ClickHouse 的现场沟通确实没法完全线上化？因为绝大多数 ClickHouse 问题不是「这个 API 怎么调」，而是**数据模型层面的取舍**——排序键选哪几列、分区粒度多粗、哪些高基数字段值得留在主键里、物化视图该不该提前聚合。这些问题离开真实 schema 和真实查询画像就只能给出泛泛的建议，而在 meetup 或客户会议室里，对方可以当场把建表语句和慢查询贴出来，答案才落得下去。这也解释了文中那句「meetup 总是拖得很长」——它长在逐条看数据上，不是长在议程上。星期六上午 10 点班加罗尔 meetup 上的对话，也不是你在销售 deck 里会有的对话。

APJ 是 ClickHouse 增长最快的区域之一，Alexey 此行见到的客户正在以一种方式推动这个引擎，让它和我们从美国、EMEA 以及其他地区客户身上看到的东西一起，持续把 ClickHouse 变得更好。而这个反馈回路要成立，前提是数据库的创造者在同一个房间里。

十二天。五个国家。一位非常疲惫但非常满意的 CTO，以及一大堆来自 APJ 各地的全新 ClickHouse 故事。

---

_特别感谢 APJ 团队：Cheryl、Chris、Sid、Zoe、Lalit、Anshul、Mit、Rahul、Narasingh、Rakesh、Swaroop、Piyush、Rana、Bryan、Si Shuo、Maruthi、Sunny、Ken、Ted、Takeshi、Kiyo、Masato、Yasuhiro、Miki、Tomoko，以及所有在幕后促成这一切的人。也感谢每一位抽时间来见我们的客户、合作伙伴和社区成员。_

*想第一时间知道 Alexey 何时再来这个区域，欢迎加入我们的 [Slack 社区](https://clickhouse.com/slack)。*

## 总结

- **这是一份行程记录，不是技术文章。** 它的价值在于展示官方对「社区优先」的具体投入强度：12 天 5 国 6 城，密度高到多数人扛不住。
- **APJ 的权重在上升。** 3 场 Confluent 联合活动 + 4 场本地 meetup + 东京市场发布会，说明这个区域已经不只是「有客户」，而是有生态。
- **面对面的信息密度是这件事的论据。** 文章没有给数据，但它主张的判断很清楚：现场提问、meetup 对话、客户办公室里的交流，是 Zoom 和销售材料替代不了的输入。
- **日本发布是本次行程最实质的成果。** 其余站是维护与扩展关系，东京的 Launch Event 才是新市场的正式开端。
- **一个容易被忽略的细节：** 文中数字口径不完全一致——「12 天」与「6 趟航班横跨三周」并存，日期跨度从 4 月 12 日到 4 月 27 日。引用时以日期区间为准更稳妥。
