# 在 Grafana Cloud 中设置并扩展服务等级目标：Grafana SLO 简介

> 原文标题：Set and scale service level objectives in Grafana Cloud: Introducing Grafana SLO
> 原文链接：https://grafana.com/blog/set-and-scale-service-level-objectives-in-grafana-cloud-introducing-grafana-slo/
> 发布日期：2023-11-16

---


## 核心要点

- 定义目标。为你的服务设定清晰、可量化的目标与错误预算阈值。例如，你可能决定应用的可用性应达到 99.9%，或请求应在 500 毫秒内被响应
- 当我们开始提供 Grafana Cloud Metrics 时，我们设定了一个服务等级协议（SLA）：99.5% 的请求应在数秒内完成
- 于是我们做了一个告警，如果在五分钟滑动窗口内超过 0.5% 的请求慢于几秒，就触发
- Grafana SLO「让你构建、轻松配置、上报并捍卫这些精巧的错误预算 SLO，」Wilkie 在 ObservabilityCON 2023 开幕主题演讲中说
- %3Aquality(90)%2F&w=3840&q=75)

## 导读

当我们开始提供 [Grafana Cloud Metrics](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt) 时，我们设定了一个服务等级协议（SLA）：99.5% 的请求应在数秒内完成。于是我们做了一个告警，如果在五分钟滑动窗口内超过 0.5% 的请求慢于几秒，就触发。听起来挺合理，对吧？（全文分 5 个小节展开。）

---

并不完全是。那个告警每周触发多次，有时甚至每天多次 —— 而且通常是误报。团队回到白板前，重新打磨那条 SLA 告警。结果呢？同一条几乎每天触发的延迟告警，现在每几周才触发一次。很快 Grafana Labs 其他每个团队都在复制粘贴同一批告警规则，并为自己的服务实现。「这对我们衡量 Grafana Labs 性能的文化而言，[实在太具变革性了](https://grafana.com/blog/2022/04/18/service-level-objectives-how-slos-have-changed-the-business-of-observability/?pg=set-and-scale-service-level-objectives-in-grafana-cloud-introducing-grafana-slo&plcmt=in-text)，」CTO Tom Wilkie 说。

它也深刻影响了我们的产品开发，这也是为什么在 [ObservabilityCON 2023](https://grafana.com/blog/2023/11/14/observabilitycon-2023-announcements/?pg=set-and-scale-service-level-objectives-in-grafana-cloud-introducing-grafana-slo&plcmt=in-text) 上我们很高兴宣布 [Grafana SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt) 正式可用 —— 这是 Grafana Cloud 中的方案，让创建、管理与扩展服务等级目标、SLO dashboard 与错误预算告警变得容易。（也就是说：你不必像我们那样手忙脚乱地重配告警！）

Grafana SLO「让你构建、轻松配置、上报并捍卫这些精巧的错误预算 SLO，」Wilkie 在 [ObservabilityCON 2023 开幕主题演讲](https://grafana.com/blog/2023/11/14/observabilitycon-2023-announcements/?pg=set-and-scale-service-level-objectives-in-grafana-cloud-introducing-grafana-slo&plcmt=in-text)中说。「这是我很自豪的东西，在我看来，这也是你唯一该用的告警方式。」

## 为什么 SLO 重要

服务等级目标充当开发与运维团队之间的桥梁，帮他们对齐到共同目标 —— 确保你的服务满足用户与客户的期望。

Grafana SLO 通过引导式 UI 帮你设置服务等级目标，并用预制 dashboard、告警与 recording rule 让上手管理 SLO 变得轻松。这些开箱即用的工具让团队为事件响应排定优先级不再繁琐，并有助于：

### 1. 减少告警疲劳

SLO 不依赖出错时才触发的阈值告警（那可能带来吵闹的误报），而是通过监控关键指标、为用户定义的错误预算以及快烧/慢烧阈值设置告警，从而提前生成告警。

### 2. 提升可靠性

当你设定 SLO，你就对「用户应该期待什么」建立了清晰共识。借助 Grafana SLO，你可以有信心地维持甚至提升服务可靠性，确保达到或超过这些期望。

### 3. 加强数据驱动决策

Grafana SLO 为你提供可付诸行动的数据，让你能就如何分配资源、优先做哪些直接影响用户的改进做出有依据的决策。

## 用简单的引导式 UI 设置服务等级目标

你不需要成为专家才能在 Grafana SLO 中设置与管理服务等级目标。友好的 UI 精简了设置服务等级目标的流程，让你可以轻松：

- **定义你的 SLI（服务等级指标）**。输入时间窗口，并为你打算用 SLO 衡量的服务选择成功指标。这可以是你的网站、某个关键微服务，或任何其他组件。
- **定义目标**。为你的服务设定清晰、可量化的目标与错误预算阈值。例如，你可能决定应用的可用性应达到 99.9%，或请求应在 500 毫秒内被响应。
- **组织你的 SLO**。配置 SLO 名称、描述与标签，这对保持条理至关重要，能让正确的团队轻松跟进正确的 SLO。
- **自定义告警规则**。配置快烧与慢烧告警，在 SLO 面临风险时触发。这确保你被主动告知潜在问题，并能迅速行动。

%3Aquality(90)%2F&w=3840&q=75)

## 以代码方式扩展 SLO

随着服务与组织扩张，你的服务等级目标也必须能扩展。Grafana SLO 让工程师以代码方式扩展 SLO，使你能在基础设施演进的同时轻松管理目标。有两种将 SLO 配置为代码的方法：

### Terraform 集成

Grafana SLO 与 Terraform 无缝协作。这让你能随基础设施变化自动修改 SLO，使目标与服务版图保持同步。

### SLO API

只需创建一个具有 Editor 权限的 Grafana API Key，然后使用任意 HTTP 客户端（如 curl 或 HTTPie），用户就能调用该插件的「resource」API。

%3Aquality(90)%2F&w=3840&q=75)

## 面向高管的服务健康视图

SLO 管理的收益不止于工程团队。业务负责人与相关方需要服务可靠性的高层视图来做战略决策。Grafana Cloud 提供团队服务状态的全面概览，帮你回答关于业务影响的关键问题，比如客户满意度、营收与品牌认知。

Grafana Cloud 提供实时、可定制的 dashboard，让决策者实时洞察关键服务的表现。Grafana Cloud 还提供上报能力，便于汇总历史数据，这些数据随后可直接影响关于资源分配、风险管理与风险规划的未来决策。

%3Aquality(90)%2F&w=3840&q=75)

