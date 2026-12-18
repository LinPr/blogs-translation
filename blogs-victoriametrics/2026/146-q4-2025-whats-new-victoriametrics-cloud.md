# VictoriaMetrics Cloud 2025 年 Q4 有哪些新东西？新档位、更多部署选择、IaC 与告警规则

> 原文标题：What's New in VictoriaMetrics Cloud Q4 2025? New tiers, more deployment options, IaC and alerting rules.
> 原文链接：https://victoriametrics.com/blog/q4-2025-whats-new-victoriametrics-cloud/
> 发布日期：2026-01-13

---


## 核心要点

- 继续说集成，本季度最后一个重要新增是 9 个新的告警规则集成
- 2025 是相当充实的一年！
- 在迈入 2026 之际，我们想分享一下 VictoriaMetrics Cloud 在过去一个季度里带来的所有好功能
- 不久前我们刚开通了新加坡新区域， 现在我们很高兴地宣布，我们已经在 AWS us-east-1（北弗吉尼亚）区域开始营业
- 自去年 12 月起，用户可以通过 VictoriaMetrics Cloud provider 部署和管理实例， provider 已上架 Terraform registry

## 导读

2025 是相当充实的一年！在迈入 2026 之际，我们想分享一下 [VictoriaMetrics Cloud](https://console.victoriametrics.cloud/) 在过去一个季度里带来的所有好功能。（全文分 7 个小节展开。）

---

2025 是相当充实的一年！在迈入 2026 之际，我们想分享一下
[VictoriaMetrics Cloud](https://console.victoriametrics.cloud/) 在过去一个季度里带来的所有好功能。

提醒一下，这次的**季度在线更新（Quarterly Live Update）**也有视频版本：

Let's get to it!

## 全新的 VictoriaMetrics Single 档位

2025 年最后一个季度最大的变化之一，是在 VictoriaMetrics Cloud 中为 VictoriaMetrics Single 类型实例
引入了**新的 Capacity Tiers（容量档位）**。概括来说，在做完一轮基准测试之后，
我们调整了档位，使其在算力、配额/限额以及价格上对用户呈现线性递进。
我们相信这项工作带来了更大的灵活性，同时让用户在扩展可观测性需求时，
价格模型的过渡更加平滑。

除了增加算力与调整价格，实例创建界面也被简化了，基准测试结果也已经[公布](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/tiers-and-types/)。

对于 Cluster 类型部署（提供更高 SLA 与多租户能力），主要变化是：
感兴趣的用户现在可以提交 PoC 申请，由我们团队按他们的需求定制实例。

关于新档位的完整公告请看[这里](https://victoriametrics.com/blog/new-tiers-in-victoriametrics-cloud-2025/)。

## 新增美国区域：us-east-1（北弗吉尼亚）

越来越多用户依赖我们的平台，VictoriaMetrics Cloud 也因此持续扩张。
不久前我们刚开通了[新加坡新区域](https://victoriametrics.com/blog/cloud-new-region-ap-southeast-1/)，
现在我们很高兴地宣布，我们**已经在 AWS us-east-1（北弗吉尼亚）区域开始营业**。

这个区域很特别，因为它是全球使用最广泛的区域之一，我们当然不想错过这场聚会（以及随之而来的所有乐趣）！
我们相信这对已经在该区域的用户是个好消息——他们可以享受 AWS PrivateLink，
并让可观测性数据获得更低的延迟。

无论你已经是 VictoriaMetrics Cloud 用户，还是只是在考虑它，都欢迎试一试。
顺便提醒一下，只要[注册](https://console.victoriametrics.cloud/signUp) 就能获得一个月的免费试用（无需添加支付方式）。

和往常一样，如果你希望我们在其他区域落地，请[联系我们](https://victoriametrics.com/contact-us/)。

## 通知分组

我们改进通知系统已经有一段时间了。因此我们非常兴奋地推出改进后的系统：
它帮助你的团队及时了解关键事件、产品更新与账号活动，
同时允许在不同分组内自定义通知。这样，不同用户可以自行决定“如何”以及“收到什么”通知。
通知被划分为以下几个关注分组：

- **System alerts**：关于平台健康与基础设施的关键更新
- **Billing**：与账单、用量限额和支付问题相关的通知
- **Product News**：新功能、改进与版本发布
- **Activity**：与用户操作和部署相关的事件

你可以用这些分类来定义哪些更新与通知与你相关，并在 Organization 或 User 级别
设置把系统告警发送到哪些邮箱和/或 Slack 频道。

## Terraform 集成：更多自动化管理 VictoriaMetrics Cloud 实例的方式

我们自己也热爱自动化，因此一直希望帮助（并鼓励）VictoriaMetrics Cloud 用户做同样的事。
历史上最主要的自动化途径是 API（见我们的[文档](https://docs.victoriametrics.com/victoriametrics-cloud/api/)），
看到大家都在用让我们很高兴。如果你还没试过，可以在[这里](https://console.victoriametrics.cloud/api-docs)
以 Swagger 方式浏览你能做的所有事情。

不久前我们还公开了 **VictoriaMetrics Cloud API 的 Go 客户端库**，
它提供了与产品“对话”的惯用方式。集成方法见
[GitHub 仓库](https://github.com/VictoriaMetrics/victoriametrics-cloud-api-go)。

那还剩下什么？没错，就是加入 Terraform 生态！

### Registry

自去年 12 月起，用户可以通过 VictoriaMetrics Cloud provider 部署和管理实例，
provider 已上架 Terraform [registry](https://registry.terraform.io/providers/VictoriaMetrics/victoriametricscloud/latest)。
实现已开源，代码在[这个仓库](https://github.com/VictoriaMetrics/terraform-provider-victoriametricscloud)，
该 provider 是对前面提到的 VictoriaMetrics Cloud API 的封装，暴露了所有资源与数据源
（deployments、access tokens、rules、regions……），
让你可以把 VictoriaMetrics Cloud 作为**基础设施即代码（Infrastructure as Code）**的一部分来管理。

保存好 API key 之后，把 VictoriaMetrics Cloud provider 加入配置只需要这么多：

```
terraform {
  required_providers {
    victoriametricscloud = {
      source  = "VictoriaMetrics/victoriametricscloud"
      version = "0.0.1"
    }
  }
}

provider "victoriametricscloud" {
  api_key = var.api_key
}
```

### Terraform 集成

但这还没完。和往常一样，我们希望能引导用户轻松地把 VictoriaMetrics Cloud 与 Terraform provider 集成起来。
可以看产品内的[集成页面](https://console.victoriametrics.cloud/integrations/terraform?integrationType=other)，
或者[文档](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/terraform/)里同样的内嵌体验。

## 集成：新的告警规则

继续说集成，本季度最后一个重要新增是 **9 个新的告警规则集成**。
与此前同类集成一样，我们把更多流行的 [Awesome Prometheus Alerts](https://samber.github.io/awesome-prometheus-alerts/)
引入了[集成](https://console.victoriametrics.cloud/integrations?integrationType=rules)板块，
让那些希望在技术栈出问题时收到通知的用户更省事。

这一次，用户可以直接获得以下组件的开箱即用告警规则：

- **CI/CD：** ArgoCD、FluxCD
- **可观测性 Agent：** OpenTelemetry collector
- **网络/Mesh：** CoreDNS、Istio、Consul
- **数据库/存储：** etcd、PostgreSQL、ClickHouse

可以看到，从告警列表里挑选，能让那些容易变棘手的情况变得更容易预先规划。
当然，我们建议只添加那些对你重要且确实可执行的告警。这样能避免不必要的告警疲劳，
让你专注于真正重要的事情，同时确信重要事件一定会通知到你。

> 💡 **译注**：Awesome Prometheus Alerts 是一个社区维护的告警规则合集，按中间件/数据库/基础设施分类给出可直接套用的 PromQL 表达式。由于 VictoriaMetrics 兼容 PromQL，这些规则通常可以不做修改直接导入，但 `for`、`keep_firing_for` 等语义细节仍需按 MetricsQL 文档核对。

下图示意 VictoriaMetrics Cloud 一个部署的配置与告警链路：

```
┌──────────────────────┐       ┌──────────────────────┐       ┌──────────────────────┐
│ Terraform provider   │       │ VictoriaMetrics      │       │ 告警通知             │
│  · deployments       │──API─▶│  Cloud 部署          │       │  · Email             │
│  · access tokens     │       │  Single / Cluster    │       │  · Slack             │
│  · rules / regions   │       │                      │       │  · Webhook           │
└──────────────────────┘       └──────────┬───────────┘       └──────────▲───────────┘
                                          │                              │
                                          │  vmalert + 告警规则          │
                                          └──────────────────────────────┘
```

## 其他改进

我们不想再占用你宝贵的时间，但内容还没完。除了刚才提到的这些功能与新增，
我们还一直在提升平台的**韧性**、升级整个平台、修订灾难恢复流程，
并为部分组件增加了可扩展性。

现在每个部署的 Overview 与 Monitoring 页面都提供了一个新指标：
**Data read rate**。它展示单位时间内扫描的数据量，
代表该部署正在进行的读取工作量。虽然它主要受查询路径影响，
但也会计入 VictoriaMetrics 周期性的 merge 与去重。这花了不少功夫与讨论，
但我们相信用户终于有办法理解自己的读取负载如何影响系统性能。
这些信息能帮助判断何时在档位之间升降配。

其他小改进包括：**Access Tokens** 的限额增强、在 API 中包含最后一次使用时间，以及若干 bug 修复。
**超链接**中现在可以使用 Organization Id；新用户订阅后会发现**更高配额已自动启用**。
最后同样重要的一点是，我们改进了 Stripe 卡过期**通知**的用户体验。

你发现那个~~复活节~~圣诞彩蛋了吗？:) 欢迎在评论区告诉我们！

## 接下来

我们非常激动地宣布 VictoriaLogs 已经就绪，因为我们已经完成了备份与档位定义的工作。
这意味着**在接下来的几周里**，你就可以期待 VictoriaLogs 成为 VictoriaMetrics Cloud 产品的一部分。
没有早期用户的反馈与帮助，这一切都不可能实现，
所以我们想公开**感谢**你们所有人的耐心与有意义的思考。谢谢大家！

2026 会是很棒的一年。回头见！

如果你还没做，别忘了[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp) 就有免费试用！

---

## 总结

**关键结论**

- 继续说集成，本季度最后一个重要新增是 9 个新的告警规则集成
- 2025 是相当充实的一年！
- 在迈入 2026 之际，我们想分享一下 VictoriaMetrics Cloud 在过去一个季度里带来的所有好功能

**行文脉络**

- 全新的 VictoriaMetrics Single 档位
- 新增美国区域：us-east-1（北弗吉尼亚）
- 通知分组
- Terraform 集成：更多自动化管理 VictoriaMetrics Cloud 实例的方式
- 集成：新的告警规则
- 其他改进
- 接下来

*（本段由正文结构与核心要点自动整理。）*
