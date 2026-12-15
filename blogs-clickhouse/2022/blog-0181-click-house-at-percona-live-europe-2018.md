# ClickHouse 在 Percona Live Europe 2018

> 原文标题：ClickHouse at Percona Live Europe 2018
> 原文链接：https://clickhouse.com/blog/click-house-at-percona-live-europe-2018
> 发布日期：2022-07-12
> 原文作者：ClickHouse Editor

---

## 核心要点

- 开源数据库管理系统的会议 [Percona Live](https://www.percona.com/live/e18/) 于 **2018 年 11 月 5–7 日**在德国法兰克福举办。
- 议程里有**三场** ClickHouse 相关演讲，其中只有一场来自 Yandex——另外两场分别来自 Altinity 与 MessageBird。
- ClickHouse 展台由 **Altinity** 赞助，官方称现场交流收获很多。
- 三场演讲的讲者与主题：Altinity 的 Alexander Zaitsev（CTO、联合创始人）讲概览 + 案例与最佳实践；Yandex 的 Alexey Milovidov 讲「不寻常且独特」的特性；MessageBird 的两位数据工程师 Aleksandar Aleksandrov 与 Felix Mattrat 讲用 ClickHouse 分析短信及其他消息的投递过程。
- 官方给出的判断依据很朴素：**亚秒级延迟的分析需求足够高**，ClickHouse 因此成为这个社区里的固定成员。

## 导读

这是 2018 年 Percona Live Europe 的活动回顾：地点法兰克福，三个演讲日，ClickHouse 占了三场。它真正说明的事情比一场会议本身更有意思——三场里两场来自外部公司（Altinity 与 MessageBird），而非 Yandex 自己。这意味着到 2018 年底，ClickHouse 已经形成了「厂商 + 服务商 + 使用方」三方各自出来讲的分工。读完你会知道这场会议的具体构成、三个演讲各自讲什么，以及为什么「讲者从哪来」比「讲了几场」更能读出生态状态。

---

开源数据库管理系统领域的会议 [Percona Live](https://www.percona.com/live/e18/) 这次于 11 月 5–7 日在德国法兰克福举办。过去几年里，ClickHouse 已经成为这个社区里的固定成员——因为对亚秒级延迟分析的需求显得相当旺盛。

议程中有三场关于 ClickHouse 的演讲，其中只有一场来自 Yandex。此外，在由 Altinity 赞助的 ClickHouse 展台上，我们与参会者进行了很多有意思的交流。

Alexander Zaitsev，Altinity 的 CTO 与联合创始人，先做 ClickHouse 概览，然后展示案例与最佳实践（[幻灯片](https://presentations.clickhouse.com/percona_europe_2018/)）：

![2018-percona-live-europe-1.jpeg](https://clickhouse.com/uploads/2018_percona_live_europe_1_0e0d5a37bb.jpeg)

快！灵活！免费！好玩！

![2018-percona-live-europe-2.jpeg](https://clickhouse.com/uploads/2018_percona_live_europe_2_c8b6430e92.jpeg)

Aleksey Milovidov，Yandex 的 ClickHouse 首席开发者，讲 ClickHouse 那些不寻常且独特的特性（[幻灯片](https://presentations.clickhouse.com/percona_europe_2018/)）：

![2018-percona-live-europe-3.jpeg](https://clickhouse.com/uploads/2018_percona_live_europe_3_ac0d7a4d1e.jpeg)

Aleksandar Aleksandrov 与 Felix Mattrat，MessageBird 的数据工程师，展示他们如何用 ClickHouse 分析短信及其他类型消息的投递过程（[幻灯片](http://presentations.clickhouse.com/percona_europe_2018/MessageBird.pdf)）：

![2018-percona-live-europe-4.jpeg](https://clickhouse.com/uploads/2018_percona_live_europe_4_5f9ff9db06.jpeg)

Alexey Milovidov 在 ClickHouse 展台做现场演示：

![2018-percona-live-europe-5.jpeg](https://clickhouse.com/uploads/2018_percona_live_europe_5_f38819f59d.jpeg)

> 💡 **译注**：为什么这篇回顾里「只有一场来自 Yandex」值得单独写一句？因为在 2018 年之前，ClickHouse 的对外演讲基本都由 Yandex 内部团队包办——毕竟它当时还不是独立公司，只是 Yandex 的一个内部项目。到 2018 年底，同一场会议出现三种角色的讲者：Yandex 讲内核（Milovidov 的「不寻常特性」），服务商 Altinity 讲落地方式（假说、案例、最佳实践），终端用户 MessageBird 讲具体业务问题（短信投递分析）。这个结构正是开源数据库成熟的标志——**引擎作者、运维服务方、真实用户**各自承担一段叙事，缺任何一环，技术都传不出去。另外注意 Altinity 那场的幻灯片链接与 Milovidov 那场相同，指向同一个会议幻灯目录；原文如此，未做拆分。

---

## 总结

- 活动基本信息：Percona Live Europe 2018，2018 年 11 月 5–7 日，德国法兰克福；议程中有三场 ClickHouse 演讲，展台由 Altinity 赞助。
- 三场演讲的分工是：Altinity（概览 + 案例与最佳实践）、Yandex（不寻常特性）、MessageBird（用 ClickHouse 分析消息投递）——厂商、服务商、用户各占一角。
- 「只有一场来自 Yandex」是本文最有信息量的一句话：它标注了 ClickHouse 从「公司内部项目」变成「有外部生态的开源项目」的时间点。
- 官方给出的采用动因只有一句「亚秒级延迟的分析需求足够高」，没有贴任何基准数字；译文同样不补充性能结论。
- 页头发布日期 2022-07-12 是博客归档时间戳，真实活动时间是 2018 年 11 月。
