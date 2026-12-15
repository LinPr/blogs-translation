# Automatic Query Endpoints：把 SQL 查询变成 API

> 原文标题：Automatic Query Endpoints: Creating APIs from SQL Queries
> 原文链接：https://clickhouse.com/blog/automatic-query-endpoints
> 发布日期：2024-05-09
> 原文作者：Zach Naimon

---

## 核心要点

- ClickHouse Cloud 上线 **Automatic Query Endpoints**：在 Console 里把任意一条保存过的 SQL 查询点几下变成 API 端点，无需写后端代码。
- 端点复用 Cloud 的 API key / secret 鉴权体系，且**每条端点只对应一条查询**，因此权限天然收敛到那条查询的范围内。
- 它针对两个实际痛点：语言客户端/驱动的配置成本（连接池、keep-alive、压缩、流式、参数化），以及被人诟病已久的基础认证（basic auth）。
- 实现上是把五个已有能力串起来：保存的查询、查询参数化、基于证书的无密码数据库认证、服务端执行、Cloud API key。
- 演示用的是 `youtube` 数据集，约 **45 亿**条记录，查询里用 `{year: UInt16}` 声明参数，SQL console 会自动识别并生成输入框。
- 当前仍是 Beta：后续计划支持**用户自有 JWT**，让端点能直接从网页前端调用；以及流式 API，突破内存限制。

## 导读

这是 ClickHouse Cloud 的一个功能发布，但它讲清了一类反复出现的工程摩擦：一个分析型 SQL 查询要变成前端能消费的接口，中间往往要写一层服务、配一遍驱动、再决定凭据怎么发。这篇文章解释了为什么 ClickHouse 选择「以查询为单位」暴露 API——不是以表、也不是以数据库为单位——以及这个选择如何顺带解决了鉴权范围过大的问题。读完你能判断这套机制适合什么场景，也能明白它为什么还卡在 Beta、以及 Beta 的边界具体在哪。

---

构建交互式数据应用，需要的不仅是一个快的数据库、结构良好的数据和优化过的查询。你的前端与微服务还需要一种简单的方式去消费这些查询返回的数据，最好是通过结构良好的 API。

今天我们很高兴宣布新的 Automatic Query Endpoints 功能，它让这件事成为可能。只需在 ClickHouse Cloud Console 里点几下，你就能从任意一条保存过的 SQL 查询直接创建一个 API 端点。

