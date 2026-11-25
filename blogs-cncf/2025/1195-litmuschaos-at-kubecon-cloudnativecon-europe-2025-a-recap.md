# LitmusChaos 在 KubeCon + CloudNativeCon Europe 2025：回顾

> 原文标题：LitmusChaos at KubeCon + CloudNativeCon Europe 2025: A Recap
> 原文链接：https://www.cncf.io/blog/2025/04/25/litmuschaos-at-kubecon-cloudnativecon-europe-2025-a-recap/
> 发布日期：2025-04-25

---

## 核心要点

- 2025 年 4 月 1–4 日，KubeCon + CloudNativeCon Europe 在伦敦举办，LitmusChaos 在会期做了两场演讲，分别位于 Lightning Talk 与 Maintainer Track。
- Lightning Talk 由维护者 Vedant Shrotria 讲「Chaos Unleashed」，主题是 LitmusChaos 的定位与走向 CNCF 毕业项目的路线图。
- Maintainer Track 由 Harness 的 Sarthak Jain 与 Saranya Jena 讲，覆盖韧性测试、可观测性、可扩展性三方面的新特性，以及开发者与 SRE 面对的挑战。
- 展台讨论的热点集中在六类：云厂商 IAM 集成下的混沌故障、CI/CD 中的自动化混沌注入（LitmusCTL、SDK、Terraform）、工具横向对比、BYOC（Litmus vs Harness）、混沌工程基础概念，以及从 2.x 升级到 3.x。
- 社区入口保持开放：Kubernetes Slack 的 `#litmus` 频道、Contributing Guide、YouTube 频道、Twitter/X 与 LinkedIn、以及 DEV.to 上的博客标签 `#litmuschaos`。

## 导读

这是一篇社区活动回顾，信息密度不高，但能看出两点：一是 LitmusChaos 当前的重心是把混沌实验接进 CI/CD 流水线，让韧性验证变成日常开发的一部分，而不是上线前的一次性演练；二是项目正在为 2.x 到 3.x 的迁移做社区沟通，同时把「走向 CNCF 毕业」作为明确的路线图目标。如果你关心混沌工程工具选型，展台上被反复拿出来对比的几个维度——IAM 集成、流水线集成方式、与 Harness 等商业平台的边界——大致就是这类工具的真实差异点。

---

云原生社区最近于 2025 年 4 月 1–4 日汇聚伦敦，参加了一届精彩的 KubeCon + CloudNativeCon Europe。在 LitmusChaos 看来，这一周充满了启发性的演讲、热闹的展台交流，以及关于混沌工程未来的深入讨论。

