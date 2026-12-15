# ClickHouse 与 Power BI，端到端列式：Arrow Flight 连接器进入 public preview

> 原文标题：ClickHouse and Power BI, columnar end to end: the Arrow Flight connector is in public preview
> 原文链接：https://clickhouse.com/blog/power-bi-arrow-flight-connector-public-preview
> 发布日期：2026-11-19
> 原文作者：Bentsi Leviav and Alex Francoeur

---

## 核心要点

- 新的 **ClickHouse Arrow Flight 连接器 for Power BI** 进入 public preview，通过 Arrow Flight SQL 直连 ClickHouse，数据全程保持列式，不再做「列 → 行 → 列」的转换。
- 因为由 Power BI 服务自己发起连接，**不需要部署 Data gateway**，也不用装驱动；创建连接时 "Data gateway" 字段直接显示 **(none)**。
- 实测 1000 万行 × 20 列的导入模式刷新：Arrow Flight 中位数 **278 秒** vs ODBC + gateway **390 秒**，约 **1.4 倍**；ClickHouse 侧查询耗时从约 **150 秒**降到约 **5 秒**，每次加载的 CPU 从 **32.4 秒**降到 **5.2 秒**（约 6 倍）。
- 为什么不是 30 倍速：一次刷新的绝大部分时间花在数据到达**之后**——Power BI 要把这 1000 万行压缩进内存模型，这段工作与连接器无关。
- 支持的细节到齐：查询折叠（Query folding）、精确的 Decimal/UInt64 类型、默认强制 TLS 且无明文模式、`Value.NativeQuery` 原生查询。
- 上手条件：ClickHouse Cloud 上提 support ticket 开通；自管部署需 26.5 及以上，配 `arrowflight_port` 与证书；ClickHouse 自身从 25.8 起就有 Arrow Flight 接口，26.4 前后做过大幅重构。

## 导读

Power BI 和 ClickHouse 都是列式存储，但过去两者之间要经过 ODBC：数据被拆成行传过去、再在 Power BI 里拼回列。这篇公告介绍的 Arrow Flight 连接器把这一步去掉了——Power BI 服务用自带的 ADBC 驱动，通过 gRPC + TLS 直接连 ClickHouse 的 Arrow Flight 接口，查询发 SQL、结果回 Arrow record batch。文章先解释 Arrow、Flight、Flight SQL、ADBC 四个名词的层次关系，再给出对等条件下的性能实测与配置方法。读完之后你会清楚它省掉的是哪一段开销、为什么总量只快 1.4 倍，以及当前 preview 阶段该避开什么。

---

*用 Arrow Flight SQL 把 Power BI 直接连到 ClickHouse。*

ClickHouse 以列存数据。Power BI 也以列存数据。但在此之前，把数据从一边送到另一边，意味着要把它变成行、再变回列。

今天我们宣布 **ClickHouse Arrow Flight 连接器 for Power BI**，目前处于 public preview。它通过 Arrow Flight SQL——数据生态一直在靠拢的开放标准——把 Power BI 直接连到 ClickHouse，并让数据全程保持列式。

实际效果是三点：刷新直接从 Power BI 服务发起，中间不需要部署任何东西；大批量加载更快；ClickHouse 为支撑它们的计算量大幅减少。

## 为什么需要新连接器？ {#why_a_new_connector}

现有的 ClickHouse 连接器 for Power BI 建立在 ODBC 之上。它服务过大量 dashboard，并且仍然完整受支持。但 Power BI 的连接能力正在转向 Arrow 原生驱动，而新连接器是面向平台演进方向构建的。原因归结于数据的形状。

ODBC 设计于九十年代初，以行搬运数据。所以每次刷新都要把列式数据从 ClickHouse 取出、转成行、传输这些行、再在 Power BI 内部变回列。这能工作。但它有点像把一本书翻译成另一种语言再翻回来，只为让两个说同一种语言的人读它。

新连接器跳过了这次翻译。

