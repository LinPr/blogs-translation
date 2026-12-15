# LINE MANGA 如何做到不搬一行数据就实现实时分析

> 原文标题：How LINE MANGA used ClickHouse to enable real-time analysis without moving a single row
> 原文链接：https://clickhouse.com/blog/line-manga
> 发布日期：2026-07-30

---

## 核心要点

- LINE MANGA（母公司 LINE Digital Frontier 截至 2025 年 3 月底约有 **1.5 亿**月活用户）用 ClickHouse 的 **MySQL Table Engine / MySQL Database Engine** 直接在 MySQL 上建虚拟表查询，**不摄入、不复制任何数据**。
- 团队十年间把后端拆成了大量 MySQL 实例，做了水平与垂直分片，产品数据与用户数据分库存放、用户数据按 ID 区间切分，导致「把书籍元数据和用户购买数据 join 起来」这种操作都要写定制脚本。
- 跨分片聚合靠 **MergeTree 引擎**定义虚拟表，一条 SQL 就能算出全平台销售额，ClickHouse 负责分发到各 shard 并拼装结果。
- **条件下推（condition pushdown）**是关键优势：过滤在 MySQL 侧完成，只有结果集回传 ClickHouse 做聚合，因此能「水平分片、垂直分析」。
- 开发环境用 `clickhouse-local` + Docker Compose 起三个 MySQL（一个主数据、两个用户分片），在 Mac 上即可复现生产分片结构；生产查询统一走**合规审计网关**。
- ClickHouse 在这里**不替代** MySQL：MySQL 仍是 system of record，ClickHouse 只是让这份数据变得可查、可调、可分析。

## 导读

这篇文章回答的是：当数据被十年积累的 MySQL 分片牢牢锁住，既不能迁库、又不想再堆 ETL 管道时，怎么做实时分析？LINE MANGA 的答案是让 ClickHouse 只当**查询层**——数据留在原处，ClickHouse 把 SQL 下推、把结果拉回来聚合。读完你能看清这种「零拷贝联邦查询」在什么条件下成立、代价落在哪里，以及为什么它特别适合分片严重但数据敏感、不允许搬动的场景。

---

