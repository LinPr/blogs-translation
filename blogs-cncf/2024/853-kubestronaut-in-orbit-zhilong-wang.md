# Kubestronaut 在轨：Zhilong Wang

> 原文标题：Kubestronaut in Orbit: Aaron Zhilong Wang
> 原文链接：https://www.cncf.io/blog/2024/06/20/kubestronaut-in-orbit-zhilong-wang/
> 发布日期：2024-06-20

---

## 核心要点

- Zhilong Wang 是中国最早的一批 Kubestronaut 之一，在互联网研发与架构一线已有 10 年以上经验，方向集中在 Service Mesh、Serverless 与云平台。
- 他 2016 年开始用 Kubernetes，第一个项目是把单体应用改造成微服务，并从 Mesos/Marathon 迁到 Kubernetes，同时提升了并行开发效率与自动化管理能力。
- 第一次 CKA 是 2018 年在腾讯时考的——导师给了他一张 LinuxCon + ContainerCon + CloudOpen China 的门票，他在 CNCF 展台拿到一次免费考试机会；这张 CKA 后来还帮助腾讯云申请 KCSP。
- 认证带来的直接产出有两个：在高德基于 Service Mesh 设计去中心化网关；在京东落地「sidecar / 进程内 / 节点」三种形态的数据面与多主控 Service Mesh。
- 他接下来准备考 PCA 与 ICA，并认为认证只是结果，系统化学习的过程才更重要。

## 导读

这是一篇人物访谈，主角是中国最早一批拿到「Kubestronaut」称号的 Zhilong Wang。他用一条时间线讲清了自己怎么从 2016 年的单体迁移项目一路走到五种认证全覆盖，也讲了这些认证如何直接转化成两个生产级架构：高德的去中心化 Service Mesh 网关、京东的多形态数据面。文中没有抽象口号，全是「哪一年、在哪个公司、解决了什么问题」的具体交代。想判断认证到底值不值得考、或者想找一条从 CKA 到云原生架构的系统学习路径，这篇访谈给的是一手参考。

---

## 认识 Zhilong Wang

Zhilong Wang 是中国最早的一批 Kubestronaut 之一。作为云原生技术专家，他在互联网研发与架构一线有 10 年以上经验，专长 Service Mesh、Serverless 与云平台，精通微服务架构与性能优化。他也在 <https://landscape.cncf.io/> 上列出的多个开源项目中参与开发，包括 Kubernetes、Istio、Envoy、Mosn 与 Layotto。

> 💡 **译注**：Kubestronaut 不是一个考试，而是一条认证链的终点。CNCF 要求把 KCNA（云原生概念入门）、KCSA（Kubernetes 与云原生安全）、CKA（集群管理）、CKAD（应用开发）、CKS（安全专家）五门全部考过，才授予这个称号。之所以设计成「链」，是因为这五门覆盖的岗位职责并不重合：只会 CKA 的人能管集群但写不出优雅的 Operator，只会 CKAD 的人能写应用但配不好准入控制。这也是后文 Wang 说「系统性学习比结果重要」的由来——真正的产出是把这五块拼成一张完整的知识地图，而不是攒五个证书挂到简历上。

### 你是从什么时候开始用 Kubernetes 的？第一个项目是什么？

我从 2016 年开始用 Kubernetes。第一个项目是把传统的单体应用迁移到微服务架构，并把部署方式从 Mesos 与 Marathon 迁到 Kubernetes。这显著提升了并行开发的效率、用户体验和自动化管理能力，同时增强了应用的灵活性与可伸缩性。

### 目前你在参与或使用哪些主要的 CNCF 项目？职业生涯中哪些项目对你最有价值？

