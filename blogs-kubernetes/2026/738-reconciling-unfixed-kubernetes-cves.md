# 厘清历史：修正未修复 Kubernetes CVE 的记录

> 原文标题：Reconciling the Past: Correcting Records for Unfixed Kubernetes CVEs
> 原文链接：https://kubernetes.io/blog/2026/05/26/reconciling-unfixed-kubernetes-cves/
> 发布日期：2026-05-26
> 原文作者：Pushkar Joglekar（Broadcom / SIG Security）、Tabitha Sable（Datadog / K8s Security Response Committee / SIG Security）

---

## 核心要点

- Kubernetes SRC 在 **2026 年 6 月 1 日**修正了 `CVE-2020-8554`、`CVE-2020-8561`、`CVE-2020-8562`、`CVE-2021-25740` 的记录，把这些「按设计不修」的问题从「有修复版本」改为「影响所有版本」。
- 起因是生成官方 OSV 文件时发现旧记录不准确：几个从未修复的问题被错误地标上了 *fixed version*，导致扫描器产生**假阴性**。
- **CVE-2020-8561**（4.1 Medium）：kube-apiserver 会跟随 admission webhook 的 HTTP 重定向，可被用来打内网。缓解：`--v` 小于 10 且 `--profiling=false`。
- **CVE-2020-8562**（3.1 Low）：proxy 的 DNS TOCTOU 竞态可绕过 IP 限制。缓解：在控制平面节点上部署 dnsmasq 之类的本地缓存解析器并设置 `min-cache-ttl`。
- **CVE-2021-25740**（3.1 Low）：Endpoints/EndpointSlice 允许手工指定 IP，可把 LoadBalancer/Ingress 指向其他命名空间的后端。缓解：收紧这两个资源的写权限，并审计 `system:aggregate-to-edit`。
- 修正后这些 CVE 会**开始出现在扫描结果里**，这不是新增漏洞，而是旧记录终于说了实话。

## 导读

漏洞库里最危险的不是「有漏洞」，而是「有漏洞但记录说已修复」。Kubernetes 在生成官方 OSV 数据时发现，几个多年来一直未修复的设计取舍类问题，CVE 记录里却带着修复版本号——扫描器据此判定「你的版本没问题」，于是假阴性悄悄传播。本文交代了修正的时间点、逐个分析三个未修复问题的技术机理与缓解措施，并解释了为什么这些问题在代码层面修不了。对运维人员的实际影响是：6 月 1 日之后，你的扫描器可能会报出一些它以前不报的东西。

---

Kubernetes 项目依靠透明来赋能集群管理员和安全研究人员。其中一个重要方式是向 Common Vulnerabilities and Exposures（CVE）数据库发布 CVE 记录。在持续完善官方 [Kubernetes CVE Feed](/docs/reference/issues-security/official-cve-feed/) 的过程中，我们发现了一些不一致之处：少数较早期、未修复问题的 CVE 记录，错误地包含了 *fixed version*（修复版本）字段。

Kubernetes 安全响应委员会（Security Response Committee，SRC）已于 2026 年 6 月 1 日修正受影响的 CVE 记录。这可能导致漏洞扫描器在这些漏洞此前未被检出的地方现在将其检出。

为减少困惑，本文对在往年披露但至今未修复的三个漏洞提供技术说明：**CVE-2020-8561**、**CVE-2020-8562** 和 **CVE-2021-25740**。

## 为什么现在更新这些记录

虽然这些漏洞已公开多年，但近期为生成官方 Open Source Vulnerabilities（OSV）文件所做的工作暴露出：它们对应的 CVE 记录并未准确反映其状态。具体来说，部分记录暗示存在一个 *fixed* 版本，而现实中这些问题属于架构层面的设计取舍，不破坏 Kubernetes 基本功能就无法在代码中彻底修复。

修正这些记录对社区至关重要，原因在于：

- **自动化保真度**：现代漏洞扫描器依赖精确的版本范围。不准确的 *fixed* 标记会导致假阴性，让用户产生虚假的安全感。
- **风险记录**：通过正式把它们标记为 *unfixed*，我们确保平台提供方和管理员清楚知道持续需要通过管理手段做缓解。

