# 用 ClickHouse 搭建一套产品分析方案

> 原文标题：Building a product analytics solution with ClickHouse
> 原文链接：https://clickhouse.com/blog/building-product-analytics-with-clickhouse
> 发布日期：2024-12-05
> 原文作者：Chloé Carasso

---

## 核心要点

- ClickHouse 官方的内部产品分析平台 **Galaxy** 跑在单张表上，规模约 **200 亿事件、14 TB 数据**，稳定运行近两年，压缩率至少 **14x**。
- 架构上刻意避免 `JOIN`：所有事件写进一张稀疏宽表 `galaxy.forensics`，查询主要用「过滤 + 聚合」，在 TB 级数据上做到亚秒响应。
- 常用查询（注册、建服务、付费转化、页面浏览）用**增量物化视图**固化成列更少、主键更贴访问模式的目标表，几十条查询覆盖了 90% 以上的分析需求。
- 要在多数查询里过滤或分组的列必须做成**顶层列**，不要塞进 `payload` 这个 JSON 字符串列，否则语法和性能双输。
- 客户端事件先经过 **proxy 层**：限流、校验 schema、攒批，再写入 ClickHouse；噪声数据用轻量 `DELETE` 定期清理。
- 转化分析的关键是 `windowFunnel`（7 天窗口）与窗口函数，把「注册 → 建组织 → 进 onboarding → 建服务 → 建实例」串成漏斗。

## 导读

这不是一篇 ClickHouse 功能宣讲，而是一份「用 ClickHouse 自己搭产品分析」的完整工程笔记：表怎么设计、事件怎么采、常用查询怎么写、外部数据（计费、GA4、CRM）怎么拼进来。主角是 ClickHouse 内部的产品分析平台 Galaxy，20 亿事件、14 TB 规模，跑在单表 + 物化视图的组合上。文章最有价值的部分是后半段的真实 SQL——cohort 划分、acquisition/activation/conversion 的时间差分位数、用户路径漏斗、流失率、与 GA 数据关联、A/B 实验分组，全部是可抄的写法。读完你应该能判断：自己的场景该自建还是买现成产品，以及自建时表结构该从哪里开始。

---

## 引言

ClickHouse 这个名字来自「Clickstream」（点击流）与「Data Warehouse」（数据仓库）的组合，正好概括了它最初被设计出来的用途：记录来自全互联网用户的每一次点击。尽管如今 ClickHouse 的应用场景已相当多样化，它在「基于 Web 事件采集做分析」这件事上依然极受欢迎。产品分析（Product Analytics）正是这一用途的自然延伸，聚焦于追踪和分析用户如何与产品交互，从而获得关于用户行为、参与度与满意度的洞察。

本文会带你用 ClickHouse 搭一套强大的产品分析方案，分享关于核心数据 schema 的思考、产品经理与增长营销人员依赖的典型工作流，以及提取关键指标的关键查询。这份指南来自我们开发和运营自家产品分析平台 Galaxy 的经验——该平台已稳定运行近两年，持续提供可执行的洞察。

> Galaxy 拥有超过 200 亿事件、14 TB 数据，让我们能够定量评估每一个设计与产品决策带来的影响。平台支持 A/B 测试与常见用户工作流的度量，使我们能持续改进 ClickHouse Cloud 的使用体验。

## 什么是产品分析？

产品分析是收集、分析并解读「用户如何与产品交互」这一数据的实践。它超出了许多人通过 Google Analytics 这类工具熟悉的基础 Web 分析，聚焦产品内部用户的操作、模式与行为，以挖掘能指导决策的洞察。

产品分析帮助回答一些关键问题：哪些动作与更高的参与度或流失率相关？用户在工作流的哪一步遇到摩擦？用户是如何在功能之间穿梭的？通过点击等事件追踪并分析功能使用情况，产品团队能更好地理解用户需求、改善体验、优化转化率与留存率这类关键指标。这个持续的反馈闭环对产品经理和增长营销人员极有价值，因为它让他们能基于数据做出调整，从而推动产品采用、参与度与整体满意度。

## 为什么产品分析选 ClickHouse？

