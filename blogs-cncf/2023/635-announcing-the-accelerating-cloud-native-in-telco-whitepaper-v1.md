# 《加速电信业的云原生》白皮书 v1 发布

> 原文标题：Announcing the “Accelerating Cloud Native in Telco” whitepaper v1
> 原文链接：https://www.cncf.io/blog/2023/12/13/announcing-the-accelerating-cloud-native-in-telco-whitepaper-v1/
> 发布日期：2023-12-13
> 原文作者：Lucina Stricko、Taylor Carpenter（CNF Working Group）

---

## 核心要点

- **CNCF CNF Working Group 发布了由 CSP 主导的白皮书**《Accelerating Cloud Native in Telco》，副标题点明视角是通信服务提供商（CSP）当前面临的转型挑战与应对方式。
- **协作始于 2023 年阿姆斯特丹 KubeCon + CloudNativeCon Europe**，参与者来自 NGMN Alliance、LF Europe 的 Sylva、LFN 的 Anuket 项目以及 CNF Working Group。
- **白皮书覆盖 10 类系统性挑战**：预验证、适配、验证、自动化、依赖、生命周期、追踪、架构、安全与韧性。
- **给出的可执行策略之一是先用 CNF Test Suite 做预验证**，同时让验证节奏与 Kubernetes 等上游项目对齐，并在 CNF 交付链中引入常规的 DevOps 与 SRE 实践。
- **长期目标是把云原生原则覆盖到电信环境的每一层**——从基础设施到工作负载，从中心机房到边缘。
- **Kubernetes 被选为事实标准的核心框架**，原因是它用社区驱动、开放、声明式的 API 抽象了层与服务，从而解耦系统组件。

## 导读

电信行业的云原生转型喊了很多年，但真正卡住的往往不是「要不要用 Kubernetes」，而是那套围绕硬件和网元建立起来的验证、交付与生命周期流程无法直接平移过来。这份白皮书的价值在于它由 CSP 自己主导编写，把痛点列成了可讨论的清单，并给出了几条具体抓手——尤其是把 CNF Test Suite 前移到预验证阶段这个做法。文章本身是发布公告，除了白皮书的定位与协作背景，还收录了 Deutsche Telekom、Swisscom、TELUS 三家运营商的第一手表态。

---

