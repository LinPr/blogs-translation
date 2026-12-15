# 用 ClickHouse 查询 Pandas DataFrame

> 原文标题：Querying Pandas DataFrames with ClickHouse
> 原文链接：https://clickhouse.com/blog/querying-pandas-dataframes
> 发布日期：2023-11-15
> 原文作者：Mark Needham

---

## 核心要点

- chDB 是一个由 ClickHouse 驱动的 Python 库，可以通过 `pip install chdb` 安装，它让 Pandas DataFrame 直接变成可被 SQL 查询的「表」。
- 用法是把 DataFrame 当作具名参数传给 `cdf.query()`，参数名在 SQL 里以 `__<参数名>__` 的形式引用，一次可以传多个。
- 多个 DataFrame 之间可以直接 JOIN：文中用房屋价格表关联城市元数据表，在 `city_ascii` 和 `province_name` 上做连接。
- 查询结果不是 DataFrame，而是 `chdb.dataframe.query.Table`，它可以继续用 SQL 查询（表名是 `__table__`），也能通过 `to_pandas()` 转回 Pandas。
- 整个流程不需要起服务、不需要导入数据、不需要建表：数据从 CSV 读进 DataFrame 之后，直接进入 ClickHouse 的查询引擎。

## 导读

数据分析的默认起点是 Pandas，但一旦数据量变大、或者需要 JOIN、聚合、`GROUP BY`，Pandas 就有点吃力。这篇短文给出的答案是 chDB：一个把 ClickHouse 引擎嵌进 Python 进程的库，让 DataFrame 不落地就能被 SQL 查询。作者用一个加拿大房价的 Kaggle 数据集走完全程：读 CSV、按城市聚合、关联城市元数据、再倒回 Pandas 做最后几步。读完之后你会知道这套 API 的三个关键动作——具名参数、`__table__`、`to_pandas()`——分别对应什么。

---

