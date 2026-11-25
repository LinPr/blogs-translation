# 免费 Istio 培训：从基础到 ambient 再到生产就绪

> 原文标题：No-Cost Istio training: from fundamentals to ambient to production readiness
> 原文链接：https://www.cncf.io/blog/2022/12/05/no-cost-istio-training-from-fundamentals-to-ambient-to-production-readiness/
> 发布日期：2022-12-05
> 原文作者：Jim Barton（Solo.io 现场工程师）

---

## 核心要点

- Istio 刚由 CNCF TOC 投票通过成为 CNCF 孵化项目；截至本文写作时贡献者已超过 6000 人、来自 1000 多家公司，过去一年 Top 10 贡献者包括 Solo.io、华为、DaoCloud、Salesforce、Intel、Ericsson 和 Red Hat。
- Solo.io 提供三级免费课程：入门「Get Started with Istio」、「Deploy Istio for Production」，以及随 Ambient 同期发布的「Get Started with Istio Ambient Mesh」；每级都有可选的认证考试。
- 三级认证分别是「Fundamentals for Istio」「Intermediate for Istio」「Fundamentals for Ambient Mesh」，全部免课程费，只需通过各自考试。
- 生产级课程自带沙箱 Linux VM（含 Kubernetes 集群与 Istio），内容覆盖 Envoy、可观测性接入、ingress gateway、mTLS 灰度铺开、配置作用域控制与 Istio 调试，不是入门课。
- Ambient 的数据面用两个组件替代注入式 sidecar：节点级 zero-trust tunnel（ztunnel）负责 mTLS 与 L4 能力，service account 级的 waypoint 借助 Envoy 提供 L7 能力。
- 底层仍绕不开 Envoy：它既是 waypoint 与 sidecar 的共同基础，也是 Gloo Gateway / Gloo Edge 等 API gateway 的基础，Solo Academy 同样提供带认证的 Envoy 免费课程。

## 导读

这是一篇培训资源公告，不是技术深潜，但对正在评估 Istio 或刚被 ambient 模式绕晕的工程师有实际价值。文章给出了一条清晰的学习路径：先搞懂 mesh 基本操作，再学怎么把它跑进生产，最后看无 sidecar 的 ambient 怎么改掉数据面形态。真正值得留意的是 ambient 那一段——ztunnel 与 waypoint 的分工，是理解「为什么可以不要 sidecar」的关键。课程与认证本身免费，线下讲师场次需要看活动页。

---