CNCF 的[云原生网络功能（CNF）工作组](https://github.com/cncf/cnf-wg)很高兴宣布《Accelerating Cloud Native in Telco: Challenges of Cloud Native Telco Transformation Today and How to Overcome Them – A CSP perspective》白皮书发布。这份由通信服务提供商（CSP）驱动的重要文档，标志着电信行业走向云原生的旅程中一个重要的里程碑。白皮书可在[这里](http://www.cloud-native-telecom.org/whitepapers/Accelerating%20Cloud%20Native%20in%20Telco.pdf)下载。

## 起源与协作

协作始于阿姆斯特丹举办的 KubeCon + CloudNativeCon Europe 2023，云原生电信转型的先行者们参与其中，包括来自 NGMN Alliance、Linux 基金会（LF）欧洲的 Sylva、LF Networking（LFN）的 Anuket 项目以及 CNF 工作组的成员。在接下来的几个月里，一个由 CSP 及其盟友组成的全球团队共同梳理了当今云原生电信转型面临的主要挑战，并制定了原则、需求和后续步骤，帮助行业与 NGMN Alliance 的[云原生宣言（Cloud Native Manifesto）](https://www.ngmn.org/highlight/ngmn-publishes-cloud-native-manifesto.html)所设定的愿景对齐。

## 关键关注领域

电信行业正在寻找实现完全云原生运营的正确路径。这份白皮书讨论了 CSP 面临的一些系统性挑战，例如预验证、适配、验证、自动化、依赖、生命周期、追踪、架构、安全与韧性。它提供了克服这些痛点的可执行策略，例如使用 [CNF Test Suite](https://github.com/cncf/cnf-testsuite) 对 CNF 做预验证，以确保其符合云原生原则。其他例子还包括让验证速度与 Kubernetes 等关键上游项目保持一致，以及在 CNF 交付链中允许常规的 DevOps 与 SRE 实践。

更长远的目标是让电信环境中的所有层次（从基础设施到工作负载，从中心到边缘）都体现云原生原则。

示例层次（J. Garrison and K. Nova. Figure 2-1. – [Cloud Native Infrastructure](https://www.oreilly.com/library/view/cloud-native-infrastructure/9781491984291/), 2018. 43）

任何把上述底层原则、实践与行为内嵌到自身设计、实现和运维管理中的编排系统、基础设施自动化技术或应用服务，都应该更容易被使用，也更容易集成进这些环境。

目前，Kubernetes 被选为构建核心框架的事实标准，因为它在实现中拥抱了这些原则，并鼓励以云原生方式管理平台与应用。这包括通过构建社区驱动、开放、声明式的 API 来抽象层与服务。这种做法解耦了系统组件，让 CSP 和厂商获得灵活性与选择权，同时支撑互操作性与自动化的目标。

## 各方评价

> “借助云原生，电信行业获得了一个独特的机会，可以自下而上地彻底改造其传统的网络生产模式，走向完全由软件驱动的电信。它是一项贯穿电信链条所有领域——从核心网（5G）到无线接入网（O-RAN）——的单一技术。要获得这种生产模式的巨大收益，就必须把它做对，而这份白皮书指出了实现这一目标的具体措施。”

Vuk Gojnic，**Deutsche Telekom** 云原生电信平台负责人

> “在电信这个动态变化的领域，协作式的云原生转型对运营商来说不只是选择题，而是一份面向未来的宣言，是一份共同重新定义可能性、共同提升整个行业的承诺。”

Ashan Senevirathne，**Swisscom** 移动云原生编排产品负责人

> “电信运营商已经拥抱云与 DevOps，为 AI 驱动的未来做好准备。要充分利用这次转型，我们的应用需要遵循云原生原则。这能确保软件开发高效，为创新和更快的上市时间打开大门。”

Sana Tariq 博士，**TELUS** 云与服务编排首席架构师

## LFN 的云原生电信计划

作为持续推进电信行业采纳云原生技术这一承诺的一部分，CNF 工作组鼓励大家参与 [LF Networking 新成立的 Cloud Native Telecom Initiative](https://wiki.lfnetworking.org/display/LN/Cloud+Native+Telecom+Networking+Initiative)。这个[新计划](https://lfnetworking.org/cncf-and-lf-networking-unite-to-advance-open-source-telecom-cloud-native-networking/)建立在 LFN Anuket 以及 CNCF 的 CNF Test Suite 与认证项目之上，目标是在电信的云原生运营模式上形成共识。

欢迎参加 2023 年 12 月 18 日（周一）太平洋时间上午 8 点的 [CNF 工作组会议](https://github.com/cncf/cnf-wg#recurring-meetings)，帮助界定 Cloud Native Telecom Initiative 的范围。可通过[此链接](https://www.cncf.io/calendar/)把「CNF WG Meeting」加入你的日历。

> 💡 **译注**：为什么这类工作要把「预验证」放在最前面？电信网元的交付周期以月计，一个不符合云原生原则的 CNF（比如依赖特权容器、把状态写进本地磁盘、不做优雅终止）一旦进入现网，后面每一次升级都要靠人工确认，自动化收益会被抵消掉。把 CNF Test Suite 前移到采购与准入阶段，本质上是把「改造网元」的巨额成本换成「筛选网元」的低成本，这也是白皮书里最可落地的一条。

## 特别致谢

我们感谢来自 Bell Canada、Charter Communications、Deutsche Telekom（DT）、DNA Oyj、Orange、Swisscom、TELUS 和 Vodafone 的贡献者。我们还要特别感谢来自 Dell Technologies、MATRIXX Software、Isovalent、Open Infrastructure Foundation 和 Samsung Electronics 的社区成员，他们提供了多轮反馈。你们所有的洞见与专业能力对塑造这份白皮书都弥足珍贵。

### 资源

- CNTi [Slack](https://join.slack.com/t/lfntech/shared_invite/zt-379s7mxph-7a6S4Ca2zTdEBgdP4OhIFA)
- CNTi GitHub 仓库：<https://github.com/lfn-cnti>
- CNTi 邮件列表：<https://lists.lfnetworking.org/g/lfn-cnti>
- Cloud Native Telecom 白皮书与参考资料：[CNTi Best Practices](https://github.com/lfn-cnti/bestpractices/blob/main/doc/whitepaper/Accelerating%20Cloud%20Native%20in%20Telco.pdf)
- LFN Wiki：[LF Networking's Cloud Native Telecom Initiative](https://wiki.lfnetworking.org/display/LN/Cloud+Native+Telecom+Networking+Initiative)
- LFN 公告：[CNCF and LF Networking Unite to Advance Open Source Telecom Cloud Native Networking](https://lfnetworking.org/cncf-and-lf-networking-unite-to-advance-open-source-telecom-cloud-native-networking/)

---

## 总结

- **这份白皮书是 CSP 视角而非厂商视角**：挑战清单由运营商自己列出，因此「预验证、验证节奏、生命周期、依赖」这些问题反映的是一线交付的真实摩擦，而不是宣传口径。
- **最具体的抓手是 CNF Test Suite 前移**：把云原生符合性检查放到采购与准入阶段，比在现网里返工改造便宜得多。
- **Kubernetes 被选中的理由是「解耦」而不是「流行」**：声明式 API 把基础设施、平台与工作负载分层，CSP 才有可能在保留选择权的同时做自动化。
- **目标是全栈而非局部**：从基础设施到工作负载、从中心到边缘都要遵循同一套原则，只把核心网容器化并不能带来云原生的收益。
- **注意适用范围**：这是一份方向性文档，给出的是原则与下一步，不包含具体的实现方案或性能数据；真正的验证仍要落在 CNF Test Suite 与上游项目的具体版本上。
