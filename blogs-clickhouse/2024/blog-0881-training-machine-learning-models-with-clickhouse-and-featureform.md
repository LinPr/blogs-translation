# 用 ClickHouse 训练机器学习模型

> 原文标题：Training Machine Learning Models with ClickHouse
> 原文链接：https://clickhouse.com/blog/training-machine-learning-models-with-clickhouse-and-featureform
> 发布日期：2024-04-02
> 原文作者：Dale McDiarmid

---

## 核心要点

- 这篇用一个 55 万+ 行的 Kaggle 信用卡欺诈数据集，演示如何把 ClickHouse 当作 feature store 的**转换引擎**与**离线存储**，用纯 SQL 完成探索、特征工程和训练数据供给。
- 特征存储侧选型是开源的 Featureform：它在 ClickHouse 之上只做编排与版本管理，不自己搬数据，通过 `INSERT INTO SELECT` 把数据集物化成不可变的、带 variant 的表。
- 用 SQL 复刻 pandas 的常见操作收益明显：一条 `SELECT * APPLY ...` 就能在秒级对全表算出 `count / avg / std / quantiles / min / max`，`corrMatrix` 直接产出 31×31 相关矩阵，而不必把 55 万行拉进内存。
- 训练走增量（online learning）路线：`SGDClassifier` + `partial_fit` 按 1000 行一批喂数据，逻辑回归测试集准确率 **0.96**；改用 River 的 `HoeffdingAdaptiveTreeClassifier` 增量训练决策树，准确率提升到 **0.98**，训练约需 10 分钟。
- 这套做法的关键前提是 **data locality**：数据不离开 ClickHouse，聚合与转换在存储侧并行执行，因而能在 PB 级数据集上仍保持秒级交互。

## 导读

这篇文章回答的是「数据科学家的探索与特征工程，为什么可以不用把数据搬出数据库」这个问题。作者的路线是：先用 Featureform 把 ClickHouse 里的表注册成版本化资源，再用 SQL transformation 复刻 `describe()`、相关矩阵、四分位、`StandardScaler` 这一整套 pandas 动作，最后把物化好的特征表切成训练集与测试集，用支持 `partial_fit` 的增量算法训练。文中所有结论都建立在同一个 55 万行的欺诈数据集上，逻辑回归拿到 0.96、决策树拿到 0.98，可以直接对照。读完你能带走一套「ClickHouse 当 feature store」的完整骨架，以及一个容易忽略的判断：特征存储的价值不在存储本身，而在让特征可复用、可版本化。

---

这篇文章演示如何通过 feature store 使用 ClickHouse 中的数据来训练模型。同时我们也会展示：数据科学家和工程师在探索数据集、准备特征时最常做的那些活儿，用 SQL 在 ClickHouse 上面对可能的 PB 级数据集，可以在几秒内完成。为了辅助特征创建，我们使用开源 feature store **Featureform**——ClickHouse 最近刚刚与之完成集成。

