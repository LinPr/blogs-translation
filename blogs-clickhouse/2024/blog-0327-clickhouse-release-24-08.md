# ClickHouse 24.8 LTS 版本发布

> 原文标题：ClickHouse Release 24.8 LTS
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-08
> 发布日期：2024-09-03
> 原文作者：ClickHouse

---

## 核心要点

- 24.8 是 **LTS（长期支持）版本**，发布后支持 12 个月，包含 **19 项新功能、18 项性能优化、65 个 bug 修复**。
- 实验性 **`JSON` 数据类型**正式登场：底层依赖 `Variant` 与 `Dynamic`，支持按路径读取为稠密子列；点号语法读字面值，`.^` 读子对象，`.:<Type>` 假定类型，`::<Type>` 强转。
- 新增表级设置 **`deduplicate_merge_projection_mode`**，取值 `throw` / `drop` / `rebuild`，解决 projection 在 `ReplacingMergeTree`、`AggregatingMergeTree` 的非平凡后台 merge 后与主表失同步的问题。
- 实验性 **`TimeSeries` 表引擎**让 ClickHouse 直接接收 Prometheus 的 `remote-write` 并提供 `remote-read`，一张 `ENGINE=TimeSeries` 表会自动派生 `data`、`tags`、`metrics` 三张内表。
- 改版后的 **Kafka 引擎**把 offset 交给 ClickHouse Keeper 管理，实现消息的 exactly-once 处理，失败重试不会产生重复。
- 对 Join 表执行 `OPTIMIZE TABLE` 可把内存占用降低约 **30%**；非等值 join 条件新增 `LEFT`/`RIGHT` `SEMI`/`ANTI`/`ANY` 等更多 strictness 支持。

## 导读

24.8 是 2024 年的 LTS 版本，因此这份发布说明的重点不只是"这个月加了什么"，更是"未来一年可依赖什么"。三个大件值得关注：重写后的 `JSON` 类型第一次以实验形态可用（后面 24.10 会拿它和 MongoDB 做正面比较）、`TimeSeries` 引擎把 Prometheus 的读写协议接进了 ClickHouse、以及 Kafka 引擎借助 Keeper 实现了端到端 exactly-once。此外还有个容易被忽略但很实用的改动——projection 终于在数据被 merge 改写后有了明确的处理策略，不再是"静默失同步"。读完你应能判断哪些特性可以上生产、哪些还得等。

---

又过了一个月，又到了新版本发布的时候！

ClickHouse 24.8 包含 **19 项新功能** 🎁 **18 项性能优化** 🛷 **65 个 bug 修复** 🐛

这是一个 LTS（Long Term Support，长期支持）版本，意味着它会在发布后获得 12 个月的支持。要了解更多关于 Stable 与 LTS 版本的区别，[见文档](https://clickhouse.com/docs/en/faq/operations/production#how-to-choose-between-clickhouse-releases)。

在这个版本里，我们带来了全新改版的 `JSON` 类型、面向时序数据的表引擎、Kafka 消息的 exactly-once 处理，当然还有 join 方面的改进！

## 新贡献者

一如既往，我们要特别欢迎 24.9 中所有的新贡献者！ClickHouse 的流行很大程度上归功于社区贡献者的努力。看到社区不断壮大，总是让人心生敬意。

以下是新贡献者的名字：

_Graham Campbell, Halersson Paris, Jacob Reckhard, Lennard Eijsackers, Miсhael Stetsyuk, Peter Nguyen, Ruihang Xia, Samuele Guerrini, Sasha Sheikin, Vladimir Varankin, Zhukova,  Maria, heguangnan, khodyrevyurii, sakulali, shiyer7474, xc0derx, zoomxi_

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

<iframe width="768" height="432" src="https://www.youtube.com/embed/AeLmp2jc51k?si=N19xBo7Q7bUKxUwI" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

你也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/release_24.8/)。

## JSON 数据类型

### 由 Pavel Kruglov 贡献

