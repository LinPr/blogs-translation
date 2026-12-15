# 更多可见性，更少猜测：ClickHouse Cloud 的全新监控能力

> 原文标题：More Visibility, Less Guesswork: ClickHouse Cloud's New Monitoring Capabilities
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-new-monitoring-capabilities
> 发布日期：2026-03-25
> 原文作者：Mihir Gokhale

---

## 核心要点

- ClickHouse Cloud 控制台新增 **Overview 页面**，把部署最重要的信号收拢成一个统一视图，用于一眼做健康检查。
- 新增 **Infrastructure 页面**，CPU 与内存利用率指标增加更多聚合方式，并把[自动扩缩容](https://clickhouse.com/docs/manage/scaling)的行为以弹窗形式展示，解释集群「为什么扩、怎么扩」。
- 新增邮件告警，覆盖三类高频问题：**Too many parts**、**Failed mutations**、**Query concurrency**。
- 所有通知都可通过组织级通知设置直接推送到 **Slack**。
- 这些能力正在 ClickHouse Cloud 上滚动发布，登录控制台即可查看新仪表盘并配置通知偏好。

## 导读

平台管理员的日常痛点不是缺数据，而是信号散落在多处、且问题往往在变成故障之后才被发现。这篇产品更新讲的是 ClickHouse Cloud 如何把「看得见」往前挪一步：用 Overview 页做统一健康视图、用 Infrastructure 页解释扩缩容决策、用邮件与 Slack 告警把三类常见隐患提前抛出来。读者能了解到每个新页面的职责边界，以及三条告警各自对应哪种实际故障模式。

---

ClickHouse 给了用户相当大的控制权来优化数据库性能。平台管理员正处在这一体验的中心：他们调扩缩容控制、配置服务器设置，并最终为部署的健康负责。在 ClickHouse Cloud 上，我们正在发布一组改进，目的是让 ClickHouse server 的运行状况更加透明，从而在告警变成问题之前主动浮现出来。

## 更多仪表盘

ClickHouse Cloud 控制台本就内置了若干监控仪表盘。我们又加了几个。

### 新的 Overview 页面

新的 Overview 页面把你部署最重要的信号汇入一个统一视图。它专为让管理员一眼完成 ClickHouse 环境的健康检查而设计，现在你可以少花时间找信息，多花时间处理信息。

### Infrastructure 页面：更深的扩缩容可见性

新的 Infrastructure 页面让管理员更清楚地看到服务随时间如何扩缩容。CPU 与内存利用率指标现在有了更多聚合方式，能展示 ClickHouse 集群的利用率水平。

新增的弹窗展示了 ClickHouse 的[自动扩缩容](https://clickhouse.com/docs/manage/scaling)行为，帮助用户更好地理解集群为什么扩、怎么扩，也能围绕自定义扩缩容配置（例如垂直扩缩容上限与空闲行为）做出更好的决策。

![](https://clickhouse.com/uploads/clicklens_mar2026_image1_621e99285e.png)

## 用新通知跑在问题前面

用户接入 ClickHouse 时，有一批常见问题会反复出现。当某个服务面临性能下降或故障风险时，管理员会自动收到邮件通知，包括以下原因：

* **Too many parts**：merge 压力和查询变慢的一个常见成因
* **Failed mutations**：若未被察觉，可能悄悄让数据变更停滞
* **Query concurrency**：帮助你在高查询并发影响到终端用户之前发现饱和

> 💡 **译注**：为什么偏偏是这三类告警？因为它们都是典型的「静默劣化」——不会立刻报错，而是先让指标慢慢变坏。`Too many parts` 源自 `MergeTree` 的 part 合并跟不上写入速度，part 数量堆高后每次查询要扫描的文件数暴涨，表现为查询逐渐变慢而非失败；`Failed mutations` 更隐蔽，`ALTER ... UPDATE/DELETE` 的 mutation 一旦卡住，后续 mutation 会排队，数据就停在旧状态；`Query concurrency` 撞到上限时新查询直接排队等待。三者的共同点是：等你从用户投诉里发现时，已经持续了一段时间。所以这类告警的价值在「提前量」，而不在「事后取证」。

### Slack 通知

你可以通过组织的通知设置，把上述通知以及更多通知配置为直接发送到 Slack。

这些改进让管理员对 ClickHouse 的行为有更好的可见性，从而少花时间诊断问题，多花时间优化性能。

这些功能正在 ClickHouse Cloud 上陆续开放。登录你的控制台，探索新的仪表盘并配置你的通知偏好。

---

## 今天就上手

想看看 ClickHouse 在你的数据上表现如何？几分钟即可开始使用 ClickHouse Cloud，并获得 300 美元免费额度。

[注册](https://console.clickhouse.cloud/signUp?loc=blog-cta-271-get-started-today-sign-up&utm_blogctaid=271)

## 总结

- **Overview 页解决「信号分散」**：把部署的关键指标收拢进单一视图，目标是压缩定位信息的路径，而不是增加新的指标。
- **Infrastructure 页解决「扩容不可解释」**：除了更细的 CPU/内存聚合，还把自动扩缩容的触发过程以弹窗展示出来，让垂直扩缩容上限、空闲行为这类自定义配置有了决策依据。
- **告警选的是静默劣化类问题**：`Too many parts`、`Failed mutations`、`Query concurrency` 都不会立刻报错，因此值得提前通知。
- **通知有两条通道**：邮件默认可用，Slack 需在组织级通知设置里配置。
- **注意这是滚动发布**：控制台里暂时看不到某个页面，通常只是尚未推到你的区域或组织。
