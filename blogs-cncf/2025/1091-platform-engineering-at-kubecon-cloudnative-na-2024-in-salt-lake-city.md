# KubeCon + CloudNative NA 2024（盐湖城）上的平台工程

> 原文标题：Platform engineering at KubeCon + CloudNative NA 2024 in Salt Lake City
> 原文链接：https://www.cncf.io/blog/2025/01/15/platform-engineering-at-kubecon-cloudnative-na-2024-in-salt-lake-city/
> 发布日期：2025-01-15
> 原文作者：Mathieu Benoit

---

## 核心要点

- 作者在 SLC 这一届 KubeCon 前后（含 Rejekts、PE Day、ArgoCon、AppDeveloperCon、WasmCon、OpenTofu Day、BackstageCon、OpenShift Commons）共梳理出 **45 场**与平台工程相关的演讲，其中 **6 场**被标为「值得优先看」。
- 十年之后 KubeCon 的共识仍是：**「Kubernetes 是构建平台的平台」**，改进空间在「提供正确的抽象，只聚焦业务价值」与「把复杂度与工作负载增长解耦」。
- 安全议题无处不在且难以落地，作者的判断是 **Shift down to the Platform**——把安全能力下沉到平台统一抽象与标准化，而不是继续向开发者「左移」加认知负担。
- 开发者门户被重新定义：它是平台的**前端**，本身也应该当作一个**产品**来运营，要有 PM、有路线图、有度量。
- 讨论焦点已从「找参考架构」转向 **build vs buy**——参考架构（如 CNOE）随处可得，真正的问题是「能不能不重复造轮子地加速自建 IDP」。
- 6 场「高价值」演讲来自 The New York Times、U.S. Bank、Intuit、Frost Bank、NatWest Bank、Monzo、Saxo Bank、Fidelity International 等，共同点是**按自身成熟度讲经验，而不是讲工具**。

## 导读

这是一篇 KubeCon NA 2024 的平台工程「全景清单」：作者 Mathieu Benoit 以 CNCF Ambassador 与 Score 维护者的身份，把盐湖城这一周里所有与平台工程相关的场次、公告和演示整理成了一份带摘要的索引。文章的价值不在观点本身，而在于它给出了一张**可执行的地图**——哪 6 场值得优先看、哪些公告改变了生态格局、哪些公司已经走到「按成熟度度量平台价值」的阶段。如果你要判断 2025 年平台工程的重心在哪里，这篇是最省时间的入口。

---

KubeCon NA 2024 在盐湖城，太棒了！

和以往一样，我见到了老朋友，也结识了新朋友，并就平台工程与云原生整体做了很多深入交流。我在 Humanitec 展台履行了展位职责，交付了一场 workshop，也做了几个演讲（Cloud Native Rejekts 与 TAG App Delivery Kiosk）。这个社区的能量太足，非常鼓舞人。

