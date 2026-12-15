# 用 ClickHouse 给 Supabase 应用加上实时分析

> 原文标题：Adding Real Time Analytics to a Supabase Application With ClickHouse
> 原文链接：https://clickhouse.com/blog/adding-real-time-analytics-to-a-supabase-application
> 发布日期：2023-05-15
> 原文作者：Dale McDiarmid

---

## 核心要点

- Postgres 这类 OLTP 库存**应用状态**（示例里约 1000 条在售房源），ClickHouse 这类 OLAP 库存**分析数据**（英国房价数据集约 3000 万行），两者各司其职而不是互相替代。
- 示例应用 HouseClick 的做法是：Supabase 存房源、ClickHouse Cloud 存历史成交价，前端用 NextJS + Tailwind + Apache ECharts 画图。
- 第一版让浏览器直接用 ClickHouse JS client 查库；改用 Supabase 的 **Foreign Data Wrapper（FDW）** 后收敛成单一入口，开发者不必维护两条连接、学两套客户端。
- FDW 的关键不是「把数据拉过来」，而是**查询下推（push-down）**：聚合在 ClickHouse 端执行，只把结果集回传 Postgres——面对上千亿行数据这是唯一可行的做法。
- 为保证下推，作者用 **参数化视图** `sold_by_duration` 把复杂查询封装在 ClickHouse 侧，再用 `$1` 风格的参数列暴露成 Postgres 外部表。
- 反向链路靠 ClickHouse 的 `postgresql()` 表函数或 FDW 的双向写入，把成交状态回灌分析表，形成闭环。注意 Supabase 的 ClickHouse Wrapper 当时仍在 **Alpha**。

## 导读

这篇文章回答一个很实际的问题：一个已经跑在 Postgres 上的应用，要不要为了「实时分析」把数据搬到 ClickHouse，搬过去之后又怎么让前端只面对一个接口。作者的答案是不搬数据、搬查询——用 Supabase 新推出的 Foreign Data Wrapper 把 ClickHouse 伪装成 Postgres 里的一张外部表，写 SQL 就能拿到实时聚合结果。为了让这种封装不牺牲性能，还必须保证查询被完整下推到 ClickHouse，文章给出了用参数化视图强制下推的具体 DDL 和 JS 调用代码。读完你能拿到的是一套可复制的「OLTP 存状态 + OLAP 做分析 + FDW 做统一入口」的分工模板，以及几个容易踩的坑。

