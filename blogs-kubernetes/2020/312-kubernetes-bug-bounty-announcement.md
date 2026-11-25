# Kubernetes 漏洞赏金计划正式启动

> 原文标题：Announcing the Kubernetes bug bounty program
> 原文链接：https://kubernetes.io/blog/2020/01/14/kubernetes-bug-bounty-announcement/
> 发布日期：2020-01-14
> 原文作者：Maya Kaczorowski、Tim Allclair（Google），代表 Kubernetes Product Security Committee

---

## 核心要点

- Kubernetes Product Security Committee 在 CNCF 资助下上线了漏洞赏金计划，托管在 HackerOne，奖励发现 Kubernetes 安全漏洞的研究者。
- 范围覆盖 <https://github.com/kubernetes> 下的代码，以及 CI、发布流程与文档产物；重点包括集群攻击面——提权、认证缺陷、kubelet 或 API server 上的远程代码执行、信息泄露、非预期的权限变更，乃至供应链（commit 权限、发布未授权产物）。
- 社区管理工具（邮件列表、Slack）不在范围内；容器逃逸、Linux 内核漏洞以及 etcd 等依赖也排除在外，应报给对应责任方。
- 唯一的流程变化是**初步 triage 由 HackerOne 承担**：只有通过初筛的合法报告才会进入 Kubernetes 安全专家手里，后续的修复开发、私有 patch 与安全版本发布仍由 Product Security Committee 负责。
- 从最初的提案到开放给所有研究者，历时近两年；期间计划已私密运行数月，HackerOne 的 triage 团队还集体通过了 CKA 认证。
- 不想走赏金计划也可以照旧把问题发到 security@kubernetes.io。

## 导读

在最近一次第三方安全审计告一段落之后，2020 年 1 月 Kubernetes 补上了「收漏洞」这一环的激励机制。这篇公告回答三个问题：为什么一个开源基础设施项目要做赏金、范围划在哪里、以及赏金进来之后原有的漏洞响应流程改了什么。结论是范围划得很大（连供应链都算），但流程只改了一处——把初筛外包给 HackerOne，好让有限的安全专家只处理真问题。对做 Kubernetes 安全研究或运维的人来说，这篇文章同时是一份「从哪儿开始挖」的资源清单。

---

