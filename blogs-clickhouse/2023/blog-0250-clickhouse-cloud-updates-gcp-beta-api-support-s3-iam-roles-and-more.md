# ClickHouse Cloud 更新：GCP 公测、API 支持、S3 IAM 角色等

> 原文标题：ClickHouse Cloud Updates: GCP Beta, API Support, S3 IAM roles, and more
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-updates-gcp-beta-api-support-s3-iam-roles-and-more
> 发布日期：2023-06-01
> 原文作者：ClickHouse

---

## 核心要点

- ClickHouse Cloud 上线 **GCP 公测**，用户可在首选云厂商上跑分析负载；GA 时还会带来 Private Service Connect 与 GCP Marketplace 支持。
- 新增 **Cloud API**，可用代码管理服务，从而接入既有 CI/CD 流水线；Terraform provider 随后推出。
- **用 IAM 角色访问私有 S3 桶**已可用，但目前不是自助能力，需开工单由支持团队开启。
- SQL Console 支持物化视图与新的 Heatmap 图表类型；Grafana 数据源支持 trace 可视化；集成文档页已列出 **75+ 个集成**。
- 扩缩容策略加厚：可加任意副本数、可申请超出控制台自助上限的每副本内存、CPU 触发的自动扩缩容、按服务配置空闲间隔。
- 性能侧：备份速度提升数个数量级、S3 预取降低冷读延迟、**lightweight deletes 已达生产可用**；单租户 Dedicated Services 即将推出。

## 导读

这是 ClickHouse 2023 年 5 月的月度通讯，主题不是某个技术原理，而是「ClickHouse Cloud 这个月补了什么」。文章按能力清单逐条过：多云覆盖（GCP 公测）、可编程管理（Cloud API）、安全接入（S3 IAM 角色）、界面与可观测性（SQL Console、Metrics 面板、Grafana trace）、集成生态（75+）、以及扩缩容与可靠性。对正在评估 ClickHouse Cloud 的团队，这份清单可以直接当「当前能力边界」来读——哪一项已经自助可用、哪一项还得找支持团队，文中都写明了。文末是活动日程与阅读列表。

---

又到了 5 月底，这意味着 ClickHouse 团队的又一份通讯。这个月我们选择重点介绍最近加入 ClickHouse Cloud 的一些令人兴奋的功能。邮件末尾还有一些即将举行的活动和一份阅读列表。

