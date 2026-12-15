# ClickHouse 25.5 发布：向量索引转入 Beta、Hive metastore catalog 与 clickhouse-local 隐式表

> 原文标题：ClickHouse Release 25.5
> 原文链接：https://clickhouse.com/blog/clickhouse-release-25-05
> 发布日期：2025-06-03
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse 25.5 包含 **15** 个新功能、**23** 项性能优化、**64** 个 bug 修复。
- **向量相似度索引**（`vector_similarity` HNSW）从 experimental 转为 **beta**，并支持混合检索时的前置过滤（pre-filtering）与后置过滤（post-filtering），可用 `vector_search_filter_strategy` 选择策略。
- `DataLakeCatalog` 新增 **Hive metastore** 支持（`catalog_type = 'hive'`，需 `allow_experimental_database_hms_catalog = true`），可以查询 Hive 里注册的 Iceberg 表。
- clickhouse-local 支持**隐式表**：从标准输入处理文件时可以省略 `FROM` 与 `SELECT` 子句，`./clickhouse -q "JSONAllPathsWithTypes(json)" --input-format JSONAsObject` 一条命令即可探查 JSON 结构。
- `system.functions` 新增 `introduced_in` 字段，可查到函数是哪个版本引入的（目前先覆盖近期函数，历史函数在逐步回填）。
- Parquet reader 开始支持 **Geo 类型**，`geometry` 不再被读成二进制；`Overture Maps` 之类的 GeoParquet 数据集可以直接用 SQL 过滤地理列。

## 导读

25.5 是一个「检索 + 数据湖 + 命令行体验」三条线各补一块的版本。最值得注意的是向量索引进入 beta——它意味着 HNSW 索引不再只是实验玩具，可以配合 `WHERE` 做混合检索，而过滤到底先做还是后做会直接决定召回质量，25.5 把这个选择权交给了 `vector_search_filter_strategy`。数据湖侧补上了 Hive metastore 这最后一块主流 catalog，CLI 侧则让 clickhouse-local 在管道里少写一大截样板 SQL。读完这篇你能判断向量检索现在能不能上生产，以及该选哪种过滤策略。

---

又过了一个月，这意味着又到了发布新版本的时候！

ClickHouse 25.5 版本包含 15 个新功能 🌸、23 项性能优化 🦛、64 个 bug 修复 🐝。

本次发布见证向量相似度索引进入 beta、Iceberg 表支持 Hive metastore catalog、可以追踪函数是何时加入 ClickHouse 的、clickhouse-local 的隐式表，以及更多内容。

## 新贡献者

特别欢迎 25.5 的所有新贡献者！ClickHouse 社区的增长令人敬畏，我们始终感谢那些让 ClickHouse 变得如此流行的贡献。

下面是新贡献者的名字：

*Andrian Iliev, Colerar, Dasha Wessely, Denis, KovalevDima, Kyamran, Marta Paes, Mojtaba Ghahari, Sachin Singh, YjyJeff, andrei tinikov, caicre, codeworse, gvoelfin, morsapaes, samay-sharma, shanfengp, tdufour*