CNCF [技术监督委员会](https://github.com/cncf/toc)（TOC）最近投票[接受 Istio 成为 CNCF 孵化项目](https://istio.io/latest/blog/2022/istio-accepted-into-cncf/)。Istio 解决的是微服务管理的难题：让你能轻松地观测、连接并保护服务，而不必在每个服务里写代码来实现这些功能。

这是 Istio 迅速崛起为 service mesh 技术领导者过程中的重要里程碑。Istio 由 IBM、Google 和 Lyft 于 2017 年共同创立，围绕它成长出了一个活跃的社区。过去一年贡献最多的 Top 10 名单里，包括 Solo.io、华为、DaoCloud、Salesforce、Intel、Ericsson 和 Red Hat 等行业领先者。截至本文写作时，Istio 项目已有来自 1000 多家公司的 6000 多名贡献者，得益于一个活跃、多元的社区与技能组合。

> 💡 **译注**：为什么「进入 CNCF 孵化」对 Istio 是一件大事？Istio 自 2017 年发布起，治理权一直在创始公司手里，这让不少企业在生产选型时犹豫——service mesh 会接管所有服务间流量，属于典型的高锁定风险组件。交给基金会意味着商标、治理和路线图不再由单一厂商说了算，社区可以在没有某家公司点头的情况下推进特性。这也解释了为什么文章后半段大量篇幅在讲「谁来教你」：治理中立之后，接下来要解决的是人的认知门槛。

## 免费的 Istio 学习路径

Solo.io 提供一套核心的 [Istio 培训课程](https://academy.solo.io/path/istio-certification-courses)，从基础开始，逐步推进到生产就绪；每门课都为完成课程并通过资格考试的工程师提供免费认证选项。

## 学习路径第一步：Istio 入门

「Get Started with Istio」课程覆盖 Istio 的基本概念，并提供以下任务的实操体验：

- 安装
- 通过 ingress gateway 接受外部请求
- 把服务接入 mesh
- 保护这些服务、管理流量走向
- 建立服务韧性
- 混沌测试

这门入门课可在 [Solo Academy](https://academy.solo.io/) 按需学习，也有讲师授课形式。讲师主导的公开工作坊场次请查看 [Solo 活动页](https://www.solo.io/events/upcoming/)。

完成课程并通过认证考试的学员，将获得 Solo.io 颁发的「Fundamentals for Istio」认证。

## 学习路径第二步：为生产部署 Istio

「Deploy Istio for Production」课程面向希望进一步了解 Istio 如何工作、以及如何在自己的组织中把它投入运营的工程师。我们覆盖路由、可观测性和安全的基础，然后扩展到用 Istio 支撑 DevOps CI/CD 流程、Istio 控制面的零停机升级、接入现有 PKI，以及在 VM 上、跨多个集群运行 Istio。

这是一套实操型课程，聚焦把 Istio 部署进生产到底需要做什么。你会得到一台属于自己的沙箱 Linux VM，里面装有 Kubernetes 集群和 Istio，用来完成练习。这不是讲解 Istio 的入门工作坊，而是更进阶的课程，包含认证选项。

以下是课程内容的完整大纲：

- 运行 Envoy
- 安装 Istio
- 接入可观测性
- 创建 ingress gateway
- 把服务加入 Istio
- 向服务灰度铺开 mTLS
- 控制配置作用域
- 调试 Istio

这门二级课程可在 [Solo Academy](https://academy.solo.io/) 按需学习，也有讲师授课形式。讲师主导的公开工作坊场次请查看 [Solo 活动页](https://www.solo.io/events/upcoming/)。

完成课程并通过认证考试的学员，将获得 Solo.io 颁发的「Intermediate for Istio」认证。

## Ambient Mesh：创新不停，教育也不停

2022 年 9 月，Google 与 Solo.io 向社区宣布发布 Istio Ambient Mesh。Ambient 提供了一种革命性的数据面架构，让 service mesh 用户可以彻底摆脱 sidecar。它大幅削减运维复杂度，支持渐进式接入 mesh，同时降低 mesh 内部的成本与计算开销。注入式 sidecar 可以被两个新组件取代：第一个是节点级的 zero-trust tunnel（ztunnel），提供 mTLS 与四层能力；另一个是 service account 级、名为 waypoint 的代理，借助 Envoy 提供七层能力。

下图是 ambient 数据面的两层分工：

{{< figure src="/images/posts/cncf/281-no-cost-istio-training-from-fundamentals-to-ambient-to-production-readiness/01-ambient.svg"
    caption="Ambient 数据面：ztunnel 以 DaemonSet 形式驻留在每个节点，用 mTLS 处理 L4；需要 L7 语义（HTTP 路由、授权、可观测性）的流量再被引流到 waypoint，waypoint 由 Envoy 承载，按 service account 部署。" >}}

听说过 Ambient Mesh 吗？想了解细节吗？甚至想亲手试一试？

没问题！在 Ambient 发布的同时，Solo.io 就在 [Solo Academy](https://academy.solo.io/get-started-with-istio-ambient-mesh-with-istio-ambient-mesh-foundation-certification) 上推出了「Get Started with Istio Ambient Mesh」课程。在你自己的沙箱环境中用 ambient profile 安装好 Istio 之后，你会实操以下主题：

- 四层授权策略
- 七层授权策略
- 七层可观测性
- 故障注入
- 流量切分

完成工作坊后，你可以选择参加认证考试。通过后将获得 Solo.io 颁发的「Fundamentals for Ambient Mesh」认证。

> 💡 **译注**：为什么 ztunnel 与 waypoint 要拆成两层？sidecar 模式的问题不在于功能，而在于「每个 Pod 一份」——N 个 Pod 就有 N 份代理进程，内存与 CPU 开销随规模线性上涨，升级代理要滚动重启所有业务 Pod。ztunnel 把 mTLS 这类不含应用语义的工作下沉到节点级，一份进程服务整机，于是加密不再需要业务侧参与；但 L7 能力（按路径路由、按方法授权、HTTP 指标）必须理解协议，天然更贵，所以只在真正需要的地方按需部署 waypoint。这是一个很典型的「按语义复杂度分层计费」的设计：不要为了少数服务的 L7 需求，让所有服务都付 L7 的代价。

## 用 Envoy Proxy 打牢 Istio 地基

Solo Academy 提供了丰富的资料，供你深入 Istio 及相关技术。

例如，Envoy proxy 是一个基础性开源项目，waypoint 代理（Ambient）与传统的 Istio sidecar 都建立在它之上，流行的云原生 API gateway 产品如 Gloo Gateway 和 Gloo Edge 同样如此。Solo Academy 提供[开源 Envoy](https://academy.solo.io/get-started-with-envoy-proxy-with-fundamentals-for-envoy-certification) 的基础培训，用的工作坊内容与 Solo 在世界各地会议（如 [Open Source Summit North America](https://www.youtube.com/watch?v=q7VjwZ-eigQ&t=20s) 和 [KubeCon Europe](https://www.youtube.com/watch?v=SNM-wnyRR8U)）上讲授的完全一致（原文此处附有现场照片）。这门 Envoy 课程同样提供认证。

service mesh 的格局在流动，创新仍以很快的速度发生。无论你处在云原生旅程的哪个阶段，Solo 都提供教育内容，帮你在路上做出更好的决策。

## 总结

- **这本质是一份招生广告，但信息有用**：三级课程对应三个认知阶段——会用 mesh、能把 mesh 跑进生产、理解无 sidecar 的新数据面；免费的是课程与认证考试，收费的可能是后续的厂商支持。
- **生产级课程的门槛设得诚实**：它明确说这不是入门课，且要求你先有 Istio 基础，因为内容直接进入控制面升级、PKI 对接、多集群这些运维实务。
- **ambient 的真正价值在成本结构**：不是「功能更多」，而是把 L4 下沉到节点级、只在需要时按 service account 部署 L7 waypoint，因而减少了 sidecar 的数量与升级成本，也让 mesh 可以渐进式接入。
- **Envoy 是绕不过去的地基**：无论选 sidecar 还是 ambient，数据面最终都是 Envoy 配置；不熟悉 Envoy 的 listener / cluster / filter 概念，调 Istio 的很多行为只能靠猜。
- **认证本身不等于能力**：课程与考试能覆盖 API 与常见流程，但「该不该给这段流量上 L7 策略」「mTLS 灰度期间怎么避免中断」这类判断，仍然要在自己的拓扑上踩过一遍才形成。
