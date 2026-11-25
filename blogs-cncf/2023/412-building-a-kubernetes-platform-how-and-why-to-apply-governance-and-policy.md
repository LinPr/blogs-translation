# 构建 Kubernetes 平台：为什么要做治理与策略，以及怎么落地

> 原文标题：Building a Kubernetes platform: how and why to apply governance and policy
> 原文链接：https://www.cncf.io/blog/2023/05/29/building-a-kubernetes-platform-how-and-why-to-apply-governance-and-policy/
> 发布日期：2023-05-29
> 原文作者：Andy Suderman

---

## 核心要点

- 平台（internal developer platform）要把 Kubernetes 直接暴露给开发团队，必须先装好护栏，否则「能力强」会变成「坑多」。
- 治理按三阶段推进：**识别 Identify → 修复 Remediate → 阻断 Blocking**，一步跨到阻断只会让平台团队和开发者对立。
- 阻断点只有两个：CI/CD 流水线和准入控制器（admission controller）；前者覆盖走流水线的负载，后者兜住 `kubectl apply` 这类绕过流水线的负载。
- Fairwinds Insights 内置的 Polaris 检查有 **34 条**策略，覆盖标签、requests/limits 等常见工作负载配置问题，可直接作为起点。
- 自动化规则（automation rules）+ Jira / Slack / CI 集成，是让「一次只修一条策略」这种节奏能真正跑下去的关键。

## 导读

这篇文章回答一个很实际的问题：Kubernetes 本身足够强大，但直接交给开发团队当内部开发者平台用，迟早会因为缺少约束而出事——那么约束该怎么加，才不至于把平台变成审批窗口？作者把治理拆成识别、修复、阻断三个阶段，并说明了每个阶段该用什么工具、以什么节奏推进。读完你会得到一份可执行的路线图：先盘点集群里已经存在的策略与违规，再按策略逐条清零，最后才把它们推到 CI/CD 和准入控制器上强制执行。

---

一个平台（有时也被称作「内部开发者平台」）是一套统一的基础设施，让公司里的各个开发团队能够快速、一致地交付应用。开箱即用的 Kubernetes 是一个极其强大的平台，但它过于复杂、功能也过于丰富，在没有护栏的情况下直接摆到开发团队面前当内部开发者平台是不合适的。

