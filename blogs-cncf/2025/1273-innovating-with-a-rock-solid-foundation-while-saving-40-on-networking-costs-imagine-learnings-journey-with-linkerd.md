# Imagine Learning 如何用 Linkerd 把运维开销降低 20%

> 原文标题：How imagine learning reduced operational overhead by 20% with Linkerd
> 原文链接：https://www.cncf.io/blog/2025/08/15/innovating-with-a-rock-solid-foundation-while-saving-40-on-networking-costs-imagine-learnings-journey-with-linkerd/
> 发布日期：2025-08-15

---

## 核心要点

- Imagine Learning 在 AWS EKS 上用 Linkerd 承载数百个微服务，运维开销降低 20%，服务网格的算力需求相比上一套方案下降 80% 以上。
- 2024 年，与 service mesh 相关的 CVE 暴露量减少 97%，主要得益于 Linkerd 用 Rust 写的 sidecar microproxy——依赖面小，攻击面自然小。
- 落地方案是 Argo CD 交付一切（Linkerd、Argo Rollouts、业务微服务），Pod 一进网格就自动 mTLS，无需额外配置。
- 灰度发布用 Argo Rollouts + Gateway API + Linkerd 三方配合：Linkerd 按指令改流量比例，Argo Rollouts 读 Linkerd 的 HTTP 指标判断是否放量。
- 平台侧要的三件事很明确：流量无缝加密、服务间通信简化、L7 网络深度可观测——这也是判断任何 service mesh 方案是否值得的通用清单。

## 导读

这是一篇典型的 CNCF 终端用户案例：一家服务 1800 万 K-12 学生的数字教育公司，把 service mesh 从「重量级方案」换成 Linkerd 后发生了什么。文章没有堆技术细节，而是按「为什么要网格 → 为什么选 Linkerd → 怎么和 GitOps 拼起来 → 拿到了什么数字」四段推进，最有价值的是最后那组收益数字和 Argo Rollouts 与 Linkerd 指标联动的机制。如果你正在评估 service mesh 的迁移成本，或者想给灰度发布加自动判据，这篇能提供一个可直接复用的组合。

---

