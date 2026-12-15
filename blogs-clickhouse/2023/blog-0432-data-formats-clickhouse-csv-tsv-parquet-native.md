# ClickHouse 数据格式入门

> 原文标题：An Introduction to Data Formats in ClickHouse
> 原文链接：https://clickhouse.com/blog/data-formats-clickhouse-csv-tsv-parquet-native
> 发布日期：2023-01-24

---

## 核心要点

- ClickHouse 几乎覆盖了所有常见的文本与二进制格式：CSV、TSV、JSON（含 `JSONEachRow`）、`CustomSeparated`、`Regexp`、`Template`、`Native`、`RowBinary`、`RawBLOB`、Parquet/Avro/Arrow/ORC、`SQLInsert`、`MySQLDump`、`Null`。
- 脏 CSV 不必先清洗：`format_csv_delimiter` 改分隔符，`CustomSeparated` 配 `format_custom_field_delimiter` / `format_custom_row_between_delimiter` / `format_custom_escaping_rule` 应对自定义转义与非标准编码。
- 自定义文本格式可以用正则抓：`Regexp` 格式 + `format_regexp` 里的捕获组直接映射成表列，示例 `'([0-9]+?) \[(.+?)\] \- "(.+)"'` 一次解析日志行。
- `Native` 是 ClickHouse 自有格式，处理速度和空间占用都优于文本格式，适合两台没有直连的 ClickHouse 之间搬数据（例如自建迁到 ClickHouse Cloud）。
- `Null` 格式只为压测：结果不打印但查询照跑，可避免把巨量结果塞进终端；命令行美化则有 `PrettyCompact` / `PrettyCompactMonoBlock` / `Pretty` / `PrettySpace` 四档可选。

## 导读

刚接触 ClickHouse 的人常被它支持的格式数量吓到——也常在真正动手导数据时卡住：文件是分号分隔的、编码不对劲、日志一行一个正则、结果集大到终端刷不动。这篇短文就是为这些具体问题写的。它按「标准文本 → 自定义文本 → 二进制 → Apache 生态 → SQL dump → 压测与美化」的顺序走一遍，每种情况都给一条可以直接抄的命令。文中还反复提到 `file()` 表函数与 `clickhouse-local` 这两个「不落表也能查文件」的工具，它们是把探索和导入拆成两步的关键。读完你能判断手上的文件该用哪个格式、该设哪几个参数。

---

## 引言

