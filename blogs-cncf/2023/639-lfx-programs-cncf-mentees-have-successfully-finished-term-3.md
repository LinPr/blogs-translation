# LFX 项目的 CNCF 学员顺利完成第三期！

> 原文标题：LFX Program’s CNCF mentees have successfully finished Term 3!
> 原文链接：https://www.cncf.io/blog/2023/12/14/lfx-programs-cncf-mentees-have-successfully-finished-term-3/
> 发布日期：2023-12-14
> 原文作者：CNCF staff

---

## 核心要点

- 第三期（2023 年 9 月至 11 月）共有 **34** 名学员从 LFX 导师计划毕业，分布在 CNCF 的毕业、孵化与沙箱项目中。
- 参与项目覆盖 Carvel、CRI-O、Istio、Jaeger、Karmada、Konveyor、OpenKruise 等，从文档、测试到运行时特性都有实际代码产出。
- 几个可验证的产出示例：Jaeger UI 升级到 React 18、conmon-rs 新增 journald 与 json 日志驱动、Kyverno 孵化出 e2e 工具 Chainsaw、WasmEdge 做出 FFmpeg 插件。
- 学员成果按「上游可合并」衡量，而不是按学习时长：多数人提交了 PR、补了单元测试、写了文档，部分人成为仓库的 code owner。
- 招募与项目列表持续开放，后续期次的项目清单在 CNCF mentoring 仓库中按 term 维护。

## 导读

这是 CNCF 每期导师计划的结业通报：34 名学员用三个月时间在 20 多个 CNCF 项目里完成了具体的上游工作。文章的价值不在祝贺本身，而在于它给出了一批「三个月能做出什么」的样本——从升级一个六年未动的 React 前端，到给 Rust 写的容器运行时监控器补日志驱动，再到从零孵化一个被项目采纳的 e2e 工具。如果你在考虑参与下一期，或想说服团队投入时间做开源，这些案例就是最好的论据。

---

我们非常高兴地祝贺 **34 名学员**在过去的三个月中与多个 CNCF 项目合作，成功从 LFX 项目中毕业！

