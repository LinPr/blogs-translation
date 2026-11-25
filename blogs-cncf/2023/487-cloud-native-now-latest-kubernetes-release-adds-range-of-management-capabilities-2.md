# Cloud Native Now：“最新 Kubernetes 版本带来一系列管理能力”

> 原文标题：Cloud Native Now: “Latest Kubernetes Release Adds Range of Management Capabilities”
> 原文链接：https://www.cncf.io/blog/2023/08/16/cloud-native-now-latest-kubernetes-release-adds-range-of-management-capabilities-2/
> 发布日期：2023-08-16

---

## 核心要点

- Kubernetes 发布 1.28 版本更新，新增一批能力。
- 其中最受关注的一项提案是引入一种轻量级的通用表达式语言（CEL），用于校验通过 API 创建的自定义资源（custom resources）。
- 这条消息是 CNCF 对 Cloud Native Now 报道的转述，原文只给出一段摘要，没有展开提案细节。
- 关注点在于「校验逻辑下沉到 API server」这一方向：CEL 若成为 CRD 校验的表达方式，就不必为每条校验规则单独跑一个 webhook。

## 导读

这是一条新闻转述：Kubernetes 1.28 带来一批管理类能力，CNCF 特别点出其中一项——用轻量级的通用表达式语言（CEL）来校验通过 API 创建的自定义资源。原文篇幅很短，只交代了方向，没有给出提案编号、生效阶段或具体字段。这篇译文照实译出这段摘要，并补一条译注解释「为什么用 CEL 做校验」这件事在工程上意味着什么，方便你判断该不该跟进。至于 1.28 的完整变更清单，仍需以官方发布说明为准。

---

Kubernetes 的技术监督委员会（TOC）发布了平台的 1.28 更新，新增了多项能力，其中包括一项提案：创建一种轻量级的通用表达式语言（common expression language，CEL），用于校验通过应用程序编程接口（API）创建的自定义资源。

> 💡 **译注**：为什么「校验自定义资源」值得单独提一句？在 CEL 之前，CRD 的自校验基本只有两条路：写 OpenAPI schema（只能表达结构约束，表达不了「字段 A 与字段 B 不能同时为空」这类跨字段逻辑），或者部署一个 validating admission webhook（能写任意逻辑，但每条规则都要多一个网络跳、一个可用性依赖，还要自己管证书与超时）。把校验表达式放进 CRD 定义里，等于把「跨字段、可枚举的逻辑校验」放回 API server 进程内执行——省掉那一次 webhook 往返和它带来的失败模式。代价是表达式语言必须是纯函数、可终止、有执行成本上限，这也解释了为什么强调「轻量级」。

---

## 总结

- **事实层面**：Kubernetes 1.28 已发布更新，方向之一是让 CEL 承担自定义资源的校验职责。
- **信息边界**：这条消息是新闻摘要，未给出提案编号、所处阶段（alpha/beta/GA）与具体 API 字段，做技术选型前不要把它当作已可用能力。
- **工程含义**：校验从「外部 webhook」向「API server 内置表达式」迁移，减少的是调用链长度与运维依赖，不是校验能力本身。
- **跟进方式**：以 Kubernetes 1.28 官方发布说明与该 KEP 的当前状态为准，尤其确认你的集群版本是否默认开启。
- 一句话：这条新闻的价值不在于「1.28 加了什么」，而在于它标出了 CRD 校验正从 webhook 走向进程内表达式的趋势。