今天，[Kubernetes Product Security Committee](https://github.com/kubernetes/community/tree/master/committee-product-security) 在 [CNCF](https://www.cncf.io/) 资助下启动了一个[新的漏洞赏金计划](https://hackerone.com/kubernetes)，用来奖励那些在 Kubernetes 中发现安全漏洞的研究者。

> 💡 **译注**：漏洞赏金（bug bounty）在这里的作用不只是「发钱」：它把散落在社区里的零散报告变成一个可追踪、有初筛、有响应时限的通道。之所以要做这件事，是因为安全研究者默认会优先把发现交给能给出回应的对象——没有一个明确的收件方，问题往往不是被修掉，而是被发到 Twitter 上。

## 搭建一个新的赏金计划

我们尽量透明地把这个赏金计划搭起来：[最初的提案](https://docs.google.com/document/d/1dvlQsOGODhY3blKpjTg6UXzRdPzv5y8V55RD_Pbo7ag/edit#heading=h.7t1efwpev42p)、[供应商评估](https://github.com/kubernetes/kubernetes/issues/73079)，以及[范围内的组件工作草案](https://github.com/kubernetes/community/blob/master/contributors/guide/bug-bounty.md)。在选定并接入赏金平台供应商 [HackerOne](https://www.hackerone.com/) 之后，这些文档根据 HackerOne 的反馈以及最近一次 [Kubernetes 安全审计](https://github.com/kubernetes/community/blob/master/wg-security-audit/findings/Kubernetes%20Final%20Report.pdf)中的发现做了进一步完善。赏金计划此前已经私密运行了好几个月，由受邀研究者提交 bug、帮我们测试 triage 流程。距最初提案将近两年，这个计划现在准备好向所有安全研究者开放了。

令人兴奋的是这件事本身很少见：一个面向开源基础设施工具的漏洞赏金。开源赏金计划是有的，比如 [Internet Bug Bounty](https://internetbugbounty.org/)，但它主要覆盖那些在各环境里稳定部署的核心组件；多数赏金仍然是给托管 Web 应用的。事实上，Kubernetes 有超过 [100 个认证发行版](https://www.cncf.io/certification/kcsp/)，赏金计划必须适用于驱动所有这些发行版的那份 Kubernetes 代码。到目前为止最耗时的挑战，是确保计划供应商（HackerOne）及其做一线 triage 的研究者理解 Kubernetes，并且有能力方便地验证一份被报告 bug 是否成立。作为启动流程的一部分，HackerOne 让他们的团队通过了 [Certified Kubernetes Administrator](https://www.cncf.io/certification/cka/)（CKA）考试。

## 范围里有什么

赏金范围覆盖 GitHub 上 Kubernetes 主要组织下的代码，以及持续集成、发布和文档产物。基本上，你能想到的「核心」Kubernetes 内容——凡在 <https://github.com/kubernetes> 之下的——都在范围内。我们尤其关注集群攻击，比如提权、认证缺陷，以及 kubelet 或 API server 中的远程代码执行。任何关于工作负载的信息泄露，或者非预期的权限变更，也同样在关注之列。跳出集群管理员的视角，我们也鼓励你看看 Kubernetes 供应链，包括构建与发布流程——任何能导致对 commit 的非授权访问、或能发布未授权产物的路径。

需要注意的是，社区管理类工具不在范围内，比如 Kubernetes 的邮件列表或 Slack 频道。容器逃逸、针对 Linux 内核的攻击，以及其他依赖（比如 etcd），同样不在范围内，应报给对应的责任方。不过，任何 Kubernetes 漏洞即使不在赏金范围内，我们也希望能被[私密地披露](https://kubernetes.io/docs/reference/issues-security/security/#report-a-vulnerability)给 Kubernetes Product Security Committee。完整范围见[计划的报告页面](https://hackerone.com/kubernetes)。

## Kubernetes 如何处理漏洞与披露

Kubernetes 的 [Product Security Committee](https://github.com/kubernetes/community/tree/master/committee-product-security) 由一群以安全为焦点的维护者组成，负责接收并响应 Kubernetes 安全问题的报告。这遵循已文档化的[安全漏洞响应流程](https://kubernetes.io/docs/reference/issues-security/security/)，其中包括初步 triage、影响评估、生成并推出修复。

有了赏金计划后，初步 triage 和初步评估由赏金供应商承担——也就是 HackerOne——这样我们能把有限的 Kubernetes 安全专家资源更好地用在只处理有效报告上。这个流程里其他部分没有变化：Product Security Committee 仍将继续开发修复、构建私有 patch、协调特殊的安全版本发布。带有安全补丁的新版本会在 [kubernetes-security-announce@googlegroups.com](https://groups.google.com/forum/#!forum/kubernetes-security-announce) 上公告。

如果你想报告 bug，并不一定要走赏金计划——你仍然可以按[现有流程](https://kubernetes.io/docs/reference/issues-security/security/#report-a-vulnerability)把发现报告到 [security@kubernetes.io](mailto:security@kubernetes.io)。

## 开始参与

就像很多组织通过雇佣开发者来支持开源一样，直接支付赏金也是对安全研究者的支持。这个赏金计划是 Kubernetes 建立自己的安全研究者社区、并回报他们辛勤工作的关键一步。

如果你是安全研究者、刚接触 Kubernetes，可以从这些资源入手学习并开始挖洞：

- **加固指南**
  - Kubernetes.io：<https://kubernetes.io/docs/tasks/administer-cluster/securing-a-cluster/>
- **框架**
  - CIS benchmarks：<https://www.cisecurity.org/benchmark/kubernetes/>
  - NIST 800-190：<https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf>
- **演讲**
  - The Devil in the Details: Kubernetes' First Security Assessment（KubeCon NA 2019）：<https://www.youtube.com/watch?v=vknE5XEa_Do>
  - Crafty Requests: Deep Dive into Kubernetes CVE-2018-1002105（KubeCon EU 2019）：<https://www.youtube.com/watch?v=VjSJqc13PNk>
  - A Hacker's Guide to Kubernetes and the Cloud（KubeCon EU 2018）：<https://www.youtube.com/watch?v=dxKpCO2dAy8>
  - Shipping in pirate-infested waters（KubeCon NA 2017）：<https://www.youtube.com/watch?v=ohTq0no0ZVU>
  - Hacking and Hardening Kubernetes clusters by example（KubeCon NA 2017）：<https://www.youtube.com/watch?v=vTgQLzeBfRU>

如果你发现了问题，请通过 Kubernetes 漏洞赏金 <https://hackerone.com/kubernetes> 报告安全 bug。

---

## 总结

- **范围的关键判断标准是「能不能影响所有发行版」**：正因为有 100 多个认证发行版，赏金必须落在共同的那份 upstream 代码上，而不是某个厂商的打包层或托管服务。
- **流程只改了一处，但改在了瓶颈上**：初筛外包给 HackerOne 之所以重要，是因为开源项目的安全专家是最稀缺资源，让他们只处理已验证的报告比扩大团队更现实。
- **供应链被明确纳入范围**：构建与发布流程、commit 权限、未授权产物的发布能力都算——这意味着攻击面不止运行时，还包括「代码是怎么变成你下载的那个二进制」。
- **边界要记清**：容器逃逸、内核漏洞、etcd 这类依赖，以及邮件列表/Slack 等社区工具，都不在赏金范围内，但私密披露通道仍然对它们开放。
- **两个入口并存**：走 HackerOne 拿赏金，或直接发 security@kubernetes.io 走传统流程，后者不会因为赏金计划而失效。