刚接触 ClickHouse 的用户常对它支持的格式数量感到惊讶，但有时也会在「怎么把数据最好、最省事地装进来」上卡住。我们相信把数据装进你喜欢的开源数据库应该尽可能简单，所以最近[扩充了文档](https://clickhouse.com/docs/en/integrations/data-formats)，为最流行的格式补上了示例。其中也包括一些对进阶用户有用的提示和技巧。

这篇文章简要概览 ClickHouse 对各种格式的广泛支持，以及如何加载本地文件。

## 导入与导出数据

ClickHouse 支持几乎所有已知的文本与二进制数据格式。这让它能轻松接入几乎任何现有的数据管道，从而用上 ClickHouse 的优势。

{{< figure src="/images/posts/clickhouse/blog-0432-data-formats-clickhouse-csv-tsv-parquet-native/01-flow.svg" caption="格式选择的分岔：同一份本地数据按「文本 / 二进制 / Apache 列式 / SQL dump」四条路径进 ClickHouse，路径不同则解析成本、体积和可移植性各异。" >}}

### 标准文本格式

由于简单，CSV 是存储数据最流行的格式之一。用 [CSV](https://clickhouse.com/docs/en/interfaces/formats/#csv) 格式导入导出 CSV 数据很容易：

```bash
clickhouse-client -q "INSERT INTO some_table FORMAT CSV" < data.csv
```

很多情况下，CSV 文件是坏的、编码很糟糕，或者用了自定义的分隔符甚至行分隔符。ClickHouse 为这些情况都提供了办法。

要处理使用自定义分隔符的 CSV（示例里是 `;`），我们需要设置下面这个选项：

```sql
SET format_csv_delimiter = ';';
```

### 从损坏或自定义格式的 CSV 文件导入

当 CSV 文件以非标准方式编码、或者干脆就是非法的时候，我们可以用 [CustomSeparated](https://clickhouse.com/docs/en/sql-reference/formats/#format-customseparated) 格式来自定义转义规则和分隔符：

```sql
SET format_custom_field_delimiter = '|';
SET format_custom_row_between_delimiter = ';';
SET format_custom_escaping_rule = 'JSON';
```

这里我们用了 JSON 的[转义规则](https://clickhouse.com/docs/en/operations/settings/settings/#format_custom_escaping_rule)，`|` 作为自定义的字段分隔符，`;` 作为行分隔符。设置改完之后就可以继续导入：

```sql
INSERT INTO some_table FROM INFILE 'custom.csv' FORMAT CustomSeparated
```

另一种流行的文本数据格式是 TSV（Tab Separated Values），ClickHouse 也通过 [TabSeparated](https://clickhouse.com/docs/en/interfaces/formats/#tabseparated) 格式支持它：

```sql
clickhouse-client -q "INSERT INTO some_table FORMAT TabSeparated" < data.tsv
```

在文档里可以看到更多 ClickHouse 处理 CSV 格式族的能力，包括[跳过行](https://clickhouse.com/docs/en/integrations/data-formats/csv-tsv/#skipping-lines-in-a-csv-file)、控制 [Null 值](https://clickhouse.com/docs/en/integrations/data-formats/csv-tsv#treating-null-values-in-csv-files)、[自动解压](https://clickhouse.com/docs/en/integrations/data-formats/csv-tsv#working-with-large-csv-files)等等。

### JSON 数据

ClickHouse 几乎能处理任何形态的 JSON：值数组、对象的对象，或者一个个独立的 JSON 对象。

例如，一个日志应用可能按「一行一个 JSON 对象」的方式写日志（也就是 [NDJson](http://ndjson.org/)）。这种情况可以用 ClickHouse 的 [JSONEachRow](https://clickhouse.com/docs/en/interfaces/formats/#jsoneachrow) 格式应对：

```bash
clickhouse-client -q "INSERT INTO sometable FORMAT JSONEachRow" < access.log
```

可以看看不同形态的 JSON 数据如何[加载进 ClickHouse](https://clickhouse.com/docs/en/integrations/data-formats/json#importing-json-data)，以及如何[导出](https://clickhouse.com/docs/en/integrations/data-formats/json#exporting-json-data)。值得一提的是，ClickHouse 也支持 MongoDB 使用的 [BSON 格式](https://clickhouse.com/docs/en/integrations/data-formats/json#importing-and-exporting-bson)。

## 用正则处理自定义文本格式

除了 CSV 或 JSON 这类标准格式，ClickHouse 也支持基于[正则表达式](https://clickhouse.com/docs/en/integrations/data-formats/templates-regexp#importing-data-based-on-regular-expressions)的数据导入。这时应当使用 [`Regexp`](https://clickhouse.com/docs/en/interfaces/formats/#data-format-regexp) 格式，并配合 `format_regexp` 选项，其中包含带捕获组的正则表达式（捕获组会被当作表的列）：

```sql
INSERT INTO some_log FROM INFILE 'custom.txt'
SETTINGS
  format_regexp = '([0-9]+?) \[(.+?)\] \- "(.+)"'
FORMAT Regexp
```

这条查询可以用来加载下面这个示例文件：

```text
121201 [notice] - "Started service"
121202 [error] - "Configuration file not found"
122203 [warning] - "Creating default configuration file"
```

处理自定义文本格式的另一个选择是使用 [Template 格式](https://clickhouse.com/docs/en/integrations/data-formats/templates-regexp#importing-based-on-a-template)。在导出方向，Template 格式还要更强，因为它能把查询结果渲染成更「高层」的格式，比如 [HTML](https://clickhouse.com/docs/en/integrations/data-formats/templates-regexp#exporting-to-html-files)。

## Native 与二进制格式

ClickHouse 有自己的 [Native 格式](https://clickhouse.com/docs/en/integrations/data-formats/binary-native#exporting-in-a-native-clickhouse-format)，可用于导入和导出数据。在处理速度和空间占用上，它都比文本格式更高效。当两台 ClickHouse 服务器之间没有直接连接时，Native 格式对传数据很有用。例如，把数据从一台 ClickHouse 服务器传到 ClickHouse Cloud：

```bash
clickhouse-client -q "SELECT * FROM some_table FORMAT Native" | \
clickhouse-client --host some.aws.clickhouse.cloud --secure \
--port 9440 --password 12345 \
-q "INSERT INTO some_table FORMAT Native"
```

[二进制格式](https://clickhouse.com/docs/en/integrations/data-formats/binary-native#exporting-to-rowbinary)通常比文本格式更高效也更安全，但支持面有限。ClickHouse 有面向通用二进制场景的 `RowBinary` 格式，`RawBLOB` 则用于（但不限于）文件。此外，ClickHouse 还支持一些流行的序列化格式，比如 [Protocol Buffers](https://clickhouse.com/docs/en/integrations/data-formats/binary-native#protocol-buffers)、[Cap'n Proto](https://clickhouse.com/docs/en/integrations/data-formats/binary-native#capn-proto) 和 [Message Pack](https://clickhouse.com/docs/en/integrations/data-formats/binary-native#messagepack)。

> 💡 **译注**：为什么 `Native` 会比 CSV 快那么多，而它又为什么不能当作通用交换格式？因为 `Native` 是**按列分块并自带类型信息**的二进制布局：每个 block 的列数、列名、类型、行数都写在前面，后面是每列的原始二进制值（整数直接是定长的机器字节，字符串是长度前缀 + 字节）。读取端不需要解析文本、不需要推断类型、不需要按行拆行再拼列，可以整块拷进内存直接进向量化执行路径。而 CSV 每一步都要做这些事：找分隔符、去引号、把 `"12345"` 转成 `UInt64`、把散落的字段归到列。代价是 `Native` 与 ClickHouse 的版本和类型系统强绑定——跨版本、跨系统它就不保证可读，所以它适合 ClickHouse 到 ClickHouse（比如你的自建集群迁到 ClickHouse Cloud），不适合当作给别的系统消费的数据交换格式；那种场合应当用 Parquet 或 Arrow。

## Parquet 与其他 Apache 格式

Apache 有多个在 Hadoop 环境里流行的数据存储与序列化格式。ClickHouse 全都能处理，[包括 Parquet](https://clickhouse.com/docs/en/integrations/data-formats/parquet-arrow-avro-orc#working-with-parquet-data)。

我们可以从 Parquet 文件导入数据：

```sql
clickhouse-client -q "INSERT INTO some_table FORMAT Parquet" < data.parquet
```

借助 [`file()`](https://clickhouse.com/docs/en/sql-reference/table-functions/file/) 函数和 [`clickhouse-local`](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local)，我们可以在真正把数据加载进表之前先探查它：

```sql
SELECT *
FROM file('data.parquet')
LIMIT 3;

┌─path──────────────────────┬─date───────┬─hits─┐
│ Akiba_Hebrew_Academy      │ 2017-08-01 │  241 │
│ Aegithina_tiphia          │ 2018-02-01 │   34 │
│ 1971-72_Utah_Stars_season │ 2016-10-01 │    1 │
└───────────────────────────┴────────────┴──────┘
```

我们也可以借助客户端把数据导出到 Parquet 文件：

```sql
clickhouse-client -q "SELECT * FROM some_table FORMAT Parquet" > file.parquet
```

关于其他受支持的 Apache 格式，可以看 [Avro](https://clickhouse.com/docs/en/integrations/data-formats/parquet-arrow-avro-orc#importing-and-exporting-in-avro-format)、[Arrow](https://clickhouse.com/docs/en/integrations/data-formats/parquet-arrow-avro-orc#working-with-arrow-format) 和 [ORC](https://clickhouse.com/docs/en/integrations/data-formats/parquet-arrow-avro-orc#importing-and-exporting-orc-data)。

## SQL dump

虽然 SQL dump 在存储和传输数据方面都不高效，但 ClickHouse 支持从 MySQL dump 加载数据，也支持为 MySQL、PostgreSQL 和其他数据库生成 SQL dump。

要生成 SQL dump，应当使用 [`SQLInsert`](https://clickhouse.com/docs/en/interfaces/formats/#sqlinsert) 格式：

```sql
SET output_format_sql_insert_table_name = 'a_table_name';
SET output_format_sql_insert_include_column_names = 0;
SELECT * FROM some_table
INTO OUTFILE 'dump.sql'
FORMAT SQLInsert;
```

这会生成一个 `dump.sql` 文件，里面是 SQL 的 values dump。它会把 `a_table_name` 当作表名，并跳过列声明。之后就可以喂给别的 DBMS：

```bash
psql < dump.sql
```

ClickHouse 也支持用 [`MySQLDump`](https://clickhouse.com/docs/en/interfaces/formats/#mysqldump) 格式从 MySQL dump 导入数据：

```sql
cat mysql-dump.sql | clickhouse-client -q "INSERT INTO some_data FORMAT MySQLDump"
```

关于在 ClickHouse 里[导入和导出 SQL 数据](https://clickhouse.com/docs/en/integrations/data-formats/sql)，可以看更多内容。

## 用于性能测试的 Null 格式

还有一种特殊的 [Null](https://clickhouse.com/docs/en/interfaces/formats/#null) 数据格式，它什么都不打印，只等查询执行完：

```sql
SELECT *
FROM big_table
LIMIT 100000
FORMAT `Null`

0 rows in set. Elapsed: 1.112 sec. Processed 131.07 thousand rows, 167.57 MB (117.86 thousand rows/s., 150.68 MB/s.)
```

ClickHouse 服务器仍然会把数据返回给客户端，只是不打印出来。这让 `Null` 格式在测试「结果集大到装不进终端」的查询性能时很有用。

## 美化命令行输出

默认情况下，ClickHouse 在命令行客户端里用 [PrettyCompact](https://clickhouse.com/docs/en/interfaces/formats/#prettycompact) 格式。它有时会分块输出数据（结果一返回就打印）：

```text
┌─id──────────────────────────┬─gender─┬─birth_year─┐
│ B7mkoLYIZEdoPkfCRTKtYg_0000 │ female │ 1951       │
└─────────────────────────────┴────────┴────────────┘
┌─id──────────────────────────┬─gender─┬─birth_year─┐
│ nzHXUMnmjspwV4JxL-KqzQ_0000 │ female │ 1956       │
└─────────────────────────────┴────────┴────────────┘
┌─id──────────────────────────┬─gender─┬─birth_year─┐
│ 5cs05UbDttZBFBE6tPpjUg_0000 │ male   │ 1989       │
│ 5cs05UbDttZBFBE6tPpjUg_0000 │ male   │ 1989       │
└─────────────────────────────┴────────┴────────────┘
...
```

我们可以用 [PrettyCompactMonoBlock](https://clickhouse.com/docs/en/interfaces/formats/#prettycompactmonoblock) 让 ClickHouse 把结果作为单个表输出：

```sql
SELECT * FROM some_table
FORMAT PrettyCompactMonoBlock;

┌─id──────────────────────────┬─gender─┬─birth_year─┐
│ B7mkoLYIZEdoPkfCRTKtYg_0000 │ female │ 1951       │
│ nzHXUMnmjspwV4JxL-KqzQ_0000 │ female │ 1956       │
│ 5cs05UbDttZBFBE6tPpjUg_0000 │ male   │ 1989       │
│ 5cs05UbDttZBFBE6tPpjUg_0000 │ male   │ 1989       │
│ mcXoSkxAk-1xGpSiqnCB1Q_0000 │ female │ 1961       │
└─────────────────────────────┴────────┴────────────┘
```

不那么紧凑、但更容易看懂的是 [Pretty](https://clickhouse.com/docs/en/interfaces/formats/#pretty) 格式（另外还有用于单表输出的 [PrettyMonoBlock](https://clickhouse.com/docs/en/interfaces/formats/#prettymonoblock)）：

```sql
SELECT FROM some_table
FORMAT PrettyMonoBlock;

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ path                           ┃ hits ┃ bar(hits, 0, 1500, 25)  ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Bangor_City_Forest             │   34 │ ▌                       │
├────────────────────────────────┼──────┼─────────────────────────┤
│ Alireza_Afzal                  │   24 │ ▍                       │
├────────────────────────────────┼──────┼─────────────────────────┤
│ Akhaura-Laksam-Chittagong_Line │   30 │ ▌                       │
├────────────────────────────────┼──────┼─────────────────────────┤
│ 1973_National_500              │   80 │ █▎                      │
├────────────────────────────────┼──────┼─────────────────────────┤
│ Attachment                     │ 1356 │ ██████████████████████▌ │
├────────────────────────────────┼──────┼─────────────────────────┤
│ Kellett_Strait                 │    5 │                         │
├────────────────────────────────┼──────┼─────────────────────────┤
│ Ajarani_River                  │   30 │ ▌                       │
├────────────────────────────────┼──────┼─────────────────────────┤
│ Akbarabad,_Khomeyn             │    8 │ ▏                       │
├────────────────────────────────┼──────┼─────────────────────────┤
│ Adriaan_Theodoor_Peperzak      │   88 │ █▍                      │
├────────────────────────────────┼──────┼─────────────────────────┤
│ Alucita_dryogramma             │    1 │                         │
└────────────────────────────────┴──────┴─────────────────────────┘
```

最后，我们还可以用 [PrettySpace](https://clickhouse.com/docs/en/interfaces/formats/#prettyspace) 格式（以及 [PrettySpaceMonoBlock](https://clickhouse.com/docs/en/interfaces/formats/#prettyspacemonoblock)）让 ClickHouse 去掉表格网格线：

```sql
SELECT FROM some_table
FORMAT PrettySpace;

 path                             hits   bar(hits, 0, 1500, 25)

 Bangor_City_Forest                 34   ▌
 Alireza_Afzal                      24   ▍
 Akhaura-Laksam-Chittagong_Line     30   ▌
 1973_National_500                  80   █▎
 Attachment                       1356   ██████████████████████▌
 Kellett_Strait                      5
 Ajarani_River                      30   ▌
 Akbarabad,_Khomeyn                  8   ▏
 Adriaan_Theodoor_Peperzak          88   █▍
 Alucita_dryogramma                  1
```

## 原文小结

ClickHouse 为你能想到的所有格式都提供了工具——标准文本、二进制或自定义的。在官方文档和[我们的新指南](https://clickhouse.com/docs/en/integrations/data-formats)里可以深入了解各种数据格式，我们计划持续增强这些内容。也建议试试 [clickhouse-local](https://clickhouse.com/blog/extracting-converting-querying-local-files-with-sql-clickhouse-local)，它是一个强大的便携工具，可以查询、转换和变换本地文件里的数据。

---

## 总结

- **先分两类再选格式**：文本格式（CSV/TSV/JSON/CustomSeparated/Regexp/Template）可读、可 diff、跨系统通用，但要付解析成本；二进制与列式格式（`Native`、`RowBinary`、Parquet、Arrow、ORC）体积小、解析快，但需要双方对 schema 有共识。选错的代价通常在「每天重跑一次导入」这类长期成本上才显现。
- **`Native` 是 ClickHouse→ClickHouse 的专用捷径，不要当交换格式**。它与版本和类型系统绑定，跨系统不保证可读；对外交换应当用 Parquet/Arrow。
- **脏数据不必先洗**。`format_csv_delimiter` 解决分隔符，`CustomSeparated` 的三个 `format_custom_*` 设置解决转义与行分隔，`Regexp` + 捕获组解决「一行一个自由格式日志」——这些都在读取时生效，省掉了预处理脚本。
- **探索和导入应当分成两步**：`file()` 表函数配合 `clickhouse-local` 可以先对本地 Parquet 之类跑 `SELECT ... LIMIT 3` 摸清形状，确认无误再 `INSERT`，避免把脏数据灌进生产表。
- **`Null` 格式是压测专用工具**：数据仍会从服务器传回客户端，只是不打印，所以它测的是真实的执行与传输开销，而不是「跳过输出」的假象。
- 容易忽略的一点：`Pretty` 系列只影响**显示**，不影响数据内容与传输量——想减小结果体积，要换 `JSONEachRow`、`Native` 这类紧凑格式，而不是换美化格式。
