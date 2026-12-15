# 宣布官方 ClickHouse Connector for Tableau

> 原文标题：Announcing the official ClickHouse Connector for Tableau
> 原文链接：https://clickhouse.com/blog/announcing-clickhouse-connector-tableau
> 发布日期：2025-02-26
> 原文作者：Luke Gannon

---

## 核心要点

- 官方 [ClickHouse Tableau Connector](https://exchange.tableau.com/en-gb/products/1064) 已上架 Tableau Exchange，可直连 Tableau Desktop 与 Tableau Server。
- 在 Tableau 官方的 Data Source Verification Tool（TDVT）中拿到 **98% 兼容性得分**（838 个测试通过 820 个），远高于合作伙伴要求的 90%，是所有 ClickHouse 连接器里最高的。
- 剩下 2% 的失败集中在 ClickHouse 底层数据库目前尚不支持的特定 Time / Date 格式。
- 最低版本要求：**Tableau Desktop 2020.4+**、**ClickHouse JDBC Driver 0.8.1+**（写作时为 `jdbc-v2-0.8.1.jar`）、**ClickHouse Cloud 24.10+**。
- 连接器本身不做协议实现，底层完全依赖 JDBC Driver——必须把 jar 放进 `~/Library/Tableau/Drivers`（macOS）或 `C:\Program Files\Tableau\Drivers`（Windows）。
- **Tableau Cloud 还不支持原生连接器**，目前要走 ClickHouse Cloud 的 MySQL 接口（3306 端口）；全文用 `uk_price_paid` 走了一遍从连库到仪表盘联动筛选的完整流程，约 10 分钟。

## 导读

ClickHouse 终于有了官方 Tableau 连接器，这意味着 BI 团队不必再折腾社区驱动或 ODBC 中间层。这篇博文先给出可信度证据——TDVT 98% 的兼容性得分和逐项测试数——再手把手演示怎么装、怎么连、怎么在 10 分钟内做出一个带联动筛选的价格地图仪表盘。中间那段「为什么中位数画在地图上不好看、要用 log₂ 缩放」的排查过程，其实是全文最有价值的 BI 实践。最后还交代了 Tableau Cloud 用户的绕行方案：走 MySQL 接口。

---

你是不是一直想用 [Tableau](https://www.tableau.com/en-gb) 把存在 ClickHouse 里的数据可视化出来？从今天起可以了——官方 [ClickHouse Tableau Connector](https://exchange.tableau.com/en-gb/products/1064) 正式发布！

企业要处理海量数据，这使得发现趋势、做出有依据的决策变得困难。这个新连接器补上了这道缺口，让你能把 ClickHouse 数据库里的数据变成清晰、可行动的洞察——无论你分析的是销售数字、用户行为还是其它关键指标，ClickHouse Connector for Tableau 都能让你在 Tableau 仪表盘里轻松完成可视化。

如果你想立刻上手，现在就可以从 [Tableau Exchange](https://exchange.tableau.com/en-gb/products/1064) 下载官方连接器。

## ClickHouse + Tableau = 极速仪表盘

我们的连接器在设计与测试上，都是为了让「使用存储在 ClickHouse 中的任何数据」获得同类最佳的体验——无论你打算用在 Tableau Desktop 还是 [Tableau Server](https://www.tableau.com/en-gb/products/server)（想了解 Tableau Cloud，见[「Tableau Cloud 怎么办」](#what-about-tableau-cloud)一节）。

这篇博文会讲清楚两件事：如何用 Tableau Desktop 查询 ClickHouse Cloud 中的数据，以及如何让 Tableau Cloud 使用 ClickHouse 里的数据。

![0_tableau.png](https://clickhouse.com/uploads/0_tableau_8a9390e69e.png)
_我们在 Tableau Desktop 里的示例工作表_

{{< figure src="/images/posts/clickhouse/blog-0086-announcing-clickhouse-connector-tableau/01-flow.svg" caption="四段链路：Tableau Desktop 负责拖拽与渲染，Connector 只是 Tableau Exchange 上的适配层，真正把 SQL 打到 ClickHouse 的是 JDBC Driver——所以漏了 jar，连接就建不起来。" >}}

### 在 Tableau 官方测试中拿到 98% 兼容性得分

ClickHouse Tableau Connector 在 Tableau 的 Data Source Verification Tool（TDVT）中取得了 **98% 的兼容性得分**，远高于其合作伙伴要求的 90%。这是**所有 ClickHouse 连接器中最高的兼容性得分**，也体现了我们对质量与可靠性的承诺。

```
Test Count: 838 tests
	Passed tests: 820
	Failed tests: 18
	Tests run: 838
	Disabled tests: 0
	Skipped tests: 0
```

为了透明起见：剩下那 2% 主要与 ClickHouse 底层数据库当前尚不支持的某些 Time 和 Date 格式有关。

我们会持续投入这个连接器，随着 ClickHouse 数据库解锁更多与 Tableau 兼容的能力。

> 💡 **译注**：为什么 98% 这个数字值得单独拎出来讲？因为 TDVT 不是厂商自测，而是 Tableau 官方的 Data Source Verification Tool——它会对连接器跑 800 多个固定用例，覆盖各种数据类型、日期处理、聚合下推和 NULL 语义。合作伙伴只要 90% 就能上架，98% 意味着绝大部分 BI 语义（尤其是 `NULL` 比较、时间截断这类最容易翻车的地方）在 ClickHouse 上已经和 Tableau 的预期对齐了。剩下 18 个失败用例公开列明原因，比一个漂亮的满分更有说服力：它告诉你边界在哪。

## 怎么用这个 Tableau Connector？

上手的最简路径是用 [ClickHouse Cloud](https://clickhouse.com/docs/cloud/get-started/cloud-quick-start) 配 [Tableau Desktop](https://www.tableau.com/en-gb/support/releases)。下面我会带你完成连接器配置，并基于 [UK 房产价格数据集](https://clickhouse.com/docs/getting-started/example-datasets/uk-price-paid)做一个简单快速的仪表盘——这个数据集很容易获取，方便你跟着一起做。

你可以在 [Tableau Exchange](https://exchange.tableau.com/en-GB/products/1064) 找到连接器，也可以直接在 Tableau Desktop 里找。下文会演示如何在 Tableau Desktop 内部安装它。

![1_tableau.png](https://clickhouse.com/uploads/1_tableau_3e2df020b8.png)
_ClickHouse 连接器可以在 [Tableau Exchange](https://exchange.tableau.com/) 中找到_

### 前置条件

第一件要确认的事，是你的版本不低于以下要求，下载链接在后面：

* [Tableau Desktop](https://www.tableau.com/en-gb/support/releases) **2020.4+**
* [ClickHouse JDBC Driver](https://github.com/ClickHouse/clickhouse-java/releases/latest) **0.8.1+**
* ClickHouse Cloud **24.10+**

你可以[注册试用](https://console.clickhouse.cloud/signUp) ClickHouse Cloud，拿到 300 美元额度立刻上手，服务可选 AWS、GCP 或 Azure。

### 拿到连接信息

创建好服务（或使用已有的服务）之后，你首先需要收集连到 ClickHouse 服务的连接信息。

最快的做法是在 ClickHouse Cloud 里点开 connect 按钮，复制里面的连接信息。把下面这几项记下来，几步之后就要用到：

* Host
* Port
* Username
* Password

![2_tableau.png](https://clickhouse.com/uploads/2_tableau_d15464c911.png)

> **Note**：创建服务时值得顺手把凭据下载下来留存；否则一旦密码丢了，就得用 `connect` 弹窗里的 reset 功能重置。

这篇博文里我们会用 `uk_price_paid` 数据集快速做一个仪表盘。如果你想跟着做，请按文档里的[数据集教程](https://clickhouse.com/docs/en/getting-started/example-datasets/uk-price-paid)操作，它会带你完成建表、加载数据和校验加载结果。

### 准备环境

Tableau Connector 在内部使用我们的 JDBC Driver 来建立并维持 Tableau Desktop、ClickHouse Connector 与 ClickHouse 服务之间的连接。
接下来，你需要从[官方 GitHub 仓库](https://github.com/ClickHouse/clickhouse-java/releases)下载我们的 JDBC driver，找到[最新版本](https://github.com/ClickHouse/clickhouse-java/releases/latest)（写作时 [jdbc-v2-0.8.1.jar](https://github.com/ClickHouse/clickhouse-java/releases/download/v0.8.1/jdbc-v2-0.8.1.jar) 可供下载）。

下载完成、找到文件之后，需要把 JDBC driver 放到正确的位置。这一步取决于你的操作系统，对应路径如下：

* macOS：`~/Library/Tableau/Drivers`
* Windows：`C:\Program Files\Tableau\Drivers`


如果机器上还没有 `Drivers` 目录，你需要按上面的路径先创建出来。

### 在 Tableau Desktop 里添加连接器

现在我们已经：在 ClickHouse Cloud 里建好服务、把房产数据集加载成一张表、[装好 Tableau Desktop](https://www.tableau.com/en-gb/products/desktop/download) 并把 [ClickHouse JDBC Driver](/blog/announcing-clickhouse-connector-tableau#prepare-your-environment) 放到了正确位置——可以开始装连接器了。

在 Connect 页面，点击「To a Server」下面的「More」，搜索「ClickHouse」。

![3_tableau.png](https://clickhouse.com/uploads/3_tableau_be9c612772.png)
_在 Tableau Desktop 里找到 ClickHouse 连接器_

这会安装连接器，并提示你填入前置步骤中收集的连接信息。

![4_tableau.png](https://clickhouse.com/uploads/4_tableau_9e2658e6fd.png)
_ClickHouse 连接信息_

连接成功之后，你可以添加指向不同数据库的多个连接、选择保持实时连接还是抽取数据、查看关联表等等。我建议用实时连接，这样展示的数据是实时更新的。

![5_tableau.png](https://clickhouse.com/uploads/5_tableau_2d5892725d.png)
_Tableau Desktop 的数据源连接管理界面_

## 创建一个仪表盘

现在 Tableau 已经连上 ClickHouse，可以开始做第一个仪表盘了。我们打算做两张可视化图放到仪表盘上。

在这个仪表盘里，我会创建一个筛选器：当我在英国选中某个 district（区）时，地图上会显示该 district 内的各个区域，并按房产类型显示该 district 的中位房价。

### 理解按 district 划分的中位房价

仪表盘上最先要有的，是不同房产类型（公寓 vs 独栋）在价格上的差异。在 Tableau 里做一张图非常简单。

我只需要把右侧数据源里可用的列拖到工作表的 columns 和 rows 区域。

![6_tableau.png](https://clickhouse.com/uploads/6_tableau_009876f338.png)
_UK 价格数据表中可用的列_

默认情况下 Tableau 会对整数求和，但在本例中我们要找的是按房产类型划分的中位房价。要改这个，可以用 Rows 里 Price 胶囊上的下拉菜单，把度量从 Sum 改成 Median。

![7_tableau.png](https://clickhouse.com/uploads/7_tableau_6d9e5fd817.png)
_把 Price 的聚合类型改为 Median_

很好！现在我们得到了一张按房产类型显示中位房价的表格视图。

![8_tableau.png](https://clickhouse.com/uploads/8_tableau_8cdf95e26f.png)
_按房产类型统计的中位房价表_

我会把 `District` 加到筛选器里，这样当这张工作表放进仪表盘后，筛选一张图也会同时筛选另一张。

### 把数据画到地图上

Tableau 很适合做交互式可视化仪表盘，而我们的数据集里有邮编数据——Tableau 很擅长提供把地址数据（postcode1）转成经纬度的工具，并把它们画到地图上。你会注意到，在表数据字段下面有一些 Tableau 自动生成的绿色字段，我们可以把 longitude 和 latitude 拖到新工作表的 columns 和 rows 上。

![9_tableau.png](https://clickhouse.com/uploads/9_tableau_b850b3ae07.png)
_使用 Tableau 自动生成的数据字段做可视化_

因为 Tableau 能识别我们用的是哪类数据，你能看到它立刻把这些经纬度画到了地图上。这挺酷，但暂时没什么用。

![10_tableau.png](https://clickhouse.com/uploads/10_tableau_e89f64ee15.png)
_根据 UK 价格数据生成的经纬度绘制结果_

把 Marks 类型从自动改成 Map，并把它挂到 Postcodes 上，Tableau 现在会生成带颜色的区域，代表英国境内不同的邮编。这非常巧妙！

![11_tableau.png](https://clickhouse.com/uploads/11_tableau_7204fd46bc.png)
_按邮编随机给地图着色_

让每个邮编各自着色并不太有用，所以与其让邮编数据决定每个区域的颜色，不如从左侧导航栏再拖一些数据字段到可视化里，用不同的方式聚合它们。

再加一个邮编数据字段并对其计数，就能告诉我们该邮编下卖出了多少套房产。我们还可以把价格字段拖两次，分别计算该邮编下价格的 min 和 max。这些会在鼠标悬停地图时显示在 tooltip 里。

![12_tableau.png](https://clickhouse.com/uploads/12_tableau_414fb52a2c.png)
_按邮编内成交房产数量加深颜色强度的地图可视化_

设置好颜色后可以看到，在英国南部，伦敦的 Croydon 区（CR0）是一个房产热点，有 69K 条记录——说明这是伦敦换手率很高的区域。

#### 绘制中位价格

我们可以再进一步，计算某个邮编的中位房价。如你所见，用中位价格时，由于房价本身偏态严重，各区域之间在视觉上区分度并不高。

![13_tableau.png](https://clickhouse.com/uploads/13_tableau_04db066c12.png)
_糟糕的可视化：把中位价格画在地图上_

#### 计算字段来救场

为了解决这个问题，我会用一个简单的对数函数，通过对中位价格做缩放来把价格差异「压平」。新建计算字段很简单：在 Data 区域右键，选择「Calculated Data Field」。我们可以用很多内置函数来做这件事，这里我们用 base 2 的 Log 函数把中位价格包起来。

![20_tableau.png](https://clickhouse.com/uploads/20_tableau_95371e1e75.png)
_计算数据字段弹窗_

在这个数据集里，我们把英国邮编存成了两个独立字段。计算字段还能做其它巧妙的事，比如把两列合并起来。这样不直接改数据库就能让数据更易读，或者加上前缀/后缀。

![14_tableau.png](https://clickhouse.com/uploads/14_tableau_153ba7c7f1.png)
_把两个邮编列轻松拼接起来的计算示例_

现在我们有了带 log 缩放价格数据的新计算字段，可以把 Marks 里的地图颜色设为使用这个字段。你会看到右侧出现一个图例，显示颜色与数值的对应刻度。悬停在上面时会有一个下拉菜单，里面有 Edit Colours 选项。

![15_tableau.png](https://clickhouse.com/uploads/15_tableau_11639ad35a.png)
_设置颜色强度刻度的分级数_

稍微调了调样式之后，把分级数从 5 改成 10，区分度明显更好。建议你根据自己的场景和偏好，多试试分级数与配色方案。

![16_tableau.png](https://clickhouse.com/uploads/16_tableau_2e35b8c41a.png)
_更好的可视化：把中位价格画在地图上_

我也会把 `District` 加到筛选器里，这样当这张工作表放进仪表盘后，筛选一张图也会同时筛选另一张。

### 加入仪表盘并联动筛选器

现在，把我们做好的两张工作表拖到新建的仪表盘上。这样会出现两个筛选区块，但我们只需要一个，可以把它关联起来。你有更细粒度的控制可以选择它作用于哪张工作表，但为简单起见，我打算让一个筛选器作用于所有使用该相关数据源的工作表。

![17_tableau.png](https://clickhouse.com/uploads/17_tableau_2838fa29f2.png)
_把筛选器改为作用于仪表盘内所有工作表_

#### 成了！一个简单的价格仪表盘

现在两张工作表都放进了同一个仪表盘，并让筛选器作用于所有使用该数据源的工作表，可以实测一下了：

![18_tableau.gif](https://clickhouse.com/uploads/18_tableau_dca9d9e5c4.gif)
_用 Tableau ClickHouse Connector 做出的仪表盘_

就这样，10 分钟内做出一个简单的 Tableau 仪表盘！希望这能给你一些启发，让你知道如何在 Tableau Desktop 或 Server 里开始可视化 ClickHouse 中的数据。

> 💡 **译注**：为什么中位价格画在地图上会「看不出区别」？因为英国房价的分布高度右偏——少数核心地段的价格比大多数区域高一个数量级，而中位数本身又已经压掉了极值。当数值跨度达到几个数量级时，线性色阶会把 90% 的区域挤进最低几档颜色里，视觉上几乎同色。用 log₂ 缩放的本质，是把「差 2 倍」「差 4 倍」「差 8 倍」映射成等距的色阶步长，让相对差异而非绝对差值主导视觉。这是 BI 里处理长尾分布最常用的手法，但它也会掩盖绝对量级——所以图例必须标清这是 log 后的刻度，否则读者会把「颜色差一档」误读成「价格差一点」。

## Tableau Cloud 怎么办？

在 Tableau Cloud 上工作时，你需要使用 MySQL 接口。这个接口必须在 ClickHouse Cloud 的 Connect your app 页面里启用。启用后，它会暴露 3306 端口并创建一个 MySQL 用户，该用户会继承 Default 用户的密码与权限。如果你想[创建多个 MySQL 用户](https://clickhouse.com/docs/integrations/tableau-online#creating-multiple-mysql-users-in-clickhouse-cloud)，按文档里的步骤操作即可。

![19_tableau.png](https://clickhouse.com/uploads/19_tableau_f9aeb33052.png)
_[在 ClickHouse Cloud 中启用 MySQL 接口](https://clickhouse.com/docs/integrations/tableau-online#clickhouse-cloud-setup)_

我们正在推进原生 Tableau Cloud 连接器的可用性。如果你对此感兴趣，请[联系我们](https://clickhouse.com/company/contact)。在它就绪之前，你可以通过 MySQL 接口在 Tableau Cloud 中访问 ClickHouse。

## 联系我们！

我们很期待看到你用 Tableau 做出什么样的仪表盘和可视化。如果有[问题](https://clickhouse.com/company/contact)，或者想提后续的功能需求，请在 [ClickHouse Tableau Connector GitHub 仓库](https://github.com/ClickHouse/clickhouse-tableau-connector-jdbc)开 issue。

---

## 总结

- **官方连接器已经可用**：Tableau Exchange 上架，Desktop 与 Server 都能用，TDVT 得分 98%（838 个用例通过 820 个），高于合作伙伴门槛 90%。
- **版本门槛要卡准**：Tableau Desktop 2020.4+、ClickHouse JDBC Driver 0.8.1+、ClickHouse Cloud 24.10+，三者任一不达标都可能连不上。
- **最常见的安装失败原因是 jar 放错位置**：Connector 不带协议实现，必须把 `jdbc-v2-0.8.1.jar` 放进系统级的 Tableau `Drivers` 目录，而不是随手丢在下载文件夹。
- **Tableau Cloud 目前只能走 MySQL 接口**：在 Connect your app 里启用后暴露 3306 端口，新建的 MySQL 用户继承 Default 用户的密码与权限——这意味着权限隔离要靠额外创建 MySQL 用户来实现。
- **长尾指标要先做变换再上色**：中位房价直接映射到色阶几乎没有区分度，log₂ 缩放能拉开相对差异，但必须在图例里标注清楚，避免读者误读。
- **剩下 2% 的不兼容是已知的**：主要是 ClickHouse 尚不支持的某些 Time / Date 格式，碰到这类字段时优先在 SQL 侧或计算字段里做转换。
