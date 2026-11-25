# DevOps 备份实践：如何为 GitHub、GitLab、Bitbucket 或 Jira 数据制定备份策略

> 原文标题：DevOps backup use case: how to build a backup strategy for GitHub, GitLab, Bitbucket, or Jira data
> 原文链接：https://www.cncf.io/blog/2023/03/30/devops-backup-use-case-how-to-build-a-backup-strategy-for-github-gitlab-bitbucket-or-jira-data/
> 发布日期：2023-03-30
> 原文作者：Daria Kulikova（Xopero 软件撰稿人）

---

## 核心要点

- 逼出 DevOps 备份需求的是四类事故：**勒索软件、人为误删、Atlassian / GitHub / GitLab 的平台级宕机**，任何一类都会同时造成数据损失与财务损失。
- 云服务商只按**共享责任模型**备份「平台」（保证服务本身能在灾难中继续运行），账号内的仓库、元数据、Jira 工单必须由客户自己保护——这是最常见的认知盲区。
- GitHub / GitLab / Atlassian 的默认数据保留期普遍只有 **30 到 365 天**，无法满足 SOC 2、ISO 27001 这类合规要求，长期保留（保留到 5–6 年）才是合规的硬门槛。
- 要落地就要对齐 **3-2-1 原则**：至少 3 份副本、分布在 2 种存储、其中 1 份在异地；备份工具必须支持多存储目标才谈得上这条。
- 勒索软件防护的抓手是三个具体能力：传输中与静态数据加密（最好用自有密钥）、**WORM（一次写入多次读取）**存储、以及任意时间点的恢复。
- 备份能否救命只取决于「恢复」这一环：粒度恢复、时间点恢复、跨托管平台恢复（如 GitHub → Bitbucket）、恢复到新仓库或本地设备，四项缺一项都可能在事故现场卡住。

## 导读

这是一篇来自备份厂商 GitProtect.io 的实践指南，但它提出的问题值得每个平台团队自问：如果明天你的 GitHub 组织被误删、或者 Jira 整个站点不可用，你的 RPO 和 RTO 是多少？文章先给出四个必须备份的理由（丢数据、合规、韧性、业务连续性），再把一份合格的 DevOps 备份拆成五个可验收的能力项，最后对比「自建脚本」与「第三方工具」两条路的长期成本。读它的正确方式不是照抄结论，而是把它当一份验收清单：逐条对照你现在的方案，看哪一项其实没有。

---

勒索软件攻击、人为失误、Atlassian、GitHub 或 GitLab 的宕机——这些都会导致数据与财务损失。而遗憾的是，在当今这个节奏飞快的世界里，凭证丢失、数据泄露和数据丢失的新闻正变得司空见惯。

许多组织已经从 DevOps 转向 DevSecOps，因为他们明白源代码与 DevOps 工具的安全是第一优先级。不过，也有很多人还在考虑要不要建立安全策略。而 DevOps 数据备份，毫无疑问是这套策略的基础。

## 为什么需要 DevOps 备份？

