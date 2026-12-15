# Shipsidekick 用 ClickHouse Managed Postgres 替换 Neon：查询快 10 倍、可靠性更好

> 原文标题：How Shipsidekick replaced Neon with ClickHouse Managed Postgres for 10x faster queries and better reliability
> 原文链接：https://clickhouse.com/blog/shipsidekick-neon-to-clickhouse-managed-postgres
> 发布日期：2026-11-05

---

## 核心要点

- Shipsidekick 把仓库、订单与运输管理合并成一套面向货主和 3PL 的平台，底层用 ClickHouse Managed Postgres 承载；迁移在**一个周末**内完成，ClickPipes 用 **4–5 小时**复制完 **500 GB** 数据（原估 1.5 天）。
- 迁移动因是 Neon 的稳定性与支持问题：连接数**一过 3,000 就必然宕机**，周一必须手动关库；一个紧急工单**38 小时**才回复，另一个等了**6 天**。
- 成本对比：Neon 月账单接近 **2,300 美元**、缓存命中率只有 **30–35%**；PlanetScale 因高可用需两个 replica，实际等于「付三个数据库的钱」，估算 **4,000–5,000 美元/月**。
- 迁移后 CPU 占用从 **100%** 降到 **5–10%**，缓存命中率从 **30–35%** 升到 **99%**，直连数据库的连接数在 1–200 之间波动。
- 实测对比（同样数据量、Neon 侧零负载）：一个月约 **50 万行**的货运数据，Neon 用了 **1 分 20 秒**，ClickHouse 约 **6 秒**；两个月的数据在 Neon 上根本跑不完，在 ClickHouse 上 **20 秒**返回。
- ClickHouse Managed Postgres 为每个 server 内置一个 PgBouncer 实例，所以 Vercel serverless 环境下的连接池问题变成「无需配置」——Shipsidekick 直接拆掉了自己的池子。

## 导读

这是一篇客户案例，回答的是「一个跑在 Vercel 上的 serverless Next.js 应用，为什么从 Neon 迁走、以及迁到 ClickHouse Managed Postgres 之后到底快了在哪」。文章把问题定位得很清楚：Vercel Fluid compute + Prisma 内部池 + Neon 侧 PgBouncer 构成三层连接池，修好任何一层就会压爆另一层，而根因是 Neon 实例本身在 CPU 和内存上已经顶到天花板。作者给出的迁移路径、遇到的 partial unique index 与 cron 事务的坑、以及迁移后的量化对比，都写得很具体。读完你能判断「连接池地狱」是配置问题还是容量问题，以及 serverless 场景下托管 PgBouncer 值不值得作为选型依据。

---

## 摘要

- Shipsidekick 使用 ClickHouse Managed Postgres 承载其面向货主与 3PL 的仓库、订单与运输管理一体化平台。
- 在长期受困于 Neon（一家 Databricks 旗下公司）的频繁宕机与支持迟滞之后，Shipsidekick 在一个周末内完成迁移，ClickPipes 在 4–5 小时内复制了 500 GB 数据。
- 迁移之后，CPU 占用从 100% 降到 5–10%，缓存命中率从 30–35% 升到 99%，查询速度约快 10 倍。