![](https://clickhouse.com/uploads/power_bi_arrow_flight_nov2026_rows_vs_columns_e126f4da63.png)

*行与列：同一张表的两条搬运路径。示例数据。*

{{< figure src="/images/posts/clickhouse/blog-0777-power-bi-arrow-flight-connector-public-preview/01-compare.svg" caption="两条取数路径的差别：ODBC 要在中间往返行列转换并依赖 Data gateway，Arrow Flight 让列式数据一路直达，于是 ClickHouse 侧从约 150 秒的持续查询降到约 5 秒。" >}}

## Arrow Flight SQL 到底是什么？ {#what_is_arrow_flight_sql_anyway}

ClickHouse 从 25.8 起就有 Arrow Flight 接口，在 26.4 前后做了大幅重构，但我们其实一直没正式介绍过它。所以这里是简短版。它是三个概念叠在一起。

- **Apache Arrow** 是一种在内存里按列、用带类型的连续缓冲区把表排布好的标准。如果两个程序都说 Arrow，一个就能把表交给另一个，而不需要做任何转换。
- **Arrow Flight** 是一个在网络上发送这些 Arrow 表的协议，构建在 gRPC 之上。数据批次上线时的布局与它在内存中的布局一致。
- **Arrow Flight SQL** 补上数据库那一半：发一条 SQL 查询、拿回 Arrow 批次，外加客户端发现表与类型所需的元数据调用。

在这几个名字旁边你还会看到第四个：**ADBC**（Arrow Database Connectivity）。它是客户端 API，是 ODBC 与 JDBC 的 Arrow 原生对应物。应用说 ADBC，ADBC 驱动对服务端说 Flight SQL。

我们也有一个：ClickHouse 自己维护着[开源 ADBC 驱动](https://github.com/ClickHouse/adbc_clickhouse)，给想要 Arrow 原生客户端的应用用（它通过 HTTP 与 ClickHouse 通信）。Power BI 连接器不需要它，因为 Power BI 自带 Flight SQL 驱动，但如果你要自己造东西，它就在那里。

从 ClickHouse 这一侧看，它只是又多了一个接口、多了一个端口。几行 Python 就足以看到它工作：

```python
import pyarrow.flight as flight

client = flight.FlightClient("grpc+tls://<host>:9090")
token = client.authenticate_basic_token("default", "<password>")
options = flight.FlightCallOptions(headers=[token])

# Send SQL, get Arrow back.
info = client.get_flight_info(
    flight.FlightDescriptor.for_command("SELECT country, count() FROM orders GROUP BY country;"),
    options,
)
table = client.do_get(info.endpoints[0].ticket, options).read_all()
print(table)
```

那张表是真正的 Arrow 表。没有任何东西从文本里解析出来，也没有任何值在途中被转换。

## 为什么所有人都在押注 Arrow？ {#why_is_everyone_betting_on_arrow}

因为另一种选择是每个工具都发明自己把数据交给其他工具的方式，并在每一道边界上缴一笔转换税。

过去几年，数据生态已经悄悄收敛到 Arrow 这个共享格式上。Apache Spark 用它把数据在 JVM 与 Python 之间搬运。pandas 可以用 Arrow 作为 DataFrame 的底层，Polars 从底层就以 Arrow 的内存模型构建。DataFusion 是一个端到端 Arrow 原生的查询引擎，DuckDB 读写 Arrow 不需要复制。在数据转换侧，dbt v2 与其 Fusion 引擎通过 ADBC 驱动与数仓对话。

而最后一公里正在跟上：BI 与可视化工具。Microsoft 一直在把 Power BI 与 Fabric 的连接能力迁到 ADBC 与 Flight SQL 上，这正是这个连接器得以存在的前提。

> *"Our goal is to make Microsoft Fabric the easiest place to connect, integrate, and get value from data wherever it lives. The new ClickHouse connector leverages Fabric's modern data connectivity stack with ADBC and Flight SQL, bringing customers a high-performance, open-standards-based path to their ClickHouse data."*
>
> **Faisal Mohamood, Corporate Vice President of Data Integration at Microsoft**

![](https://clickhouse.com/uploads/power_bi_arrow_flight_nov2026_arrow_ecosystem_1ed90a464b.png)

*底下一个列式格式，线上一个协议，上面是不断变长的工具清单。*

对一个列式数据库来说这是双重好消息：数据永远不必离开它自然的形状，而一个做好的接口能服务整个生态的客户端。

## 新连接器是怎么工作的？ {#how_does_the_new_connector_work}

Power BI 服务本身就自带 Flight SQL 的 ADBC 驱动。新连接器用它打开一条 gRPC 连接，用 TLS 加密，直连 ClickHouse 的 Arrow Flight 接口。查询以 SQL 发出，结果以 Arrow record batch 返回。

就这样 🙂

![](https://clickhouse.com/uploads/power_bi_arrow_flight_nov2026_connection_architecture_6f357c1985.png)

*ODBC 连接器需要在 Power BI 服务与 ClickHouse 之间有一台 gateway 机器。Arrow Flight 连接器是直连。*

因为这条连接由 Power BI 服务自己建立，所以没有本地 data gateway 要部署、要定规格、要打补丁，也没有驱动要安装。当你在 Power BI 里创建连接时，"Data gateway" 字段就直接显示 **(none)**。

![](https://clickhouse.com/uploads/power_bi_arrow_flight_nov2026_power_bi_no_gateway_e24948630c.png)

*Power BI 里的 ClickHouse Arrow Flight (Preview)，Data gateway 设为 (none)。*

除了搬数据，这个连接器还做了你对一个一等公民 Power BI 数据源该有的一切期待：

- **查询折叠（Query folding）。** 你在 Power Query 里搭建的过滤、排序、分组与内连接会被下推成 SQL 交给 ClickHouse，于是繁重工作由 ClickHouse 完成，Power BI 只收到它需要的东西。
- **类型忠实。** Decimal 与 UInt64 值精确地抵达 Power Query，中途不经过浮点。 （Power BI 的数据模型随后会套用自己的数值类型，所以在需要精确的列上请选 "Fixed decimal"。）
- **默认加密。** 每条连接都是带完整证书校验的 gRPC over TLS。没有明文模式。
- **原生查询。** 需要完全掌控时，`Value.NativeQuery` 会把你写的 SQL 原样传过去。

## 好，但它更快吗？ {#ok_but_is_it_faster}

是的。以下是我们实测的结果。

我们在 Power BI 服务里用两个连接器加载同一张表：1000 万行、20 列，整数、小数、时间戳与字符串的真实混搭（包括几个高基数列，因为真实表里就有）。Arrow Flight 直连。ODBC 走一台我们尽量贴近 ClickHouse 放置的 gateway VM（在相邻的云区域），用当时的 ODBC 驱动，尽量给它最好的条件。我们在两者之间交替，各跑三次。

![](https://clickhouse.com/uploads/power_bi_arrow_flight_nov2026_import_benchmark_a72ea44789.png)

*Power BI 服务里 1000 万行的导入模式刷新。柱为三次运行的中位数，点为每次运行。*

|  | Arrow Flight（无 gateway） | ODBC + gateway |
| :---- | :---- | :---- |
| **刷新时间，中位数** | 278 s | 390 s |
| **刷新时间，全部运行** | 271 / 278 / 286 s | 377 / 390 / 460 s |
| **ClickHouse 花在查询上的时间** | 约 5 s | 约 150 s |
| **每次加载的 ClickHouse CPU** | 5.2 s | 32.4 s |
| **你在中间要跑的机器** | 无 | 一台 gateway VM，每次刷新约 2.5 分钟内占用 4 vCPU 的约 40% |

🔬 **测试环境。** ClickHouse Cloud 服务位于 AWS us-west-2，跑 ClickHouse 26.11，三个 16 GiB 副本。Power BI 工作区位于 Azure West US 的共享容量上。Gateway 位于 West US 2 的一台 4 vCPU / 16 GB Azure VM，使用 2026 年 10 月的 gateway 构建与 ClickHouse ODBC 驱动 1.5.5。两个语义模型加载同一张表、不做任何转换，并验证两条路径加载到的数据完全一致。

所以刷新大约快 **1.4 倍**，而 ClickHouse 为支撑它做的 CPU 工作大约少 **6 倍**。用 ODBC 时，查询会持续打开两分半钟，期间不断通过驱动拉行。用 Arrow Flight 时，ClickHouse 大约五秒就完事了。

如果 ClickHouse 用 5 秒而不是 150 秒回答，为什么刷新不是快 30 倍？因为一次刷新的绝大部分发生在数据到达之后。Power BI 要把这 1000 万行压缩进它的内存模型，而这段工作无论哪个连接器送数据都一样。Arrow Flight 改变的是那一点之前的所有环节。

## 几件需要留意的事 {#a_few_things_to_keep_in_mind}

这是 public preview，我们很想听你的反馈。导入模式目前是连接器表现最好的场景，DirectQuery 支持仍在成熟中，改进已经在路上。当前已知限制的清单与进展见 [ClickHouse Power BI 文档](https://clickhouse.com/docs/integrations/connectors/data-visualization/powerbi-and-clickhouse)，也可以跟进[连接器 GitHub 仓库](https://github.com/ClickHouse/power-bi-clickhouse/issues)里的 open issue。

> 💡 **译注**：为什么「ClickHouse 快 30 倍、刷新只快 1.4 倍」不矛盾？因为一次导入模式刷新是两段串联工作：取数（ClickHouse 查询 + 传输解码）与建模（Power BI 压缩进 VertiPaq 内存模型）。Arrow Flight 只优化了第一段，把它从约 150 秒压到约 5 秒；而原来 390 秒里剩下的约 240 秒几乎全是第二段，谁也省不掉。这也意味着**表越大、列越宽，连接器的相对收益越明显**；反过来，如果瓶颈本来就在 Power BI 端的建模，换连接器帮助有限。

## 我要怎么试？ {#how_can_i_try_it}

**在 ClickHouse Cloud 上**，[提交一个 support ticket](https://clickhouse.com/support/program)，请求为你的服务开启 Arrow Flight。

**在自管 ClickHouse 上**（26.5 或更高版本），用一个端口加一份证书开启该接口：

```xml
<clickhouse>
    <arrowflight_port>9090</arrowflight_port>
    <arrowflight>
        <enable_ssl>true</enable_ssl>
        <ssl_cert_file>/path/to/server.crt</ssl_cert_file>
        <ssl_key_file>/path/to/server.key</ssl_key_file>
    </arrowflight>
</clickhouse>
```

然后，在 Power BI 服务里：

1. 选择 **Get data**，搜索 **ClickHouse Arrow Flight**。
2. 填入服务器与 Arrow Flight 端口（ClickHouse Cloud 上是 9090），可选填数据库。
3. 用你的 ClickHouse 用户名与密码登录。
4. 选表并加载。

整个配置就这些：不用装驱动，中间也不用部署任何东西。

连接器是开源的，我们很想听哪些地方好用、哪些不好用。欢迎在[连接器仓库](https://github.com/ClickHouse/power-bi-clickhouse)提 issue 与反馈。

祝你 dashboard 愉快！

---

## 立即上手

想看看 ClickHouse 在你的数据上表现如何？几分钟就能开通 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-3098-get-started-today-sign-up&utm_blogctaid=3098)

---

## 总结

- **省掉的是一整段行列转换加一台 gateway 机器**，不只是「换个驱动」：ODBC 路径下数据要列→行→列走两遍，还要一台 VM 常驻中转。
- **收益的量级要看瓶颈在哪。** 取数段从约 150 秒降到约 5 秒（CPU 少 6 倍），但刷新总量只快 1.4 倍，因为 Power BI 的建模压缩那一段不受连接器影响。
- **四个名词的层次要分清**：Arrow 是内存格式，Flight 是传输协议，Flight SQL 是「查询 + 元数据」的数据库层，ADBC 是客户端 API。Power BI 自带 Flight SQL 的 ADBC 驱动，所以不用装东西。
- **生产可用性的边界**：public preview 阶段导入模式最稳，DirectQuery 仍在成熟；Cloud 需提 ticket 开通，自管需 26.5+ 并配好 TLS 证书（无明文模式）。
- **两个容易忽略的细节**：Decimal/UInt64 虽然精确抵达 Power Query，但在 Power BI 数据模型里要选 "Fixed decimal" 才保留精度；查询折叠让你的 Power Query 过滤/排序/连接下推成 SQL，这才是「ClickHouse 只做它该做的活」的关键。