为完整起见，还应提到 [CVE-2020-8554](https://www.cve.org/cverecord?id=CVE-2020-8554) 是一个未修复的 CVE，其记录是正确的——已说明影响所有版本。该记录也将被更新为使用更标准化的版本号格式。

## 未修复架构风险的技术分析

以下漏洞不会被 Kubernetes 项目修复。GitHub issue 仍是了解这些缺陷技术机理的最佳参考。

三个问题的共同结构是：攻击者能控制的只是**配置里的某个地址或主机名**，而 Kubernetes 必须按这个地址去通信——限制它就等于禁用合法用法：

{{< figure src="/images/posts/kubernetes/738-reconciling-unfixed-kubernetes-cves/01-three-vectors.svg" caption="三个 CVE 的利用面都收束到「被信任但可被改写的地址」：webhook URL、待解析的主机名、Endpoints 里的 IP。" >}}

### [CVE-2020-8561](https://github.com/kubernetes/kubernetes/issues/104720)：kube-apiserver 中的 webhook 重定向

- **严重程度**：Medium（4.1）。
- **问题**：kube-apiserver 在与 admission webhook 通信时会跟随 HTTP 重定向。有能力配置 AdmissionWebhookConfiguration 的行为者，可以把 API server 的请求重定向到内部私有网络。
- **为何未修复**：限制该行为需要破坏许多正当集成所依赖的标准 HTTP 客户端行为。
- **缓解措施**：把 API server 日志级别设为小于 10（防止记录响应体），并关闭动态 profiling（`--profiling=false`），以防止未经授权的日志级别变更。

### [CVE-2020-8562](https://github.com/kubernetes/kubernetes/issues/101493)：通过 DNS TOCTOU 绕过代理

- **严重程度**：Low（3.1）。
- **问题**：API server 代理中一处 Time-of-Check to Time-of-Use（TOCTOU）竞态条件，允许用户绕过 IP 限制。系统会做一次 DNS 检查来验证某个 IP，随后为实际连接做第二次解析，攻击者可以操纵这个间隔。
- **为何未修复**：修复它需要以钉住已解析 IP 的方式实现，而这会破坏复杂的 split-horizon DNS 或动态 IP 环境。
- **缓解措施**：为 API server 使用本地 DNS 缓存服务器（如 dnsmasq），并设置 `min-cache-ttl`，强制在检查与实际连接之间返回一致的响应。

### [CVE-2021-25740](https://github.com/kubernetes/kubernetes/issues/103675)：通过 Endpoints 跨命名空间转发

- **严重程度**：Low（3.1）。
- **问题**：Endpoints 与 EndpointSlice API 对象的设计缺陷，允许用户手工指定 IP 地址，从而把 LoadBalancer 或 Ingress 指向其他命名空间的后端。
- **为何未修复**：这是 Endpoints API 的一项基本能力，许多网络工具与 operator 依赖它。
- **缓解措施**：限制对 Endpoints（legacy）与 EndpointSlices 的写权限。自 Kubernetes 1.22 起，Kubernetes RBAC 授权模式不再把这两项权限包含在默认的 *edit* 和 *admin* ClusterRole 中。该移除仅适用于使用 Kubernetes v1.22 创建的集群；对于从更旧版本升级来的集群，管理员应手工审计并调和 `system:aggregate-to-edit` ClusterRole。

> 💡 **译注**：为什么「修不了」不等于「不严重」？这三个问题的共同点是：它们的可利用性来自 Kubernetes 的**开放设计**——API server 要能访问任意外部 webhook、代理要能解析任意主机名、Endpoints 要能指向任意 IP。任何「修复」都等于把合法的使用场景一起禁掉，代价由所有用户承担，收益只给少数被攻击者。因此社区的取舍是：代码保持原样，把约束交还给管理员（日志级别、DNS 解析器、RBAC 边界），并如实记录下来。这也是为什么 CVE 记录里的 *unfixed* 字段如此重要——它把「需要你自己配」这件事变成了机器可读的事实。

#### 注意：

2026 年 6 月 1 日，这些 CVE 记录已被更新，以正确反映所有版本均受影响这一事实。你可能会看到它们开始出现在漏洞扫描结果中。

## 管理员必须采取的行动

Kubernetes 项目推荐采用 *secure by configuration*（配置即安全）的方式来管理这些持续存在的风险：

| 漏洞 | 行动项 | 严重程度评分（评级） | 命令 / 配置 |
| --- | --- | --- | --- |
| **CVE-2020-8561** | 限制日志详细级别 | 4.1（Medium） | 确保 `--v` 设为 `< 10` 且 `--profiling=false`。 |
| **CVE-2020-8562** | 强制 DNS 一致性 | 3.1（Low） | 在控制平面节点上部署 dnsmasq 或类似的缓存解析器。 |
| **CVE-2021-25740** | 加固 RBAC | 3.1（Low） | 用 `kubectl auth reconcile` 从宽泛角色中移除 Endpoints 写权限。 |

针对 CVE-2021-25740 的 RBAC 行动适用于使用 RBAC 授权模式的集群，这也是用标准 Kubernetes 工具创建的集群的默认模式。管理员应独立地在非生产环境中测试并验证这些配置，结合自身特定的威胁模型与风险容忍度评估这些架构风险。

## 结论：以透明换取成熟

调和这些记录的努力是一个安全生态走向成熟的标志。通过摆脱「只谈补丁」的思维、如实记录架构债务，Kubernetes 项目为社区提供了保护现代云原生基础设施所需的高保真数据。

我们感谢发现这些风险的安全研究人员——QiQi Xu、Javier Provecho 以及其他贡献者，也感谢持续改进我们官方 feed 的 SIG Security Tooling 贡献者。特别感谢 Rory McCune 通过他的博客文章分享这些 CVE 的相关信息。

*更新 2026/06/01：今天，Kubernetes SRC 已更新 CVE-2020-8554、CVE-2020-8561、CVE-2020-8562 和 CVE-2021-25740 的 CVE 记录。*

---

## 总结

- **这是一次数据修正，不是新披露**：四个 CVE 的漏洞事实没变，变的是记录里「影响版本」和「修复版本」两个字段的准确性。
- **扫描器的行为会变**：6 月 1 日后这些条目会开始命中，属于预期内变化。提前在工单系统里标注，能省掉一轮「为什么突然报出新漏洞」的排查。
- **三条缓解措施都是配置项**：`--v < 10` 加 `--profiling=false`、控制平面本地 DNS 缓存、收窄 Endpoints/EndpointSlices 写权限——不需要升级版本就能落地。
- **RBAC 那条要区分集群来源**：1.22 及之后新建的集群默认已经收紧；从旧版本升级来的集群必须手工审计 `system:aggregate-to-edit`，否则默认角色仍然带着写 Endpoints 的权限。
- **`kubectl auth reconcile` 是对账工具**：它能发现并修掉聚合角色与规则之间的漂移，适合放进升级后的检查清单。
- 一句话：把「修不了的漏洞」如实标注，比给它们编一个修复版本号更有价值。