（原文此处嵌入一段 webinar 录像：[YouTube](https://www.youtube.com/watch?v=LDWEsw41Zko)）

---

## 引言

在 ClickHouse，我们经常被问到 ClickHouse 与 Postgres 相比如何、什么负载适合用 ClickHouse。我们的朋友 Supabase 为他们的 Postgres 服务[引入了 Foreign Data Wrapper](https://supabase.com/blog/postgres-foreign-data-wrappers-rust)（FDW），于是我们决定借这个机会，在上周的一场网络研讨会上重新讨论这个话题。除了讲清 OLTP 数据库（如 Postgres）和 OLAP 数据库（如 ClickHouse）的区别，我们还探讨了在构建一个应用时，什么时候该用哪一种。而传达这些想法最好的方式，莫过于做一个同时用到两种能力的 demo。

在这篇文章里，我们展示如何用一个由 ClickHouse 驱动、通过 Supabase 的 FDW 集成进来的实时分析，去增强一个用 Supabase 构建的应用。这演示了用户可以从一个 Supabase 实例查询 ClickHouse，从而在不离开 Supabase 生态、不离开熟悉接口的前提下，把实时分析嵌进应用。我们会提醒读者 [OLAP 与 OLTP 的区别](https://clickhouse.com/resources/engineering/oltp-vs-olap)，以及在构建应用时何种场景该选哪一个。最后我们会谈到 FDW 的一些最佳实践，以及在需要更新分析数据时把事务数据推送到 ClickHouse 的几种方案。

演示代码已经[公开](https://github.com/ClickHouse/HouseClick)。请容忍其中粗糙的地方，仅作灵感参考。

> **Note**：Supabase 的 ClickHouse Wrapper 目前处于 Alpha 阶段，本文中的部分功能在你的 Supabase 项目中可能不可用。如需访问权限，请联系 growth@supabase.com。

## OLTP 与 OLAP

OLTP，即*在线事务处理*数据库，是为管理*事务型*信息而设计的。

这类数据库的首要目标是：让工程师可以提交一批更新，并确信这批更新整体上要么全部成功、要么全部失败。

为说明这种能力的用处，设想你是一家银行，要记录一笔从 A 账户（转出方）到 B 账户（转入方）的 10 美元电汇。完成它需要两步：

1. 从转出方账户余额中扣除 10 美元
2. 向转入方账户余额中增加 10 美元

关键在于这两步必须同时发生，或者都不发生。否则银行就可能陷入 10 美元下落不明的状态！（比如第 1 步成功、第 2 步失败。）

这类*事务*保证正是 OLTP 数据库的主要关注点。

也正因为这些要求，OLTP 数据库在用于对大数据集做分析查询时，通常会撞上性能上限。

OLAP，即*在线分析处理*数据库，则是为满足这些需求而设计的——管理*分析型*负载。

这类数据库的首要目标是：让工程师能够高效地对海量数据集做查询和聚合。像 ClickHouse 这样的*实时* OLAP 系统，允许在数据实时写入的同时就完成这种分析。

## 何时该用哪一个？

当查询的目标是取出特定的一批行（可能访问较多列）、且数据会被频繁更新并必须实时生效时，OLTP 数据库表现最好。通过对高速事务和高并发的优化，OLTP 数据库让数据可以被同时读写而不产生冲突。这些访问模式使 OLTP 数据库成为存储**维持应用状态的那部分数据**、并支撑用户交互的理想选择。在这些负载下，Postgres 即便面对很高的查询并发也能快速响应，这使它成为应用首选的 OLTP 数据库，从电商、金融交易平台到客服系统，覆盖了广泛的使用场景。

反过来，像 ClickHouse 这样的 OLAP 数据库擅长的是**分析型查询**——访问很多行但很少的列。这类查询通常用 `GROUP BY` 和分析函数，在几张超大表上汇总数十亿（甚至数万亿）行。这类负载往往对应更大的数据集，同时仍要求查询时间在 50ms 以内。为了交付这种高性能，OLAP 数据库通常会牺牲某些能力，例如事务、对查询并发的支持有限、对更新的支持，以及要求用户批量插入。

虽然 ClickHouse 可以归类为 OLAP 数据库，但它同样支持实时分析负载，而这类负载的查询并发通常要高得多。这让 ClickHouse 非常适合给你的应用加上分析能力！

## 一个（大致）真实的例子

为了帮助用户理解这些原则，我们决定构建一个把两种数据库各用在合适位置的应用。任何好的 demo 都需要一个能对应真实场景的数据集。英国房价数据集虽然规模只是中等（约 3000 万行），但对一家在网上挂房源的中介公司来说可能很有用。这个数据集为 1990 年以来英国售出的每一套房子都保留了一行记录。如果我们能拿这个数据集当作「在售房源」的素材，同时把完整数据集以分析的形式暴露出来，帮助用户在查看某处房产时做决策，会怎样？我们当然不会错过玩谐音梗的机会，于是 HouseClick 诞生了……「买卖房子最快的地方」，显然。

![house_click.png](https://clickhouse.com/uploads/house_click_25ac1ed3ce.png)

## 选择技术栈

从数据访问模式看，一家房产中介公司和电商网站并没有太大差别——它需要列出商品、提供丰富的搜索功能、并能按 id 取回特定商品做详情展示。为此 OLTP 数据库再合适不过。由于对 Postgres 有一定熟悉度、又不想自己托管数据库，Supabase 成了我们应用数据的完美方案——具体来说，是存我们当前在售的房源。

[Supabase](https://supabase.com) 提供一个实时数据库，让开发者可以跨多设备存储和同步数据。简单说就是开源版的 Firebase 替代品。它还提供各类后端服务，包括运行函数的 serverless 平台和静态资源托管。

它有一套丰富的客户端，[不需要用户手写 SQL](https://supabase.com)（SQL 注入的顾虑也解决了），还有行级安全（row-level security）可以把匿名用户限制为只读——这为存储我们当前约 1000 条在售房源提供了完美方案。

历史数据已经加载进 ClickHouse Cloud 供分析使用，接下来只需选一个 Web 框架。我对 React 有基本了解，又不想花大量时间调研可能的栈，于是采纳了 ClickHouse 里那些做 Web 开发（不止是造假的房产中介）的同事的建议：普遍推荐 NextJS 配 Tailwind。给我分配了三天时间，我得先找点真实在售的房源……

## 生成数据

历史房价数据集提供了地址、价格和售出日期等基础信息，但要做一个内容丰富、吸引人的房产中介网站，它缺少我们需要的东西——标题、描述和图片。

```sql
SELECT *
FROM uk_price_paid
LIMIT 1
FORMAT Vertical

Row 1:
──────
price: 	1
date:  	1998-06-22 00:00:00
postcode1: CW11
postcode2: 1GS
type:  	detached
is_new:	0
duration:  leasehold
addr1: 	15
addr2:
street:	PENDA WAY
locality:
town:  	SANDBACH
district:  CHESHIRE EAST
county:	CHESHIRE EAST

1 row in set. Elapsed: 0.022 sec. Processed 57.34 thousand rows, 4.31 MB (2.64 million rows/s., 198.59 MB/s.)
```

我们随机选出 1000 套房产，依据其原始售出日期与价格，按同类房型在对应邮编区划的价格涨幅，推算出 2023 年的估值——并加入一点随机波动，好让有些房子看起来比别的更划算。

结合这个价格和房产面积，我们尝试用一些[非常粗糙的启发式规则](https://github.com/ClickHouse/HouseClick/blob/865a31cf0c7f7b0568151dcbcb134a78a284db05/scripts/generate_data.py#L33-L67)去推测房屋大小，也就是卧室数量——坦白说这过于简单，后来还产生了一些好笑的结果，尤其是和图片组合在一起时。

至于描述、标题和可能的房屋特色清单，我们转向 OpenAI 的 [Text Completion API](https://platform.openai.com/docs/guides/completion) 和 ChatGPT-3 的 `text-davinci-003` 模型。1000 套房产一共花了约 10 美元。

![chat_gpt.png](https://clickhouse.com/uploads/chat_gpt_b9fb3f3011.png)

对这位 AI 中介还算满意，我们只缺图片了。AI 生成图片虽然可行，但用 [DALL-E 模型](https://openai.com/product/dall-e-2)生成的图往往相当无趣。

![ai_houses.png](https://clickhouse.com/uploads/ai_houses_c80e41feca.png)

有了标题和描述，[Bing Image API](https://www.microsoft.com/en-usbing/apis/bing-image-search-api) 为 demo 生成了更有吸引力的图片。再加上相当乐观的定价，这套相当粗糙的方法确实带来了一些好笑的结果。

![house_click_house.png](https://clickhouse.com/uploads/house_click_house_fc55009fcb.png)

我们并不需要真的把房子卖出去，而且梦想着用 46 万英镑在温莎买一套 24 卧室的房子，于是把上述技巧合并进一个脚本，把 1000 套房产生成为 CSV。

## 用 Supabase 轻松构建丰富体验

除了免去部署和管理 Postgres 的麻烦，Supabase 还有若干显著加速开发的功能：

* 允许用户配置访问策略，让持匿名 token 的用户只有读权限。这意味着对搜索这类客户端渲染的页面，我们可以安全地从浏览器直接查库——省掉了写服务端 API 的工作。
* 一个简单的数据加载 API，让我们零代码就导入了房源列表（我们也写了个[便利脚本](https://github.com/ClickHouse/HouseClick/blob/main/scripts/import_data.py)，但最初是它帮我们快速起步的）。
* 基于 [Postgres 索引](https://supabase.com/docs/guides/database/full-text-search)的全文搜索能力，省掉了 Elasticsearch 这类专用搜索引擎。
* 一个功能丰富的 Javascript 客户端，用方法链就能拼出 SQL 查询。在搜索 UI 里组合过滤和排序时特别好用，例如：

```javascript
const { data, error } = await supabase.from(table).select('id,type,price,town,district,postcode1,postcode2,duration,urls,description,title,rooms,sold,date').order('date', {ascending: false}).limit(4)
```

![clickhouse_search.png](https://clickhouse.com/uploads/clickhouse_search_8e70dda48b.png)

## 加入分析能力

与我们的在售房源不同，历史价格数据来自英国真实的房屋成交。把它加载进 ClickHouse 只需两条命令，[文档里有说明](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)。

数据集加载好之后，我们需要挑一些对购房者有用的分析。在查看某套具体房产时，买家可能关心：

* 该区域的历史价格，以及它与全国平均水平的对比
* 过去 30 年该区域邮编的涨幅相对于平均水平如何
* 这个区域的房子一般在什么时间买入和卖出？
* 该区域与全国其他地区相比处于什么位置，也就是在价格分布中落在哪个百分位？

在 ClickHouse SQL 里表述这些都很简单，这要归功于它对[让分析查询更易写的函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference)的支持。下面的查询取出邮编 'SL4' 过去 30 年按月划分的平均房价，以及全国的平均价格。

```sql
SELECT
	toStartOfMonth(date) AS month,
	round(avgIf(price, postcode1 = 'SL4')) AS filter_price,
	round(avg(price)) AS avg
FROM uk_price_paid
GROUP BY month
ORDER BY month ASC
LIMIT 10

┌──────month─┬─filter_price─┬───avg─┐
│ 1995-01-01 │   	123855 │ 68381 │
│ 1995-02-01 │   	103594 │ 65646 │
│ 1995-03-01 │   	118140 │ 65750 │
│ 1995-04-01 │   	113352 │ 67835 │
│ 1995-05-01 │   	116996 │ 67079 │
│ 1995-06-01 │   	107411 │ 67990 │
│ 1995-07-01 │   	110651 │ 70312 │
│ 1995-08-01 │   	123354 │ 70601 │
│ 1995-09-01 │   	111195 │ 68368 │
│ 1995-10-01 │   	128282 │ 67573 │
└────────────┴──────────────┴───────┘

10 rows in set. Elapsed: 0.303 sec. Processed 28.11 million rows, 290.73 MB (92.90 million rows/s., 960.73 MB/s.)
```

在拼出若干这类查询之后，我们需要一种可视化方式。由于 [ClickHouse Javascript 客户端](https://clickhouse.com/docs/en/integrations/language-clients/nodejs)支持以 JSONEachRow 格式返回结果，[Apache ECharts](https://echarts.apache.org) 显得很合适——它的[配置就是简单的 JSON 对象](https://echarts.apache.org/examples/en/index.html#chart-type-bar)。借助几个简单的 map 函数，我们花很小的力气就得到了不错的效果。上面那个查询对应一根柱子和一条折线。

![price_over_time.png](https://clickhouse.com/uploads/price_over_time_1a8c8ec568.png)

把这些加进具体房产的视图，是引入分析的一个自然入口。除了让用户了解该房产所在邮编的情况，我们还允许切换过滤条件，让数据从 town 和 district 的维度聚合。

![house_click.gif](https://clickhouse.com/uploads/house_click_300bd19deb.gif)

## Foreign Data Wrapper —— 单一入口

![initial_architecture_supabase_clickhouse.png](https://clickhouse.com/uploads/initial_architecture_supabase_clickhouse_699d74d48f.png)

最初我们是通过 JS 客户端直接查 ClickHouse 来给应用加分析的，也就是上图所示的架构。这没问题：够快，也能用。但假设我们希望只通过一个接口通信，不让开发者背上维护多条连接、学两套库和语法的负担呢？为此 Supabase 提供了 [Foreign Data Wrapper](https://supabase.com/blog/postgres-foreign-data-wrappers-rust)（FDW）。它让 Postgres 可以连接 ClickHouse 这类外部系统，就地查询数据。

![fdw_architecture_supabase_clickhouse.png](https://clickhouse.com/uploads/fdw_architecture_supabase_clickhouse_f502c44b24.png)

其他类似技术可能倾向于把数据集拉进查询引擎再做过滤和聚合，而 FDW 强调的是一种「只取结果」的方法：查询被下推，过滤和聚合在目标数据源上完成，只有结果返回 Postgres 用于展示。这种做法对 ClickHouse 有明显的优势。ClickHouse 里有数十亿、甚至数万亿行，把源数据拉进 Postgres 是不可行的。通过下推查询、让 ClickHouse 去做它最擅长的事（快速聚合超大数据集），FDW 可以靠最小化传输数据来扩展，同时仍以一致的接口在终端用户应用里暴露实时分析，开发者不需要学一个新工具或新的语言客户端。

这种做法还可能带来这些好处：

* 提供一个类似 GraphQL 引擎的接口聚合层，但用的是所有开发者都熟悉的语言——SQL。
* 把不适合 Postgres 的负载卸载出去，例如把分析查询交给 ClickHouse 这类专用数据存储，甚至交给 OpenAI 这类 API。
* 因为不搬数据，所以永远与底层数据存储同步。开发者不必维护复杂的 ETL 管道。
* 事务性/运营数据可以与 ClickHouse 里的分析数据做 join，暴露新的功能，就像我们 HouseClick 示例里那样。
* 减少要管理的基础设施，同时省下搭建时间和带宽。

向 Supabase 添加一个 Foreign ClickHouse 表非常容易。首先需要为 ClickHouse 启用 foreign data wrapper，即安装扩展并指定 handler 和 validator。

```sql
create extension if not exists wrappers;
create foreign data wrapper clickhouse_wrapper
 handler click_house_fdw_handler
 validator click_house_fdw_validator;
```

安装好之后，就可以创建到 ClickHouse 的连接。注意下面的示例以明文传递凭据。Supabase 支持更安全的[凭据存储方式，使用 pgsodium 和 Vault](https://supabase.github.io/wrappers/clickhouse/)。

```sql
create server clickhouse_server
  foreign data wrapper clickhouse_wrapper
  options (
	conn_string 'tcp://default:<password>@<host>:9440/default?connection_timeout=30s&ping_before_query=false&secure=true'
  );
```

如果使用 ClickHouse Cloud，注意创建集群时拿到的密码和主机，并使用安全端口 9440。

![clickhouse_cloud.png](https://clickhouse.com/uploads/clickhouse_cloud_e47f0c42c1.png)

```sql
create foreign table people (
  <schema>
)
  server clickhouse_server
  options (
	table '<clickhouse_table>'
  );
```

在给 HouseClick 应用做这件事之前，我们先确立几条在 ClickHouse 上使用 FDW 的最佳实践。

### 最佳实践

只要有可能，Supabase 用户在用 ClickHouse FDW 时都应确保发生查询下推。这意味着 FDW 在 ClickHouse 上执行查询，而不是把数据集拉到 Postgres 再在本地聚合。出于性能考虑这是必须的，因为 ClickHouse 执行这类查询往往比 Postgres 高效得多——光是传输上千亿行的数据通常就不可行，要跑几个小时。下推在安全上也有好处，因为 ClickHouse 能自己施加访问控制。截至本文写作时 FDW 只支持有限的下推，用户可以通过在 ClickHouse 侧创建参数化视图、再经 wrapper 把它们暴露为 Postgres 外部表来确保下推发生。

[参数化视图](https://clickhouse.com/docs/en/sql-reference/statements/create/view#parameterized-view)与普通视图类似，但可以在创建时带参数，这些参数不在创建时解析，而是在查询时解析。这类视图可以配合表函数使用：把视图名当作函数名，把参数值当作函数参数。这里的核心思路是把查询的复杂度（以及某个具体可视化的形态）封装在 ClickHouse 侧的视图里，确保任何大规模复杂处理都在源头完成，从而保证下推。

> 💡 **译注**：为什么非要「强制下推」？因为 FDW 的下推能力取决于 wrapper 能否把 Postgres 的 SQL 结构翻译成源端方言——一旦遇到不认识的表达式，它就会退化成「全表拉取 + 本地过滤」，而这张表有 2800 万行。把查询封装进参数化视图等于让 Postgres 只发一句 `select * from view(...)`，wrapper 无需理解内部逻辑，下推就变成了结构性保证，而不是靠运气。

假设我们有下面这个查询，它计算某个邮编（这里是 SL4）下 leasehold 与 freehold 房产的比例。对非英国读者说明一下，leasehold 和 freehold 只是两种不同的产权类型，[区别在于是否拥有房屋下面的土地](https://www.halifax.co.uk/mortgages/help-and-advice/freehold-vs-leasehold.html)。

```sql
SELECT
	duration AS name,
	count() AS value
FROM default.uk_price_paid
WHERE postcode1 = 'SL4'
GROUP BY duration

┌─name──────┬─value─┐
│ leasehold │  6469 │
│ freehold  │ 15683 │
└───────────┴───────┘

2 rows in set. Elapsed: 0.114 sec. Processed 28.11 million rows, 75.52 MB (247.22 million rows/s., 664.11 MB/s.)
```

我们用这个查询来驱动一张饼图。

![pie_chart.png](https://clickhouse.com/uploads/pie_chart_9c7b6ed5e0.png)

由于我们的界面支持按邮编、town 和 district 过滤，我们需要一种方式把这些传进视图和底层查询，并且保证每次只传一个有效值。做法是构造一个 `OR` 条件：匹配某个值时（例如邮编），给其他列传入不可能匹配的无效值。下面创建参数化视图 `sold_by_duration`，并演示用它得到与上面相同的结果。

```sql

CREATE VIEW sold_by_duration AS
SELECT
	duration AS name,
	count() AS value
FROM default.uk_price_paid
WHERE (postcode1 = {_postcode:String}) OR (district = {_district:String}) OR (town = {_town:String})
GROUP BY duration


SELECT *
FROM sold_by_duration(_postcode = 'SL4', _district = 'X', _town = 'X')

┌─name──────┬─value─┐
│ leasehold │  6469 │
│ freehold  │ 15683 │
└───────────┴───────┘

2 rows in set. Elapsed: 0.230 sec. Processed 28.11 million rows, 201.23 MB (122.00 million rows/s., 873.21 MB/s.)
```

注意这里付出了性能代价，因为 town 和 district 字段也必须参与匹配。未来的改进也许能让我们更[简洁高效](https://github.com/ClickHouse/ClickHouse/issues/49661)地使用这类视图。

把这个视图接到 Supabase 的外部表上，需要向 Postgres 发一些 DDL。下面用之前创建的连接创建一个外部表 `sold_by_duration`，它查询 ClickHouse 中同名的视图。注意这张表允许指定 `postcode`、`district` 和 `town` 三个参数。

```sql

create foreign table sold_by_duration (
  name text,
  value bigint,
  postcode text, -- parameter column, used for input parameter,
  district text,
  town text
)
server clickhouse_server
  options (
	table '(select * from sold_by_duration(_postcode=${postcode1}, _district=${district}, _town=${town}))',
	rowid_column 'name'
);
```

现在就可以从 Postgres 用 `psql` 客户端查询这张表，并用标准的 `WHERE` 子句施加过滤。

```sql

postgres=> select name, value from sold_by_duration where postcode1='SL4' AND district='X' AND town='X';
   name	| value
-----------+-------
 leasehold |  6469
 freehold  | 15683
(2 rows)
```

### 使用 FDW

从 Supabase 客户端使用外部表与使用任何其他表没有区别，这让我们可以透明地查询 ClickHouse。在创建外部表之前，我们的饼图由下面这个函数驱动，用的是 ClickHouse JS 客户端。这里的 `condition` 就是被施加的过滤条件，例如 `postcode1=SL4`。

```javascript
async function soldByDuration(condition) {
   const results = await clickhouse.query({
       query: `SELECT duration as name,count() as value FROM uk_price_paid WHERE ${condition} GROUP BY duration`,
       format: 'JSONEachRow',
   })
   return await results.json()
}
```

外部表创建好之后，我们可以导入并配置 [Supabase JS 客户端](https://supabase.com/docs/reference/javascript/introduction)，并使用[匿名的公开 token](https://supabase.com/docs/learn/auth-deep-dive/auth-deep-dive-jwts)。我们的 `soldByDuration` 函数被一个 Supabase 实现替换——注意其中已经没有任何 SQL 了。

```javascript
import { createClient } from '@supabase/supabase-js'

const supabase = createClient('https://sfzygnnbtbttbtpiczck.supabase.co', '<anon key>')

const filter_config = {
   'postcode': {
       column: 'postcode1'
   },
   'town': {
       column: 'town'
   },
   'district': {
       column: 'district'
   },
}

async function soldByDuration_fdw(filters) {
   const default_value = 'X'
   let query = supabase.from('sold_by_duration').select('name, value')
   for (let k in filter_config) {
       let filter = filters.filter(f => f.column == filter_config[k].column)
       query = filter.length > 0 ? query.eq(filter[0].column, filter[0].value): query.eq(filter_config[k].column, default_value)
   }
   const { error, data } = await query
   return data
}
```

结果以相同的格式返回，所以我们的改动极小。`filter_config` 对象只是提供了过滤名称与列之间的映射。

{{< figure src="/images/posts/clickhouse/blog-0048-adding-real-time-analytics-to-a-supabase-application/01-flow.svg" caption="HouseClick 的查询路径：浏览器拿着匿名 token 查 Supabase，Postgres 把聚合语句整段下推到 ClickHouse 执行，只把几十行的结果集回传——OLTP 库存状态与在售房源，OLAP 库存 3000 万行成交历史。" >}}

## 把数据推送到 ClickHouse

假设 HouseClick 卖掉了一套房子。使用 Postgres 作为应用数据的一个好处，就是可以事务性地更新行。一套房产被标记为已售只需要一句简单的 update：

```sql
UPDATE uk_house_listings
SET sold = True,
   sold_date = '2023-05-01'
WHERE id = '99';
```

这里我们把 id 为 99 的房产标记为 5 月 1 日售出。

房子在卖，我们可能希望定期更新 ClickHouse 里的历史分析数据。有几种做法：

* ClickHouse 的 FDW 是双向的。我们可以用一句简单的 `insert into select` 把行推送到 ClickHouse。可以用 `sold_date` 来找出最近成交的房产。这个查询可以再用 [pg_cron](https://supabase.com/docs/guides/database/extensions/pgcron) 定期调度，以保证分析数据是最新的。注意这要求 ClickHouse 表有一个标识用的 id 列，因为 FDW 需要 `rowid_column` 才[支持更新](https://supabase.github.io/wrappers/clickhouse/)。
* 在 ClickHouse 侧用 [postgresql 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/postgresql)，我们可以从 Supabase 实例拉取行。下面用它拉出 `sold_date` 大于等于 5 月 1 日的已售房产，插入 `uk_price_paid` 表。这种做法需要我们定期调度导入，例如用 cron 任务。

```sql
INSERT INTO uk_price_paid SELECT
   price,
   sold_date AS date,
   postcode1,
   postcode2,
   type,
   is_new,
   duration,
   addr1,
   addr2,
   street,
   locality,
   town,
   district,
   county
FROM postgresql('db.sfzygnnbtbttbtpiczck.supabase.co', 'postgres', 'uk_house_listings', 'migration', 'clickhouse')
WHERE (sold = true) AND (sold_date >= '2023-05-01')
```

这就在 ClickHouse 与 Supabase 之间引入了双向数据流，补齐了我们的整体架构。

![final_architecture_clickhouse_supabase.png](https://clickhouse.com/uploads/final_architecture_clickhouse_supabase_76d5ff11d8.png)

关于 postgresql 表函数的更多细节，见我们[最近的系列博客](https://clickhouse.com/blog/migrating-data-between-clickhouse-postgres)。

> 💡 **译注**：为什么回灌要用「拉」而不是「推」？因为写路径上 ClickHouse 不想承担事务语义——它更喜欢大批量一次性写入。让 ClickHouse 自己按 `sold_date` 拉取增量，既能控制批次大小，又能把调度权留在分析侧，避免应用写事务里再夹一次跨系统调用（那也是分布式事务噩梦的开始）。

## 结论与下一步

在这篇文章里，我们探讨了 OLTP 与 OLAP 数据库的区别，具体是 Postgres 与 ClickHouse，以及前者如何用来支撑应用的状态与事务能力，后者则用来提供实时分析。除了展示直接查询 ClickHouse 能如何暴露这些分析，我们还利用 Supabase 的 Foreign Data Wrapper 能力，通过一个熟悉而统一的接口暴露由 ClickHouse 驱动的分析，最后谈到了用户可以如何用事务行的子集去更新分析数据。

---

## 总结

- **分工比替换更重要**：Postgres 负责「当前状态 + 事务保证」，ClickHouse 负责「全量历史 + 聚合」，两者通过 FDW 或表函数连成一条双向链路；把 3000 万行成交历史塞进 Postgres 去跑分析，结果只会是两边都不好用。
- **FDW 的价值在推下推，不在省连接数**：它把 ClickHouse 伪装成一张 Postgres 外部表，但如果查询没能下推，一次前端点击就可能退化成拉取整表。用参数化视图把复杂逻辑封在 ClickHouse 侧，是这个模式能上生产的前提。
- **参数化视图的代价要接受**：示例里为了让三种过滤维度共用一个视图，用 `OR` 加「无效值 `X`」的写法，代价是每次都要多匹配两列（示例中 75MB → 201MB 扫描）。在视图里为每种过滤维度各写一个版本会更省，但 DDL 数量翻倍。
- **默认值与 Alpha 状态**：Supabase 的 ClickHouse Wrapper 当时处于 Alpha，参数化视图的下推支持也有限；上线前务必确认你所用版本的推下推能力，而不是假设它一定生效。
- **回灌走 ClickHouse 拉取**：用 `postgresql()` 表函数按 `sold_date` 增量拉取，比在 Postgres 写事务里同步调用外部系统更可控——批次大小和重试节奏都留在分析侧。

一句话：能用 SQL 解决就别引入第二个客户端，但前提是你确定那句 SQL 真的跑在 ClickHouse 上。
