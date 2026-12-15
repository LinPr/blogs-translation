# ClickHouse 与机器学习数据层

> 原文标题：ClickHouse and the Machine Learning Data Layer
> 原文链接：https://clickhouse.com/blog/clickHouse-and-the-machine-learning-data-layer
> 发布日期：2024-02-14
> 原文作者：Kelly Toole

---

## 核心要点

- 文章的核心主张：机器学习数据层的多数环节——探查、特征生成、离线/在线特征存储、推理、向量检索、可观测性——都可以收敛到 ClickHouse 一个实时数仓里，而不是串起一串专用工具。
- 反面论据是「工具蔓延」的两个代价：**学习/维护/切换成本**，以及**数据重复与搬运成本**。
- 对向量数据库的判断很明确：多数现代通用数据库（含 ClickHouse）已内置向量支持，ClickHouse 还能做**非近似**的向量比较，不牺牲速度就拿到精确结果。
- 特征存储的离线与在线两套系统常见做法是「两个库 + 同步」，ClickHouse 用**同一个系统**同时承载离线训练与在线推理特征，省掉跨库复制。
- 具体能力对应关系：特征转换用 Materialized Views、推理用 UDF、本地分析用 ClickHouse Local 与 chDB、可观测性用 ClickHouse 本身（官方称比替代方案**便宜 10–100 倍**）。
- 文章引用 4 个客户证言（Admixer、QuickCheck、DeepL、DENIC、Cloudflare）说明这些环节在生产中的实际形态。

## 导读

这篇是 ClickHouse 官方对「机器学习数据层该怎么搭」的架构观点文。它先承认专用工具（向量数据库、特征存储、ETL 编排）在单一环节上的易用性优势，再把它们的隐性成本摊开：多一套系统就多一份学习、维护、同步与数据搬运。接着按机器学习工作流的六个阶段逐一说明 ClickHouse 能顶替哪一环、靠什么机制顶替（物化视图、UDF、本地引擎、原生向量距离函数）。读完你能拿到一份「什么情况下单个实时数仓够了、什么情况下仍该引入专用工具」的判断框架，而不只是一份产品宣传。

---

## 引言

