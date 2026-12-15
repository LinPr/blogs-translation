# Infinitas Learning 如何用 ClickHouse Managed Postgres 为 160 万独立学习者处理数十亿事件

> 原文标题：How Infinitas Learning uses ClickHouse Managed Postgres to process billions of events for 1.6M unique learners
> 原文链接：https://clickhouse.com/blog/infinitas-learning-clickhouse-managed-postgres
> 发布日期：2026-11-16
> 原文作者：ClickHouse

---

## 核心要点

- Infinitas Learning 是欧洲最大的教育出版商之一，2025–2026 学年售出**超过 2500 万册**教材；其数字平台上学年有 **160 万**独立学习者完成了 **3.24 亿**次作业。
- 事务负载从 Neon 迁到 **ClickHouse Managed Postgres** 后，**P50 延迟从毫秒级降到两位数的微秒级**，P99 从秒级降到两位数的毫秒级。
- 迁移 **750 GB** 数据用了 **16 小时**；借助逻辑复制，切换在 **20 分钟**窗口内完成且**零停机**——Jerome 的说法是「过去要几周，现在两天」。
- 面向客户的分析跑在 **ClickHouse Cloud** 上：一张近 **20 亿行**的表，300 GB 未压缩数据压到 **27 GB**，压缩比 **11×**。
- 自托管能拿到 P50 80 ms / P99 300 ms，但运维是全责且单副本无退路；回到 Cloud 后经支持团队调优把峰值从 13 秒压到约 2 秒，再叠加 **distributed cache**，压测 P99 落到 **410 ms**（目标是 500 ms）。
- 尾延迟的根因是**缓存未命中**，而放大它的是主键选了一个来自外部系统、不可控的高基数 **UUID**——UUID 索引效果差，ClickHouse 只能逐个 part 检查。

## 导读

这是一篇客户案例，但它讲的不是「迁移成功后一切都好了」，而是一段**来回折返**的路径：先在 Azure 托管 Postgres 上不够快，换 Neon 遇到功能与版本升级问题，迁到 ClickHouse Managed Postgres 后事务性能大幅改善；分析侧则从 Snowflake 一长串工具链换成 ClickHouse Cloud，却因为尾巴延迟把 P99 顶到 13 秒，一度自托管求稳，最后靠支持团队一起做模型/查询/压缩调优、再上 distributed cache，才把 P99 稳到 410 ms。文章里最有价值的部分是那个「为什么慢」的诊断——高基数 UUID 主键 + 持续写入导致缓存不断失效 + 新副本从空缓存起步，三者叠加让 autoscaling 也不得不禁用。读者能拿到一份「事务归 Postgres、分析归 ClickHouse」的具体落地形态，以及尾延迟治理的可复用顺序。

---

用 ClickHouse Managed Postgres 为 160 万独立学习者处理数十亿事件。

