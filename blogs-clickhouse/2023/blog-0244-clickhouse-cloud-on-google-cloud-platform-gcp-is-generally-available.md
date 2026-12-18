# ClickHouse Cloud 在 Google Cloud Platform（GCP）上正式可用

> 原文标题：ClickHouse Cloud on Google Cloud Platform (GCP) is Generally Available
> 原文链接：https://clickhouse.com/blog/clickhouse-cloud-on-google-cloud-platform-gcp-is-generally-available
> 发布日期：2023-06-20

---

## 核心要点

- ClickHouse Cloud 在 GCP 上从 Public Beta 转为 **Generally Available（GA）**，覆盖美国（爱荷华）、欧洲（荷兰）、亚洲（新加坡）三个区域。
- GA 相比 5 月初的 Beta 新增四项能力：**Marketplace 订阅**、**Private Service Connect**、**灾备（每日备份，免费保留两天）**、**SLA**。
- 每日备份对所有服务免费开放，但免费保留期只有 **2 天**——超出这个窗口的恢复需要额外安排。
- 规格分三档：Development（1 TB / 16 GiB）、Production（存储不限 / 24 GiB+）、以及尚在路上的 **Dedicated**（面向需要性能与隔离保证的重负载）。
- 试用政策不变：**30 天**试用期 + **300 美元**使用额度。
- 合规进度仍是待办项：SOC 2 Type II 与 ISO 27001 正在推进，尚未拿到。

## 导读

从 Beta 到 GA 只隔了一个多月，变化集中在「能不能上生产」这条线上：Marketplace 解决采购与账单归口，Private Service Connect 解决网络暴露面，备份与 SLA 解决责任边界。这篇公告本身很短，价值在于把 GA 的门槛逐条列清。读完之后，你应该能判断在 GCP 上运行 ClickHouse Cloud 时哪些保障已经具备、哪些还需要等，以及 Dedicated 档位该不该现在就去谈。

---

我们非常高兴地[宣布 ClickHouse Cloud 现已在 Google Cloud Platform（GCP）上正式可用](https://clickhouse.com/blog/clickhouse-cloud-expands-choice-with-launch-on-google-cloud-platform)，覆盖三个地理区域——美国（爱荷华）、欧洲（荷兰）与亚洲（新加坡）。

这次发布是我们云上旅程的一个重要里程碑，因为我们通过扩展为用户提供了更多部署 ClickHouse 服务的灵活性与选择。5 月初，我们宣布了 GCP 上 ClickHouse Cloud 的[公开 Beta](https://clickhouse.com/blog/clickhouse-cloud-on-gcp-available-in-public-beta)。那个里程碑包含了与 Google Cloud Storage 的集成、端到端加密、基于 IP Access List 的端点安全控制等能力。

在 GA 版本中，我们新增了以下能力：

* **Marketplace 订阅**：[通过 Marketplace](https://console.cloud.google.com/marketplace/product/clickhouse-public/clickhouse-cloud?utm_medium=partner&utm_source=clickhouse&utm_campaign=gcp-ga) 订阅服务，把你的账单集中归口。
* **Private Service Connect**：借助 Google Cloud 的私有网络，为传输中的数据提供更强的保护。
* **灾备（Disaster Recovery）**：所有服务都自带每日备份，免费保留两天。
* **服务等级协议（SLA）**：面向签署了承诺消费合同的用户提供。

![gcp-ga.gif](https://clickhouse.com/uploads/gcp_ga_f9345f7312.gif)

我们还在推进多项改进，包括 SOC 2 Type II 与 ISO 27001 认证。

## 听听客户怎么说

**Nansen.ai**

「我们对 GCP 上的 ClickHouse Cloud 服务非常满意！ClickHouse 的速度与灵活性超出了我们的预期。尤其令我们印象深刻的是 ClickHouse 团队，他们始终如一地满足了我们的期待。我们非常期待借助 ClickHouse 与 GCP 的这次新合作，加速 Nansen 的业务价值创造。」

## 开始使用

要开始使用，请[在此注册](https://clickhouse.cloud/signUp?loc=gcp-ga&utm_medium=blog&utm_source=clickhouse)。ClickHouse Cloud 为用户提供 30 天试用，含 300 美元使用额度。

### 我们提供多档规格，让你按部署需求自由选择：

* Development：最适合小型工作负载
    * 存储：最高 1 TB
    * 内存：总内存 16 GiB
* Production：为生产环境、以及需要更多存储与内存的工作负载而设计
    * 存储：不限
    * 内存：总内存 24 GiB 起
* Dedicated：即将推出！如有需要请[联系我们](https://clickhouse.com/pricing/contact?loc=gcp-ga)讨论这一档是否适合你。该档位面向需要性能与隔离保证的重负载。

试用期满后，你可以添加信用卡，按月度按量付费方案继续使用，也可以[联系我们](https://clickhouse.com/company/contact?loc=gcp-ga)洽谈批量折扣。

想了解更多，请[联系我们](https://clickhouse.com/company/contact?loc=gcp-ga)，或访问[定价页面](https://clickhouse.com/pricing?loc=gcp-ga)查看细节。

> 💡 **译注**：「每日备份免费保留两天」这条容易被读成「有备份就安全了」。实际上两天只是免费窗口，超过之后备份会被清理，真正的恢复点目标（RPO）取决于你自己额外做的策略。对生产库来说，GA 意味着责任边界清楚了，但不等于灾备方案齐活了——把备份导出到自己的 GCS 桶仍然需要自己动手。

## 总结

- **状态**：GCP 上的 ClickHouse Cloud 从 Public Beta 转 GA，三个区域（爱荷华、荷兰、新加坡）同时开放。
- **GA 新增四件事**：Marketplace 订阅（账单归口）、Private Service Connect（私有网络接入）、每日备份（免费保留 2 天）、承诺消费客户可签 SLA。
- **规格三档**：Development 1 TB / 16 GiB、Production 存储不限 / 24 GiB+、Dedicated 待发布（面向性能与隔离要求）。
- **待办清单**：SOC 2 Type II 与 ISO 27001 仍在推进中，若合规审查卡这两项，需要和官方确认时间表。
- **商务**：30 天试用 + 300 美元额度，之后按量付费或谈批量折扣。
