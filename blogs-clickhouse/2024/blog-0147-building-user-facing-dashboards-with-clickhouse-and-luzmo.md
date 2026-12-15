# 用 ClickHouse 与 Luzmo 构建面向用户的仪表盘

> 原文标题：Building A User-Facing Dashboard With ClickHouse and Luzmo
> 原文链接：https://clickhouse.com/blog/building-user-facing-dashboards-with-clickhouse-and-luzmo
> 发布日期：2024-07-11
> 原文作者：Luzmo

---

## 核心要点

- 用 ClickHouse 做分析数据库 + [Luzmo](https://www.luzmo.com/product/embedded-analytics) 做嵌入式网可视化，可在几分钟内搭出可嵌进 SaaS 应用的英国房价看板，全程无需写可视化代码。
- 关键前提是**列式存储**：行式数据库要扫整行才能取一两个字段，ClickHouse 只读用到的列，数据量从百万级降到只剩所需列，看板加载才会快。
- 数据准备在 ClickHouse 里做完最好，Luzmo 也提供兜底编辑能力：把数值列改成货币格式、用派生列把 `0/1` 布尔值映射成 "New"/"Old" 以便当筛选器用。
- 嵌入靠三步：建 collection 收拢看板与数据集 → 服务端调 API 生成 **embed token**（带上 `parameter_overrides` 限定可见数据）→ 前端只贴 5–10 行 `<luzmo-dashboard>` 标签。
- 多租户隔离用参数过滤器实现：同一个数据集，伦敦的物业经理只拿到 `County: ['GREATER LONDON']` 的令牌，曼彻斯特的只拿到 `['GREATER MANCHESTER']`。
- API key/token **只能在服务端使用**，授权令牌一律服务端生成——把它放到客户端等于把整个租户边界交出去。

## 导读

现代 SaaS 应用几乎都期望有图表和看板，但自己从零做可视化既费时又费人，而且跑在业务关系型数据库上的看板往往慢得让用户放弃。这篇文章给出另一条路：ClickHouse 负责列式分析与快速的查询，Luzmo 负责嵌入式可视化与权限令牌，两者拼起来就是一个能直接嵌进产品的用户侧看板。文中按「连接数据 → 搭看板 → 嵌入应用」三步走完，最后用一个英国房价数据集做示例，演示两个不同地区的物业经理如何看到各自的数据。适合正在评估「自研 BI 还是买嵌入式分析」的产品与工程团队。

## 简介

现代企业不再靠直觉做决策。在我们用的每一个软件或应用里——哪怕是 FitBit、Strava、银行 App 这样的消费级应用——我们都期待有某种看板或图表来指导日常决策。

然而作为软件开发者，构建这些面向用户的看板可能是个令人沮丧又耗时的过程。原因主要有两个：

1. 从零开发数据可视化与高级分析能力，需要大量时间、专业知识和开发资源。
2. 许多 SaaS 应用依赖关系型数据库，而它作为面向用户分析的数据基础设施并不理想。结果是看板加载极慢，伤害用户体验。
3. 本文将介绍如何同时跨过这两个障碍：用 ClickHouse 作为分析数据库，用 Luzmo 做[嵌入式数据可视化](https://www.luzmo.com/product/embedded-analytics)。在一个快速教程里，我们会演示如何在几分钟内搭出下面这个[面向用户的看板](https://app.luzmo.com/s/clickhouse-demo-uk-home-prices-16cn64omlx7s38hr)，并把它嵌进你自己的应用。

[![](https://clickhouse.com/uploads/1_clickhouse_dashboard_62a3969883.png)](https://app.luzmo.com/s/clickhouse-demo-uk-home-prices-16cn64omlx7s38hr)

## 为什么面向用户的分析需要一个分析型数据模型

多数 SaaS 公司已经在用某个业务数据库来运行和存储平台的交易数据，所以很容易产生这样的想法：「既然所有数据都已经存在一个库里了，为什么还需要另一个数据库？」

不幸的是，用关系模型做分析很快就会出问题。每笔交易存在单独一行里，所以即使你只需要一两列里的一小部分信息，数据库也要扫描整行才能取出来。查询慢，因为它要处理太多数据。更糟的是，你还在给业务系统施加过重负载，可能让整个平台宕机。

像 ClickHouse 这样的列式数据库按列存储数据，意味着执行查询时只需扫描正确的列。这大幅减少了处理的数据量，带来更快的查询性能和更快的报表、看板加载速度。当你面对数百万个数据点时，用户往往会采用[维度数据建模方法](https://www.luzmo.com/blog/dimensional-data-model-for-embedded-analytics)，以充分利用这些能力、应对复杂的报表需求。

> 💡 **译注**：这里「扫整行 vs. 只扫列」的差别不只在 IO 量，还在**压缩率**。同一列的数据类型一致、相邻值相似度高（比如「县名」这一列反复出现 `GREATER LONDON`），列式存储可以用字典编码、游程编码把它压到很小；行式存储把字符串、数字、时间戳混排在一起，压缩器几乎无从下手。所以列式带来的收益是双份的：读得更少，而且读的字节更紧实。反过来，行式数据库擅长的是「按主键取一整条记录」这类点查——这也是为什么业务库不能直接被分析查询替代。

## 我们要构建什么：一个嵌入式分析看板

在本教程中，我们会为一个物业管理应用构建面向客户的看板，展示英国房产的历史价格。房地产投资者和物业经理可以据此以低于市场价买入新房、为在售房源定价，并最大化收入。

要做出一个对用户友好、加载快、能无缝融入现有 Web 应用的看板，我们会用到两项技术：

* **ClickHouse** 是我们的分析数据库，负责存储与查询数据
* **Luzmo** 是我们的嵌入式分析平台，负责构建交互式可视化并直接嵌进 SaaS 应用

数据源用的是[英国政府开放数据集](https://www.gov.uk/guidance/about-the-price-paid-data)，它可以通过 [ClickHouse Playground](https://clickhouse.com/docs/en/getting-started/playground) 访问，也可以[在这里](https://sql.clickhouse.com?query_id=KBGB8WAATJ1TEZSHUTF197)查询。

## 第 1 步：连接你的 ClickHouse 数据集

要开始构建面向用户的看板，首先需要把 ClickHouse 的数据拉进 Luzmo。你只需填入数据库凭据就能[把任意 ClickHouse 数据库连接到 Luzmo](https://academy.luzmo.com/article/ovvkqfo5)。

在 Luzmo 里进入「Connections」，点击「+ New Connection」。在众多数据库选项中选择 ClickHouse，然后填入 Host（数据库名）、Key（用户名）和 Token（密码）。

![2-connect-clickhouse.png](https://cms.clickhouse-dev.com:1337/uploads/2_connect_clickhouse_9a7bff2682.png)

现在你已经把 ClickHouse 数据库成功连到 Luzmo，接下来进入「Datasets」。把 ClickHouse 选为数据源后，你就能看到数据库里所有可用的数据集。批量选中你想用于看板的数据集导入即可。

我们会选 Playground 里的英国政府数据集。

![3-choose-dataset.png](https://cms.clickhouse-dev.com:1337/uploads/3_choose_dataset_4979efae9d.png)

就这样！有了新数据集，现在可以创建第一个看板了。

### 数据准备的补充技巧

虽然我们强烈建议先在 ClickHouse 里把数据建模好，但 Luzmo 也提供了一些数据编辑能力，以备你需要。

在我们的例子里用的是示例数据集，想加几处收尾处理让看板更精致。

**显示正确的货币**

房价导入时是数值，我们希望[把它改成货币](https://academy.luzmo.com/article/x6vqwz29)，这样看板就会自动把所有价格显示为英镑。

![](https://clickhouse.com/uploads/currency_change_f4e3e1fa39.gif)

**用公式处理数据**

我们有一列数据以布尔值 0 或 1 表示房产是新建还是既有住宅。为了能在看板里把它当筛选器用，我们想把它改成层级结构。

在 Luzmo 里，你可以创建一个派生列轻松实现：

![](https://clickhouse.com/uploads/derived_columns_114a6d6e3b.gif)

然后就可以把 0 和 1 改成更有意义的取值，比如「New」和「Old」。

## 第 2 步：构建看板

现在有趣的部分开始了：把原始数据变成交互式、易懂的可视化！

这一步完全不需要写代码，所以如果你愿意，可以交给最了解客户报表需求的客户成功经理或支持人员来做。

### 添加图表

在 Luzmo 里点击「+ New Dashboard」，你就进入了拖拽式看板界面。如果你已经知道要可视化哪些指标，直接把任意图表拖到看板画布上，再把要用的数据列拖到图表上。

如果你面对的是列数很多的大数据集，可能想先多探索一下数据集，弄清哪些指标最值得可视化。在「suggestions」区域，你会看到基于你的数据集推荐的若干图表可选。

我们关心价格随时间的变化趋势，所以把这个加到看板里。

![](https://clickhouse.com/uploads/ai_generation_64fb055ba4.gif)

### 添加交互

如果你的平台有成千上万用户，每个人关注的数据点都不一样。为了让他们能在看板里自由摆弄数据、找到自己需要的洞察，我们再加一些交互。

筛选器是最直接的做法。在我们的示例看板里加了：

* **一个滑块**：按特定时间段筛选房价
* **图表之间的联动**：比如只想看独栋住宅的价格数据，就在环形图上筛选「detached」，整个看板的数据都会随之变化

除了筛选，还有很多方式让用户与数据交互。比如下图里，你可以用下钻（drill-down）深入查看某个具体地点的价格。下钻到「City of London」，你就能看到该区域内最贵的区、镇甚至街道。

![](https://clickhouse.com/uploads/drilldown_6ac228f105.gif)

如果想提供很多信息，很容易忍不住不断加图表、加数据。但当看板有 30 多张图、需要无限滚动时，用户会被淹没。为避免这一点，在图表上方放一个「选择器」是个好主意。

在下例中，你可以在房产的平均价、中位价、最高价之间轻松切换，而不必做三张独立的图。而且得益于我们在 ClickHouse 里优化的数据模型，这些信息能被极快地取出并算好。

![](https://clickhouse.com/uploads/switching_charts_bb042a7fe2.gif)

你的[示例看板](https://app.luzmo.com/s/clickhouse-demo-uk-home-prices-16cn64omlx7s38hr)现在就准备好嵌入了。如果你是用自己的数据集跟着做，天地广阔！探索各种可视化类型，或者干脆让 [AI Chart Generator](https://www.luzmo.com/product/luzmo-ai) 替你做。

## 第 3 步：把看板嵌入你的 SaaS 应用

最后一步，也许是最重要的一步，是把看板嵌到用户期待的地方：直接放进你的 Web 或 SaaS 应用里。如果能通过加入有价值的洞察提升产品使用率，何必把客户推到另一个 BI 工具、让他们离开你的应用？

在嵌入看板之前，你需要先决定几件事：

* **位置**：你想在应用的哪个位置展示看板？
* **访问控制**：哪些客户可以看到哪些数据？
* **定制**：你是否需要用不同语言显示看板？在不同设备上？用不同的品牌配色？

一旦对这几项做了决定，实现起来就相当直接。

在我们的场景里，会走过把看板嵌进 Web 应用「分析」标签页的步骤，并为英国的每个郡设置不同的访问权限。例如伦敦的物业经理只能访问伦敦的数据，看不到曼彻斯特的。

### 1. 设置访问权限

要定义对看板的访问，我们首先需要创建一个 Luzmo collection，把项目里用到的所有看板和数据集收进去。你可以在左侧导航的「My collection」下新增 collection，并把数据集和看板直接拖进概览页。

![](https://clickhouse.com/uploads/collection_2e0f40b772.gif)

我们会加入一个看板和一个数据集，你当然可以按需加更多。现在已定义了项目里会用到的看板与数据集，接下来要为应用里所有能访问这些看板的人设置正确的访问权限。

在我们的例子里只用了一个数据集，但希望用户只能访问其中特定的数据子集，也就是与他们在英国所属郡相关的所有数据。为此，我们首先需要[在数据集上创建参数过滤器](https://academy.luzmo.com/article/e921u7ua)，以便在渲染看板时把参数传进去。

在 collection 里选中你的数据集，点击「Embed filters」。在 Filters 下先选「County」，再勾选你希望包含数据的郡。创建一个名为「County」的参数，方便后面嵌入看板时在代码里使用。

![](https://clickhouse.com/uploads/embed_filters_8e836e776e.gif)

> 附注：要设置特定访问权限，并不需要把所有数据都放在一个数据集里。如果你为每个客户使用不同的数据集，或者用多租户 API，这里说明了如何[设置多租户](https://www.luzmo.com/blog/multi-tenancy-luzmo)，但流程会略有不同。

### 2. 创建嵌入令牌

嵌入令牌（embed token）是在 SaaS 应用里渲染看板的安全方式。它确保用户只看到你希望他们看到的数据，也就是上一步定义的范围。

要[生成嵌入令牌](https://developer.luzmo.com/guide/dashboard-embedding--embed-into-application)，你需要创建 API key 和 token，让你的应用安全访问 Luzmo。可以在 `Profile Settings > API Tokens` 里做这件事。复制你的 API key 和 token 并保存好，因为之后无法再查看。出于安全原因，授权令牌一律在服务端生成，**绝不要在客户端使用你的 API key 和 token**！

现在你的服务端代码可以发起 API 请求来获取授权令牌。你需要在请求里填入 API key 与 token、用户信息，以及要授予该用户访问权限的资源。

```javascript
const Luzmo = require('@luzmo/nodejs-sdk');
var client = new Luzmo({
    api_key: '< Your API key >',
    api_token: '< Your API token >'
  });

let promise = client.create('authorization', {
  type: 'embed',
  access: {
  collections: [
   {
   id: '<collection ID>',
   inheritRights: 'use'
            }
      ]
  },
  username: '< unique identifier for your user >',
  suborganization: '< company name >',
  name: '< user name >',
  email : '< user email >',
  parameter_overrides: {
    County: ['< counties visible to this user >']
  }
});

promise.then((result) => {
  // result.id contains the embed authorization key,
  // result.token contains the embed authorization token.
});
```

下面看看这在不同的用户身上是什么样。假设一位来自伦敦的物业经理 Irvine Seller 正在访问看板。用下面的参数覆盖，他只能访问伦敦的数据。

```javascript
  username: 'irvineseller',
  suborganization: 'Big Ben Properties Co.',
  name: 'Irvine Seller',
  email : 'irvine.seller@bigbenproperties.com',
  parameter_overrides: {
    County: ['GREATER LONDON']
  }
```

曼彻斯特的购房者同理，授权令牌会把他的访问限制在曼彻斯特的房产：

```javascript
  username: 'davidbrickham',
  suborganization: 'Soccer Estates Co.',
  name: 'David Brickham',
  email : 'david.brickham@soccerestates.com',
  parameter_overrides: {
    County: ['GREATER MANCHESTER']
  }
```

发出请求后，你会得到一个包含 ID 和 token 的 JSON 对象，嵌入这一步会用到它。

```javascript
{
  "type": "embed",
  "id": "<the embed authorization key>",
  "token": "<the embed authorization token>",
  "user_id": "<a uuid used on Luzmo's end to identify the embed user>"
  // ...
}
```

### 3. 嵌入看板

现在我们已经用安全的方式取回并展示看板数据，可以把它嵌进应用了。

一旦确定了看板在应用里的位置，剩下的确实就是复制粘贴 5–10 行代码。

```javascript
<luzmo-dashboard
  dashboardId="<ID of dashboard you want to embed>"
  authKey="<embed key (id property) returned by step 1>"
  authToken="<embed token (token property) returned by step 1>"
  appServer="https://app.luzmo.com/"
>
</luzmo-dashboard>

<script defer src="https://cdn.luzmo.com/js/luzmo-embed/5.1.5/luzmo-embed.min.js" charset="utf-8"></script>
```

要找到你专属的代码片段，进入想嵌入的看板并点击「Embed」。选择你应用使用的前端框架，复制代码片段。看板 ID 已经填好了，你只需要补上上一步生成的 authKey 和 authToken。

![](https://clickhouse.com/uploads/11_embed_code_dashboard_1de5501310.png)

就这样！你的应用里现在多了一个交互式、面向用户的看板，只展示你的用户被允许看到的数据。

想看看效果，可以试用下面的嵌入看板，在两个用户之间切换：

* Irvine Seller，伦敦的物业经理
* David Brickham，曼彻斯特的房产所有者

[![](https://clickhouse.com/uploads/1_clickhouse_dashboard_62a3969883.png)](https://app.luzmo.com/s/clickhouse-demo-uk-home-prices-16cn64omlx7s38hr)

这个例子里我们保持得相对简单，但你可以加上更多属性，让看板体验更定制化：

* 看板用哪种语言显示
* 用户的时区
* 看板以什么屏幕模式加载（桌面、移动、固定宽度）
* 看板加载器的样式
* 根据用户或环境连接不同的数据库

查看[开发者文档](https://developer.luzmo.com/guide/embedding--component-api-reference)了解更多可定制项！

{{< figure src="/images/posts/clickhouse/blog-0147-building-user-facing-dashboards-with-clickhouse-and-luzmo/01-flow.svg" caption="嵌入鉴权的关键在服务端：后端用 API key/token 换取带 parameter_overrides 的 embed token，浏览器只拿 id + token 渲染组件，永远看不到主凭据，也就无法自行扩大数据可见范围。" >}}

## 资源

如果你想开始把面向用户的看板嵌进自己的 SaaS 或 Web 应用，下面这些资源会派上用场。

工具：

* [Luzmo 免费试用（10 天）](https://app.luzmo.com/signup)
* [ClickHouse 免费试用（30 天）](https://auth.clickhouse.cloud/u/signup/identifier?state=hKFo2SBiX0RSUHdkbmxhWV9UMUNGT3JlVmRmRTFkUXdXUF9GWKFur3VuaXZlcnNhbC1sb2dpbqN0aWTZIE9MWEJXZFF5a3A1eFdMd0FwZ2RDZEdjbFJvVko2N2Jzo2NpZNkgSVBwSDRSTkQwcU5YSFZheWVwZmZnc0dwYlhRbUZpa3I)

文档：

* 连接数据
    * [ClickHouse Playground 文档](https://clickhouse.com/docs/en/getting-started/playground)
    * [把 ClickHouse 数据集连到 Luzmo](https://academy.luzmo.com/article/ovvkqfo5)
* 创建看板
    * [Luzmo 入门课程](https://academy.luzmo.com/course/a0bf5530-edfb-441e-901b-e1fcb95dfac7)
    * [如何设置下钻](https://academy.luzmo.com/article/o0foeour)
    * [在图表上切换度量和维度](https://academy.luzmo.com/article/af9i21a0)
* 嵌入看板
    * [看板嵌入指南](https://developer.luzmo.com/guide/dashboard-embedding--embed-into-application)
    * [如何处理多租户数据](https://developer.luzmo.com/guide/dashboard-embedding--handling-multi-tenant-data)
    * [嵌入 API 组件](https://developer.luzmo.com/guide/embedding--component-api-reference)

---

## 总结

- **先解决存储引擎，再谈可视化。** 面向用户的分析慢，根因通常是分析查询跑在行式业务库上；换成列式之后，读的列变少、压缩率变高，加载速度才谈得上改善。
- **数据建模优先在 ClickHouse 里做。** Luzmo 的派生列、货币格式是兜底手段，把清洗和维度建模放在数据库层，才不会被每个上层工具重复实现一遍。
- **嵌入的安全边界在令牌，不在组件。** 令牌由服务端用主凭据签发，并固化了 `parameter_overrides`；前端拿到的只是一个受限期、可撤销的凭证。
- **多租户可以只用一份数据集实现。** 通过参数过滤器 + 每次签发的覆盖值，同一套看板就能按租户切片，比给每个客户建一份数据省事得多。
- **图表不是越多越好。** 30 张图加无限滚动会把用户淹没；用选择器在下钻/切换度量之间复用同一张图，才是既省开发又省认知的做法。