"日本人读 MANGA 读得*非常多*，"LINE Digital Frontier 的 Kazuki Matsuda 说。这话并不夸张。[LINE MANGA](https://manga.line.me/) 是他们家的数字漫画服务，时不时就能冲到 Apple Store 和 Google Play 排行榜第一名——甚至排在头部手游前面。

LINE MANGA 由 LINE Digital Frontier 运营，后者是 WEBTOON Entertainment 的子公司，也是全球最大的数字漫画平台。截至 2025 年 3 月底，公司旗下 MANGA 与小说业务的月活用户约 1.5 亿。他们用数据分析读者行为、优化推荐、实时跟踪收入。

但对 Kazuki 这样的工程师来说，LINE MANGA 的增长也带来了挑战。多年来，平台后端演变成一张蔓延的 MySQL 数据库网络——快、熟悉，但越来越难以在规模上分析。

在 [2025 年 1 月东京的 ClickHouse meetup](https://clickhouse.com/ja/videos/tokyo-meetup-line-from-stateles-servers-to-real-time-analytics) 上，Kazuki 分享了团队如何通过 ClickHouse 直接查询 MySQL 解决了这个问题，实现了不搬一行数据的实时分析。

（本次分享的演讲录像：[YouTube](https://www.youtube.com/watch?v=3vLpk0ZcMEE)）

## MySQL 越多，问题越多

LINE MANGA 不是一夜之间建成的。十多年里，平台架构为了应对庞大且仍在增长的用户量不断演进。这意味着 MySQL——大量的 MySQL。

为了让系统平稳运行，团队同时做了水平分片和垂直分片。产品数据放在一组数据库里，用户数据分散在另外许多库里，按 ID 区间切分。这套结构对应用本身运行良好，但对分析不太友好。

"用 MySQL，本该简单的事情都变难了，"Kazuki 说。像「把书籍元数据和用户购买数据 join 起来」这样简单的事，都意味着要写定制脚本、先判断这个用户落在哪个 shard 上，再逐条人工检查查询。至于跨全平台聚合总销售额，没有专门代码和漫长等待几乎做不到。

他们确实有一个内部数据分析平台，但那个平台有自己的局限。因为它依赖 ETL 管道，数据不总是新鲜的。而且有些数据集——比如财务记录或敏感用户数据——因为内部政策和审计限制，根本不允许上传。"即使出了问题、你想拉一份受影响用户名单，数据可能还没到，"Kazuki 说，"或者数据已经到了，但你不能碰。"

这一切都拖慢了团队。开发者花太多时间跟基础设施较劲，而不是拿到答案。他们跑不了快速的 ad-hoc 查询，难以定位问题，也没法建立一幅清晰的全系统用户行为图景。

与此同时，Kazuki 说，重建技术栈或者从 MySQL 迁走既冒险又昂贵。他们真正需要的是一种**就在数据所在处使用数据**的办法。"ClickHouse 就是在这里进来的，"他说。

## 把 ClickHouse 当作实时查询层

LINE MANGA 团队没有推翻架构，也没有维护一套新管道，而是走了另一条路。ClickHouse 提供了直接查询 MySQL 的能力，无需摄入或复制任何数据。"我们不在 ClickHouse 里存数据，"Kazuki 说，"我们是在现场引用 MySQL。"

他们一开始用 ClickHouse 的 [MySQL Table Engine](https://clickhouse.com/docs/engines/table-engines/integrations/mysql) 和 [MySQL Database Engine](https://clickhouse.com/docs/engines/database-engines/mysql) 创建指向现有 MySQL 实例的虚拟表。这些表可以像任何 ClickHouse 表一样被查询，但底层查询会被下推到 MySQL，结果再流回 ClickHouse 处理。这让团队能把产品数据和用户交易 join 起来——即使这些记录位于完全不同的服务器上——并且只用 SQL 就拿到实时答案。

![2_line_update.png](https://clickhouse.com/uploads/2_line_update_eadd55d64b.png)

ClickHouse 把查询过滤条件下推到 MySQL 分片，从而对产品数据和用户数据做 join。

为了统一水平分片的数据，他们用 [MergeTree 表引擎](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)在各分片上定义虚拟表。这套方案下，团队可以一条查询拿到全部用户的总销售额，由 ClickHouse 处理「查哪个分片、结果怎么拼」的逻辑。

![1_line_update.png](https://clickhouse.com/uploads/1_line_update_ad833f828f.png)

ClickHouse 借助 MergeTree 表查询分片后的 MySQL 数据，实时聚合销售额。

条件下推让这个过程更高效：数据在源头就被过滤，之后才进入 ClickHouse。"这是一个关键优势，"Kazuki 说，"数据被下发给 MySQL，只有结果回传到 ClickHouse 做聚合。这让『水平分片』和『垂直分析』可以同时成立。"

> 💡 **译注**：这里的性能命门不在 ClickHouse，而在**下推之后 MySQL 还剩多少活要干**。因为数据一行都没有搬过来，ClickHouse 能优化的只有「把哪些条件提前过滤掉、把哪些聚合分段做完」；真正扫表、扫索引的仍然是各个 MySQL 实例。所以「水平分片 + 垂直分析」成立的前提是：过滤条件足够强、能命中分片上的索引，且返回的是聚合后的小结果集。如果一条查询要回传百万行明细再在 ClickHouse 里算，网络和 MySQL 的读放大就会立刻成为瓶颈——这也解释了团队为什么强调条件下推是「关键优势」，而不只是锦上添花。

## 本地开发，真实世界的结果

在[东京 ClickHouse meetup](https://clickhouse.com/ja/videos/tokyo-meetup-line-from-stateles-servers-to-real-time-analytics) 上，Kazuki 现场演示了一个跑在他 Mac 上的 ClickHouse 实例，连接三个用 Docker Compose 起的 MySQL 服务器——一个跑主数据，两个跑用户分片。schema 完全一致，数据按用户 ID 区间切分，跟生产环境一样。借助 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local)，他演示了一条 SQL 如何把跨分片的购买历史与书籍元数据 join、按日期过滤并返回准确结果——全程没有往 ClickHouse 里复制任何东西。

这个演示也反映了团队实际的工作方式。开发时，工程师在自己机器上起同样的环境，用 IntelliJ 测查询、验证假设，然后才让东西碰到生产。它快、易调试，能给出跨分片的真实视角，而不用操心数据到底在哪。

![0_line_update.png](https://clickhouse.com/uploads/0_line_update_7846e53e84.png)

LINE MANGA 在本地用 ClickHouse 配合 IntelliJ 和 Docker 开发，生产查询则经过符合审计要求的网关。

在生产环境里，系统受控得多。"我们有一套包含合规审计网关的架构，"Kazuki 解释说。所有查询都走那个网关，以满足合规和监控要求。过去需要追踪正确分片、或写定制脚本的任务，现在用简单 SQL 就能完成。无论是排查问题还是做大范围分析，团队都能更快推进，也更容易提出更好的问题。

## 规模化的实时分析

对 LINE MANGA 来说，ClickHouse 从来不是为了替代 MySQL。团队继续把 MySQL 当作 system of record，用 ClickHouse 让这份数据更易探索、调试和实时分析。Kazuki 解释说，团队考虑过其他选项，包括 NoSQL 和分布式数据库，但他们在 MySQL 周围已经形成了很强的工程文化，也知道怎么把它用到极致。"我们关注的是它带来的好处，比如亚毫秒级查询，"他补充道。

因为 ClickHouse 不需要摄入数据就能派上用场，它的使用门槛很低。Kazuki 在东京 meetup 上鼓励其他人试一试，哪怕只在开发环境里。像 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 这样的工具让起一个本地实例、连上已有数据库或平面文件、跑真实查询变得很简单。"你可以把目标用户或 ID 列表放进一个本地文件，把它当作表来引用，做 join 并输出结果，"他说。

展望未来，LINE MANGA 团队认为他们的做法不只是解决自身问题的方案，也是其他开发者可以借鉴的模型。"我们相信这会对改善开发者体验起到参考作用，也是引入 ClickHouse 的一个不错的起点，"Kazuki 说。通过保持简单，他们打开了实时分析的大门，而没有引入不必要的复杂度。

## 总结

- **核心结论**：当数据因分片、合规或成本原因无法搬动时，把 ClickHouse 当「查询层」而非「存储层」是可行路线。LINE MANGA 用 MySQL Table Engine / Database Engine 建虚拟表，实现零摄入的实时分析。
- **它解决的具体痛点**：跨库 join、跨分片聚合、财务与敏感数据的审计限制，以及 ETL 带来的数据不新鲜。过去要写定制脚本 + 人工判断分片，现在是一条 SQL。
- **成立条件**：过滤条件要能被下推到 MySQL，返回的是小结果集；真正扫数据的仍是 MySQL，所以 MySQL 的索引与承载能力决定了这套方案的上限。
- **边界**：ClickHouse 在这里不负责持久化，也不替代 MySQL 的 system of record 角色。它换来的不是更高的写入吞吐，而是「不用建管道就能查」的低门槛。
- **容易复制的做法**：本地用 `clickhouse-local` + Docker Compose 复刻生产分片结构，开发阶段就能验证 SQL 假设；生产侧统一走审计网关，兼顾合规与可观测。
