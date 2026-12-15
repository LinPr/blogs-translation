# 正式发布 ClickHouse 官方 Microsoft Power BI 连接器

> 原文标题：Announcing the official ClickHouse Connector for Microsoft Power BI
> 原文链接：https://clickhouse.com/blog/official-microsoft-power-bi-connector
> 发布日期：2024-11-19
> 原文作者：Luke Gannon & Bentsi Leviav

---

## 核心要点

- ClickHouse 现在已是 Microsoft Power BI 的**官方数据源**，Cloud 与自建实例都支持，由 ClickHouse 团队与 Microsoft 紧密合作开发。
- 连接器的前置依赖是 **ClickHouse ODBC driver**，从官方 GitHub 仓库取最新版并运行 `.msi` 安装包；装完后在 `Get Data` 菜单里搜 `ClickHouse` 即可。
- 推荐使用 **DirectQuery** 而非导入模式——前者直接查 ClickHouse，后者会把整个数据集加载进 Power BI 应用。
- 覆盖 Power BI 三个形态：**Desktop**（Windows 桌面）、**Service**（Azure 上的 SaaS）、**Mobile**（Windows / iOS / Android）。

## 导读

Power BI 是全球主流的商业智能平台，ClickHouse 用户长期在问「怎么把它接到我的库上」。这篇公告给出的答案是官方连接器：装好 ODBC driver 之后，Power BI 里搜一下就能连，不用再靠第三方插件或手动导出 CSV。文章列了需要准备的五个连接信息（Host、Port、Database name、Username、Password），并明确建议用 DirectQuery 把查询下推到 ClickHouse，而不是先全量导入。如果你只是想在 Power BI 里看 ClickHouse 的数据、又不想复制一份明细出来，这条路径现在是一等公民。

---

我们很高兴地宣布，ClickHouse 现在已成为 Microsoft Power BI 的官方数据源。Power BI 是全球领先的商业智能平台之一，我们的用户经常来问如何在 ClickHouse 上使用它。

ClickHouse 团队与 Microsoft 紧密合作构建了这个 Power BI 连接器，让你可以轻松查询 ClickHouse 实例里的数据——无论你用的是 ClickHouse Cloud，还是自己管理的实例。

## ClickHouse 连接器的可用形态

作为 Microsoft 用户事实上的数据可视化软件，我们的 Power BI 连接器让「基于 ClickHouse 里的数据创建交互式仪表盘和图表」变得非常简单。Power BI 有几个不同的版本，都可以用来可视化你的数据：

* Power BI Desktop：Windows 桌面应用
* Power BI Service：以 SaaS 形式在 Azure 中提供
* Power BI Mobile：支持 Windows、iOS 和 Android 设备

![powerbi-1.png](https://clickhouse.com/uploads/powerbi_1_1a9ef7d4f3.png)

## 准备开始？

在使用 ClickHouse Power BI 连接器之前，你需要确认已经安装了 ClickHouse ODBC driver。最新版本可以从[官方 GitHub 仓库](https://github.com/ClickHouse/clickhouse-odbc)获取，运行 `.msi` 安装包即可。关于如何验证安装是否成功，参见我们的 [Power BI 文档](https://clickhouse.com/docs/en/integrations/powerbi)。

装好 ODBC driver 之后，你就可以使用 `Get Data` 菜单项，搜索 `ClickHouse`，连接器会自动安装到你的 Desktop 应用中。

![powerbi-2.png](https://clickhouse.com/uploads/powerbi_2_ee198c1b1d.png)

> **Note**：系统会提示你输入连接信息，这些信息可以在 ClickHouse Cloud UI 的左侧找到。你需要复制以下几项：
>
> * Host
> * Port
> * Database name
> * Database username
> * Password

![powerbi-3.png](https://clickhouse.com/uploads/powerbi_3_837ce57201.png)

我们推荐使用 DirectQuery。这样查询会真正下推到 ClickHouse 执行，而不是走导入模式——后者会把整个数据集加载到你的应用里。

如果要使用 Microsoft 的 Power BI Service，你需要先在 Power BI Desktop 中创建报表，然后发布该报表。

> 💡 **译注**：DirectQuery 与「导入模式」的差别不只是速度。导入模式会把数据复制进 Power BI 的 VertiPaq 引擎，好处是报表翻页快、支持复杂 DAX 计算，代价是数据有了第二份副本、刷新有延迟，而且大表很容易撞上容量上限；DirectQuery 每次交互都回源查询，数据始终是最新的、没有副本，但单次查询的延迟和资源消耗直接压在 ClickHouse 上，所以作者才会反复强调 ClickHouse 侧的查询性能。选哪个取决于你更在意「数据新鲜度 + 存储成本」还是「报表端计算能力」——对动辄几十亿行的明细表，通常只能选 DirectQuery。

## 联系我们！

我们很期待看到你用 Power BI 做出什么仪表盘和可视化。如果有任何问题，或者想提出后续的功能需求，欢迎[在 GitHub 上开 issue](https://github.com/ClickHouse/power-bi-clickhouse/issues/new/choose)。

---

## 总结

- **官方连接器已经可用**，ClickHouse Cloud 和自建实例走同一套路径；前提是先装 ClickHouse ODBC driver（`.msi` 安装包），再在 Power BI 的 `Get Data` 里搜 `ClickHouse`。
- **连接信息只有五项**：Host、Port、Database name、Database username、Password，都能在 ClickHouse Cloud UI 左侧面板拿到。
- **优先选 DirectQuery**。导入模式会把全量数据搬到 Power BI 侧，数据有副本、刷新有延迟、大表容易撞容量上限；DirectQuery 回源查询，代价是把压力交给 ClickHouse。
- **Power BI Service 不能直接建报表**：必须先在 Desktop 里做好再发布；Mobile 端只是消费已发布的报表。
- 连接器本身是开源的，有 bug 或功能诉求直接去 `ClickHouse/power-bi-clickhouse` 仓库开 issue，而不是等发版。