原文此处嵌入了一段 YouTube 演示视频：[Automatic Query Endpoints 演示](https://www.youtube.com/watch?v=uIh7V3Wnsb4)。

## 为什么要做这个功能

在 ClickHouse，我们相信一个真正「托管」的数据库即服务产品，不该只是把基础设施的复杂度抽象掉，它还应该为每天和数据打交道的开发者与分析师提供一流的体验。为此，我们最近重做了 ClickHouse Cloud Console 的体验，大幅缩短了 ClickHouse Cloud 服务与控制平面 UI 之间的距离。新的 UI 应该能让大量分析型用户的临时数据导入、查询与可视化变得相对简单、不再痛苦。

然而，尽管我们的 SQL console UI 已经成为许多分析师日常工作流的一部分，它仍缺少几个关键功能，无法为开发者提供真正出色的体验——开发者通常更关心以程序化的方式摄入与消费数据。对开发者而言，Cloud Console UI 主要是一处「数据事实来源」（数据是否已在表中存在、存了多少数据、查询是否被正确优化等），以及一个集中创建、修改和监控摄入/消费服务的地方。

![overview.png](https://clickhouse.com/uploads/overview_62d00cd613.png)

为了支撑这个面向开发者的用例，我们去年推出了 ClickPipes——ClickHouse Cloud 原生的摄入平台。ClickPipes 最初只支持 Kafka 流摄入，但此后我们陆续支持了 Redpanda、WarpStream、Azure Event Hub、S3/GCS、Kinesis（最近一项）以及许多其他数据源。换句话说，围绕数据**摄入**的开发者工具建设已经推进得不错，那么剩下缺的一块，就是围绕程序化**消费**数据的顺手体验。

在我们看来，基于查询的 API 端点代表了一套简单而灵活的、用于程序化数据消费（未来也可能用于摄入）的框架，因为它解决了两个关键挑战：

### 挑战一：跟语言客户端/驱动较劲

ClickHouse 为大多数主流编程语言维护了客户端，且多数都相对容易配置。但那些对开发者可能立刻有用的更深层功能（连接池、keep-alive 配置、压缩、流式、参数化等）往往需要花些时间才能摸清。

另一种做法是用例如 JavaScript 里的 `fetch()` API 直接打 ClickHouse 的 HTTP 接口，但它会带来与语言客户端同一组初始挑战——复杂度只是从客户端配置转移到了 HTTP header 配置。

基于查询的 API 端点方案可以把这堆复杂度大部分抽象掉。

### 挑战二：认证与访问控制

尽管 ClickHouse 的 Native 接口和 HTTP 接口都支持多种认证方式，实践中基础认证（basic auth）却仍然被广泛使用——这有点令人担忧。以我们的经验，许多组织选择 basic auth 是因为在配置大多数语言客户端/裸 HTTP 请求时，它是阻力最小的路径。数据库层面的 RBAC 可以缓解 basic auth 的部分风险，但要定义正确的用户/角色授权往往并不容易，对 ClickHouse 新手尤其如此。

我们的查询端点方案绕开了这个挑战：它复用现有的 Cloud API key/secret 认证模式。由于每个 API 端点实际上代表**一条查询**，访问权限被精确收敛到那一条查询上。

## 它是怎么工作的

首先，我们需要一个 Cloud API key。API key 可以在组织级设置的 `API keys` 页面创建和管理：

![00_api-keys.png](https://cms.clickhouse-dev.com:1337/uploads/00_api_keys_c545e11bfb.png)

有了 key，就可以进入 SQL console 新建一条查询。这个演示里我们用 `youtube` 数据集，它包含约 45 亿条记录。作为示例查询，我们返回指定年份里「平均每个视频播放量最高」的前 10 位上传者：

```sql
with sum(view_count) as view_sum,
    round(view_sum / num_uploads, 2) as per_upload
select
    uploader,
    count() as num_uploads,
    formatReadableQuantity(view_sum) as total_views,
    formatReadableQuantity(per_upload) as views_per_video
from
    youtube
where
    toYear(upload_date) = {year: UInt16}
group by uploader
order by per_upload desc
limit 10
```

注意这条查询里有一个参数（year）。SQL console 的查询编辑器会自动识别 ClickHouse 的查询参数表达式，并为每个参数提供一个输入框。我们先快速跑一遍这条查询，确认它能用：

![02_sql-console.png](https://cms.clickhouse-dev.com:1337/uploads/02_sql_console_7d45049f54.png)

下一步，我们把这条查询保存下来：

![01_save-query-as.png](https://cms.clickhouse-dev.com:1337/uploads/01_save_query_as_88e398ab56.png)

查询保存之后，点击 `Share` 按钮并选择 `API Endpoint`，就能为它创建一个 API 端点。系统会提示你指定哪些 API key 可以访问该端点：

![03_share_query.png](https://cms.clickhouse-dev.com:1337/uploads/03_share_query_f13e8e3e2f.png)

选好 API key 之后就可以用了。界面给出的示例 `curl` 命令演示了如何向该端点构造请求：

![04_api_endpoint.png](https://cms.clickhouse-dev.com:1337/uploads/04_api_endpoint_b6a4230117.png)

现在我们可以试着 curl 这个端点：

![endpoints-curltest.png](https://cms.clickhouse-dev.com:1337/uploads/endpoints_curltest_11cc268ccb.png)

验证端点可用之后，我们回到 SQL console。`share` 按钮右侧应该立刻出现一个新按钮，点击它会打开一个包含该查询监控数据的浮出面板：

![06_insights.png](https://cms.clickhouse-dev.com:1337/uploads/06_insights_30915a022a.png)

### 我们是怎么实现的

为了尽快发布这个功能的初版，我们搭建在 Cloud Console 已有的能力之上：

* Saved Queries（保存的查询）
* Query parameterization（查询参数化）
* 基于证书的无密码数据库认证（Passwordless DB Authentication using certificates）
* 服务端执行查询（Server-side query execution）
* 以现有的 Cloud API key 作为端点的认证方式

换句话说，构建查询 API 端点所需的基础组件，已经在生产环境里被验证了数月到数年。实现工作主要是把这些组件以新的方式串起来，并扩展 SQL console 的保存查询 UI，让用户能简单顺滑地配置和监控自己的端点。

{{< figure src="/images/posts/clickhouse/blog-0104-automatic-query-endpoints/01-flow.svg" caption="一次端点调用的链路：调用方只持 API key 与参数，端点绑定一条已保存的查询并在服务端代入参数，真正连库的那一跳由平台用证书完成——SQL 明文与数据库凭据都不下发到客户端。" >}}

> 💡 **译注**：「服务端执行 + 无密码证书认证」是这套设计能成立的关键。客户端拿到的凭据只能调用**这一个端点**，它既不是数据库用户，也拿不到 SQL 明文；真正连库的那一段由平台侧用证书完成。因此即便一份浏览器端凭据泄漏，攻击面也只是「能重复调用这一条查询」，而不是「能对整库跑任何 SQL」。这也是它敢把「以查询为单位授权」当成安全边界的底气。

### 接下来要做什么

虽然 OpenAPI key 已经可用，但它仍处于 Beta——主要因为当前功能还没有为「直接从网页内的用户界面调用端点」提供最优解。为改善这一体验，我们计划引入基于 JWT（你自己的 JWT）的认证/授权。这将使这些 API 端点成为任何开发者构建分析应用后端的积木。

到那时，前端开发者构建下一个分析应用只需要两项关键技能：能在 ClickHouse 里写出一条查询（需要时可以让我们的 copilot/Gen AI 帮忙），以及熟练使用自己偏好的 Web 框架。

我们还计划增加对**流式 API** 的支持，让你能通过 API 端点拉取全部数据而不受内存限制。

## 总结

- **授权粒度是核心设计**：一条端点 = 一条查询，权限被收敛到查询级，绕开了「basic auth + 复杂 RBAC 授权」这个常见风险点。
- **它不是新的执行引擎**：底层仍是保存的查询 + 参数化 + 服务端执行 + 证书认证 + Cloud API key，属于把既有能力重新组合，所以初版能快速发布。
- **参数是自动识别的**：SQL 里的 `{year: UInt16}` 这类声明既被 SQL console 用作输入框来源，也构成端点的入参契约——参数名与类型都在 SQL 里，不在额外配置里。
- **Beta 的边界很具体**：key 能安全地留在服务端时可用；要从浏览器直接调，就得等 JWT 支持上线，否则等于把长期凭据发给前端。
- **适用场景**：把固定口径的分析查询（看板、报表、内部工具）开放给前端或合作方；不建议用来做任意 SQL 的通用网关——那正好丢掉了这套方案唯一的优势。