Sawyer Bateman 职业生涯的大部分时间都在思考航运与物流。2024 年秋天，Sawyer 创立了他的新公司 [Shipsidekick](https://www.shipsidekick.com/)。这家公司聚焦于「物流栈的下一层」，把仓库管理、订单管理和运输管理合并成一套面向货主与 3PL 的平台，并配一个 AI sidekick 帮助团队管理运营。Shipsidekick 是一个 Web 应用，随之而来的还有各种界面、报表和用户会话。

「我不是搞数据库的，」Sawyer 在 [2026 年 8 月温哥华的 ClickHouse meetup](https://www.linkedin.com/posts/were-heading-to-vancouver-clickhouse-share-7495289403422953473-BlXz/) 上对听众这样说。下面讲的就是这位自称「通才型创始人」的人和他的团队如何选择 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres)、如何从 Neon 迁走，以及这次迁移如何让查询快了大约 10 倍、数据库可靠性大幅提升。

视频：[https://www.youtube.com/watch?v=C32-hYFSQXk](https://www.youtube.com/watch?v=C32-hYFSQXk)

## Neon 带来的麻烦

Sawyer 十多年前用 MySQL 上的 Ruby on Rails 单体应用做过公司，这次他想试试更现代的技术栈。他把 Shipsidekick 建成一个 Next.js 应用，部署在 Vercel 上。按照当时的标准建议，他给这个 serverless 应用配了一个 serverless Postgres 供应商，最终落在 Neon。

「有那么一小段时间，Neon 还行，」他说。但情况在 Shipsidekick 打开 Vercel 新的 Fluid compute 之后变了。这套混合模型在应用侧更便宜、性能更好，却立刻和 Postgres 连接池起了冲突。

Sawyer 解释说，旧的连接池栈有三层，修好其中一层就会压坏另一层。Prisma 是 Shipsidekick 的 ORM，它内部维护着自己的连接池。Vercel 则希望你创建一个 `pg` pool，交给 Prisma，再挂到一个插件上，让连接在多个 Fluid compute 会话之间共享。而 Neon 位于一个 PgBouncer 实例之后，这个实例宣称支持 10,000 个池化连接。然而团队遭遇了连接池耗尽和超时，在流量高峰期引发了对可靠性的担忧。

「我们光是调参就遇到了一堆问题，」他补充道，「无论怎么切，最后都会撞上连接池耗尽和连接池超时……要么是 Prisma 的池被耗尽，要么是 Vercel 的 fluid 池被耗尽。而如果去掉其中一些池，Neon 那边又会因为我们撞到它 PgBouncer 的限制而报错。」

故障变得可以预测。「只要连接数超过 3,000 左右，我们就一定会挂，无一例外，」他说。实例的 CPU 永远是打满的，内存是饱和的。周一——客户把周末的订单发出去的那天——是一周里最难熬的一天。「每逢周一业务忙起来，我们就得把自己的 Neon 数据库关掉。」

Neon 的支持也没什么帮助。有一张在数据库宕机期间提交的紧急工单，直到 38 小时后才得到回复。另一张等了六天。与此同时，Neon（2025 年被 Databricks 收购）一直在发邮件建议 Shipsidekick 升级到 Databricks Lakebase。「无论是技术限制还是供应商支持，都满足不了我们的需求，」Sawyer 说，「很多紧张的局面只能靠我们自己扛。」

到 2026 年中期，Sawyer 已经把 Neon 扩到了它自动伸缩范围的上限——16 个 compute unit（约 64 GB 内存）。「我们花了很多钱，」他说，并指出即使月账单接近 2,300 美元，缓存命中率最高也只有 30–35%，而且客户在发邮件抱怨加载慢。「到那个点，我决定必须换个方案了。」

> 💡 **译注**：为什么「三层连接池」反而比一层更糟？每一层池都在做自己的借还记账，但它们互相看不到对方的状态：Prisma 认为还有余量就往里塞，而 Neon 那边的 PgBouncer 已经到顶，于是请求在某一层排队、最终超时。更关键的是，这通常不是配置问题而是容量问题——PgBouncer 只能把连接复用得更省，却不能让 Postgres 后端跑得更快。当 CPU 24/7 打满时，连接释放得慢，池里的连接回收不及时，任何参数调优都只是把瓶颈从一个池推到另一个池。真正解决它的是「换一个 CPU 有余量的实例」，外加「每台 server 自带 PgBouncer、不需要你自己搭层」——把三层压成一层。

## 为什么选择 ClickHouse Managed Postgres

他们评估了 PlanetScale，其基于 NVMe 存储的 Metal 方案很有吸引力。但 PlanetScale 的高可用配置需要两个 replica，所以「你实际上等于在付三个数据库的钱」，Sawyer 说。他估算这会是每月 4,000–5,000 美元。

然后他看到了 [ClickHouse 在 Hacker News 上的一个帖子](https://news.ycombinator.com/item?id=48872874)，讲的是 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 里[如何把 PgBouncer 的吞吐扩到 4 倍](https://clickhouse.com/blog/pgbouncer-clickhouse-managed-postgres)。「因为我们跟 PgBouncer 缠斗了那么久，我觉得这非常有意思，」Sawyer 说。

另外还有几点吸引他。首先，他说，「价格太棒了。」ClickHouse Managed Postgres 提供的实例规格也比 PlanetScale 更多，「CPU、内存、存储的配比正合适」。他选的是 16 vCPU、128 GiB 内存、3.7 TB 存储优化型实例，外加一个 standby。即使按全价算，也远低于他对 PlanetScale 的估算。

部分差异在于 ClickHouse 允许你只跑一个 standby，而不是强制两个。「他们不要求在写入提交上做写共识，而是直接把写入流式传输给 standby，」他解释道，「如果真要 failover，也许你会丢一秒的写入。用便宜三分之一、写入性能还更好的方案换这一秒，我可以接受。」

另一个吸引点是[文档](https://clickhouse.com/docs/products/managed-postgres/overview)。「ClickHouse 为 Postgres 写的文档令人难以置信，」Sawyer 说，「这完全不像一个新产品。文档里没有任何地方是错的、过时的，或者把我们带偏过。」

还有就是人。在研究产品时，Sawyer 找到一个 Reddit 帖子，[Sai Srirampur](https://www.linkedin.com/in/sai-krishna-srirampur-1741b019) 在里面公开回答问题——他所在的前公司 PeerDB 被收购后，现在负责 ClickHouse Managed Postgres。「看到 ClickHouse 团队公开和评论者对话，」Sawyer 说，「这给了我们很大信心。」

## 「迁移过程简单得要命」

Sawyer 在 7 月 16 日创建了账号。Sai 当天就亲自给他发了邮件，几个小时后他们就已经在一个共享 Slack 频道里了。这种响应速度是令人欣慰的变化。「我毫不怀疑，如果我们用 ClickHouse 出了问题，几分钟内——甚至几秒内——就会有人回应，」Sawyer 说。

他把迁移过程称为「简单得要命」。团队按照 ClickHouse 的 [Neon Postgres 源端设置指南](https://clickhouse.com/docs/integrations/clickpipes/postgres/source/neon-postgres)操作：在 Neon 上开启逻辑复制，在 ClickHouse 控制台的 Data Sources 面板里创建一个 ClickPipe，然后让它复制。当时 Shipsidekick 有大约 500 GB 数据。Sai 估计复制要花一天半，结果只用了四到五个小时。

在温哥华的 meetup 上，Sawyer 给打算走同一条路的人提示了一个坑。应用里有个 cron job 会执行多个事务，这些事务被复制时处于「进行中」而非「终态」，结果触发了 invoices 表上的一个 partial unique index。「解决办法非常简单，」Sawyer 说：删掉那个出问题的索引，让复制跑完，然后再把它建回去。

他指出，[ClickPipes](https://clickhouse.com/cloud/clickpipes) 优雅地处理了这次中断。「虽然复制里出了错，但它什么都没丢，」他说，「它就是一直等到错误被解决，然后一切继续，像什么都没发生一样。」

另一个悬而未决的问题是连接池。Shipsidekick 的流量天然是尖峰的。一波 Shopify webhook 就能把应用从零推到每秒 10,000 个请求。在 Vercel 上，这意味着要拉起大量函数实例，每个实例都有自己的连接池。Sawyer 问 ClickHouse 团队，serverless 环境下 PgBouncer 该怎么配。结果发现根本不用配。ClickHouse Managed Postgres [为每个 server 内置了一个 PgBouncer 实例](https://clickhouse.com/docs/products/managed-postgres/connection#pgbouncer)，于是 Shipsidekick 把 Vercel 的那些池子全部去掉，直连它。「长话短说，一点问题都没有，」Sawyer 说。

## 查询快 10 倍，CPU 占用减少 90–95%

迁移在周日完成，因为 Sawyer 想在周末切换。周一——曾经是一周里压力最大的一天——就这么过去了。「安静得像 crickets，」他说。

好处立刻显现。在 ClickHouse Managed Postgres 上，CPU 占用通常停在 5–10%。「在 Neon 上看着它 24/7 挣扎在 100%，再看到这个数字，感觉太好了，」Sawyer 说。到实际 Postgres 数据库的连接数在任何时刻都在 1 到 200 之间浮动。

> 「ClickHouse Managed Postgres 的 PgBouncer 在吸收 Vercel 侧的各种波动上做得非常好。我们甚至都不再费心去控制请求的尖峰特性了，完全没问题。缓存命中率是个大胜利，从 30–35% 升到 99%。」
>
> —— Sawyer Bateman，Shipsidekick 创始人兼 CEO

在缓存命中率的跃升之外，ClickHouse Managed Postgres 的 [NVMe 存储](https://clickhouse.com/blog/postgres-managed-by-clickhouse#why-postgres-managed-by-clickhouse)把数据放在快速的本地磁盘上，而不是网络附加存储，这让性能有天壤之别。「我们的查询时间直接塌下去了，」Sawyer 说。

他对仍然开通、但零负载的旧 Neon 实例做了一次并排测试。拉取一个月的货运数据（约 50 万行），在 Neon 上花了 1 分 20 秒，在 ClickHouse 上大约 6 秒。两个月的数据在 Neon 上根本跑不完，在 ClickHouse 上 20 秒就返回了。「平均来说比 Neon 快 10 倍，而最好的情况下可以说是快了无穷多倍，」他说，「因为有一半时间 Neon 根本跑不动。」

## AI agent 与只读副本

在 Neon 上，Shipsidekick 有一个又小又便宜的只读副本，所有 AI agent 和 MCP server 都指向它。ClickHouse Managed Postgres 的只读副本目前必须和主库同规格（同价格），所以 Sawyer 一开始跳过了它，而是给 agent 在主库上分配了一个只读角色。「有那么一小段时间还行，」他说——直到一位团队成员的 agent 跑了一条查询，这条查询埋在一个工具调用里、好几天没被发现，把 CPU 推到了 40–50%。「我当时的反应是：好吧，这是警钟。AI 的读取会影响主库性能。」

为了防止这种情况，他们在只读角色上加了语句超时和事务超时。更长远的解决方案则是给 agent 配一个专属只读副本。

> 💡 **译注**：为什么「AI agent 的读」会变成主库的隐患？agent 的查询模式和人的不一样：它会反复试探、拼接大范围扫描、在工具调用里反复重试，而且没有人盯着它看执行计划。这类查询一旦落在主库上，既吃 CPU 又可能长期占用一个连接，但因为它埋在自动化流程里，不会有人立刻发现。所以这里的两层防护是必要的：先用 `statement_timeout` / `transaction_timeout` 兜住失控查询，再用物理隔离的只读副本把影响范围彻底切断——超时能止损，隔离才能隔离。

## 更满意的客户，以及更多分析在路上

迁移之后，Sawyer 一直在探索还能用 ClickHouse 做什么。团队已经在用 [ClickHouse Agents](https://clickhouse.com/docs/products/cloud/features/ai-ml/agents) 做性能排查，因为这些 agent 能访问日志、Postgres 统计信息和慢查询数据。「它是个绝佳的帮手，帮我们想清楚下一步做什么、怎么改进，」他说。

他也一直在问这些 agent：哪些负载该迁到 ClickHouse 本体上，而 Shipsidekick 的应用内仪表盘是天然的第一候选。「我们应用里有仪表盘，但它们很慢，」Sawyer 说。随着公司的分析需求超出 Postgres 的能力，团队已经处在一个有利的位置来做这次迁移。「我现在对 ClickPipes 很有信心，因为它在迁移中表现得那么好，」他补充道，「等到真正开始用 ClickHouse 的时候，用谁家的就很明显了。」

对 Shipsidekick 来说，最重要的还是客户用起来的感觉。Sawyer 回想起迁到 ClickHouse Managed Postgres 几天后的一次对话，对方正是那位曾发邮件抱怨加载慢的客户。「他们说：『我不知道你做了什么，但现在应用很快。』而我说：『我知道我做了什么。我们把 Neon 换掉了。』」

从每周宕机、支持要等好几天，到一个周末完成迁移、数据库几乎察觉不到自己最忙的那一天，Shipsidekick 的境遇可谓彻底反转。

> 「我们很喜欢这个统一的平台，把 ClickHouse 和 Postgres 一起管起来。一切都快，客户满意，我们也满意。」
>
> —— Sawyer Bateman，Shipsidekick 创始人兼 CEO

---

## 今天就开始用 ClickHouse Managed Postgres

想知道 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内就能开始用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-2886-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=2886)

---

## 总结

- **先分清「配置问题」还是「容量问题」**：三层连接池互相看不见彼此状态，但真正的根因是 Neon 实例 CPU 24/7 打满、内存饱和；扩容之前，调参只是在把瓶颈搬来搬去。
- **托管 PgBouncer 直接消灭一整层复杂度**：每台 server 自带一个 PgBouncer，Vercel 侧的池子可以全部拆掉，服务端直连，尖峰流量由托管层吸收。
- **单 standby 是实打实的成本差异**：不做写共识、直接流式复制到 standby，代价是 failover 可能丢一秒写入；换来便宜约三分之一、写入更快，以及不必「付三个数据库的钱」。
- **迁移的坑多半在源库的应用逻辑上**：cron job 的中间态事务触发 partial unique index，只要「删索引 → 等复制完成 → 重建索引」即可；关键是复制管道本身要能挂起等待而不丢数据。
- **只读副本的规格约束会改变架构决策**：当只读副本必须与主库同规格时，团队容易把读流量塞回主库；而 AI agent 的查询恰恰是最不该落在主库上的那类负载。
- **缓存命中率是最被低估的指标**：从 30–35% 到 99% 的跃升，配合 NVMe 本地存储，解释了为什么「查询时间会塌下去」——大部分时间其实不是在算，而是在等 IO。

一句话概括：Shipsidekick 用一个周末把 Neon 换成 ClickHouse Managed Postgres，靠「换掉打满的实例 + 拆掉多余的连接池层 + NVMe 本地存储」拿到了 10 倍查询速度与 90–95% 的 CPU 下降。