我们会先快速回顾一下：为什么用户会想用 ClickHouse 来训练机器学习模型，以及 feature store 如何在这个过程中帮上忙。已经熟悉这些概念的读者可以直接跳到[下方的示例](/blog/training-machine-learning-models-with-clickhouse-and-featureform#getting-started-with-featureform-and-clickhouse)。

这是系列文章的第一篇。在这个系列里，我们会用 Featureform 逐步搭起一个更复杂的机器学习平台，配上一整套把模型推向生产的工具。本篇先演示最基础的积木：用 feature store 帮助训练基于 ClickHouse 数据的逻辑回归与决策树分类器。

## 特征 ≈ 列

本文会一直使用「特征（feature）」这个词。复习一下：特征是关于某个实体的、对机器学习模型有预测能力的属性。这里的实体，指的是一组特征再加上一个类（class）或标签（label），代表一个现实世界中的概念。只要质量足够、且这种关系确实存在，这些特征就应该有助于预测实体的类别。举例来说，一笔银行交易就可以看作一个实体，它的特征可能包括交易金额、买方/卖方，而类别则描述这笔交易是否为欺诈。

![feature.png](https://clickhouse.com/uploads/feature_f6acd85acc.png)

对于结构化数据，我们可以把一个特征视为一列——来自表或结果集的某一列。本文中这两个词会混用，但值得记住的是：特征在可用之前，通常需要先经过数据工程步骤和转换逻辑。

## Feature store

我们[最近发过一篇博客](https://clickhouse.com/blog/powering-featurestores-with-clickhouse)，介绍了 feature store 的不同类型、为什么你可能需要它，以及它的主要组件。文中也探讨了它们在训练机器学习模型时怎么用。下面为不熟悉这个概念的朋友做个简短回顾。

概括来说，feature store 是一个集中式枢纽，用来存储、处理和访问那些在模型训练、推理和评估中反复使用的特征。这层抽象提供了版本管理、访问控制、以及把特征定义自动翻译成 SQL 语句之类的便利能力。

它真正的价值在于提升 feature 的协作性与可复用性，从而缩短模型迭代时间。把数据工程的复杂度从数据科学家面前挡掉、只通过 API 暴露版本化的高质量特征，模型可靠性和质量都可能因此提升。

![feature_store.png](https://clickhouse.com/uploads/feature_store_7a54a28bb3.png)

一个 feature store 由若干关键组件构成。本文聚焦其中两个：**转换引擎（transformation engine）** 与**离线存储（offline store）**。

在训练任何模型之前，必须先分析数据，理解它的特征、分布和相互关系。这个评估与理解的过程是迭代的，会产生一系列临时查询，通常是对整个数据集做聚合和指标计算。做这件事的数据科学家要求查询响应快，才能快速迭代（成本效率和准确性也是同样的诉求）。原始数据很少是干净、规整的，所以在拿去训练模型之前必须经过转换。所有这些任务都需要一个**转换与查询引擎**，最好是可扩展的、不受内存限制的。

**离线存储**保存转换产生的特征，在训练期间把这些特征供给模型。这些特征通常按实体分组，并关联一个标签（即要预测的目标）。模型往往需要挑着用这些特征，要么迭代取用、要么通过聚合取用，可能不止一次，顺序也可能是随机的。模型通常需要不止一个特征，因此特征需要按「特征组（feature group）」聚合在一起——一般按实体 ID 加时间维度来组织。这要求离线存储能够为某个特定时间点提供正确版本的特征和标签。这种「时间点正确性（point-in-time correctness）」对需要增量训练的模型来说往往是根本性的。

## 把 ClickHouse 用作转换引擎与离线存储

![featurestore_clickhouse.png](https://clickhouse.com/uploads/featurestore_clickhouse_7c061fda6e.png)

ClickHouse 天然就是机器学习模型的数据来源（比如点击流量数据），同时它也很适合扮演转换引擎和离线存储的角色。相比其他方案，这带来几项明显优势。

作为一个为聚合而优化、可扩展到 PB 级数据集的实时数据仓库，ClickHouse 让用户可以用熟悉的 SQL 完成转换。数据不必从现有数据库流到 Spark 之类的计算框架里，而是直接存在 ClickHouse 中，探索和转换都在数据所在处完成。

ClickHouse 预置的统计与聚合函数让这类 SQL 易写易维护。从根本上说，这种架构享有数据本地性（data locality）带来的好处：性能无可匹敌，聚合查询能把几十亿行蒸馏成几千行。

转换结果还可以通过 [INSERT INTO SELECT 语句](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-the-results-of-select)持久化在 ClickHouse 中，或者干脆暴露为视图。转换通常按实体 ID 分组、以若干列的形式返回结果，而 ClickHouse 的 schema 推断能自动从这些结果中识别所需类型，生成合适的表结构来存储它们。

这些产物表和视图随后就能构成离线存储的基础，在模型训练时供给数据。

特征实际上就是被表达成返回表格数据的 SQL 查询。

总的来说，让 ClickHouse 同时充当转换引擎和离线存储，用户既能享受数据本地性，也能利用 ClickHouse 在集群上并行执行高计算量任务的能力。于是离线存储可以扩展到 PB 级，而 feature store 只需作为轻量的协调层和 API，通过它访问与共享数据。

> 💡 **译注**：这里说的 data locality 是整个方案成立的地基。传统做法是把数据从 OLTP 库导出、搬到 Spark 之类的计算框架里做特征，代价是数据要跨网络走一遍、还要额外维护一套集群。ClickHouse 把存储和计算放在同一批节点上，转换就在数据身边跑，于是「几万亿行聚合出几千行特征」这种在外部框架里要起一个作业的任务，在这里就是一条 SQL。

{{< figure src="/images/posts/clickhouse/blog-0881-training-machine-learning-models-with-clickhouse-and-featureform/01-flow.svg" caption="从注册数据源到训练模型的链路：Featureform 只做编排与版本管理，真正的转换、物化和批量取数都下推到 ClickHouse 执行。" >}}

> 这些图还标出了 feature store 的另一个关键组件，即**在线存储（online store）**。模型训练完成后会部署用于实时预测，既需要即时数据（比如用户 ID），也需要预计算好的特征（比如历史购买记录，实时算太贵）。这些特征存放在在线存储中以供快速访问，对欺诈检测这类延迟敏感的任务至关重要。它们从离线存储同步更新，以保证反映最新数据。更多内容见我们[之前那篇博客](https://clickhouse.com/blog/powering-featurestores-with-clickhouse)。虽然 ClickHouse 也能用作在线存储，但本文聚焦训练示例，因此只讨论转换引擎与离线存储这两个角色。

## Featureform

上一篇博客里我们探讨了 feature store 的不同类型：[Physical](https://clickhouse.com/blog/powering-featurestores-with-clickhouse#physical-store)、[Literal](https://clickhouse.com/blog/powering-featurestores-with-clickhouse#literal-store) 和 [Virtual](https://clickhouse.com/blog/powering-featurestores-with-clickhouse#literal-store)。Virtual store 最适合 ClickHouse，因为它让 ClickHouse 有机会同时充当离线存储和转换引擎。在这种架构里，feature store 不负责管理转换，也不负责特征的持久化和版本管理，它只充当编排者。

为了落地「由 ClickHouse 加持的虚拟 feature store」这个设想，我们认为 Featureform 是理想的集成对象。它既是开源的（方便我们贡献代码），也为离线存储、在线存储和向量数据库提供了成熟的（设计上如此）集成点。

## Featureform + ClickHouse 上手

先一条 pip 命令装好 featureform：

```bash
pip install featureform
```

Featureform 采用[模块化架构](https://docs.featureform.com/system-architecture)，可以[部署在 Kubernetes 上](https://docs.featureform.com/deployment/kubernetes)，但对第一个示例，我们用非常好用的 [quickstart 体验](https://docs.featureform.com/deployment/quickstart-docker)。这个模式下，架构里所有组件都跑在单个 docker 容器里。更妙的是，加一个 flag 就能让 ClickHouse 连同一个预加载的测试数据集一起部署起来。

```text
(.venv) clickhouse@PY test_project % featureform deploy docker --quickstart --include_clickhouse
DeprecationWarning: pkg_resources is deprecated as an API. See https://setuptools.pypa.io/en/latest/pkg_resources.html
Deploying Featureform on Docker
Starting Docker deployment on Darwin 23.3.0
Checking if featureform container exists...
    Container featureform not found. Creating new container...
    'featureform' container started
Checking if quickstart-postgres container exists...
    Container quickstart-postgres not found. Creating new container...
    'quickstart-postgres' container started
Checking if quickstart-redis container exists...
    Container quickstart-redis not found. Creating new container...
    'quickstart-redis' container started
Checking if quickstart-clickhouse container exists...
    Container quickstart-clickhouse not found. Creating new container...
    'quickstart-clickhouse' container started
…

Featureform is now running!
To access the dashboard, visit http://localhost:80
Run jupyter notebook in the quickstart directory to get started.
```

这样就得到了 ClickHouse、FeatureForm、Redis 和 Postgres 四个容器。后两个暂时可以忽略。

### 测试数据集

现在可以通过 ClickHouse client 连上 ClickHouse 容器，确认测试数据集已经加载好。

```text
(.venv) dalemcdiarmid@PY test_project % clickhouse client
ClickHouse client version 24.1.1.1286 (official build).
Connecting to localhost:9000 as user default.
Connected to ClickHouse server version 24.2.1.

55733a345323 :) SHOW TABLES IN fraud

SHOW TABLES FROM fraud

┌─name───────┐
│ creditcard │
└────────────┘

1 row in set. Elapsed: 0.005 sec.
```

测试数据集用的是 [Kaggle 上一个流行的欺诈数据集](https://www.kaggle.com/datasets/nelgiriyewithana/credit-card-fraud-detection-dataset-2023)，包含 55 万多笔匿名化交易，目标是开发欺诈检测算法。

### 灵感来源

我们想把这篇博客的重点放在「如何用 ClickHouse 和 Featureform 干活」上，于是去找了前人在这份数据集上成功训练模型的尝试。

考虑到数据科学家通常更愿意在 Notebook 环境里工作，Kaggle 上有不少针对这份数据集拟合模型的 notebook，任务是判断[一笔交易是否为欺诈](https://www.kaggle.com/code/anmolarora15/credit-card-fraud-detection-with-100-accuracy)。我们被那个略显不真实的标题[「Credit Card Fraud Detection with 100% Accuracy」](https://www.kaggle.com/code/anmolarora15/credit-card-fraud-detection-with-100-accuracy)吸引过来，但真正打动我们的是代码的组织方式和条理性，于是以它作为示例的基础。特别感谢 [Anmol Arora](https://www.kaggle.com/anmolarora15) 的贡献。

> 我们承认，这些 notebook 里用的模型（逻辑回归/决策树）并不代表分类问题的「state of the art」算法。但这篇博客的目的是展示如何用 ClickHouse 和 Featureform 训练模型，并非要展示预测欺诈的「最佳」或「最新」技术。欢迎你把任何示例改造成更现代的做法！附注：我也不是 ML 专家。

### 连接 Featureform 与 ClickHouse

记住，Featureform 提供的是 feature store 的接口，我们通过它访问 ClickHouse 里的数据，从而能定义可复用、带版本的特征，再喂给模型训练。这需要把 ClickHouse server 注册到 Featureform。只用几行代码，先定义一个 Featureform client（这个简单示例用本地、非安全连接），再注册本地的 ClickHouse 实例。

> **Note**：我们用环境变量 `FEATUREFORM_HOST` 指定 Featureform 实例的位置。这些连接信息也可以直接传给 client。

```python
# install any dependencies into our notebook
!pip install featureform==1.12.6
!pip install river -U
!pip install scikit-learn -U
!pip install seaborn
!pip install googleapis-common-protos
!pip install matplotlib
!pip install matplotlib-inline
!pip install ipywidgets

%env FEATUREFORM_HOST=localhost:7878
%matplotlib inline
from featureform import Client
import featureform as ff
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import SGDClassifier, LogisticRegression
from sklearn.metrics import classification_report
from sklearn.metrics import accuracy_score
import numpy as np

# Featureform client. Local instance and insecure
client = Client(insecure=True)
# Register our local container with Featureform
clickhouse = ff.register_clickhouse(
   name="clickhouse",
   description="A ClickHouse deployment for example",
   host="host.docker.internal",
   port=9000,
   user="default",
   password="",
   database="fraud"
)
client.apply(verbose=True)
```

> Featureform 里的 `client.apply()` 方法负责创建已定义的资源。否则这些资源是惰性求值的，用到时才创建（即在下游使用时）。注册这份数据集会让它在 ClickHouse 内部被 `INSERT INTO SELECT` 复制一份，实际上得到了一份不可变的、由 Featureform 做了版本管理的数据副本用于分析。详见[下文](#sharing-and-versioning)。

### 注册一张表

除了充当转换引擎和离线存储，ClickHouse 首先是 ML Ops 工作流中的数据源。在能从 fraud 表里转换和抽取特征之前，我们得先把这张表注册到 Featureform。这会在 Featureform 中创建必要的元数据，以便我们对数据做版本管理和追踪。代码很短。

```python
creditcard = clickhouse.register_table(
   name="creditcard",
   table="creditcard",
)
data = client.dataframe(creditcard, limit=100)
data.info()

<class 'pandas.core.frame.DataFrame'>
RangeIndex: 100 entries, 0 to 99
Data columns (total 31 columns):
 #   Column  Non-Null Count  Dtype  
---  ------  --------------  -----
 0   id      100 non-null    int64
 1   V1      100 non-null    float64
 2   V2      100 non-null    float64
 3   V3      100 non-null    float64
 4   V4      100 non-null    float64
 5   V5      100 non-null    float64
 6   V6      100 non-null    float64
 7   V7      100 non-null    float64
 8   V8      100 non-null    float64
 9   V9      100 non-null    float64
 10  V10     100 non-null    float64
 11  V11     100 non-null    float64
 12  V12     100 non-null    float64
 13  V13     100 non-null    float64
 14  V14     100 non-null    float64
 15  V15     100 non-null    float64
 16  V16     100 non-null    float64
 17  V17     100 non-null    float64
 18  V18     100 non-null    float64
 19  V19     100 non-null    float64
 20  V20     100 non-null    float64
 21  V21     100 non-null    float64
 22  V22     100 non-null    float64
 23  V23     100 non-null    float64
 24  V24     100 non-null    float64
 25  V25     100 non-null    float64
 26  V26     100 non-null    float64
 27  V27     100 non-null    float64
 28  V28     100 non-null    float64
 29  Amount  100 non-null    float64
 30  Class   100 non-null    int64
dtypes: float64(29), int64(2)
memory usage: 24.3 KB
```

第二行把底层数据取 100 行作为 data frame——这个 `LIMIT` 会被下推到 ClickHouse，也是我们最后一次看到所操作列的机会。

这与[数据集的描述](https://www.kaggle.com/datasets/nelgiriyewithana/credit-card-fraud-detection-dataset-2023/data)一致：除了交易金额 `Amount`，`V1` 到 `V28` 是匿名化之后的特征。`Class` 表示这笔交易是否为欺诈，用 1 和 0 的布尔值表示。

### 转换数据

数据集注册进 Featureform 之后，我们就可以把 ClickHouse 当转换引擎用了。

要有效训练任何分类器，先得了解类别的分布。

虽然可以直接在刚才的 data frame 上算，但那样分析就只限于这 100 行。

```python
data['Class'].value_counts().plot.pie(autopct='%3.1f%%',shadow=True, legend= True,startangle =45)
plt.title('Distribution of Class',size=14)
plt.show()
```

理想情况下，我们希望针对表里所有行来计算。就这份数据集而言，去掉 limit 把 55 万行全读进内存大概也行；但对更大的数据集，无论从网络还是内存角度都不可行。要把这个计算下推到 ClickHouse，我们可以定义一个 transformation。

```python
@clickhouse.sql_transformation(inputs=[creditcard])
def classCounts(creditcard):
    return "SELECT Class,count() c FROM {{creditcard}} GROUP BY Class"

client.dataframe(classCounts).pivot_table(index='Class', columns=None, values='c', aggfunc='sum').plot.pie(
    explode=[0.1, 0], autopct='%3.1f%%', shadow=True, legend=True, startangle=45, subplots=True)
```

这里用一个简单的聚合来计算每个类别的数量。注意查询里用了模板：变量 `{{creditcard}}` 会被替换成信用卡数据集对应的表名。这个表不是原始表——前面提到过，Featureform 会在 ClickHouse 里做一份不可变副本，所以这里是一个带版本号的特定表名。创建完成后，我们把转换结果转成 data frame 并画出结果。

![class_split.png](https://clickhouse.com/uploads/class_split_aefdab4c89.png)

这份数据集是均衡的（50% 欺诈、50% 非欺诈）。这大大简化了后续训练，但也让人怀疑它是不是人造数据。这大概也是原始 notebook 里宣传的高准确率的重要来源。

> 以原始数据为原料，这些数据随后被转换成包含特征集与标签集的数据集，用于供给与训练机器学习模型。这些转换既可以直接作用于原始数据集，也可以串联起来作用在其他已经转换过的数据集上。要理解的关键一点是：Featureform 并不自己执行数据转换，它是编排 ClickHouse 去执行转换。转换结果同样会以带版本的表形式存放在 ClickHouse 中，方便后续快速取用——这个过程称为物化（materialization）。

类似地，在初次探索数据时，用户常用 data frame 的 `describe` 方法了解各列的属性。

```python
data.describe()
```

这需要为数据集里的每一列计算若干统计量。麻烦的是，对应的 SQL 相当复杂，因为它用到了[动态列选择](https://clickhouse.com/videos/sql-dynamic-column-selection-in-clickhouse)。

```python
import re
@clickhouse.sql_transformation(inputs=[creditcard])
def describe_creditcard(creditcard):
    return "SELECT * APPLY count, * APPLY avg, * APPLY std, * APPLY x -> (quantiles(0.25)(x)[1]), * APPLY x -> (quantiles(0.5)(x)[1]), * APPLY x -> (quantiles(0.75)(x)[1]), * APPLY min, * APPLY max FROM {{creditcard}}"

df = client.dataframe(describe_creditcard, limit=1)
df_melted = df.melt()
df_melted['Var'] = df_melted['variable'].apply(lambda x: re.search(r"\((\w*)\)", x).group(1))
df_melted['Statistic'] = df_melted['variable'].apply(
    lambda x: re.search(r"(.*)\(\w*\)", x).group(1).replace('arrayElement(', ''))
df_melted.pivot(index='Statistic', columns='Var', values='value').reset_index()
```

![dataframe_ch_describe.png](https://clickhouse.com/uploads/dataframe_ch_describe_0b4bfe930e.png)

> 在 Featureform 集成的后续版本中，我们希望能把这层复杂度从用户面前抽掉。理想情况下，`describe()` 应该替用户构造所需的 ClickHouse 查询并透明地执行。敬请期待。

最终的 notebook 用户可以在 [Featureform 示例仓库](https://github.com/featureform/featureform/blob/main/notebooks/Fraud_Detection_with_ClickHouse.ipynb)里找到，其中包含一系列用于分析数据的 transformation。它们复现了原始 notebook 作者直接用 pandas 完成的工作。下面挑几个比较有意思的转换讲一下。

相关矩阵可以帮助我们理解数据集中变量/列之间的线性关系。在 pandas 里，这是对 data frame 调一次 `corr`。在非常大的数据集上，这个操作的计算代价相当高。在 SQL 里，这需要用 ClickHouse 的 `corrMatrix` 函数。下面这个 transformation 会把结果转置成流行的 [Seaborn 可视化库](https://seaborn.pydata.org/)所期望的格式。

```python
@clickhouse.sql_transformation(inputs=[creditcard])
def credit_correlation_matrix(creditcard):
    return """WITH matrix AS
    (
        SELECT arrayJoin(arrayMap(row -> arrayMap(col -> round(col, 3), row),
               corrMatrix(id, V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12, V13, V14,
               V15, V16, V17, V18, V19, V20, V21, V22, V23, V24, V25, V26, V27, V28, Amount, Class))) AS matrix
        FROM {{creditcard}}
    )
    SELECT
        matrix[1] AS id, matrix[2] AS V1, matrix[3] AS V2,  matrix[4] AS V3, matrix[5] AS V4,
        matrix[6] AS V5,  matrix[7] AS V6, matrix[8] AS V7, matrix[9] AS V8, matrix[10] AS V9,
        matrix[11] AS V10, matrix[12] AS V11, matrix[13] AS V12, matrix[14] AS V13,
        matrix[15] AS V14, matrix[16] AS V15, matrix[17] AS V16, matrix[18] AS V17,
        matrix[19] AS V18, matrix[20] AS V19, matrix[21] AS V20,  matrix[22] AS V21,
        matrix[23] AS V22, matrix[24] AS V23, matrix[25] AS V24, matrix[26] AS V25,
        matrix[27] AS V26, matrix[28] AS V27, matrix[29] AS V28, matrix[30] AS Amount,
        matrix[31] AS Class
    FROM matrix"""

client.dataframe(credit_correlation_matrix)
paper = plt.figure(figsize=[20, 10])
sns.heatmap(client.dataframe(credit_correlation_matrix, limit=100), cmap='crest', annot=True)
plt.show()
```

![corr_matrix.png](https://clickhouse.com/uploads/corr_matrix_81aee35d84.png)

由此我们可以得出与原始 notebook 相同的观察，即有几个特征/列高度相关。

* V17 与 V18
* V16 与 V17
* V16 与 V18
* V14 与 V4 负相关
* V12 与 V10、V11 也呈负相关。
* V11 与 V10 负相关，与 V4 正相关。
* V3 与 V10、V12 正相关。
* V9 与 V10 也呈正相关。
* 若干特征与目标类别变量表现出强相关。

逻辑回归假设自变量之间不存在完全的多重共线性。因此在训练之前，我们可能想去掉一些强相关的特征及其对应的列。

> 通常我们会用这里的结果来识别冗余特征。两个特征之间高度相关，意味着它们传达的信息可能相似，其中一个可以在不显著损失预测能力的前提下移除。此外，与目标变量的相关性可以指出哪些特征最相关。不过，原始 notebook 没做这件事也拿到了不错的结果。

虽然大多数 `V*` 特征都在同一量级范围内，但从之前的 `.describe()` 可以看出 `Amount` 的量纲不同。用一个简单的箱线图可以确认。

```python
@clickhouse.sql_transformation(inputs=[creditcard])
def amountQuantitles(creditcard):
    return "SELECT arrayJoin(quantiles(0, 0.25, 0.5, 0.75, 1.)(Amount)) AS Amount FROM {{creditcard}}"
client.dataframe(amountQuantitles).plot.box()
```

这证实了在任何回归模型里使用这些值之前，我们需要对它们做缩放。

![box_plot.png](https://clickhouse.com/uploads/box_plot_12ba399aa2.png)

决策树能处理缺失值，而逻辑回归在拟合过程中本质上无法直接处理缺失数据。虽然有不少处理技巧，但我们还是应该先确认是否真的需要。另外，识别重复值也有帮助。这两件事都能用两个简单的 transformation 搞定。

```python
@clickhouse.sql_transformation(inputs=[creditcard])
def anynull_creditcard(creditcard):
    return "SELECT * APPLY x -> sum(if(x IS NULL, 1, 0)) FROM {{creditcard}}"

client.dataframe(anynull_creditcard, limit=1).melt()

@clickhouse.sql_transformation(inputs=[creditcard])
def credit_duplicates(creditcard):
    return "SELECT *, count() AS cnt FROM {{creditcard}} GROUP BY * HAVING cnt > 1"

client.dataframe(credit_duplicates, limit=1)
```

结果这里就不列了（一堆无聊的 0 和空表！），总之我们的数据里既没有重复值也没有缺失值。

## 缩放数值

在尝试训练逻辑回归模型之前，特征缩放是重要的一步。逻辑回归用梯度下降来优化模型的代价函数。当各特征处于不同量纲时，这种失衡会导致收敛缓慢，因为学习算法在某些方向上步子小、在另一些方向上步子大，可能来回震荡，或者走一条更长的路径才能到达极小值。

原始 notebook 用 Scikit Learn 里的 [StandardScaler](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html) 对全部列做了缩放。我们再用一个 transformation 复现一下。

```python
@clickhouse.sql_transformation(inputs=[creditcard])
def scaled_credit_cards(creditcard):
    column_averages = ', '.join([f'avg(V{i})' for i in range(1, 29)])
    column_std_deviations = ', '.join([f'stddevPop(V{i})' for i in range(1, 29)])
    columns_scaled = ', '.join(f'(V{i} - avgs[{i}]) / stds[{i}] AS V{i}' for i in range(1,29))
    return f"WITH ( SELECT [{column_averages}, avg(Amount)] FROM {{{{creditcard}}}} ) AS avgs, (SELECT [{column_std_deviations}, stddevPop(Amount)] FROM {{{{creditcard}}}}) AS stds SELECT id, { columns_scaled }, (Amount - avgs[29])/stds[29] AS Amount, Class FROM {{{{creditcard}}}}"

client.apply()
```

这里我们先算出每一列的平均值和标准差，然后计算并返回 `value - avg/std.deviation`，从而复现 StandardScaler 的行为。

这个 transformation 的结果就是数据的一个版本，以表的形式存放在 ClickHouse 中，可供我们训练模型使用。

## 模型训练

数据缩放好了，可以训练第一个模型了。把 ClickHouse 作为训练数据源的好处之一，是它能够快速聚合和转换数据。Featureform 会把这些转换物化，存成一张新表以便快速迭代和复用。我们这里的转换非常简单——只是一个标量函数，但它同样可以是对几万亿行做 `GROUP BY`、返回几千行结果的查询。

在这个角色里，ClickHouse 就充当了供给数据的离线存储。

第一步，我们需要定义一个实体。按前面的描述，实体由一组特征加一个类别构成。在 Featureform 里很简单：

```python
@ff.entity
class Transaction:
    # Register multiple columns from a dataset as features
    transaction_features = ff.MultiFeature(
        scaled_credit_cards,
        client.dataframe(scaled_credit_cards, limit=10),
        include_columns=[f"V{i}" for i in range(1, 29)] + ["Amount"],
        entity_column="id",
        exclude_columns=["Class"],
    )
    fraud = ff.Label(
        scaled_credit_cards[["id", "Class"]], type=ff.Bool,
    )
```

注意我们需要指定实体标识符（`id` 列），并把之前创建的 transformation `scaled_credit_cards` 作为数据源。如你所料，因为 `Class` 是目标标签，我们把它从特征里排除，并相应地指定。

实体定义好之后，就可以注册训练集了。这里的术语可能有点绕，因为它同时包含训练集和测试集。目前我们先跳过验证集，因为我们既没有做超参数调优，也没打算找出最优算法。

```python
fraud_training_set = ff.register_training_set(
    "fraud_training_set",
    label=Transaction.fraud,
    features=Transaction.transaction_features,
)
client.apply()
```

和往常一样，资源是惰性求值的，所以我们显式调用 `apply`。这会创建训练集，同样是以带版本的表形式存在 ClickHouse 中，只通过 Featureform 的 API 暴露。

> 底层实现里，每个特征都由自己的一张表表示。这样新实体就能由特征组合而成。在我们的简单示例里这可能没必要，但它解锁了协作与复用，后文会讨论。

「训练集」就绪后，我们需要把它切成训练集和验证集。对 Featureform 来说这是一次调用，只需指定切分比例。这里用经典的 80/20 切分。

```python
# fetch the training set through the FF client
ds = client.training_set(fraud_training_set)
# split our training set ino a train and test set
train, test = ds.train_test_split(test_size=0.2, train_size=0.8, shuffle=True, random_state=3, batch_size=1000)
```

`shuffle` 确保 ClickHouse 以随机顺序返回数据（考虑到下面训练方式，这很有用）。我们还用 `random_state` 作为随机化的种子，这样多次运行 notebook 时数据返回的顺序保持一致。

此时我们完全可以把 `train` 整个读进内存的 data frame 里训练模型。但为了演示如何处理大于本地内存的数据集，我们采用迭代消费数据的方式。

这就要求我们偏离原始 notebook，改用增量训练——具体来说，用 [带 log_loss 函数的随机梯度下降（SGD）算法](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.SGDClassifier.html) 训练一个逻辑回归模型。

```python
clf = SGDClassifier(loss='log_loss')
for features, label in train:
    clf.partial_fit(features, label, classes=[True,False])
```

我们的 Featureform 训练数据集可以被高效迭代，每批给出先前设定的 1000 行。用这些批次对回归模型做部分、增量的拟合。

训练完成后（视资源不同，可能只需几秒），我们就能用测试数据集评估模型。为简洁起见，这里跳过在训练集上的性能评估。

```python
from sklearn.metrics import confusion_matrix
def model_eval(actual, predicted):
    acc_score = accuracy_score(actual, predicted)
    conf_matrix = confusion_matrix(actual, predicted)
    clas_rep = classification_report(actual, predicted)
    print('Model Accuracy is: ', round(acc_score, 2))
    print(conf_matrix)
    print(clas_rep)

def plot_confusion_matrix(cm, classes=None, title='Confusion matrix'):
    """Plots a confusion matrix."""
    if classes is not None:
        sns.heatmap(cm, xticklabels=classes, yticklabels=classes, vmin=0., vmax=1., annot=True)
    else:
        sns.heatmap(cm, vmin=0., vmax=1.)
    plt.title(title)
    plt.ylabel('True label')
    plt.xlabel('Predicted label')

# Make a test prediction
pred_test= np.array([])
label_test = np.array([])
for features, label in test:
    batch_pred = np.array(clf.predict(features))
    pred_test = np.concatenate([pred_test, batch_pred])
    label_test = np.concatenate([label_test, np.array(label)])
model_eval(label_test, pred_test)
cm = confusion_matrix(label_test, pred_test)
plot_confusion_matrix(cm, classes=[True, False], title='')
```

这里定义的方法只负责给出模型准确率指标并绘制混淆矩阵。注意我们是用 `test` 的迭代器分批做预测，收集起来之后再计算准确率、画混淆矩阵。

```text
Model Accuracy is:  0.96
[[55024  1825]
 [ 2358 54519]]
              precision    recall  f1-score   support

         0.0       0.96      0.97      0.96     56849
         1.0       0.97      0.96      0.96     56877

    accuracy                           0.96    113726
   macro avg       0.96      0.96      0.96    113726
weighted avg       0.96      0.96      0.96    113726
```

![sgd_confusion.png](https://clickhouse.com/uploads/sgd_confusion_04a440e303.png)

没有做任何调优的情况下，96% 的准确率相当不错。原始 notebook 走得更远，先训练决策树和随机森林分类器，最后用了 [xgboost](https://xgboost.readthedocs.io/en/stable/) 方案。由于随机森林在这里表现最好，在测试集和训练集上都宣称 100% 准确率，我们想着用增量方式复现一下。

延续在线学习方法的思路，我们通过 [River 库](https://riverml.xyz/dev/)使用 [Hoeffding Adaptive Tree 分类器](https://riverml.xyz/dev/api/tree/HoeffdingAdaptiveTreeClassifier/)。这个算法基于 [Hoeffding Adaptive Tree 算法](https://link.springer.com/chapter/10.1007/978-3-642-03915-7_22)，是决策树的一种形式，它用 Hoeffding 界来决定在多大置信度下分裂一个节点所需的最少样本数，从而确保所选分裂接近在无限数据下能做出的最优分裂。这个方法让树能在数据流式到达时生长并适应变化的数据分布。随着数据流动，算法持续评估其分裂（节点）的表现，并能用新的分支替换表现差的旧分支。

用 Featureform API 训练这个模型，与之前的 SGD 示例非常相似。

```python
from river import tree
from river import metrics

ds = client.training_set(fraud_training_set)
train, test = ds.train_test_split(test_size=0.2, train_size=0.8, shuffle=True, random_state=3, batch_size=1000)

# Initialize the HoeffdingAdaptiveTreeClassifier
model = tree.HoeffdingAdaptiveTreeClassifier()
# we need to pivot into [({"feature1": value1, "feature2": value2}, label), ...] for the model
feature_names = [t.name for t in Transaction.transaction_features]
n = 0
for features, label in train:
    # Update the model with the current instance
    for i, feature in enumerate(features):
        feature_dict = dict(zip(feature_names, feature))
        model.learn_one(feature_dict, label[i])
        n += 1
    print(f'{n} processed')
```

这个模型在我们 2023 款的 Macbook 上训练大约需要 10 分钟。训练完成后，我们评估模型表现：

```python
predicted_labels = []
actual_labels = []

for features, label in test:
    for i, feature in enumerate(features):
        feature_dict = dict(zip(feature_names, feature))
        predicted_labels.append(model.predict_one(feature_dict))
        actual_labels.append(label[i])

# Evaluate the model
model_eval(actual_labels, predicted_labels)

# Plot the confusion matrix
cm = confusion_matrix(actual_labels, predicted_labels)
plot_confusion_matrix(cm)
```

```text
Model Accuracy is:  0.98
[[55715  1067]
 [ 1234 55710]]
              precision    recall  f1-score   support

           0       0.98      0.98      0.98     56782
           1       0.98      0.98      0.98     56944

    accuracy                           0.98    113726
   macro avg       0.98      0.98      0.98    113726
weighted avg       0.98      0.98      0.98    113726
```

![confusion_matrix_decision.png](https://clickhouse.com/uploads/confusion_matrix_decision_f9ffdda5ef.png)

所以质量可能不完全是 100%，但我们用在线学习方法拿到了与原始 notebook 相当的表现。这是对问题非常过于简化的处理方式，而且我们确实受益于数据本身是干净的（或者说是人造的？）。我们大概也更希望模型把重点放在最小化假阴性上（上面混淆矩阵里约 50 万中的 1 千）。进一步的模型优化就留给读者当练习了，也欢迎对我们的尝试提出批评！

## 共享与版本管理

上面这一切看起来可能只是又一个在 ClickHouse 上包了层简单抽象的 notebook。然而在底层，Featureform 管理着状态的创建和版本管理。当前状态可以在用户界面（[http://localhost](http://localhost)）里看到，它展示了系统中追踪的特征、实体、标签和训练集。

![sharing_versioning.png](https://clickhouse.com/uploads/sharing_versioning_94a784e612.png)

这个状态能经受住 notebook 重启（由 Featureform 持久化在本地数据库中），但更重要的是，它让这些对象可以被其他数据科学家和数据工程师使用。比如上面的特征，可以被另一位工程师用来组合出一个不同的实体，而这个实体又能继续被共享。所有这些都是通过上面的 Python API 实现的，它提供这些对象并支撑协作。

> 如果你想进一步探索 Featureform，我们建议先熟悉[它提供的抽象](https://docs.featureform.com/abstractions/abstractions)。我们也只探索了特征和实体在 ClickHouse 中物化为表（或视图）的情况。当批处理不合适时，Featureform 还提供了一些其他功能，包括[按需特征（on-demand features）](https://docs.featureform.com/getting-started/on-demand-features-request-time)和[流式能力](https://docs.featureform.com/getting-started/streaming-features)。

整篇博客里我们多次提到 Featureform 中的对象是带版本的，却没有明说怎么做到的。Featureform 用一种叫 **variant** 的机制来给数据源、转换、特征、标签和训练集做版本。这些资源默认都是不可变的，确保你可以放心使用别人创建的版本化资源，而不必担心上游改动把它们搞坏。

每个资源都有一个 variant 参数，可以手动配置也可以自动生成。考虑到特征的后续 variant 未必比早前的好（很遗憾，机器学习并不是一条线性上升的改进之路），这里更倾向于用「variant」而不是「version」这个说法（[原文链接](https://docs.featureform.com/concepts/versioning-and-variants#setting-all-variants-in-a-run)）。在我们的示例里，只依赖了自动版本管理。假如我们改动了流程中的任何资源（比如改变实体所用的特征），就会为该资源创建一个新 variant，并触发所有依赖资源的重建。这种血缘追踪[需要用到有向无环图（DAG）](https://docs.featureform.com/concepts/immutability-lineage-and-dags)，采用的技术与 dbt 之类用户可能熟悉的工具类似。

## 结语

本文探索了如何把 ClickHouse 作为 feature store 来用，借助 Featureform 训练机器学习模型。在这个角色里，ClickHouse 同时充当转换引擎和离线存储。我们只用 SQL 就对一份欺诈数据集完成了转换和缩放，并用得到的数据增量训练了逻辑回归与决策树模型，用来预测交易是否欺诈。在此过程中我们也谈到，用 SQL 数据库配合 feature store 能让特征工程走向协作式，提升特征的可用性，进而缩短模型迭代时间。后续文章里，我们会探讨如何把这个模型推向生产，并与 AWS SageMaker 之类的工具集成来做模型训练。

## 总结

- **两个角色，一份数据**：ClickHouse 同时做 transformation engine 和 offline store，转换结果用 `INSERT INTO SELECT` 或视图就地落表，避免数据在数据库与外部计算框架之间来回搬运。
- **SQL 足够表达特征工程**：`APPLY` 动态列变换可以一次算出全表的 count/avg/std/quantiles/min/max，`corrMatrix` 直接给相关矩阵，`quantiles` 给箱线图所需的四分位——这些在 pandas 里都是全量加载内存的操作。
- **增量训练是处理超内存数据集的关键**：`train_test_split` 的 `batch_size` 配合 `SGDClassifier.partial_fit` 或 River 的 `learn_one`，可以边取数边训练，无需把全部样本载入内存。本例中逻辑回归 0.96、Hoeffding 树 0.98。
- **样本均衡会虚高指标**：这份数据集恰好 50/50 均衡（作者也怀疑是人为生成），这是原始 notebook 能宣称 100% 准确率的重要原因；真实场景里应先画类别分布再谈准确率。
- **variant 而非 version**：Featureform 用不可变资源 + DAG 血缘做版本管理，改上游会触发下游重建，语义上更接近「快照」而不是「升级」，这也是它敢用 variant 这个词的原因。
- **边界**：本文只覆盖离线训练，在线存储（低延迟特征服务）与生产化部署（如 SageMaker 集成）留给了后续文章。
