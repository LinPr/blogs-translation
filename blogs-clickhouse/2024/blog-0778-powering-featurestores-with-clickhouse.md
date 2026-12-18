# 用 ClickHouse 支撑特征库（Feature Store）

> 原文标题：Powering Feature Stores with ClickHouse
> 原文链接：https://clickhouse.com/blog/powering-featurestores-with-clickhouse
> 发布日期：2024-01-18
> 原文作者：Dale McDiarmid

---

## 核心要点

- 特征库（Feature Store）本质是特征的**中心化存储与版本化来源**，最小形态只需「存 + 取 + 版本」，完整形态还要负责转换、离线/在线双存储与 point-in-time 查询。
- 三类实现按耦合度递增：**physical store**（如 Tecton，一体式、性能好但锁定）、**literal store**（如 Feast，只做存储、最灵活但要自己拼管道）、**virtual store**（如 Featureform，只做编排、组件可插拔）。
- ClickHouse 在 virtual store 架构里可以同时扮演**五个角色**：数据源、转换引擎、离线存储、在线存储、向量数据库，把原本的多套系统收敛成一套。
- 关键能力是 **ASOF LEFT JOIN + argMax** 做「as-of-this-time」关联，相比 Spark / Redshift / BigQuery 的状态化窗口方案，在大数据集上靠排序归并算法获得高性能。
- ClickHouse Cloud 把数据只存**一份**在对象存储里，计算节点按负载弹性伸缩，减少了特征在多个存储之间搬动造成的网络瓶颈。
- 首次集成落在 [Featureform](https://www.featureform.com/)：ClickHouse 先作为**离线存储**接入，在线存储与向量数据库支持在路上。

## 导读

这篇文章不发版新功能，而是在回答一个方法论问题：MLOps 里的特征库到底该自己造、买现成的，还是用可插拔的「虚拟」方案？作者先拆清特征、特征库、四类组件，再对比三种特征库架构的取舍——集成度、灵活性、运维开销三者的三角关系。真正的结论在最后两节：ClickHouse 因为同时具备列存、SQL 转换、物化视图、ASOF JOIN 和低延迟点查，可以在虚拟特征库里顶掉四五个独立组件，从而在保留灵活性的同时拿到接近一体式方案的性能。读完你能判断自己的场景需不需要特征库，以及 ClickHouse 应该放在哪个位置。

---

## 引言

本文深入 MLOps 的世界，探讨特征库（Feature Store）：它的不同类型、为什么你可能需要它，以及它的主要组件。基于这些认识，我们展示如何用 ClickHouse 支撑一个特征库，进而支撑整个模型生命周期，同时提供性能与灵活性。

这篇博客主要是该主题的入门介绍，也是后续「用 ClickHouse 中存放的特征训练 ML 模型」系列示例的前置铺垫。作为此处潜力的证据，我们确实展示了最近与 [Featureform](https://www.featureform.com/) 的集成——一个开源的「虚拟」特征库，我们将在未来的示例中使用它。

<iframe width="768" height="432" src="https://www.youtube.com/embed/Y9QlYOQVmzc?si=sNe6ccPMY9YOoS0r" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

## 什么是特征

在讨论什么是特征库之前，先澄清什么是特征会更有帮助。

简而言之，特征是实体的某个属性，它对机器学习（ML）模型具有预测能力。在这个意义上，实体是一组特征的集合，外加代表某个现实世界概念的类别（class）或标签（label）。如果特征质量足够，且这种关系确实存在，它们就应当对预测实体的类别有用。举例来说，一笔银行交易可以视为一个实体。它可能包含交易金额、购买方/卖方等特征，而类别描述的是这笔交易是否为欺诈。

![feature.png](https://clickhouse.com/uploads/feature_c971dd9240.png)

开发特征通常需要先做一些数据工程步骤和数据转换逻辑，特征才能被使用。之后，它们既可用于训练模型，也可用于从模型推断结果（做预测）。在前一种情况下，大量特征（和实体）会被组合起来作为训练数据（通常规模可观）暴露出去，用于训练模型。在后一种推断情况下，模型被调用时传入的特征包含只有在预测时刻才可获得的数据，例如欺诈预测场景中的交易明细。另一些特征可能来自与训练数据相同的源，但取的是最新值，例如用户的账户余额。

![dia training time (1).png](https://clickhouse.com/uploads/dia_training_time_1_0358e834be.png)
![dia inference time (1).png](https://clickhouse.com/uploads/dia_inference_time_1_730ecedb44.png)

> 以上假设特征总能按需在推断时刻、用与训练时相同的一套转换构建出来。由于延迟要求，这有时并不可行，因此某些特征的最新版本往往需要被缓存并预先处理到一个「在线」存储中。

训练一个能做出任何[准确度](https://en.wikipedia.org/wiki/Accuracy_and_precision#In_binary_classification)预测的模型，几乎总是需要（深度学习有时例外）数据科学家仔细挑选与被预测类别相关的特征。

## 什么是特征库

最简单的形态下，特征库是一个集中式的仓库，用于存储和管理特征数据，并充当唯一事实来源（source of truth）。

通过提供允许特征存储、版本化和检索的 API，特征库力图在从开发到生产的整个过程中，为训练和推断提供一致的特征视图。无论是自建的内部方案还是现成产品，特征库实际提供的产品级特性都会有所差异：有些提供完整的数据平台，能够把数据聚合成特征，甚至提供用于训练模型的计算引擎——参见下文的[特征库类型](https://clickhouse.com/blog/powering-featurestores-with-clickhouse#types-of-feature-store)；另一些只提供更轻量的抽象，管理元数据和版本化，而把训练与数据/特征存储交给与之集成的其他平台和数据库。

无论特征库本身内建多少能力，它们都向上提供了数据科学家和工程师所熟悉的数据抽象。除了以带版本的实体、特征、类别形式交付数据之外，大多数还暴露特征组（feature groups）、训练集（training sets）、批处理、流式处理，以及 point-in-time 查询的概念（例如能够识别某个特征在特定时间点的值，比如最新值）。

![simple_feature_store.png](https://clickhouse.com/uploads/simple_feature_store_0d26ed1be5.png)

## 为什么你可能需要一个

理论上，特征库把彼此割裂的系统与能力缝合起来，形成完整的 ML 数据层，既能充当训练数据的唯一事实来源，也能在做出预测时提供上下文。

虽然它们提供的具体能力各有不同，但目标是一致的：

* **改善协作与复用**：把特征及其转换逻辑集中化，拉近数据科学家与数据工程师之间的协作
* **缩短模型迭代时间**：通过让特征在训练与推断阶段都能复用，加快实验和部署两个环节
* **治理与合规**：通过规则与版本化，限制模型对敏感数据（和特征）的访问
* **提升模型性能与可靠性**：把数据工程的复杂度从数据科学家身上剥离，确保他们只通过 API 拿到的、质量一致的特征

以上只是特征库所解决问题的高层概览，其中最核心的收益是**跨团队共享特征，并让训练和推断使用同一份数据**。

特征库还解决 MLOps 中若干其他挑战，例如如何回填特征数据、如何处理源数据的增量更新（以更新特征）、如何监控新数据是否漂移。最近，它们还集成了**向量数据库**，用来充当 RAG 管道的编排层，或借助 embedding 找出相似特征——这在某些模型训练过程中是有用的能力。

### 那么，你到底需要一个吗

在决定是用现成的特征库还是自建时，这个决定很可能取决于以下几个因素（在我们看来）：

* **现有工具链**——如果你使用完整的 ML 平台，很可能不需要特征库。这类平台的大部分能力都是其子集。然而，这些平台往往是最不灵活、采用成本最高且最复杂的。反过来，如果你正在用一堆割裂的系统与工具来拼凑 ML 训练和推断流程的不同部分，那自建可能就是合理的。
* **复杂度与规模**——ML 模型训练未必是你业务的根本，但你大概需要相当数量的数据集、模型和数据科学家，才能为额外的复杂度正名。较小的用例或许能以临时凑合的方式运作，但把更大、更关键任务的模型推向生产，需要更强的治理和更扎实的管道。
* **抽象带来的收益**——特征库提供的抽象对某些团队的收益要大于其他团队。如果你的数据科学家和数据工程师角色划分非常清晰，特征库带来的关注点分离会很有吸引力。这种情况下，工程师可以通过简单的 API（用数据科学家听得懂的术语）交付特征，后者则无需关心特征准备过程。

    反过来，如果你的数据科学家本身就擅长特征工程，这些抽象带来的收益可能就较小。例如，假设你的数据位于兼容 SQL 的数据库或数据湖中（可通过查询引擎访问），转换可以交给 dbt 这类工具管理。这要求数据科学家直接用 SQL 查表，但通常已经够用，而且 dbt 能为你的转换提供版本化和文档。不过，这仍然意味着你需要用各种点状方案去解决 ML ops 的其他许多挑战。

## 特征库的组件

在探讨 ClickHouse 如何嵌入特征库之前，先理解常见组件有助于建立上下文。通常，一个特征库最多由 4 个主要组件构成：

![detailed_feature_store.png](https://clickhouse.com/uploads/detailed_feature_store_ba8323ab08.png)

* **数据源（Data source）**——虽然它可以简单到一个 CSV 文件，但通常是数据库或数据湖，文件格式如 Iceberg，并通过某个查询引擎访问。
* **转换引擎（Transformation engine，可选）**——原始数据需要被转换成特征。简单情况下，一个特征可以对应某一列的值。更常见的是，它是某个转换过程的产物，涉及 join、聚合，以及改变列值结构和/或类型的表达式。有些特征库（参见[特征库类型](https://clickhouse.com/blog/powering-featurestores-with-clickhouse#types-of-feature-store)）可能内建这类能力；另一些则把工作卸载给本地 Python 函数，或在数据集较大时卸载给数据库（底层甚至可能用 dbt）通过物化（materialization）完成，或交给 Spark 这类处理引擎。用 ClickHouse，这可以通过物化视图（Materialized View）实现。持续更新的特征往往需要某种流式管道，通常用 Flink 或 Spark Streaming 这类工具实现。如果这些转换被串联起来，通常需要某种有向无环图（DAG），并跟踪依赖关系。
* **离线（训练）存储（Offline / Training Store）**——离线存储持有前一阶段转换管道产出的特征。这些特征通常按实体分组，并关联一个标签（目标预测值）。通常，模型需要选择性地消费这些特征，可以迭代式地取，也可以按聚合取，可能多次且以随机顺序进行。模型常需要不止一个特征，因此需要把特征按「特征组」聚集——通常按实体 ID 和时间维度分组。这要求离线存储能够为某个特定时间点交付正确版本的特征和标签。这种「point-in-time 正确性」对需要增量训练的模型往往是根本性的。
* **在线（推断）存储（Online / Inference Store）**——模型训练完成后即可部署用于预测。这个推断过程需要只有在预测时刻才可获得的信息，例如某笔交易的用户 ID。然而它也可能需要一些可能已预先算好的特征，例如代表历史购买行为的特征。这些特征在推断时计算往往过于昂贵，即使对 ClickHouse 也是如此。这些特征需要在延迟敏感的场景下、基于最新版本的数据提供服务，尤其是需要实时做出预测的场景，比如欺诈检测。特征可以从离线存储物化到在线存储以供服务。

以上省略了几个组件，它们未必属于特征库的一部分，但在任何 ML 管道中都紧密相连且不可或缺：

* **训练引擎与模型托管**——任何管道都需要一个计算框架和引擎，用离线存储中的特征训练模型。这个模型又需要被版本化并托管，才能被调用来做推断。[模型注册表](https://mlflow.org/docs/latest/model-registry.html)（model registry）在其中可能是重要的一环，提供模型血缘、版本化、打标签和注解。
* **向量数据库**——我们在之前的博客中探讨过[向量搜索](https://clickhouse.com/blog/vector-search-clickhouse-p2#searching-vectors-in-clickhouse)及其在 [RAG 工作流](https://clickhouse.com/blog/retrieval-augmented-generation-rag-with-clickhouse-bedrock)中的应用。虽然传统上它不算特征库的组件，但二者与在线存储有相似之处。通常，一个向量 embedding 会与存储中的某个实体关联。于是数据库既可以部署在经典 RAG 工作流中，也可以用来识别相似特征——这在训练和推断阶段都是有用的能力。

以上所有内容都需要某种形式的状态管理，例如跟踪特征版本。这种状态通常是存储本地的，而且相对于源数据和特征本身而言体量很小。

## 特征库的类型

并非所有特征库都直接提供上述组件，它们在灵活性和所提供特性上各不相同。例如，有些可能已有转换引擎，并为离线存储部署 Postgres、为在线组件部署 Redis。因此，要把 ClickHouse 集成进特征库，需要一定程度的架构灵活性与开放性。

下面我们探讨这些差异，以及它们如何与 ClickHouse 共存。关于虚拟特征库与另外两种实现（literal store 与 physical store）之间差异的更详细描述，我们推荐 Featureform 的[这篇优秀博客](https://www.featureform.com/post/feature-stores-explained-the-three-common-architectures)。

### Physical store（物理特征库）

**physical store** 提供更集成的一体化方案，自己计算并存储特征。这类存储多见于商业厂商（如 Tecton），通常由转换引擎加集成的在线/离线存储，再外加一些流式能力构成。它们一般会与外部数据存储集成，并能把部分工作下推过去，例如数据子集选择。在这种形态里，用户投资的是一套完整方案，灵活性有限。这种灵活性的缺失，历史上是靠更高的性能来补偿的。相比 literal store，用户需要学习的技术栈也显著更少，代价是潜在的厂商锁定。

![tecton.png](https://clickhouse.com/uploads/tecton_7c14ecc9d5.png)
_Tecton 架构——来源：[https://www.tecton.ai/ ](https://www.tecton.ai/)_

在这种架构中，ClickHouse 只能充当训练数据的来源仓库，几乎没有其他集成机会。

### Literal store（字面特征库）

在 **literal store** 中，特征在存储之外处理，存储本身只充当中心化仓库。特征通常被发送到离线存储，而把它们物化到在线存储的过程留给用户自己完成。这些特征随后被用于推断，并如前述那样暴露 point-in-time 正确性能力。从这个意义上说，特征库就是一个范围有限的实际数据存储，只负责存储和服务特征，坐落在真正的数据存储之上。这种架构的经典实现是 [Feast](https://feast.dev/)。这种方式灵活性最高，但把构建转换管道（从源生成特征）的最大负担压在采用者身上。在这里，用户必须学习和连接大量技术，才能搭出健壮的 MLOps 管道。

![feast.png](https://clickhouse.com/uploads/feast_9ec216797c.png)
_Feast 架构——原始出处：[https://feast.dev/ ](https://feast.dev/)_

虽然 ClickHouse 有可能被用作 literal store 的存储引擎，但这种特征库类型无法充分利用 ClickHouse 的能力。ClickHouse 能做的远不止存储和服务特征。虽然 literal store 的用户或许会在存储之外用 ClickHouse 做转换，但那并不构成一体化体验。

### Virtual store（虚拟特征库）

[Featureform](https://www.featureform.com/) 是一个开源项目，自称「虚拟特征库」。Featureform 提出 **virtual store** 的概念，作为上述两种架构之间的平衡。在这种形态里，用户可以在自己的基础设施中选用任意存储、转换和流式引擎。特征库负责管理转换以及特征的持久化与版本化，但只充当编排者。这种插件式架构让采用者为每个组件挑选自己偏好的技术，从而既能获得 physical store 那样的一体化体验，又能保留 literal store 那样的灵活性。从这个意义上说，虚拟特征库可以看作一个工作流管理与协调层，确保每个角色都用上最好的技术，同时沿用数据科学家和工程师熟悉的抽象。

![feature_form.png](https://clickhouse.com/uploads/feature_form_2733cc6922.png)
_Featureform 架构——来源：[https://www.featureform.com/](https://www.featureform.com/)_

### 带 ClickHouse 的虚拟特征库

这种架构的传统实现，可能为了提供同等水平的协调与管理、同时保留 literal store 的灵活性，而在某种程度上牺牲了 physical store 的性能。这份灵活性还附带部署成本——异构架构天生就有更高的 DevOps 开销。然而，如果用 ClickHouse 来支撑架构中的关键组件，用户就能获得优于更异构架构的性能，并降低管理开销。像特征缩放、相关性矩阵计算这类昂贵操作，在 PiB 级数据集上可以在几秒内完成。灵活性同样得以保留——如果用户想替换 ClickHouse，完全可以这么做，同时仍保留一致的版本化方案和对特征定义的集中跟踪。

> 💡 **译注**：为什么「用一个引擎顶掉多个组件」能同时拿到性能和灵活性？关键在于**数据搬动的次数**。异构架构里，特征要在源库、转换引擎、离线存储、在线存储之间反复导出导入，每跳一次都是网络 + 序列化开销，而且要维护多套 schema 与版本元数据。让 ClickHouse 同时承担转换、离线、在线三种角色，特征从原始数据到训练集再到在线服务都在同一份列存上完成，物理上只写一次、逻辑上多视图。代价是你把某一层的可用性押在同一个集群上——所以作者才强调「想换掉 ClickHouse 仍然可以」，这依赖 virtual store 把编排与执行分离的设计。

## 特征库与 ClickHouse

作为一个[实时数据仓库](https://clickhouse.com/blog/the-unbundling-of-the-cloud-data-warehouse)，ClickHouse 可以承担其中多个组件的角色——有可能显著简化特征库架构。

![clickhouse_featurestore.png](https://clickhouse.com/uploads/clickhouse_featurestore_43adfd714d.png)

具体来说，ClickHouse 可以充当：

* **数据源**——ClickHouse 能查询或摄入 70 多种不同文件格式的数据，包括 Iceberg、Delta Lake 这类数据湖格式，因此非常适合作为持有或查询数据的长期存储。通过用对象存储把存储与计算分离，ClickHouse Cloud 还能让数据被无限期保留——计算可以缩容甚至完全空闲以最小化成本。灵活的编解码器，加上列式存储和磁盘上的数据排序，最大化压缩率，从而最小化所需存储。用户可以轻松把 ClickHouse 与数据湖结合，用内建函数直接查询对象存储上的数据。

![特征从数据源到在线服务的四段链路：ClickHouse 在同一份列存上完成转换、离线组装与在线服务，横向只搬一次数据。](/images/posts/clickhouse/blog-0778-powering-featurestores-with-clickhouse/01-flow.svg)

* **转换引擎**——SQL 是声明数据转换的天然手段。再用 ClickHouse 的分析与统计函数扩展之后，这些转换会变得简洁且经过优化。除了作用于 ClickHouse 表（当 ClickHouse 用作数据存储时），表函数还允许对存放在 Parquet 等格式中、位于磁盘或对象存储上的数据写 SQL 查询，甚至可以查询 Postgres、MySQL 这类其他数据存储。完全并行的查询执行引擎，配合列式存储格式，让 ClickHouse 能在几秒内对 PB 级数据做聚合——不像在内存 DataFrame 上做转换，用户不会受内存限制。此外，物化视图允许在插入时转换数据，从而把计算从查询时重载到数据加载时。这些视图可以利用同样丰富的分析与统计函数，非常适合数据分析与汇总。如果 ClickHouse 现有的分析函数不够用，或需要集成自定义库，用户还可以使用用户定义函数（UDF）。

    虽然用户可以直接在 ClickHouse 中转换数据，或用 SQL 查询在插入前转换，ClickHouse 也可以用在编程环境中，例如[通过 chDB 使用 Python](https://github.com/chdb-io/chdb)。这让嵌入式 ClickHouse 以 Python 模块的形式暴露出来，在 notebook 中转换和操作大型 DataFrame。这样一来，转换工作可以由数据工程师在客户端完成，结果再物化成集中式 ClickHouse 实例里的特征表。

* **离线存储**——借助上述从多个来源读取数据并通过 SQL 应用转换的能力，这些查询结果也可以通过 [`INSERT INTO SELECT` 语句](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-the-results-of-select)持久化到 ClickHouse 中。转换通常按实体 ID 分组并返回若干列作为结果，ClickHouse 的 schema 推断可以从这些结果中自动检测所需类型，并生成合适的表结构来存储它们。用于[生成随机数](https://clickhouse.com/blog/generating-random-test-distribution-data-for-clickhouse#summary)和统计抽样的函数，让数据能以每秒数百万行的速度被高效迭代和缩放，喂给模型训练管道。

    特征常以表的形式表示，表中带时间戳，标明某个实体某个特征在特定时间点的值。如前所述，训练管道往往需要特征在特定时间点、按组地状态。ClickHouse 的稀疏索引可以快速过滤数据，满足 point-in-time 查询和特征选择过滤。其他技术如 Spark、Redshift、BigQuery 依赖缓慢的状态化窗口方法来识别特征在某个时间点的状态，而 ClickHouse 支持 ASOF（as-of-this-time）LEFT JOIN 查询和 `argMax` 函数。这不仅简化了语法，还借助排序归并算法在大数据集上获得高性能。这让特征组可以被快速构建，缩短训练前的数据准备时间。

![asof_join.png](https://clickhouse.com/uploads/asof_join_832b213a4a.png)

以上所有工作都可以下推到 ClickHouse，并行化，并在集群范围内执行。这让离线存储可以扩展到 PB 级，而特征库本身保持为轻量的协调层。

* **在线存储**——作为一个实时分析数据库，ClickHouse 能以低延迟服务高并发的查询负载。虽然这通常要求数据反范式化，但这恰好与训练和推断两阶段所用的特征组存储方式一致。重要的是，得益于其日志结构合并树（log-structured merge tree），ClickHouse 能在承受高写入负载的同时交付这样的查询性能。这些特性正是在线存储保持特征最新所必需的。由于特征已经在离线存储中可用，它们可以很容易地被物化到同一 ClickHouse 集群内的新表，或通过现有能力（例如 [remoteSecure](https://clickhouse.com/docs/en/sql-reference/table-functions/remote#parameters)）物化到另一个实例。

    与 Kafka 的集成——无论通过[精确一次（exactly-once）的 Kafka Connect](https://clickhouse.com/blog/kafka-connect-connector-clickhouse-with-exactly-once)，还是通过 [ClickHouse Cloud 中的 ClickPipes](https://clickhouse.com/cloud/clickpipes)——也让从流式源消费数据变得简单可靠。

> 对于需要极高请求并发（即每秒数千请求）和极低延迟的用例，我们仍建议用户考虑专用数据存储，例如为这类负载设计的 Redis。

* **向量数据库**——ClickHouse 通过[浮点数组](https://clickhouse.com/blog/vector-search-clickhouse-p2#searching-vectors-in-clickhouse)内建支持向量 embedding。这些向量可以通过[距离函数](https://clickhouse.com/docs/en/sql-reference/functions/distance-functions#cosinedistance)进行搜索和比较，让 ClickHouse 可以用作向量数据库。这种线性比较很容易扩展并并行化以处理更大的数据集。此外，ClickHouse 对[近似最近邻（ANN）](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/annindexes)索引的支持日趋成熟，也支持[用纯 SQL 实现的超平面索引](https://clickhouse.com/blog/approximate-nearest-neighbour-ann-with-sql-powered-local-sensitive-hashing-lsh-random-projections)，以应对更大的向量数据集。

通过满足以上每一个角色，ClickHouse 可以大幅简化特征库架构。除了运维简化之外，这种架构还让特征能被更快地构建和部署。单个 ClickHouse 实例可以垂直扩展到处理 PB 级数据，只需为高可用再添加实例。这最小化了数据存储之间的搬动，也就最小化了典型的网络瓶颈。ClickHouse Cloud 进一步扩展了这一点：只在对象存储中保存一份数据副本，并允许节点按需垂直或水平动态伸缩以响应负载。

上述架构仍然需要几个 ClickHouse 无法满足的关键组件：一个流式引擎（如 Kafka + Flink），以及一个为模型训练提供算力的框架。托管模型的手段也是必需的。为简单起见，我们假设这些都用云托管方案，例如 Confluent 和 Amazon SageMaker。

## ClickHouse 与 Featureform 的集成

为了实现「由 ClickHouse 强力加持的虚拟特征库」这一愿景，我们把 Featureform 认定为理想的集成对象。它不仅开源（因此我们容易贡献代码），还为离线存储、在线存储和向量数据库提供了（设计上）成熟的集成点。

在我们的[首次集成](https://github.com/featureform/featureform/pull/1224)中，我们把 ClickHouse 作为离线存储加了进去。这是工作量最大的一块，让 ClickHouse 可以用作数据源，以及特征和训练集的主要存储。用户还可以利用 ClickHouse 在创建特征组、从其他来源插入数据时驱动转换。

这是我们与 Featureform 集成的第一步。敬请期待很快可以用 ClickHouse 作为在线存储和向量数据库！

## 结语

本文介绍了特征库的概念及其在 MLOps 工作流中的用途。我们探讨了为什么你可能使用特征库、特征库的主要类型，以及它们的核心架构组件。在这个基础上，我们展示了 ClickHouse 作为一个高性能实时数据仓库，如何支撑「虚拟」特征库的多个组件，并以最近与 Featureform 的集成作为示例。

在本系列的下一篇博客中，我们将探索如何用 Featureform 和 AWS SageMaker、使用存放在 ClickHouse 中的数据与特征来集成并训练一个模型！

## 总结

- **先判断需不需要。** 用完整 ML 平台、或数据科学家本身就能写 SQL 加 dbt 的团队，收益有限；真正值得上特征库的是「模型多、数据集多、角色分工清晰、且必须在训练与推断之间共享同一份特征」的组织。
- **三种架构是灵活性 / 性能 / 运维开销的三角取舍。** physical store 一体但锁定，literal store 灵活但管道全自己拼，virtual store 把执行与编排分离，理论上两头都要；代价是异构架构的 DevOps 开销。
- **ClickHouse 的价值在于同一份列存上顶掉多个组件。** 数据源（70+ 格式、Iceberg/Delta）、转换（SQL + 物化视图 + UDF）、离线（ASOF JOIN、argMax 做 point-in-time）、在线（LSM 树兼顾写与点查）、向量（浮点数组 + ANN）五件事可以在一套实例上完成。
- **point-in-time 正确性是离线存储的核心考点。** 别用状态化窗口函数硬算「某个时间点的特征值」，`ASOF LEFT JOIN` 配合按时间排序的稀疏索引才是 ClickHouse 上的正解。
- **在线存储有边界。** 官方明确建议每秒数千请求、极低延迟的场景仍用 Redis 这类专用存储；ClickHouse 的在线角色适合特征组的低延迟点查，而不是替代缓存层。
- **集成仍在早期。** 目前只落地了离线存储（Featureform PR #1224），在线存储与向量数据库的接入尚未发布，别按「全都支持」来做架构设计。