不过，Kubernetes 是构建平台的完美***地基***。它给平台工程师提供了很多工具，让他们能给开发者一条更精简、更安全的应用运行路径。那么，怎么才能搭出一个开发者体验很好、又不挡路的平台？这篇文章会讲如何通过加护栏来避免集群里出现「坏事」，以及如何为命名空间、用户定义 [RBAC](https://rbac-manager.docs.fairwinds.com/introduction/) 策略和默认网络策略。

## Kubernetes 平台的组成部分

虽然做策略与治理的思路大概可以套用到所有基础设施上，这篇文章聚焦在 Kubernetes。一个 Kubernetes 平台不只包含 Kubernetes 本身，还包含工具链与流程，以及你在 Kubernetes 里作为护栏设置的策略与治理——目的是给开发者一条「happy path」，让他们更快地部署应用。

### 附加组件（Add-Ons）

提供默认「开箱即用」能力的工具，用来[扩展 Kubernetes 的功能](https://kubernetes.io/docs/concepts/cluster-administration/addons/)，比如 DNS、TLS、Ingress、日志、链路追踪等等。

### 治理（Governance）

[一组策略](https://www.fairwinds.com/blog/what-is-kubernetes-governance)，用于在 Kubernetes 平台中定义并强制执行最佳实践，同时覆盖资源管理、调度、升级和基于角色的访问控制。

### 部署（Deployment）

一条让新应用更快、更容易进入平台的「[happy path](https://en.wikipedia.org/wiki/Happy_path)」。

### 反馈（Feedback）

把问题的检测与通知、以及建议的修复方式，在代码评审阶段交回给开发者。

## 治理与策略：三阶段推进

谈 Kubernetes 里的治理与策略时，可以把它当成一段旅程：先识别你需要哪些策略，然后修复违反策略的地方，最后阻止这些违规进入集群。团队刚部署 Kubernetes 时，一切往往看起来都挺好——开发者很开心，忙着写代码、发布应用和服务，看起来一切正常。但随着时间推移你会发现，安全与最佳实践方面有些东西一直没配。在你的平台里，人们想部署什么就部署什么、想什么时候部署就什么时候部署。除非有人进去手工翻一遍所有配置，否则你可能直到收到告警、或者某样东西挂了，才知道出了问题。

可以用 [Fairwinds Insights 免费版](https://www.fairwinds.com/blog/get-started-with-fairwinds-insights-free-tier)来起步做 [Kubernetes 治理](https://www.fairwinds.com/blog/what-is-kubernetes-governance)，从而更好地掌控你的环境，让它更安全、更省成本、更可靠。在免费版里创建集群时，它会自动为你安装一些报表。进入 Install Hub 就能看到当前安装里正在运行什么。它初始是**被动模式（passive）**，所以确实是一个只读的环境，适合上手。Kubernetes 的开源策略引擎 [Polaris](https://www.fairwinds.com/polaris) 会默认安装，[Open Policy Agent](https://www.openpolicyagent.org/) 也一样。

下图是这套治理思路的三个阶段，以及每个阶段的产出物流向下一阶段的方式：

{{< figure src="/images/posts/cncf/412-building-a-kubernetes-platform-how-and-why-to-apply-governance-and-policy/01-governance-phases.svg"
    caption="治理三阶段：先在被动模式下识别违规并产出 Action Items，逐条修复后再把稳定的策略推到 CI/CD 与准入控制器上阻断。" >}}

### 识别（Identify）

进入 Insights 之后，你知道自己需要写哪些策略吗？你要找的是哪些违规？关于如何加固集群、该上哪些策略，网上有大量博客和文章，但把这些信息收集起来、再筛一遍是很费劲的。Insights 里已经预置了很多策略，可以直接拿来起步。只看 Polaris 检查，就有 34 条策略。这些检查来自与大量不同集群和客户合作的经验，也参考了 [NSA Kubernetes 加固指南](https://www.fairwinds.com/blog/nsa-kubernetes-hardening-guide)等行业标准中的最佳实践。

Polaris 提供工作负载配置校验与最佳实践检查，能告诉你某个工作负载是否符合你期望的策略，包括有没有设置标签、有没有设置 requests 和 limits。你可以定义作用于整个集群的集群级策略，也可以定义只作用于特定工作负载的限定范围策略。Insights 还包含用 Rego 编写的 OPA 策略，以及可以用来创建自有策略的策略模板。此外，Insights 能以一致的方式把这些策略应用到多个集群上。

> 💡 **译注**：这里之所以强调「预置策略」而不是「从零写策略」，是因为治理落地的真正瓶颈通常不在写规则，而在**知道该写哪条规则**。Polaris 的 34 条检查本质上是把社区反复踩过的坑固化成默认值，团队先接受默认值、再根据自身情况裁剪，比从一张白纸开始讨论要快得多；而 OPA/Rego 策略模板则留出了表达组织特有约束的空间。

### 修复（Remediate）

识别出需要的策略之后，就该进入修复阶段了——把集群里坏掉的东西修好。在 Insights 里，这些会出现在 Action Items 下面。

这个视图能很好地纵览集群里正在发生的一切，但你可能想先挑一两件事聚焦处理。视图支持过滤，所以你可以先看所有 critical 级别的 Action Item，也可以筛出所有与安全相关的项，从那里开始。

Insights 还提供自动化规则（automation rules），用来把某些任务和动作自动化。例如，你可以规定：如果某个 Action Item 被识别出来、且严重度小于或等于 0.25，就把它的描述改成低风险；或者如果某个命名空间来了一个 Action Item，就让 Insights 通过 Jira 工单或 GitHub issue 自动指派给某人。你也可以只对生产命名空间里的高严重度条目自动打标记以便跟进。自动化规则提供了很大的灵活性，帮你更有效地管理 Action Items。

有了自动化规则、Jira 和 Slack 集成，再加上 CI/CD 集成，你应该就能开始一点点削减策略违规的清单了。一次只针对一条策略，把这条策略下的所有 Action Item 都修完；修完之后，再进入下一步——阻断。

### 阻断（Blocking）

最后一步是阻断策略违规。这可以在两个地方做：CI/CD 集成，或者准入控制器。

要把 Insights 和你的 [GitHub](https://github.com/) 集成，只需点开 Repositories 标签页并添加一个仓库。把这个集成接进 CI 流程有两种方式：

- **连接 GitHub。** 这会启用 Auto-Scan。它会爬取你的仓库，识别出其中的 manifest、Helm chart 和 Docker 镜像，然后扫描它们，并把 Action Item 带进 GitHub，让你看到哪些地方不符合 Insights 策略。你可以在 Git 里干活时就顺手修掉。在 GitHub 里，你还可以控制某项检查是否必需，以及是否要阻断违反特定策略的合并。
- **手动连接。** 这是一个多步骤流程。你需要把一个 YAML 文件放到要启用该功能的仓库根目录，然后把 Fairwinds Insights 的 token 作为变量加到你的 CI/CD 平台。这样你就能设置该仓库里要扫描哪些文件和目录，以及要豁免哪些不扫描的内容。如果你是通过 CircleCI 或类似平台做的，还需要把 exit code 设成 false，免得它在那里直接失败。通过 CI 和准入控制器，你能看到这些事情的默认设置是什么，以及它们会不会阻断部署。

CI/CD 集成配好之后，你可以让构建失败，也可以只对违规发出警告——通过设置分支保护来实现。如果你已经处在某条策略的阻断阶段，那最好是完全阻断部署。

为了多一层保障与安全，也为了覆盖那些可能不经 CI/CD 流水线部署的工作负载，你可以启用准入控制器（Admission Controller）。它会阻断任何可能违反策略的、进入集群的 Kubernetes 对象。

> 💡 **译注**：为什么 CI/CD 和准入控制器要同时上？因为二者覆盖的是不同入口。CI/CD 是「左移」：在代码合并前就拦住问题，反馈最快、修复成本最低，但它只对走流水线部署的负载有效；准入控制器是集群侧的最后一道闸门，能兜住 `kubectl apply`、运维脚本、第三方 Operator 这类绕过流水线的路径。只上其中一个，都会留下缺口。

## 开始落地 Kubernetes 治理与策略

很多时候，当你告诉别人要用策略来推行 Kubernetes 在成本效率、安全和可靠性方面的最佳实践，他们并不确定从哪里开始、该聚焦什么。最好的起步方式是：先弄清什么对你重要，找出集群里哪里有问题，然后一块一块地修。等你把关键类别里的问题都修完了，就可以在准入时强制执行这些策略——从此再也不会看到那些 Action Item 了！也欢迎看这个系列的下一期 Kubernetes Clinic，我们聊了[如何在 CI/CD 中部署](https://www.fairwinds.com/kube-clinic-deploy-ci-cd-reg)。

想看更多、并跟着走一遍上面这些内容，可以观看 [*Kubernetes Clinic: Building a Kubernetes Platform – Apply Governance & Policy*](https://www.fairwinds.com/kube-clinic-apply-gov-policy-reg)。

[**免费试用 Fairwinds Insights**](https://www.fairwinds.com/cs/?cta_guid=b0771dcc-6b0c-4bf5-900e-fb31670f0cc7&signature=AAH58kGcvcvUgB-Q3EH62IAgnsSn5Gk97Q&pageId=113140048193&placement_guid=34aa4987-a1f9-438a-a145-d7d82d5c479a&click=6897c947-d939-49a2-ba65-655a04d1fb73&hsutk=256126fce550baa30133809934d80be1&canon=https%3A%2F%2Fwww.fairwinds.com%2Fblog%2Fbuilding-a-kubernetes-platform-how-to-apply-governance-and-policy&portal_id=2184645&redirect_url=APefjpFgi84mYjl1ZpGWL3eaq72cui6ArEr1jrZ885Td2KshDrutRAo76znIqtvZ_ahYOtqUgmkJpQRfHFgINv_TIsaACix3bZ9ptBJMbYEqEiOHcS8GILN73tWwwFCvghShXa_YrehHj3h3p9v4YxlTuF0B8qxR-w&__hstc=91154437.256126fce550baa30133809934d80be1.1685445636485.1685445636485.1685445636485.1&__hssc=91154437.1.1685445636485&__hsfp=4247895720&contentType=blog-post)

## 总结

- **平台不是把 Kubernetes 交给开发者就完事**。平台的四个组成部分——附加组件、治理、部署路径、反馈——里，治理是唯一会主动对开发者说「不」的部分，也是最容易被跳过、事后代价最大的部分。
- **三阶段顺序不能颠倒**。在被动模式下先识别、再修复、最后才阻断；一上来就 Enforce，只会让平台团队被当成瓶颈，策略也会被绕过。
- **阻断要覆盖两条入口**。CI/CD 负责左移拦截，准入控制器兜住绕过流水线的负载；作者给的具体做法是「策略进入阻断阶段就阻断整个部署，而不是只告警」。
- **从一小步开始**。一次只推一条策略、把该策略下的 Action Item 清零，比一次性上几十条规则更容易被接受，也更容易验证误报。
- 需要注意这是厂商投稿：工具链描述围绕 Fairwinds Insights / Polaris 展开，方法论本身（识别—修复—阻断）是通用的，具体产品的免费版能力边界请以其文档为准。
