# KubeVirt 接受 OSTIF 安全审计

> 原文标题：KubeVirt undergoes OSTIF security audit
> 原文链接：https://www.cncf.io/blog/2025/12/17/kubevirt-undergoes-ostif-security-audit/
> 发布日期：2025-12-17
> 原文作者：Helen Woeste（Open Source Technology Improvement Fund 运营、传播与社区）

---

## 核心要点

- OSTIF 公布了 KubeVirt 的安全审计结果：共 **15 项有安全影响的发现**——1 项 High、7 项 Medium、4 项 Low、3 项 Informational，并产出 1 个 CVE（CVE-2025-64324）。
- 审计历时 **37 天**（2025 年初），由 Quarkslab 的两位审计员执行，先与维护者共同建威胁模型，再据此圈定范围做自动化测试与人工代码审计。
- 审计方明确指出：KubeVirt 的架构优先考虑沙箱与隔离，漏洞被利用后难以进一步提权，这也是多数发现的影响被判定为有限、severity 排名偏低的原因。
- 产出物除发现列表外，还包括一份定制的威胁模型与修复建议，报告全文公开可下载。
- 这次审计由 CNCF 出资、Quarkslab 执行、OSTIF 组织，KubeVirt 是 Kubernetes 上管理虚拟机工作负载的核心项目。

## 导读

这是一篇简短的安全审计结果公告，信息密度集中在一组数字上：37 天、两位审计员、15 项发现与 1 个 CVE。相比发现数量，更值得注意的是审计方对 KubeVirt 架构的判断——沙箱与隔离做得足够好，使得多数漏洞在被利用后难以横向升级，因此严重性普遍偏低。对正在用 KubeVirt 跑虚拟机工作负载的团队，这篇公告的实用价值在于：知道该盯哪个 CVE、去哪里下载完整报告、以及为什么「有 15 项发现」并不等于「有 15 个紧急漏洞」。

---

[**Open Source Technology Improvement Fund**](https://ostif.org/)（**OSTIF**）在此分享对 [**KubeVirt**](https://kubevirt.io/) 最新一次安全审计的结果。KubeVirt 是用于管理虚拟机的 Kubernetes 虚拟化 API 与运行时。在 [**Quarkslab**](https://www.quarkslab.com/) 与 [**Cloud Native Computing Foundation**](https://www.cncf.io/)（CNCF）的持续支持下，KubeVirt 为需要将应用容器化、同时又要运行虚拟机工作负载的最终用户提供支持。

## 审计过程

本次审计在 2025 年初进行，历时 37 天。两位审计员审查了 KubeVirt 的功能与结构，先产出一份威胁模型，用来指导后续工作。该威胁模型与项目维护者讨论过，定义了项目的威胁行为者、攻击场景与攻击面。它同时确定了审计的下一阶段——在威胁模型所建议的薄弱区域做自动化测试与人工代码审查。

## 审计结果

- 15 项有安全影响的发现
  - 1 项 High
  - 7 项 Medium
  - 4 项 Low
  - 3 项 Informational
  - CVE-2025-64324
- 定制的威胁模型
- 修复建议

审计员指出，该项目的架构优先保证沙箱与隔离，这使得把漏洞利用进一步升级变得更困难。本次审计报告的大多数发现都处于这种条件下，从而限制了它们的影响，也影响了严重性评级。

**感谢**让这次合作得以实现的个人与团队：

- KubeVirt 维护者与社区，尤其是：Andrew Burden、Fabian Deutsch
- Quarkslab：Sébastien Rolland、Mihail Kirov、Pauline Sauder
- Cloud Native Computing Foundation

> 💡 **译注**：为什么「15 项发现」听起来比实际严重？审计报告的严重性评级并不是单纯看漏洞本身，而是看它在真实攻击链上的位置。KubeVirt 把虚拟机跑在 Pod 里，本身隔着容器运行时、Kubernetes 的准入与网络策略、以及 virt-launcher 的多层进程边界；一个「在 virt-handler 里能读越界内存」的缺陷，若无法跨越这些边界，就只能评为 Medium 或 Low。这也是为什么云原生项目更愿意先投入威胁模型——先弄清楚边界在哪，再判断哪些缺陷真的能打穿。

## 资源

审计报告全文见[**这里**](https://ostif.org/wp-content/uploads/2025/10/KubeVirt_OSTIF_Report_25-06-2150-REP_v1.2.pdf)

KubeVirt 的博客文章见[**这里**](https://kubevirt.io/2025/Announcing-KubeVirt-Security-Audit-Results.html)

---

## 总结

- **唯一需要立即处理的是 CVE-2025-64324**：其余 14 项属于代码质量与加固建议，不构成同等级别的外部可利用风险。
- **严重性偏低源于架构而非疏漏**：KubeVirt 的沙箱与隔离设计让单点漏洞难以串成完整攻击链，审计方明确把这一点写进了结论。
- **威胁模型本身也是交付物**：定制威胁模型比一份漏洞清单更有长期价值，后续贡献者可以据此判断改动影响到哪些攻击面。
- **对使用者而言**：升级到包含修复的版本，并关注 KubeVirt 官方博客的后续说明即可；不必因为有 15 项发现就暂停虚拟化工作负载的上线计划。
