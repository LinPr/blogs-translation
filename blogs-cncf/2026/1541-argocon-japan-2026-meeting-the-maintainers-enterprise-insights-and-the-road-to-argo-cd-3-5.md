# ArgoCon Japan 2026：与维护者面对面、企业洞察，以及通往 Argo CD 3.5 的路

> 原文标题：ArgoCon Japan 2026: Meeting the Maintainers, enterprise insights, and the road to Argo CD 3.5
> 原文链接：https://www.cncf.io/blog/2026/07/20/argocon-japan-2026-meeting-the-maintainers-enterprise-insights-and-the-road-to-argo-cd-3-5/
> 发布日期：2026-07-20

---

## 核心要点

- ArgoCon Japan 以半天形式（13:30–18:30）于 2026 年 7 月 28 日在日本横滨举办，作为 KubeCon + CloudNativeCon Japan 的 co-located 活动，这是 ArgoCon 首次进入亚洲。
- 根据 [CNCF 年度调查](https://www.cncf.io/reports/cncf-annual-report-2025/)，超过 70% 运行 Kubernetes 的组织已经或正在采用 Argo。
- Argo CD 3.5 将是自 3.0 以来最大的一次发布，包含数百项改进，重点是让 ApplicationSets 成为一等公民。
- 议程覆盖 AI Agent 编排、GitOps 最佳实践、Argo Workflows 规模化，以及参与塑造 Argo CD 下几个版本的讨论；讲者来自 American Express、Coralogix 等最终用户，以及 Intuit、Octopus Deploy、Cisco 等维护者。
- Argo Rollouts 通过社区插件完善了对 Gateway API 的支持；2026 年 Argo CD 最终用户调查已经完成，结论将在会上分享。

## 导读

这是一篇大会前瞻，回答的是「亚洲的 Argo 用户为什么值得留在横滨多待半天」。文章给的信息很实在：议程结构、讲者名单、以及 Argo 各子项目当前所处的版本节奏。更重要的是它点出了这场活动的位置——ArgoCon 过去一直在北美和欧洲办，因为维护者大多住在那里，日本站是第一次真正把维护者带到亚洲用户面前。对正准备升级到 Argo CD 3.5、或者想影响 3.5 之后方向的人，这是一次成本极低的上游接触机会。

---

一场特别的半天 [ArgoCon Japan](https://events.linuxfoundation.org/kubecon-cloudnativecon-japan/co-located-events/argocon/#about)（13:30–18:30）将于 2026 年 7 月 28 日在日本横滨举办，作为 KubeCon + CloudNativeCon 的 co-located 活动。这是一个听取并与最终用户和 Argo 核心维护者当面交流的机会，他们会分享 Argo Project 如何帮助组织更高效地使用 Kubernetes。议程包括 AI Agent 编排、GitOps 最佳实践、Argo Workflows 规模化，以及参与塑造 Argo CD 下几个版本的机会，还有更多内容。

ArgoCon Japan 最棒的部分，是能与其他 Argo 用户和项目维护者见面、交流经验，届时会有来自 American Express、Coralogix 等最终用户公司的演讲。Argo CD 负责人、来自 Intuit 的 Michael Crenshaw 将到场，分享关于 Argo CD 下一个版本的提案。其他维护者——包括我本人（Dan Garfield，Octopus Deploy）、来自 Cisco 的 Christian Hernandez、以及来自 Akuty 的 Nitish Kumar——也会分享项目洞察，与寻求反馈和分享最佳实践的用户见面。

ArgoCon 过去一直局限于北美和欧洲，因为大多数项目维护者住在那里。这是我们第一次把 ArgoCon 带到亚洲，我们非常期待在这个重要的场地上与 Argo 社区当面相见。

超过 70% 运行 Kubernetes 的组织已经采用、或正在采用 Argo（[CNCF 年度调查](https://www.cncf.io/reports/cncf-annual-report-2025/)）。它运行着几乎所有行业的关键基础设施，在 AI、软件交付、数据处理等领域扮演着关键角色。

社区里有很多值得庆祝的事情！我们正准备[发布 Argo CD 3.5](https://blog.argoproj.io/argo-cd-2026-user-survey-results-dcffc9a8e48e)，这是自 Argo CD 3.0 以来最大的一次发布，包含数百项改进，尤其是让 ApplicationSets 成为一等公民。我们也刚刚完成了 [2026 年 Argo CD 最终用户](https://blog.argoproj.io/argo-cd-2026-user-survey-results-dcffc9a8e48e)调查，有很多洞察要分享。Argo Workflows 取得了长足进展，Argo Rollouts 也通过社区插件完善了对 Gateway API 的支持。

> 💡 **译注**：「让 ApplicationSets 成为一等公民」（first-class citizens）不是一句宣传语。ApplicationSet 长期是 Argo CD 的一个附加控制器，它靠模板批量生成 Application，却与 Application 走两套不同的权限、同步与健康状态模型——排查问题时你得在两种对象之间来回跳。所谓「一等公民」，通常意味着它被并入核心 API 与 UI 的主路径：权限校验口径统一、状态聚合口径统一、UI 上不再需要切到另一个视图。这会带来一个升级时的隐性风险：若你此前用自定义脚本或 RBAC 绕过了旧模型，3.5 之后这些绕行可能失效，升级前值得先读发布说明里的 breaking changes。

带上你的想法、反馈、问题和好奇心，我们期待与大家相聚！

提醒一下，ArgoCon 是 KubeCon + CloudNativeCon Japan 注册的附加选项（add-on）。完整细节与实时议程见 [ArgoCon Japan 活动页](https://events.linuxfoundation.org/kubecon-cloudnativecon-japan/co-located-events/argocon/)。

KubeCon 2026/ArgoCon EU 的 Flickr 相册在这里：

<https://www.flickr.com/photos/143247548@N03/albums/72177720332674037/with/55176998503>

---

## 总结

- **这是 ArgoCon 第一次落地亚洲。** 过去因维护者集中于北美和欧洲，亚洲用户接触上游的成本很高；横滨站把「与维护者面对面」这件事的门槛降到了一张附加票。
- **Argo CD 3.5 是这次活动的技术重心。** 官方把它定位为自 3.0 以来最大的发布，并明确 ApplicationSets 从「周边工具」升级为一等公民——这通常意味着 API、UI 与控制器行为都会有调整，升级前值得先读发布说明。
- **议程偏实践而非宣言。** American Express、Coralogix 这类最终用户讲的规模化经验，往往比维护者的路线图更能反映真实约束。
- **70% 的 Kubernetes 组织已采用或正在采用 Argo，这个数字决定了活动的内容取向。** 受众不再需要被说服「为什么要用 GitOps」，问题已经推进到多集群、多租户与 AI 工作负载编排。
- **如果你关心 3.5 之后的方向，这场活动的性价比高于事后读博客。** 提案阶段是唯一还能影响设计的窗口。

一句话概括：ArgoCon Japan 的价值不在于听发布，而在于第一次能在亚洲本地把反馈直接递给写代码的人。