我目前参与和使用的 CNCF 项目包括 [Kubernetes](https://github.com/Kubernetes)、[Istio](https://github.com/istio)、[Envoy](https://github.com/Envoy)、[Mosn](https://github.com/Mosn)、[Dapr](https://github.com/Dapr)、[Layotto](https://github.com/Layotto) 以及 [Containerd](https://github.com/Containerd)。职业生涯中我最喜欢的项目是 Kubernetes，因为它从根本上改变了我们管理和部署应用的方式，堪称云时代的「操作系统」。

除了 Kubernetes，我经常使用 Service Mesh 控制面 Istio、Service Mesh 数据面 Envoy 与 Mosn，以及分布式运行时框架 Dapr 和 Layotto。Service Mesh 与分布式运行时的组合，可以在多语言、多协议的分布式系统里提供灵活的通信与流量控制能力，并简化第三方组件的集成。这在业务应用中已被证明非常有用。

我还必须提到 Containerd 项目。它是一个工业级的容器运行时，提供了更开放、更稳定的容器运行时基础设施。尤其是 `containerd-shim-v2` 让 Containerd 实现了更好的模块化设计，带来更高的可靠性和灵活性；它也更容易集成和支持不同的自定义容器运行时，从而催生了安全容器、加速容器以及特定场景的 Serverless 容器等创新，让 Kubernetes 能支撑更广泛的场景。

### 是什么驱动你把 Kubernetes 相关认证全部考完？

这里有个有趣的故事。我第一次拿到 [CKA 认证](https://www.cncf.io/training/certification/cka/)是 2018 年，当时我在腾讯工作。我的导师给了我一张当年 LinuxCon + ContainerCon + CloudOpen China 的门票，在 CNCF 的展台上，我获得了一次免费的认证考试机会。我把那次考试当成一次学习经历，后来还在腾讯内网分享了自己的认证历程。此外，我的 CKA 认证也帮助腾讯云申请了 [KCSP](https://www.cncf.io/training/certification/kcsp/)。

认证与学习的过程让我意识到理论与实践结合的重要性。有些概念平时不常用、也不容易理解，系统性地学一遍能帮我更好地掌握。因此我又去考了 [CKAD](https://www.cncf.io/training/certification/ckad/)，以提升自己在设计、构建和部署云原生应用方面的能力。之后我继续考了 [CKS](https://www.cncf.io/training/certification/cks/)，以证明自己在开发、部署和运维过程中保障容器化应用与 Kubernetes 平台安全的能力。认证确实帮我巩固了知识与技能，让我在工作中少踩坑，也验证了自己的熟练程度。

最后，[KCNA](https://www.cncf.io/training/certification/KCNA/) 认证提供了关于 Kubernetes 与云原生概念的完整知识，让人具备有效分析和解决问题的能力；[KCSA](https://www.cncf.io/training/certification/kcsa/) 认证则确保持有者有能力为 Kubernetes 集群建立安全配置基线并满足合规要求。这两项认证是 Kubernetes 技术栈与企业级安全生产环境的重要补充。为了保证理解得系统、全面，我也把这两门考完并拿到了认证。

### 这些认证对你的职业发展有什么帮助？

这些认证把我的职业发展显著推上了一个台阶。它们不仅提升了我的专业技能，也拓宽了我的视野与信心。面对工作中的挑战和问题时，我能以更有创新性、更有效的方式去应对。

举个例子，此前在阿里巴巴工作时，我利用自己的云原生专长，设计了一套基于 Service Mesh 的去中心化网关方案，用来解决高德中心网关在性能、资源利用率、可伸缩性和稳定性方面的问题。此外，结合阿里巴巴集团的云原生技术生态与研发部门，我提出了「统一控制面、多样数据面」的 Service Mesh 架构，并与阿里云、蚂蚁集团合作，落地了在 Envoy 之上用 Mosn 实现数据面的方案，在开发效率与运行时性能之间取得平衡。

同样地，在目前京东的岗位上，面对搜索、推荐、广告这类计算密集与数据密集型应用在使用 Service Mesh 与 Serverless 时遇到的 Kubernetes 多集群管理与高可用挑战，我借助认证带来的完整云原生知识，设计并实现了多形态数据面（sidecar 模式、业务容器内进程模式、节点模式）以及多主控的 Service Mesh 架构。在 Serverless 方面，我提出了一套由业务集群之外的高可用 Kubernetes 主集群，加上类似边缘计算的轻量节点（Docker（Containerd）in Docker、Kubernetes Node in Container）组成的方案。

### 对于想进一步学习 Kubernetes 的人，你还会推荐哪些书 / 网站 / 课程？

书籍：

- 《Kubernetes Up & Running》
- 《Kubernetes in Action》
- 《Kubernetes Best Practices》

网站：

- Kubernetes 官方文档
- CNCF 官网
- GitHub 上的 Kubernetes 代码（代码从不说谎，注释有时会。有时候代码就是最好的文档）

课程：

- Coursera 上的 Kubernetes 相关课程
- Linux Foundation 的课程
- Udemy 上的 Kubernetes Mastery

### 空闲时间你会做什么（爱好 / 兴趣）？

我喜欢读技术书、参加开源社区活动，以及探索和实践新技术。此外，我热爱旅行和摄影，会在社交网络上分享有意思的照片和视频。有时我也会用滑雪、冲浪、攀岩这类极限运动挑战自己，保持体能。

### Kubernetes 已经十岁了。你对它未来十年有什么期待？

我希望 Kubernetes 在自动化和易用性上取得更多突破，让更广泛的用户群体更容易上手，推动云原生技术在各个行业和领域落地。此外，我期待它在 Serverless、边缘计算和 IoT 等方向上的应用与发展。

具体到 Serverless——它被认为是继 Kubernetes 和 Service Mesh 之后云原生的第三次重大创新——进一步细化并标准化了微服务与分布式系统的可伸缩性、灵活性和弹性。但 Serverless 的很多方面，比如标准化和性能，仍有待改进。因此我很期待 Kubernetes 加强对 Serverless 的支持，并在这个方向上看到重大突破。

### 对于刚开始 Kubernetes 认证之旅的人，你有什么想说的？有什么技巧？

书上的理论知识终究是浅的，必须实践才能真正理解。所以我建议初学者动手实践，把理论与真实项目结合起来。

善用社区资源，参与技术交流与讨论，并为开源项目做贡献。从源码视角回顾知识，可以加深理解。

「追求卓越，成功自会随之而来。」认证是结果，系统化学习是过程。对我们成长而言，这个学习过程远比结果重要。

### 如今云原生生态已经超出 Kubernetes 的范围。你打算考其他 CNCF 云原生认证吗？

是的，我打算考更多 CNCF 认证，比如 [PCA](https://www.cncf.io/training/certification/pca/) 和 [ICA](https://www.cncf.io/training/certification/ica/)，以进一步增强自己在云原生监控和 Service Mesh 方面的能力。这会帮助我更好地使用和发挥 Kubernetes 与云原生技术的价值。我希望看到 CNCF 推出更多认证，比如 Serverless 方向。如果有需要，我也愿意参与课程设计与授课，帮助社区里需要这些知识与经验的成员。

### 你是如何参与和使用云原生与 Kubernetes 技术的？

工作之外，我积极为开源项目做贡献。目前我参与 Kubernetes、Istio、Envoy、Mosn、Layotto 等项目的开发。我是 Kubernetes Member、Layotto Wasm Maintainer，也是 Mosn 与 Envoy 的贡献者（更多细节见 [GitHub](https://github.com/rayowang) 主页）。

此外，我参加行业会议做演讲、分享经验。最近我在[全球架构师峰会](https://archsummit.infoq.cn/2023/shenzhen/presentation/5326)做了一场深入剖析 Service Mesh 的分享，并在[全球软件开发大会](https://qcon.infoq.cn/202309/beijing/presentation/5447)上分享了云原生 Serverless 方面的创新话题。

在工作中，我管理着部署在私有云和公有云上的多个 Kubernetes 集群，创新性地开发和使用 Service Mesh 与 Serverless 技术。我也积极推广这些技术，鼓励团队采用云原生的开发与运维实践。

### 还有什么想在这里分享的？

我想强调，云原生技术不只是工具，它代表一种新的思维方式。云原生领域演进很快，因此保持持续学习和开放心态至关重要。我鼓励大家积极参与社区活动和开源项目，与其他从业者交流，跟上最新的行业趋势与最佳实践。

作为一名 CNCF Kubestronaut，我会继续以身作则，为开源项目做贡献并分享知识。我也会进一步深化对云原生技术的学习与应用。希望更多人加入进来，共同推动技术的发展。

希望我上面的分享对大家有帮助，也感谢 CNCF 给我这次分享的机会！如果有其他问题，欢迎通过 rayo.wangzl@gmail.com 联系我。让我们一起学习、一起变得更好。

---

## 总结

- **认证的价值在过程，不在证书本身。** Wang 的路径是 CKA（2018，腾讯）→ CKAD（补齐应用开发）→ CKS（补齐安全）→ KCNA/KCSA（补齐概念与合规基线），每一门都对应他当时工作中的一个短板，而不是为了凑齐称号。
- **五门认证拼出的是一张完整地图。** 只用 CKA 的人能管集群但写不好 Operator，只用 CKAD 的人能写应用但配不好准入控制；Kubestronaut 的意义在于把集群管理、应用交付、安全、概念、合规五个视角打通。
- **认证的直接变现路径是可追溯的。** 高德的去中心化 Service Mesh 网关、京东的多形态数据面（sidecar / 进程内 / 节点）与多主控架构，都是他明确归因到「认证带来的系统知识」上的产出。
- **技术选型上他押注「组合」而非单点。** Service Mesh（Istio 控制面 + Envoy/Mosn 数据面）负责通信与流量控制，分布式运行时（Dapr/Layotto）负责第三方组件集成，两者组合解决多语言、多协议系统的集成成本。
- **学习建议只有一条主线：动手 + 读源码。** 书上的理论是浅的，社区参与和源码视角才能把知识钉牢；认证是结果，过程才是资产。
- **一句话概括**：把五门认证当成一次系统化的自我盘点，而不是一次简历加分。