和 [KubeCon Chicago](https://medium.com/@mabenoit/platform-engineering-maturity-kubecon-na-2023-1057ffa77223) 与 [KubeCon Paris](https://medium.com/@mabenoit/platform-engineering-kubecon-paris-2024-1da02e6247e2) 之后一样，我喜欢把 KubeCon 上围绕平台工程的场次与公告尽量都记录下来——不是「大部分」，而是「全部」。这次轮到盐湖城了！

耐心一点，本文会覆盖这些内容：

- tl,dr
- 一般性公告
- Cloud Native Rejekts
- TAG App Delivery
- Platform Engineering Day
- ArgoCon
- AppDeveloperCon、WasmCon、OpenTofu Day、BackstageCon
- OpenShift Commons
- KubeCon
- Score & Humanitec
- 边做边学（Backstage、Sigstore、Dagger）
- 下一批活动
- 其他人的 KubeCon 回顾

## tl,dr

- 即使已经十年，Kubernetes 到「那个程度」了吗？[在这场 panel](https://youtu.be/BOjXyD_kTfw?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7) 上，Lachlan 和 Bailey 与 Kelsey 的共识是：「***Kubernetes 是一个用来构建平台的平台***」。而且仍有改进空间：「*提供正确的抽象，只聚焦为业务交付价值*」，以及「*把复杂度与工作负载的增长解耦*」。
- 安全无处不在，在云原生世界里依然难以搭建与控制，但你的平台可以把它大部分抽象并标准化掉。**Shift down to the Platform！**
- Kubernetes 是构建平台的平台，而 **AI 与 WebAssembly** 是两类非常热门、你的平台可以支撑与承载的工作负载。
- 开发者门户是整体平台工程举措中的关键一环，它是平台的**前端**。**开发者门户**同时也应该被视为一个独立**产品**：有产品经理、有路线图，等等。Backstage 很受欢迎，但仍需要投入做定制实现与集成。
- 构建内部开发者平台（IDP）的参考架构比以往任何时候都更容易找到。但我现在看到讨论越来越多地转向这些参考架构中关键组件的 **build vs buy**：*我能不能在不重复造轮子的前提下，优化并加速自建 IDP？*
- 我列出了**本次 SLC KubeCon 前后所有会议中与平台工程相关的 45 场演讲**。→ 其中 6 场真正抓住了我的注意力。它们基于各自在平台工程举措上已达到的成熟度分享了经验教训。往下找带「(💡❤️)」标记的就是。你会看到来自 **The New York Times**、**U.S. Bank**、**Intuit、Frost Bank、NatWest Bank、Monzo、Saxo Bank、Fidelity International** 等机构的好故事。

> 💡 **译注**：这里反复出现的「shift down to the platform」是相对于流行的「shift left」提出的。shift left 把测试、安全扫描等责任推到开发者的工作流里，认知负担由开发者承担；shift down 则把这些能力沉到平台层，用默认值、策略即代码和标准化组件来实现，开发者不感知但自动受益。作者之所以强调这点，是因为安全左移在实践中经常变成「把工具扔给开发者」，而下沉才真正降低总体负担。

## 首先，一些一般性公告

以下是我记录到的一些平台工程领域的公告：

- [CNCF — 平台工程课程与认证（即将推出）](https://www.cncf.io/announcements/2024/11/15/cloud-native-computing-foundation-expands-certification-to-platform-engineering-and-more/)
- [CNCF — Backstage 认证](https://www.cncf.io/blog/2024/11/15/internal-developer-platforms-at-scale-with-the-certified-backstage-associate-cba-certification/)
- [CNCF — Kyverno 认证](https://www.cncf.io/blog/2024/11/15/automate-kubernetes-security-and-operations-with-kyverno-certified-associate-kca/)
- [CNCF — Dapr 毕业](https://www.cncf.io/announcements/2024/11/12/cloud-native-computing-foundation-announces-dapr-graduation/)
- [CNCF — Argo 纪录片](https://www.youtube.com/watch?v=ox3Gx3eCTCs)
- [CNCF — 云原生参考架构](https://architecture.cncf.io/)
- [CNCF — 云原生生态的新兴趋势](https://www.cncf.io/blog/2024/11/19/emerging-trends-in-the-cloud-native-ecosystem/)
- [CNCF — WasmCloud 进入 CNCF 孵化阶段](https://www.cncf.io/blog/2024/11/12/cncf-welcomes-wasmcloud-to-the-cncf-incubator/)
- [CNCF — 企业 AI 开放平台（OPEA）](https://opea.dev/)
- [PE.org — 课程](https://platformengineering.org/courses)
- [PE.org — Ambassador 计划](https://platformengineering.org/ambassador-program)
- [Heroku — Twelve-Factor 宣言开源](https://youtu.be/JG1nGgirkB4?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)（[GitHub](https://github.com/twelve-factor)）
- [Red Hat — 向 CNCF 捐赠 bootc、Buildah、Composefs、Podman、Podman Desktop 与 Skopeo](https://www.redhat.com/en/blog/red-hat-contribute-comprehensive-container-tools-collection-cloud-native-computing-foundation)
- [Microsoft — KubeCon North America 2024 上 Microsoft 在开源与 Kubernetes 方面的新进展](https://opensource.microsoft.com/blog/2024/11/12/whats-new-with-microsoft-in-open-source-and-kubernetes-at-kubecon-north-america-2024/)
- [Microsoft — 介绍 Hyperlight：面向大规模函数的、基于虚拟机的安全](https://opensource.microsoft.com/blog/2024/11/07/introducing-hyperlight-virtual-machine-based-security-for-functions-at-scale/)
- [AWS — 面向 Kubernetes 的强大抽象（kro）](https://kro.run/)
- [Akamai — 介绍 Akamai App Platform（Otomi）](https://www.linode.com/blog/kubernetes/introducing-the-akamai-app-platform/)

## Cloud Native Rejekts

[Cloud Native Rejekts NA 2024 | Flickr](https://www.flickr.com/photos/181798830@N03/albums/72177720322076407)

KubeCon 毫无疑问是从 Cloud Native Rejekts 会议开始的，就在主会议之前。它是两天，正好为紧随其后的 KubeCon 主会议热身。

这是我第一次以参会者和演讲者双重身份参加 [Cloud Native Rejekts](https://cloud-native.rejekts.io/)。多棒的体验！听众比 KubeCon 少，但正因为如此，才有大量机会与在场的人做技术层面的深入对话。我非常喜欢！

完整日程可以在[这里](https://cfp.cloud-native.rejekts.io/cloud-native-rejekts-na-salt-lake-city-2024/schedule/)找到。相关视频如下：

- [第一天 · Theater](https://youtu.be/mtWPvbmlMFw)
- [第一天 · Flex Room](https://youtu.be/M1R05c1pWmc)
- [第二天 · Theater](https://youtu.be/IkCdJRP8dSA)
- [第二天 · Flex Room](https://youtu.be/cKXMxK1lbWI)

[照片由 Chris Plank 拍摄（感谢！），是我与 Maxime Coqueral 关于安全与平台工程的演讲现场](https://www.linkedin.com/posts/chrisplank_cloud-native-rejekts-kicked-off-in-salt-lake-activity-7261745720133578752-hwim?utm_source=share&utm_medium=member_desktop)。

我记录了 4 场与平台工程相关的演讲：

- [Platform Engineering Loves Security: Shift Down to Your Platform, not Left to Your Developers!](https://cfp.cloud-native.rejekts.io/cloud-native-rejekts-na-salt-lake-city-2024/talk/J89WYY/)（[视频](https://www.youtube.com/watch?v=lKmGbuH2JYM)——[幻灯片](https://github.com/mathieu-benoit/presentations/raw/main/2024-11-PlatformEngineeringLovesSecurity_ShiftDownToYourPlatformNotLeftToYourDevelopers.pdf)）——*这是我和 [Maxime Coquerel](https://www.linkedin.com/in/maximecoquerel/) 共同交付的演讲。我们分享了如何把安全特性与控制下沉到平台，而不是给开发者增加更多认知负担。*
- [Platforms Need AI Copilot](https://cfp.cloud-native.rejekts.io/cloud-native-rejekts-na-salt-lake-city-2024/talk/X33MUF/)（[视频](https://youtu.be/loHhnajXVT8)）——*很好的演示，现场看到了 AI 驱动的助手（如 foyle.io 配合 VS Code 与 runme.dev）如何帮助 SRE 与平台工程师部署和排查应用与基础设施。*
- (💡❤️) [Abstracting Kubernetes: How Intuit is Migrating Services to a Simplified, Abstracted Paved Road](https://cfp.cloud-native.rejekts.io/cloud-native-rejekts-na-salt-lake-city-2024/talk/DBVUQC/)（[视频](https://www.youtube.com/watch?v=sK6SpJQemyo)）——*我一直在追 Intuit 关于平台工程举措的演讲，他们围绕内部开发者平台建立起来的成熟度总让我印象深刻。这里他们分享了如何从一个 hackathon 起步，到今天已经有了一套迁移助手，用来改善并加速开发者的上手流程。太厉害了！*
- [You Can Score It! Shift Down to the Platform. Do Not Shift Left to the Developers](https://cfp.cloud-native.rejekts.io/cloud-native-rejekts-na-salt-lake-city-2024/talk/WHR8SY/)（[视频](https://youtu.be/qdk5mLEnrNo)——[demo](https://github.com/score-spec/sample-score-app/blob/main/demo.sh)）——*我做了这个有挑战的练习：一场 5 分钟的闪电演讲。我做了现场演示。我很喜欢这个形式，它也是给会议收尾的好方式。*

照片由 Marino Wijay 拍摄（感谢！），是我[关于 Score 的闪电演讲](https://cfp.cloud-native.rejekts.io/cloud-native-rejekts-na-salt-lake-city-2024/talk/WHR8SY/)现场

## TAG App Delivery

谈 KubeCon 上的平台工程，不能不提 TAG App Delivery——他们在这个领域做了太多事。

TAG App Delivery 在整个 KubeCon 期间组织了不同活动，更多细节见[这里](https://tag-app-delivery.cncf.io/blog/tag-app-delivery-at-kubecon-na-salt-lake-city-2024/)。这些都是一直在参与平台工程领域的人做出的很棒的活动。

他们在 Project Pavillon 有一个 Kiosk，组织了闪电演讲，每天早上有「Platform Coffee Meetup」，还有演讲来介绍不同 WG（AppDev、Platforms、Infra 等）的工作。

- **KubeCon**——[Applications, Platforms, and Infrastructure Oh My! What Is the TAG App Delivery Doing to Support You](https://sched.co/1howi)——*Abby、Daniel、Roberth 和 Ryan 介绍了 TAG 的各工作组（App Development、Platform、Infrastructure 与 Artifacts）如何帮助建立一个统一的视角：如何在规模上成功交付云原生应用。*
- **AppDeveloperCon**——[Lightning Talk: Intro to the CNCF App Development WG](https://sched.co/1izpy)（[视频](https://youtu.be/yCJmdqDoghw?list=PLj6h78yzYM2NtnoIEBYp6Kw1y1P2WaixQ)）——*Mauricio 和 Daniel 介绍了 TAG App Delivery 下这个新的 WG，聚焦 App 开发者工具。更多信息见[这里](https://tag-app-delivery.cncf.io/wgs/app-development/charter/)。*
- **Platform Engineering Day**——[Platform Working Group Update](https://sched.co/1jKMS)（[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/7c/Platforms-WG-Final.pdf?_gl=1*1vqlag0*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*你会拿到 Platforms WG 关于成熟度模型、白皮书、他们正在进行的 [Platform-as-Product 研究](https://tag-app-delivery.cncf.io/blog/call-participation-paap-survey/)等的最新进展。感谢 Atul、Abby 和 Colin 在这个 WG 里出色的工作！*

我最近翻译了[法文版的 Platforms Glossary](https://github.com/cncf/tag-app-delivery/pull/761)，并借此机会与 Stéphane Este-Gracias 和 Antoine Bermon 协作，由他们评审。你也可以在那里做贡献！

我还有机会在 TAG App Delivery Kiosk 的一场闪电演讲里重讲了我关于 Score 的 Cloud Native Rejekts 演讲。非常感激这个机会！

[照片由 Abby Bangser 拍摄（感谢！）](https://www.linkedin.com/posts/abbybangser_kubecon-activity-7262566060917182464-Pwtp?utm_source=share&utm_medium=member_desktop)

TAG App Delivery Kiosk 旁边就是 CNCF 项目贴纸墙，看看我发现了什么——CNCF 印制的：

Score 的官方贴纸，它[现在是 CNCF Sandbox 项目](https://score.dev/blog/score-joins-the-cncf-as-a-sandbox-project/)

也是在 Projects Pavillon，我接受了 Julia 的采访，[看这里](https://www.linkedin.com/feed/update/urn:li:activity:7266782704937975808/)，一分钟介绍 Score，很好的练习！

# PE Day

Platform Engineering（PE）Day 的完整演讲列表见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/platform-engineering-day/)。以下是我要重点提的 9 场：

- [Portals and Platforms, Two Ps in a Pod? How Good Interfaces Make for Good Operability](https://sched.co/1izqS)（[视频](https://youtu.be/mYq5H91X-CU?list=PLj6h78yzYM2N7Q2FfxjHu5Z8coFv_1ADz)）——*你的门户是「前端」，你的平台是「后端」。又一场把这两者之间的关键桥梁讲清楚的好演讲。*
- [Lightning Talk: Are You Really Ready to Adopt a Platform?](https://sched.co/1izqv)（[视频](https://youtu.be/gX61Yl1M2PQ?list=PLj6h78yzYM2N7Q2FfxjHu5Z8coFv_1ADz)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/69/Are-you-really-ready-to-adopt-a-platform.pdf?_gl=1*1rttj6e*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*Atul 展示了他围绕 4 个主要方向构建的[一份检查清单](https://github.com/techmaharaj/platform-readiness-checklist)：组织结构与文化、当前痛点与低效环节、资源可得性与分配、长期愿景与目标。*
- (💡❤️) [Panel: Measuring the Impact of Platform Engineering](https://sched.co/1izrh)（[视频](https://youtu.be/3FUaGaP_TRw?list=PLj6h78yzYM2N7Q2FfxjHu5Z8coFv_1ADz)）——*如何度量你平台的进展与影响？如何确认你确实在解决问题、确实在帮助开发者？有多个互补的指标值得关注。再强调一次：平台举措不应该只盯着工具，需要 Platform-as-a-Product 的思维。你要认识你的客户，更好地理解他们的需求与痛点，最终才能度量并比较平台及其对外暴露特性的收益。*

> 要谦逊、不带偏见，不要假设你知道。去和你的客户谈！

- (💡❤️) [Crossing the Chasm: The Journey of The New York Times IDP from Conception to Early Majority](https://sched.co/1izsC)（[视频](https://youtu.be/d4xCSs6b7EM?list=PLj6h78yzYM2N7Q2FfxjHu5Z8coFv_1ADz)）——*NYT 的 David 出色地分享了他们构建开发者平台以及围绕它的云原生社区的历程与策略。你会了解到他们在 2021 年的一次年度 hackathon 上，如何以 TVP/MVP 的形式起步，然后拿到一批早期采用者，2023 年走向 GA，2024 年达到可扩展的水平。他们有一套清晰的能力成熟度模型（POC、experimental、dev preview 或 GA）来管理平台特性。除此之外，他们还有一套营销策略来强化 Platform-as-a-Product 思维。从一个表单到使用 App 模板，再到通过 GitOps 触发 CD pipeline 的脚手架化。*
- (💡❤️) [Innovating at Scale: Building and Managing Modern Developer Platform in U.S. Bank](https://sched.co/1iztS)（[视频](https://youtu.be/kWDNKZtuyWw?list=PLj6h78yzYM2N7Q2FfxjHu5Z8coFv_1ADz)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/11/KubeCon%20Presentation_PlatformCon.pptx?_gl=1*k8u0hf*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*他们解释了为什么要自建 IDP：优先开发者生产力、支撑业务敏捷、提升可靠性、提供开发者优先的体验、为未来做扩展。机会与建议：以 persona 驱动的调研、迭代推进节奏并保持透明。*

[Innovating at Scale: Building and Managing Modern Developer Platform in U.S. Bank](https://sched.co/1iztS)

- [Panel: Platform Adoption Strategies: Critical Roles When Investing in Platforms](https://sched.co/1izuN)（[视频](https://youtu.be/wwsR0iNEucQ?list=PLj6h78yzYM2N7Q2FfxjHu5Z8coFv_1ADz)）——*终端用户很多，去见他们！认识你的高管赞助人。把你的路线图、新特性与停机时间关联到业务 KPI。这里也很好地呼应了 [Cloud Native 成熟度模型](https://maturitymodel.cncf.io/#the-cloud-native-maturity-model-journey)。*
- [If You Build It, They Will Come, a Platform Modernization Journey from Canada Life](https://sched.co/1iztp)（[视频](https://youtu.be/c9CeI_DQfQw?list=PLj6h78yzYM2N7Q2FfxjHu5Z8coFv_1ADz)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/00/CL%20-%20If%20You%20Build%20It%20They%20Will%20Come.pdf?_gl=1*jramoj*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*尽早接入第一个客户的重要性。尽早识别「白手套」式服务需求，并建立培训模型。还要找到开发者真正能从中获益的特性与能力：对所有人开箱即用的可观测性、增强安全态势、加入自动伸缩与自愈的基础设施，等等。*
- [Developer Platform Consoles Should Be Dumb](https://sched.co/1iztw)（[视频](https://youtu.be/SeG4DfA6jZQ?list=PLj6h78yzYM2N7Q2FfxjHu5Z8coFv_1ADz)）——*门户只是你平台的前端。它们可以从一个表单出发，在 Git 仓库里生成文件，触发 GitHub Actions、GitLab Pipelines、GitOps 工具等，从而真正完成部署。*
- [Navigating the No-Code to Full-Code Spectrum — a Platform Engineering Journey](https://sched.co/1izpd)（[视频](https://youtu.be/hHpcLmWaWLk?list=PLj6h78yzYM2N7Q2FfxjHu5Z8coFv_1ADz)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/45/Kubecon%20NA%202024%20-%20Navigating%20the%20No-Code%20to%20Full-Code%20Spectrum%20-%20A%20Platform%20Engineering%20Journey.pdf?_gl=1*15onevm*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*关于通过暴露 API 来构建平台的很好的经验分享。这里的例子是 Crossplane 的基础设施 provisioner、Crossplane 的 Composition 与 Crossplane 的 Function 的组合。*

> 通过提供一套抽象的平台 API 与标准化组件，我们可以收敛配置项的可选范围、默认即合规，并简化运维。

## ArgoCon

以下是我在 [ArgoCon NA 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/argocon/) 记录的 6 场与平台工程相关的演讲：

- [Building a Cutting-Edge Kubernetes Internal Developer Platform at NVIDIA](https://sched.co/1izq4)（[视频](https://youtu.be/wOytJIOL8ZY?list=PLj6h78yzYM2Ow7Jy0paxwrimeuFGONU_7)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/10/ArgoCon2024NA-Nvidia-AWS.pdf?_gl=1*jfo8uo*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）*——很好地展示了如何使用 CNOE 参考架构加 ArgoCD，以及 NVIDIA 如何构建他们的 IDP，让开发者能把应用部署到 GPU 上。*
- [Bridge the Gap Between Terraform and GitOps](https://sched.co/1iztb)（[视频](https://youtu.be/x7BVWey__sw?list=PLj6h78yzYM2Ow7Jy0paxwrimeuFGONU_7)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/d2/Bridge%20the%20Gap%20Between%20Terraform%20and%20GitOps.pptx.pdf?_gl=1*38wbps*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）*——Akuity 做了一个 Kubernetes controller，让 Terraform 能与 GitOps 工具并行顺畅使用：[TF Bridge](https://tf-bridge.akuity.io/)。*
- [Enhancing Compliance and Safety with Argo CD Ephemeral Access](https://sched.co/1izqX)（[视频](https://youtu.be/DAjJk-oKAZk?list=PLj6h78yzYM2Ow7Jy0paxwrimeuFGONU_7)）*——Intuit 做了一个 Argo 扩展，让开发者能获得临时权限去编辑自己的部署。*
- [Lightning Talk: Progressive Infrastructure Delivery Using Kargo and Argo CD](https://sched.co/1izrk)（[视频](https://youtu.be/noQqZ35vxIs?list=PLj6h78yzYM2Ow7Jy0paxwrimeuFGONU_7)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/a3/kubecon-2024-na-progressive-infrastructure-delivery-using-kargo-and-argo-cd.pdf?_gl=1*wac20a*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）*——Akuity 的 Kargo 帮助推进多阶段部署。*
- [Managing Application Dependencies in Argo CD](https://sched.co/1izsc)（[视频](https://youtu.be/QKyOOPWXnIA?list=PLj6h78yzYM2Ow7Jy0paxwrimeuFGONU_7)）——*Argo 提供 SyncWave 的概念，对管理 Kubernetes 资源之间的依赖非常有帮助，但作用域仅限单个 Argo Application。那么跨 Application 的依赖怎么办？Apps-of-Apps 还是 ApplicationSet 的 ProgressiveSync 来救场？*
- [Ephemeral Environment Practices — the Good, Bad, and Ugly at The New York Times](https://sched.co/1izta)（[视频](https://youtu.be/ehVx1WDrmkg?list=PLj6h78yzYM2Ow7Jy0paxwrimeuFGONU_7)）——*NYT 介绍了 Argo 如何在他们的内部开发者平台（IDP）中扮演核心关键角色，特别是为每个 PR 提供临时环境。他们在这里分享了相关的失败与经验教训。*

> 工程师希望在迭代变更时得到快速反馈。
>
> 作为 NYT 的工程师，我部署在共享平台上的应用默认就会获得基于 PR 的临时环境。

## 更多来自 WasmCon、OpenTofu Day 与 BackstageCon

以下是我在 [AppDeveloperCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/appdevelopercon/)、[WasmCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/wasmcon/)、[OpenTofu Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/opentofu-day/) 与 [BackstageCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/backstagecon/) 记录的 6 场与平台工程相关的演讲：

- **AppDeveloperCon**——[Streamlining Cloud-Native Development: Simplifying Dependencies and Testing with Microcks](https://sched.co/1izsN)（[视频](https://youtu.be/PeQyAVJo52I?list=PLj6h78yzYM2NtnoIEBYp6Kw1y1P2WaixQ)）——*Microcks 与 Quarkus（开箱即用的 Testcontainers）的很好的演示，用来改善开发者的内循环体验，在本地做真实测试。*
- **AppDeveloperCon**——[Introducing Dagger Modules: Open Source CI/CD Building Blocks You Already Know How to Write](https://sched.co/1iztd)（[视频](https://youtu.be/4JTSvn-OcDE?list=PLj6h78yzYM2NtnoIEBYp6Kw1y1P2WaixQ)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/54/dagger_funcs_modules_AppDevConNA_2024_Jeremy_Adams.pdf?_gl=1*ppmvv7*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*今年我见到了 Dagger 的 Jeremy、Solomon 和 Justin。我现在更理解 Dagger 在解决什么了：它把你的 CI pipeline 带到本地，以可移植、一致的方式加速应用及其依赖的测试与部署。你可以在 pipeline 里从这个模块库使用不同模块：[Daggerverse](https://daggerverse.dev/)。*
- **WasmCon**——[Next-Level Powers: Enhance Your IDP with the WASM and Dapr Hero Team-Up!](https://sched.co/1qZpA)——（[视频](https://youtu.be/EDY6gboUQVo?list=PLbzoR-pLrL6o0UD4PoO0H_RnoToEiWBIS)——[幻灯片](https://static.sched.com/hosted_files/wasmcon24/83/next-level-powers-enhance-your-idp-with-the-wasm-and-dapr-hero-team-up.pdf?_gl=1*swcpwe*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）*——很好的演示，用了 Backstage、Wasm、Dapr 和 Kafka。*
- **OpenTofu Day**——[Accelerating Application Delivery with OpenTofu Controller and GitOps](https://sched.co/1jCbL)（[视频](https://youtu.be/UFGr2qI9aOI?list=PLj6h78yzYM2PZyZ3fCsacJo94KLw-kHZA)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/87/Accelerating-App-Delivery-With-OpenTofu-KubeConNA-2024.pptx?_gl=1*sxfhxq*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*由平台工程赋能的左移，但没有治理就不要左移。思路是把 OpenTofu Module 作为基础设施蓝图、Helm chart 作为应用蓝图。[FluxCD 有一个 OpenTofu Controller](https://github.com/flux-iac/tofu-controller)，用来对 IaC 做 GitOps。*
- **BackstageCon**——[IDPs For The Rest of Us: Maximizing Impact When You Aren't a Tech Giant](https://sched.co/1izu7)（[视频](https://youtu.be/9qPsuMSw_dM?list=PLj6h78yzYM2O3YsKnBocZZPv0M6f-wLu5)——[幻灯片](https://static.sched.com/hosted_files/colocatedeventsna2024/bb/IDPs%20For%20the%20Rest%20of%20Us.pptx?_gl=1*1a1abbp*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*你的内部开发者门户是一个产品，有路线图、需要交付结果。这场演讲围绕这种「-as-a-Product」方法给了很多建议与最佳实践：快速高效地让人看到价值，提升文档的质量与可发现性（引导式访问与更好的搜索），度量使用情况，验证影响并度量进展。提升自助能力、减少上下文切换。用数据看全貌：工程指标、脉搏调研与平台分析。*

> 了解你的价值流：投入时间去理解价值是如何被创造的、你的团队在哪些领域运作，以及它们之间如何交互。

- **BackstageCon**——[Panel: Insights from Internal Developer Portal Rollouts in Large Enterprises](https://sched.co/1izrB)（[视频](https://youtu.be/DAjhjS2Xg4Q?list=PLj6h78yzYM2O3YsKnBocZZPv0M6f-wLu5)）——*Adobe、American Airlines、JP Morgan、Roku 和 RedHat 关于在大规模场景下采纳与实现 Backstage 的很好的洞见。*

## OpenShift Commons

以下是我在 [OpenShift Commons 同期活动](https://commons.openshift.org/gatherings/kubecon-24-nov-12/)记录到的 4 场与平台工程相关的演讲：

- **Step into the world of Virtualization with New York University**（[视频](https://youtu.be/PubVhBHR4SE)）——*既现代化又推行标准，同时增强既有工作流的机会。从小处开始，先自动化。*

> Operator 让 IT 人员能轻松构建企业级服务，并让我们的用户专注于他们的代码与研究。

- **Mastercard Transforms Data Science with Cloud-Native Technologies**（[视频](https://youtu.be/mVR_LKp2Jxk)）——*在 Kubernetes 之上用 MLOps 最佳实践构建 AI/ML 平台的很好的洞见。从敏捷实验到模型服务。*
- **Deloitte — How to go from zero to hero with Internal Developer Portals**（[视频](https://youtu.be/qrAUwNRb0J8)）——*他们选择了 RedHat Developer Hub 来驱动自己的 IDP，在 Backstage 之上获得简洁性与安全性。它现在是一个持续生长、面向不同类型开发者的门户。*
- (💡❤️) **Scaling app development at Frost Bank with OpenShift**（[视频](https://youtu.be/Yr-ZOmRYA0w)）——*了解搭建自己的内部开发者平台需要付出多少努力与什么样的策略，这是很好的途径。起点是「需要迁移到容器与 Kubernetes」，途径是 OpenShift。内部推广：卖愿景、布道、提升团队技能。从小处开始，先用一个低风险的内部应用，再选一个更大、更高关注度的应用（用这个标杆来卖愿景！），最后拿下那些「必须迁移」的应用（只能跑容器的那类，等等）。*

> 始终让所有团队保持参与。借助全职 PM 或 PO。与领导层和干系人保持持续沟通。

## KubeCon

所有录像可以在[这里](https://www.youtube.com/playlist?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)找到。

以下是我在 KubeCon 期间记录的 13 场与平台工程相关的演讲：

- [Keynote: Paving the Way for AI Through Platform Engineering](https://sched.co/1iCP1)（[视频](https://youtu.be/_E2Mkebe9Jg?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)）——*来自 Lunar 的 Kasper 分享了他们如何应用平台工程原则，在公司内部简化并民主化 AI。*
- [This Platform Goes to 11: Boost Developer Productivity with Lessons from Salesforce](https://sched.co/1i7rD)（[视频](https://youtu.be/97VCvHyHxGU?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)——[幻灯片](https://static.sched.com/hosted_files/kccncna2024/5f/This%20Platform%20Goes%20to%2011_%20Boost%20Developer%20Productivity%20with%20Lessons%20from%20Salesforce.pptx?_gl=1*lmc9n4*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*Salesforce 分享的关于构建自有内部开发者平台的出色经验与最佳实践。你会了解到 Buildpack、[Hyperpack](https://engineering.salesforce.com/hyperpacks-using-buildpacks-to-build-hyperforce/)，以及如何度量自己的成功。*
- [Evolving Reddit's Infrastructure via Principled Platform Abstractions at Reddit](https://sched.co/1i7nY)（[视频](https://youtu.be/ruto5Sak-jI?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)——[幻灯片](https://static.sched.com/hosted_files/kccncna2024/dc/Achilles%20Kubecon%20Talk%202024.pdf)）——*从「集群与 namespace 即服务」走向平台抽象（用 Operator/Controller 提供自定义的声明式 API（[Achille SDK](https://github.com/reddit/achilles-sdk)）配一个编排集群）→ 面向自助的、有主见的抽象，降低认知负担。*

> 当公司达到一定成熟度，就需要平台抽象来高效运营，尤其是在增长时。

- [Cash App's Journey Into a Multi-Cluster Ecosystem](https://sched.co/1i7lc)（[视频](https://youtu.be/9TSNOVJ6BEY?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)——[幻灯片](https://static.sched.com/hosted_files/kccncna2024/b2/KubeCon%202024%20talk.pptx?_gl=1*1szba5c*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）*——多集群策略，配服务网格（Istio）、GitOps（Argo）、自动伸缩（KEDA 与 Karpenter）、混沌工程来模拟灾难恢复。*

> 产品工程师专注于把 Kubernetes 抽象掉，只关心业务逻辑与部署的简洁性。

- [Running WebAssembly (Wasm) Workloads Side-by-Side with Container Workloads](https://sched.co/1i7oH)（[视频](https://youtu.be/Bq5aTYyRBH0?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)——[幻灯片](https://static.sched.com/hosted_files/kccncna2024/33/KubeCon%2024%20Running%20Wasm%20side-by-side%20with%20Containers%20%281%29.pdf)）*——你可以在 Kubernetes 上让容器与 WebAssembly 并行运行（作为主应用或 sidecar）。SpinKube 与 WasmCloud 是两个值得关注的 WebAssembly 平台。这是提升应用安全态势、用 WebAssembly 缩小容器体积的大好机会。*
- [Micro-Segmentation and Multi-Tenancy: The Brown M&Ms of Platform Engineering — (Fidelity International)](https://sched.co/1i7qS)（[视频](https://www.youtube.com/watch?v=FaFId0alto0)——[幻灯片](https://static.sched.com/hosted_files/kccncna2024/9b/KCNA24%20-%20Brown%20M%26Ms%20of%20Platform%20Engineering%20%20-%20%20Nov%207%202024.pdf?_gl=1*hs1sg5*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）*——降低开发者的认知负担，同时降低组织的风险；「namespace 即服务」；并演示了 NetPol（Cilium）与准入控制器（Kyverno）的组合。*
- [Shifting Gears: Leveraging CNCF Tools to Streamline Operations at Toyota Connected](https://sched.co/1i7oE)（[视频](https://youtu.be/4w_AC81_GZM)——[幻灯片](https://static.sched.com/hosted_files/kccncna2024/d0/KCNA24-Shifting-Gears-PDF.pdf)）*——面向 500 名开发者的 Maestro 自动化：从 Backstage 自助（共享仓库与专用仓库）→ ArgoCD → 共享集群 → Crossplane+OpenTofu。成果：协作增强、内部开源、标准化程度提升。*
- [Multi-Tier Security in WasmCloud: From Developer Constraints to Platform Extensibility — Brooks Townsend, Cosmonic](https://sched.co/1i7pL)（[视频](https://youtu.be/tdr_daxJd28?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)——[幻灯片](https://static.sched.com/hosted_files/kccncna2024/de/Multi-Tier%20Security%20in%20WasmCloud.pdf?_gl=1*1l2hzl4*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*Wasm 原生的编排。*

> 平台工程师通过 wasmCloud 的 host 插件提供能力，开发者既不知道也不关心。

- [Platform Engineering for Software Developers and Architects](https://sched.co/1i7nO)（[视频](https://youtu.be/qhfQfQmnNd4)）——*跑得更快、降低风险、提升效率。3 个层级：App Choregraphy、Platform Orchestrator 与 Infra composition。*

- [Creating Paved Paths for Platform Engineers — Ritesh Patel, Nirmata; Abby Bangser, Syntasso; Viktor Farcic, Upbound; Nicholas Morey, Akuity; Praseeda Sathaye, Amazon](https://sched.co/1i7mT)（[视频](https://youtu.be/1SFpBk6mQUw?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)）*——像 CNOE 这样的参考架构可以帮你专注于提升开发者体验、为内部客户优化复杂度。*
- [Yahoo's Kubernetes Journey from on-Prem to Multi-Cloud at Scale](https://sched.co/1i7rf)（[视频](https://youtu.be/vySVIZuLRcg)——[幻灯片](https://static.sched.com/hosted_files/kccncna2024/ac/Yahoo%E2%80%99s%20Kubernetes%20Journey%20from%20On-prem%20to%20Multi-cloud%20at%20Scale.pdf?_gl=1*1mcy4mk*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*关于 Yahoo 在多云策略下构建于 Kubernetes 之上的平台的出色洞见与经验教训。*

> 为使用者提供抽象，让他们专注于应用而不是基础设施。

- [This Platform Goes to 11: Boost Developer Productivity with Lessons from Salesforce](https://sched.co/1i7rD)（[视频](https://youtu.be/97VCvHyHxGU?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)——[幻灯片](https://static.sched.com/hosted_files/kccncna2024/5f/This%20Platform%20Goes%20to%2011_%20Boost%20Developer%20Productivity%20with%20Lessons%20from%20Salesforce.pptx?_gl=1*1vu4zrg*_gcl_au*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4*FPAU*MTU2ODgzMzE3Ni4xNzI4MjIyMTQ4)）——*关于 Salesforce 基于 Heroku、Buildpack 等构建的平台的出色洞见。也谈到了如何度量其平台的成功。*
- (💡❤️) [Platform Engineering in Financial Institutions: The Practitioner Panel](https://sched.co/1i7rP)（[视频](https://youtu.be/l49bsDqflT4?list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7)）——*高度受监管的机构确实是很好的例子，说明为什么平台工程举措至关重要。关于 NatWest Bank、Monzo、Saxo Bank 与 Fidelity International 何时、如何开始平台工程之旅，有很多出色洞见。好的平台工程师是那些能用产品思维构建平台的软件工程师，他们把平台实际由什么构成的所有技术细节与工具都抽象掉。如何度量平台的成功：开发者幸福感要与吞吐速度、可靠性、安全等互补，在开发者想要的与业务想要的之间取得平衡。平台是监管约束（可靠性、安全等）的优秀使能者与抽象器。*

上文提到的那场演讲把平台拆成三层。下图就是这三层结构——它也解释了为什么「门户」和「平台」不是一回事：

{{< figure src="/images/posts/cncf/1091-platform-engineering-at-kubecon-cloudnative-na-2024-in-salt-lake-city/01-three-tiers.svg"
    caption="平台的三层结构：应用编排层面向开发者暴露抽象（门户/表单在其之上），平台编排层把抽象翻译成资源决策，基础设施组合层真正落地到云资源与 Kubernetes 对象。" >}}

## Score & Humanitec

[House of Kube — Cloud Native Party Salt Lake City](https://www.houseofkube.com/)

和上次在巴黎一样，我在 [House of Kube](https://www.houseofkube.com/) 派对之前，为 40 多人做了一场关于 Backstage、Score、Humanitec、Kubernetes 与 Terraform 的 workshop。这个 workshop 的目标是现场看到这些工具如何彼此补全。我非常喜欢这种线下的形式，能与参与者产生很好的互动。

[我的 Backstage、Score、Humanitec 与 Terraform workshop。](https://lu.ma/dmnn0wre)

**关于 Score**：作为核心维护者之一与云原生 Ambassador，我得以展示并演示[社区最近带来的更新](https://score.dev/blog/score-at-kubecon-na-in-slc/)。在 SLC，这是 [Score 成为 CNCF Sandbox 项目](https://score.dev/blog/score-joins-the-cncf-as-a-sandbox-project/)之后的第一届 KubeCon。[在 TAG App Delivery 中，Score 恰好落在 Platforms WG 与 Application Development WG 之间](https://score.dev/blog/score-journey-in-the-cncf-ecosystem/)。能和社区连接、并为这个项目的未来获取灵感，非常令人兴奋。等不及要在下一届伦敦 KubeCon 上展示更多进展！

**关于 Humanitec**：作为客户成功工程师，我也在 Humanitec 展台与社区、潜在客户、未来客户和现有客户交流。我从这些对话里获得了大量灵感与能量。我还被邀请做了很多现场演示，用来展示我们与客户一起做的东西，以及我们的产品与工程团队一直在做的事。可以看我们[博客](https://humanitec.com/blog)或[变更日志](https://developer.humanitec.com/updates/change-log/)里的最新公告，围绕：与 [Port 的集成](https://humanitec.com/blog/humanitec-vs-port-how-can-they-work-together)、UI 中的[资源图](https://humanitec.com/blog/resource-graph-visualisation-through-humanitec-portal)、[新的 resource class 特性](https://humanitec.com/blog/feature-announcement-catalog-of-resource-classes)、[GitOps 模式的改进](https://developer.humanitec.com/examples/resource-definitions/k8s-cluster-git/runtime/)等等。

[通过 Humanitec Portal 呈现的资源图可视化](https://humanitec.com/blog/resource-graph-visualisation-through-humanitec-portal)

## 边做边学

每次参加完 KubeCon 回家，我都会带着满脑子的灵感与新项目集成、概念验证的想法。

过去，我就是这样开始学习和玩 [Kyverno](https://medium.com/google-cloud/kyverno-kubernetes-native-policy-management-7ca01fa372a3)、[Sigstore](https://medium.com/google-cloud/sigstores-cosign-and-policy-controller-with-gke-and-kms-7bd5b12672ea)、[PSS](https://medium.com/google-cloud/improve-your-kubernetes-security-posture-with-the-pod-security-admission-psa-6bb59cc6923f) 与 [Chainguard](https://medium.com/@mabenoit/chainguards-nginx-container-image-1ec38245fcd0) 的。

这次 KubeCon NA 2024 也不例外。我花时间直接和演讲者、项目维护者聊了我具体的问题。

第一，我想把 **Sigstore 与 Score 集成**，以改善它的 [CNCF CLOMonitor 评分](https://clomonitor.io/projects/cncf/score)。例如，我成功给 `score-k8s` 的[容器镜像](https://github.com/score-spec/score-k8s/pull/82)与它的 [Go 包](https://github.com/score-spec/score-k8s/pull/83)做了签名。*这个灵感来自 [Adrian Mouat](https://www.linkedin.com/in/adrianmouat/) 在 Cloud Native Rejekts 上的演讲！*

第二，我想[为我的示例 .NET 容器](https://github.com/mathieu-benoit/sail-sharp/pull/162)[支持](https://github.com/mathieu-benoit/sail-sharp/pull/162)`arm64`。*这个灵感同样来自 [Adrian Mouat](https://www.linkedin.com/in/adrianmouat/) 在 Cloud Native Rejekts 上的演讲！*

第三，我想改进[我与 Humanitec 一起做的 **Backstage demo**](https://github.com/humanitec-architecture/backstage)，让它能跑在 `readOnlyRootFilesystem: true` 之下。为此，我和 [Patrik Oldsberg](https://www.linkedin.com/in/patrik-oldsberg-326a216b/) 聊了[这个相关问题](https://github.com/backstage/backstage/issues/26753#issuecomment-2486444933)——他在 Backstage Kiosk 现场，当时就正在处理它。这个改动现在已经随 Backstage 1.33 发布！

第四（也是目前最后一项），我见到了 [Solomon Hykes](https://www.linkedin.com/in/solomonhykes/) 与 Dagger 团队，更深入地了解了 Dagger。他们还给了我关于如何**为 Score 和 Humanitec 分别制作 Dagger Module** 的思路。很快会有后续。

这就是我喜欢 KubeCon 的地方：与人、与社区见面，聊具体的技术需求，然后带着具体的下一步回家，被他人启发。

> 💡 **译注**：这里的「练习」值得注意模式——作者不是泛泛地「逛展」，而是带着一个可交付的小目标（给 Score 签名、把 demo 跑在只读根文件系统下）去现场找人。这类目标的好处是：它把「听到一个工具」变成「必须读完它的文档、踩完它的坑」，同时给维护者提供了具体反馈，因此是参会 ROI 最高的一种方式。

## 接下来是什么？！

[Drumroll, please… announcing the CNCF 2025 event lineup](https://www.cncf.io/blog/2024/11/15/drumroll-please-announcing-the-cncf-2025-event-lineup/)：伦敦（英国）、香港（中国）、东京（日本）、海得拉巴（印度）与亚特兰大（美国）。别忘了 [2025 年的 KCD](https://www.cncf.io/blog/2024/10/30/mark-your-calendars-here-come-the-2025-kubernetes-community-days/)。然后是 2026 年：阿姆斯特丹（荷兰）与洛杉矶（美国）。

## 其他人关于 KubeCon SLC 的回顾

- [KubeCon + CloudNativeCon North America 2024's Transparency Report | CNCF](https://www.cncf.io/reports/kubecon-cloudnativecon-north-america-2024/)
- [KubeCon NA 2024 Recap by Saiyam Pathak](https://saiyampathak.substack.com/p/kubecon-na-2024-recap)
- [KubeCon & CloudNative Con North America 2024 by Andy Roberts](https://www.andyroberts.nz/posts/kubecon/)
- [KubeCon NA 2024 wrap-up: Don't miss these major CNCF projects' news by Palark](https://blog.palark.com/kubecon-na-2024-cncf-projects/)
- [KubeCon NA 2024 recap | by Mauricio Salatino](https://www.salaboy.com/2024/11/18/kubecon-na-2024-recap/)
- [KubeCon/CloudNativeCon North America 2024 Highlights](https://www.linkedin.com/pulse/kubeconcloudnativecon-north-america-2024-highlights-sebastian-vietz-2cvuc/)
- [KubeCon CloudNativeCon NA 2024 Recap](https://thecuberesearch.com/kubecon-cloudnativecon-na-2024-navigating-the-future-of-cloud-native-technologies/)
- [KubeCon NA 2024 Recap](https://www.linkedin.com/pulse/kubecon-na-2024-recap-saiyam-pathak-ja1oc/)
- [Kubecon NA 2024 recap](https://blog.kubesimplify.com/kubecon-cloudnativecon-north-america-2024-recap-themes-innovations-and-community-spirit)
- [KubeCon North America 2024 Retrospective | by Adriana Villela](https://adri-v.medium.com/kubecon-north-america-2024-retrospective-ebc3ea3254ea)
- [KubeCon NA 2024 Key Takeaways: A Recap of Our Time in Salt Lake City | by Syntasso](https://www.syntasso.io/post/kubecon-na-2024-key-takeaways-a-recap-of-our-time-in-salt-lake-city)
- [A Summary of KubeCon for Busy People | by Northflank](https://northflank.com/blog/a-kube-con-na-2024-slc-summary-for-busy-people)
- [The ultimate KubeCon + CloudNativeCon North America 2024 recap: the CNCF ambassadors' edition](https://www.cncf.io/blog/2024/11/26/the-ultimate-kubecon-cloudnativecon-north-america-2024-recap-the-cncf-ambassadors-edition/)
- [KubeCon NA 2024: Exploring the Future of Cloud Native with WASM, Platform Engineering, and Security | by Maxime Coquerel](https://medium.com/@zigmax/kubecon-na-2024-exploring-the-future-of-cloud-native-with-wasm-platform-engineering-and-security-93e353a7002c)

希望你喜欢这篇！Happy sailing, happy platforming! 🙂

---

## 总结

- **「平台工程」已从概念辩论进入成熟度竞赛**。NYT 从 2021 年 hackathon 走到 2024 年可扩展的 IDP、U.S. Bank 按 persona 做调研、Frost Bank 从低风险内部应用起步，这些路径的共同点是有**阶段划分**，而不是一次上线。
- **门户 ≠ 平台**。多场演讲反复纠正这一点：门户是前端（甚至可以「很笨」——只负责从表单生成 Git 提交），平台是后端，真正完成抽象的是编排层与基础设施组合层。
- **Shift down 取代 shift left 成为安全叙事**。把策略、默认值、合规下沉到平台，比把工具塞进开发者工作流更能降低总体认知负担；OpenTofu Day 那句「没有治理就不要左移」是同一件事的另一面。
- **build vs buy 成为自建 IDP 的真问题**。参考架构（CNOE 等）已经不是瓶颈，瓶颈是「哪些组件自己造、哪些买」，以及对内部客户而言体验是否真的更好。
- **度量的对象是价值而非工具**。金融行业 panel 给出的答案是开发者幸福感要与速度、可靠性、安全互补；Canada Life 与 BackstageCon 的建议是用工程指标、脉搏调研与平台分析拼出全貌。
- 对个人而言最可复用的部分：**带着一个可交付的小目标去参会**。作者的四项「下一步」（Sigstore 签名、arm64、只读根文件系统、Dagger Module）都产出了可验证的 PR 或发布。