[Infinitas Learning](https://www.infinitaslearning.com/) 是欧洲最大的教育出版商之一，在荷兰、比利时、葡萄牙、波兰和瑞典都设有出版公司。在 2025-2026 学年，集团卖出了**超过 2500 万册**教材。正如工程经理 Jerome van den Heuvel 所说：「如果你住在荷兰、孩子正在上中学，那你家里大概率会有几本我们荷兰出版社 Noordhoff 的书。」

除了教材，Infinitas Learning 还运营数字平台，学习者可以在上面完成作业、在线考试。上一学年，**160 万**独立学习者在这些平台上完成了 **3.24 亿**次作业。每一次作业都会产生事件，这些事件必须被记录下来、转化成每个学习者进度的最新视图，再实时返回给用户。

在我们于阿姆斯特丹举办的 [Open House 2026 路演](https://clickhouse.com/openhouse/amsterdam-2026)上，Jerome 和数据工程师 Ana Lacruz 讲述了 Infinitas Learning 的 Results & Insights 团队如何用 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres) 摄取并处理数十亿事件，以及他们为了追求快速、稳定的分析，如何从 [ClickHouse Cloud](https://clickhouse.com/cloud) 走向自托管、又走回来。

## 数据库本身成了 API

两年前，Infinitas Learning 的小学与中学教育平台各自管理作业结果和基础洞察，重要逻辑在多处重复。Jerome 说：「我们给自己定了个任务：把这些学习者结果统一、汇聚到一个可扩展的方案里，并把领域知识集中到一个团队。」

他们从 Jerome 称之为「教科书式实现」的东西开始：一套基于 Apache Kafka 的、有韧性的事件溯源系统。各平台通过 API 把数据用 Avro schema 送进多个 Kafka topic，Java 和 Apache Flink 在 topic 之间搬运数据，最终落到一个平台团队读取的 Postgres 数据库里。「从技术上说这挺酷的，」Jerome 说，「但它很复杂，还带着可观的额外开销。」

![Infinitas Learning 的初始架构](https://clickhouse.com/uploads/infinitas_oct2026_image1_b897968b7b.png)

他回忆说，Infinitas Learning 的各教育平台团队对这套系统提了三个要求：「能不能做成事务性的？能不能做成实时的？能不能更好用一点？」在他们搭建的这套最终一致的系统里，前两条尤其难。

于是团队保留了能用的部分，在能简化的地方简化。「就这样，我们成了 Postgres-for-everything 运动的骄傲成员，」Jerome 说。

在新架构里，事件通过 Postgres 中用 PL/pgSQL 定义的公共函数进入系统，各平台团队直接调用这些函数。「没有 REST API 层，只有数据库，」Jerome 说。底层的表和视图对平台不可见，这防止了可能拖垮数据库的「doom query」。每来一个事件，系统会计算该作业的新状态以及学习者的整体进度，平台据此决定下一次作业并填充进度看板。

虽然这套方案在「记录每个学习者做了什么」上堪称理想，但它难以一次消化全部数据来做洞察。「我们很快就发现 Postgres 满足不了我们对分析的要求，」Jerome 说。「这就是我们把 ClickHouse 也引入技术栈的原因。」（后面几节会详述。）

![事件进入 Postgres 函数、再进入 ClickHouse 的链路](https://clickhouse.com/uploads/infinitas_oct2026_image2_50d94e6fa3.png)

## 从 Neon 到 ClickHouse Managed Postgres

既然一切都在 Postgres 上，团队就需要一个地方把它跑起来。他们一开始用 Azure 的托管 Postgres 服务，但它无法满足对性能和可用性的要求。于是在 2025 年初，他们迁到了 Neon。「我们喜欢 Neon，」Jerome 说，「但遇到了一些功能上的问题。」

其一是大版本 Postgres 升级很麻烦。缓存大小与不可预测的计算资源耦合在一起，这意味着「本来完全可以从缓存里拿到的数据，突然需要更多 CPU 和内存资源」。团队想试的功能，比如 [pg_clickhouse 扩展](https://clickhouse.com/blog/introducing-pg_clickhouse)，也用不了。最后，他们所用的 Azure 区域在 Neon 里被下线，这让他们别无选择，只能另找方案。

大约同一时间，ClickHouse 推出了 [ClickHouse Managed Postgres](https://clickhouse.com/cloud/postgres)——一套把 Postgres 用于事务、ClickHouse 用于分析统一起来的数据栈。团队做了评估，觉得正合所需，决定迁移。

接下来事情很简单：创建环境、手工建 schema、配置 [ClickPipes](https://clickhouse.com/cloud/clickpipes)。**750 GB** 数据在 **16 小时**内全部拷完。切换是与 Infinitas Learning 的小学、中学教育平台团队一起在 **20 分钟**的窗口内完成的，且**无需停机**——这要归功于新旧服务器之间的逻辑复制。

> 「就这么简单，换个 endpoint 而已。过去要花几周的迁移，现在在 ClickHouse Managed Postgres 上两天就做完了。」
>
> —— Jerome van den Heuvel，Infinitas Learning 工程经理

最先让他们印象深刻的是服务器性能。「我们的 P50 延迟现在以两位数的微秒计，而不是毫秒；P99 以两位数的毫秒计，而不是秒，」Jerome 说。在一次高负载测试中，CPU 基本「压成了一条平线」。除了纯粹的速度，他还强调了「ClickHouse 和 Postgres 在同一个屋檐下」的好处、两者之间的集成程度，以及这项服务自带的工具链和细粒度指标。

## 用 ClickHouse Cloud 做面向客户的分析

在团队为 Postgres 该落在哪里奔波的同时，Results & Insights 团队技术栈里 ClickHouse 那一侧也在成形。

团队构建的分析是实时的、面向客户的，直接呈现给老师。「没人愿意为一个页面加载等上几秒，老师也不例外，」她说。「所以我们对响应时间的门槛很高，而这是我们最主要的驱动力——延迟。」

Infinitas Learning 在面向客户分析上的第一次试验始于三年前，Ana 说他们「亲切地给它起了个绰号叫一次性方案」。它建在迁往 Postgres 之前，本来就被当作临时方案。数据从源系统经 Airbyte 流入 Snowflake，再经 Azure Data Factory 进入 Azure SQL Server，最后进入仪表盘。由于多个工具串在一起做复制、转换和富化，它「离实时差得远」，而且整条管道是为一个狭窄用例搭的，既昂贵又难以扩展。

![早期经 Airbyte、Snowflake、Azure Data Factory 的分析链路](https://clickhouse.com/uploads/infinitas_oct2026_image3_3b31f011f9.png)

一旦 Postgres 成为学习者结果的记录系统，他们也试着用它做分析。「我们得出了很多团队都得出的同一个结论，」Ana 说。「Postgres 做事务很棒，但它撑不住我们需要的分析。」

他们开始寻找一个能和 Postgres 搭配的 OLAP 数据库，最终落在 [ClickHouse Cloud](https://clickhouse.com/cloud)。「它承诺了我们需要的性能，」Ana 说。「光是压缩率就让我们吃了一惊。」一张表有近 **20 亿行**，300 GB 未压缩数据在 ClickHouse 里压缩到只有 **27 GB**，**11×** 的缩减。她补充说：「ClickHouse 还自带一些好用、容易上手的工具」，并特别提到 [ClickPipes](https://clickhouse.com/cloud/clickpipes)（ClickHouse Cloud 原生的摄取层）、[物化视图](https://clickhouse.com/docs/concepts/features/materialized-views)（数据到达时即预计算查询结果）以及[字典](https://clickhouse.com/docs/concepts/features/dictionaries)（把参考数据放在内存里，无需 join 就能快速查找）。

然而，尽管团队自认为每一步都做对了——把 Postgres 里的所有数据反范式化成一张表、把所有上下文数据装进字典、彻底消除 join——**尾延迟**依然是个问题。一个平时 200 毫秒的查询，有时会突然跳到几秒。在 500 毫秒的 P99 SLA 面前，尖峰最高达到 **13 秒**。「大部分时候性能都很好，」Ana 说。「但『大部分时候』不够好。」

## 用 distributed cache 驯服尾延迟

他们发现罪魁祸首是**缓存未命中**，而放大它的是表的[主键](https://clickhouse.com/docs/concepts/best-practices/choosing-a-primary-key)——一个来自其他系统、团队无法控制的高基数 **UUID**。Ana 解释说，UUID 的索引效果很差，ClickHouse 没有好办法知道某个 UUID 到底住在哪，于是不得不为每个表 part 都检查一遍，再把那些数据全部加载进缓存。「这些加起来就出问题了，」她说。更糟的是，持续插入不断让缓存失效，而任何新副本都从空缓存起步，所以团队还不得不关掉 autoscaling。「它能跑，但性能不稳定，」Ana 补充道。

> 💡 **译注**：为什么 UUID 索引效果差，而「随机分布的 key」会直接放大尾延迟？ClickHouse 的主键是稀疏索引，它靠「每个 granule 的最小值」来定位数据，前提是写入顺序与主键顺序大致一致——这样查询就能用二分查找砍掉绝大部分 part。UUID 是随机生成的，插入顺序与主键顺序无关，每个 part 覆盖的 UUID 区间几乎重叠，于是「某个 UUID 可能在哪个 part」这个问题没有好答案，只能把所有 part 都检查一遍。这就是文中「不得不为每个表 part 都检查」的机制来源。它同时也是缓存失效的放大器：检查越多 part，被拉进缓存的数据越多，而真正会被复用的比例越低。

既然从缓存读取很快，团队就开始怀疑问题是否出在 ClickHouse Cloud 的[存储与计算分离](https://clickhouse.com/docs/products/cloud/reference/architecture)上。「我们能不能靠自己托管 ClickHouse 来获得需要的稳定性？」Ana 回忆当时的疑问。「答案是能。」随着转向自托管，P50 降到 **80 毫秒**，P99 降到 **300 毫秒**。

然而自托管很难管。「我们想要的东西全都拿到了——但代价不菲，」Ana 说。「现在我们也得为一切负责。我们跑的是单副本，管理起来简单，但也意味着没有任何退路。任何故障的恢复都会很慢。我们担心出事，这让我们开始避免升级。我们就这么跑了好几个月，一边继续做仪表盘，一边盯着每一个 ClickHouse 版本，看有没有能回到 Cloud 的路。」

最终他们确实回去了。「这一次我们不是孤军奋战，」Ana 说。「ClickHouse 支持团队和我们一起工作，把我们的优化带到了下一个层次。」他们一起复查了团队的数据模型、查询、压缩和表设置。他们为读取做优化并加大了 merge 力度，因为 part 越少要扫的就越少。曾经峰值 13 秒的查询，现在最差也在 **2 秒**左右。「这足够让我们搬回去，而且知道手里还留着一张王牌，」她说。

那张王牌就是 [distributed cache](https://clickhouse.com/blog/building-a-distributed-cache-for-s3)——一个让热数据在所有副本间都可用的共享缓存层。就在团队为新学年上线之前，ClickHouse 把 Infinitas Learning 纳入了 private preview。「我们没有靠强推 merge 来加速读取，而是把每一个预热缓存的设置都打开了，」Ana 解释说。「现在我们依赖 distributed cache 来取数据，几乎不用再读磁盘了。」

> 💡 **译注**：distributed cache 为什么能救「新副本从空缓存起步」这类问题？关键在于它是**共享**的，而不是每副本各一份。传统本地缓存有两个结构性问题：一是副本扩缩容时缓存命中率会瞬间归零，二是同一条热数据要在 N 个副本上各缓存一份。共享层把这两件事同时解决——新副本一上线就能命中别人已经预热好的数据，所以 autoscaling 可以重新打开；同一份热数据也只存一遍。代价是多了一跳网络往返，因此它只在「本地缓存持续失效」的场景下划算。

在负载测试中，P99 落在 **410 毫秒**，低于团队 500 毫秒的目标，也接近他们自托管时达到的水平。

> 「从开源版本回到 ClickHouse Cloud，我们对现在的性能非常满意。我们也不用管升级，而全托管服务带来的所有能力，比如 autoscaling，都让日子轻松多了。」
>
> —— Ana Lacruz，Infinitas Learning 数据工程师

![Cloud v1、自托管、优化后的 Cloud、带 distributed cache 的 Cloud 四种形态下的延迟对比](https://clickhouse.com/uploads/infinitas_oct2026_image4_373154c769.png)

*Cloud v1、自托管、优化后的 Cloud、以及带 distributed cache 的 Cloud 四种形态下的 P50 与 P99 延迟。*

## ClickHouse 与 Postgres，搭档更好

今天，Infinitas Learning 的小学与中学教育平台在处理学习者结果时要和两个数据库打交道：Postgres 管事务，ClickHouse 管分析。「也就是两个连接、两个数据模型、两套要保持同步的系统，」Ana 说。

「我们的愿景是把它们合并成一个，」她继续说，并解释说计划是用 [pg_clickhouse](https://clickhouse.com/blog/introducing-pg_clickhouse) 这个 Postgres 扩展作为两者之间的底层连接，把查询执行下推到 ClickHouse，让事务和分析都活在单一服务后面。「客户端记录一次测试的地方，和它读回一个班级一整年进度的地方，是同一个地方，」Ana 说。「一个连接、一个事实来源，事务与分析，都由 ClickHouse Cloud 驱动。」

这种组合已经改变了团队的交付速度。「在 Infinitas Learning，我们想大胆行事、快速前进，同时不把东西弄坏，」Ana 说。「ClickHouse 生态正好帮我们做到这一点。我们现在可以在几小时内把一个仪表盘或组件从概念验证推进到带真实数据、可上生产的程度。」她把这一点归功于 ClickHouse 的支持团队——「这是我在 IT 行业工作这么多年里遇到的最好的支持与投入程度」。

「这一切之所以重要，不是因为技术，」她补充道。「而是因为我们的团队现在可以把时间花在可执行的洞察上，从而帮助 160 万学习者充分发挥潜力，也支持老师在过程中引导他们。我们构建的每一样东西，都回到 Infinitas Learning 的初衷：赋能教师与学习者成长。」

---

## 今天就开始用 ClickHouse Managed Postgres

想看看 ClickHouse Managed Postgres 在你的数据上表现如何？几分钟内就能开始使用 ClickHouse Cloud，并获得 **300 美元**免费额度。

[注册](https://console.clickhouse.cloud/signUp?intent=pg&loc=blog-cta-3034-get-started-with-clickhouse-managed-postgres-today-sign-up&utm_blogctaid=3034)

## 总结

1. **拆分的依据是访问模式，不是技术偏好**。事务要求点查、更新、强一致，Postgres 在家；分析要求大范围扫描少数几列，ClickHouse 在家。把「记录发生了什么」和「理解这些记录意味着什么」分成两条路径，是这套架构成立的根本。
2. **迁移的难点往往不是数据量，而是切换窗口**。750 GB 数据拷贝本身用了 16 小时，但真正让业务无感的是逻辑复制带来的 20 分钟零停机切换——把「拷贝」和「切换」解耦，是停机时间能压到分钟级的原因。
3. **尾延迟和平均延迟是两类问题**。P50 已经很快的查询，仍可能因为缓存未命中在 P99 上炸开。这里的具体链条是：高基数 UUID 主键 → 索引无法有效定位 → 每个 part 都要检查 → 大量数据涌入缓存 → 持续插入又让缓存失效 → 新副本从空缓存起步 → 只能关掉 autoscaling。
4. **自托管能拿到确定性，但会把运维风险一并接过来**。P50 80 ms / P99 300 ms 是真实的收益，代价是单副本无退路、怕出事所以不敢升级——「不敢升级」本身就是一种技术债，只是不体现在延迟指标上。
5. **调优的顺序值得借鉴**：先改数据模型与查询，再改压缩与表设置，再为读取优化并加大 merge（part 越少扫得越少），最后才上 distributed cache 并把预热类设置全开。缓存是放大器，不是修复器——如果前面的问题没解决，缓存只会加速已知的慢路径。
6. **适用边界**：distributed cache 这类共享缓存层对「热数据小而重复、读取量大」的面向客户分析收益最大；如果工作集本身就大于缓存、或者访问极其离散，它的效果会明显打折，此时主键与 part 布局才是主战场。

一句话概括：Infinitas Learning 的这条路径说明，把事务和分析拆给 Postgres 与 ClickHouse 只是起点；真正决定体验的是尾延迟治理的顺序——先修数据模型与索引，再用缓存放大收益。
