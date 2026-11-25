# 祝贺 24 位 CNCF 2022 秋季 LFX 导师计划学员结业

> 原文标题：Congratulations to 24 CNCF fall term LFX Program mentees!
> 原文链接：https://www.cncf.io/blog/2022/12/08/congratulations-to-24-cncf-fall-term-lfx-program-mentees/
> 发布日期：2022-12-08

---

## 核心要点

- 2022 年秋季这一期 LFX Mentorship 中，24 位学员全部完成项目，覆盖 CNCF 的毕业、孵化与沙箱三类项目。
- 参与项目包括 Meshery、WasmEdge、Kyverno、Vitess、Thanos、KubeArmor、Karmada、Cilium、Volcano、OPA、Service Mesh Performance、Devfile 等。
- 项目方向集中在四类：运行时与 WASM（WasmEdge 一家占了 5 个名额）、策略与安全（Kyverno ×4、KubeArmor ×2、Cilium ×1）、多集群与调度（Karmada、Volcano ×2）、可观测与图模型（Thanos ×2、TAG Network & Observability）。
- 从学员反馈看，收获不止于代码：代码评审、社区沟通、签名与发布流程等「工程侧技能」被反复提到。
- 完整学员、导师与项目清单在 [cncf/mentoring](https://github.com/cncf/mentoring) 仓库公开。

## 导读

这是一篇结业公告，但信息密度比一般公告高：它把 24 个项目按所属项目分组，每个项目附一段学员自述和一句导师致谢，最后给出一张「项目—导师—学员」的完整对照表。读它能得到两张地图：一张是 2022 年底 CNCF 生态里「哪些项目在做哪类工程问题」，另一张是 LFX 这类导师制项目实际训练的是什么能力。对想申请下一期的人，学员自述里提到的「资料零散、需要自己拼」和「导师随时可问」这两点，比项目清单更有参考价值。

---

我们很高兴地宣布，24 位 CNCF 学员已顺利完成本期 LFX Program。本轮共有 24 个 CNCF 毕业、孵化与沙箱项目参与，包括 Meshery、WasmEdge、Kyverno 和 Vitess 等。

关于顺利完成该计划的 CNCF 项目、导师与学员的更多细节，见下文以及 [GitHub](https://github.com/cncf/mentoring)。

## 学员项目亮点

### TAG Network and Observability：Kubernetes 本体与子图模块设计

网络拓扑与图数据库是互补的。Kubernetes OpenAPI 规范提供了一套分类体系（taxonomy），但用形式化的本体（ontology）去增强图数据模型，可以解锁多种能力，其中之一就是自然语言处理所需的推理能力，从而实现以人为中心的查询/应答交互。更重要的是，当一个互联系统的图数据模型升级为知识语义图（knowledge semantic graph）后，就能在其上构建更高级的系统。

在这个项目中，我们尝试创建 Kubernetes 资源本体，探索它的边界，以及后续如何把它集成进不同工具。

**学员**：[Cyrine Gamoudi](https://www.linkedin.com/in/cyrine-gamoudi/)

**导师**：Matt Young

> *「我本来就熟悉 Kubernetes，但对本体了解不多，而需要学习的东西——它们如何被创建、实现和具体使用——大多以很小的碎片散落在互联网各处，主要藏在研究论文里。因此，既要理清整体脉络、制定清晰的行动计划，又要调研存在哪些本体、哪些能用，这个过程既令人沮丧也令人有成就感。我的导师 Matt Young 和 Lee Calcote 给了我极大支持。两位都是各自领域里非常鼓舞人心、值得关注的专家，和他们交谈非常愉快。他们鼓励我按自己的节奏去探索和尝试新东西。正因为有他们，我才能保持专注并学到很多；没有他们，这个项目不会如此充实和愉快。」*

### Karmada

*CNCF – Karmada：实现可配置的资源解释器（resource interpreter）*

**学员**：[Yukun Zhang](https://github.com/jameszhangyukun)

**导师**：RainbowMango

> *「LFX 的导师们经验非常丰富。」*

### WasmEdge

我的 LFX 导师项目是为 WasmEdge-QuickJS 提供 Node.js API 支持。WasmEdge-QuickJS 是面向 WasmEdge 的 JavaScript 运行时，而 Node.js 广泛使用 JS 运行时。此外，为了让 WasmEdge QuickJS 被更广泛地采用，它需要支持 Node.js 应用。

**学员**：Keqin Shentu

**导师**：Michael Yuan

> *「和这个社区一起工作是一次很棒的体验。我从中学到很多，不只是 Rust 和 JS 相关技能、对 Wasm 与 Node.js 更深入的理解，还有真实的开发经验。」*

### WasmEdge

OpenVINO 官方发布支持多种平台。WasmEdge 现在通过 OpenVINO 后端支持 WASI-NN 提案，但仅在 Ubuntu 20.04 上可用。在这个项目中，我们希望把 OpenVINO 的安装移植并集成到多个平台——macOS、Windows 以及多种 Linux——以配合 WasmEdge 的 WASI-NN 插件。

**学员**：Piao Ran（[实习经历博客](https://medium.com/@bagayonghuming/wasmedge-porting-openvino-on-multiple-platforms-for-the-wasi-nn-proposal-in-wasmedge-9c7f4537252d)）

**导师**：Hung-Ying Tai

> *「我非常感谢导师在这个项目中的指导。我从中学到了很多技术知识，相信对我未来很有用。也感谢 WasmEdge 社区给出的积极反馈，他们都非常认真地对待。我以后会继续关注这个社区。」*

### WasmEdge Runtime

WasmEdge 可以加载 WASM 二进制并把它实例化为 WASM 模块实例来执行。在某个用例中，我们需要把已加载的 WASM 数据结构序列化回编码后的 WASM 二进制，或者把序列化结果反序列化回 WasmEdge 中的 WASM 数据结构。我负责的是 WasmEdge 模块各 Section 的序列化工作。有了序列化机制，WasmEdge 就能更聪明地管理 WASM 二进制，比如做缓存或快照。

**学员**：[Omkar Acharekar](https://twitter.com/iam_omacharekar)（[实习经历博客](https://medium.com/@omkaracharekar12/cncf-lfx-mentorship-my-big-learning-experience-with-wasmedge-2ed41fec1307)）

**导师**：Yi-Ying He、Hung-Ying Tai

> *「2022 年秋季是我人生中变化最大的经历之一。那是一个我根本不想结束的新起点。我很喜欢做自己的项目，将来也会为自己的贡献感到自豪。我建立了很好的连接，也从导师和社区成员那里学到很多。LFX Mentorship 规划周密、执行到位，帮助我们了解开源世界的方方面面。我会永远感谢导师们持续的支持与信任。也衷心感谢 WasmEdge 社区、LFX 和 CNCF 社区，感谢你们通过带来这些精彩体验为开源世界所做的贡献。」*

### WasmEdge

**学员**：Omkar Mohanty

**导师**：Michael Yuan

> *「在担任学员期间，我学到了很多关于 WebAssembly 的知识。整体体验很好。」*

### Meshery

我的项目是「CNCF – Meshery：集成 Open Policy Agent (OPA)」。Meshery 是一个开源云原生管理平面，让你点几下就能部署和监控云原生应用、配置多达 10 种不同的 Service Mesh、运行并比较性能测试。

目标是把 OPA 集成进 Meshery，通过定义策略让用户只需声明期望状态就能控制与监控，同时借助 OPA 提供授权能力。

**学员**：Mohd Uzair Shaikh（[实习经历文档](https://docs.google.com/document/d/1aAq7HtO61DVQAkgUbePv8E7Vv2LZTnm3WGI0PVjF-8E/edit?usp=sharing)）

**导师**：Lee Calcote

> *「LFX Mentorship 提供了非常接近软件行业真实工作的体验：这 3 个月里你既在学也在用，而且全程远程。这让像我这样的在校学生能更好地理解真实世界的运作方式。这个理念本身就很棒，可选项目种类也很多。结业之后你不仅在技术上成长，还会成为一个更好的团队合作者和沟通者，并建立起可能伴随一生的连接。」*

### Kyverno

我的导师项目是导师页面里我最感兴趣的那个。我负责给 Kyverno 项目加上 JSON 日志能力以及其他一系列增强。我从代码库和我不得不用到的日志库里学到了很多模式，也对日志这个领域有了更整体的认识。这是我很有兴趣继续深入的方向。

**学员**：[Damilola Olayinka](https://www.linkedin.com/in/damilola-olayinka/)（[实习经历文档](https://docs.google.com/document/d/1zMkrTwbSZiO7UeKMtBIUbqSmHDdHO3iQjHhllzVx3CU/edit?usp=sharing)）

**导师**：Jim Bugwadia

> *「整体是一次很棒的体验。我的导师非常有帮助，随时愿意回答我的问题，尽一切努力让这个项目顺利、愉快。我已经爱上了开源和 Kyverno 社区，会继续为项目做贡献。」*

### Thanos

我的主要项目是 Thanos 中 gRPC 通信的负载均衡。不过我也为一些问题完成了若干 PR，比如裁剪 Thanos 中过长的 external labels，以及让 e2e 测试仓库中的 cadvisor 变为可选。

**学员**：Uwakmfon Utuk

**导师**：Bartek Plotka、Aditi Ahuja

> *「这个导师计划非常棒！导师们经常和我交流，我在软件工程和软技能方面都学到很多。来自导师和其他社区成员的代码评审帮我打磨了技术能力。这是我能想到的最好的开源贡献入门体验！」*

### KubeArmor

KubeArmor 是一个运行时安全项目，它根据你用 Kubernetes 原生声明式格式定义的策略来强制执行某些动作。

**学员**：[Kumar Anurag](https://twitter.com/kranurag7)（实习经历博客）

**导师**：Barun Acharya、Rahul Jadhav、Ankur Kothiwal

> *「在导师期间我学到了很多安全方面的知识，涉及 Linux capabilities、eBPF、Kubernetes RBAC、GitHub Release 与构件签名。我很感激导师们随时愿意帮忙。」*

## 全部结业学员名单

| 项目 | 导师 | 学员 |
| --- | --- | --- |
| [CNCF – KubeArmor：为 KubeArmor daemonset 使用非特权容器](https://mentorship.lfx.linuxfoundation.org/project/3cc962b4-cd8b-46ea-9c77-83304145fd51) | Rahul Jadhav、Ankur Kothiwal、Barun Acharya | Anurag Kumar |
| [CNCF – Service Mesh Performance：网络拓扑与图拓扑的收敛](https://mentorship.lfx.linuxfoundation.org/project/2c4510d6-7b73-4082-a3f4-209f61767263) | Lee Calcote、Nic Jackson | Cyrine Gamoudi |
| [CNCF – Kyverno：JSON 日志以及其他增强](https://mentorship.lfx.linuxfoundation.org/project/e5ef8032-3dd3-44c3-8746-620f4f678d60) | Jim Bugwadia | Damilola Olayinka |
| [CNCF – Thanos：Receive 支持按租户设置 external labels](https://mentorship.lfx.linuxfoundation.org/project/7a13b009-0365-4910-8fbf-9088294870fd) | Bartłomiej Płotka、Filip Petkovski、Saswata Mukherjee | Ha Anh Vu |
| [CNCF – Meshery：UI 大改版，用 Apollo/GraphQL 做状态管理](https://mentorship.lfx.linuxfoundation.org/project/7592d7db-5517-445b-95e8-14144c49e9b1) | Lee Calcote、Nithish Karthik | Harshit Dandriyal |
| [CNCF – WasmEdge：为 WasmEdge QuickJS 提供 Node API 支持](https://mentorship.lfx.linuxfoundation.org/project/4853174a-267d-4cd4-a62d-6e68d0c338b1) | Michael Yuan | Keqin Shentu |
| [CNCF – Kyverno：策略例外（Policy Exceptions）](https://mentorship.lfx.linuxfoundation.org/project/0eb98f34-bfd8-4ba1-b9e5-47fc67b6fd41) | Jim Bugwadia | Lijun Yu |
| [CNCF – Volcano：实现用于重调度的 pod 过滤链](https://mentorship.lfx.linuxfoundation.org/project/4dc62372-c04f-432f-847c-2cddd2cf786a) | Thor-wl | Lily Pei |
| [CNCF – Meshery：集成 Open Policy Agent (OPA) 与 Meshery](https://mentorship.lfx.linuxfoundation.org/project/ea439582-8c63-498d-9066-dc563ce1172e) | Lee Calcote、Ashish Tiwari | Mohd Uzair |
| [CNCF – Kyverno：启用资源清理](https://mentorship.lfx.linuxfoundation.org/project/25e0fa72-8260-4c6f-819b-d87b865e58f2) | Shuting Zhao | Nikhil Sharma |
| [CNCF – Service Mesh Performance：自适应负载控制器](https://mentorship.lfx.linuxfoundation.org/project/9959277e-eefc-4c88-83b6-e8c4b011d557) | Lee Calcote、Xin Huang | Nishant Mittal |
| [CNCF – KubeArmor：为 KubeArmor 增加 BTF 与 BPF CO-RE 支持](https://mentorship.lfx.linuxfoundation.org/project/d61e1b05-2a4f-432d-b715-57c818b3e120) | Rahul Jadhav、Ankur Kothiwal、Barun Acharya | Nishanth R |
| [CNCF – WasmEdge：支持在 WasmEdge 中序列化与反序列化](https://mentorship.lfx.linuxfoundation.org/project/da1162c6-2aaf-496f-9f23-a96a3e52c277) | Hung-Ying Tai、Yi-Ying He | Omkar Acharekar |
| [CNCF – WasmEdge：面向 Wasm 的 OpenCV SDK](https://mentorship.lfx.linuxfoundation.org/project/17fc622c-5674-4381-b597-2f49409fda01) | Michael Yuan | Omkar Mohanty |
| [CNCF – WasmEdge：为 WASI-NN 提案在多个平台移植 OpenVINO](https://mentorship.lfx.linuxfoundation.org/project/d01efa41-87a7-4f34-adfe-63c7bab7c1ca) | Hung-Ying Tai、Yi-Ying He | Ran Piao |
| [CNCF – Volcano：为重调度插件挑选合理的被驱逐 pod](https://mentorship.lfx.linuxfoundation.org/project/9f0d56c0-9781-4912-988f-86443b0dd161) | Thor-wl | Rose Zhen |
| [CNCF – TAG Network and Observability：Kubernetes 本体与子图模块设计](https://mentorship.lfx.linuxfoundation.org/project/df449a23-ac20-4ee9-8a2c-e0e5d08ba727) | Lee Calcote、Matt Young | Ruturaj Mohite |
| [CNCF – Cilium：改善 Cilium/Hubble/Tetragon 发布流程的安全态势](https://mentorship.lfx.linuxfoundation.org/project/680e32e5-d056-46fa-a94d-4af453d4e81d) | André Martins | Sandipan Panda |
| [CNCF – TAG Contributor Strategy：导师工作区（Mentoring Workspaces）](https://mentorship.lfx.linuxfoundation.org/project/2f5582f4-6cfa-41af-88d2-2bfdd8768756) | Hippie Hacker、Caleb Woodbine | Sanskar Bhushan |
| [CNCF – Thanos：Thanos 中 API 通信的负载均衡](https://mentorship.lfx.linuxfoundation.org/project/de2d206e-32cc-45da-bc5a-1fbc7bc1f5c8) | Bartłomiej Płotka、Aditi Ahuja | Uwakmfon Utuk |
| [CNCF – Devfile：在 spec API 中增加 Compose 文件支持 II](https://mentorship.lfx.linuxfoundation.org/project/8b4aeab0-f891-4a67-a510-61393ca38520) | Mario Loriedo | Vedant Kakde |
| [CNCF – Kyverno：为 subresources 提供更多支持](https://mentorship.lfx.linuxfoundation.org/project/9ac41a72-62f4-48e9-8630-5f9be261e2bf) | Shuting Zhao | Vyom Yadav |
| [CNCF – Vitess：改进求值引擎](https://mentorship.lfx.linuxfoundation.org/project/29ec853c-3ab9-4457-ac91-d273fa073d49) | Vincent Marti | Weijun Huang |
| [CNCF – Karmada：实现可配置的资源解释器](https://mentorship.lfx.linuxfoundation.org/project/40b17a86-e470-4406-b7f0-731e689a39f4) | Ren Hongcai | Yukun Zhang |

> 💡 **译注**：为什么一篇「祝贺名单」值得翻译？因为 LFX 的项目标题其实是一份**按项目划分的工程议题快照**。比如 WasmEdge 这一期五个名额全在「能力边界」上——Node API 兼容、序列化/快照、多平台 OpenVINO、OpenCV SDK——说明 2022 年底 WASM 运行时竞争的关键不是跑得快，而是「能不能复用既有生态」。同理，Kyverno 的四个名额分别是日志、策略例外、资源清理、subresources，全是把准入控制器从「能拦」推进到「能在生产里运营」的补课项。看名单比看宣传稿更能判断一个项目当下缺什么。

---

## 总结

- **规模与结构**：24 位学员、24 个项目、三类成熟度（毕业/孵化/沙箱）同场，说明 LFX 的定位是「生态整体的人才管道」而非只服务头部项目。
- **WasmEdge 是本期最大雇主**：5 个项目全部围绕「让 WASM 运行时接上已有生态」（Node.js API、OpenVINO 多平台、OpenCV、序列化），方向非常集中。
- **安全与策略类占比高**：Kyverno ×4、KubeArmor ×2、Cilium ×1，主题从策略例外、资源清理到 BTF/CO-RE、非特权 daemonset、发布流程签名，都是落地时才暴露的细节问题。
- **学员自述的共性**：真正的收获是代码评审、社区沟通、发布与签名流程这类工程实践，而不是单一技术点；「导师随时可问」被反复提及。
- **想申请下一期的人**：项目标题里写的往往是一个窄口子，但配套的社区与导师网络是完整的入口；先读 [cncf/mentoring](https://github.com/cncf/mentoring) 里的历史项目，比看宣传材料更有效。
