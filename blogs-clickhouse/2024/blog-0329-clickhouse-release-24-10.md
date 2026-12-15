# ClickHouse 24.10 版本发布

> 原文标题：ClickHouse Release 24.10
> 原文链接：https://clickhouse.com/blog/clickhouse-release-24-10
> 发布日期：2024-11-06
> 原文作者：ClickHouse

---

## 核心要点

- 24.10 包含 **25 项新功能、15 项性能优化、60 个 bug 修复**。
- `clickhouse-local` 新增 `--copy`（等价于 `SELECT * FROM table`）与 `--implicit-select`（计算器模式，表达式无需 `SELECT` 前缀）；新增 `CLONE AS` 子句可近乎瞬时克隆大表且不额外占存储——实现方式是为新表创建指向原表 part 的硬链接，因为 ClickHouse 的 data part 不可变。
- 可刷新物化视图（Refreshable Materialized Views）**转为生产可用**，并支持 Replicated 数据库引擎。
- S3 与 Azure 上的直访文件和 data lake 表新增**文件系统缓存**，条目按 `path + ETag` 识别，逐出策略为 LRU；同一查询 `S3GetObject` 请求数从 186 降到 0。
- MongoDB 集成重构：支持全部 MongoDB 数据类型、`WHERE` 与 `ORDER BY` 下推、`mongodb://` 连接串。
- JSON 重写基本完成：**6.93 亿条 GitHub 事件文档**（未压缩约 2.4 TB）在 ClickHouse 上聚合排序耗时 **7.3 秒**、峰值内存 **7.33 MiB**；同样数据在 MongoDB 8.0 上耗时约 4 小时，慢约 2000 倍。

## 导读

24.10 是 2024 年内容最重的一次发布。正文前半是三个提升日常效率的小改动（`--copy`、计算器模式、`CLONE AS`），后半是两件大事：可刷新物化视图终于摘掉实验标签，以及一篇把 ClickHouse 的 `JSON` 类型和 MongoDB 8.0 放在同一硬件上做正面基准的加长"番外"。那组数字很极端——同样 6.93 亿条文档做一次 group by 加排序，ClickHouse 7.3 秒、MongoDB 约 4 小时——读的时候值得留意它测的到底是什么场景：无 schema、无索引、纯 ad-hoc 分析。这不是"哪个数据库更好"的结论，而是"列式存储在这个特定负载上省掉了什么"。

---

又过了一个月，又到了新版本发布的时候！

ClickHouse 24.10 包含 **25 项新功能 🍘 15 项性能优化 🐛 60 个 bug 修复 🎃**

在这个版本里，clickhouse-local 因为新的 copy 与 calculator 模式而更加好用。可刷新物化视图转为生产可用，远程文件现在可以缓存，表克隆也被简化了。

## 新贡献者

一如既往，我们要特别欢迎 24.9 中所有的新贡献者！ClickHouse 的流行很大程度上归功于社区贡献者的努力。看到社区不断壮大，总是让人心生敬意。

以下是新贡献者的名字：

_Alsu Giliazova, Baitur, Baitur Ulukbekov, Damian Kula, DamianMaslanka5, Daniil Gentili, David Tsukernik, Dergousov Maxim, Diana Carroll, Faizan Patel, Hung Duong, Jiří Kozlovský, Kaushik Iska, Konstantin Vedernikov, Lionel Palacin, Mariia Khristenko, Miki Matsumoto, Oleg Galizin, Patrick Druley, SayeedKhan21, Sharath K S, Shichao, Shichao Jin, Vladimir Cherkasov, Vladimir Valerianov, Z.H., aleksey, alsu, johnnyfish, kurikuQwQ, kylhuk, lwz9103, scanhex12, sharathks118, singhksandeep25, sum12, tuanpach_

提示：如果你好奇这份名单是怎么生成的……[点这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

<iframe width="768" height="432" src="https://www.youtube.com/embed/AamIAjURp4U?si=EbXKpozjZi91zSpa" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>

你也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/release_24.10/)。

## clickhouse-local 简化文件转换

### 由 Denis Hananein 贡献

