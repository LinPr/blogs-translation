# Kubestronaut in Orbit：Rishabh Sharma

> 原文标题：Kubestronaut in Orbit: Rishabh Sharma
> 原文链接：https://www.cncf.io/blog/2024/11/05/kubestronaut-in-orbit-rishabh-sharma/
> 发布日期：2024-11-05

---

## 核心要点

- Rishabh Sharma 是芬兰第一位 Kubestronaut，在 Capgemini Finland Oy 负责 4G/5G 网络的 Kubernetes 方案落地。
- 他目前持有 6 张 CNCF 认证（KCNA、CKAD、CKA、CKS、KCSA、PCA），并计划把 10 张全部考完。
- 他日常使用的 CNCF 项目有 12 个，其中最看重 Kubernetes、Prometheus、Helm、Cilium、Istio、Kyverno、containerd。
- 他的第一个 Kubernetes 生产项目是电信网络规划应用，用多可用区双集群做到「零秒中断」。
- 他认为学 Kubernetes 唯一权威的资料就是官方文档 `kubernetes.io/docs/concepts`，配合 Killercoda、Killer Shell 免费实验环境反复练习。
- 下一个目标是 CCA（Cilium）与 ICA（Istio），并关注即将推出的 Kyverno、Backstage、OpenTelemetry 认证。

## 导读

这是 CNCF「Kubestronaut in Orbit」人物访谈系列的一期，受访者是芬兰第一位 Kubestronaut Rishabh Sharma。访谈从 2017 年印度金奈的一场 DevOps 训练营讲起，聊到他如何把 Kubernetes 用到电信 4G/5G 场景，再逐条拆解 6 张 CNCF 认证各自带来的实际收获。文中给出了他推荐的备考路径——官方文档 + 免费实验平台，以及他对 Kyverno、Cilium、Istio 这些项目的偏好理由。对正在规划云原生认证路线的人，这是一份可以直接参照的样本。

---

## 认识 Rishabh

本周的 Kubestronaut in Orbit 是 Rishabh Sharma——我们的第一位来自芬兰的 Kubestronaut。他是一位资深软件开发工程师，在 Capgemini Finland Oy 负责云原生技术方案，目前主要工作是给 4G 和 5G 技术实现并维护 Kubernetes 方案。他感兴趣的其他领域包括 Java、Spring-Boot、Containerd、Linux、Istio、Linkerd、Falco、Sysdig、CoreDNS、Helm、OPA（Open Policy Agent）、Cilium、Envoy 等。