先从一个简短的定义开始。按照 [GitProtect.io](https://gitprotect.io/) 专家的说法，DevOps 备份是指为公司关键 DevOps 数据创建自动化、加密副本的过程；这些数据包括托管在 GitLab、Bitbucket、GitHub 上的源代码与元数据，以及在 Jira 中管理的项目相关数据（涵盖 Jira Software、Jira Service Management 和 Jira Work Management）。一旦发生故障，你可以用它来保证 DevOps 团队的持续工作与项目管理。这里还有一份详尽的 [CI/CD 备份 DevOps 指南](https://gitprotect.io/ci-cd-guide.html)。

那么，DevOps 备份为什么重要？来看几点：

### 原因一：消除数据丢失

可能导致数据丢失的因素有很多，包括人为错误、软件与硬件故障、云服务宕机或其他意外事件、自然灾害以及网络攻击。因此，要消除数据丢失，你需要为 GitHub、GitLab、Bitbucket 中的仓库与元数据，或 Jira 中的项目相关数据准备一份备份。

GitProtect.io 的专家们准备了一份[关于 GitHub 相关最臭名昭著安全事件的终极回顾](https://gitprotect.io/blog/ultimate-review-of-github-related-fackups-in-2022/)，以及一份[Atlassian 宕机与漏洞的综合总结](https://gitprotect.io/blog/2022-in-a-nutshell-atlassian-outages-and-vulnerabilities/)。

### 原因二：保持对国际安全标准的合规

SOC 2、ISO 27001 这类安全标准，是为源代码构建一套完整 DevOps 备份策略的另一个理由。取决于你所在的行业与地区，你的公司可能需要遵守不同的数据保护法规与标准。而备份正是帮助你满足这些安全与法律要求的那项能力。

### 原因三：提升韧性

备份策略还能提升组织对潜在威胁的韧性，因为它让公司能够快速恢复并重启所有关键业务。DevOps 备份策略不只是技术问题——它关乎整个公司的成败。

### 原因四：保障业务连续性

最后，备份保障了业务连续性。DevOps 备份策略让公司可以安心交付，因为它知道所有关键的 GitHub、GitLab 或 Atlassian 数据在任何时候都可用，即使遇到意外宕机或任何系统故障，也能把这些中断的影响降到最低，让开发者不间断地工作、持续交付代码。

## 一份高效的 DevOps 备份应该包含什么？

在为组织构建备份策略时，你应该把导致数据丢失的所有因素与场景都考虑进去。应对灾难最好的方式，是在它真正发生之前就有预案。那么，我们来看看一份完整的 [GitLab 备份](https://gitprotect.io/gitlab.html)、[Bitbucket 备份](https://gitprotect.io/bitbucket.html)、[GitHub 备份](https://gitprotect.io/github.html)或 [Jira 备份](https://gitprotect.io/jira-backup.html)应当具备哪些能力，才能应对任何故障事件。

### 覆盖全部 DevOps 数据的自动备份

你在 Git 托管服务（GitLab、Bitbucket、GitHub）中保存的所有数据都需要备份，Jira 数据也一样——无论它是 Jira Software、Jira Service Management 还是 Jira Work Management。

这里值得提一下所有云服务商都遵循的[共享责任模型](https://gitprotect.io/blog/github-shared-responsibility-model-and-source-code-protection/)概念。按照这个模型，服务商负责**整个平台**的备份（让服务在灾难发生时能平稳运行），而客户应当负责自己的 GitHub、Atlassian 与 GitLab 环境，以及在**账号级别**保护其数据。

{{< figure src="/images/posts/cncf/355-devops-backup-use-case-how-to-build-a-backup-strategy-for-github-gitlab-bitbucket-or-jira-data/02-shared-responsibility.svg"
    caption="共享责任模型划出的边界：服务商备份的是平台本身，账号里的仓库、元数据与项目数据仍属于客户的备份责任。" >}}

因此，你的 DevOps 备份不仅要包含仓库，还要包含对源代码开发、协作效率与沟通至关重要的元数据。

同时，为了让 DevOps 团队的日子更轻松、更高效，你应该考虑备份的自动化。这样一来，DevOps 团队就能专注于核心职责并创造增长，而不是去维护备份脚本——那在长期来看既不可靠，也昂贵。

### 长期保留以满足合规要求

GitHub、GitLab 或 Atlassian 的默认数据保留期通常只有 30 到 365 天。但就安全与合规要求而言，这远远不够。

有时你会在确信不再需要的情况下主动删除 DevOps 数据，也可能是不小心删掉、当时并没太在意。而过了一段时间你才发现，自己需要那份五六年前删掉的数据。原因可能各不相同——为了追踪变更、为了定位某个错误，或者为了在项目创建早期阶段调整它。所以，长期保留让你有可能对一份真正「古老」的副本做时间点恢复，并允许你按需保留任意长的副本。

> 💡 **译注**：为什么「保留期」会成为独立的验收项？因为合规审计（SOC 2、ISO 27001）问的不是「你有没有备份」，而是「你能否证明某个历史时点的状态」。平台默认只保留 30–365 天，一旦超过这个窗口，事故就无法重建；而勒索软件攻击的常见手法正是先潜伏数周再加密，等你发现时短期备份可能已经被污染。所以保留期与恢复点必须组合起来设计。

### 多存储兼容以满足 3-2-1 备份原则

要让重要数据能抵御任何故障事件，你应该考虑 3-2-1 备份原则。按这条原则，你至少要有三份副本，分布在不少于 2 个不同的存储实例上，其中一份应在异地。这样，即使你无法访问其中一个存储实例，也总有机会从存放数据的另一个存储中启动恢复。

{{< figure src="/images/posts/cncf/355-devops-backup-use-case-how-to-build-a-backup-strategy-for-github-gitlab-bitbucket-or-jira-data/01-321-rule.svg"
    caption="3-2-1 原则落到 DevOps 数据上：同一份仓库与元数据产生三份副本，分处两种存储介质，且至少一份在异地。" >}}

正因如此，「能把数据备份到多个位置」这项能力将来会帮到你。所以，多存储兼容是数据备份策略中一个重要方面。

### 恢复与灾难恢复，实现任意时间点的数据可访问

显然，任何备份策略的主要目标都是数据在任意时间点的可用性与可访问性。因此，你的 DevOps 备份应当能预见任何数据丢失事件，并让你尽快恢复关键数据，且不中断工作流，避免数据与财务损失。

仓库与选定元数据的粒度恢复、时间点恢复、跨托管服务的恢复（比如从 GitHub 恢复到 Bitbucket）、恢复到同一个或新的仓库、或恢复到本地设备——这些都是你的备份应当满足的[恢复与灾难恢复能力](https://gitprotect.io/blog/github-restore-and-github-disaster-recovery-scenarios-and-use-cases/)。

### 勒索软件防护，强化你的 DevSecOps

勒索软件与威胁行为者的攻击，已经成为 CTO 和安全负责人讨论中的主要关切之一。显然，他们都在寻找保护公司数据（包括凭证与关键数据）的最佳方式。不过要记住：备份是抵御勒索软件攻击的最后一道防线。

所以，在构建 DevOps 备份策略时，你应当确保它是[防勒索软件的](https://gitprotect.io/use-cases/ransomware.html)。你的备份应允许在传输中与静态存储时加密数据，最好使用你自己的加密密钥，从而提升数据被任何恶意行为者读取的难度。存放数据的存储应当符合 WORM 规范，确保即使勒索软件盯上了你的副本，威胁行为者也无法在存储中扩散勒索软件。这样你就能在不中断业务连续性的前提下，从任意时间点恢复所有关键数据。

## 结语：留点思考的素材

为公司及其 DevOps 团队构建一套可靠的 DevOps 备份策略，可能是件很累人的事。乍看之下它似乎很划算，但长期来看会变得非常耗时且低效，因为它会让 DevOps 从核心职责上分心，拖慢开发进程。

另一种选择是第三方 DevOps 备份工具，比如 [GitProtect.io](http://gitprotect.io)，它可以方便地与各类 DevOps 工具集成，自动执行 [GitHub](https://github.com/marketplace/gitprotect-io)、[Atlassian](https://marketplace.atlassian.com/search?query=gitprotect) 与 [GitLab 备份](https://gitprotect.io/gitlab.html)。这样一来，你就把 GitLab、Bitbucket、GitHub 或 Jira 数据备份执行的全部责任交给专业的 DevOps 备份软件。你只需监控备份的执行情况——这很轻松，因为这类备份软件提供集中监控、邮件与 Slack 通知、高级审计日志和 SLA 报告。

如何构建自己的备份策略——是创建手动备份并跟踪其执行情况，还是把数据保护托付给第三方备份工具——由公司领导者决定；但有一点是确定的：备份策略应当让公司随时能访问其关键资源，并消除数据丢失。

想要扩充知识、[提升 DevOps 备份技能](https://gitprotect.io/blog/top-2022-resources-devops-backup/)，可以看看 GitProtect.io 专家们整理的重点资源清单。

重要链接：

[GitHub 备份最佳实践](https://gitprotect.io/blog/github-backup-best-practices/)

[GitLab 备份最佳实践](https://gitprotect.io/blog/gitlab-backup-best-practices/)

[Bitbucket 备份最佳实践](https://gitprotect.io/blog/bitbucket-backup-best-practices/)

[Jira 备份最佳实践](https://gitprotect.io/blog/jira-backup-best-practices/)

[CI/CD 备份 DevOps 指南](https://gitprotect.io/ci-cd-guide.html)

---

## 总结

- **先纠正一个误解**：云平台不自带「你的数据」的备份。共享责任模型只保证平台自身可从灾难中恢复，仓库、Issue、Jira 工单的副本是你的责任。
- **合规看的是可证明的历史状态**：默认 30–365 天的保留窗口不足以支撑审计与长周期事故重建，保留期要按「最坏情况下多久之后才发现问题」来定，而不是按默认值。
- **3-2-1 是结构约束，不是口号**：三份副本、两种存储、一份异地。选备份工具时先看它能不能写到第二个存储目标——不支持多目标的方案天然无法满足这条。
- **勒索软件场景下，备份本身也是攻击面**：加密要用自有密钥，存储要 WORM。否则攻击者只要先污染备份、再加密生产环境，你就同时失去数据和退路。
- **恢复能力必须逐项验收**：粒度恢复、时间点恢复、跨平台恢复、恢复到新仓库或本地，四项都是在事故现场才会被检验的能力，最好在平时就演练一次。
- **自动化是成本问题而非技术问题**：自维护脚本短期看似省钱，但它持续占用 DevOps 的注意力；把备份变成一项受监控、有 SLA 报告的服务，才可能长期可靠。
