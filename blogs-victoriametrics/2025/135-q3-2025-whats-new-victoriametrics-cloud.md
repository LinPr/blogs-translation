# VictoriaMetrics Cloud 2025 Q3 有什么新变化？从新增亚洲区域到主动告警

> 原文标题：What's New in VictoriaMetrics Cloud Q3 2025? From new region in Asia to proactive alerts
> 原文链接：https://victoriametrics.com/blog/q3-2025-whats-new-victoriametrics-cloud/
> 发布日期：2025-10-07

---


## 核心要点

- 24 小时内的新序列数（churn rate）
- 自 5 月 1 日起，AWS 客户只能用在软件层面被验证为 「100% built on AWS」 的支出承诺来核销私有定价（Private Pricing）承诺额
- 例如，如果你想把最近几天的原始数据保持在 1 秒分辨率，同时对超过一个月的数据只存储 1 分钟粒度，只需为期望的时间区间和指标添加 downsampling 配置标志即可
- Prometheus 3.0 MetricsQL 支持 —— 包括带引号的 label 名称
- 常规安全更新，包括如此前公告所述的 TLS 1.0 与 1.1 弃用

## 导读

2025 年第三季度对 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 来说是忙碌的一个季度！ 我们在全球范围扩张、打磨用户体验、引入新的企业级调试工具，并交付更聪明的告警，帮助用户充分利用他们的可观测性数据。（全文分 8 个小节展开。）

---

2025 年第三季度对 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 来说是忙碌的一个季度！
我们在全球范围扩张、打磨用户体验、引入新的企业级调试工具，并交付更聪明的告警，帮助用户充分利用他们的可观测性数据。

如果你错过了我们的**季度直播更新（Quarterly Live Update）**，不用担心！可以在这里观看完整录像：

让我们回顾一下本季度 VictoriaMetrics Cloud 的新变化。

## VictoriaMetrics Cloud 扩张到亚洲！

正如最近公布的，VictoriaMetrics Cloud 现在已在 **Asia-Pacific（ap-southeast-1）** 区域可用。
这意味着该区域的用户能获得更快的性能与更低的延迟，同时享有你已熟悉的 VictoriaMetrics Cloud 的可靠性与可扩展性。