ClickHouse 有多种形态，其中之一是 [clickhouse-local](https://clickhouse.com/docs/en/operations/utilities/clickhouse-local)，它让你无需安装数据库服务器，就能用 SQL 对本地和远程文件做快速处理。下图展示了 ClickHouse 的各种形态：

![Google Keep Note (1).png](https://clickhouse.com/uploads/Google_Keep_Note_1_f4b29eae30.png)

clickhouse-local 现在有了一个新参数 `--copy`，它是 `SELECT * FROM table` 的快捷方式。这意味着在格式之间转换数据变得超级简单。

我们从 GitHub 仓库 [datablist/sample-csv-files](https://github.com/datablist/sample-csv-files?tab=readme-ov-file) 下载那份 100 万人的 CSV 文件，然后运行下面这条查询就能生成文件的 Parquet 版本：

```bash
clickhouse -t --copy < people-1000000.csv > people.parquet
```

我们可以运行下面这条查询来探索新文件：

```bash
clickhouse -f PrettyCompact \
"SELECT \"Job Title\", count()
 FROM 'people.parquet'
 GROUP BY ALL
 ORDER BY count() DESC
 LIMIT 10"

    ┌─Job Title───────────────────────────────────┬─count()─┐
 1. │ Dealer                                      │    1684 │
 2. │ IT consultant                               │    1678 │
 3. │ Designer, ceramics/pottery                  │    1676 │
 4. │ Pathologist                                 │    1673 │
 5. │ Pharmacist, community                       │    1672 │
 6. │ Biochemist, clinical                        │    1669 │
 7. │ Chief Strategy Officer                      │    1663 │
 8. │ Armed forces training and education officer │    1661 │
 9. │ Archaeologist                               │    1657 │
10. │ Education officer, environmental            │    1657 │
    └─────────────────────────────────────────────┴─────────┘
```

反过来，如果我们想把数据从 CSV 转成 JSON lines 格式，可以这样做：

```bash
clickhouse -t --copy < people-1000000.csv > people.jsonl
```

看一眼新文件：

```bash
head -n3 people.jsonl

{"Index":"1","User Id":"9E39Bfc4fdcc44e","First Name":"Diamond","Last Name":"Dudley","Sex":"Male","Email":"teresa26@example.org","Phone":"922.460.8218x66252","Date of birth":"1970-01-01","Job Title":"Photographer"}
{"Index":"2","User Id":"32C079F2Bad7e6F","First Name":"Ethan","Last Name":"Hanson","Sex":"Female","Email":"ufrank@example.com","Phone":"(458)005-8931x2478","Date of birth":"1985-03-08","Job Title":"Actuary"}
{"Index":"3","User Id":"a1F7faeBf5f7A3a","First Name":"Grace","Last Name":"Huerta","Sex":"Female","Email":"tiffany51@example.com","Phone":"(720)205-4521x7811","Date of birth":"1970-01-01","Job Title":"Visual merchandiser"}
```

## clickhouse-local 计算器模式

### 由 Alexey Milovidov 贡献

clickhouse-local 现在还有了「计算器模式」。你可以用 `--implicit-select` 参数让它直接执行表达式，不需要 `SELECT` 前缀。

例如，下面这个表达式求出 23 分钟之前的时间：

```bash
clickhouse --implicit-select -q "now() - INTERVAL 23 MINUTES"

2024-11-04 10:32:58
```

> 💡 **译注**：`--copy` 的价值不只是少打字。它的输入输出都走 stdin/stdout，配合 shell 重定向就成了一条纯粹的 UNIX 管道，于是「CSV 转 Parquet」这种原本要写脚本的事变成一行命令。而 `--copy` 之所以能这么做，是因为 `clickhouse-local` 本来就能按扩展名自动推断格式（`.csv` 进、`.parquet` 出），用户不需要显式写 `FORMAT`。理解这一点，就能把它当 `jq`／`csvtool` 一类工具用在任意 ETL 脚本里。

## 表克隆

### 由 Tuan Pach 贡献

想象一下，你几乎瞬间就能创建一张大表的一对一副本，还不需要额外存储。这在你想对数据做无风险实验的场景里很有用。

有了 [CLONE AS](https://clickhouse.com/docs/en/sql-reference/statements/create/table#with-a-schema-and-data-cloned-from-another-table) 子句，这件事比以往更容易。使用这个子句等同于创建一张空表，再把源表的所有 partition 挂上去。

执行克隆操作时，ClickHouse 不会为新表创建数据副本。它为新表创建新的 part，而这些新 part 是指向既有表 part 的硬链接。

ClickHouse 中的 data part 是不可变的，这意味着如果我们在任意一张表中新增或修改数据，另一张表不会受影响。

例如，假设我们有一张基于前面提到的 CSV 文件的 `people` 表：

```sql
CREATE TABLE people
ORDER BY Index AS
SELECT *
FROM 'people*.csv'
SETTINGS schema_inference_make_columns_nullable=0;
```

我们可以运行下面这条查询，把这张表克隆到另一张叫 `people2` 的表：

```sql
CREATE TABLE people2 CLONE AS people;
```

现在两张表包含相同的数据。

```sql
SELECT count()
FROM people

   ┌─count()─┐
1. │ 1000000 │
   └─────────┘

SELECT count()
FROM people2

   ┌─count()─┐
1. │ 1000000 │
   └─────────┘
```

但我们仍然可以独立地向它们添加数据。例如，把 CSV 文件中的所有行加到 `people2` 表：

```sql
INSERT INTO people2
SELECT *
FROM 'people*.csv';
```

现在统计每张表的记录数：

```sql
SELECT count()
FROM people

   ┌─count()─┐
1. │ 1000000 │
   └─────────┘

SELECT count()
FROM people2

   ┌─count()─┐
1. │ 2000000 │
   └─────────┘
```

> 💡 **译注**：克隆之所以能"零成本"，是因为它复用了 ClickHouse 最核心的一条不变量：part 一旦写完就永不修改，删除和更新都表现为「产生新 part、标记旧 part 失效」。硬链接把两个表的同名 part 指向同一份磁盘数据，谁都没有写入权限，因此不会互相污染。这也解释了它的边界：克隆之后两张表必须留在同一块存储上（硬链接不能跨文件系统），在对象存储上则会退化成普通的零拷贝引用；而且如果你要在大表克隆上做实验，记得实验产生的 mutation 会额外写数据，省下的只是初始那一次拷贝。

## 客户端中的实时指标

### 由 Maria Khristenko、Julia Kartseva 贡献

在 ClickHouse Client 或 clickhouse-local 中运行查询时，按下空格键就能看到更细粒度的运行状况。

例如，假设我们运行下面这条查询：

```sql
SELECT product_category, count() AS reviews,
       round(avg(star_rating), 2) as avg
FROM s3(
  's3://datasets-documentation/amazon_reviews/amazon_reviews_2015.snappy.parquet'
)
GROUP BY ALL
LIMIT 10;
```

如果在查询运行时按下空格键，我们会看到如下输出（原站以视频演示：`/uploads/2024_11_04_12_24_35_4a000bb349.mp4`）。

然后当查询结束时，它会显示以下统计信息：

```text
Event name                            Value
AddressesMarkedAsFailed               2
ContextLock                           32
InitialQuery                          1
QueriesWithSubqueries                 1
Query                                 1
S3Clients                             1
S3HeadObject                          2
S3ReadMicroseconds                    9.15 s
S3ReadRequestsCount                   52
S3WriteRequestsCount                  2
S3WriteRequestsErrors                 2
SchemaInferenceCacheHits              1
SchemaInferenceCacheSchemaHits        1
SelectQueriesWithSubqueries           1
SelectQuery                           1
StorageConnectionsCreated             17
StorageConnectionsElapsedMicroseconds 5.02 s
StorageConnectionsErrors              2
StorageConnectionsExpired             12
StorageConnectionsPreserved           47
StorageConnectionsReset               7
StorageConnectionsReused              35
TableFunctionExecute                  1
```

## 缓存远程文件

### 由 Kseniia Sumarokova 贡献

如果你曾运行过类似下面这样的查询：

```sql
SELECT
    product_category,
    count() AS reviews,
    round(avg(star_rating), 2) AS avg
FROM s3('s3://datasets-documentation/amazon_reviews/amazon_reviews_2015.snappy.parquet')
GROUP BY ALL
LIMIT 10;
```

你会注意到后续运行时会稍快一点，但快得有限。

这不再是问题了！从 24.10 开始，ClickHouse 为直接访问的文件以及 S3 和 Azure 上的 data lake 表提供缓存。

缓存条目由路径 + ETag 标识，ClickHouse 会缓存查询中引用到的那些列的数据。要启用它，需要在 ClickHouse Server 配置文件中加入以下配置（该特性目前对 ClickHouse Local 不生效）：

```xml
   <filesystem_caches>
        <cache_for_s3>
                <path>/data/s3_cache_clickhouse</path>
            <max_size>10Gi</max_size>
        </cache_for_s3>
    </filesystem_caches>
```

你可以运行 `SHOW FILESYSTEM CACHES` 确认 ClickHouse 已经识别到你的文件系统缓存。之后需要在运行查询时启用缓存并提供缓存名：

```sql
SELECT
    product_category,
    count() AS reviews,
    round(avg(star_rating), 2) AS avg
FROM s3('s3://datasets-documentation/amazon_reviews/amazon_reviews_2015.snappy.parquet')
GROUP BY ALL
LIMIT 10
SETTINGS enable_filesystem_cache = 1, filesystem_cache_name = 'cache_for_s3'
```

除了看查询耗时，你也可以在查询运行时按空格键查看 `S3*` 实时指标。下面是上面那条查询在没有缓存时的指标：

```text
S3Clients                                  1
S3GetObject                                186
S3ListObjects                              2
S3ReadMicroseconds                         16.21 s
S3ReadRequestsCount                        192
S3ReadRequestsErrors                       1
S3WriteMicroseconds                        475.00 us
S3WriteRequestsCount                       1
```

有缓存时：

```text
S3Clients                                 1
S3ListObjects                             2
S3ReadMicroseconds                        122.66 ms
S3ReadRequestsCount                       6
S3ReadRequestsErrors                      1
S3WriteMicroseconds                       487.00 us
S3WriteRequestsCount                      1
```

最大的差别在 `S3GetObject` 请求数：没有缓存时是 186，有缓存时是 0。

缓存采用 LRU 逐出策略。

> 💡 **译注**：为什么缓存键是"路径 + ETag"而不是路径？因为 S3 上的对象名可以被覆盖写，而用以识别对象内容的 ETag 会随之变化。只用路径做键的话，底层对象一换，缓存就会返回陈旧数据且毫无察觉；带上 ETag，换对象就等于换键，旧条目自然失效。这也意味着缓存的实际大小取决于「同名路径被覆写了多少次」——如果上游每天覆盖同一个文件名，`max_size` 会被历史版本挤满，配 TTL 或改用带版本的文件名会更稳。

## 可刷新物化视图生产可用

### 由 Michael Kolupaev 贡献

我们在 [23.12](https://clickhouse.com/blog/clickhouse-release-23-12) 和 [24.9](https://clickhouse.com/blog/clickhouse-release-24-09) 的发布说明里讨论过可刷新物化视图，当时它还是实验性特性。

在 24.10 中，该特性支持 Replicated 数据库引擎，并且已生产可用！

## MongoDB 查询支持的改进

### 由 Kirill Nikiforov 贡献

ClickHouse 自带 [50 多种](https://sql.clickhouse.com/?tab=result&run_query=true&query=V0lUSCBib3RoIEFTICgKICAgICAgICBTRUxFQ1QgbmFtZSwgJ1RhYmxlIGZ1bmN0aW9uJyBhcyBjYXRlZ29yeQogICAgICAgIEZST00gc3lzdGVtLnRhYmxlX2Z1bmN0aW9ucyAKICAgIFVOSU9OIEFMTAogICAgICAgIFNFTEVDVCBuYW1lLCAnVGFibGUgZW5naW5lJyBhcyBjYXRlZ29yeQogICAgICAgIEZST00gc3lzdGVtLnRhYmxlX2VuZ2luZXMKKQpTRUxFQ1QgKiAKRlJPTSBib3RoCldIRVJFIAogICAgTk9UIG5hbWUgaWxpa2UgJyVtZXJnZVRyZWUlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICcldmlldyUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyV2YWx1ZXMlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclemVyb3MlJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclY29zbiUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyVjb3NuJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWJ1ZmZlciUnIEFORAogICAgTk9UIG5hbWUgaWxpa2UgJyVyZXBsaWNhJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWRpc3RyaWJ1dGVkJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJWpzb24lJyBBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclcmFuZG9tJScgQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJW1lcmdlJSdBTkQKICAgIE5PVCBuYW1lIGlsaWtlICclbnVsbCUnQU5ECiAgICBOT1QgbmFtZSBpbGlrZSAnJW51bWJlcnMlJ0FORAogICAgTk9UIG5hbWUgaWxpa2UgJyVvc3MlJ0FORAogICAgTk9UIG5hbWUgSU4gWydjbHVzdGVyJywgJ2Zvcm1hdCcsICdpbnB1dCcsICdKb2luJywgJ0tlZXBlck1hcCcsICdMb2cnLCAnTWVtb3J5JywgJ1NldCcsICdTdHJpcGVMb2cnLCAnVGlueUxvZyddICAgIApPUkRFUiBCWSBsb3dlcihuYW1lKQ&chart=eyJ0eXBlIjoibGluZSIsImNvbmZpZyI6eyJ4YXhpcyI6Im1vbnRoIiwieWF4aXMiOiJwcmljZSIsInNlcmllcyI6InR5cGUifX0&_gl=1*1fodtkk*_gcl_aw*R0NMLjE3MjcxODU3NzAuQ2owS0NRand4c20zQmhEckFSSXNBTXRWejZPNzNBaGcxRUR2Vlo4MXJHUzRndG9GREdTc0w5amc0ZUFfV2ViZlViaEhMNTlQb3FaTjMwQWFBcWMxRUFMd193Y0I.*_gcl_au*ODk5Mzg5Nzk0LjE3Mjk3MDI4NTQ.) 内置的外部系统集成，包括 [MongoDB](https://www.mongodb.com/)。

可以用 [MongoDB 表函数](https://clickhouse.com/docs/en/sql-reference/table-functions/mongodb)或 [MongoDB 表引擎](https://clickhouse.com/docs/en/engines/table-engines/integrations/mongodb)直接从 ClickHouse 查询 MongoDB。后者可以用来为查询远程 MongoDB collection 创建一张常驻代理表，而表函数则允许对远程 MongoDB collection 做临时查询。

这两个集成此前都有一些明显的限制。例如，并非支持所有 [MongoDB 数据类型](https://www.mongodb.com/docs/manual/reference/bson-types/)，而且查询的 `WHERE` 与 `ORDER BY` 条件是在 ClickHouse 侧施加的——先从 MongoDB collection 里不加过滤、不排序地把所有数据读回来。

ClickHouse 24.10 带来了重构后大幅改进的 MongoDB 集成支持：

- 支持所有 MongoDB 数据类型
- `WHERE` 条件与 `ORDER BY` 下推
- 支持 `mongodb://` schema 的连接串

为了演示改进后的 MongoDB 集成，我们在 AWS EC2 机器上[安装](https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-ubuntu/)了 MongoDB 8.0 Community Edition，加载了一些 [数据](https://www.gharchive.org/)，并在 `mongosh`（MongoDB Shell）里执行以下命令查看一条已导入的 JSON 文档：

```bash
github> db.events.aggregate([{ $sample: { size: 1 } }]);
[
  {
    _id: ObjectId('672a3659366c7681f18c5334'),
    id: '29478055921',
    type: 'PushEvent',
    actor: {
      id: 82174588,
      login: 'denys-kosyriev',
      display_login: 'denys-kosyriev',
      gravatar_id: '',
      url: 'https://api.github.com/users/denys-kosyriev',
      avatar_url: 'https://avatars.githubusercontent.com/u/82174588?'
    },
    repo: {
      id: 637899002,
      name: 'denys-kosyriev/gulp-vector',
      url: 'https://api.github.com/repos/denys-kosyriev/gulp-vector'
    },
    payload: {
      repository_id: 637899002,
      push_id: Long('13843301463'),
      size: 1,
      distinct_size: 1,
      ref: 'refs/heads/create-settings-page',
      head: 'dfa3d843b579b7d403884ff7c14b1c0100e6ba2c',
      before: '3a5211f72354fb85567179018ad559fef77eec4a',
      commits: [
        {
          sha: 'dfa3d843b579b7d403884ff7c14b1c0100e6ba2c',
          author: { email: 'utross2241@gmail.com', name: 'denys_kosyriev' },
          message: "feature: setting js radio-buttons 'connection' page",
          distinct: true,
          url: 'https://api.github.com/repos/denys-kosyriev/gulp-vector/commits/dfa3d843b579b7d403884ff7c14b1c0100e6ba2c'
        }
      ]
    },
    public: true,
    created_at: '2023-06-02T01:15:20Z'
  }
]

```

接着我们启动了一个 ClickHouse 实例，在[服务器配置文件](https://clickhouse.com/docs/en/operations/configuration-files)中把 `<use_legacy_mongodb_integration>` 设为 `0`——目前这是启用重构后改进版 MongoDB 集成所必需的。

现在我们用下面这条命令从 `clickhouse-client` 查询上面 MongoDB 实例中 `github` 数据库的 `events` collection：

```sql
SELECT *
FROM mongodb(
    '<HOST>:<PORT>',
    'github',
    'events',
    '<USER>',
    '<PASSWORD>',
    'id String, type String, actor String')
LIMIT 1
FORMAT Vertical

Row 1:
──────
id:    26163418664
type:  WatchEvent
actor: {"id":89544871,"login":"Aziz403","display_login":"Aziz403","gravatar_id":"","url":"https:\/\/api.github.com\/users\/Aziz403","avatar_url":"https:\/\/avatars.githubusercontent.com\/u\/89544871?"}
```

## 番外：JSON 数据类型的实战

回顾一下：由于之前那份实验性实现在根本设计上有一些[缺陷](https://github.com/ClickHouse/ClickHouse/issues/54864)，我们[为 ClickHouse 从零构建了一个强大的新 JSON 数据类型](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse)。

新 JSON 类型是专为高性能处理 JSON 数据而设计的，在列式存储之上堪称 JSON 的最佳实现，特性包括：

- **动态变化的数据**：允许同一 JSON 路径上的值具有不同数据类型（可能互不兼容、事先未知），而不合并成最小公共类型，从而保持混合类型数据的完整性。
- **高性能与稠密、真正的列式存储**：把任意插入的 JSON key 路径都存成原生稠密子列并可读取，实现高数据压缩，并保持经典类型上的查询性能。
- **可扩展性**：允许限制单独存储的子列数量，从而把 JSON 存储扩展到 PB 级数据集上的高性能分析。
- **可调优**：允许为 JSON 解析提供提示（为 JSON 路径指定显式类型、指明解析时应跳过的路径等）。

虽然这个版本带来的是[一长串](https://clickhouse.com/docs/en/whats-new/changelog#-clickhouse-release-2410-2024-10-31)较小的性能与易用性改进，但我们在 24.8 [已经宣布](https://clickhouse.com/blog/clickhouse-release-24-08#json-data-type)这次 JSON 重写大体完成、正在走向 beta，并且高度确信其实现已臻理论最优。

ClickHouse 现在已经是 MongoDB 这类专用[文档数据库](https://clickhouse.com/engineering-resources/json-database#document-databases)的有力替代品。

作为附赠，我们做了一次快速基准测试，把 2023 年前六个月的 [GitHub 事件数据](https://ghe.clickhouse.tech/)（它[只以 JSON 格式提供](https://www.gharchive.org/)）分别加载进 MongoDB 8.0 Community Edition 和 ClickHouse 24.10，两者各自跑在一台 AWS EC2 m6i.8xlarge 机器上，配置为 32 核 CPU、128 GB 内存、5 TB EBS gp3 卷，操作系统为 Ubuntu 24.04 LTS（"Noble"）。导入的 GitHub 事件数据未压缩大小约 2.4 TB。

我们的用例是在不预先创建任何 schema 或索引的情况下临时加载并分析数据。例如在 ClickHouse 里，我们创建了下面的数据库和表，并用一个简单的[脚本](https://gist.github.com/tom-clickhouse/f993107ffd3fb4756c4125594014f79c)加载数据：

```sql
CREATE DATABASE github;

USE github;
SET allow_experimental_json_type = 1;

CREATE TABLE events
(
    docs JSON()
)
ENGINE = MergeTree
ORDER BY ();
```

加载 2023 年前六个月的 GitHub 事件数据后，上面的表包含约 7 亿条 JSON 文档：

```sql
SELECT count()
FROM events;

   ┌───count()─┐
1. │ 693137012 │ -- 693.14 million
   └───────────┘

```

磁盘占用约 675 GiB：

```sql
SELECT
  formatReadableSize(sum(bytes_on_disk)) AS size_on_disk
FROM system.parts
WHERE active AND (database = 'github') AND (`table` = 'events')


   ┌─size_on_disk─┐
1. │ 674.25 GiB   │
   └──────────────┘
```

我们可以查看其中一条已存储 JSON 文档的结构：

```sql
SELECT docs
FROM events
LIMIT 1
FORMAT PrettyJSONEachRow;

{
    "docs": {
        "actor" : {
            "avatar_url" : "https:\/\/avatars.githubusercontent.com\/u\/119809980?",
            "display_login" : "ehwu106",
            "gravatar_id" : "",
            "id" : "119809980",
            "login" : "ehwu106",
            "url" : "https:\/\/api.github.com\/users\/ehwu106"
        },
        "created_at" : "2023-01-01T00:00:00Z",
        "id" : "26163418658",
        "payload" : {
            "before" : "27e76fd2920c98cf825daefa9469cb202944d96d",
            "commits" : [
                {
                    "author" : {
                        "email" : "howard.wu@travasecurity.com",
                        "name" : "Howard Wu"
                    },
                    "distinct" : 1,
                    "message" : "pushing",
                    "sha" : "01882b15808c6cc63f4075eea105de4f608e23aa",
                    "url" : "https:\/\/api.github.com\/repos\/ehwu106\/Gmail-Filter-Solution\/commits\/01882b15808c6cc63f4075eea105de4f608e23aa"
                },
                {
                    "author" : {
                        "email" : "hwu106@ucsc.edu",
                        "name" : "hwu106"
                    },
                    "distinct" : 1,
                    "message" : "push",
                    "sha" : "8fbcb0a5be7f1ae98c620ffc445f8212da279c4b",
                    "url" : "https:\/\/api.github.com\/repos\/ehwu106\/Gmail-Filter-Solution\/commits\/8fbcb0a5be7f1ae98c620ffc445f8212da279c4b"
                }
            ],
            "distinct_size" : "2",
            "head" : "8fbcb0a5be7f1ae98c620ffc445f8212da279c4b",
            "push_id" : "12147229638",
            "ref" : "refs\/heads\/main",
            "size" : "2"
        },
        "public" : 1,
        "repo" : {
            "id" : "582174284",
            "name" : "ehwu106\/Gmail-Filter-Solution",
            "url" : "https:\/\/api.github.com\/repos\/ehwu106\/Gmail-Filter-Solution"
        },
        "type" : "PushEvent"
    }
}

```

对 MongoDB，我们用类似的[脚本](https://gist.github.com/tom-clickhouse/d48fd00b09a3974e5ba392aca415c8bd)把同一份数据集加载进一个 collection（不加任何额外索引或 schema 提示），然后在 `mongosh` 里用下面的命令查看存储的 JSON 文档数与磁盘占用：

```bash
github> db.events.stats();
...
count: 693137012,
storageSize: 746628136960
```

文档数与 ClickHouse 相同，存储大小略大一些，为 695.35 GiB。

我们也可以查看其中一条已存储 JSON 文档的结构：

```
github> db.events.aggregate([{ $sample: { size: 1 } }]);
[
  {
    _id: ObjectId('672ab1430e44c2d6ce0433ee'),
    id: '28105983813',
    type: 'DeleteEvent',
    actor: {
      id: 10810283,
      login: 'direwolf-github',
      display_login: 'direwolf-github',
      gravatar_id: '',
      url: 'https://api.github.com/users/direwolf-github',
      avatar_url: 'https://avatars.githubusercontent.com/u/10810283?'
    },
    repo: {
      id: 183051410,
      name: 'direwolf-github/my-app',
      url: 'https://api.github.com/repos/direwolf-github/my-app'
    },
    payload: { ref: 'branch-58838bda', ref_type: 'branch', pusher_type: 'user' },
    public: true,
    created_at: '2023-03-31T00:43:36Z'
  }
]

```

现在我们想分析这份数据集，了解各种 GitHub 事件类型的概览并按文档数排序。在 ClickHouse 里，一条简单的聚合 SQL 查询就能做到：

```sql
SELECT
    docs.type,
    count() AS count
FROM events
GROUP BY docs.type
ORDER BY count DESC

    ┌─docs.type─────────────────────┬─────count─┐
 1. │ PushEvent                     │ 378108538 │
 2. │ CreateEvent                   │  95054342 │
 3. │ PullRequestEvent              │  55578642 │
 4. │ WatchEvent                    │  41269499 │
 5. │ IssueCommentEvent             │  32985638 │
 6. │ DeleteEvent                   │  22395484 │
 7. │ PullRequestReviewEvent        │  17029889 │
 8. │ IssuesEvent                   │  14236189 │
 9. │ PullRequestReviewCommentEvent │  10285596 │
10. │ ForkEvent                     │   9926485 │
11. │ CommitCommentEvent            │   6569455 │
12. │ ReleaseEvent                  │   3804539 │
13. │ PublicEvent                   │   2352553 │
14. │ MemberEvent                   │   2304020 │
15. │ GollumEvent                   │   1235200 │
    └───────────────────────────────┴───────────┘

15 rows in set. Elapsed: 7.324 sec. Processed 693.14 million rows, 20.18 GB (94.63 million rows/s., 2.76 GB/s.)
Peak memory usage: 7.33 MiB.
```

这条查询聚合并排序了完整数据集（约 7 亿条 JSON 文档）。查询运行时间为 7.3 秒，峰值内存 7.33 MiB。这么低的内存占用归功于 ClickHouse 对 JSON 文档的[真正的列式存储](https://clickhouse.com/blog/a-new-powerful-json-data-type-for-clickhouse#challenge-1-true-column-oriented-storage)，它使 JSON 路径的子列可以被独立访问。此外，ClickHouse 只读取查询所需的列——在我们的例子里，它只从 `docs.type` 这一列读取、聚合和排序数据。还要注意 9400 万行/秒、2.76 GB/秒的查询吞吐。

[聚合管道](https://www.mongodb.com/resources/products/capabilities/aggregation-pipeline)是 MongoDB 中执行聚合的推荐方式。我们在 MongoDB 里运行了一条与上面 ClickHouse SQL 查询等价的聚合管道：

```bash
github> start = new Date();
ISODate('2024-11-06T09:33:11.295Z')
github> db.events.aggregate([
{
  $group: {
    _id: "$type",       // Group by docs.type
    count: { $sum: 1 }  // Count each occurrence
  }
},
{
  $sort: { count: -1 }  // Sort by count in descending order
},
{
  $project: {  // Project the fields to match SQL output
    type: "$_id",
    count: 1,
    _id: 0
  }
}
]);

[
  { count: 378108538, type: 'PushEvent' },
  { count: 95054342, type: 'CreateEvent' },
  { count: 55578642, type: 'PullRequestEvent' },
  { count: 41269499, type: 'WatchEvent' },
  { count: 32985638, type: 'IssueCommentEvent' },
  { count: 22395484, type: 'DeleteEvent' },
  { count: 17030832, type: 'PullRequestReviewEvent' },
  { count: 14236189, type: 'IssuesEvent' },
  { count: 10285596, type: 'PullRequestReviewCommentEvent' },
  { count: 9926485, type: 'ForkEvent' },
  { count: 6569455, type: 'CommitCommentEvent' },
  { count: 3804539, type: 'ReleaseEvent' },
  { count: 2352553, type: 'PublicEvent' },
  { count: 2304020, type: 'MemberEvent' },
  { count: 1235200, type: 'GollumEvent' }
]
github> print(EJSON.stringify({t: new Date().getTime() - start.getTime()}));
{"t":13779342}
```

在完全相同的硬件上、用同一份数据集，该查询在 MongoDB 上的运行时间是 13779342 毫秒，约 4 小时，比 ClickHouse 慢约 2000 倍。

按其 [WiredTiger 存储引擎](https://www.mongodb.com/docs/manual/core/wiredtiger/)的默认行为，MongoDB 会预留 50% 的可用内存。在我们的测试机上约 60 GB（128 GB 的一半），可以用 `top` 验证。与 ClickHouse 不同，MongoDB 不会在其引擎内部直接追踪查询的峰值内存消耗。ClickHouse 服务器进程需要约 1 GB 内存，外加所执行查询的峰值内存。合计之下，运行我们这个测试查询时，MongoDB 的内存消耗比 ClickHouse 高约 7000 倍。

---

## 总结

- **24.10 最可直接用的是三个小功能**：`--copy` 把格式转换变成 shell 管道、`--implicit-select` 把 clickhouse-local 当计算器、`CLONE AS` 让"对生产大表做无风险实验"变成一行 SQL。三者都不需要改架构。
- **`CLONE AS` 的"零成本"来自不可变 part + 硬链接**：省的是初始拷贝，不省后续写入；两张表必须共享同一文件系统。
- **远程文件缓存的关键是 ETag**：同名文件被覆写会自动换键，因此不会读到旧数据，但历史版本会占用 `max_size`，长期跑建议配 TTL。另外该特性不支持 clickhouse-local。
- **MongoDB 集成的实质改进是下推**：把 `WHERE` / `ORDER BY` 送到 MongoDB 侧执行，避免"全量拉回再过滤"；同时补齐了 BSON 类型支持，非等值条件也因此受益。
- **JSON 基准要看它测的是什么**：无 schema、无索引、纯扫描聚合的场景是列式存储的主场，7.33 MiB 峰值内存来自"只读 `docs.type` 一列"；如果你的负载是点查单条文档或大量更新，结论不能直接套用。
- **可刷新物化视图已生产可用并支持 Replicated 引擎**，这是 24.7–24.10 四个月里唯一从实验走向 GA 的重量级特性。
