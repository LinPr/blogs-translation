# KubeCon + CloudNativeCon 北美 2024 第一天：主题演讲、议程与发布汇总

> 原文标题：KubeCon + CloudNativeCon North America 2024 day one: keynotes, sessions, announcements, and more
> 原文链接：https://www.cncf.io/blog/2024/11/13/kubecon-cloudnativecon-north-america-2024-day-one-keynotes-sessions-announcements-and-more/
> 发布日期：2024-11-13

---

## 核心要点

- 超过 **9,000 人**聚集在盐湖城 Salt Palace 会展中心，第一天的主线是**人工智能**与**平台工程**。
- 成立九年的 CNCF 现有 **200 多个项目**、来自 **193 个国家**的 **25.5 万多次**贡献；CNCF 与 Unified Patents 的合作已使专利蟑螂的**胜诉率达到 90%**，并已无效化数十项专利。
- 专利蟑螂占当今高科技诉讼的 **80% 以上**，这是 CNCF 推出 [Cloud Native Heroes Challenge](https://www.cncf.io/blog/2024/11/13/announcing-the-cloud-native-heroes-challenge/) 的直接动因。
- CERN 用 **Kueue** 在「配额借用与公平共享」原则下统一提交作业入口，改善粒子物理工作负载的吞吐。
- Lunar 把平台工程原则用于 AI 平台后，**60% 以上**的客户文字沟通由 AI 处理，支持工单解决时间下降 **93%**，相当于替代 **13%** 的全职工作量。
- Day 0 与 Day 1 共发布 9 项公告，其中包括 **cert-manager 与 Dapr 毕业**、**Jaeger v2 发布**、**KubeVirt v1.4**、**Keycloak 26**。

## 导读

这是一篇现场速记：KubeCon 北美 2024 第一天讲了什么、发布了什么。前半部分是主题演讲的要点——反专利蟑螂的强硬表态、CERN 用 Kueue 调度粒子物理作业、CoreWeave 如何把 AI 故障排查从黑盒变白盒、Lunar 用平台工程把 AI 落到客服流程。后半部分是议程摘录与当天所有 CNCF 公告的清单。适合想快速了解这届大会基调、或需要一份「当天发布了什么」索引的读者。

---

超过 9,000 人聚集在盐湖城的 Salt Palace 会展中心，参加 KubeCon + CloudNativeCon 北美站的第一天。现场气氛热烈活跃，观众已经准备好进入当天的主题：人工智能与平台工程。

以下是部分亮点。

## 主题演讲

### 欢迎致辞：赶走专利蟑螂！

大会以 CNCF 执行董事 Priyanka Sharma 的视频欢迎开场，她提醒观众：云原生正是由在座这些人构建的。

CNCF CTO Chris Aniszczyk 延续这一主题，指出成立九年的 CNCF 目前拥有 200 多个项目，来自 193 个国家的贡献超过 25.5 万次。这种惊人的成功也让开源社区获得了关注——但并非所有关注都是善意的。

在某些情况下，那些唯一兴趣就是收购专利、再以诉讼威胁技术采用者的所谓专利蟑螂，已经开始用这些毫无根据的主张来找开源社区的麻烦。正如 Sharma 与 Aniszczyk 所强调的，是时候停止这一切了。

Linux Foundation 执行董事 Jim Zemlin 接过话题，誓言要击垮专利蟑螂，并承诺「不谈判、不和解」。（此时现场确实响起了支持的欢呼声。）Zemlin 指出，[Linux Foundation/CNCF 与 Unified Patents 的合作](https://www.cncf.io/blog/2024/09/16/cncf-and-the-linux-foundation-partner-with-unified-patents-on-a-community-driven-approach-to-safeguard-open-source-innovation-from-patent-trolls/)已经展现出 90% 的击败专利蟑螂的成功率。

CNCF 战略项目与法务副总裁 Joanna Lee 解释说，与 Unified Patents 的合作已经无效化了数十项专利。但与 Zemlin 的呼吁一致，她认为需要更广泛的推动，因为专利蟑螂要为当今 80% 以上的高科技诉讼负责。Lee 表示，这正是决定启动 [Cloud Native Heroes Challenge](https://www.cncf.io/blog/2024/11/13/announcing-the-cloud-native-heroes-challenge/) 的驱动力之一：云原生开发者与技术人可以在这个项目中帮助保护我们的生态免受专利蟑螂侵害，并获得周边礼品与奖金。（同样，这项发布也赢得了现场掌声。）

### CERN 用 Kueue 调度多集群批处理作业

Google 资深软件工程师 Marcin Wielgus 与 CERN 平台基础设施负责人 Ricardo Rocha 深入探讨了 Kueue 如何解决 Kubernetes 工作负载准入中最棘手的问题之一。围绕「配额借用与公平共享」（quota borrowing and fair sharing）原则，Kueue 为 CERN 及其数据物理学家提供了统一的作业提交入口，从而改善粒子流处理。

### 揭开大规模云原生 AI 的内部机制

运行 AI 工作负载最大的挑战之一是它们往往住在黑盒里，出问题时很难知道究竟哪里错了——这正是 CoreWeave CTO Peter Salanki 与工程高级副总裁 Chen Goldberg 想要演示的内容。通过一系列步骤与流程，他们讲解了 CoreWeave 如何把「中断」时间缩短一半，并通过确保能看清内部实际发生的情况来省钱。

他们的座右铭是：故障不可避免，但管理才是关键。

### 用平台工程为 AI 铺路

如果说 AI 成功有什么秘方，Lunar 的资深工程师 Kasper Borg Nissen 会认为那是把平台工程原则应用到 AI 平台上。经典平台工程概念——自助服务、显式 API、铺好的路径（paved paths）、平台即产品等——可以调整后用于 AI 之旅。这在 Lunar 已经奏效：目前超过 60% 的客户文字沟通无需人工介入、由 AI 处理，换算下来支持工单解决时间下降了 93%；换个角度看，AI 承担了相当于 13% 全职员工的工作量。而 Lunar 用的都是现有的云原生投入。

> 💡 **译注**：这里的「paved path」（铺好的路径）是个容易误解的词。它指平台团队预先铺好、被组织认可的一条默认路径——包含脚手架、CI/CD 模板、可观测性默认配置与合规检查——开发者走这条路就自动获得全部最佳实践，想偏离则需要额外说明理由。它的作用不是限制自由，而是把「默认正确」变成成本最低的选择，这也是为什么同一套原则可以从内部开发者平台平移到 AI 平台。

### NVIDIA 案例研究：在云原生生态中构建与交付 AI 的多个面向

NVIDIA 计算软件平台副总裁 Chris Lamb 带听众回顾了 NVIDIA 在云原生/开源生态中的漫长历史。Lamb 邀请观众探索数字人架构，用 Blueprint 构建一个数字人助手。可以试试[与 James 的演示](https://build.nvidia.com/nvidia/digital-humans-for-customer-service)。

### Kubernetes 上生成式 AI 平台的工程未来

Capital One 高级副总裁兼 AI 产品负责人 Aparna Sinha 认为，生成式 AI 有潜力变得像互联网或移动技术一样主流。它的一大优势是什么？它自带更自然的人机接口，借助音频、图像与视频，立刻获得了更广泛的用户群。Sinha 说，仅在银行业，GenAI 今天就有数百个用例，从编码自动化到后台各类流程。「AI 是下一层，」她说，「让我们一起把这块拼图拼起来。」

也可以用[这段 60 秒视频](https://youtu.be/bwX8tUy_gxQ)体验一整天。

## KubeCon 的全部乐趣

尽管 KubeCon 上有大量的技术、社交与学习活动，乐趣同样不少！参会者可以品尝当地特色的 dirty soda（很好喝，常规与无糖版本都有多种口味），可以试试匹克球和冰壶，还有街机与主机游戏，可以撸几只可爱的狗，去放松站歇一会儿，用流行的积木搭点东西，然后去咖啡吧……而这些全都在会展中心内。

## 议程速览

### 更好的 Pod 可用性——管理工作负载中断的多种方式综述

Google 资深 SRE Zach Loafman 主张为「中断」建立一套新的分类法——基本上把它拆成「好中断」与「坏中断」，然后带听众走过一个 Pod 中断的案例研究。他的结论是：在 Kubernetes 上管理 Pod 中断需要一系列权衡，思考中断的代价很重要。

### 你的 Kubernetes 网络扛得住高温吗？用 AI 混沌构建韧性

Red Hat 首席软件工程师 Surya Seetharaman 与 Google 站点可靠性工程师 Lior Lieberman 概述了 Kubernetes 网络面临的挑战，并提出即使主动预防也可能不足以跑在问题前面。他们的建议是拥抱混沌测试，使用 Litmus、Krkn、Chaos Mesh 与 kube-burner 等 CNCF 项目。但由于人类创造的混沌还不够，还要用 AI 来增强混沌实验。

可以阅读 [KubeCon Day 0](https://www.cncf.io/blog/2024/11/12/kubecon-cloudnativecon-north-america-2024-day-0-co-located-events/) 的相关报道。

## Day 0 与 Day 1 的 CNCF 公告

- [**用 Keycloak 26 实现跨组织的可扩展认证**](https://www.cncf.io/blog/2024/11/13/scalable-authentication-across-organizations-with-keycloak-26/)
- [**KubeVirt v1.4 发布**](https://www.cncf.io/blog/2024/11/13/announcing-the-release-of-kubevirt-v1-4/)
- [**Cloud Native Heroes Challenge 启动**](https://www.cncf.io/blog/2024/11/13/announcing-the-cloud-native-heroes-challenge/)
- [**Cloud Native Heroes Challenge 首届竞赛启动**](https://www.cncf.io/blog/2024/11/13/announcing-the-inaugural-contest-for-the-cloud-native-heroes-challenge/)
- [**LitmusChaos 在低层环境中获得更多采用**](https://www.cncf.io/blog/2024/11/13/litmuschaos-gains-adoption-in-lower-environments/)
- [**CNCF 宣布 cert-manager 毕业**](https://www.cncf.io/announcements/2024/11/12/cloud-native-computing-foundation-announces-cert-manager-graduation/)
- [**CNCF 宣布 Dapr 毕业**](https://www.cncf.io/announcements/2024/11/12/cloud-native-computing-foundation-announces-dapr-graduation/)
- [**Jaeger v2 发布：核心是 OpenTelemetry！**](https://www.cncf.io/blog/2024/11/12/jaeger-v2-released-opentelemetry-in-the-core/)
- [**Cilium CNCF 项目旅程报告解读**](https://www.cncf.io/blog/2024/11/12/a-look-at-the-cilium-cncf-project-journey-report/)

---

## 总结

- **这届大会的两条主线是 AI 与平台工程**，而且两者被反复绑在一起讲：AI 不是另一个独立栈，而是跑在既有平台能力之上的一层，Lunar 的案例最能说明这一点。
- **反专利蟑螂从「表态」进入「行动」**：90% 胜诉率、数十项专利被无效化、80% 的高科技诉讼占比，加上 Cloud Native Heroes Challenge 的具体竞赛，构成了一条可执行的路径。
- **调度层的价值在批处理场景被重新发现**：CERN 选择 Kueue 不是为了「多集群」，而是为了给数据物理学家一个统一的作业入口，并把配额借用与公平共享做成默认行为。
- **AI 的瓶颈常在可观测性而不在算力**：CoreWeave 把中断时间砍半的做法，本质是把黑盒打开、让故障可定位。
- **公告清单本身值得归档**：cert-manager 与 Dapr 在同一天毕业、Jaeger v2 转向 OpenTelemetry 内核，这些是 2024 年云原生格局变化的时间锚点。
- 一句话概括：第一天的关键词不是「新项目」，而是「把已有平台能力用到 AI 上，并顺手把法律层面的地基也夯实」。