你大概听过那个说法：机器学习从业者 **80% 的时间**花在[处理或清洗数据](https://blog.ldodds.com/2020/01/31/do-data-scientists-spend-80-of-their-time-cleaning-data-turns-out-no/)上。不管这个说法是否成立，可以确定的是：数据自始至终都是机器学习问题的核心。无论你是在构建 RAG 流水线、做微调、训练自己的模型，还是评估模型表现，每个问题的根都在数据上。

但管理数据可能很棘手——作为一个副产品，这个领域涌现出大量工具，它们各自解决机器学习数据问题的一个切片，以此提升生产力。这类工具常常表现为在更通用的方案外面套一层抽象，配上一套有主张的接口，表面上让它更容易用于眼前的特定子问题。实际上，这是用通用方案的灵活性换取了特定任务的易用性与简单性。

话虽如此，这种做法有几个弊端。一连串专用工具、产品与服务——相对于「一个通用方案 + 配套应用代码」——带来的是架构复杂度上升与数据成本上升的风险。你很容易不知不觉地拥有一长串工具和服务，每个只用于一个步骤。

![mad2023 (1).jpg](https://clickhouse.com/uploads/mad2023_1_7e0a3170ce.jpg)
_[不断扩张的机器学习版图](https://mattturck.com/landscape/mad2023.pdf)_

这些风险有两个常见维度：

1. 学习、维护与切换成本

    机器学习架构可能被各种工具与组件塞得过于臃肿，以至于形成一个碎片化、难以学习和管理的环境，失败点更多，费用也在悄悄攀升。


2. 数据重复与传输成本

    在一条机器学习流水线里使用多个彼此独立却又功能重叠的数据系统，可能引入不必要的、而且往往昂贵的开销——把数据从一个系统搬到另一个系统。

关于这种取舍，向量数据库是一个很好的例证。向量数据库是为「存储并搜索向量」这一高度特定的机器学习任务而设计的。在某些架构里这可能是正确选择，但在另一些架构里，向量数据库可能只是技术栈里一次不必要的新增——因为它又是一个需要集成、需要管理、需要来回搬运数据的系统。多数现代通用数据库都开箱即支持向量（或通过插件支持），并且具备更广泛、更具横切性的能力。换句话说，在那些架构里，可能根本不需要为一个专门处理向量的场景新增一个数据库。关键只在于：那些向量专用的便利特性（例如内置的 embedding 模型）是否属于关键任务、是否值这个代价。

于是问题变成：什么时候用单个数据库或数据仓库更好，什么时候该用若干这类专用工具？下面这篇文章会说明 ClickHouse——一个实时数据仓库——为什么适合作为支撑机器学习数据层的中心数据存储，从而有潜力简化整体基础设施、提升长期的开发者效率。

> 💡 **译注**：文章标题里的「data layer」不是指某一层软件，而是指「机器学习工作流中所有与数据打交道的环节」这一横切关注点。之所以要把它当成一个整体来谈，是因为成本恰恰产生在环节之间的接缝上——每多一个系统，就多一份凭据、多一次 schema 漂移、多一条需要监控的搬运任务。这也是后文反复用「single system」而不是「faster queries」来论证的原因。

## 机器学习数据层

![Machine learning data layer](https://clickhouse.com/uploads/304872904_1e2ab8d1_7001_4156_8c21_0cd06b055e79_95aaddef0d.png)

{{< figure src="/images/posts/clickhouse/blog-0197-clickHouse-and-the-machine-learning-data-layer/01-flow.svg" caption="机器学习数据层的各环节——探查与准备、离线/在线特征存储、推理、向量检索、可观测性——都可以落在同一个实时数仓上，省掉环节之间的数据搬运。" >}}

## 数据探查与准备

### 数据探查

在定义了机器学习问题、目标和成功标准之后——常见的下一步是探查将用于模型训练和评估的相关数据。

在这一步，人们分析数据以理解其特征、分布与相互关系。这个评估与理解的过程是迭代的，往往会表现为针对数据集执行一连串 ad-hoc 查询，其中查询的响应速度至关重要（此外还有成本效率与准确性等因素）。随着公司存储越来越多用于机器学习的数据，这个问题——检查你手上已有的数据——变得越来越难。

这是因为在传统数据系统上，分析与评估查询在规模变大后往往变得繁琐甚至无法承受。一些大厂[大幅提高了成本](https://clickhouse.com/comparison/snowflake)来压低查询时间，还有的[通过按查询次数或扫描字节数收费来抑制 ad-hoc 评估](https://clickhouse.com/comparison/bigquery)。工程师们可能只能退而求其次，把数据的一个子集拉到本地机器上。

而 ClickHouse 是一个实时数据仓库，用户可以享受业界领先的分析计算查询速度。此外，ClickHouse 从一开始就提供高性能，不会把关键的查询加速特性锁在更高的价格档位后面。ClickHouse 还能直接查询对象存储或数据湖中的数据，支持 Iceberg、Delta Lake、Hudi 等常见格式。这意味着无论你的数据在哪里，ClickHouse 都能作为机器学习工作负载的统一访问与计算层。

ClickHouse 还拥有大量预置的统计与聚合函数，可扩展到 PB 级数据之上，让你能轻松编写和维护简单的 SQL 来完成复杂计算。凭借对最细粒度精度数据类型与编解码器的支持，你不必担心降低数据的粒度。

> _"ClickHouse 作为我们 ML 模型的大数据存储非常完美" —— [Admixer](https://clickhouse.com/blog/admixer-aggregates-over-1-billion-unique-users-a-day-using-clickhouse)_

### 数据准备与特征提取

接下来数据会被准备——清洗、转换，并用于提取模型训练和评估所依据的特征。这个组件有时被称为特征生成或特征提取流水线，它也是机器学习数据层里可能引入新工具的另一个切片。像 [Neptune](https://neptune.ai/blog/build-etl-data-pipeline-in-ml) 和 [Hopsworks](https://www.hopsworks.ai/dictionary/feature-pipeline) 这样的 MLOps 厂商，就是用来编排这类流水线的众多数据转换产品的例子。然而，由于它们是独立于所操作数据库之外的工具，可能很脆弱，并造成需要人工修复的中断。

相比之下，在 ClickHouse 中通过[物化视图](https://www.youtube.com/watch?v=QUigKP7iy7Y)就能轻松完成数据转换。当新数据插入 ClickHouse 源表时会自动触发它们，用于在数据到达时轻松完成提取、转换与修改——这样你就不必自己构建并监控定制的流水线。

而且，当这些转换需要在可能放不进内存的完整数据集上做聚合时，借助 ClickHouse 你就不必设法把这一步改造成在本地机器上用 dataframe 完成。对于那些更方便在本地评估的数据集，ClickHouse Local 是一个很好的替代方案，再加上 [chDB](https://clickhouse.com/blog/welcome-chdb-to-clickhouse)，用户就能配合 Pandas 这类标准 Python 数据工具来使用 ClickHouse。

> _"我们从客户手机以及其他更传统的数据源收集数万个数据点。ClickHouse 被用来处理所有这些 SMS 消息，并提取用于评分和欺诈模型的有价值信息。" —— [QuickCheck](https://clickhouse.com/blog/how-quickcheck-uses-clickhouse-to-bring-banking-to-the-unbanked)_

## 训练与评估

到这一步，特征已经被划分成训练集、验证集和测试集。这些数据集会被版本化，然后由各自的阶段使用。

这里常见的做法是向机器学习数据层再引入一个专用工具——[特征存储](https://clickhouse.com/blog/powering-featurestores-with-clickhouse)。特征存储最常见的形式是在数据库外面套一层抽象，提供与「管理模型训练、推理和评估所需数据」有关的便利特性。这类便利特性的例子包括版本管理、访问控制，以及把特征定义自动翻译成 SQL 语句。

### 离线特征存储

离线特征存储用于模型训练。这通常意味着特征本身由批处理的数据转换流水线产出（如上节所述），并且对这些特征的可用性通常没有严格的延迟要求。

### 在线特征存储

在线特征存储用于保存推理所需特征的最新版本，并实时生效。这意味着这些特征必须以极低的延迟计算出来，因为它们是实时机器学习服务的一部分。

![clickhouse_featurestore_43adfd714d.png](https://clickhouse.com/uploads/clickhouse_featurestore_43adfd714d_bd52a5af2e.png)
_[用 ClickHouse 驱动特征存储](https://clickhouse.com/blog/powering-featurestores-with-clickhouse)_

许多现代系统同时需要离线和在线存储，于是人们很容易得出「这里需要两个专用特征存储」的结论。但这样做会额外引入「保持两个存储同步」的复杂度，其中自然也包含在两个存储之间复制数据的成本。

像 ClickHouse 这样的实时数据仓库是单一系统，能同时支撑离线与在线的特征管理。ClickHouse 高效处理流式与历史数据，并且具备在为实时推理和离线训练提供特征时所依赖的无上限的扩展性、性能与并发能力。

在权衡「这一阶段使用特征存储产品」还是「直接使用实时数据仓库」时，值得强调一点：版本管理这类便利特性可以通过表设计或 schema 设计这类古老的数据库范式来实现。其他功能，例如把特征定义转换成 SQL 语句，作为应用逻辑或业务逻辑的一部分可能更灵活，而不是存在于一个有主张的抽象层里。

> _"我们在 ClickHouse 中聚合用户历史，并将其作为训练和推理的数据存储。即使读取数千万行，性能也非常好，在训练新模型时不是瓶颈。" —— [DeepL](https://clickhouse.com/blog/deepls-journey-with-clickhouse)_

## 推理

模型推理是运行一个已训练模型以得到输出的过程。当推理由数据库操作触发时——例如插入一条新记录，或查询记录——推理这一步可以由定制任务或应用代码来管理。

另一方面，它也可以在数据层内部管理。ClickHouse UDF（用户定义函数）让用户能够在插入或查询时直接调用模型。这样就能把传入数据交给模型、取回输出，并将这些结果与摄入的数据自动存到一起——完全不必启动其它进程或任务。这也提供了一个统一接口——SQL——来管理这一步。

> _"在测试了 Hadoop 和 Spark 之后，我们选择了 ClickHouse" —— [DENIC](https://clickhouse.com/blog/denic-improves-query-times-by-10x-with-clickhouse)_

## 向量存储

[向量存储](https://clickhouse.com/blog/vector-search-clickhouse-p1)是一类特定的数据库，专门优化用于存储和检索向量，通常是一段数据（例如文本或图像）的 embedding，用数值捕捉其底层语义。向量是当下生成式 AI 浪潮的核心，被用在数不清的应用中。

向量数据库里的主要操作是「相似度搜索」，即按某种数学度量找出彼此「最近」的向量。向量数据库之所以流行，是因为它们采用了特定策略，力求把这种比较——向量比较——做得尽可能快。这些技术通常意味着对向量比较做近似，而不是把输入向量与已存储的每个向量逐一比较。

这类新工具的问题在于：许多通用数据库（包括 ClickHouse）开箱即提供向量支持，而且往往也内置了那些近似方法的实现。ClickHouse 尤其如此，它为高性能的大规模分析而设计——[能非常有效地做非近似的向量比较](https://clickhouse.com/blog/vector-search-clickhouse-p2)。这意味着你既能得到精确结果，而不必依赖近似，同时又不牺牲速度。

## 可观测性

一旦你的机器学习应用上线，它就会产生数据，包括日志与追踪数据，这些数据能为模型行为、性能以及可能的改进方向提供有价值的洞察。

基于 SQL 的可观测性是 ClickHouse 的另一个关键用例，ClickHouse 在这方面的[成本效益被发现比替代方案高 10–100 倍](https://clickhouse.com/use-cases/logging-and-metrics)。事实上，许多可观测性产品本身就是用 ClickHouse 在底层构建的。凭借一流的摄入速率与压缩比，ClickHouse 在任何规模下都能以成本效率与极快的速度为机器学习可观测性提供支撑。

> _"ClickHouse 帮助我们高效、可靠地分析横跨数万亿次互联网请求的日志，以识别恶意流量并为客户提供丰富的分析。" —— [Cloudflare](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/)_

## 结论

谈到系统架构，一切都是关于取舍。机器学习数据层中工具、产品与服务的激增，可能为某些任务带来特定的易用性优势，但它们也引入了风险，例如维护成本上升、架构复杂度提高，以及数据重复带来的费用。

ClickHouse 作为一个实时数据仓库，提供了把其中许多工具收拢成单一数据系统的能力。与其用一堆产品和服务来帮你完成每一步，ClickHouse 提供一个中心数据存储，高效管理机器学习数据工作流的所有阶段——从数据探查与准备，到特征与向量存储，最后到可观测性。

想了解更多？[联系我们](https://clickhouse.com/company/contact?loc=blog-cta-footer)，或现在开始免费试用并获得 300 美元额度。详情请见我们的[定价页面](https://clickhouse.com/pricing?loc=blog-cta-header)。

## 延伸阅读

* [第 1 部分：用 ClickHouse 做向量搜索](https://clickhouse.com/blog/vector-search-clickhouse-p1)
* [第 2 部分：用 ClickHouse 做向量搜索](https://clickhouse.com/blog/vector-search-clickhouse-p2)
* [用 ClickHouse 驱动特征存储](https://clickhouse.com/blog/powering-featurestores-with-clickhouse)
* [Helicone 从 Postgres 迁移到 ClickHouse 以做进阶 LLM 监控](https://clickhouse.com/blog/helicones-migration-from-postgres-to-clickhouse-for-advanced-llm-monitoring)

## 总结

- **核心论点是「收拢」而不是「更强」**：文章不谈 ClickHouse 在某一环比专用工具强多少，而谈把六七个环节收进一个系统后，学习、维护、同步、搬运四类成本同时消失。
- **向量数据库要看场景**：若向量专用便利特性（如内置 embedding 模型）是关键任务，引入它合理；否则通用库的原生向量支持加精确距离计算通常够用，还省掉一个新系统。
- **特征存储最容易过度设计**：离线与在线两套系统的真正代价是「保持同步」；版本化这类能力用表/schema 设计就能实现，不必为此新增一个抽象层。
- **机制对应关系要记牢**：特征转换用 Materialized Views（插入即触发）、推理用 UDF（插入/查询时调用模型）、本地小数据用 ClickHouse Local 与 chDB、可观测性直接用 ClickHouse。
- **适用边界**：这是官方架构观点文，客户证言是选摘而非独立评测；选型时仍应以自己的数据量、延迟要求和团队运维能力做基准测试。
- 一句话概括：机器学习数据层的复杂度多半来自阶段之间的接缝，而不是阶段本身——把接缝去掉，比把每个阶段换得更快更划算。
