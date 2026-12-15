# Java Client……还有续集？！

> 原文标题：Java Client… the SEQUEL?!
> 原文链接：https://clickhouse.com/blog/java-client-sequel
> 发布日期：2024-06-28

---

## 核心要点

- ClickHouse Java 客户端 v1 已积累近十年，抽象层过多导致「简单查询要写大量样板代码」，官方因此启动 **v2 重构**，早期 alpha 版可在 [clickhouse-java 仓库](https://github.com/ClickHouse/clickhouse-java)获取。
- v2 的核心变化是**按对象自动生成序列化器**：注册一次 POJO 类，客户端自己挑最高效的格式（如 `RowBinary`）并完成序列化，用户不再手写 `RowBinary` / `RowBinaryWithDefault`。
- 出于安全考虑，v2 **默认关闭**响应对象复用这类低层优化，所有查询结果不可变并惰性反序列化以降低内存占用；未来计划改成显式 opt-in。
- 客户端对象改为 **builder 风格**，所有设置通过方法链赋值、内部统一校验，`Client.Builder` 最后 `build()` 出实例。
- 读数据支持集合式（`queryAll`）与迭代式（`queryRecords`）两种口径，已内置 `RowBinary` 与 `Native` 读取器，CSV/TSV 读取器在路上。
- **v1 客户端的安全修复、bug 修复与小幅增强支持到 2025 年底**，之后重心转向 v2；反馈渠道是 GitHub 的 `v2-feedback` 标签。

## 导读

这是 ClickHouse Java 客户端 v2 重构的发布说明。文章先承认 v1 的问题：为了灵活性堆了太多抽象层，导致跑一条简单查询也要写大量样板代码；插入复杂类型（嵌套数组、Map）时还要用户自己处理 `RowBinary` 序列化，容易出错。接着讲 v2 的三条设计目标——API 直观、文档自解释、代码库瘦身——并用四个代码片段演示 builder 建客户端、插入 POJO、插入 `InputStream` 与读取结果。最后是一段时间承诺：v1 支持到 2025 年底。如果你正在用 `clickhouse-java`，这篇决定了你要不要现在开始试 client-v2。

一个像 ClickHouse 这样快速、健壮、功能完整的数据库，需要一个能在这些特性上与之对齐的语言客户端生态，才能把潜力发挥到最大。作为最受欢迎的集成之一，[ClickHouse Java](https://github.com/ClickHouse/clickhouse-java) 客户端扮演着关键角色：它为 Java 应用提供了一条顺畅高效地与 ClickHouse 数据库交互的路径。更重要的是，这个客户端通过提供熟悉而直观的接口提升了开发者生产力，降低了数据库操作的复杂度，也让开发流程更高效。

近十年来，这个包被广泛采用，这本身就是对社区成员与 ClickHouse 团队成员贡献质量的证明——他们的协作推动了创新，也自然地扩展了功能集。不过，和任何体量可观的软件包一样，总有一个时刻需要正面处理关键挑战，以改善整体开发者体验并为未来的扩展做准备。

本文介绍 ClickHouse Java 项目的重构工作及其动因。同时你现在就可以在[我们的仓库](https://github.com/ClickHouse/clickhouse-java)里试用**早期 alpha** 版本。

### 我们看到的问题

我们听到了用户的声音，也知道 v1 在整体开发者体验上存在挑战——我们听得很清楚，而且自己也踩过！

#### 简单操作却过度复杂

目前用这个客户端做简单操作需要过量的样板代码和不直观的写法，[这个例子](https://github.com/ClickHouse/clickhouse-java/blob/5be856ee40fd2c7ab75e50cfd906d30a0be9491f/examples/client/src/main/java/com/clickhouse/examples/jdbc/Main.java)可以说明问题。多年来为了增强灵活性，我们加上了大量抽象。但我们认识到，并不是每个用户都需要、或愿意为了执行一条简单查询而去理解这些抽象。新的 API 目标是提供直观、自解释的接口和合理的默认值，让用户在启动项目时不必翻客户端源码。

#### 数据插入与读取的复杂度

用 Java 客户端插入或读取数据，要求你对 ClickHouse 的数据格式有透彻理解。Java 客户端在插入操作中支持 JSON 与 RowBinary 两种数据格式。对于延迟要求严格的场景，更紧凑、开销更低的格式（例如 RowBinary）是更优选择。

> 💡 **译注**：为什么 `RowBinary` 比 JSON 更值得推荐？ClickHouse 的原生协议按列式块传输，而 `RowBinary` 是逐行紧凑的二进制布局——没有字段名、没有文本数字解析、没有分隔符转义，服务端几乎可以直接把字节按列类型读入。代价是**顺序与类型必须严格对齐**，一旦 schema 有偏差，报错信息往往指向不了出错的那一列。v2 让客户端按注册的 POJO 生成序列化器，本质上是把这层易错的「人工对齐」变成编译期可见的映射关系。

遗憾的是，当前实现要求用户在自己的应用里管理 RowBinary 的序列化与反序列化。尽管客户端提供了一组辅助工具，但编写 RowBinary 与 RowBinaryWithDefault 的过程复杂且容易出错，处理嵌套数组、Map 这类复杂类型时尤其如此。新版客户端通过「解析数据对象后生成序列化器」来解决这个问题。用户只需注册这些对象类，剩下的交给客户端。

#### 不安全的低层优化

某些低层优化——比如复用响应对象——会带来潜在危险的副作用，在你的应用里可能出乎意料。我们没有默认开启这些「优化」，而是暂时禁用了它们：所有查询结果都不可变，并惰性反序列化以降低内存占用。

我们正在讨论未来采用显式 opt-in 的方式来改变这一点，让对内存与 CPU 效率有高要求的用户主动开启——如果你对这件事有想法，请一定告诉我们！

### 新客户端 API 的目标

我们想通过以下几点来集中解决这些问题（让人们「直接开始用客户端」）：

#### 直观的 API

这是最大的动因，因为现有客户端非常复杂——层数太多、抽象太多，很难判断在哪儿该用哪个方法。我们想精简整个流程，让它顺畅地流动。

#### 改进文档

文档是许多开发者的痛点——它几乎从来不是你想要的样子，而且随着底层代码演进往往变得过时。我们希望确保 API 是自解释的：必填参数一眼可见（不用再去翻文档列表），可选参数也更显眼。

这还包括更多实现示例——API 面收窄之后，新的示例代码应该能帮大家更快上手！

#### 清理代码库

我相信很多人都能印证：代码库活得越久，积累的历史包袱越多。过去 8 年多里我们弃用了一些客户端代码，但现在是时候真正修剪掉它们了（并在原处弃用新的东西）。我们相信从长期看，这会让参与贡献更舒服。

## 那就先试起来！

### 初始化

创建客户端对象采用 builder 风格。所有设置通过方法赋值，然后在内部统一校验：

```java
Client.Builder clientBuilder = new Client.Builder()
                .addEndpoint(endpoint)
                .setUsername(user)
                .setPassword(password)
                .compressServerResponse(true)
                .setDefaultDatabase(database);

this.client = clientBuilder.build();
```

### 插入 POJO

下面是一个用示例 POJO 配合新序列化 API 插入数据的写法（注意需要提供 getter）：

```java
public class ArticleViewEvent {
    private Double postId;
    private LocalDateTime viewTime;
    private String clientId;
}
```

在使用插入方法之前，需要先注册它：

```java
client.register(ArticleViewEvent.class, client.getTableSchema(TABLE_NAME));
```

`register` 的第二个参数是表 schema，可以是完全对应的一张表，也可以是自定义的。

最后，把 `ArticleViewEvent` 对象的集合传给 `insert` 方法：

```java
ArrayList<ArticleViewEvent> events = … ; // filled collection
client.insert(TABLE_NAME, events, new InsertSettings());
```

新客户端会自动挑选最高效的格式，并把数据传给服务端。

[查看完整示例](https://github.com/ClickHouse/clickhouse-java/blob/main/examples/client-v2/src/main/java/com/clickhouse/examples/client_v2/POJO2DbWriter.java)

### 从流插入数据

有些场景下数据已经是 ClickHouse 支持的格式，比如 JSONEachRow。此时不需要注册任何东西，直接把数据以 `InputStream` 传入：

```java
public void insertData_JSONEachRowFormat(InputStream inputStream) {
   try {
     InsertResponse response = client.insert(TABLE_NAME,
            inputStream,
            ClickHouseFormat.JSONEachRow)
       .get(3, TimeUnit.SECONDS);

     log.info("Insert finished: {} rows written",
                      response.getWrittenRows());



   } catch (Exception e) {
           log.error("Failed to write JSONEachRow data", e);
           throw new RuntimeException(e);
   }
}
```

[查看完整示例](https://github.com/ClickHouse/clickhouse-java/blob/main/examples/client-v2/src/main/java/com/clickhouse/examples/client_v2/Stream2DbWriter.java)

### 读取数据

从 ClickHouse 读数据，可以作为记录集合读取，也可以迭代遍历。尽管我们已经为你实现了 RowBinary 与 Native 格式的读取器，读取原始数据同样可行。针对 CSV、TSV 这类常见格式，更多读取器也在路上。

下面是从结果集中取第一条记录的例子：

```java
GenericRecord hostnameRecord = client
    .queryAll("SELECT hostname()")
    .stream()
    .findFirst()
    .get();
```

或者直接取一个集合：

```java
   List<GenericRecord> records = client.queryAll(
        "SELECT col1, col2, col3 FROM " + DATASET_TABLE
   );


   for (GenericRecord record : records) {
        record.getString(3); // string column col3
   }
```

如果需要从响应里拿到更多信息，`com.clickhouse.client.api.Client#queryRecords` 会更顺手。它返回 `com.clickhouse.client.api.query.Records`，这是一个可迭代对象，同时提供了通向底层服务端响应的接口。

```java
    Records records = client.queryRecords(
        "SELECT col1, col2, col3 FROM " + DATASET_TABLE
    ).get(3, TimeUnit.SECONDS);
    System.out.println("Result rows: " + records.getResultRows());


    for (GenericRecord record : records) {
        record.getString(3); // string column col3
    }
```

## 下一步

接下来几周、几个月里，我们会继续重构部分底层客户端代码并扩展 v2 代码，所以非常希望**你**来试一把！拿 [0.6.1+ 版本](https://central.sonatype.com/artifact/com.clickhouse/clickhouse-java/0.6.1)（已包含早期 alpha 版）的 Java 客户端，开始摆弄 client-v2——没有什么测试比真实用户在野外用起来更有价值。

### 我可以在哪里提问／报告问题？

幸好你问了！最好的地方是在我们的 [GitHub 仓库](https://github.com/ClickHouse/clickhouse-java/labels/v2-feedback)用 `v2-feedback` 标签建 issue，你也可以在[社区 Slack](http://clickhouse.com/slack) 找到我们。有任何问题、意见或顾虑都请告诉我们——我们真的很想听到你的声音！

### 旧版客户端怎么办？

我们会继续用安全修复、bug 修复和小幅增强来支持旧版（v1）客户端，直到 2025 年底；但今后我们的重心毫无疑问会放在新客户端上。

另见：

[使用 V2 的 Java 示例应用](https://github.com/ClickHouse/clickhouse-java/tree/main/examples/client-v2)

## 总结

- **重构动因是抽象税**：v1 为了兼容各种需求堆了太多层，代价是简单查询也要写大量样板代码；v2 用「合理默认值 + 自解释接口」把这笔税砍掉。
- **序列化下沉到客户端**：注册 POJO 类后由客户端生成序列化器并自动挑选最高效的格式，`RowBinary` 这类手工活（尤其是嵌套数组与 Map）不再由用户承担——这是 v2 最实质的收益。
- **安全默认值优先于极致性能**：响应对象复用默认关闭，结果不可变且惰性反序列化；需要极限内存/CPU 效率的团队目前拿不到这层优化，未来会以 opt-in 形式开放。
- **迁移节奏要看清楚**：`0.6.1+` 已经包含 client-v2 的早期 alpha，但仍是 alpha；v1 只承诺到 2025 年底的安全与 bug 修复，新项目可以开始评估 v2，存量系统不必急着搬。
- **注意 API 口径差异**：`queryAll` 返回集合、`queryRecords` 返回可迭代的 `Records` 并额外暴露服务端响应元信息（如 `getResultRows`），选哪个取决于你需不需要响应元数据。