如果你想成为像 Rishabh 一样的 Kubestronaut，可以在 [CNCF Kubestronaut](https://www.cncf.io/training/kubestronaut/) 页面了解详情。

> 💡 **译注**：Kubestronaut 是 CNCF 的一个称号，要求考过全部 5 张 Kubernetes 相关认证（KCNA、CKAD、CKA、CKS、KCSA）并保持有效；「in Orbit」是这个访谈子系列的名字，取「进入轨道」之意。之所以单列这个称号，是因为 CNCF 想用「活人样本」来降低认证体系的门槛感——读一个和你背景相近的人怎么一步步考过来，比读认证大纲有用得多。

### 你是什么时候开始接触 Kubernetes / 云原生的？第一个项目是什么？

2017 年初，我参加了印度金奈的一个 DevOps 训练营。那 7 天里我接触了 GCE 虚拟机、Docker 和 Kubernetes 的入门内容，这成了我去深入探索 Kubernetes 的触发点。

我在 Kubernetes 上的第一个正式项目是一个电信网络规划应用，以 StatefulSet / Deployment Pod 的形式部署在 Kubernetes 集群上。

真正让我见识到 Kubernetes 魔力的是：这个网络规划应用跑在 Kubernetes 工作负载上之后，我们一次都没有出现过哪怕一秒的停机。我们用的是多可用区方案——两个可用区里各有一个 k8s 集群。

### 你今天主要使用或参与哪些 CNCF 项目？职业生涯里最喜欢哪些？

我今天在用的 CNCF 项目有：

1. [Kubernetes](https://www.cncf.io/projects/kubernetes/)

2. [Cilium](https://www.cncf.io/projects/cilium/)

3. [Containerd](https://www.cncf.io/projects/containerd/)

4. [CoreDNS](https://www.cncf.io/projects/coredns/)

5. [Fluentd](https://www.cncf.io/projects/fluentd/)

6. [Prometheus](https://www.cncf.io/projects/prometheus/)

7. [Etcd](https://www.cncf.io/projects/etcd/)

8. [Helm](https://www.cncf.io/projects/helm/)

9. [Kyverno](https://www.cncf.io/projects/kyverno/)

10. [Istio](https://www.cncf.io/projects/istio/)

11. [Falco](https://www.cncf.io/projects/falco/)

12. [Open Policy Agent (OPA)](https://www.cncf.io/projects/open-policy-agent-opa/)

我非常喜欢 Kubernetes 项目，因为我是做电信的，亲眼看到 Kubernetes 是如何支撑起电信新一代技术——4G、5G 乃至更后面的东西。

Kubernetes 灵活的架构和强大的云原生管理能力，让电信运营商能在保持性能与可靠性的同时快速开发新功能。

这些项目也各有我喜欢的理由：

1. Prometheus：非常出色的项目，监控云原生工作负载的必备应用。
2. Helm：Kubernetes 最知名的包管理器。
3. Cilium：最出名的 CNI 网络插件。
4. Istio：我最喜欢的 service mesh。
5. Kyverno：（K 是 Kubernetes 的 K，也是 Kyverno 的 K）把策略直接写成 YAML 就行，不需要为了写策略去学另一门语言。
6. containerd：以可扩展性、性能和稳定性著称的 Container Runtime Interface 实现。

### 这些认证或 CNCF 对你的职业发展有什么帮助？

我一共完成了 6 张 CNCF 认证：

1. [Kubernetes and Cloud Native Associate (KCNA)](https://www.cncf.io/training/certification/kcna/)：第一张证书给了我参加 CNCF 考试的信心，也让我对大量云原生技术有了整体性了解，正是它推动我去考更多认证。
2. [Certified Kubernetes Application Developer (CKAD)](https://www.cncf.io/training/certification/ckad/)：为了准备这张证书，我通读了 [k8s.io/docs/concepts](http://k8s.io/docs/concepts) 整节内容，逐个概念逐行研读。我还用了 Killercoda 的免费 K8s 实验环境，动手练习 Kubernetes 概念。
3. [Certified Kubernetes Administrator (CKA)](https://www.cncf.io/training/certification/cka/)：这张证书我把重点放在从管理侧吃透 k8s——Kubeadm 集群搭建、etcd 备份、TLS、mTLS 自签证书。探索这些概念、再把它们用到日常工作中，是一段很棒的旅程。
4. [Certified Kubernetes Security Specialist (CKS)](https://www.cncf.io/training/certification/cks/)：安全在任何行业都是关键，CKS 实实在在推动我去接受所需训练，从而能在职位描述里加上「Sec」，成为「DevSecOps」。Falco、sysdig、供应链安全、CIS 标准、Kube-bench 以及许多其他安全工具也很关键。
5. [Kubernetes and Cloud Security Associate (KCSA)](https://www.cncf.io/training/certification/kcsa/)：这张证书覆盖 Kubernetes 与安全的基础知识，备考过程也让我很好地探索了安全基础与相关标准。
6. [Prometheus Certified Associate (PCA)](https://www.cncf.io/training/certification/pca/)：我最近刚通过 Prometheus Certified Associate。Prometheus 确实帮我们监控电信云原生工作负载的健康状态，出问题时及时告警。

### 对于想上手 k8s 的人，你推荐哪些书 / 网站 / 课程？

说实话，学 Kubernetes 唯一的那本「书」就是源头：<https://kubernetes.io/docs/concepts>

你应该把文档彻底读一遍，然后到 killercoda 这类免费 Kubernetes 集群上练习。

除了官方文档，如果你想通过课程学习，我推荐下面这些：

- KodeKloud 的 [CKA](https://kodekloud.com/learning-path/cka) 与 [CKAD](https://kodekloud.com/learning-path/ckad) 课程，以及 [Udemy](https://business.udemy.com/cncf-endorsed-content/)（可以看看 CNCF 官方背书的内容）。
- Kim Wuestkamp 在 Killer Shell YouTube 频道上的 [CKS 课程](https://www.youtube.com/watch?v=d9xfB5qaOfg)。
- 练习就用 [Killer Shell 题库实验](https://killer.sh/)（购买考试后完全免费）。

### 空闲时间你会做什么？

我空闲时喜欢这些事：

1. 探索 Kubernetes：它像海洋一样没有底，我总能学到新概念。有些概念（比如 Pod topology spread constraints）根本没出现在任何 k8s 考试里，但真的很有意思；还有调度框架、Pod Priority 与 Preemption 这类特性。
2. 探索其他 CNCF 项目：目前在学 Kyverno，方式是写真实策略并部署上去，亲眼看 admission controller 的魔法。
3. 准备其他 CNCF 认证：既然已经拿下 PCA，我接下来的目标是 [CCA（Cilium Certified Associate）](https://www.cncf.io/training/certification/cca/) 和 [ICA（Istio Certified Associate）](https://www.cncf.io/training/certification/ica/)。
4. 参与各类 CNCF 活动：我喜欢参加 CNCF 的其他活动，也会在 Medium 等平台发布我对 CNCF 技术的理解。
5. 看犯罪惊悚片，这是我空闲时的爱好。

### 对刚刚开始 Kubernetes 认证之路的人，你有什么建议或技巧？

把 Kubernetes 文档过一遍，然后在 killer shell 这类免费平台上练习、练习、再练习。

亲手把 Kubernetes 概念跑起来。

### 今天云原生生态早已不止 Kubernetes。你打算考 CNCF 的其他云原生认证吗？

我打算把 CNCF 的云原生认证全部考完。

我想把 10 张 CNCF 认证都拿下来，之后还会有 Kyverno、Backstage、OpenTelemetry 等新认证推出。

所以学习之旅会继续下去。

---

## 总结

- **认证的复利效应**：Rishabh 的路径是 KCNA 建立全景 → CKAD/CKA 打通开发与运维 → CKS/KCSA 补安全 → PCA 补可观测性，每一步都在给工作里的实际职责加码，而不是为考证而考证。
- **官方文档优先**：他明确说「唯一的那本书就是 `kubernetes.io/docs/concepts`」，课程与题库只在文档之后作为补充。
- **练习环境不必花钱**：Killercoda 免费集群与 Killer Shell（随考试附赠）足以覆盖大部分动手需求。
- **电信场景的特殊约束**：多可用区双集群、StatefulSet 承载网络规划应用、零秒中断——这类要求让 Kubernetes 的调度与拓扑能力成为刚需，而不是可选项。
- **值得关注的下一步**：CCA（Cilium）与 ICA（Istio）是他列出的近期目标，也提示了 CNI 与 service mesh 正在从「加分项」变成「基本功」。