提示：如果你好奇我们是怎么生成这份名单的，[看这里](https://gist.github.com/gingerwizard/5a9a87a39ba93b422d8640d811e269e9)。

> 发布视频：[YouTube 回放](https://www.youtube.com/watch?v=wxicecqZOuw)

也可以[查看演讲的幻灯片](https://presentations.clickhouse.com/2025-release-25.5/)。

## Iceberg 的 Hive metastore catalog

### 由 scanhex12 贡献

ClickHouse 在为 Lakehouse 提供查询能力这件事上持续加码。之前的版本已经支持了 [Unity](https://clickhouse.com/docs/use-cases/data-lake/unity-catalog) 和 [AWS Glue](https://clickhouse.com/docs/use-cases/data-lake/glue-catalog) [数据 catalog](https://clickhouse.com/engineering-resources/data-catalog)，这个版本又加上了 Hive metastore catalog。

我们可以先用 `DataLakeCatalog` 表引擎创建一个表来连接该 catalog：

```sql
SET allow_experimental_database_hms_catalog=true;
CREATE DATABASE hive
ENGINE = DataLakeCatalog('thrift://hive:9083', '<s3-id>', '<s3-secret>')
SETTINGS
  catalog_type = 'hive',
  warehouse = 'demo',
  storage_endpoint = 'http://minio:9000/warehouse';
```

然后就可以像查普通表一样查询该 catalog 中的表：

```sql
SELECT count()
FROM default.`iceberg.hits`;
```

## clickhouse-local 的隐式表

### 由 Alexey Milovidov 贡献

使用 [clickhouse-local](https://clickhouse.com/docs/operations/utilities/clickhouse-local) 时，处理来自标准输入的文件可以省略 `FROM` 与 `SELECT` 子句。

举例来说，假设我们想解析 [football.json 仓库](https://github.com/openfootball/football.json/blob/master/2024-25/en.1.json)里的[一个文件](https://github.com/openfootball/football.json/blob/master/2024-25/en.1.json)。可以写下面这条查询来探查文件里的属性：

```bash
curl -sS 'https://raw.githubusercontent.com/openfootball/football.json/refs/heads/master/2024-25/en.1.json' |
./clickhouse -q "JSONAllPathsWithTypes(json)" --input-format JSONAsObject
```

```text
{'matches':'Array(JSON(max_dynamic_types=16, max_dynamic_paths=256))','name':'String'}
```

从输出可以看到两个属性：`name` 和 `matches`。我们再写一条查询，看看 `matches` 里面有什么：

```bash
curl -sS https://raw.githubusercontent.com/openfootball/football.json/refs/heads/master/2024-25/en.1.json |
./clickhouse -q "arrayJoin(json.matches::Array(JSON)) LIMIT 5" --input-format JSONAsObject
```

```json
{"date":"2024-08-16","round":"Matchday 1","score":{"ft":["1","0"],"ht":["0","0"]},"team1":"Manchester United FC","team2":"Fulham FC","time":"20:00"}
{"date":"2024-08-17","round":"Matchday 1","score":{"ft":["0","2"],"ht":["0","0"]},"team1":"Ipswich Town FC","team2":"Liverpool FC","time":"12:30"}
{"date":"2024-08-17","round":"Matchday 1","score":{"ft":["2","0"],"ht":["1","0"]},"team1":"Arsenal FC","team2":"Wolverhampton Wanderers FC","time":"15:00"}
{"date":"2024-08-17","round":"Matchday 1","score":{"ft":["0","3"],"ht":["0","1"]},"team1":"Everton FC","team2":"Brighton & Hove Albion FC","time":"15:00"}
{"date":"2024-08-17","round":"Matchday 1","score":{"ft":["1","0"],"ht":["1","0"]},"team1":"Newcastle United FC","team2":"Southampton FC","time":"15:00"}
```

如果我们想进一步查询 `matches` 数组，就需要把查询改成 `FROM table` 语法，如下所示：

```bash
curl -sS https://raw.githubusercontent.com/openfootball/football.json/refs/heads/master/2024-25/en.1.json |
./clickhouse -q \
"m.date, m.team1, m.team2, m.score.ft::Array(String)[1] || '-' || m.score.ft::Array(String)[2] AS score
FROM table
ARRAY JOIN json.matches::Array(JSON) AS m
LIMIT 5" \
--input-format JSONAsObject \
--output-format Pretty \
--output_format_pretty_row_numbers=0
```

我们还指定了输出格式，这样输出里会带上列名：

```none
┏━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━┓
┃ m.date     ┃ m.team1              ┃ m.team2                    ┃ score ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━┩
│ 2024-08-16 │ Manchester United FC │ Fulham FC                  │ 1-0   │
├────────────┼──────────────────────┼────────────────────────────┼───────┤
│ 2024-08-17 │ Ipswich Town FC      │ Liverpool FC               │ 0-2   │
├────────────┼──────────────────────┼────────────────────────────┼───────┤
│ 2024-08-17 │ Arsenal FC           │ Wolverhampton Wanderers FC │ 2-0   │
├────────────┼──────────────────────┼────────────────────────────┼───────┤
│ 2024-08-17 │ Everton FC           │ Brighton & Hove Albion FC  │ 0-3   │
├────────────┼──────────────────────┼────────────────────────────┼───────┤
│ 2024-08-17 │ Newcastle United FC  │ Southampton FC             │ 1-0   │
└────────────┴──────────────────────┴────────────────────────────┴───────┘
```

## 用 `introduced_in` 字段追踪函数来源

### 由 Robert Schulze 贡献

`system.functions` 表新增了一个字段 `introduced_in`，用来追踪某个函数是何时被加入 ClickHouse 的。这个字段目前只对近期新增的函数有值，我们正在逐步为更老的函数回填这些信息。

我们来看看 25.5 版本新增的函数列表：

```sql
SELECT name, introduced_in, returned_value
FROM system.functions
WHERE introduced_in = '25.5'
FORMAT PrettySpace;
```

```none
 name                   description

 icebergBucket          Implements logic of iceberg bucket transform: https://iceberg.apache.org/spec/#bucket-transform-details.
 icebergHash            Implements logic of iceberg hashing transform: https://iceberg.apache.org/spec/#appendix-b-32-bit-hash-requirements.
 mapContainsValue       Checks whether the map has the specified value.
 mapContainsValueLike   Checks whether map contains value LIKE specified pattern.
 mapContainsKey         Checks whether the map has the specified key.
 mapExtractValueLike    Returns a map with elements which value matches the specified pattern.
 stringBytesEntropy     Calculates Shannon's entropy of byte distribution in a string.
 stringBytesUniq        Counts the number of distinct bytes in a string.
```

> 💡 **译注**：上面这段输出是原文截图的样子，但它与查询本身对不上——查询选的是 `name`、`introduced_in`、`returned_value` 三列，输出的表头却是 `name` 与 `description`，而且 `returned_value` 这个列名在 `system.functions` 里并不存在（该表实为 `name`、`is_aggregate`、`case_insensitive`、`alias_to`、`introduced_in`、`description` 等）。想拿到所列内容，正确写法是 `SELECT name, introduced_in, description FROM system.functions WHERE introduced_in = '25.5'`。这里保留原样是为了不改动原文，但照抄这段代码会直接报错。

## Parquet 中的 Geo 类型

### 由 scanhex12 贡献

ClickHouse 的 Parquet reader 现在支持 Geo 类型。为了看清它是怎么工作的，我们可以对某个 [Overture Maps 数据集](https://docs.overturemaps.org/getting-data/)跑下面这条查询：

```sql
SELECT id, geometry, bbox,
       COLUMNS('^id|geometry|bbox') APPLY(toTypeName)
FROM s3('s3://overturemaps-us-west-2/release/2025-04-23.0/theme=places/type=place/*')
WHERE categories.primary = 'pizza_restaurant'
LIMIT 1
SETTINGS schema_inference_make_columns_nullable = 0;
```

```none
Row 1:
──────
id:                   08f95008132998a6036bed7d0b7e7661
geometry:             (119.4407421,-5.15814)
bbox:                 (119.44073,119.44074,-5.15814,-5.158139)
toTypeName(id):       String
toTypeName(geometry): Tuple(Float64, Float64)
toTypeName(bbox):     Tuple(
    xmin Float32,
    xmax Float32,
    ymin Float32,
    ymax Float32)
```

`geometry` 字段被正确解析了，而这在此前是做不到的。在之前的版本里，`geometry` 会显示为二进制，如下所示：

```none
Row 1:
──────
id:                   08ff2a1b744f064403498c7aa7fce7a1
geometry:             (-149.069345,-83.5991503)
bbox:                 (-149.06935,-149.06932,-83.59915,-83.599144)
toTypeName(id):       String
toTypeName(geometry): Point
toTypeName(bbox):     Tuple(
    xmin Float32,
    xmax Float32,
    ymin Float32,
    ymax Float32)
```

现在你可以用 ClickHouse 查询所有你喜欢的 GeoParquet 数据集了！我们一直在找好玩的用来上手的数据集，如果你碰到不错的，请告诉我们。

## 向量检索进入 Beta

### 由 Shankar Iyer 贡献

[向量相似度索引](https://clickhouse.com/docs/engines/table-engines/mergetree-family/annindexes#approximate-nearest-neighbor-search)已从 experimental 转为 beta。它还支持在做混合检索时进行前置过滤与后置过滤。

我们以 [Cohere 的维基百科数据集](https://huggingface.co/datasets/Cohere/wikipedia-22-12-en-embeddings)的一个子集为例，看看怎么用。首先启用相似度索引：

```sql
SET allow_experimental_vector_similarity_index=1;
```

接着在 `emb` 字段上建一个带 HNSW 索引的表：

```sql
CREATE TABLE wikiEmbeddings (
  id Int32,
  title String,
  text String,
  url String,
  wiki_id Int32,
  views Float32,
  paragraph_id Int32,
  langs Int32,
  emb Array(Float32),
  INDEX emb_hnsw emb TYPE vector_similarity('hnsw', 'L2Distance', 768)
)
ORDER BY id;
```

我们从 Hugging Face 导入数据：

```sql
INSERT INTO wikiEmbeddings
select *
FROM url('https://huggingface.co/datasets/Cohere/wikipedia-22-12-en-embeddings/resolve/main/data/train-00000-of-00253-8d3dffb4e6ef0304.parquet')
SETTINGS max_http_get_redirects=10;
```

现在可以查询数据了。下面这个查询返回数据集中的一行：

```sql
SELECT * EXCEPT emb
FROM wikiEmbeddings
WHERE id = 120356;
```

```none
Row 1:
──────
id:           120356
title:        Germany national football team
text:         The Germany national football team () represents Germany in men's international football and played its first match in 1908. The team is governed by the German Football Association ("Deutscher Fußball-Bund"), founded in 1900. Between 1949 and 1990, separate German national teams were recognised by FIFA due to Allied occupation and division: the DFB's team representing the Federal Republic of Germany (commonly referred to as West Germany in English between 1949 and 1990), the Saarland team representing the Saar Protectorate (1950–1956) and the East Germany team representing the German Democratic Republic (1952–1990). The latter two were absorbed along with their records; the present team represents the reunified Federal Republic. The official name and code "Germany FR (FRG)" was shortened to "Germany (GER)" following reunification in 1990.
url:          https://en.wikipedia.org/wiki?curid=250204
wiki_id:      250204
views:        3271.844
paragraph_id: 0
langs:        98

```

如我们所见，这条记录来自关于德国国家足球队的页面。我们来找与它最相似的几行：

```sql
WITH (SELECT emb FROM wikiEmbeddings WHERE id = 120356) AS lookup
SELECT id, title, text, url, L2Distance(emb, lookup) AS dist
FROM wikiEmbeddings
ORDER BY dist
LIMIT 3
FORMAT Vertical;
```

```none
Row 1:
──────
id:    120356
title: Germany national football team
text:  The Germany national football team () represents Germany in men's international football and played its first match in 1908. The team is governed by the German Football Association ("Deutscher Fußball-Bund"), founded in 1900. Between 1949 and 1990, separate German national teams were recognised by FIFA due to Allied occupation and division: the DFB's team representing the Federal Republic of Germany (commonly referred to as West Germany in English between 1949 and 1990), the Saarland team representing the Saar Protectorate (1950–1956) and the East Germany team representing the German Democratic Republic (1952–1990). The latter two were absorbed along with their records; the present team represents the reunified Federal Republic. The official name and code "Germany FR (FRG)" was shortened to "Germany (GER)" following reunification in 1990.
url:   https://en.wikipedia.org/wiki?curid=250204
dist:  0

Row 2:
──────
id:    120367
title: Germany national football team
text:  The Federal Republic of Germany, which was referred to as West Germany, continued the DFB. With recognition by FIFA and UEFA, the DFB maintained and continued the record of the pre-war team. Switzerland was the first team that played West Germany in 1950, with the latter qualifying for the 1954 World Cup and the former hosting it.
url:   https://en.wikipedia.org/wiki?curid=250204
dist:  5.537961

Row 3:
──────
id:    120366
title: Germany national football team
text:  After World War II, Germany was banned from competition in most sports until 1950. The DFB was not a full member of FIFA, and none of the three new German states – West Germany, East Germany, and Saarland – entered the 1950 World Cup qualifiers.
url:   https://en.wikipedia.org/wiki?curid=250204
dist:  6.296622
```

这里的结果没什么意思——它们只是同一篇维基百科文章切出来的不同段落。加一个 `WHERE` 子句把我们 lookup 行的 `wiki_id` 相同的结果过滤掉，事情就有趣了：

```sql
WITH (SELECT emb FROM wikiEmbeddings WHERE id = 120356) AS lookup,
     (SELECT wiki_id FROM wikiEmbeddings WHERE id = 120356) AS lookup_wiki_id
SELECT id, title, text, url, L2Distance(emb, lookup) AS dist
FROM wikiEmbeddings
WHERE wiki_id <> lookup_wiki_id
ORDER BY dist
LIMIT 3
FORMAT Vertical;
```

```none
Row 1:
──────
id:    6420
title: Germany
text:  Football is the most popular sport in Germany. With more than 7 million official members, the German Football Association ("Deutscher Fußball-Bund") is the largest single-sport organisation worldwide, and the German top league, the Bundesliga, attracts the second-highest average attendance of all professional sports leagues in the world. The German men's national football team won the FIFA World Cup in 1954, 1974, 1990, and 2014, the UEFA European Championship in 1972, 1980 and 1996, and the FIFA Confederations Cup in 2017.
url:   https://en.wikipedia.org/wiki?curid=11867
dist:  6.9714794

Row 2:
──────
id:    6336
title: Germany
text:  Formal unification of Germany into the modern nation-state was commenced on 18 August 1866 with the North German Confederation Treaty establishing the Prussia-led North German Confederation later transformed in 1871 into the German Empire. After World War I and the German Revolution of 1918–1919, the Empire was in turn transformed into the semi-presidential Weimar Republic. The Nazi seizure of power in 1933 led to the establishment of a totalitarian dictatorship, World War II, and the Holocaust. After the end of World War II in Europe and a period of Allied occupation, Germany as a whole was organized into two separate polities with limited sovereignity: the Federal Republic of Germany, generally known as West Germany, and the German Democratic Republic, East Germany, while Berlin continued its Four Power status. The Federal Republic of Germany was a founding member of the European Economic Community and the European Union, while the German Democratic Republic was a communist Eastern Bloc state and member of the Warsaw Pact. After the fall of communism, German reunification saw the former East German states join the Federal Republic of Germany on 3 October 1990—becoming a federal parliamentary republic.
url:   https://en.wikipedia.org/wiki?curid=11867
dist:  6.98255

Row 3:
──────
id:    7767
title: FIFA World Cup
text:  After FIFA was founded in 1904, it tried to arrange an international football tournament between nations outside the Olympic framework in Switzerland in 1906. These were very early days for international football, and the official history of FIFA describes the competition as having been a failure.
url:   https://en.wikipedia.org/wiki?curid=11370
dist:  7.5603456
dist:  7.736428
```

如前所述，`WHERE` 子句可以用[后置过滤或前置过滤策略](https://clickhouse.com/docs/engines/table-engines/mergetree-family/annindexes#using-a-vector-similarity-index)来求值。

后置过滤的意思是先求值向量相似度索引，再应用 `WHERE` 子句指定的过滤条件。前置过滤则是把过滤条件的求值顺序反过来。

{{< figure src="/images/posts/clickhouse/blog-0336-clickhouse-release-25-05/01-flow.svg" caption="两种过滤秩序：后置过滤先取 Top-K 再筛，前置过滤先算行集再搜；顺序颠倒会同时改变延迟与召回。" >}}

你可以用 [`vector_search_filter_strategy`](https://clickhouse.com/docs/operations/settings/settings#vector_search_filter_strategy) 设置控制过滤策略。它默认为 `auto`，也就是由查询引擎用启发式规则决定何时应用过滤条件。也可以把它设成 `postfilter` 或 `prefilter` 来显式指定策略。

> 💡 **译注**：为什么这个开关值得单独讲？因为 HNSW 是近似检索，过滤顺序会直接改变召回。**后置过滤**先在索引里取 Top-K 再丢掉不满足条件的行，如果 `WHERE` 选择性很高（比如只留 1%），K 条结果可能被筛得只剩几条，召回就崩了；**前置过滤**先算出符合条件的行集，只在其中做近邻搜索，召回准，但当过滤集极大时等于放弃索引退化成全扫。`auto` 的启发式本质上是在估计「过滤后还剩多少行」，据此在两者间取舍——这也是为什么混合检索里同一句 SQL 换个过滤条件，结果集可能明显不同。

## 总结

- **向量索引可以上生产试水了**：HNSW 索引转 beta，配合 `vector_search_filter_strategy` 能在召回与延迟之间调；默认 `auto` 只在过滤选择性适中时靠谱，选择性极高时建议显式 `prefilter`。
- **Hive metastore 补齐了最后一块主流 catalog**：Glue / Unity / Hive 三种 `catalog_type` 齐了，连接串形式是 `DataLakeCatalog('thrift://host:9083', ...)`；该功能仍受 `allow_experimental_database_hms_catalog` 开关控制。
- **clickhouse-local 更适合塞进管道**：省略 `FROM`/`SELECT` 的隐式表让「curl 一个 JSON → 探查结构 → 继续查」变成几行命令；但要 `ARRAY JOIN` 之类需要列引用的写法时，仍需显式 `FROM table`。
- **`introduced_in` 只解决「新函数」，不解决「老函数」**：历史函数的值在逐步回填，拿它当版本兼容性判断依据时对老函数不可靠；且原文示例查询本身有笔误，见正文译注。
- **GeoParquet 可以直查**：`geometry` 现在被解析成 `Tuple(Float64, Float64)`（旧版本是 `Point`/二进制），意味着可以直接按经纬度做条件过滤而不用先做格式转换。