在 [Imagine Learning](https://www.imaginelearning.com/)，我们努力赋能教育工作者，为全美超过 1800 万名学生创造突破性的时刻。作为一家数字优先的教育解决方案提供商，我们的使命是交付健壮、可靠且安全的体验，去支撑 K-12 学习者的无限潜能。要在覆盖每天数十万用户的规模上做到这一点，就需要一个和我们的产品同样创新的技术底座。

为了满足这些需求，我们的工程团队采用了现代云原生技术。基础设施的基石是 [Linkerd](https://linkerd.io/)（由 Buoyant 支持），运行在 Amazon Elastic Kubernetes Service（EKS）之上。Linkerd 给了我们所需的关键能力，让我们能轻松扩展，同时维持用户所依赖的性能与可靠性。

### 在规模之上交付可靠性与安全性

我们的用户——学生与教育工作者——依赖对我们的数字工具做快速、可靠且安全的访问。流量丢失、加载缓慢，或者在不断演进的威胁面前出现安全问题，都会破坏用户体验，进而可能导致客户流失。正因如此，可靠性与安全性是 Imagine Learning 的头等优先级。随着平台增长到数百个微服务、部署在 AWS EKS 上的多个 Kubernetes 集群里，在这个规模上管理通信以规避上述问题变得极其困难。我们需要一个能满足以下要求的方案：

- 无缝加密流量。
- 简化服务间通信。
- 为应用层（L7）网络提供深度可观测性。

一句话：我们需要 service mesh。

### Linkerd：选择简单、性能与安全

在评估了多个 service mesh 方案后，Linkerd 凭借简单性、性能和安全性脱颖而出。与其他方案不同，Linkerd 使用一个很小的[基于 Rust 的 sidecar microproxy](https://linkerd.io/2020/07/23/under-the-hood-of-linkerds-state-of-the-art-rust-proxy-linkerd2-proxy/)，计算开销小、CVE 数量显著更少，整体安全性更好。Linkerd 的配置也很省心，让我们能在数小时内可靠地完成部署与扩展，团队因此可以把精力放回给客户创造价值上。

> 💡 **译注**：sidecar proxy 的「体积」直接决定了三件事：每个 Pod 的 CPU/内存预留（乘以几百个微服务就是真金白银）、升级时需要重启的容器数量、以及漏洞扫描时的依赖树规模。Linkerd2-proxy 用 Rust 写、依赖极少，所以文中「CVE 减少 97%」并不是安全团队更努力，而是攻击面本身小了一个数量级——这是架构选择带来的安全收益，而不是运营投入带来的。

### 构建可扩展、可观测的平台

我们的工程团队把 Linkerd 与另外几个 CNCF 工具集成，搭出了一个健壮的平台：

- Argo CD：启用 GitOps 工作流，保证 Linkerd 在所有集群中的部署一致。
- Argo Rollouts：借助 Linkerd 的 Gateway API 集成，按指标对客户做渐进式发布。

我们从采纳 [GitOps](https://glossary.cncf.io/gitops/) 思维开始实施：Kubernetes manifest 存放在 Git 里，用 [Argo](https://argoproj.github.io/) CD 把资源部署进 Kubernetes 集群。Argo CD 管理 Linkerd、Argo Rollouts、应用团队构建的微服务，以及平台所需的其他组件。一旦部署完成，所有进入网格的 Pod 就自动 mTLS 了。

下图是这个闭环的结构：

{{< figure src="/images/posts/cncf/1273-innovating-with-a-rock-solid-foundation-while-saving-40-on-networking-costs-imagine-learnings-journey-with-linkerd/01-gitops-canary-loop.svg"
    caption="Git 仓库是唯一事实来源，Argo CD 同步出 Linkerd 与业务负载；Argo Rollouts 通过 Gateway API 控制流量比例，再把 Linkerd 的 HTTP 指标作为是否继续放量的判据。" >}}

接下来，我们开始在环境中利用 [Gateway API](https://gateway-api.sigs.k8s.io/)，配合 Argo Rollouts 的 Gateway API 插件。现在我们用 Argo Rollouts 做金丝雀发布，把新版本以可控的方式推给客户。Linkerd 按 Argo Rollouts 的指令无缝调整流向新版本的流量比例，Argo Rollouts 则用 Linkerd 的 HTTP 指标判断这次发布是否在顺利进行。这样就能把发布缺陷可能给客户带来的影响压到最小。

这些工具在这个架构里协同配合，让我们得以维持一个高度可观测、易管理的 Kubernetes 环境。

### 变革性收益

采用 Linkerd 带来了显著的技术与业务收益：

- 运维开销降低 20%：通过简化 service mesh 管理，我们在运维任务上花的时间大幅减少。
- 效率提升：与上一套 service mesh 实现相比，Linkerd 的轻量设计让网格的算力需求下降 80% 以上。
- 可靠性改善：实时可观测性保证了问题的快速定位与解决，转化为更好的用户体验和更少的故障。
- 安全性改善：2024 年，Linkerd 让我们暴露在 service mesh 相关 CVE 下的数量减少了 97%。

从个人层面讲，这些改进意味着工程师的救火次数变少了，可以专注在创新上。

### 展望

随着规模继续增长，Imagine Learning 依然会坚持利用 Linkerd 这类云原生技术来交付卓越的教育体验。有了由 Linkerd 等云原生软件支撑的坚实底座，我们已经准备好每天为上百万学生创造突破性的时刻。

---

## 总结

- **收益的真正来源是 proxy 变轻**：运维开销 -20%、算力需求 -80%、CVE 暴露 -97%，三个数字背后是同一个原因——Rust microproxy 的依赖面和资源占用都远小于传统 Envoy sidecar 方案。
- **GitOps 是前提而不是附加项**：Linkerd、Argo Rollouts 和业务微服务全部由 Argo CD 交付，才让「所有 Pod 自动 mTLS」成为默认状态而不是需要人工确认的步骤。
- **灰度闭环的关键在于指标归属**：流量比例由 Linkerd 执行、放量决策由 Argo Rollouts 依据 Linkerd 的 HTTP 指标做出——把「执行」和「判据」分开，比在 CI 里写死阈值更稳。
- **适用边界**：这套组合解决的是东西向通信的加密、可观测与渐进发布；南北向流量治理、复杂 L7 策略（如细粒度鉴权、请求改写）仍需 Gateway API 之上的实现或额外组件。
- 一句话：想要「网格能力但不想养一堆 Envoy」，Linkerd + Argo 是被真实生产验证过的一条路径。