学员们有机会参与我们毕业、孵化与沙箱项目中的许多不同项目，包括 Carvel、CRI-O、Istio、Jaeger、Karmada、Konveyor、OpenKruise，以及[更多项目](https://github.com/cncf/mentoring/tree/main/programs#term-3-september---november)！

关于成功完成该计划的 CNCF 项目、导师与学员的更多细节，见下文以及我们的[网站](http://mentoring.cncf.io)。

> 💡 **译注**：为什么结业通报里列出的成果大多是「补单元测试、写 API 文档、加一个日志驱动」这类不起眼的任务？因为对维护者来说最缺人的地方往往不是写新特性，而是这些有明确边界、可被 review、又不需要半年上下文积累的工作——它们正好匹配三个月的周期。也正因为任务被切到这个粒度，学员的产出才可能直接合入上游，而不是停在一个没人维护的分支上。这是导师计划能在有限时间里产生真实代码的原因，也是它和「实习生跟着做副项目」最大的区别。

## 学员亮点

### KubeArmor

*我把工作重点放在扩展 KubeArmor 的支持范围，纳入 K0s 与 Red Hat MicroShift 平台，并成功让 KubeArmor 能够保护运行在这些边缘 Kubernetes 平台上的工作负载。*

**学员：**[Anurag Rajawat](https://linkedin.com/in/anurag-rajawat)（关于导师计划的个人[博客](https://anurag-rajawat.hashnode.dev/the-lfx-mentorship)）

**导师：**Barun Acharya、Ankur Kothiwal、Rudraksh Pareek、Anurag Kumar

> "LFX 导师计划是一段带来转变的经历，它同时推动了我在技术能力与软技能上的成长，让我成为一名更好的工程师。"

### OpenKruise

*我通过编写一段自定义 Lua 脚本评估 OpenKruise 工作负载的健康状态，实现了增强版的 ArgoCD 集成，并把这段脚本提交到了 ArgoCD 仓库。此外，我还改进了 Helm 集成：专门构造了一个 job 容器，用于在 helm install 与 upgrade 过程中检查 OpenKruise 工作负载的健康状态。*

**学员：**[Mahesh Kasbe](https://www.linkedin.com/in/maheshkasbe/?originalSubdomain=in)（关于导师计划的个人[博客](https://maheshkasbe.hashnode.dev/linux-foundation-mentorship-my-lfx-journey-with-openkruise-project-2023)）

**导师：**Zhen Zhang

> *"参与 LFX 导师计划是一段充实且带来转变的经历，在云原生技术这个动态领域里促成了深刻的成长。这个计划为结构化学习、动手实践与有意义的协作提供了出色的平台。导师这一环在我的成长中起了关键作用，在穿行于 CNCF 生态中的各种项目与挑战时，给了我宝贵的指导、洞见与鼓励。这个计划注重实践、面向真实问题，让我得以扩展技能、加深对云原生概念的理解，并真正为有影响力的项目做出贡献。在技术之外，导师计划还带来了广泛的社交机会，让我在这个活跃的 CNCF 社区里建立连接与关系。总的来说，LFX 导师计划不仅强化了我的专业能力，也点燃了我对持续学习、并对不断演进的云原生技术图景持续贡献的长久热情。"*

### Jaeger

*这个项目是把 Jaeger UI 的 React 代码库升级到最新版本，也就是 React v18。这包括 redux、ant-design、query-parser 等所有依赖。*

*项目的重头是修复那些因主要依赖包的 API 变化而引出的错误，比如 react-redux、ant-design 库。Jaeger UI 的代码库写于大约六到七年前，那时还没有 React Hooks 与函数式组件。React v16 发布之后，情况变化很大，引入了大量破坏性变更。*

**学员：**[Ansh Goyal](https://www.linkedin.com/in/thisisanshg/?originalSubdomain=in)（关于导师计划的个人[博客](https://hacktechhub.com/experience-at-cncf-jaeger-under-the-lfx-mentorship-program/)）

**导师：**Yuri Shkuro

> *"开始这段旅程时的感觉非常棒、非常兴奋！而现在我已经走到终点，从 LFX 导师计划毕业，写下这篇博客。一切都很好，超出了我的预期——在这三个月里尤其如此！我要感谢我的导师 Yuri Shkuro 在整个项目过程中给予的出色支持。也衷心感谢整个 Jaeger 维护者团队、LFX 与 CNCF 社区，没有他们，既不会有这个项目，也不会有这个计划。"*

### Litmus

*在我的 LFX 导师项目里，我专注于为 Chaoscenter 的认证服务器与 Web 界面编写单元测试，确保功能健壮、可靠。此外，我为 Chaoscenter 的 REST API 编写了完整文档，提升了它对后续开发者的可访问性与清晰度。*

**学员：**[Magnim Thibaut Freedisch Batale](https://www.linkedin.com/in/magnim-thibaut-batale-905843208/?trk=public_profile_browsemap&originalSubdomain=rw)（关于导师计划的个人[博客](https://dev.to/freedisch_10/embarking-on-a-professional-growth-adventure-insights-from-my-lfx-mentorship-program-at-litmuschaos-5cbc)）

**导师：**Sayan Mondal、Saranya Jena

> *"LFX 导师计划是我这一年里收获最大的经历。它把我从一个开源新手，变成一个有能力做出有意义改进、有信心的贡献者。这段经历加深了我对编写测试用例的技术理解，也帮我建立了对自己代码的洞察。我学到的是：只要有足够的精力与时间，任何事都能做到。"*

### Karmada

*我的项目是把 Karmada 的 API 文档加入官网。挑战在于写一个脚本，从代码库自动生成这些文档。*

**学员：**[Mohammed Affan](https://www.linkedin.com/in/mohammedaffan7/)（关于导师计划的个人[博客](https://mohammedaffan.medium.com/my-journey-of-cncf-mentorship-and-open-source-c93368e44f08)）

**导师：**Zhen Chang

> *"我在导师计划中的旅程真的很棒。与经验丰富的软件工程师协作，给了我极好的学习机会。在整个项目里，我获得了诸如编写 Go 脚本、用 Go 处理 Swagger 文件这类宝贵技能。与导师们进行有意义的交流，进一步丰富了我的经历。*
>
> *我还得到了在 Karmada 社区会议上介绍「如何加入 API 文档」方案的机会。"*

### CRI-O（conmon-rs）

*Conmon-rs 是一个用 Rust 编写的 OCI 容器运行时监控器，用来替代原本用 C 编写的 Conmon。我的任务是实现基于 journald 与 json 的日志驱动（同样用 Rust 写），因为此前只有 CRI logger 的默认格式，而我们希望也能拿到其他格式的日志。*

**学员：**[Yash Sharma](https://www.linkedin.com/in/yash-sharma-130986165/)（关于导师计划的个人[博客](https://medium.com/@ys282785/my-experience-as-an-lfx-mentee-for-the-project-cri-o-conmon-rs-537f662205d6)）

**导师：**Peter Hunt、Sascha Grunert

> *"我很高兴成功完成了 LFX 导师计划。这是一段收获极大的旅程，让我学到了很多新技能，也深入探索了 Conmon-rs。做 Conmon-rs 尤其有助于提升我的 Go 与 Rust 能力，也让我更从容地在大型代码库中穿行并为其增加价值。我非常感谢导师 Peter Hunt 与 Sascha Grunert 的宝贵指导与专业经验，以及在整个旅程中对我的支持。"*

### Litmus

*我的 LFX 导师项目围绕提升 LitmusChaos（CNCF 孵化项目）的 litmusctl 工具展开。在这 12 周里，我细致地改造了 litmusctl 的交互模式，通过引入 Go 接口与完整的单元测试提升了代码质量，并把它的依赖从 kubectl 迁移到 client-go。我的贡献还延伸到提升可获取性：我把 litmusctl 加入各类包管理器，并编写了一份完整的本地开发环境搭建指南。这种做法不仅提升了 litmusctl 的易用性，也浓缩了我在活跃的 LitmusChaos 社区中的沉浸式学习与协作经历。*

**学员：**[Deep Poharkar](https://www.linkedin.com/in/deep-poharkar-96202b229/)（关于导师计划的个人[博客](https://deep07.hashnode.dev/open-source-odyssey-my-lfx-mentorship-constellation)）

**导师：**Sarthak Jain、Neelanjan Manna、Saranya Jena

> *"LFX 导师计划是一段不可思议的旅程，对像我这样的新手来说是最好的学习体验。仅仅三个月，我就对开源获得了宝贵的洞察，时间在有影响力的贡献与新知识中飞快流逝。这是一段充实而迅捷的冒险。"*

### Kubernetes

*Kubernetes 使用 OpenBuildService 平台管理和发布其发行包。但它依赖命令行工具 'osc'，并有大量手工任务。这个 Kubernetes 的 LFX 导师项目专注于构建一个 Golang 库与一个 CLI 工具，用来与 OpenBuildService 平台交互，把这些手工任务（比如创建包、子项目等）自动化。*

**学员：**[Nitish Kumar](https://www.linkedin.com/in/nitishkumar06/?originalSubdomain=in)（关于导师计划的个人[博客](https://nitishblog.hashnode.dev/lfx-mentorship-experience-kubernetes)）

**导师：**Marko Mudrinic、Carlos Panato

> *"与 LFX 导师计划的整体体验非常好，我真的很享受学习并参与这个项目的过程。导师 Marko 与 Carlos 非常友善，在我遇到困难时一路给予指导。我会推荐任何人去参加 LFX 导师计划，它不仅教你如何写出好代码、如何有逻辑地思考，还让你从导师那里获得大量对职业发展有益的宝贵建议——尤其当你刚刚起步时。"*

### WasmEdge Runtime

*Wasm 运行时缺少 AVX，优化能力也有限，因此纯 Wasm 的 FFmpeg 效率不高。为解决这个问题，我们在 WasmEdge 中开发了一个 FFmpeg 插件，并配上 Rust SDK。FFmpeg 插件把计算密集的任务卸载到宿主系统，再把结果返回 WasmEdge 运行时。用户通过 Rust SDK 在 Wasm 中与插件交互，从而在处理媒体文件时获得接近原生的性能。*

**学员：**[Hrushikesh Rao Naidnur](https://www.linkedin.com/in/hrushikesh-rao-7741311b0/?originalSubdomain=in)（关于导师计划的个人[博客](https://docs.google.com/document/d/16K4dZITktaTaIP0_-8hggs6D8-r6EBzQtbMJcLETpUg/edit?usp=sharing)）

**导师：**Michael Yuan

> *"我很幸运能与经验丰富的导师共事。我获得的知识无疑会让我在未来的职业生涯中受益。我期待为开源项目做出更多贡献！"*

### Kyverno

*我的 LFX 导师项目围绕推进 Kyverno 中 Kubernetes 准入控制的集成展开。主要目标是完成一项新的准入控制特性，用来增强 Pod Security Standards。起初 Kyverno 支持 validate.podSecurity 规则，允许用户把整套 Pod Security Standards 应用到选定资源上。而我的工作聚焦于细化 Kyverno：引入基于 restrictedFields 及其对应排除值的更细粒度排除支持。这不仅提升了 Pod Security Standards 的精确性与灵活性，也缩小了共享集群环境中的攻击面，在满足合规与监管要求方面起了关键作用。在这 12 周里，我做了补丁、准备了待合并的 pull request，并编写了完整文档，确保实现健壮高效，为 Kyverno 项目的持续成功做出贡献。*

**学员：**[Gurmannat Sohal](https://www.linkedin.com/in/gurmannat-sohal-8ab0a6226/?originalSubdomain=in)（关于导师计划的个人博客）

**导师：**Shuting Zhao

> *"我在 LFX 导师计划中的经历极其充实、带来转变。在导师 Shuting Zhao 的指导下做 Kyverno 项目，让我对开源开发与 Kubernetes 的细节获得了宝贵洞察。这 12 周充满挑战，推动我扩展技术能力，从编写完整测试到处理 CI 测试问题。Kyverno 社区内部的支持与协作——包括导师与其他项目维护者——营造了良好的学习与成长氛围。这段经历不仅增强了我在真实项目中做贡献的信心，也加深了我对更广泛开源生态的理解。我很感激这次机会，并期待继续作为开源社区的活跃成员前行。"*

### Carvel

*我的项目是让 imgpkg 符合 OCI 规范中「把 OCI 镜像表示为 tar」的部分。在实现这个新的 oci-tar 格式的同时，项目还覆盖了「保存为 tar」与「推送到 registry」的功能，以及可选地拷贝所有引用的镜像。后来我们把这项能力扩展到 kctrl：可以创建包仓库的 tar 版本，而不必把 OCI 镜像推到 registry。*

**学员：**[Ashish Kumar](https://www.linkedin.com/in/ashpect/)（关于导师计划的个人[博客](https://ashpect.notion.site/Experience-as-LFX-mentee-at-Carvel-487834c6a0294439aee33766c3ad732b?pvs=4)）

**导师：**Renu Yarday

> *"跳进开源软件的场景，就像跳进一片充满无限可能的池子，刺激程度无以复加——而这个计划确实做到了这一点。通过 LFX 导师计划，这段极好的学习经历提升了我的技能，也打磨了我的开发者思维。它还给了我可替代的经历：如何承诺投入一个项目、如何复盘、如何迭代、如何为自己的工作负责，并以主动的姿态面对它。导师们的支持与知识推动我成长，让我更有能力为 CNCF 生态做贡献，也让我能做出真实世界里有影响力的改变。"*

### Kyverno

*在 LFX 期间，我们起初在改进 kUTTL，但遇到了很多挑战，于是中途另起了一个项目，结果非常顺利——我现在是这个仓库的 Code Owner，并决定在 LFX 结束后继续做下去。我相信我们做的事很棒，而且真的解决了一个真实世界的问题。我们创建的 e2e 工具 Chainsaw 已被 Kyverno 采纳，目前还有不少其他人在关注它。就像我与 Kyverno-Chainsaw 一起开启了一段新旅程。*

**学员：**[Shubham Gupta](https://www.linkedin.com/in/shubham-gupta-8b1168244/)（关于导师计划的个人[博客](https://docs.google.com/document/d/1KKGqyEqQgPrQnGXDB6WiDbCVLS2LnVCgNcJoweXKJ6g/edit?usp=sharing)）

**导师：**Charles-Edouard Brétéché

> *"LFX 导师计划非常适合那些来自没有实习项目的大学、也确实需要这类计划支持的人。学生得到做真实项目的机会，社区得到一位了不起的贡献者。这对开源社区与学生是双赢。"*

### Volcano：在 Volcano 中构建新的弹性资源配额机制

*设计并实现一种新的分层弹性资源配额机制，支持资源借用与出借，以提升多租户环境下的集群利用率。*

**学员：**[Zhuoqi Huang](https://www.linkedin.com/in/zhuoqih/)（关于导师计划的个人博客）

**导师：**William Wang

> *"这很有挑战，但也给了我广泛考察基于 kube 的批处理系统的机会与实操经验，回报很大。"*

## 学员完整名单

|  |  |  |
| --- | --- | --- |
| **导师项目** | **导师** | **学员** |
| [CNCF – Carvel：kctrl 支持把包仓库导出为 tar](https://mentorship.lfx.linuxfoundation.org/project/91398424-f095-4b85-bb0f-e7c56e777ea0) | Soumik Majumder, Renu Yarday | Ashish Kumar |
| [CNCF – CRI-O：为 conmon-rs 增加更多日志驱动](https://mentorship.lfx.linuxfoundation.org/project/99274b1a-694b-4af5-b7ca-39311f38a646) | Peter Hunt, Sascha Grunert | Yash Sharma |
| [CNCF – CRI-O：CRI stats KEP](https://mentorship.lfx.linuxfoundation.org/project/cb189d71-3943-450a-9d5f-d71bd66d73c9) | Peter Hunt, Sohan Kunkerkar, Sascha Grunert | Mohamed Abdelfatah |
| [CNCF – Istio：Ambient Mesh 文档](https://mentorship.lfx.linuxfoundation.org/project/89ee4357-dd58-4e15-a601-c411742a587c) | Lin Sun | Faeka Ansari |
| [CNCF – Istio：实现性能测试](https://mentorship.lfx.linuxfoundation.org/project/bbebd511-1a3e-4c4f-b106-2f09690825c5) | Lin Sun, Andrea Y Ma | Shuayb popoola |
| [CNCF – Jaeger：为 Jaeger 提供 Elasticsearch 8 的官方支持](https://mentorship.lfx.linuxfoundation.org/project/37cf2714-668d-4014-ac44-953f70f9dc8e) | Yuri Shkuro | Yashwanth Reddy |
| [CNCF – Jaeger：把 Jaeger UI 的三个独立图视图合并为一个](https://mentorship.lfx.linuxfoundation.org/project/1e67c90b-de3e-4c4e-a2be-a5583a948864) | Yuri Shkuro, Yash Sharma | Prathamesh Mutkure |
| [CNCF – Jaeger：把 Jaeger UI 升级到最新版 React.js](https://mentorship.lfx.linuxfoundation.org/project/83cc55fe-b97a-4195-8dd2-cc9aed7e509c) | Yuri Shkuro | Ansh Goyal |
| [CNCF – Karmada：在官网加入 Karmada API 文档](https://mentorship.lfx.linuxfoundation.org/project/54940f04-54b8-41ee-94bf-153f977b31e7) | Zhen Chang, Hongcai Ren | Mohammed Affan |
| [CNCF – Karmada：支持自动提升依赖资源](https://mentorship.lfx.linuxfoundation.org/project/60b43efd-79e0-457e-989f-d4d59d55d8a6) | Wei Jiang, Hongcai Ren | Haiyu Zuo |
| [CNCF – Konveyor：把 Move2Kube 编译成 WASM/WASI 并在浏览器中运行](https://mentorship.lfx.linuxfoundation.org/project/c2b5f721-2666-4d9e-85d6-7bedae27e144) | Harikrishnan Balagopal, Mehant Kammakomati | Prakhar Agarwal |
| [CNCF – Konveyor：扩展检测已废弃 Kubernetes API 用法的用例](https://mentorship.lfx.linuxfoundation.org/project/989d0ad3-976a-4514-b2fc-34e9e6081567) | Emily McMullan, Jonah Sussman, John Matthews | Parthiba Hazra |
| [CNCF – Konveyor：Move2Kube 高级资源支持——ArgoCD、Tekton、StatefulSet 等](https://mentorship.lfx.linuxfoundation.org/project/b9aad4e2-d9c7-405e-8482-5aced0a4ecdb) | Akash Nayak, Harikrishnan Balagopal | Soumil Paranjpay |
| [CNCF – Konveyor：Move2Kube WASM Transformer](https://mentorship.lfx.linuxfoundation.org/project/ec286a9e-e48d-4c83-a991-9c79a4ec213a) | Harikrishnan Balagopal, Mehant Kammakomati | Vamsi Satyasi |
| [CNCF – KubeArmor：扩展支持矩阵并记录用例](https://mentorship.lfx.linuxfoundation.org/project/eba8fbf7-848b-4d69-8b0e-b6852acc7755) | Anurag Kumar, Barun Acharya, Ankur Kothiwal | Anurag Rajawat |
| [CNCF – KubeEdge：在官网加入案例中心](https://mentorship.lfx.linuxfoundation.org/project/12dda5ae-a123-4e2a-985c-13d33f8a25f0) | Shelley Bao, Fisher Xu | Jingning Du |
| [CNCF – KubeEdge：在 killercoda 中支持最新版本的安装演示](https://mentorship.lfx.linuxfoundation.org/project/36bfe273-9059-47e0-88f7-afb38b2d9ebb) | Fisher Xu | sarthak negi |
| [CNCF – Kubernetes：构建与 OpenBuildService 交互的 Go 库与 CLI](https://mentorship.lfx.linuxfoundation.org/project/47f53d22-ff5c-4479-b701-3ca3dbc7df0a) | Carlos Panato, Marko Mudrinić | Nitish Kumar |
| [CNCF – Kubescape：为 Kubescape 构建准入控制器](https://mentorship.lfx.linuxfoundation.org/project/271852c6-3348-4ec7-bf09-035913b1c86e) | Craig Box, Ben Hirschberg | Anant Vijay |
| [CNCF – Kubescape：升级 Kubescape controls 的文档发布流水线](https://mentorship.lfx.linuxfoundation.org/project/ccd3fc5f-a0a9-441f-bd4c-5caae8ab6509) | Ben Hirschberg, Craig Box | Rohit T |
| [CNCF – Kyverno：Kyverno Kuttl 增强](https://mentorship.lfx.linuxfoundation.org/project/919e8b57-8fc1-4f61-8bc8-3c8b06dd5e7a) | Charles-Edouard Brétéché | Shubham Gupta |
| [CNCF – Kyverno：Pod Security Admission 集成之二](https://mentorship.lfx.linuxfoundation.org/project/a7f754b4-5c8c-48a3-8f5f-b3ff6307b0f4) | Shuting Zhao | Gurmannat Sohal |
| [CNCF – Kyverno：Policy Exceptions 2.0](https://mentorship.lfx.linuxfoundation.org/project/7ffb0f63-e1e4-477b-ab0c-a69cb681f112) | Jim Bugwadia, Mariam Fahmy | Rakshit Gondwal |
| [CNCF – LitmusChaos：改进 Chaoscenter Web 与认证服务器——补充单元测试、增强 GQL API、更新 API 文档](https://mentorship.lfx.linuxfoundation.org/project/237b7300-d749-4f14-bd4c-9375e5ec39b6) | Sarthak Jain, Neelanjan Manna, Sayan Mondal | MAGNIM THIBAUT FREEDISCH BATALE |
| [CNCF – LitmusChaos：改进 litmusctl 的 UX 与代码库，并增加新功能](https://mentorship.lfx.linuxfoundation.org/project/fde90e7f-0410-4b84-ad9c-99f7139267ed) | Saranya Jena, Sayan Mondal, Neelanjan Manna | deep poharkar |
| [CNCF – Meshery：全面改造 UX 设计系统](https://mentorship.lfx.linuxfoundation.org/project/a61f6cdb-98b4-43c9-8ca2-ea9bb5d5c470) | Lee Calcote, Ritik Saxena | Milan Saxena |
| [CNCF – Meshery：把 Meshery Catalog 制品打包为 OCI 镜像](https://mentorship.lfx.linuxfoundation.org/project/aff716df-c257-4ead-8b48-39a3f9272b7f) | Lee Calcote, Uzair Shaikh | Senali Dilumika |
| [CNCF – Meshery：基于 WASM 的 OPA 策略评估（Rego）](https://mentorship.lfx.linuxfoundation.org/project/9faff011-1027-49c0-aa37-8d5be7208d6f) | Lee Calcote, Abhishek Kumar | Aabid Sofi |
| [CNCF – OpenKruise：把 OpenKruise 工作负载与 ArgoCD 和 Helm 集成](https://mentorship.lfx.linuxfoundation.org/project/f603a2e7-9af2-40b2-a74f-109cad843de1) | Zhang zhen, Zhao Mingshan | Mahesh Kasbe |
| [CNCF – Thanos：在 Thanos 中实现 fan-out 查询可观测性](https://mentorship.lfx.linuxfoundation.org/project/5a96f43c-d858-40c2-b556-2770ba6b03d4) | Giedrius Statkevičius, Saswata Mukherjee | A Dattatreya Varma |
| [CNCF – Vitess：继续迁移到 React 并增强既有前端 UI](https://mentorship.lfx.linuxfoundation.org/project/10d70edd-60ec-409b-8801-0fb752501b12) | Florent Poinsard | Spandan Barve |
| [CNCF – Volcano：在 Volcano 中构建新的弹性资源配额机制](https://mentorship.lfx.linuxfoundation.org/project/ffbb6bb3-b9d1-4e96-9f72-4a0566f6b0c3) | William Wang, Lei Wu (Thor Wu) | Zhuoqi Huang |
| [CNCF – WasmEdge：创建 ffmpeg 插件](https://mentorship.lfx.linuxfoundation.org/project/41a8bf79-a903-4c03-afb7-256fd373c0b0) | Michael Yuan | Hrushikesh Rao |
| [CNCF – WasmEdge：为 YOLO 模型创建 Rust crate](https://mentorship.lfx.linuxfoundation.org/project/63adcf97-cd3e-4c96-a5fc-6076b5a5d511) | Michael Yuan | Charles Schleich |

---

## 总结

- **衡量标准是「上游留下了什么」。** 34 名学员的产出以可合并的 PR、单元测试、文档与工具度量，而不是以学习时长度量——Chainsaw 被 Kyverno 采纳、litmusctl 依赖从 kubectl 迁到 client-go，都是能长期存在的改动。
- **项目类型跨度是这类计划的价值所在。** 同一期里既有前端现代化（Jaeger UI 升级 React 18）、运行时内部改造（conmon-rs 日志驱动），也有边缘平台适配（KubeArmor 支持 K0s/MicroShift）与文档工程（Karmada API 文档自动生成）。
- **「中途换题」并不等于失败。** Kyverno 那组最初做 kUTTL，遇到困难后改成做 Chainsaw，结果是学员成为仓库 Code Owner、工具被上游采纳——这说明导师计划容得下方向调整。
- **对参与者的实际门槛：** 需要能在 12 周内持续投入，并接受工作以 PR 评审节奏推进；技术栈要求随项目而变（Go、Rust、React、Lua、Swagger 都在本期出现）。
- **下一期的入口在 CNCF mentoring 仓库。** 项目清单按 term 维护，具体项目、导师与时间安排以那里的列表为准。
