# 走进 Prezi 从 PagerDuty 迁移到 Grafana Alerting、Grafana OnCall 与 Grafana Incident 的省钱之路

> 原文标题：Inside Prezi’s cost-saving switch to Grafana Alerting, Grafana OnCall, and Grafana Incident from PagerDuty
> 原文链接：https://grafana.com/blog/inside-prezis-cost-saving-switch-to-grafana-alerting-grafana-oncall-and-grafana-incident-from-pagerduty/
> 发布日期：2023-09-16

---


## 核心要点

- 有 133 个服务向它上报，27 个团队里的 94 名独立用户在使用它
- %3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)
- 当时我们用 PagerDuty 作为升级工具，既然我们正在技术栈各处寻找可能的成本优化空间，SRE 团队便决定看看能否用 Grafana IRM 替换它
- 我会带你走过我们对比两个平台特性的过程、迁移到 Grafana Cloud IRM 的做法，以及到目前为止的使用体验
- 剧透：无论易用性还是成本，它都是非常出色的替代方案

## 导读

*Alexander 是 [Prezi](https://prezi.com/) 的高级 SRE。Prezi 是一家视频与可视化沟通软件公司。作为团队，Prezi 的 SRE 们在公司内提供多项服务，其中之一就是可观测性技术栈，Prezi 在其中重度依赖 Grafana。*（全文分 6 个小节展开。）

---

公司总是在演进，为了运转更顺畅、更好服务客户，并以成本有效的方式运营。在 [Prezi](https://prezi.com/)，我们最近完成的一次转变，同时服务于这三个目标：更换我们处理事故与故障所用的工具。

我们原本没打算做什么改动，但当我们把日志管理（由 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 驱动）迁到 Grafana Cloud 之后，我们意识到 Grafana Cloud 的[事故响应与管理（IRM）套件](https://grafana.com/irm/?pg=inside-prezis-cost-saving-switch-to-grafana-alerting-grafana-oncall-and-grafana-incident-from-pagerduty&plcmt=in-text) —— 包含 [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt)、[Grafana OnCall](https://grafana.com/products/oncall/?pg=blog&plcmt=body-txt) 与 [Grafana Incident](https://grafana.com/products/incident/?pg=blog&plcmt=body-txt) —— 自动就成了我们可以使用的功能。当时我们用 PagerDuty 作为升级工具，既然我们正在技术栈各处寻找可能的成本优化空间，SRE 团队便决定看看能否用 Grafana IRM 替换它。

本文中，我会带你走过我们对比两个平台特性的过程、迁移到 Grafana Cloud IRM 的做法，以及到目前为止的使用体验。

剧透：无论易用性还是成本，它都是非常出色的替代方案。

## 我们的 PagerDuty 往事

在我们开始考虑迁离 PagerDuty 时，它已经作为我们的事故与升级管理工具使用了九年。有 133 个服务向它上报，27 个团队里的 94 名独立用户在使用它。

Prezi 的工程师按团队分组，每个团队都有自己的升级策略（escalation policy）。参与其中的工程师只要是某个升级策略的成员，就会获得一个 PagerDuty 账号。事故发生时，PagerDuty 会使用所谓 service 对象，它链接到负责该服务的团队的升级策略。对该服务的通知可以通过 [Prometheus Alertmanager](https://grafana.com/grafana/plugins/camptocamp-prometheus-alertmanager-datasource/?pg=blog&plcmt=body-txt) 等方式触发。

Prezi 还有 Slack 工作流在事故发生时通知相关人。所有这些配置都是用 [PagerDuty Terraform provider](https://registry.terraform.io/providers/PagerDuty/pagerduty/latest/docs) 构建的。

## 初见 Grafana Cloud IRM

[Grafana Incident Response & Management 页面](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)的标题写着「在 Grafana Cloud 内完成事故的检测、响应与复盘」，这吸引了我们的注意。我们还看到借助 Grafana UI 中的集成，工作流是无缝的，处理问题时不需要在多个上下文之间来回切换。工作流与自动升级由 [Grafana OnCall](https://github.com/grafana/oncall) 驱动，而它是开源工具，也可以自托管运行。

## 对比功能

为了更好地理解 Grafana IRM 套件与我们现有工具的差异，我们的 SRE 团队聚焦于我们在 PagerDuty 中实际使用到的功能 —— 尤其是那些必备项，例如收集告警并升级到合适的团队。

我们还寻找以下几个核心问题的答案：

- IRM 能替我们完成升级工作吗？
- IRM 是否给用户同等的灵活性来设置个人通知？
- 配置能否自动化？

最后，我们试着在 IRM 中找出 PagerDuty 各项功能的等价物。两个工具大致覆盖相同的功能集，虽然存在一些边界模糊、并非完全同构的地方，但差异都不在核心。

下面是我们制作的对比表：

%3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)

最终没有出现致命阻碍，真正让天平倾向 IRM 的是年度成本 —— 我们算下来每年能省下数万美元。

## 迁移到 Grafana IRM

我们花了大约四周时间在 IRM 中重建配置并迁移团队。（我们在迁移后期才了解到 Grafana 有一个[工具](https://github.com/grafana/oncall/tree/dev/tools/pagerduty-migrator)可以帮忙做这件事。）在 IRM 中创建初始配置集之前，我们先分析了现有的 PagerDuty 配置。由于时间紧，我们选择了「平移式迁移」（lift-and-shift）：不在迁移初期做优化，而是照搬重建现有配置。这让我们能快速行动。

在 Prometheus 中现有的 Alertmanager 配置里，我们为前面提到的每个 PagerDuty 服务都配有路由配置。告警被打上 `target=pagerduty:service_name` 标签，然后路由到 PD 服务端点。大致像下面这个伪代码示例：


```
global:
    routes:
     - matchers:
       - target="pagerduty:service_a"
       receiver: pagerduty_service_a
(...)
receivers:
 - name: 'pagerduty_service_a'
   pagerduty_configs:
    - service_key: <key_service_a>
```

由于有这份配置，我们可以在迁移早期复制告警并发送给 IRM，而不干扰现有流程。关键是把 `continue` 属性设为 true，这样告警会继续被 Alertmanager 处理。


```
global:
   routes:
    - matchers:
          - target=~"pagerduty.*"
      receiver: grafana_oncall_alerts
      continue: true
```

为了支撑新工具的上手流程，我们写了一份详细指南，带着工程师走一遍创建用户资料、设置个人通知偏好、理解新工具各部分的过程。我们也鼓励各团队复核新配置，避免遗漏。

在所有团队确认可以之后，我们关闭了向 PagerDuty 转发告警，账号随即被删除。

下图示意这次迁移的双写过渡阶段：

```
   Prometheus Alertmanager
   ┌──────────────────────────────────────────┐
   │  route: target="pagerduty:*"             │
   │    ├──▶ PagerDuty service endpoints      │  ← 仍为权威通道
   │    └──▶ Grafana OnCall （continue:true） │  ← 并行验证
   └──────────────────────────────────────────┘
                    │ 各团队确认无误
                    ▼
   ┌──────────────────────────────────────────┐
   │  关闭 PD 转发 → 删除 PagerDuty 账号      │
   │  唯一通道：Grafana IRM                    │
   └──────────────────────────────────────────┘
```

利用 `continue: true` 并行分发，可以在不打断现有值班的前提下验证新通道，这也是这次迁移风险最低的关键。

这是我们如今在 Grafana OnCall 中管理 Alert Group 的方式：

%3Aquality(90)%2F&w=3840&q=75)

## 经验教训

迁移过程会带来学习各种东西的机会。以下是我们在成功下线 PagerDuty 账号后仍然记得的几点。

**1. 只迁移真正在用的配置。**我们原来的工具已用了九年，横跨 Prezi 生命周期的不同阶段，因此包含大量无人使用的配置。我们没有定期清理，结果在删除那些「迁过来了但其实不需要」的东西上浪费了很多时间。我们本该做的是让各团队先筛出自己需要的配置，只迁那部分。

**2. 意外问题会冒出来。**随着时间推移，Prezi 使用 PagerDuty 的方式从 ClickOps 变成了通过 Terraform 的基础设施即代码。遗憾的是，只有部分新配置在那个过程中被转成了代码。为了修正这一点，我们逐个服务地过一遍 Web 界面，核对真实配置并找出缺失部分。

**3. Terraform provider 有限制。**为了把端点数量控制在较低水平，我们决定在 IRM 中创建一个中心集成，再从那里把告警路由到不同团队。我们发现 Grafana OnCall 的 Terraform provider 无法把不同团队的资源追加到这同一个中心集成上 —— 只能通过 Web 界面实现。由于我们不想依赖手工配置，我们创建了一个 meta team，把所有拥有这些资源的用户都放进去。这样我们就能完全通过 Terraform 创建 IRM 配置并自动化变更。

**4. 考虑可测试性。**把一个升级工具从某平台迁到另一平台，然后坐等新的升级发生以证明迁移成功，这不是好的工程做法。虽然 IRM 允许用户创建测试告警，但我们体会到，为每条独立路由都创建测试升级、把配置验证到底，才是聪明的做法。

## 整体结果

迁移之后，我们一直在顺利使用 Grafana Cloud IRM，它已被证明是 PagerDuty 的良好替代方案。过渡过程很平滑，因为 IRM 提供了与 PagerDuty 相近的功能，而我们与 Grafana Labs 的合作也让我们解决了迁移中发现的障碍。

> 💡 **译注**：IRM 套件中三个组件的分工容易被混淆：Grafana Alerting 负责**规则求值与告警产生**（对应 Prometheus Alertmanager 的角色），Grafana OnCall 负责**升级策略、值班轮转与通知渠道**（对应 PagerDuty 的核心能力），Grafana Incident 负责**事故声明、时间线与复盘**。文中的迁移本质上是把 Alertmanager 之后的告警路由链路整体搬到 OnCall，故保留原有 Alertmanager 配置并叠加 `continue: true` 是过渡的关键技巧。

*想把你的 Grafana 故事和看板分享给社区？给我们发邮件：[stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

**关键结论**

- 有 133 个服务向它上报，27 个团队里的 94 名独立用户在使用它
- %3Aquality(90)%2F&w=3840&q=75)%3Aquality(90)%2F&w=3840&q=75)
- 当时我们用 PagerDuty 作为升级工具，既然我们正在技术栈各处寻找可能的成本优化空间，SRE 团队便决定看看能否用 Grafana IRM 替换它

**行文脉络**

- 我们的 PagerDuty 往事
- 初见 Grafana Cloud IRM
- 对比功能
- 迁移到 Grafana IRM
- 经验教训
- 整体结果

*（本段由正文结构与核心要点自动整理。）*