![LitmusChaos 团队在 KubeCon + CloudNativeCon Europe 2025 现场](https://www.cncf.io/wp-content/uploads/2025/04/litmus-chaso.jpg)

### 产生影响的两场演讲

LitmusChaos 在整个活动中处于核心位置，两场重点演讲深入介绍了我们的历程，以及云原生系统中混沌工程更广阔的图景：

1. **Lightning Talk：**

[Project Lightning Talk: Chaos Unleashed: LitmusChaos and Its Journey Towards CNCF Graduation – Vedant Shrotria, Maintainer](https://youtu.be/beAoZ2fI-QQ?si=eHo4hEKQIVLrquOm)

我们探讨了 LitmusChaos 的本质，以及它成为 CNCF 毕业项目的路线图。

2. **Maintainer Track 演讲：**

[Driving Chaos Engineering Forward: What's New and Next With LitmusChaos – Sarthak Jain & Saranya Jena, Harness](https://youtu.be/6GjLzWtqjlw?si=8Ob1_4FCq7pzS1Bs)

这场演讲深入介绍了我们的最新特性，覆盖韧性测试、可观测性与可扩展性方面的增强，并讨论了开发者与 SRE 面临的挑战。

### 展台亮点：演示与讨论

在展台上，我们接触到了形形色色的参会者——从资深的混沌工程专家、现有的 2.x 用户，到第一次探索可靠性话题的初学者。展台上讨论的主要话题包括：

- **云厂商混沌故障的 IAM 集成：**
  现场演示了 LitmusChaos 如何与各家云 IAM 系统集成，在安全的环境中模拟并缓解故障。

> 💡 **译注**：为什么混沌工具要专门强调云厂商 IAM 集成？因为在云上制造「真实」故障几乎都要动 API——终止一台实例、摘掉一个角色的权限、断开一次网络访问，而做这些动作本身需要凭证。如果工具只会用一把权限很大的静态密钥，那它自己就成了新的攻击面；把 IAM 集成做好，意味着可以让故障注入以最小权限、可审计的方式执行，实验结束后凭证能及时回收。这也是「在安全的环境中模拟故障」这句话的实际含义。

- **CI/CD 中的自动化混沌注入：**
  我们借助 LitmusCTL、各类 SDK 与 Terraform 等工具，探讨了如何把混沌实验无缝接入 CI/CD 流水线，让韧性成为开发周期的自然组成部分。

- **工具对比：**
  通过详细的交流对比了多款混沌工程工具，帮助参会者理解 LitmusChaos 的独特能力与生态定位。

- **BYOC（Bring Your Own Chaos）——Litmus 与 Harness 的对比：**
  参会者参与了对比讨论，了解了 LitmusChaos 与其他平台在最佳实践与实现路径上的差异。

- **混沌工程基础：**
  对于刚接触这个领域的人，我们的展台充当了一个教育站点，介绍混沌工程的核心概念与价值。

- **混沌故障的类型：**
  我们讨论了各类故障类型，从 Kubernetes/Linux 特有的问题到与云厂商相关的问题，以及我们的方案如何应对它们。

- **从 2.x 升级到 3.x：**
  我们倾听了社区对 2.x 版本的反馈，并分享了迁移到 3.x 的要点，重点介绍了改进与新特性。

展台上演示的 CI/CD 混沌注入，链路大致如下：

```
  Git PR / commit          CI pipeline                LitmusChaos 侧
  ┌──────────────────────┐      ┌──────────────────────┐      ┌──────────────────────┐
  │ 代码合入             │─────▶│ 构建与部署           │─────▶│ LitmusCTL            │
  └──────────────────────┘      └──────────────────────┘      │ SDK/Terraform        │
                                                              └───────────┬──────────┘
                                                                          │ 注入实验
                                                              ┌───────────▼──────────┐
                                                              │ 韧性门禁：放行/阻断  │
                                                              └──────────────────────┘
```

![参会者在 LitmusChaos 展台前交流](https://www.cncf.io/wp-content/uploads/2025/04/floor.jpg)

### 回顾这次成功的交流

这次活动让我们有机会与社区重新建立联系，展开有意义的对话。从答疑解惑到碰撞创新想法，每一次互动都丰富了我们对「如何构建有韧性的云原生系统」的集体理解。

![LitmusChaos 在 KubeCon + CloudNativeCon Europe 2025 的演讲现场](https://www.cncf.io/wp-content/uploads/2025/04/podium-1.png)

### 与 LitmusChaos 保持联系

尽管 KubeCon + CloudNativeCon Europe 2025 已经落幕，对话仍在继续。

我们是一个开放、友好的空间，欢迎混沌工程爱好者、平台工程师、可靠性从业者、贡献者，以及任何只是好奇如何构建有韧性系统的人。我们很希望你能加入！

以下是参与方式：

- 访问 [LitmusChaos 官网](https://litmuschaos.io/)，了解项目、用例、架构以及混沌工程的一切。
- 加入 Kubernetes Slack 的 **#litmus** 频道，提问、分享想法，或者只是和社区一起待着。
- 为项目做贡献！看看我们的[贡献指南](https://github.com/litmuschaos/litmus/blob/master/CONTRIBUTING.md)，从一个 issue、建议或 PR 开始——每一份贡献都有意义。
- 订阅 LitmusChaos 的 YouTube 频道，获取社区会议、演示、教程与项目进展。
- 在 Twitter/X 上关注 [@LitmusChaos](https://x.com/LitmusChaos)，或在 LinkedIn 上关注 [@litmuschaos](https://www.linkedin.com/company/litmuschaos)，获取最新消息、版本更新与社区致谢。
- 浏览 [LitmusChaos 博客](https://litmuschaos.io/blog)，看故事、教程与深度文章。想分享你自己的 Litmus 使用经验？在 [DEV.to](https://dev.to/litmus-chaos) 发布文章并打上 **#litmuschaos** 标签，我们很乐意读一读！

回望 KubeCon + CloudNativeCon Europe 2025 的成功与收获，我们感谢每一位参与并分享宝贵见解的人，也期待在构建有韧性系统的下一章里继续同行。

感谢你成为我们旅程的一部分。Cheers。

---

## 总结

- **这次活动的信息价值主要在「项目状态」而非技术细节**：两场演讲一场讲毕业路线图、一场讲新特性，配合展台上的 2.x→3.x 迁移答疑，构成了社区对项目当前阶段的完整交代。
- **CI/CD 集成是 LitmusChaos 现在的主推方向**。LitmusCTL、SDK、Terraform 三条路径覆盖了不同的接入偏好：想快速试的用 CLI，想嵌进代码的用 SDK，想统一基础设施管理的用 Terraform。
- **云厂商故障的 IAM 集成是个容易被忽略的差异点**。混沌实验要在云上真的制造故障（例如停掉一个 IAM 角色、触发一次实例终止），就必须有对应云的权限模型支撑，这部分往往比「支持多少种故障类型」更能决定工具是否可用。
- **BYOC 的对比值得留意**。LitmusChaos 与 Harness 之间有开源与商业平台的关系，展台上的对比讨论指向的是「哪部分由平台托管、哪部分留在自己的集群里」这个边界问题。
- **如果你要跟进**：`#litmus` Slack 频道与 CONTRIBUTING.md 是最快的入口；两场演讲的录像在 YouTube 上可直接看，适合先补上下文再决定是否深入。