（原文此处嵌入一段演示视频：[Querying Pandas DataFrames with ClickHouse](https://www.youtube.com/watch?v=udlfgc5eVTY)）

在数据分析的世界里，Pandas 被当作大多数基于 Python 的数据探索的起点。但如果我们想用一个 OLAP 数据库——比如 ClickHouse——来查询 DataFrame，借它的查询引擎和 SQL 能力呢？

这时候就该 [chDB](https://github.com/chdb-io/chdb/tree/main) 出场了，它是一个由 ClickHouse 驱动的 Python 库。我们已经在博客上[介绍](https://clickhouse.com/blog/welcome-chdb-to-clickhouse)[过几次](https://clickhouse.com/blog/chdb-embedded-clickhouse-rocket-engine-on-a-bicycle) chDB，不过这篇要聚焦的是它查询 Pandas DataFrame、把它们连接起来、做聚合，再把结果导回 Pandas 的能力。

chDB 发布在 PyPI 上，所以用 pip 就能装：

```bash
pip install chdb
```

我们还需要装 Pandas 和 PyArrow，因为 chDB 的 DataFrame 功能依赖这两个库：

```bash
pip install pandas pyarrow
```

好，可以开始了。我们要探索的是 [Kaggle 的加拿大主要城市房价数据集](https://www.kaggle.com/datasets/jeremylarcher/canadian-house-prices-for-top-cities)，其中包含 2021 年人口普查的房地产数据。

下载好 CSV 之后，我们把它读进一个 Pandas DataFrame。

```python
import pandas as pd
house_prices = pd.read_csv(
  filepath_or_buffer="data/HouseListings-Top45Cities-10292023-kaggle.csv",
  encoding = "ISO-8859-1"
)
```

然后看几条记录：

```python
house_prices.head(n=2).T
```

```text
                                          0                      1
City                                Toronto                Toronto
Price                              779900.0               799999.0
Address               #318 -20 SOUTHPORT ST  #818 -60 SOUTHPORT ST
Number_Beds                               3                      3
Number_Baths                              2                      1
Province                            Ontario                Ontario
Population                          5647656                5647656
Latitude                            43.7417                43.7417
Longitude                          -79.3733               -79.3733
Median_Family_Income                97000.0                97000.0
```

## 用 ClickHouse 查询 DataFrame

要在 chDB 里查询 DataFrame，需要先导入 `chdb.dataframe` 模块：

```python
import chdb.dataframe as cdf
```

这个模块里有一个叫 `query` 的函数可以用。我们可以把 1 个或多个 DataFrame 作为具名参数传进去，然后在查询里引用它们。参数名在 SQL 中以 `__<参数名>__` 的形式访问。下面这条查询找出房产数量最多的 10 个城市：

```python
cdf.query(
    house_prices=house_prices,
    sql="""
FROM __house_prices__
SELECT City, Province, count(*)
GROUP BY ALL
LIMIT 10
""")
```

```text
             City            Province  count()
    b'White Rock' b'British Columbia'     1175
       b'Toronto'          b'Ontario'     1276
       b'Kelowna' b'British Columbia'     1280
      b'Winnipeg'         b'Manitoba'      530
      b'Winnipeg'          b'Ontario'        1
      b'Red Deer'          b'Alberta'      326
   b'Thunder Bay'          b'Ontario'      154
    b'Lethbridge'          b'Alberta'      379
b'St. Catharines'          b'Ontario'     1268
b'Trois-Rivieres'           b'Quebec'      165
```

{{< figure src="/images/posts/clickhouse/blog-0793-querying-pandas-dataframes/01-flow.svg" caption="chDB 的数据通路：DataFrame 以具名参数进入 SQL，返回的 Table 还能再查，最后用 to_pandas() 交回 Python。" >}}

> 💡 **译注**：为什么参数名要写成 `__house_prices__` 这种双下划线形式？因为这段 SQL 并不是由 Pandas 解析，而是要交给 ClickHouse 的解析器。chDB 的做法是把每个传入的 DataFrame 注册成引擎里的一张临时表，表名就是你传的参数名，再把它包上一层双下划线做命名空间隔离——这样即便你的 DataFrame 叫 `select` 或 `system`，也不会和 SQL 关键字、系统表撞名。理解了这一点，后面 `__table__` 的写法就不奇怪了：那只是把「当前结果表」也当成一张名为 `table` 的临时表。

## 用 ClickHouse 连接 DataFrame

除了查询单个 DataFrame，我们还可以把它们连接起来。为此再引入另一份数据集，其中包含[加拿大城市的元数据](https://simplemaps.com/data/canada-cities)。先看一眼：

```python
cities = pd.read_csv(
    filepath_or_buffer="data/canadacities.csv"
)

cities.head(n=1).T
```

```text
                                                               0
city                                                     Toronto
city_ascii                                               Toronto
province_id                                                   ON
province_name                                            Ontario
lat                                                      43.7417
lng                                                     -79.3733
population                                             5647656.0
density                                                   4427.8
timezone                                         America/Toronto
ranking                                                        1
postal         M5T M5V M5P M5S M5R M5E M5G M5A M5C M5B M5M M5...
id                                                    1124279679
```

我们可以通过 `city_ascii` 和 `province_name` 两个字段，把这个 DataFrame 与第一个连接起来。

```python
top_cities = cdf.query(
    house_prices=house_prices,
    cities=cities,
    sql="""
FROM __house_prices__ AS hp
JOIN __cities__ AS c
ON c.city_ascii = hp.City AND c.province_name = hp.Province
SELECT City, Province, count(*),
       round(avg(Price)) AS avgPrice,
       round(max(Price)) AS maxPrice,
       ranking, density
GROUP BY ALL
LIMIT 10
""")
```

查看 `top_cities` 变量，会看到类似下面的结果：

```text
           City   Province  count()  avgPrice   maxPrice  ranking  density
   b'Brantford' b'Ontario'      628  955923.0  6495000.0        2   1061.2
    b'Hamilton' b'Ontario'     1289  975543.0 10995000.0        2    509.1
 b'Thunder Bay' b'Ontario'      154  459703.0  5599000.0        2    332.1
     b'Caledon' b'Ontario'     1336 1383366.0  9995000.0        3    111.2
     b'Calgary' b'Alberta'     1322  660046.0  5250000.0        1   1592.4
     b'Windsor' b'Ontario'      720  643019.0  2750000.0        2   1572.8
b'Medicine Hat' b'Alberta'      277  448137.0  1475000.0        3    565.1
    b'Montreal'  b'Quebec'      212  931392.0  4400000.0        1   4833.5
    b'Edmonton' b'Alberta'     1351  425582.0  4463445.0        1   1320.4
     b'Sudbury' b'Ontario'      203  596087.0  7699900.0        2     52.1
```

`top_cities` 的类型是 `<class 'chdb.dataframe.query.Table'>`，而且我们其实也可以用 SQL 再查询 chDB 的表。这同样通过 `query` 函数完成，底层表以 `__table__` 的形式可访问。

所以，如果想取 `top_cities` 的前 5 行，可以这么写：

```python
top_cities.query("""
FROM __table__
SELECT City, maxPrice, ranking, density
LIMIT 5
""")
```

```text
          City   maxPrice  ranking  density
  b'Brantford'  6495000.0        2   1061.2
   b'Hamilton' 10995000.0        2    509.1
b'Thunder Bay'  5599000.0        2    332.1
    b'Caledon'  9995000.0        3    111.2
    b'Calgary'  5250000.0        1   1592.4
```

## 把 chDB 表导出为 Pandas DataFrame

如果 ClickHouse 这边查得差不多了，我们随时可以用 `to_pandas` 函数把这张表转回 Pandas DataFrame：

```python
top_cities_df = top_cities.to_pandas()
```

最后在 Pandas 里再做一点查询收尾：

```python
(top_cities_df[top_cities_df["Province"] == b"Ontario"]
  .sort_values(["ranking", "density"])
  .drop(["Province"], axis=1)
)
```

```text
          City  count()  avgPrice   maxPrice  ranking  density
    b'Sudbury'      203  596087.0  7699900.0        2     52.1
b'Thunder Bay'      154  459703.0  5599000.0        2    332.1
   b'Hamilton'     1289  975543.0 10995000.0        2    509.1
  b'Brantford'      628  955923.0  6495000.0        2   1061.2
    b'Windsor'      720  643019.0  2750000.0        2   1572.8
    b'Caledon'     1336 1383366.0  9995000.0        3    111.2
```

## 结语

chDB 还在持续演进，但它现在能做的事情已经相当酷了。去[它的 GitHub 页面](https://github.com/chdb-io/chdb/tree/main)看看吧，试一试。

---

## 总结

- **不落地的 OLAP**：chDB 把 ClickHouse 引擎编进 Python 包，DataFrame 不用导出成 Parquet/CSV、不用建表、不用起服务，就能被 SQL 查询。对「数据已经在内存里、但想用 SQL 算」的场景，这省掉了一整段 ETL。
- **三个必须记住的写法**：传入参数用 `house_prices=...`，SQL 里用 `__house_prices__` 引用；结果表的「自己」叫 `__table__`；转回 Pandas 用 `to_pandas()`。
- **JOIN 天然可用**：多个 DataFrame 就是多张临时表，Agent 之间可以随意 JOIN、聚合，写出的是标准 ClickHouse SQL——`GROUP BY ALL`、`round`、`count(*)` 这些函数照用。
- **结果类型要注意**：`cdf.query()` 返回的是 `chdb.dataframe.query.Table`，不是 DataFrame。想用 Pandas 的 API（比如 `sort_values`）必须先 `to_pandas()`；想继续用 SQL 就在 Table 上直接 `query()`。
- **字符串是 bytes**：从结果里能看到 `b'Toronto'` 这样的前缀——chDB 把字符串列返回为 `bytes`，所以 Pandas 侧做比较要写 `b"Ontario"` 而不是 `"Ontario"`。这是最容易踩的一个坑。
