# 宣布 Kubernetes「Shift Down」安全白皮书

> 原文标题：Announcing the Kubernetes “Shift Down” Security Paper
> 原文链接：https://www.cncf.io/blog/2025/02/25/announcing-the-kubernetes-shift-down-security-paper/
> 发布日期：2025-02-25
> 原文作者：Jim Bugwadia（CNCF Policy WG、Nirmata）

---

## 核心要点

- CNCF Kubernetes Policy 工作组发布《Shift Down Security》白皮书，核心主张只有一条：把安全能力**下沉到平台层**（shift down），而不是在应用交付之后追加。
- 落地手段是 **Policy as Code**——用策略即代码拦截配置错误，并把安全关注点在全应用范围内自动化，而不是靠每个团队各自记住。
- 白皮书给出了「**哪些安全关注点可以搬进平台**」的实操性判断依据，并论证这种下沉能同时改善安全水位与开发者自助敏捷度。
- 两位工作组联合主席（Google Cloud 的 Poonam Lamba、PwC Canada 的 Glen Yu）明确把它定位为**软件供应链与合规的简化器**：安全内建在 Kubernetes 平台里，而不是叠加在平台之上。
- 白皮书全文托管在 `kubernetes/sig-security` 仓库的 `sig-security-docs/papers/shift-down/` 路径下，Policy WG 通过例会与 `#wg-policy` Slack 频道接受讨论。

## 导读

这是一篇发布公告，对象是 CNCF Kubernetes Policy 工作组刚发布的《Shift Down Security》白皮书。文章本身很短，价值在于用几段话把「shift down」这个提法的边界讲清楚：它不是又一个扫描工具，而是把安全职责从应用团队向平台团队做一次**职责迁移**，让平台在开发者提交代码之前就承担起防线。文中引用了两位联合主席的原话，分别从「内建 vs. 事后追加」和「安全是共担责任」两个角度解释为什么这件事值得做。读完之后你应该能判断：自己的平台团队现在的边界在哪，哪些安全关注点其实早就该被平台吸收掉。

---

CNCF Kubernetes Policy 工作组（WG）刚刚发布了 [Shift Down Security 白皮书](https://github.com/kubernetes/sig-security/blob/main/sig-security-docs/papers/shift-down/shift-down-security.md)，目的是让社区理解：组织如何借助云原生安全最佳实践来应对关键业务风险，并提升开发者生产力。

这份白皮书希望讲清一件事——平台工程团队如何采用 **Policy as Code** 这样的云原生技术，来防止配置错误，并把安全关注点在全应用范围内自动化。白皮书给出了实操层面的指引：哪些安全关注点可以搬进平台，以及这种下沉如何在改善安全的同时，把自助服务的敏捷度还给开发者。

> 💡 **译注**：为什么叫「shift down」而不是更常见的「shift left」？shift left 说的是**时间上**提前，在开发早期就测安全；shift down 说的是**层级上**下移，把安全能力沉到平台这层地基里。两者不冲突，但只有 shift down 能解决「开发者必须记住一堆安全规矩」的问题——正确的东西应该成为默认值，而不是一份需要背诵的检查清单。这也是白皮书强调 Policy as Code 的原因：策略只有变成平台里的可执行代码，才不需要依赖人的记性。

「Shift-down 安全对云原生安全至关重要。把安全直接内建进 Kubernetes 平台，而不是当作事后补丁，我们才能真正赋能开发者、运维和安全团队，强化软件供应链、简化合规，并构建更有韧性、更安全的云原生环境。」——[Poonam Lamba](https://www.linkedin.com/in/poonamlamba/)，CNCF Kubernetes Policy 工作组联合主席、Google Cloud 产品经理。

「Kubernetes 安全是共担责任，而『Shift-Down Security』是平台团队在地基上主动处置漏洞与配置错误的关键策略。把安全内建进你的云原生平台、而不只是叠加在它之上，就能既赋能开发者、又简化安全，同时提高敏捷度。」——[Glen Yu](https://www.linkedin.com/in/glenyu/)，CNCF Kubernetes Policy 工作组成员、PwC Canada 云与数据高级经理。

Kubernetes 的各个工作组是为了处理跨 SIG 的特定主题而组织的。[**Kubernetes Policy WG**](https://github.com/kubernetes/community/tree/master/wg-policy) 关注的是 Kubernetes 的策略实现、架构与最佳实践。

如果你想推进 Kubernetes 的策略管理，可以[**参加即将召开的会议**](https://github.com/kubernetes/community/tree/master/wg-policy#meetings)，或者在 [**Slack 频道**](https://kubernetes.slack.com/messages/wg-policy)给这个小组留言。Kubernetes Policy Management 白皮书可在 [**GitHub**](https://github.com/kubernetes/sig-security/blob/main/sig-security-docs/papers/shift-down/shift-down-security.md) 上获取。

## 总结

- **这是一次职责迁移，不是新工具**：shift down 把安全从「应用团队各自负责的检查项」变成「平台提供的默认能力」，衡量成功的指标是开发者**不需要额外动作**就获得安全基线。
- **Policy as Code 是唯一的可执行载体**：策略写在文档里靠人记，写进平台代码里才是强制的；白皮书谈的自动化，前提都是策略能被机器执行。
- **「哪些能下沉」有边界**：白皮书专门讨论了这个问题——不是所有安全关注点都适合搬进平台，判断标准与该关注点是否与业务逻辑耦合有关。
- **合规是最大受益方**：把控制点收到平台层后，合规证据的采集点从 N 个应用收敛为 1 个平台，审计成本随之下降。
- **想参与就从 WG 切入**：白皮书在 `kubernetes/sig-security` 仓库维护，讨论在 Kubernetes Policy WG 的例会与 `#wg-policy` 频道进行。

一句话概括：shift down 的赌注是——**安全的正确做法应该成为平台默认值，而不是开发者需要额外学习的一门功课**。