这个版本发布了新的 [JSON 数据类型](https://clickhouse.com/docs/en/sql-reference/data-types/newjson) 的实验版本。这项工作已经推进了一段时间，在前几篇发布说明里我们聊过它所依赖的两种类型——[Variant](https://clickhouse.com/docs/en/sql-reference/data-types/variant) 和 [Dynamic](https://clickhouse.com/docs/en/sql-reference/data-types/dynamic)。

`JSON` 数据类型用于存放半结构化数据：每一行的结构可能与其他行不同，或者我们不想把它拆成一个个独立列。

要使用 `JSON` 数据类型，需要开启以下设置：

```sql
SET allow_experimental_json_type=1;
```

我们用 StatsBomb [提供的一份足球数据集](https://github.com/statsbomb/open-data/tree/master?tab=readme-ov-file)来试这个功能。该数据集包含比赛、阵容和事件。

对我们来说最有趣的是事件数据。这些事件可以是传球、解围、封堵，或者比赛中可能发生的其他事情。同一类型的事件结构相同，但不同事件类型的字段不同。

如果你想跟着做，可以运行以下命令下载数据集：

```bash
wget https://github.com/statsbomb/open-data/archive/refs/heads/master.zip
```

接下来快速看一眼要处理的数据。我们以 `JsonAsObject` 格式读取，这样 ClickHouse 不会去推断 JSON 中每个属性的类型。

```sql
SELECT
    replaceRegexpAll(splitByRegexp('/', _file)[-1], '.json', '') AS matchId,
    json
FROM file('master.zip :: **/data/events/*.json', JSONAsObject)
LIMIT 1
FORMAT Vertical

Row 1:
──────
matchId: 15946
json:    {"duration":0,"id":"9f6e2ecf-6685-45df-a62e-c2db3090f6c1","index":"1","minute":"0","period":"1","play_pattern":{"id":"1","name":"Regular Play"},"possession":"1","possession_team":{"id":"217","name":"Barcelona"},"second":"0","tactics":{"formation":"442","lineup":[{"jersey_number":"1","player":{"id":"20055","name":"Marc-André ter Stegen"},"position":{"id":"1","name":"Goalkeeper"}},{"jersey_number":"2","player":{"id":"6374","name":"Nélson Cabral Semedo"},"position":{"id":"2","name":"Right Back"}},{"jersey_number":"3","player":{"id":"5213","name":"Gerard Piqué Bernabéu"},"position":{"id":"3","name":"Right Center Back"}},{"jersey_number":"23","player":{"id":"5492","name":"Samuel Yves Umtiti"},"position":{"id":"5","name":"Left Center Back"}},{"jersey_number":"18","player":{"id":"5211","name":"Jordi Alba Ramos"},"position":{"id":"6","name":"Left Back"}},{"jersey_number":"5","player":{"id":"5203","name":"Sergio Busquets i Burgos"},"position":{"id":"9","name":"Right Defensive Midfield"}},{"jersey_number":"4","player":{"id":"5470","name":"Ivan Rakitić"},"position":{"id":"11","name":"Left Defensive Midfield"}},{"jersey_number":"20","player":{"id":"6379","name":"Sergi Roberto Carnicer"},"position":{"id":"12","name":"Right Midfield"}},{"jersey_number":"11","player":{"id":"5477","name":"Ousmane Dembélé"},"position":{"id":"16","name":"Left Midfield"}},{"jersey_number":"9","player":{"id":"5246","name":"Luis Alberto Suárez Díaz"},"position":{"id":"22","name":"Right Center Forward"}},{"jersey_number":"10","player":{"id":"5503","name":"Lionel Andrés Messi Cuccittini"},"position":{"id":"24","name":"Left Center Forward"}}]},"team":{"id":"217","name":"Barcelona"},"timestamp":"00:00:00.000","type":{"id":"35","name":"Starting XI"}}
```

这一行代表一个 `Starting XI` 事件，但还存在着几百种其他事件类型。下面看看如何把这些数据加载进 ClickHouse。

接着我们要创建 `events` 表。其中 `json` 列存放每个事件的 JSON，`matchId` 列存放比赛 id（从文件名中提取）。

创建 ClickHouse 表时必须定义排序键，它会影响数据在磁盘上的排序方式。我们的排序键用球队 id，可以从 `possession_team.id` 取到。

目前还不能把嵌套字段直接作为表的排序键，但这个特性[已列入未来版本的计划](https://github.com/ClickHouse/ClickHouse/issues/68428)。眼下我们先建一个 `MATERIALIZED` 类型的列，从 JSON 列里取值，再用这个物化列作为排序键。建表语句如下：

```sql
CREATE TABLE events
(
    matchId String,
    json JSON,
    possession_team_id String MATERIALIZED getSubcolumn(json, 'possession_team.id')
)
ENGINE = MergeTree
ORDER BY possession_team_id;
```

然后可以把前面那条 `SELECT` 复制过来，前面加上 `INSERT INTO events` 来加载数据：

```sql
INSERT INTO events
SELECT
    replaceRegexpAll(splitByRegexp('/', _file)[-1], '.json', '') AS matchId,
    json
FROM file('master.zip :: **/data/events/*.json', JSONAsObject)

0 rows in set. Elapsed: 72.967 sec. Processed 12.08 million rows, 10.39 GB (165.60 thousand rows/s., 142.42 MB/s.)
Peak memory usage: 3.52 GiB.
```

从输出看，加载 1200 万条事件花了一分多钟。之后我们就可以用 JSON 点号语法写查询，找出最流行的事件类型：

```sql
SELECT
    json.type.name,
    count() AS count
FROM events
GROUP BY ALL
ORDER BY count DESC
LIMIT 10

┌─json.type.name─┬───count─┐
│ Pass           │ 3358652 │
│ Ball Receipt*  │ 3142664 │
│ Carry          │ 2609610 │
│ Pressure       │ 1102075 │
│ Ball Recovery  │  363161 │
│ Duel           │  255791 │
│ Clearance      │  157713 │
│ Block          │  130858 │
│ Dribble        │  121105 │
│ Goal Keeper    │  105390 │
└────────────────┴─────────┘
```

点号语法在我们想读取字面值时很有用，但读取子对象时不行。例如下面这条查询统计最流行的 `possession_team`：

```sql
SELECT
    json.possession_team AS team,
    count()
FROM events
GROUP BY team
ORDER BY count() DESC
LIMIT 10

┌─team─┬──count()─┐
│ ᴺᵁᴸᴸ │ 12083338 │
└──────┴──────────┘
```

嗯，全是 null！

出于性能考虑，点号语法不读取嵌套对象。数据的存储方式让按路径读取字面值非常高效，但按路径读取整个子对象需要多得多的数据，有时还会更慢。

当我们想返回一个对象时，需要用 `.^` 代替。这个特殊语法只能用来从 `JSON` 数据类型的字段中读取嵌套对象：

```sql
SELECT
    json.^possession_team AS team,
    count()
FROM events
GROUP BY team
ORDER BY count() DESC
LIMIT 10

┌─team──────────────────────────────────────┬─count()─┐
│ {"id":"217","name":"Barcelona"}           │ 1326515 │
│ {"id":"131","name":"Paris Saint-Germain"} │  239930 │
│ {"id":"1","name":"Arsenal"}               │  154789 │
│ {"id":"904","name":"Bayer Leverkusen"}    │  147473 │
│ {"id":"220","name":"Real Madrid"}         │  135421 │
│ {"id":"968","name":"Arsenal WFC"}         │  131637 │
│ {"id":"746","name":"Manchester City WFC"} │  131017 │
│ {"id":"971","name":"Chelsea FCW"}         │  115761 │
│ {"id":"212","name":"Atlético Madrid"}     │  110893 │
│ {"id":"169","name":"Bayern Munich"}       │  104804 │
└───────────────────────────────────────────┴─────────┘
```

如果你在路径上连续穿过多个嵌套子对象、并想返回其中一个子对象，只需要在路径的第一个对象上用 `.^` 语法。例如：

```sql
select json.^pass.body_part AS x, toTypeName(x)
FROM events
LIMIT 1;

┌─x───────────────────────────────┬─toTypeName(x)─┐
│ {"id":"40","name":"Right Foot"} │ JSON          │
└─────────────────────────────────┴───────────────┘
```

这个语法只用于返回对象。若拿它去返回字面值，你会得到一个空的 JSON 对象：

```sql
SELECT
    json.^possession_team.name AS team, toTypeName(team),
    count()
FROM events
GROUP BY team
ORDER BY count() DESC
LIMIT 10;

┌─team─┬─toTypeName(team)─┬──count()─┐
│ {}   │ JSON             │ 12083338 │
└──────┴──────────────────┴──────────┘
```

我们[计划新增一个操作符](https://github.com/ClickHouse/ClickHouse/issues/68428) `.$`，它会把字面值和子对象作为单个子列一起返回。

当我们返回字面值时，其类型是 `Dynamic`。可以用 `dynamicType` 函数确定每个值的底层类型：

```sql
SELECT
    json.possession_team.name AS team,
    dynamicType(team) AS teamType,
    json.duration AS duration,
    dynamicType(duration) AS durationType
FROM events
LIMIT 1

┌─team────┬─teamType─┬─duration─┬─durationType─┐
│ Arsenal │ String   │ 0.657763 │ Float64      │
└─────────┴──────────┴──────────┴──────────────┘
```

我们还可以用后缀 `.:<Type>` 来假定一个数据类型，用 `::<Type>` 来强制转换到某个数据类型。

```sql
SELECT
    json.possession_team.name AS team,
    toTypeName(team),
    json.possession_team.name.:String AS teamAssume,
    toTypeName(teamAssume) AS assumeType,
    json.possession_team.name::String AS teamCast,
    toTypeName(teamCast) AS castType
FROM events
LIMIT 1;

┌─team────┬─toTypeName(team)─┬─teamAssume─┬─assumeType───────┬─teamCast─┬─castType─┐
│ Arsenal │ Dynamic          │ Arsenal    │ Nullable(String) │ Arsenal  │ String   │
└─────────┴──────────────────┴────────────┴──────────────────┴──────────┴──────────┘
```

最后还有一点值得注意：`JSON` 数据类型的列可以进一步配置。例如，如果我们想在存储时排除 JSON 对象中的某些部分，可以用 `SKIP` 和 `SKIP REGEXP` 在 JSON 路径解析时跳过特定路径。

例如下面这条建表语句跳过了 `pass.body_part` 路径以及任何以字母 `t` 开头的路径：

```sql
CREATE TABLE events2
(
    matchId String,
    json JSON(
      SKIP pass.body_part,
      SKIP REGEXP 't.*'
    ),
    possession_team_id String MATERIALIZED getSubcolumn(json, 'possession_team.id')
)
ENGINE = MergeTree
ORDER BY possession_team_id;
```

当向带额外设置的 `JSON` 列导入数据时，ClickHouse 不会自动把传入数据转换成正确的类型，不过这会在未来版本修复。眼下我们需要在导入查询里显式声明 `JSON` 列的类型：

```sql
INSERT INTO events2
SELECT
    replaceRegexpAll(splitByRegexp('/', _file)[-1], '.json', '') AS matchId,
    json
FROM file(
  'master.zip :: **/data/events/*.json',
  JSONAsObject,
  '`json` JSON(SKIP `pass.body_part`, SKIP REGEXP \'t.*\')'
);

0 rows in set. Elapsed: 75.122 sec. Processed 12.08 million rows, 10.39 GB (160.85 thousand rows/s., 138.33 MB/s.)
Peak memory usage: 3.52 GiB.
```

如果查询 `events2`，会看到那些子路径已经不在了：

```sql
SELECT json.^pass AS pass
FROM events3
WHERE empty(pass) != true
LIMIT 3
FORMAT Vertical;

Row 1:
──────
pass: {"angle":-3.1127546,"end_location":[49.6,39.7],"height":{"id":"1","name":"Ground Pass"},"length":10.404326,"recipient":{"id":"401732","name":"Jaclyn Katrina Demis Sawicki"},"type":{"id":"65","name":"Kick Off"}}

Row 2:
──────
pass: {"angle":2.9699645,"end_location":[28,44.2],"height":{"id":"1","name":"Ground Pass"},"length":22.835499,"recipient":{"id":"401737","name":"Hali Moriah Candido Long"}}

Row 3:
──────
pass: {"angle":-1.7185218,"end_location":[27.1,27.1],"height":{"id":"1","name":"Ground Pass"},"length":16.984993,"recipient":{"id":"389446","name":"Jessika Rebecca Macayan Cowart"}}
```

我们也可以为路径提供类型提示：

```sql
CREATE TABLE events3
(
    matchId String,
    json JSON(
      pass.height.name String,
      pass.height.id Int64
    ),
    possession_team_id String MATERIALIZED getSubcolumn(json, 'possession_team.id')
)
ENGINE = MergeTree
ORDER BY possession_team_id;
```

还有几个设置项：`max_dynamic_paths` 和 `max_dynamic_types`。它们控制数据在磁盘上的存储方式，细节可参阅 [JSON 数据类型文档](https://clickhouse.com/docs/en/sql-reference/data-types/newjson)。

> 💡 **译注**：`.^` 和 `.` 的差异不是语法糖，而是存储模型的直接暴露。`JSON` 列在内部把每个 JSON 路径拆成一个独立的稠密子列——`json.type.name` 是真实的一列，读取它只需要读那一列，所以快。但「整个子对象」在磁盘上并不作为一个整体存在，要还原它就得把该对象下所有子列拼起来，成本高且在路径爆炸时不可控，因此默认不提供。理解了这一点，也就理解了为什么它「有时更慢」，以及 `.$`（同时返回字面值和子对象）为什么需要新增一个操作符而不是改 `.` 的语义。

## merge 期间对 projection 的控制

### 由 ShiChao Jin 贡献

ClickHouse 中的表可以有「projection」，即与原始表保持同步的隐藏表副本。projection 通常有不同的主键（因而行序也不同），也可以在其中增量地预先计算聚合值。

当用户执行查询时，ClickHouse 会在读取原始表和读取它的某个 projection 之间做选择。如下图所示：

![0_24.8blog.png](https://clickhouse.com/uploads/0_24_8blog_599e91ec01.png)

读原始表还是读某个 projection，是**按每个表 part 单独决策**的。ClickHouse 总体上追求尽可能少读数据，并采用了一些技巧来判断从哪个 part 读最好，例如对 part 的主键做采样。在某些情况下，源表 part 并没有对应的 projection part。这会发生，是因为在 SQL 里为表创建 projection 默认是「惰性」的——它只影响新插入的数据，已有的 part 保持不变。

下图给出一个更具体的例子：查询按城镇和街道分组计算[英国房产成交](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)的最高价格：

![1_24.8blog.png](https://clickhouse.com/uploads/1_24_8blog_6af7037dcc.png)

由于其中一个 projection 已经包含预计算的聚合值，ClickHouse 会尝试读对应的 projection part，避免在查询时再做一次聚合。如果某个 part 缺少对应的 projection part，查询执行就回退到原始 part。

但如果原始表中的行因为非平凡的数据 part 后台 merge 而以非平凡的方式发生了变化呢？

例如，假设表使用 ClickHouse 的 `ReplacingMergeTree` 表引擎。如果 merge 过程中在多个输入 part 里检测到同一行，只有最新版本（来自最近插入的 part）会被保留，所有旧版本都会被丢弃。

类似地，如果表使用 `AggregatingMergeTree` 表引擎，merge 操作可能把输入 part 中的相同行（按主键值判定）折叠成一行，以更新部分聚合状态。

在 ClickHouse v24.8 之前，projection part 要么静默地与主数据失同步，要么某些操作（例如 update 和 delete）完全无法执行——如果表有 projection，数据库会自动抛异常。

从 v24.8 起，新的表级设置 `deduplicate_merge_projection_mode` 控制当上述非平凡后台 merge 操作发生在原始表的 part 上时的行为。

Delete mutation 是另一类会丢弃原始表 part 中行的 part merge 操作。从 v24.7 起，我们也有一个设置来控制由 lightweight delete 触发的 delete mutation 的行为：`lightweight_mutation_projection_mode`。

下面是 `deduplicate_merge_projection_mode` 与 `lightweight_mutation_projection_mode` 的可选值：

- `throw`：抛出异常，阻止 projection part 失同步。
- `drop`：丢弃受影响的 projection 表 part。查询在这些受影响的 projection part 上会回退到原始表 part。
- `rebuild`：重建受影响的 projection part，使其与原始表 part 中的数据保持一致。

我们用两张图演示 `drop` 行为。第一张图展示原始表 data part 中的一行被删除（通过执行 mutation merge 操作）。为防止 projection part 失同步，相关的 projection 表 data part 也被删除：

![2_24.8blog.png](https://clickhouse.com/uploads/2_24_8blog_ef0b7cbcb8.png)

上面那个聚合查询示例仍然能跑（只是变慢）——在找不到 projection part 的 part 上，它会直接回退到原始表 part。不过只要 projection part 仍然存在，查询执行就会优先选它而不是原始表 part：

![3_24.8blog.png](https://clickhouse.com/uploads/3_24_8blog_16a95e59fe.png)

如果 `deduplicate_merge_projection_mode` 设为 `rebuild`，ClickHouse 会重建与被修改的原始表 data part 相关联的 projection 表 data part：

![4_24.8blog.png](https://clickhouse.com/uploads/4_24_8blog_3715c468bc.png)

注意，这一行为相比增量物化视图是一个显著优势——后者与 projection 类似，但增量物化视图只在原始表有新数据插入时才会响应并同步。当原始表的数据被更新、删除、替换时，物化视图会（静默地）失同步。

> 💡 **译注**：projection 的定位是「查询加速器」而非「数据副本」，所以它并不承担与主表严格一致的义务——问题是过去这种不一致是沉默发生的，用户看到的结果对不对全凭运气。把行为显式化成三个枚举值，本质是把「性能 vs 正确性」的选择权交还给用户：`throw` 最保守（宁可让写入失败也不让结果错），`drop` 牺牲该 part 的加速效果换正确结果，`rebuild` 用一次重建开销换两者兼得。生产环境里如果 projection 存的是聚合值，`drop` 比 `rebuild` 更安全——回退到原始表只是慢一点，而重建期间的计算如果依赖被覆盖的数据行，结果可能反而不对。

## TimeSeries 表引擎

### 由 Vitaly Baranov 贡献

这个版本还引入了 `TimeSeries` 表引擎。它让你可以用 ClickHouse 作为 Prometheus 的存储后端，走 `remote-write` 协议写入。Prometheus 也可以用 `remote-read` 协议从 ClickHouse 查询数据，如下图所示。

![5_24.8blog.png](https://clickhouse.com/uploads/5_24_8blog_d62da0e02b.png)

`TimeSeries` 表引擎是实验性特性，因此必须设置 `allow_experimental_time_series_table` 来启用。我们通过服务器配置文件来做：

_config.d/allow_experimental_time_series.xml_
```xml
<clickhouse>
    <profiles>
        <default>
            <allow_experimental_time_series_table>1</allow_experimental_time_series_table>
        </default>
    </profiles>
</clickhouse>
```

我们还需要另做一些配置，来启用 ClickHouse 中的 `remote_write` 与 `remote_read` 端点。

_config.d/prometheus.xml_
```xml
<clickhouse>
    <prometheus>
        <port>9092</port>
        <handlers>
            <my_rule_1>
                <url>/write</url>
                <handler>
                    <type>remote_write</type>
                    <table>default.prometheus</table>
                </handler>
            </my_rule_1>
            <my_rule_2>
                <url>/read</url>
                <handler>
                    <type>remote_read</type>
                    <table>default.prometheus</table>
                </handler>
            </my_rule_2>
        </handlers>
    </prometheus>
</clickhouse>
```

然后就可以启动 ClickHouse 了。我们应该会在日志输出中看到以下行：

```
2024.08.27 15:41:19.970465 [ 14489686 ] {} <Information> Application: Listening for Prometheus: http://[::1]:9092
...
2024.08.27 15:41:19.970523 [ 14489686 ] {} <Information> Application: Listening for Prometheus: http://127.0.0.1:9092
```

接着用 ClickHouse Client 连到服务器，执行以下查询：

```sql
CREATE TABLE prometheus ENGINE=TimeSeries;
```

执行这条查询会创建三张目标表：

- `data`，存放与某个标识符关联的时序数据
- `tags`，存放为每个指标名与标签组合计算出的标识符
- `metrics`，存放已采集指标的一些信息，包括这些指标的类型与描述

你可以运行以下查询看到这些表的名字：

```sql
SHOW TABLES

┌─name───────────────────────────────────────────────────┐
│ .inner_id.data.bcd5b4e6-01d3-45d1-ab27-bbe9de2bc74b    │
│ .inner_id.metrics.bcd5b4e6-01d3-45d1-ab27-bbe9de2bc74b │
│ .inner_id.tags.bcd5b4e6-01d3-45d1-ab27-bbe9de2bc74b    │
│ prometheus                                             │
└────────────────────────────────────────────────────────┘
```

现在启动 Prometheus，让它以一种极度「元」的方式采集自己的数据。配置文件如下：

_prometheus.yml_
```yml
global:
  scrape_interval:     15s
  external_labels:
    monitor: 'codelab-monitor'

scrape_configs:
  - job_name: 'prometheus'
    scrape_interval: 5s
    static_configs:
      - targets: ['localhost:9090']

remote_write:
  - url: "http://localhost:9092/write"

remote_read:
  - url: "http://localhost:9092/read"
```

要注意的重点是 `remote_write` 和 `remote_read`，它们指向运行在 ClickHouse Server 上的 HTTP 端点。你可以[下载 Prometheus](https://prometheus.io/download/)，解压 tar/zip 文件后运行类似下面的命令：

```bash
./prometheus-2.54.0.darwin-amd64/prometheus --config prometheus.yml
```

然后我们可以在 Prometheus 里查看指标，或者在 ClickHouse 里使用一些表函数。这些表函数以 `timeSeries` 为前缀，接受 `TimeSeries` 表名作为参数。第一个是 `timeSeriesMetrics`，它列出所有指标：

```sql
SELECT *
FROM timeSeriesMetrics(prometheus)
LIMIT 3
FORMAT Vertical

Query id: 07f4cce2-ad47-45e1-b0e3-6903e474d76c

Row 1:
──────
metric_family_name: go_gc_cycles_automatic_gc_cycles_total
type:               counter
unit:
help:               Count of completed GC cycles generated by the Go runtime.

Row 2:
──────
metric_family_name: go_gc_cycles_forced_gc_cycles_total
type:               counter
unit:
help:               Count of completed GC cycles forced by the application.

Row 3:
──────
metric_family_name: go_gc_cycles_total_gc_cycles_total
type:               counter
unit:
help:               Count of all completed GC cycles.
```

另外还有 `timeSeriesData` 和 `timeSeriesTags`，两者最好一起查询：

```sql
SELECT *
FROM timeSeriesData(prometheus) AS data
INNER JOIN timeSeriesTags(prometheus) AS tags ON tags.id = data.id
WHERE metric_name = 'prometheus_tsdb_head_chunks_created_total'
LIMIT 1
FORMAT Vertical

Row 1:
──────
id:          a869dbe8-ba86-1416-47d3-c51cda7334b1
timestamp:   2024-08-27 15:54:46.655
value:       8935
tags.id:     a869dbe8-ba86-1416-47d3-c51cda7334b1
metric_name: prometheus_tsdb_head_chunks_created_total
tags:        {'instance':'localhost:9090','job':'prometheus','monitor':'codelab-monitor'}
min_time:    2024-08-27 13:46:05.725
max_time:    2024-08-27 16:00:26.649
```

在未来的版本中，我们还会实现 `/query` 端点，让你可以直接对 ClickHouse 发起 Prometheus 风格的查询。

## Join 改进

既然[每一个](https://presentations.clickhouse.com/release_24.5/index.html#28) ClickHouse 版本都包含 JOIN 改进，ClickHouse v24.8 也不例外，带来了更多增强。

### 非等值条件下更多 JOIN strictness 变体

### 由 Lgbo-USTC 贡献

ClickHouse v24.5 [引入](https://clickhouse.com/blog/clickhouse-release-24-05#non-equal-join)了在 JOIN 的 `ON` 子句中使用非等值条件的实验性支持。这个版本支持更多 join strictness（`LEFT`/`RIGHT` `SEMI`/`ANTI`/`ANY` JOIN）在涉及左右两表列的非等值条件下工作。

### 对 Join 表执行 OPTIMIZE 以减少内存占用

### 由 Duc Canh Le 贡献

使用 [join 表引擎](https://clickhouse.com/docs/en/engines/table-engines/special/join)的 ClickHouse 表，内部会持有一张[用右侧表数据预计算好的内存哈希表](https://clickhouse.com/blog/clickhouse-fully-supports-joins-hash-joins-part2#hash-join)，随时可供 JOIN 使用。

在 ClickHouse v24.8 中，你可以对 Join 表执行 [OPTIMIZE TABLE](https://clickhouse.com/docs/en/sql-reference/statements/optimize) 语句，通过更好的打包方式降低内存占用。这可以把表的内存占用减少 30%。

## 新的 Kafka 引擎

### 由 János Benjamin Antal 贡献

我们还带来了新的实验性 Kafka 引擎。这个版本让 Kafka 消息的 exactly-once 处理成为可能。

在现有的引擎里，Kafka offset 通过非原子提交同时存放在 Kafka 和 ClickHouse 中。这使得在重试的情况下有可能出现重复。

在新版本里，offset 由 ClickHouse Keeper 管理。如果一次插入尝试失败，它会取同一块数据重复插入，而不论失败原因是网络还是服务器故障。

我们可以通过以下设置启用新引擎：

```sql
CREATE TABLE ... ENGINE = Kafka(
    'localhost:19092', 'topic', 'consumer', 'JSONEachRow')
SETTINGS
    kafka_keeper_path = '/clickhouse/{database}/kafka',
    kafka_replica_name = 'r1';
```

---

## 总结

- **24.8 是 LTS，值得作为一年期的升级基线**：新功能里 `JSON` 与 `TimeSeries` 都还是实验性（需显式打开开关），Kafka 新引擎也是实验性的，真正可以直接上生产的是 projection 的 merge 行为控制、Join 表 `OPTIMIZE` 和非等值 join 的 strictness 扩展。
- **`JSON` 类型的取舍在「路径」**：按路径读字面值又快又省，读整个子对象要靠 `.^` 且代价高；`SKIP` / `SKIP REGEXP` 与 `max_dynamic_paths` 是用来控制子列数量爆炸的阀门——路径基数失控时存储会膨胀。
- **导入带自定义配置的 `JSON` 列时必须显式声明列类型**，这是本版本的一个已知限制，否则额外设置不生效。
- **projection 三态要按场景选**：`throw` 保正确性但会让写入失败；`drop` 用「回退到原始 part」换正确性，是最稳的生产选择；`rebuild` 兼顾两者但要付重建成本。
- **`TimeSeries` 引擎只实现了 `remote-write` / `remote-read`**，`/query` 端点还没做，因此 Prometheus 侧的 PromQL 查询暂时仍要回 Prometheus 执行。
- **Kafka exactly-once 依赖 ClickHouse Keeper**：`kafka_keeper_path` 指向的那份状态成了新的关键依赖，Keeper 不可用时投递会停摆，这一点在规划高可用时要一并考虑。
