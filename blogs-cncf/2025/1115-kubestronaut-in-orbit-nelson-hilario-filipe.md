# 轨道上的 Kubestronaut：Nelson Hilario Filipe

> 原文标题：Kubestronaut in Orbit: Nelson Hilario Filipe
> 原文链接：https://www.cncf.io/blog/2025/02/11/kubestronaut-in-orbit-nelson-hilario-filipe/
> 发布日期：2025-02-11

---

## 核心要点

- Nelson Hilario Filipe 是 DevSecOps 工程师，也是**莫桑比克的第一位 Kubestronaut**。
- 他的第一个云原生项目是重建所在公司的本地 OpenShift 集群。
- 日常主要使用 **Kubernetes、Istio 与 ArgoCD** 三个 CNCF 项目。
- 他认为认证打开了机会、提升了市场价值；推荐 Benjamin Muschko 的 CKA / CKAD / CKS 系列书籍。
- 给新手的建议很具体：**多动手练**，初学阶段优先用命令式而非声明式，并尽量使用 `--dry-run`。
- 下一步计划考取 Istio 与 ArgoCD 认证。

## 导读

这是 CNCF「Kubestronaut in Orbit」系列的一期人物访谈。Kubestronaut 指的是通过 CKA、CKAD、CKS、KCNA、KCSA 五项认证的人，这个系列通过问答的形式记录他们的成长路径。Nelson 的答案很短，但信息密度不低：他从重建本地 OpenShift 集群入行，如今专注于 DevSecOps 与「左移」的安全实践，并把认证当作职业跃迁的抓手。对正在准备 K8s 认证的人来说，他关于「先命令式、多用 dry-run」的建议比大部分教程都更贴近考场与生产现场的实际。

---

## 认识 Nelson

本周的「轨道上的 Kubestronaut」是 Nelson Hilario Filipe，一位 DevSecOps 工程师，也是我们在莫桑比克的第一位 Kubestronaut。Nelson 对「左移」安全（shift-left security）有强烈的热情，加入 Kubestronaut 项目是为了加深自己在保护 Kubernetes 环境与工作负载方面的专业能力。他致力于在从开发到部署的整个开发生命周期中落实安全措施，从而实现安全运营，并为云原生应用维持稳固的安全态势。

如果你想成为像 Nelson 一样的 Kubestronaut，可以在 **[CNCF Kubestronaut 页面](https://www.cncf.io/training/kubestronaut/)** 了解详情。

### 你是什么时候开始接触 Kubernetes / 云原生的？第一个项目是什么？

我的第一个云原生项目和重建当时所在公司的本地 OpenShift 集群有关。

### 你目前主要做或使用哪些 CNCF 项目？职业生涯中你最喜欢哪些项目？

我现在用 Kubernetes、Istio 和 ArgoCD。

### 这些认证或 CNCF 对你的职业发展有什么帮助？

认证打开了很多机会，也提升了我在就业市场上的价值。

### 对于想上手 K8s 的人，你还有哪些书 / 网站 / 课程推荐？

我强烈推荐 Benjamin Muschko 写的 CKA、CKAD 和 CKS 备考书，去看看。

### 空闲时间你会做什么？

空闲时间我喜欢看日本动画。

### 对刚刚开始 K8s 认证之路的人，你有什么建议或技巧？

如果你刚起步，就边做边学——练，反复练！我分享几个小技巧：初学阶段最好用命令式（imperative）而不是声明式（declarative），并且尽可能使用 `--dry-run` 命令。

> 💡 **译注**：为什么要「先命令式、多用 dry-run」？因为认证考试是限时实操，`kubectl run`、`kubectl create deploy` 这类命令式操作能在几秒内生成对象，再用 `--dry-run=client -o yaml` 把它导出成 YAML 改几行——比从零手写清单快得多，也不容易因缩进或字段名写错而丢分。日常工作中同样的技巧也成立：把 `--dry-run=client` 当成「先看渲染结果再提交」的预览开关，能在真正打到 API Server 之前发现大部分书写错误。需要说明的是，这属于**学习和考试阶段**的提速手段；生产环境仍然应该以声明式清单 + GitOps 为准，否则集群状态会失去可追溯性。

### 如今云原生生态早已不止 Kubernetes。你打算再考其他 CNCF 认证吗？

是的，我想去考 Istio 和 ArgoCD 的认证。

### 在这个栏目里你还想分享什么？

专注与努力总会有回报。

---

## 总结

- **Kubestronaut 是一个认证组合而不是单一证书**：入门的 KCNA / KCSA 加三门实操型 CKA / CKAD / CKS，指向的是「能动手」而不只是「知道」。
- **安全岗位的 K8s 路径很典型**：从集群重建这类基础设施工作入手，再把安全实践沿着开发生命周期左移，DevSecOps 的门槛主要在于理解整条链路而不是单个工具。
- **工具组合透露了工作重心**：Kubernetes 打底、Istio 管服务间流量与安全、ArgoCD 管交付——这是典型的平台/安全团队技术栈。
- **建议的可迁移性强**：命令式生成 + `dry-run` 预览适用于任何需要快速迭代 YAML 的场景，但别把它带进生产变更流程。
- **社区覆盖度值得注意**：莫桑比克的第一位 Kubestronaut 说明这个认证项目已经覆盖到非传统云原生市场，对地区社区的带动作用往往大于认证本身。