简而言之，过去几个月我们一直在忙着改进 ClickHouse Cloud 服务。要体验这些改进，请登录你的[云账号](https://clickhouse.cloud/signIn?loc=blog-may-nl)。如果你还没有使用 ClickHouse Cloud，可以[从这里开始免费试用](https://clickhouse.cloud/signUp?loc=blog-may-nl)。

关于各项关键改进的说明，请继续阅读。另外别忘了，我们下周将举办一场[发布说明会](https://clickhouse.com/company/events/v23-5-release-webinar)，介绍 ClickHouse 23.5 的全部新功能。

## ClickHouse Cloud 更新

### GCP 已进入公测

ClickHouse Cloud 现已在 GCP 上提供公测，让你可以自由选择首选的云服务商来运行分析负载。关于本次发布包含哪些内容，可以在[这里](https://clickhouse.com/blog/clickhouse-cloud-on-gcp-available-in-public-beta)阅读更多。我们正在推进 GA，届时还会带来 Private Service Connect 与 GCP Marketplace 支持等能力。

![01-add-gcp-service.gif](https://clickhouse.com/uploads/01_add_gcp_service_7651ee4f24.gif)

### ClickHouse Cloud 的 API 支持

我们最近发布了 ClickHouse Cloud 的 [API 支持](https://clickhouse.com/blog/using-the-new-clickhouse-cloud-api-to-automate-deployments)，让你可以用程序化方式管理服务。借助新的 Cloud API，你可以把服务管理无缝集成进现有的 CI/CD 流水线。配置步骤请参阅[文档页](https://clickhouse.com/docs/en/cloud/manage/openapi)。Terraform provider 也将很快推出！

![02-api.png](https://clickhouse.com/uploads/02_api_459ea22b43.png)

### 使用 IAM 角色访问 S3

你现在可以利用 IAM 角色安全地访问私有的 Amazon Simple Storage Service（S3）桶。该功能目前尚未自助开放，可以通过[支持](https://clickhouse.cloud/signIn?loc=blog-may-nl)工单启用。更多信息请参阅[这里的文档](https://clickhouse.com/docs/en/cloud/manage/security/secure-s3)。

### SQL Console 改进

SQL console 新增了对物化视图的支持，以及新的 Heatmap 图表类型，此外还有许多其他改进。

![03-waterfall.png](https://clickhouse.com/uploads/03_waterfall_3dcadc14fe.png)

### 高级 Metrics 面板

如果你需要更清楚地了解服务健康状况，可以看看高级面板（目前处于 beta），它能查看 CPU 使用率、每秒执行的查询数、当前正在运行的查询、磁盘读取以及其他基础设施指标。可从 Cloud 控制台的 Metrics 面板进入。

![04-dashboard.png](https://clickhouse.com/uploads/04_dashboard_3088f6c7b4.png)

### ClickHouse Grafana 数据源支持 Tracing

ClickHouse Grafana 数据源现已支持 trace 的可视化。如何用 ClickHouse 与 Grafana 搭建 trace 监控，请阅读[这篇博客](https://clickhouse.com/blog/storing-traces-and-spans-open-telemetry-in-clickhouse)。

![05-tracing.jpg](https://clickhouse.com/uploads/05_tracing_2071c2bb9a.jpg)

### 更多集成

新的[集成文档页](https://clickhouse.com/docs/en/integrations)现在列出了 ClickHouse 的 75 个以上集成。

* [dbt 集成](https://clickhouse.com/docs/en/integrations/dbt)有大幅改进。详情请阅读这篇[博客](https://clickhouse.com/blog/clickhouse-dbt-project-introduction-and-webinar)。
* [Metabase 集成](https://clickhouse.com/docs/en/integrations/metabase)现已正式可用。详情请阅读这篇[博客](https://clickhouse.com/blog/metabase-clickhouse-plugin-ga-release)。
* [Kafka Connect](https://clickhouse.com/docs/en/integrations/kafka) sink 已通过测试，确认可与 Amazon MSK 配合工作。

### 高级扩缩容

我们在服务扩缩容策略与扩缩容控制方面做了显著改进，以支持更广泛的负载类型。

* **水平扩缩容**。需要更高并行度的负载现在可以配置任意数量的额外副本（请联系[支持](https://clickhouse.cloud/support)进行设置）。
* **更高的纵向规格。** 你可以为每个副本申请超出控制台自助上限的内存（请联系[支持](https://clickhouse.cloud/support)进行设置）。
* **基于 CPU 的自动扩缩容。** CPU 密集型负载现在可以受益于自动扩缩容策略的额外触发条件（请联系[支持](https://clickhouse.cloud/support)进行设置）。
* **空闲间隔控制**。除了其他空闲配置选项外，你现在还可以按服务配置空闲间隔。

> 💡 **译注**：把「水平副本数」「单副本内存上限」「CPU 触发自动扩缩容」这三项放在「请联系支持」之后，说明它们属于**平台侧的配额放开**而非用户自助配置——控制台里的自助上限是按通用负载设定的，防止一次误配把集群拉爆。所以评估容量时，别把「控制台能选到的最大值」当成 ClickHouse Cloud 的上限，真正的上限是支持团队按你的负载单独谈的。

### 性能与可靠性

过去几个月我们做了大量性能优化与可靠性改进。一些例子包括：

* 备份现在的运行速度快了数个数量级
* 冷读延迟通过 S3 预取等高级技术得到了优化
* ClickHouse 的[「lightweight deletes」](https://clickhouse.com/docs/en/guides/developer/lightweght-delete#:~:text=The%20idea%20behind%20Lightweight%20Delete,only%20later%20by%20subsequent%20merges.)现已达到生产可用

### 专用服务（即将推出）

我们正在为那些需要更高隔离性、安全性与性能一致性的最关键应用引入单租户专用服务。如果你感兴趣，请查看[定价页](https://clickhouse.com/pricing)上的详情，并[联系我们](https://clickhouse.com/company/contact)以提前获得访问权限！

![06-pricing.png](https://clickhouse.com/uploads/06_pricing_d64641ce5f.png)
关于全部改进的详细清单，请参阅你的[变更日志](https://clickhouse.com/docs/en/whats-new/changelog/cloud)。

要体验这些改进，请[登录你的云账号](https://clickhouse.cloud/signIn)。如果你还没有使用 ClickHouse Cloud，可以[开始免费试用](https://clickhouse.cloud/signUp?loc=blog-may-nl)

## 即将举行的活动

**ClickHouse v23.5 发布网络研讨会** \
6 月 8 日 @ 太平洋夏令时上午 9 点 / 中欧夏令时下午 6 点 \
在[这里](https://clickhouse.com/company/events/v23-5-release-webinar?loc=blog-may-nl)报名。

**班加罗尔 ClickHouse Meetup** \
6 月 7 日星期三 @ 印度标准时间下午 6:30 \
在[这里](https://www.meetup.com/clickhouse-bangalore-user-group/events/293740066)报名。

**旧金山 ClickHouse Meetup** \
6 月 7 日星期三 @ 太平洋夏令时晚上 7 点 \
在[这里](https://www.meetup.com/clickhouse-silicon-valley-meetup-group/events/293426725)报名。

**ClickHouse 基础课** \
6 月 14 日与 15 日 @ 美国东部夏令时上午 8 点 / 中欧夏令时下午 2 点 \
在[这里](https://clickhouse.com/company/events/clickhouse-workshop?loc=blog-may-nl)报名。

**ClickHouse Cloud 上手** \
6 月 22 日 @ 太平洋夏令时上午 6 点 / 美国东部夏令时上午 9 点 / 中欧夏令时下午 3 点 \
在[这里](https://clickhouse.com/company/events/clickhouse-workshop?loc=blog-may-nl)报名。


## 阅读列表

一些你可能错过的、我们最喜欢的读物：

1. **Vector Search with ClickHouse** - [第 1 部分](https://clickhouse.com/blog/vector-search-clickhouse-p1)与[第 2 部分](https://clickhouse.com/blog/vector-search-clickhouse-p2) - 过去一年里，大语言模型（LLM）以及 ChatGPT 这类产品激发了全世界的想象力，并推动了一波建立在其之上的新功能浪潮。向量与向量检索的概念，是推荐、问答、图像/视频搜索等众多能力的核心。
2. [ClickHouse: A Blazingly Fast DBMS with Full SQL Join Support - Under the Hood - Part 3](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3) - 本文将继续探索 ClickHouse 的 join 算法，并介绍上图表格中两种基于外部排序的算法：Full sorting merge join 与 Partial merge join。这两种算法都不受内存限制，其 join 策略要求先把参与 join 的数据按 join key 排序，然后才能识别 join 匹配。
3. [ClickHouse: A Blazingly Fast DBMS with Full SQL Join Support - Under the Hood - Part 3](https://clickhouse.com/blog/clickhouse-fully-supports-joins-part3) - 本文将继续探索 ClickHouse 的 join 算法，并介绍上图表格中两种基于外部排序的算法：Full sorting merge join 与 Partial merge join。这两种算法都不受内存限制，其 join 策略要求先把参与 join 的数据按 join key 排序，然后才能识别 join 匹配。
4. [OONI Powers its Measurement of Internet Censorship with ClickHouse](https://clickhouse.com/blog/ooni-analyzes-internet-censorship-data-with-clickhouse) - 网络干扰开放观察站（OONI）是一个非营利的自由软件项目，致力于以去中心化的方式记录全球互联网审查情况。OONI 为用户提供自由软件工具，用来测试网络连接质量、检测审查行为、度量网络干扰。这些测试可以揭示被封锁或受限的网站、应用或服务，并帮助识别技术性审查手段。OONI 使用 ClickHouse 作为其数据存储与分析引擎，以处理海量数据。
5. [Adding Real Time Analytics to a Supabase Application With ClickHouse](https://clickhouse.com/blog/adding-real-time-analytics-to-a-supabase-application) - 在 ClickHouse，我们经常被问到 ClickHouse 与 Postgres 相比如何、该用在什么负载上。借着我们的朋友 Supabase 为其 Postgres 产品引入外部数据包装器（FDW）的机会，我们上周初用一场网络研讨会重新讨论了这一话题。除了解释 Postgres 这类 OLTP 数据库与 ClickHouse 这类 OLAP 数据库的差别，我们还探讨了在应用里什么时候该用哪一个。而要传达这些想法，还有什么比用一个同时用上两种能力的 demo 更好的方式呢？
6. [Optimizing usage-based pricing for infrastructure SaaS](https://medium.com/@tbragin/optimizing-usage-based-pricing-for-infrastructure-saas-83b6cec92d49) - 你正在打造一个 SaaS 产品，且正处于确定定价的阶段？或者你对我们在 ClickHouse Cloud 上构建自家定价模型的方法感兴趣？ClickHouse 产品副总裁 Tanya Bragin 在这篇文章里分享了她的经验与技巧。

感谢阅读！

ClickHouse 团队

---

## 总结

- **这份通讯是能力清单，不是技术论文**：GCP 公测、Cloud API、S3 IAM 角色、SQL Console、Metrics 面板、Grafana trace、75+ 集成、扩缩容与可靠性，一条一条列清了「现在能做什么」。
- **区分自助能力与工单能力**：S3 IAM 角色、额外副本数、超出上限的内存、CPU 自动扩缩容目前都要找支持团队开，只有空闲间隔这类是控制台自助配置的。
- **GCP 公测尚未 GA**：Private Service Connect 与 GCP Marketplace 支持要等 GA 才有；如果网络隔离方案是硬性要求，别按公测现状做架构决策。
- **lightweight deletes 在本文时间点已被标为生产可用**，与同期另一篇文章里「仍是实验特性、仅建议用于容易重建的数据集」的表述不同——横向读时要留意版本与时间差。
- 阅读列表第 2、3 条在原文中就是重复的同一篇文章，这里如实保留，未做增删。
