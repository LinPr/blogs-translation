# 调研显示 Kubernetes 已领先成为主流编排平台

> 原文标题：Survey shows Kubernetes leading as orchestration platform
> 原文链接：https://www.cncf.io/blog/2017/06/28/survey-shows-kubernetes-leading-orchestration-platform/
> 发布日期：2017-06-28
> 原文作者：Sarah Conway

---

## 核心要点

- 2017 年 3 月 CloudNativeCon + KubeCon Europe 现场调研回收 430 份以上有效问卷（发出 1500 份），受访者 54% 来自科技行业、61% 来自欧洲公司，其中 41% 是 DevOps/SRE、29% 是开发者，30% 所在公司规模超过 5000 人。
- 对 Kubernetes 的投入比例从 2016 年 3 月 Google 调研的 48% 升至 2017 年 3 月的 77%；Kubernetes 生产使用率在 2016 年 11 月至 2017 年 3 月间跃升 66%，而「仍在评估」的比例下降 94%——说明它已经跨过选型阶段。
- 生产环境使用率排名是 Kubernetes 84%、Prometheus 44%、Fluentd 42%；OpenTracing 与 Linkerd 有 23% 的人在评估，但真正上生产的只有 3–5%，两者用量在半年内涨了 200%。
- 容器部署规模持续上移：50 个容器以下的低量部署减少 12%，250–999 区间增长 33%，另有 31% 的公司计划把容器用量扩展到生产。
- 部署容器的三大痛点是网络、安全、存储——与 CNCF 技术监督委员会认定的重点领域一致，也是 CNI 被接纳为托管项目、以及三个方向分别成立工作组的直接原因。
- 91% 以上的受访者会推荐 CNCF 技术，云原生技术在生产中的使用量在过去 6 个月平均增长 325%。

## 导读

这是一份社区调研结果解读，回答的问题是「2017 年上半年容器编排的格局到底怎么变了」。结论集中在一句话上：Kubernetes 已经不再是「候选方案」，而是默认选项——投入度 77%、生产使用 84%、评估比例骤降 94%，三个数字互相印证同一个趋势。读完你能拿到一份可用于横向对照的使用率排名（Kubernetes / Prometheus / Fluentd / OpenTracing / Linkerd）、容器部署规模分布的迁移方向，以及当时社区公认的三大落地障碍。需要注意样本特征：受访者本身就对 Kubernetes 有兴趣、且以欧洲公司为主，因此绝对数值应看趋势而非当作全行业普查。

---

