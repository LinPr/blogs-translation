# ClickHouse 2026 年 4 月通讯

> 原文标题：April 2026 newsletter
> 原文链接：https://clickhouse.com/blog/202604-newsletter
> 发布日期：2026-04-16
> 原文作者：Mark Needham

---

## 核心要点

- **clickhousectl** 进入 beta：一个同时管理本地安装与 Cloud 部署的 CLI，从设计起就把 AI agent 与人类开发者并列为一等用户，用只读 OAuth 与受限 API key 给自动化设边界。
- **26.3** 实验性引入 materialized CTE 与 WebAssembly UDF，把异步插入设为默认，让 ANTI / SEMI / FULL JOIN 也支持重排，并改进了 `Map` 类型的内部存储。
- **Goldsky** 用 Apache Arrow 直读替掉 Kafka/Avro 管道，历史区块链数据回填提速 **12 倍**，吞吐从约 **50K 行/秒** 升到约 **600K 行/秒**。
- **Alexey Milovidov** 的判断：agentic coding 已经跨过「真能用」的门槛，但当前 agent 的最佳定位是工程师指挥下的结对程序员，而不是自主替代品。
- **ClickHouse + Clickdetect** 可以搭出轻量 SIEM：Wazuh 只做采集与解码，检测规则以 SQL 跑在 ClickHouse 上，从单机一路扩到分布式集群。
- 全文检索索引为对象存储重新设计：front-coding 压缩、稀疏查找索引、自适应 posting list，让大量查询不必触碰原始文本列。

## 导读

这是 ClickHouse 2026 年 4 月的月度通讯，把过去一个月里版本、工具与生态的动静收在一处。最值得先看的是两条「形态变化」：clickhousectl 把 CLI 的设计目标从「人来敲命令」改成「agent 和人共用」，26.3 则把 materialized CTE 与 WASM UDF 摆上实验台。案例侧，Goldsky 用 Arrow 直读换来 12 倍回填提速，也再次验证了「消除反序列化」这件事的收益量级。读完你大致能判断哪些条目值得回原站深读，以及它们共同指向的方向：把复杂度推到存储格式与执行引擎内部，而不是留在管道中间层。

---

大家好，欢迎阅读 2026 年 4 月的 ClickHouse 通讯！

本月的内容包括：面向本地与云端 ClickHouse 的全新 CLI、ClickHouse 内部的 agentic coding 实践、最新版本中的 materialized CTE、如何搭建一个 SIEM，以及更多内容！

## 本月精选社区成员：Nazarii Piontko {#featured-community-member}

本月的精选社区成员是 Nazarii Piontko，Future Processing 的解决方案架构师。