阅读完整公告请见[专门的博客文章](https://victoriametrics.com/blog/cloud-new-region-ap-southeast-1/)，或直接启动你的 VictoriaMetrics Cloud 部署：

这对在亚洲拥有基础设施、应用（甚至自己的用户！）的用户很重要。我们刚刚消除了不必要的网络往返与数据传输开销，有助于：

- 指标摄入与查询的响应速度
- 受监管或合规约束（数据必须存储在特定地区）的用户

如果你已经是 VictoriaMetrics Cloud 用户，现在可以通过控制台（区域选择器）在 ap-southeast-1（Singapore）启动新部署。
如果你正在评估 VictoriaMetrics Cloud，可以直接[注册](https://console.victoriametrics.cloud/signUp)，在免费一个月内测试我们的性能。

当然，如果你希望我们扩张到更多区域，请[联系我们](https://victoriametrics.com/contact-us/)告诉我们！你的需求会帮助指导我们的路线图。

下图示意新区域对数据路径的缩短：

```
  迁移前：亚洲用户 ──跨洋 RTT──▶ 远端 region ──▶ 存储/查询
                                  （数据跨境传输、延迟高）

  迁移后：亚洲用户 ──低延迟───▶ ap-southeast-1 (Singapore) ──▶ 存储/查询
                                  （合规数据留在本地，往返更短）
```

## 「Deployed on AWS」：帮你最大化云承诺用量

自 5 月 1 日起，AWS 客户只能用在软件层面被验证为 **「100% built on AWS」** 的支出承诺来核销私有定价（Private Pricing）承诺额。VictoriaMetrics Cloud 现在自豪地带有 **「Deployed on AWS」** 徽章。

这意味着你现在可以把 AWS 支出承诺用在 VictoriaMetrics Cloud 上。我们完全理解在年底合理使用预算的必要性，也很乐意在这件繁琐的工作上提供帮助。

更多内容见 [AWS 官方公告](https://aws.amazon.com/blogs/awsmarketplace/aws-marketplace-announces-upcoming-expansion-to-saas-product-catalog/)。

## 全新导航菜单

我们推出了全新的**左侧导航菜单**，让一切都只差一次点击。现在你可以轻松在 VictoriaMetrics Cloud 的所有功能之间跳转：查看部署用量、修改设置，或管理访问令牌。

我们还增加了**面包屑导航（breadcrumbs）**，让你可以在部署之间快速切换，而不必来回返回。

这是我们**迈向更现代可观测性体验的又一步**，随着我们持续把 *VictoriaStack* 演进到 Cloud 中，尤其是在 **Logs** 即将到来之际。

## 改进的部署日志导航

我们知道日志可能……非常多。
因此我们改进了**部署日志视图**，让它更易阅读与检索。

部署日志现在更**灵敏**、更易访问、**带颜色标记**、**按列结构化**，同时仍可**按日期、服务过滤**，甚至支持**正则**过滤（如果你喜欢这种方式的话！）。

简而言之：在长行中找到需要的内容现在简单多了（你的眼睛也会感谢你）。

## 下采样与保留过滤器的调试工具

我们已把 VictoriaMetrics UI 中两个强大的功能直接引入 VictoriaMetrics Cloud：
用于 Downsampling 与 Retention Filters 的调试工具。

这些工具现在可在 Explore 区域使用，你可以用它们在把配置应用到生产环境之前，轻松理解或验证这些配置会如何影响你的指标。

### 那么什么是下采样（downsampling）？

简而言之，**downsampling** 是**随时间推移把数据分辨率降低到更粗粒度区间**的过程。它有很多好处：

- 节省存储
- 在更长保留期内不丢失可见性的前提下提升查询性能
- 降低部署的整体负载

例如，如果你想**把最近几天的原始数据保持在 1 秒分辨率，同时对超过一个月的数据只存储 1 分钟粒度**，只需为期望的时间区间和指标添加 downsampling 配置标志即可。

> 💡 **译注**：downsampling 与降采样（decimation）不同：VictoriaMetrics 的 downsampling 是**按时间区间**把高分辨率样本聚合成更粗粒度的样本（如 1s → 1m），聚合值通常保留 min/max/avg/sum/count 等，因此越老的原始区间仍可用 rollup 函数查询。它是「保留策略」的一部分，配置错误会导致历史区间只能看到低分辨率的近似值。

### 那 Retention Filters 又是什么？

一般来说，我们用保留（retention）配置来**决定时间序列数据在被删除前保留多久**。
但现实告诉我们，并非所有指标随着时间推移都*同等重要*。
借助 **retention filters**，你可以为每个指标、label 或模式指定不同策略：例如**基础设施指标保留 30 天，业务 KPI 保留 180 天**。这种粒度让你能精细调整存储。

### 那么这个工具是做什么的？

理论上这很棒，但现实中可能让人害怕。这正是该调试工具的价值所在：它提供**交互式的方式，模拟 downsampling 与 retention 规则的工作效果**。通过反复试验，你可以**在不改动线上配置的前提下，检查这些规则与过滤器会如何影响你的指标**。它分三步工作：

1. 输入一组标志（flags）
2. 选择一个或多个要应用该配置的指标
3. 点击「Apply」生成详细预览

结果会展示一份完整清单，说明每个指标受到的影响。

如果这仍然让你觉得有点吃力，别忘了你可以直接点击 **「Try Example」** 按钮，加载示例配置与指标，看系统会如何表现，从而在零风险的情况下学习。

关于 [retention filters](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#retention-filters) 与 [downsampling](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#downsampling) 的更多信息，请看文档。

## 告警与限额：配合更佳

VictoriaMetrics Cloud 会自动管理你的部署，但**保持在所选 tier 之内**对于维持稳定、避免限流（throttling）很重要。

现在，当你接近或超过以下阈值时，你会收到**通知**：

- 摄入速率（Ingestion rate）
- 活跃时间序列数
- 24 小时内的新序列数（churn rate）
- 数据点读取速度
- 每次查询的序列读取数

这些告警带有**可执行的建议**，帮助你判断是该扩容还是优化负载。

请记住，如果你需要帮助或指导，随时可以[联系支持](https://docs.victoriametrics.com/victoriametrics-cloud/support/)。

## 其他改进

除以上改进之外，新版本的 VictoriaMetrics Cloud 还包括：

- **Prometheus 3.0 MetricsQL 支持** —— 包括带引号的 label 名称
- **适配紧凑屏幕分辨率的新样式**
- **VM Single 的 API：**启用了 `log_new_series` 以跟踪新序列、定位 churn 来源
- **常规安全更新**，包括如[此前公告](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/#important-update-tls-versions-support-change)所述的 **TLS 1.0 与 1.1 弃用**

---

## 下一步是什么？

我们不会放慢脚步！以下是即将推出的内容：

- **新的容量 tier**
  敬请期待，我们正在重做 tier 体系。基于真实使用情况、新基准测试与反馈，我们将提供一份新的 VictoriaMetrics Cloud tier 列表，以确保更平滑的可扩展性与更清晰的部署间进阶路径。
- **Logs 即将进入 VictoriaMetrics Cloud！**
  随着我们在 VictoriaMetrics Cloud 中交付 VictoriaLogs 的进程推进，可以宣布与 **OpenTelemetry**、**Vector** 和 **FluentBit** 的初始集成已经完成（**Perses** 正在替补席上热身）。
  新 UI 已经包含按类型划分的选择器与集成，早期 PoC 效果很好。**我想借此机会亲自感谢我们出色的用户与客户社区提供的[反馈](https://forms.gle/aXMTEijVQgiEVPqu5)**（问卷仍开放！）。

一如既往，感谢你花时间与我们相处，感谢你成为 VictoriaMetrics 社区的一员 ❤️。
你的反馈持续塑造着 VictoriaMetrics Cloud 的未来。

准备好试用最新特性了吗？
[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp)，今天就开始吧！

---

## 总结

**关键结论**

- 24 小时内的新序列数（churn rate）
- 自 5 月 1 日起，AWS 客户只能用在软件层面被验证为 「100% built on AWS」 的支出承诺来核销私有定价（Private Pricing）承诺额
- 例如，如果你想把最近几天的原始数据保持在 1 秒分辨率，同时对超过一个月的数据只存储 1 分钟粒度，只需为期望的时间区间和指标添加 downsampling 配置标志即可

**行文脉络**

- VictoriaMetrics Cloud 扩张到亚洲！
- 「Deployed on AWS」：帮你最大化云承诺用量
- 全新导航菜单
- 改进的部署日志导航
- 下采样与保留过滤器的调试工具
- 告警与限额：配合更佳
- 其他改进
- 下一步是什么？

*（本段由正文结构与核心要点自动整理。）*