配合 [CloudNativeCon + KubeCon Europe](https://www.cncf.io/event/cloudnativecon-europe-2017/)（2017 年 3 月 29–30 日），云原生计算基金会（[CNCF](https://www.cncf.io/)）对参会者做了一次调研。1500 位参会者中有 430 多位完成了问卷，多数受访者（54%）来自科技行业，且来自欧洲公司（61%）。这些受访者大多是 DevOps/SRE（41%）或开发者（29%），所在公司规模超过 5000 人的占 30%。

这些调研在每半年一次的会议前发出，目的是了解 Kubernetes 及其他容器管理平台的部署状况，以及容器部署的整体进展。

这是 CNCF 第二次为容器管理市场「量体温」。我们仍然会与其他调研做对比，例如 Google 自己在 2016 年 3 月和 2016 年 6 月做的 Kubernetes 调研，以凸显这一领域的重要趋势。上一次调研（CloudNativeCon + KubeCon Seattle，2016 年 11 月 8–9 日）的结果可以在[这里](https://www.cncf.io/blog/2017/01/17/container-management-trends-kubernetes-moves-testing-production/)查看。

## 云管理平台格局的演变

*容器管理平台的偏好*（原文此处为图表）

这些调研面向的受众本来就对 Kubernetes 有兴趣，但观察过去一年这一细分市场的变化仍很有意思。我们继续看到 2016 年 11 月调研中出现的那两个一致趋势：

- 对 Kubernetes 的投入从 48%（Google 调研，2016 年 3 月）增长到 77%（CloudNativeCon + KubeCon 调研，2017 年 3 月）。
- 从自研管理方案（Shell 脚本与 CAPS）转向商用现成方案（Kubernetes、Docker Swarm、Mesos 等）的进程略有停滞。这很可能是因为本次调研的受众以欧洲为主，而 2016 年 11 月那次以美国为主，所以这些数字反映的是欧洲对自研管理方案更多的使用。
- OpenShift 从 2016 年 11 月的 18% 上升到 2017 年 3 月的 22%，说明 OpenShift 在欧洲的使用略多于美国。

## Amazon 与本地环境中的 Kubernetes 部署

3 月的 CloudNativeCon + KubeCon 调研还显示，托管在 Amazon EC2 上的比例在持续上升，同时本地部署也仍在继续使用。这说明 Kubernetes 与云原生技术在支撑各类部署环境需求方面的通用性——无论目标本身是云原生，还是自建数据中心。

*容器部署平台*（原文此处为图表）

## Kubernetes 正在进入生产

容器被用在各种开发阶段，绝大多数公司仍在扩大 Kubernetes 在开发与测试中的使用——过去一年这里我们看到了巨大增长。

最值得注意的是，31% 的公司计划在未来把容器使用扩展到生产环境。

*Kubernetes 从开发/测试向生产的迁移*（原文此处为图表）

## 容器使用量持续上升

我们继续看到企业使用容器总量增大的趋势。低量部署（少于 50 个）自 11 月以来减少了 12%，而更高量的部署——特别是 250–999 个这一区间——增长了 33%。

*容器部署规模的增长*（原文此处为图表）

## 部署容器的挑战

企业部署容器时面临的最大挑战是网络、安全与存储。这些挑战与 CNCF 识别出的痛点一致，也是技术监督委员会的重点关注领域。

CNCF [最近接纳了 CNI（Container Networking Interface）](https://www.cncf.io/blog/2017/05/23/cncf-hosts-container-networking-interface-cni/)作为托管项目，为各类容器方案与环境提供更简单的网络接口。除此之外，CNCF 在这三个方向上都成立了[工作组](https://github.com/cncf)来应对并改进相关问题。Kubernetes 社区也设有 [Storage SIG](https://github.com/kubernetes/community/tree/master/sig-storage) 与 [Network SIG](https://github.com/kubernetes/community/tree/master/sig-network)。如果你想加入其中某个工作组，可以在[这里](https://github.com/cncf)了解更多。

*部署容器时的常见挑战*（原文此处为图表）

> 💡 **译注**：这三个痛点之所以反复出现，是因为它们都处在「容器抽象」的边缘：容器规范只定义了进程、文件系统与 cgroup 隔离，网络接口、持久卷、以及多租户隔离的安全边界都需要外部系统补上。也正因如此，这类问题不会随着编排器成熟自动消失——Kubernetes 把它们抽象成 CNI、CSI 与 RBAC/NetworkPolicy 等插件化接口，但落地质量仍然取决于你选了哪套实现。理解这一点，就能解释为什么调研里「网络、安全、存储」年年排在痛点前三。

CNCF 最近一场关于云原生存储的网络研讨会概述了不断演进的云原生存储需求与数据架构。Diamanti 产品与市场副总裁 Mark Balch、Portworx 产品管理副总裁 Eric Han，以及 Dell EMC {code} 技术总监 Clint Kitson，讨论了传统应用与现代应用以及它们如何使用数据。[观看这场网络研讨会](https://www.youtube.com/watch?v=S9PnpnrHdIs)，了解云原生存储的基础知识，以及如何为支撑应用选择云与存储平台。

## CNCF 项目的采用情况

Kubernetes 是生产环境中最常用的 CNCF 项目（84%），其次是 Prometheus（44%）和 Fluentd（42%）。Kubernetes 的生产使用率在 2016 年 11 月至 2017 年 3 月间跃升 66%，而「评估中」的比例下降了 94%，进一步印证 Kubernetes 已经在许多公司走完了考察阶段、进入生产。

OpenTracing 与 Linkerd 有 23% 的受访者在考虑，尽管目前只有 3–5% 的受访者在生产中使用这些技术。两个项目的用量在 2016 年 11 月至 2017 年 3 月间都跳涨了 200%，且预计还会继续增长。

*现有 CNCF 项目的评估与采用*（原文此处为图表）

想进一步了解正在崛起的 Linkerd 项目，可以看这场[由联合创始人、Buoyant 联合创始人 William Morgan 主讲的 CNCF 网络研讨会](https://www.youtube.com/watch?v=0xYSy6OmjUM&list=PLj6h78yzYM2PKJZ9hZ8CtDxJMzO5I6lZL&index=4)，它讲清了「面向云原生应用的开源服务网格」到底是什么。在柏林，Buoyant CTO Oliver Gould 也做了一场[关于 Linkerd 的主题演讲](https://www.youtube.com/watch?v=3I30__0-H30&index=4&list=PLj6h78yzYM2PAavlbv0iZkod4IVh_iGqV)，讲如何管理分布式系统通信的复杂度。

## 学习云原生技术

*学习云原生技术的最佳资源*（原文此处为图表）

根据调研，多数受访者通过 meetup 与本地活动、以及文档来了解云原生技术。CNCF 正持续投入时间与资源改进文档，并扩大案例研究这类教育资源的产出。

## 云原生技术的未来

云原生技术正在持续扩展到全球各类公司的生产环境，从初创公司到大型企业。Kubernetes 作为首选编排平台正引领这一演进。随着更大规模的容器持续扩张并被大规模部署，企业正选择用 Kubernetes 以及 Prometheus、Fluentd 这样的云原生技术来管理应用。

云原生的未来令人兴奋：91% 以上的受访者会推荐 CNCF 技术，而云原生技术在生产中的使用量在过去 6 个月平均增长了 325%。

## 总结

- 看这类调研要先看样本：受访者本身对 Kubernetes 有兴趣、且 61% 来自欧洲，所以「84% 生产使用率」不能外推成全行业渗透率，但「评估比例下降 94%」这种方向性指标是可靠的。
- Kubernetes 与 Prometheus、Fluentd 的排名组合说明生态黏性：编排器一旦选定，监控与日志往往跟着同生态的方案走，这也解释了为什么 CNCF 托管项目的采用是成组出现的。
- 真正的复杂度不随编排器成熟而消失，而是从「集群怎么装」转移到「网络、安全、存储选哪套实现」——这三点既是当年的痛点，也是此后长期的主战场。
- OpenTracing/Linkerd 那组数字（23% 评估、3–5% 上生产、用量涨 200%）是典型的「概念热、落地慢」曲线，服务网格在 2017 年仍处在这一阶段，不宜按评估比例做容量规划。