## 进一步了解如何在 Grafana Cloud 中管理 SLO

把 SLO 管理纳入运维，不仅能达成服务可靠性目标，还能大幅降低工程团队的 on-call 负担。有了 Grafana SLO，创建与维护帮你实现这一点的服务等级目标变得轻松。而对 SLO 的兴趣与需求持续增长：根据 [Grafana Labs 2023 可观测性调查](https://grafana.com/observability-survey-2023/?pg=set-and-scale-service-level-objectives-in-grafana-cloud-introducing-grafana-slo&plcmt=in-text#slos-market-maturity-and-what-comes-next)，超过一半的受访者表示他们正在使用 SLO 或正朝这个方向推进。

想观看 Grafana SLO 的深入演示，请观看 ObservabilityCON 2023 议程「[用 SLO 驱动的 IRM 优先处理关键资源](https://grafana.com/about/events/observabilitycon/2023/prioritize-critical-resources-with-slo-driven-irm/?pg=blog&plcmt=body-txt)」，现可点播。你也可以查看我们的 [Grafana SLO 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/?pg=set-and-scale-service-level-objectives-in-grafana-cloud-introducing-grafana-slo&plcmt=in-text)，或关注即将举行的网络研讨会「[如何在 Grafana Cloud 中设置 SLO 以优先处理事件并确保可靠性](https://grafana.com/go/webinar/how-to-set-slos-in-grafana-cloud-to-prioritize-incidents-and-ensure-reliability/?pg=blog&plcmt=body-txt)」。

下图示意 SLO 从定义到告警的闭环：

```
  ┌─────────────────────────────────────────────────────────┐
  │ 1. 定义 SLI                                              │
  │    时间窗口 + 成功指标（如 HTTP 2xx 占比）                 │
  └────────────────────────┬────────────────────────────────┘
                           ▼
  ┌─────────────────────────────────────────────────────────┐
  │ 2. 定义目标                                              │
  │    目标值 99.9%  →  错误预算 0.1%（约 43m/月）             │
  └────────────────────────┬────────────────────────────────┘
                           ▼
  ┌─────────────────────────────────────────────────────────┐
  │ 3. 组织 SLO（名称 / 描述 / 标签）                          │
  └────────────────────────┬────────────────────────────────┘
                           ▼
  ┌─────────────────────────────────────────────────────────┐
  │ 4. 错误预算消耗速率                                        │
  │    快烧 fast-burn ──▶ 立即告警（预算告急）                 │
  │    慢烧 slow-burn ──▶ 缓慢消耗，也需预警                   │
  └────────────────────────┬────────────────────────────────┘
                           ▼
  ┌─────────────────────────────────────────────────────────┐
  │ 5. 输出：SLO dashboard / 错误预算告警 / 高管视图            │
  │    以代码配置：Terraform 或 SLO API（Editor 权限 Key）     │
  └─────────────────────────────────────────────────────────┘
```

这里的关键在于告警的判据从「某个瞬时值越过阈值」变成了「错误预算的消耗速率」，这也正是误报数量能下降一个数量级的原因。

> 💡 **译注**：错误预算（error budget）= 1 − SLO 目标值。99.9% 的月度 SLO 意味着一个月约 43 分钟的不可用时间可以「花掉」而不违反目标。快烧（fast-burn）关注短时间内预算被飞速消耗（例如 1 小时烧掉整月预算的 2%），慢烧（slow-burn）关注长期缓慢渗漏。用多窗口、多燃烧速率组合告警，是因为单一短窗口既容易误报，也难以捕捉缓慢劣化。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、trace 与 dashboard 最省事的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的付费方案。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 定义目标。为你的服务设定清晰、可量化的目标与错误预算阈值。例如，你可能决定应用的可用性应达到 99.9%，或请求应在 500 毫秒内被响应
- 当我们开始提供 Grafana Cloud Metrics 时，我们设定了一个服务等级协议（SLA）：99.5% 的请求应在数秒内完成
- 于是我们做了一个告警，如果在五分钟滑动窗口内超过 0.5% 的请求慢于几秒，就触发

**行文脉络**

- 为什么 SLO 重要
- 用简单的引导式 UI 设置服务等级目标
- 以代码方式扩展 SLO
- 面向高管的服务健康视图
- 进一步了解如何在 Grafana Cloud 中管理 SLO

*（本段由正文结构与核心要点自动整理。）*