与 Web 分析类似，产品分析处理的是海量由用户操作（点击、滑动、应用内交互）产生的[事件驱动数据](https://clickhouse.com/resources/engineering/what-is-time-series-database)。产品经理与增长营销人员随后针对这些数据提出的问题往往既与时间相关又复杂，比如分析一段时间的模式：用户在注册流程的哪一步停止使用产品、哪种使用模式预示更高的客户生命周期价值、产品的哪些部分可能需要更多引导或值得重设计。

这样的访问模式要求一个高性能的数据存储，能应对高速事件摄入、复杂查询与高并发，因此 ClickHouse 是理想选择。它的列式存储、实时数据摄入能力，以及处理海量数据集的效率，让产品团队能及时获得关于用户行为的可执行洞察。更重要的是，用户只要写 SQL，就能问出几乎任何想象得到的问题！

此外，ClickHouse 面向列的设计，加上插入时数据即被排序，让它能获得很高的压缩率——在多数文本格式上 15x 并不罕见。这种压缩能力对于「以低成本、高保真地存下每一次交互」至关重要，使得用户可以保留丰富数据且不设保留期上限，而不必担心存储成本。这反过来换来了灵活性：用户不需要事先想清楚所有要问的问题，而可以把所有数据先存下来，日后再用来回答当初没预料到的问题。

> 在我们自己的 Galaxy 环境中，我们实现了至少 14x 的压缩率，这让保留大规模历史数据、支持深度的回溯分析成为可能。

ClickHouse 高性能的聚合能力让用户能实时回答复杂问题，显著提升产品经理的生产力——他们不再需要等上几分钟才能拿到查询结果。举个例子，想象一下能在不到一秒内算出你的获客、激活与转化率随时间的变化。

这种响应速度让团队愿意探索更多问题，培养出好奇与深入洞察的文化。随着数据被摄入，实时追踪产品变更带来的影响，对我们自己的产品经理极有价值，让他们能快速对功能做 A/B 测试并评估其对关键漏斗指标的影响。这种敏捷性确保带来正向影响的功能被保留，而不达预期的功能能被迅速调整或回滚。

### 自建还是采购

鉴于 ClickHouse 在处理产品分析负载上的优势，许多产品分析方案（例如 [PostHog](https://clickhouse.com/blog/london-meetup-report-scaling-analytics-with-posthog-and-introducing-housewatch)）把 ClickHouse 作为主数据存储与分析引擎，这并不令人意外。但这带来一个重要问题：你应该在 ClickHouse 之上自建一套方案，还是直接用 PostHog 这类开箱即用的产品？

这个选择取决于几个因素：你对事件采集灵活性的需求、团队对 SQL 的熟悉程度，以及你希望把产品分析数据与其他数据源关联到什么程度。

以我们自己的情况为例：

1. **事件采集的控制权**：我们需要对采集哪些事件有精确控制，让开发者决定发什么事件、什么时候发。为此我们开发了自定义 SDK，让开发者能完全自主地在代码里埋点。
2. **SQL 熟练度**：我们的主要用户（包括产品经理与增长营销人员）对 SQL 非常熟练，能直接探索数据并按需编写自定义查询。
3. **跨数据源关联**：[我们的数据仓库由 ClickHouse 驱动](https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse-part-2)，汇聚了来自 Salesforce、Google Analytics、计费与计量系统的数据。此外，我们[面向 ClickHouse Cloud 的可观测性方案](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog)（处理日志、指标与链路）同样依赖 ClickHouse。把产品分析与这些数据集打通，让我们能回答复杂的跨职能问题。例如，我们可以分析客户流失是否与 ClickHouse Cloud 集群中的错误相关（产品分析 + 可观测性），或者追踪不同客户群体的花费（产品分析 + 计费）。
4. **成本**——我们既要无限保留，又要能以固定成本发出无限次查询，而且不对开发者发送什么数据设限制。

基于这些理由，我们确信自建方案是正确的选择。无论你决定自建还是采购，下面的内容对理解「如何设计与运营一套由 ClickHouse 驱动的产品分析方案」都会有帮助。

## 反范式的事件表

作为列式数据库，ClickHouse 针对「单表、行数极多、列数适中（上百列也没问题）」的场景做了优化。虽然[JOIN 是被完整支持的](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part1)，但产品分析产生的事件数量通常意味着用户最好避开 JOIN 带来的查询时间开销，改用一张稀疏的大宽表。幸运的是，这种稀疏——同张表里存多种事件类型，某些事件只用其中一部分列——对 ClickHouse 的开销很小，因为值是被排序并压缩的。连续的空值序列压缩效果极好，加上下图所示的稀疏序列化等技术，读取所需的 I/O 也随之减少，于是查询依然很快。

![json_dense.png](https://clickhouse.com/uploads/json_dense_66c9011c30.png)

_对于含稀疏值的①列 s，ClickHouse 只把非默认值写入②磁盘上的列文件，并另写③一个文件，其中存放非默认值偏移的稀疏编码：对每个非默认值，记录紧邻其前有多少个默认值。查询时，根据这个编码在内存中构造出④带直接偏移的表示。稀疏编码的磁盘变体存放的是带重复值的数据。_

通过避免 JOIN、主要用「带过滤的聚合」来回答查询，用户可以在 TB 规模上获得亚秒级查询性能。正因如此，我们自己的产品分析实现把所有事件都收进一张表。

### 起步 schema

Galaxy 目前使用的 schema 如下：

```sql
CREATE TABLE galaxy.forensics
(
	`created_at` DateTime('UTC') DEFAULT now(),
	`environment` LowCardinality(String),
	`session_id` String,
	`request_id` String,
	`client_ip` IPv4,
	`org_id` UUID,
	`user_id` String,
	`namespace` String,
	`component` String,
	`event` String,
	`interaction` LowCardinality(String),
	`payload` String,
	`message` String
)
ENGINE = MergeTree
ORDER BY created_at
```

这个 schema 里有些元素是 Galaxy 特有的，有些则可以复用。具体来说：

* **`created_at`**——事件发生的时间。它是多数查询的过滤条件，因此成为主键（见下文）
* **`environment`**——dev/staging/production，用来区分来自各环境的事件。
* **`session_id`**——按用户会话生成。我们生成这个 guid 并存在浏览器 session storage 里。注意这意味着它对同一用户在不同标签页或浏览器重启后并不一致——我们关心的是度量会话内的行为。这是我们事件采集库的实现细节（见下文）。`user_id` 与 `org_id` 两列则允许我们跨会话聚合。
* **`request_id`**——某个请求的唯一标识。我们主要用它把请求与服务端日志关联起来。
* **`client_ip`**——发起请求的客户端 IP。
* **`user_id`**——已登录用户的 id
* **`namespace`**——事件层级的第一层。它既表示事件来自哪个应用，也表示具体的视图，例如计费页面。
* **`component`**——页面上产生事件的组件，例如填写用户信息的表单。
* **`event`**——具体事件。粒度各有不同。对于预期不太重要的动作，通用事件可能是 `click`、`blur`、`close`。对于我们需要重点追踪的动作，我们使用保真度更高的事件，例如 `serviceSelection`。
* **`interaction`**——事件是由用户直接交互（`click`）产生，还是由用户交互间接触发（`triggered`）。举例来说，假设点击某个按钮会导致用户详情面板打开。按钮本身会关联一个 `interaction` 为 `click` 的事件，而另有一个独立的 `user_details_panel_open` 事件，其 `interaction` 值为 `triggered`。
* **`payload`**——一个 JSON 字符串，存事件附带的任意数据。其中包含 Google Analytics ID、来源国家、页面路径等字段。

以下是 ClickHouse 特有的：

* **`org_id`**——ClickHouse Cloud 特有*，这一列记录请求关联的组织。可以把它看作账号 ID，我们后面会经常用它来关联 cohort 指标。

从上面能得到的关键经验是：用户应当确保在大多数查询中被过滤的列（例如用来划分 cohort 的列）是顶层列，而不是 `payload` 的一部分。后者用于任意事件数据，查询起来（无论语法还是性能）都更低效，下文会展示这一点。另一个重要观察是：一次用户交互可能产生不止一个事件——一个对应最初的点击交互，多个对应由此触发的事件（例如对话框渲染）。

### 用主键加速查询

我们的产品分析查询大多是时间相关的，且多数查询针对最近的数据。为此，我们的 `forensics` 表使用 `created_at` 作为主键。用户应根据自己的访问模式，参照[最佳实践](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)做调整。总的来说，我们推荐把经常用于过滤的列放进主键，比如时间列或标识符列。

### 用物化视图服务常见访问模式

产品分析的特征之一是访问模式相当可预测。我们的情况就是如此：几十条查询构成了 90% 以上的分析量。虽然也会做临时探索，但这些「常用」查询是我们周期性报表与产品复盘的基石。

因此，我们大量利用 ClickHouse 的增量物化视图来优化这些常用查询。多数情况下，它们只是简单查询：从主表 `forensics` 中过滤插入的事件，把结果送到一张新的目标表。这张目标表只含部分列与部分行，其主键与二级索引针对后续查询做了优化。

![Blog_ProductAnalytics_202411_V1.0-01.png](https://clickhouse.com/uploads/Blog_Product_Analytics_202411_V1_0_01_d4703bc148.png)

一个简单例子是 `prod_pageviews_mv`，它为页面浏览事件捕获一部分列：

```sql
CREATE TABLE galaxy.prod_pageloads
(
	`created_at` DateTime('UTC'),
	`session_id` String,
	`user_id` String,
	`server_ip` String,
	`page` String,
	`payload` String
)
ENGINE = MergeTree
ORDER BY page
SETTINGS index_granularity = 8192

CREATE MATERIALIZED VIEW galaxy.prod_pageloads_mv TO galaxy.prod_pageloads AS
SELECT
	created_at,
	session_id,
	user_id,
	server_ip,
	extract(JSON_VALUE(payload, '$.properties.page'), '^([^?]+)') AS page,
	payload
FROM raw_galaxy.prod_forensics
WHERE event = 'pageLoad'
```

这张更小的表又被用来加速需要分析页面加载的查询，例如登录与注册。

```sql
SELECT
    created_at AS pageload_created_at,
    decodeURLComponent(extractURLParameter(JSONExtractString(payload, 'properties', 'page', 'origPath'))) AS originalPath,
    decodeURLComponent(extractURLParameter(JSONExtractRaw(payload, 'properties'), 'pagePath')) AS pagePath,
    extractURLParameter(JSONExtractRaw(payload, 'properties'), 'loc') AS loc,
    extractURLParameter(JSONExtractRaw(payload, 'properties'), 'glxid') AS session,
    session_id,
    JSONExtractString(payload, 'country') AS country,
    payload,
    ROW_NUMBER() OVER (PARTITION BY extractURLParameter(JSONExtractString(payload, 'properties', 'page'), 'glxid') ORDER BY created_at DESC) AS rnk
FROM raw_galaxy.prod_pageloads
WHERE page IN ('https://clickhouse.cloud/signUp', 'https://clickhouse.cloud/signIn')
```

{{< figure src="/images/posts/clickhouse/blog-0143-building-product-analytics-with-clickhouse/01-flow.svg" caption="一条事件写入 `forensics` 后，各增量物化视图按各自的 `WHERE` 条件分流，落到列更少、主键更贴查询的目标表。" >}}

## 客户端库与数据摄入

为了采集事件，我们实现了一个简单的 SDK，确保事件采集保持一致，并且能轻松加到任何新的 UI 页面或组件上。这个 SDK 设计目标是让事件采集尽可能简单，确保事件符合 schema，同时允许用户附带任意 JSON payload。

最简单的埋点形式是在页面级别，任何 blur、focus 或 load 事件都会被自动捕获。这需要的埋点极少，例如：

```js
import { useGalaxyOnPage } from '../lib/galaxy/galaxy'
export default function HomePage({
  hero,
  seo,
  footerData,
  headerData,
  customerStories,
  platforms
}: HomePageProps) {
  useGalaxyOnPage('homePage')
```

`useGalaxyOnPage` 函数封装了更具体的 `useGalaxyOnLoad`、`useGalaxyOnBlur` 与 `useGalaxyOnFocus` 函数，分别捕获 javascript 的 load、focus 或 blur 事件。这些函数可以单独使用，用于不需要捕获页面全部事件的场景，例如只捕获 load。

```js
export const useGalaxyOnPage = (
  prefix: string,
  depsArray: Array<unknown> = []
): void => {
  useGalaxyOnLoad(`${prefix}.window.load`)
  useGalaxyOnBlur(`${prefix}.window.blur`, depsArray)
  useGalaxyOnFocus(`${prefix}.window.focus`, depsArray)
}
```

在需要对点击事件做更精细采集的场景，SDK 提供 `useGalaxyOnClick` 函数。该函数接收一个完全限定的事件名，格式为 `<namespace>.<component>.<event_name>`（与上面页面级事件的构造方式一致）。
注意事件不会立即发送到 Galaxy 后端，而是先在浏览器中缓冲，周期性刷出，以获得更高效的传输。

最后，我们还重载了 console 函数，确保任何 console 调用（`log`、`error`、`warn`、`debug`、`info`）都会被作为 Galaxy 事件捕获。

### 处理噪声数据

任何 Web 或产品分析方案都难免遇到攻击者注入噪声数据，因为浏览器本身就在往外发事件。

在 Galaxy 里我们的应对是：所有写入都强制走一个 proxy 层。这一层做严格的限流、校验事件是否合乎 schema，并做缓冲，使 ClickHouse 收到的写入是大小合理的批次。

![galaxy_proxy.png](https://clickhouse.com/uploads/galaxy_proxy_afc375338a.png)

即便如此，我们也接受仍会有噪声数据被写入——这些攻击者可能是做道德漏洞赏金的，也可能是恶意的。两种情况下这类数据通常都容易识别，可以用[轻量 DELETE](https://clickhouse.com/docs/en/guides/developer/lightweight-delete) 定期清除，并把常见模式加进上游的过滤规则。

## 整合其他数据集

产品自身的页面事件固然有价值，但仅靠它往往不足以得出可执行的洞察。典型的用户行为可以被识别出来，但要真正评估这些行为是否对业务有利，必须把它们与其他数据（例如花费指标）关联起来。对像我们这样的 SaaS 业务来说，这一点尤为关键。例如，我们需要弄清某些用户行为序列是否推动了产品使用量上升，还是反过来导致了流失。

类似地，内容营销团队经常想弄清哪些网站内容能引起用户共鸣、哪些页面有效促使他们去尝试服务的不同功能。要做到这点，需要把产品分析数据与 Web 分析数据统一起来，才能发现有意义的关联。

正如我们之前提到的，用 ClickHouse 自建产品分析方案能让这种统一变得简单。ClickHouse 允许你把产品分析与其他数据源关联。在早前的博客里，我们分享过如何[在 ClickHouse 上搭建自己的数据仓库](https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse-part-2)。这个仓库整合了多种有价值的数据集，使我们能把它们与产品分析关联起来，发掘有影响力的业务洞察。

![galaxy_additional_datasets.png](https://clickhouse.com/uploads/galaxy_additional_datasets_58df942981.png)

其中几个数据源对我们的日常分析至关重要：

* **计费与计量数据（m3ter）**——让我们把产品使用工作流与实际花费和增长关联起来。
* **LMS 数据**——我们的学习管理系统（Matrix LMS）提供用户上过哪些课程的细节，可用于评估这些课程对使用量与激活的影响。
* **营销与 CRM（Salesforce）**——把账号与商机关联、筛选线索，并为 GTM 团队提供单一事实来源。
* **Web 分析数据**——我们主站的 Google Analytics（GA4）数据，通过[早前一篇博客](https://clickhouse.com/blog/enhancing-google-analytics-data-with-clickhouse)详述的流程同步到由 ClickHouse 驱动的数据仓库。这带来了明显好处，包括突破 GA 默认限制的无限数据保留、能执行快速灵活的基于 SQL 的查询，以及避开 GA 的结果采样从而保证完全准确。除此之外，把 GA 数据与我们的仓库同步，还让我们能把网站内容与产品使用关联起来，更深入地理解 Web 交互如何驱动用户参与与产品采用。

> 为此，我们把产品分析集群的数据同步到数据仓库，中间[用 S3 作为存储层](https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse#architecture)。这一过程周期性执行，复用与其他数据源同步时同一套基于 dbt 的流程。我们后续的全部分析因此都在数据仓库上进行。这样做的好处是确保了我们[数据的一致性](https://clickhouse.com/blog/building-a-data-warehouse-with-clickhouse#consistency)——做产品分析时这是一项必不可少的属性。

## 用 Superset 可视化数据

历史上，我们数据仓库的用户习惯用 Superset 作为首选可视化工具。它提供了多种对产品分析有用的可视化形式。

![galaxy_superset.png](https://clickhouse.com/uploads/galaxy_superset_e1339cfcda.png)

_一个 Superset 看板示例。注意：此处仅为演示，使用了虚构数字的示例数据。_

虽然 Superset 在制作常规报表看板上很出色，但对探索式分析就不够用了——而这是产品经理与市场团队的常见需求。为此，我们主要依赖 ClickHouse Cloud 的 SQL console，让 SQL 不太熟练的用户也能充分利用它由 LLM 驱动的自然语言转 SQL 能力。

![cloud.png](https://clickhouse.com/uploads/cloud_47624d7ecd.png)

## 常用查询

下面我们尝试记录一些解决常见产品分析问题的查询，希望对用户有所借鉴。这些查询针对前面展示的 schema，有些还需要计费数据之类的外部数据源。请注意这些查询并不总是最优化的——可解释性优先于简短与效率。

### 划分 cohort

Cohort 是一群具有共同特征或行为的用户，通常定义在特定时间窗口内。它们常被用来分析随时间变化的行为。对我们来说，cohort 指的是过去一个月内注册 ClickHouse Cloud 的用户。这让我们能追踪并比较他们的参与度、激活与转化趋势，与其他月份的 cohort 做对比。

虽然我们可以从计费与计量数据中识别 cohort，但在产品分析里用一条简单查询也能做到：

```sql
SELECT created_at, user_id, ifNull(toString(org_id), 'blah') AS org_id
FROM galaxy.forensics
WHERE (environment = 'production') AND (event = 'org-created') AND (org_id IS NOT NULL)

CREATE MATERIALIZED VIEW galaxy.prod_org_creations_mv TO galaxy.prod_org_creations AS
SELECT
	created_at,
      user_id,
	ifNull(toString(org_id), 'blah') AS org_id
FROM galaxy.forensics
WHERE (environment = 'production') AND (event = 'org-created') AND (org_id IS NOT NULL)
```

由于这个结果集在分析中被频繁使用，这条查询被转换成了物化视图 `prod_org_creations`。

要把这些 cohort 限定在特定时间段，只需对 `created_at` 做过滤。于是这些 cohort 的统计就可以在既定周期（例如一个自然月）上计算，用来识别业务趋势。

```sql
SELECT * FROM raw_galaxy.prod_orgs_created WHERE toStartOfMonth(created_at) = '2024-08-01'
```

### 度量获客、激活与转化之间的时间

增长营销人员对获客（acquisition）、激活（activation）、转化（conversion）这几个词不会陌生。这些阶段代表用户旅程中的关键节点，对驱动可持续的业务增长至关重要。以下是我们对这些阶段的定义与做法：

* **获客（Acquisition）**：吸引并获取新用户到平台的过程。对我们来说，当用户注册并在 ClickHouse Cloud 中创建一个服务时，获客即达成。
* **激活（Activation）**：用户第一次体验到产品核心价值的时刻。对我们来说，这发生在用户往某个服务里加载数据时。
* **转化（Conversion）**：用户成为付费客户的那一刻。对我们来说，这发生在用户填入信用卡信息时。

我们通常关心用户走完这些阶段所需的时间，以及完成每个阶段的用户百分比。这项分析我们在前面描述过的月度 cohort 语境下进行。

为此，我们为上述每个步骤各创建一个增量物化视图。例如，获客记录在前面提到的 `prod_org_creations` 视图里。类似的视图 `prod_service_creations` 与 `prod_conversion` 分别捕获服务创建的时间与用户成为付费客户的时间。

例如，下面的视图捕获服务创建的时间。

```sql
CREATE MATERIALIZED VIEW galaxy.prod_service_creations_mv TO galaxy.prod_service_creations
(
   `created_at` DateTime('UTC'),
   `service_id` String,
   `org_id` UUID
)
AS SELECT
   created_at,
   JSON_VALUE(payload, '$.properties.service.id') AS service_id,
   org_id
FROM galaxy.forensics
WHERE (environment = 'production') AND (event = 'createdInstance')
```

同样，只需对 `WHERE` 子句做小幅改动，我们就用下面这条（作为物化视图）来识别付费客户转化：

```sql
SELECT created_at, org_id, event, payload,
   JSON_VALUE(payload, '$.data.values[1].auditRecord.payload.previousBillingStatus') as old_billing_status,
   JSON_VALUE(payload, '$.data.values[1].auditRecord.payload.newBillingStatus') as new_billing_status
FROM
   galaxy.prod_forensics
WHERE
   namespace = 'audit'
   and event = 'CHANGE_ORGANIZATION_BILLING_STATUS'
   and new_billing_status = 'PAID'
ORDER BY created_at asc limit 1 by org_id
settings function_json_value_return_type_allow_complex = true
```

这些视图随着数据插入自动维护，随后可以按共同的 organization ID 做 JOIN，用来测量事件之间的时间差。例如下面我们计算「组织（账号）创建」到「服务创建」之间的时间差分位数，用[日期函数](https://clickhouse.com/docs/en/sql-reference/functions/date-time-functions)按月份分组（用组织的创建时间来把指标归到某个月）。

```sql
WITH TimeDifferences AS (
   SELECT
       org_table.org_id,
       org_table.org_created_at,
       service_table.service_created_at,
       dateDiff('second', org_table.org_created_at, service_table.service_created_at) AS time_difference_seconds,
       formatDateTime(org_table.org_created_at, '%Y-%m') AS month
   FROM (
       SELECT
           org_id,
           created_at AS org_created_at
       FROM galaxy.prod_orgs_created
   ) AS org_table
   JOIN (
       SELECT
           org_id,
           created_at AS service_created_at
       FROM galaxy.prod_services_created
   ) AS service_table ON org_table.org_id = service_table.org_id
)

SELECT
   month,
   COUNT(DISTINCT org_id) AS orgs_per_month,
   AVG(time_difference_seconds) / 86400 AS average_time_difference_days,
   quantileExact(0.25)(time_difference_seconds) / 60 AS lower_quartile_minutes,
   quantileExact(0.5)(time_difference_seconds) / 60 AS median_time_difference_minutes,
   quantileExact(0.75)(time_difference_seconds) / 60 AS upper_quartile_minutes,
   MIN(time_difference_seconds) / 60 AS min_time_difference_minutes,
   MAX(time_difference_seconds) / 86400 AS max_time_difference_days,
   COUNTIf(time_difference_seconds > 86400) AS count_greater_than_one_day,
   COUNTIf(time_difference_seconds > 604800) AS count_greater_than_one_week,
   COUNTIf(time_difference_seconds > 2419200) AS count_greater_than_one_month
FROM TimeDifferences
GROUP BY month
ORDER BY month;
```

### 用户路径

追踪用户在产品中的路径需要考察事件序列。此时[窗口函数](https://clickhouse.com/docs/en/sql-reference/window-functions)是必不可少的。下面这个例子分析过去 14 天内用户的活动，理解他们在 onboarding 与实例创建工作流中的进度。具体来说，它想识别那些跳过产品中某个特定步骤（此处为 onboarding）的用户的共同行为。

为此，它计算每个用户创建账号的最早时间（`signup_time`），由事件 `user-created` 的首次出现确定。查询还用了带 7 天时间窗口的 [windowFunnel 函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/parametric-functions#windowfunnel)，来度量用户在一串预定义 onboarding 动作中走到了第几步。这些步骤包括：创建账号、建立组织、进入 onboarding 页面、提交表单创建新服务、创建实例。

此外，查询还统计用户选择跳过 onboarding（`skipOnboardingClick`）的次数，以及实例创建事件（`CREATE_INSTANCE` 或 `createdInstance`）的次数。最后，结果按 `user_id` 分组，并只筛出在 onboarding 漏斗中取得进展（level 大于 0）且至少跳过一次 onboarding 的用户。

```sql
SELECT
    user_id,
    minIf(created_at, event = 'user-created') AS signup_time,
    windowFunnel(6048000000000000)(created_at, event = 'user-created',
      event = 'org-created', (event = 'signin') AND
      (path(JSON_VALUE(payload, '$."properties"."page"')) = '/onboard'),
      (component = 'createNewService') AND (event = 'submitButtonClick'),
      ((component = 'AuditRecordUtils') AND (event = 'CREATE_INSTANCE'))
      OR (event = 'createdInstance')) AS level,
    countIf((component = 'onboardingLayout')
      AND (event = 'skipOnboardingClick')) AS skipped_onboarding,
    countIf(((component = 'AuditRecordUtils')
      AND (event = 'CREATE_INSTANCE')) OR (event = 'createdInstance')) AS created_instance_check
FROM galaxy.prod_forensics
WHERE created_at >= (now() - toIntervalDay(14))
GROUP BY user_id
HAVING (level > 0) AND (skipped_onboarding > 0)
```

> 💡 **译注**：为什么漏斗要 `GROUP BY user_id` 再做 `HAVING level > 0`，而不是直接按天聚合？`windowFunnel` 是聚合函数，它只在「同一分组内」按时间顺序找满足条件的连续步骤，所以分组粒度决定了漏斗的单位——按用户分组得到的是「每个用户走到第几步」，而 `level > 0` 只保留真正进入了漏斗的人。如果把 `windowFunnel` 用在天级分组上，你得到的是「这一天里是否出现过完整的五步序列」，语义完全不同，而且会把不同用户的不同步骤混成一条假路径。

### 留存与流失

获取客户只是任何成功业务的第一步——留住他们同样重要。我们可以通过流失（churn）来度量留存，其中「已流失」客户指未被留住的客户。度量流失，就是在一个代表「成功留存」的时间段内，计算停止或减少某项特定动作的用户百分比。一旦能识别出已流失用户（更好的做法是识别出有流失风险的用户），我们就可以把它与其他统计关联，找出产品中的问题——可能还会借助会话回放之类的其他工具。

在我们的场景里，流失的定义是：客户在某个月的花费高于阈值 X，但在下个月跌到 Y 以下（Y 可以等于 X）。X 与 Y 的取值取决于用量画像，可以调整以观察不同规模的客户。

这个分析是「需要外部数据集」的典型例子——具体来说是我们的计费数据。这张表在仓库中以 `dbt_marts_general.usage_history` 的形式存在，周期性从 M3ter 同步。下面我们用这张表配合[条件函数](https://clickhouse.com/docs/en/sql-reference/functions/conditional-functions)计算客户当月与上月的花费。

```sql
WITH 100 as previous_spend, 100 as new_spend
SELECT organization__id AS organization__id,
      max(organization__created_at) AS "Organization Created At",
      argMax(organization__billing_model, timestamp_hour) AS "Current Billing Model",
      argMax(organization__marketplace_name, timestamp_hour) AS "Marketplace",
      argMax(organization__email_domain, timestamp_hour) AS "Email Domain",
      argMax(account__name, timestamp_hour) AS "Account",
      argMax(organization__owner_name, timestamp_hour) AS "Owner",
      sumIf(organization__dollar_usage, toStartOfMonth(timestamp_hour) = toStartOfMonth(now('UTC') - INTERVAL 2 MONTH)) AS "2 Months Ago - MRR",
      sumIf(organization__dollar_usage, toStartOfMonth(timestamp_hour) = toStartOfMonth(now('UTC') - INTERVAL 1 MONTH)) AS "Last Month - MRR"
FROM dbt_marts_general.usage_history
WHERE timestamp_hour >= toDateTime('2023-01-01 00:00:00')
 AND timestamp_hour < toDateTime('2024-11-28 13:00:00')
 AND (organization__email_domain NOT IN ('clickhouse.com', 'clickhouse.cloud', 'clickhouse.com_deleted'))
GROUP BY organization__id
HAVING ("2 Months Ago - MRR" > previous_spend AND "Last Month - MRR" < new_spend) AND ("Current Billing Model" = 'PAYG' OR "Current Billing Model" = 'Other')
ORDER BY "2 Months Ago - MRR" DESC
```

### 与漏斗顶部活动关联

上面这些分析聚焦于产品内行为。如前述，和许多公司一样，我们希望把产品行为与服务使用之前发生的漏斗顶部活动关联起来。为此，我们需要把产品账号（在我们的场景里是组织）与网站流量关联。

对 ClickHouse 而言，后者由 Google Analytics 数据表示，我们会周期性同步到仓库。注册 ClickHouse Cloud 时，用户的 Google Analytics ID 会（通过 URL）传进来。这个 ID 被 Galaxy 的客户端库读取并放进事件 payload。这让我们能反过来分析某个注册了 ClickHouse Cloud 的组织过去与今后对内容的使用。提取每个账号的 Google Analytics ID 需要处理 payload：

```sql
SELECT
    created_at AS signup_date,
    replaceOne(JSONExtractString(payload, 'data', 'tracker', 'utm_ga'), 'GA1.1.', '') AS ga
FROM galaxy.prod_forensics
WHERE namespace = 'signup'
ORDER BY created_at DESC
```

有了这份 Google Analytics ID 列表，我们就能回答诸如「人们在创建账号之前读了什么内容？」这样的问题：

```sql
WITH gas AS
	(
    	SELECT replaceOne(JSONExtractString(JSONExtractRaw(JSONExtractRaw(payload, 'data'), 'tracker'), 'utm_ga'), 'GA1.1.', '') AS ga
    	FROM raw_galaxy.prod_forensics
    	WHERE (namespace = 'signup') AND (ga != '')
    	ORDER BY created_at DESC
	)
SELECT
	title,
	uniq(user_pseudo_id) AS users,
	countIf(event_name = 'page_view') AS views
FROM dbt_marts_google_analytics.events_daily
WHERE (user_pseudo_id IN (gas)) AND (title != '')
GROUP BY title
ORDER BY users DESC
LIMIT 10
```

### 用 GrowthBook 做 A/B 测试

SaaS 业务都在设法优化激活与转化比例。这不可避免地需要对产品 onboarding 与使用流程做实验，并度量变更对关键指标的影响。要系统化地做这件事，需要一个 A/B 测试框架：不同用户看到功能或流程的不同变体，再度量他们的行为以评估每个变体的影响。在 ClickHouse，我们用 GrowthBook——一个开源实验平台——来管理和分析这些实验。GrowthBook 符合我们对开源工具的偏好，能灵活地无缝接入现有分析栈，同时保持对实验框架的透明与控制。

在我们的实现里，每个实验以及用户被分到的具体变体，都记录在事件的 `payload` 字段里。这让我们能在细粒度上追踪和分析用户行为，把实验数据直接连到激活、转化这类关键绩效指标上。

例如，用简单的过滤就能找出参与了某个实验的组织以及他们被分到的变体。随后就可以对这些组织做前面的分析。

```sql
SELECT
   f.org_id,
   f.user_id AS user_id,
   JSONExtractString(f.payload, 'experimentId') AS experiment_id,
   JSONExtractString(f.payload, 'variationId') AS variation_id
FROM
   galaxy.prod_forensics f
WHERE
   f.namespace LIKE '%growth%'
   AND JSONExtractString(f.payload, 'experimentId') = 'pricing-service-creation';
```

## 使用更简单的视图

从前面那些查询可以看出，我们的产品分析大多只涉及不到 50 列的子集。我们也展示了在产品分析之外取数的例子，比如与计费数据和 Google Analytics 数据做 JOIN。对于更复杂的分析，我们还会用到仓库里另外最多 10 张表或物化视图。为了简化分析，我们创建了一个统一、易用的数据视图。

![join_galaxy.png](https://clickhouse.com/uploads/join_galaxy_fa2fbc2c18.png)

这个 `growth` 视图本质上是一个大的 `LEFT JOIN`，它成为大多数分析任务的基础，显著简化了上面许多查询，也让不太熟练的用户能通过 Superset 可视化来回答自己的问题。例如，「计算获客、激活与转化的月度统计」就变成了一条简单查询：

```sql
SELECT
   toStartOfMonth(organization__created_at) AS cohort_month,
   count() AS total_organizations,
   sum(organization__service_created) AS total_services_created,
   sum(organization__data_added) AS total_data_added,
   sum(organization__cc_added) AS total_cc_added
FROM
   dbt_marts_growth.growth
WHERE
   organization__created_at >= today() - interval 6 month
GROUP BY
   cohort_month
ORDER BY
   cohort_month ASC;
```

这个视图被物化成一张表，可以用 dbt（配合 [`INSERT INTO SELECT`](https://clickhouse.com/docs/en/sql-reference/statements/insert-into#inserting-the-results-of-select)）或 ClickHouse 的[可刷新物化视图](https://clickhouse.com/docs/en/materialized-view/refreshable-materialized-view)周期性重建。

## 展望与结论

本文走过了用 ClickHouse 搭建产品分析方案的整个过程，涉及 schema 设计、常用查询、物化视图以及整合额外数据集等关键方面。我们分享了自己构建 Galaxy（内部自研分析平台）的经验，该平台让我们能从 200 多亿事件中提炼可执行的洞察。

自建一套产品分析栈能带来无可比拟的灵活性与控制力。它让你能定制数据采集、执行高级分析，并与更广的数据生态无缝整合。不过这种灵活性也要求你在数据库管理、数据建模与 SQL 上有相应的专业能力。

同时也要承认，本文展示的只是可能性的一个切片。产品分析是一片广阔的领域，需求因组织而异。虽然我们分享了常见查询与工作流的例子，但它们只是起点。每个用例都可能需要独特的做法，而数据治理、用户归因、多触点分析这类更深的挑战往往需要量身定制的方案。

对于那些愿意投入自建方案的人，回报可能是巨大的——不只是更好的洞察，还有竞争优势。希望本文能激发你用 ClickHouse 探索产品分析需求，并帮助你设计出贴合自身业务目标的系统。

---

## 总结

1. **单表 + 稀疏列是这套架构的地基**。把所有事件塞进一张宽表、避开 JOIN，用「过滤 + 聚合」回答查询，才能在 TB 规模拿到亚秒响应；稀疏列因为排序与压缩，对 ClickHouse 的开销很小，这是敢这么做的前提。
2. **顶层列 vs `payload` 的分界线要提前划好**。凡是大多数查询会过滤或分组的字段（cohort 划分依据、`org_id`、`event`、`namespace`）都必须是顶层列；一旦放进 JSON 字符串，语法变长、性能变差，事后再改就要重写历史数据。
3. **物化视图是「常用查询」的缓存层，不是万能的加速器**。它只在插入时增量触发，无法重算历史数据；如果过滤条件后来变了，得重建视图并回填。文章里几十条查询覆盖 90% 分析量这个比例，才让它值得投入。
4. **客户端一定要有 proxy 层**。浏览器直接写库意味着任何人都能注入噪声数据，限流、schema 校验、攒批这三件事放在 proxy 里做，成本最低。噪声数据的清理用轻量 `DELETE`，不要指望它消失。
5. **自建 vs 采购的判断标准是「关联需求」而不是「功能清单」**。真正让 ClickHouse 赢的是能把产品行为与计费、GA4、可观测性数据放进同一个库做跨域分析；如果你的需求只到「看看页面点击」，PostHog 这类现成方案更划算。
6. **值得直接抄的查询模式**：`windowFunnel` + 按 `user_id` 分组做漏斗、`dateDiff` + `quantileExact` 做阶段间耗时分布、`sumIf` 按自然月做流失判定、`argMax` 取最新状态。这些写法在本文里都是完整可运行的。