![](https://clickhouse.com/uploads/newsletter_apr2026_image2_c4a00ae7d0.png)

他负责技术售前与架构设计，把复杂需求翻译成可落地的方案，客户分布在交易、出行与物流行业。他通过向分布式数据系统提交开源贡献保持动手能力，指导工程师成长，也在大学里授课。

Nazarii 为 ClickHouse 26.3 LTS 贡献了两个特性：一个是 [`naturalSortKey`](https://github.com/ClickHouse/ClickHouse/pull/90322) 函数，让含数字的字符串能按直觉排序（`file10` 排在 `file9` 之后，而不是 `file1` 之后）；另一个是 [ALP 压缩编解码器](https://github.com/ClickHouse/ClickHouse/pull/91362)，为浮点数据带来高效的无损压缩。

➡️ [在 LinkedIn 上联系 Nazarii](https://www.linkedin.com/in/piontko/)

## Open House 2026 {#open-house}

距离第二届 [Open House](https://clickhouse.com/openhouse/san-francisco) 只剩一个多月。这是一场为期三天、免费的 ClickHouse 用户大会，5 月 26–28 日在旧金山举办。

5 月 26 日先以动手工作坊开场，主题覆盖实时分析、可观测性、数据库管理与数据仓库；随后两天是主题演讲、技术分享与社交活动。

演讲者包括 ClickHouse CEO Aaron Katz 与 CTO Alexey Milovidov，以及 Bret Taylor（Sierra）、Guillermo Rauch（Vercel）等业界嘉宾。门票免费！

➡️ [立即注册](https://clickhouse.com/openhouse/san-francisco)

## 26.3 版本 {#26-3-release}

![](https://clickhouse.com/uploads/newsletter_apr2026_image1_ce952c56f3.png)

26.3 实验性引入了 materialized Common Table Expression（CTE）与 WebAssembly 用户自定义函数（UDF）。

这个版本还把异步插入设为默认，为 ANTI、SEMI 与 FULL JOIN 启用了 JOIN 重排，并改进了 ClickHouse `Map` 数据类型的内部存储。

➡️ [阅读版本发布帖](https://clickhouse.com/blog/clickhouse-release-26-03)

> 💡 **译注**：把异步插入设为默认，意义不在「更快」，而在「默认更难被写坏」。同步插入意味着每条 `INSERT` 都在服务端立刻落成一个 part，客户端如果按行或按小批次写入，part 数量就会迅速膨胀，后台 merge 追不上，最终触发 `Too many parts` 报错。异步插入在服务端加了一层缓冲，把大量小写入攒成更大的块再落盘，等于把「批量写」这件事从客户端的自觉变成了服务端的兜底。代价是写入不再是「提交即可见」，排查问题时要把 `async_insert` 的等待与超时参数一并看进去。

## 推出 clickhousectl：面向本地与云端 ClickHouse 的 CLI（beta） {#introducing-clickhousectl}

![april_2026_clickhouse-ctl.png](https://clickhouse.com/uploads/april_2026_clickhouse_ctl_e3d28f3583.png)

Alasdair Brown 发布了 clickhousectl，一个同时管理本地 ClickHouse 安装与云端部署的 CLI，在设计时就把 AI agent 与人类开发者并列为一等用户。

它面向 agentic 开发而设计：既处理本地版本管理、项目脚手架与服务器生命周期，也支持云基础设施相关命令，并用只读 OAuth 与带权限限制的 API key 这类认证防护来划定自动化的操作边界。

➡️ [阅读博客文章](https://clickhouse.com/blog/introducing-clickhousectl-official-cli-for-clickhouse-local-and-cloud)

## Goldsky 如何把历史区块链数据回填提速 12 倍 {#how-goldsky-made-historical-blockchain-data-backfills-12x-faster}

![](https://clickhouse.com/uploads/newsletter_apr2026_image6_7949daf91e.png)

Goldsky 把原来的 Kafka/Avro 管道替换成以 Apache Arrow 格式直读 ClickHouse，从而把历史区块链数据的回填速度提升了 12 倍。

用最接近物理存储的格式读取数据、彻底消除反序列化开销，被证明极其有效：吞吐从约 50K 行/秒 提升到约 600K 行/秒。

➡️ [阅读博客文章](https://goldsky.com/blog/making-historical-blockchain-backfills-faster)

> 💡 **译注**：这里省掉的成本不是「解析字符串太慢」这么简单。Avro 管道的一端是 ClickHouse 的列式存储，另一端是下游进程的行式对象，中间必须逐字段解码、按行重排、再序列化成另一种二进制布局——每一步都在做「格式转换」而不是「搬运数据」。Arrow 的内存布局与列式存储同构，读出来的 block 可以直接交给下游计算，CPU 从解码转到真正的处理上，这正是从 50K 到 600K 这个量级差距的来源。

## ClickHouse 内部的 agentic coding {#agentic-coding-at-clickhouse}

![](https://clickhouse.com/uploads/newsletter_apr2026_image7_ffb09aaaf1.png)

我们的 CTO Alexey Milovidov 认为，随着 Claude Opus 4.5 等模型最近的进步，agentic coding 已经跨过了对专业软件开发「真正有用」的门槛。

他梳理了我们如何在各类任务上用 AI agent 拿到生产力提升——修复 flaky 测试、排查 bug、代码评审、安全研究等等。

关键结论是：就目前而言，agent 最好用作工程师指挥下的结对程序员，而不是自主的替代品。

➡️ [阅读博客文章](https://clickhouse.com/blog/agentic-coding)

## 用 ClickHouse 与 Clickdetect 搭建 SIEM {#building-a-siem-with-clickhouse-and-clickdetect}

![](https://clickhouse.com/uploads/newsletter_apr2026_image3_f7c3e467cd.png)

Vinicius Morais 完整走了一遍如何用 ClickHouse 与 Clickdetect 搭建 SIEM 架构。Clickdetect 是一个开源检测引擎，用基于 SQL 的安全规则跑在你的日志数据上。

他只把 Wazuh（一个开源安全平台）当作日志采集器与解码器使用，把解析后的告警转发到一张 ClickHouse 表，这张表配了压缩编解码器、TTL、bloom filter 索引，并支持 S3 存储。

接下来 Clickdetect 负责调度检测任务，并把告警投递到 webhook——于是你得到一个轻量、低成本的 SIEM，可以从单节点一直扩到分布式 ClickHouse 集群。

➡️ [阅读博客文章](https://medium.com/@souzo/building-a-powerful-siem-with-clickhouse-and-clickdetect-ae68a4495a76)

## 为对象存储构建高性能全文检索 {#building-high-performance-full-text-search-for-object-storage}

![](https://clickhouse.com/uploads/newsletter_apr2026_image8_39f30f112c.png)

上个月我们宣布全文检索正式可用（GA）。现在我们又发布了一篇由工程团队撰写的文章，解释他们如何重新设计 FTS 索引，让它在对象存储上高效工作——在对象存储上，随机读的代价很高。

新索引使用了 front-coding 压缩、稀疏查找索引与自适应 posting list，使得很多查询仅靠索引就能回答，完全不必触碰底层的文本列。

➡️ [阅读博客文章](https://hookdeck.com/blog/how-we-made-payload-search-60x-faster-in-clickhouse)

> 💡 **译注**：对象存储的定价模型决定了「读得少」比「读得快」更重要：每次 GET 都有固定开销，而随机读小块数据的有效带宽极低。传统倒排索引假定「顺着 posting list 随机跳到某个 doc id 的文本位置」是廉价的，到了对象存储上这个假设直接失效——一次查询可能变成成千上万次远程 GET。front-coding 把有序词条压成前缀共享的形式，让索引本身小到可以整块读进内存；稀疏查找则把「定位到某个词」的随机跳转收敛成少量块级读。所谓「只靠索引回答查询」，本质是把 IO 次数从「与命中文档数成正比」压到「与索引块数成正比」。

## 快讯 {#quick-reads}

* Marcin Kulakowski 解释了[为什么 ClickHouse 正在变成数据控制平面](https://mkulakowski2-73849.medium.com/the-rise-of-real-time-data-why-clickhouse-is-becoming-the-control-plane-77b59bf85399)。
* Divyanshu 分享了他[在 10 天里学到的可观测性（以及 ClickHouse）知识](https://medium.com/@shekdivyanshu/what-i-learned-about-observability-in-10-days-a370c143d2ee)。
* Alexandra Petra Berger [做了一次类比](https://medium.com/towards-data-engineering/poyekhali-what-1961-soviet-space-tech-teaches-us-about-modern-data-engineering-1549445a054f)：把 Sergei Korolev 的航天工程原则——精确、冗余、军工级质量检查——与现代数据工程实践对应起来，并用 ClickHouse 的 Gorilla、DoubleDelta 等压缩编解码器说明，同样的严谨如何适用于构建可靠的数据系统。

## 近期活动 {#upcoming-events}

### 全球线上活动

* [Combining Postgres & ClickHouse to Build a Unified Data Stack](https://clickhouse.com/company/events/202604-APJ-Webinar-Unified-Data-Stack-ClickHouse-Postgres) - 4 月 22 日
* [CDC ClickPipes Webinar](https://clickhouse.com/company/events/202604-EMEA-Webinar-CDC-ClickPipes) - 4 月 23 日
* [Analisando bilhões de registros em tempo real](https://clickhouse.com/company/events/202604-LATAM-Real-Time-Analytics) - 4 月 16 日
* [Analizando miles de millones de registros en tiempo real](https://clickhouse.com/company/events/202605-LATAM-Real-Time-Analytics-ES) - 5 月 14 日

### 线上培训

* [ClickHouse Fundamentals](https://clickhouse.com/company/events/202605-AMER-ClickHouse-Fundamentals) - 5 月 5 日
* [Data Warehousing with ClickHouse: Level 1](https://clickhouse.com/company/events/202605-AMER-EMEA-data-warehousing-Level1) - 5 月 13 日
* [Data Warehousing with ClickHouse: Level 2](https://clickhouse.com/company/events/202605-AMER-EMEA-data-warehousing-Level2) - 5 月 14 日
* [Observability with ClickStack: Level 1](https://clickhouse.com/company/events/202605-AMER-EMEA-Observability-with-ClickStack-Level1) - 5 月 19 日
* [Data Warehousing with ClickHouse: Level 3](https://clickhouse.com/company/events/202605-AMER-EMEA-data-warehousing-Level3) - 5 月 20 日
* [ClickHouse Fundamentals](https://clickhouse.com/company/events/202605-EMEA-ClickHouse-Fundamentals) - 5 月 21 日

### AMER 地区活动

* [Meetup in Sunnyvale](https://clickhouse.com/company/events/202504164) - Sunnyvale - 4 月 16 日
* [Google Cloud Next 2026](https://clickhouse.com/company/events/google-cloud-next-2026) - Las Vegas - 4 月 22 日
* [House Party, Google Cloud Next](https://clickhouse.com/company/events/2026-houseparty-google-next) - Las Vegas - 4 月 22 日
* [Sao Paulo 2-day In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202605-LATAM-SaoPaulo-Real-time-Analytics-w-ClickHouse) - Sao Paulo - 5 月 12 日
* [Open House](https://clickhouse.com/company/events/202605-global-open-house) - San Francisco - 5 月 26 日

### EMEA 地区活动

* [Paris In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202604-EMEA-Paris-Real-time-Analytics-w-ClickHouse) - Paris - 4 月 15 日
* [GrafanaCON](https://grafana.com/events/grafanacon/) - Barcelona - 4 月 20–22 日
* [Barcelona In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202604-EMEA-Barcelona-Real-time-Analytics-w-ClickHouse) - Barcelona - 4 月 20 日
* [AWS Summit London](https://aws.amazon.com/events/summits/london/) - London - 4 月 22 日 - 展位 G18
* [Rise of AI Berlin](https://riseof.ai/conference-2026/) - Berlin - 5 月 5–6 日
* [AWS Summit Tel Aviv](https://aws.amazon.com/events/summits/tel-aviv/) - Tel Aviv - 5 月 6 日
* [Data Innovation Summit](https://datainnovationsummit.com/) - Stockholm - 5 月 6–8 日
* [Gartner Data & Analytics](http://gartner.com/en/data-analytics) - London - 5 月 11–13 日
* [Revolution Banking](https://www.revolutionbanking.es/) - Madrid - 5 月 12 日
* [London 2-day In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202605-EMEA-London-Real-time-Analytics-w-ClickHouse) - London - 5 月 19 日
* [ClickHouse Meetup London](https://www.meetup.com/clickhouse-london-user-group/events/313759007/) - London - 5 月 19 日
* [Platforma 2026](https://www.platfor-ma.com/) - Tel Aviv - 5 月 20 日
* [AWS Summit Hamburg](https://aws.amazon.com/events/summits/hamburg/) - Hamburg - 5 月 20 日
* [Google Summit Madrid](https://cloudonair.withgoogle.com/events/cloud-ai-live-madrid-2026) - Madrid - 5 月 28 日

### APAC 地区活动

* [Data Streaming World Tour - Mumbai](https://clickhouse.com/company/events/202604-APJ-3P-Mumbai-ConfluentStreamingTour) - 4 月 13 日
* [Taiwan In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202604-APJ-Taiwan-Real-time-Analytics-with-ClickHouse) - Taiwan - 4 月 16 日
* [Taipei Open Source Meetup](https://clickhouse.com/company/events/taipei-open-source-meetup) - Taipei - 4 月 16 日
* [Data Streaming World Tour - Bangalore](https://clickhouse.com/company/events/202604-APJ-3P-Bangalore-ConfluentStreamingTour) - 4 月 16 日
* [PagerDuty on Tour Tokyo](https://clickhouse.com/company/events/202604-APJ-3P-Tokyo-PagerDutyTour) - Tokyo - 4 月 16 日
* [Bangalore Meetup with Alexey Milovidov](https://www.meetup.com/clickhouse-bangalore-user-group/events/313739871/) - 4 月 18 日
* [Data Streaming World Tour - Jakarta](https://clickhouse.com/company/events/202604-APJ-3P-Jakarta-ConfluentStreamingTour) - 4 月 21 日
* [Ho Chi Minh In-Person Training: Real-time Analytics with ClickHouse](https://clickhouse.com/company/events/202604-APJ-HoChiMinh-Real-time-Analytics-with-ClickHouse) - Ho Chi Minh - 4 月 22 日
* [AWS Summit Bengaluru](https://aws.amazon.com/events/summits/bengaluru/) - 4 月 22–23 日
* [Microsoft AI Tour - Sydney](https://clickhouse.com/company/events/202604-APJ-3P-Sydney-MicrosoftAITour) - 4 月 23 日
* [AWS Summit Singapore](https://clickhouse.com/company/events/202605-APJ-3P-Singapore-AWSSummit) - Singapore - 5 月 6 日
* [AWS Summit Sydney](https://clickhouse.com/company/events/202605-APJ-AWSSummit-Sydney) - Sydney - 5 月 13 日
* [Data Engineering Summit](https://clickhouse.com/company/events/202605-APJ-3P-Bangalore-DataEngineeringSummit) - Bangalore - 5 月 14 日
* [AWS Summit Seoul](https://clickhouse.com/company/events/202605-APJ-3P-Seoul-AWSSummit) - Seoul - 5 月 20 日
* [Findy VPoE Summit](https://clickhouse.com/company/events/202605-APJ-3P-Tokyo-FindyVPoESummit) - Tokyo - 5 月 22 日

---

## 总结

- **这一期的两个版本级变化都指向「让默认行为更难出错」**：异步插入把批量写从客户端自觉变成服务端兜底，materialized CTE 则让「一次定义一个可复用的中间结果」不必再靠嵌套子查询和物化视图拼装。
- **clickhousectl 的看点不是命令多少，而是「agent 是一等用户」这个设计前提**：只读 OAuth 与受限 API key 本质是在给自动化划权限边界，这比事后加审计更早一步。
- **Goldsky 的 12 倍是格式对齐的胜利，不是调参的胜利**：Arrow 与列式存储同构，省掉的是整条反序列化链路，这类收益无法靠换硬件或加索引复现。
- **WASM UDF 与 ALP 编解码器是两条方向相反的扩展**：前者把「新算子」的引入成本降到写一个模块，后者把「新数据形态」的存储成本压下去，两者的共同点是都不需要改内核结构。
- **agentic coding 那条最容易被读成软文，实际结论相当克制**：可用，但只在工程师指挥下可用；把 agent 当作可自主交付的黑盒，是这一阶段最典型的误用。
- 通讯本身是索引而非正文：FTS 索引如何适配对象存储、异步插入的具体参数语义、Clickdetect 的规则调度方式，都值得顺链接回原文读细节。
