# KubeCon Europe 2023：Kubernetes 的爆发式增长与「即时平台工程」的需求

> 原文标题：KubeCon Europe 2023 highlights Kubernetes explosion and need for instant platform engineering
> 原文链接：https://www.cncf.io/blog/2023/05/08/kubecon-europe-2023-highlights-kubernetes-explosion-and-need-for-instant-platform-engineering/
> 发布日期：2023-05-08
> 原文作者：Michael Neubarth

---

## 核心要点

- 阿姆斯特丹的 KubeCon Europe 2023 售罄，到场 **10,000+ 人**，其中 **58%** 是首次参会，另有 **2,000 人**在等候名单上。
- 大会 keynote 把 Kubernetes 的采用障碍归为三类**复杂性**：全球平台规模下的配置管理、痛苦的升级过程、多集群管理。
- 分析师把 Kubernetes 定位为「云的操作系统」乃至「下一个数据中心」，与 CNCF 年度调研的结论一致。
- 平台工程（platform engineering）是本届最热话题，标志性变化是大量厂商开始宣称提供 **golden path**——推荐而不强制的既定最佳实践。
- D2iQ 提出的「即时平台工程」（instant platform engineering）主张：用正确的平台和工具链，让开发者在 guardrails 之内保持自助与自管。
- 该文是 D2iQ 的厂商客座文章，结论最终落到自家产品 DKP 上，读的时候需要把行业判断与产品叙事分开。

## 导读

这是一篇 KubeCon Europe 2023 的现场复盘，但它真正想说的是一个趋势判断：Kubernetes 赢了，赢的方式却是把复杂性摊到了每个 DevOps 团队头上，于是「平台工程」从 2022 年 11 月的热门话题变成了 2023 年 4 月的主流共识。文章引用了 Futurum、Intellyx 两家分析师的观察，把 golden path 的流行当作平台工程落地的信号，再借 D2iQ CTO 的口解释为什么非 Kubernetes 专家的团队去维护集群会持续低效。需要提醒的是，这是 D2iQ 的客座文章，最后三分之一是产品推介；行业判断可以参考，产品结论建议按自己的环境验证。

---

CNCF 的旗舰会议 KubeCon Europe 2023 上周在阿姆斯特丹举行，现场气氛热烈、门票售罄，吸引了超过 10,000 名参会者，其中 58% 是首次参会，另有 2,000 人在等候名单上。

正如 Futurum 分析师 Camberley Bates 所说：「KubeCon Europe 2023 反映出这个新平台的重要性正在上升。」Bates 表示，这「不只是关于开发，而是关于整个适应应用数字化时代的驱动力」。

Bates 说，Kubernetes 是支撑数字化时代新应用与新开发的 IT 基础设施。「你可以叫它容器、容器原生，或者 Kubernetes——它就是下一个平台。」

这种对 Kubernetes 上升势头的判断，与 CNCF 最新的年度调研结论一致：Kubernetes 正在成为「云的操作系统」。

D2iQ 产品管理副总裁 Dan Ciruli 认为，Kubernetes 的覆盖范围和意义还要更广——Kubernetes 正在成为「下一个数据中心」。

Ciruli 的观点与 Linux Foundation 及其他观察者的结论相符：他们认为 Kubernetes 正在支撑[超连接时代](https://d2iq.com/blog/ai-edge-ushers-hyperconnected-era)，在这个时代，数据中心会一直延伸到边缘。

## 平台工程正当红

调研显示，Kubernetes 的复杂性、安全性以及技能缺口是组织采用 Kubernetes 时面临的三大挑战。KubeCon Europe 2023 的 keynote 点出了三类需要缓解的「复杂性」：

- 在全球平台规模上管理配置的复杂性
- 痛苦的 Kubernetes 升级
- 多集群管理

正如我在最近一篇文章中所说，已经出现了不少[技术与方法](https://d2iq.com/blog/simplify-kubernetes-management)来简化 Kubernetes 管理。这场「把 Kubernetes 复杂性从 DevOps 团队肩上卸下来」的运动，正是平台工程成为热门趋势的原因。

自 2022 年 11 月在 KubeCon 北美站成为热门话题以来，平台工程的发展势头持续加速。长期跟踪这一趋势的 Intellyx 分析师 Jason Bloomberg [在接受 The Cube 采访时指出](https://www.youtube.com/watch?v=QqXKC9-T6s8&list=PLenh213llmcYq9F-TFIkao0jfG0P5m7Yq&index=23)，平台工程是 KubeCon Europe 2023 的关键主题之一。

Bloomberg 说，一个值得注意的新动向是：如此多的厂商都在宣称自己要提供 golden path，而 golden path「本质上是平台工程方法**不会强制**、但会**推荐**的一套既定最佳实践」。

## 关键在于「即时平台工程」

在接受 The Cube 采访时，D2iQ CTO Deepak Goel 被问及[他对平台工程的看法](https://www.youtube.com/watch?v=PcaY114pfss&list=PLenh213llmcYq9F-TFIkao0jfG0P5m7Yq&index=26)。Deepak 解释说，当不具备 Kubernetes 专业能力的 DevOps 团队被派去部署和维护 Kubernetes 环境时，低效就出现了。

平台工程不仅移除了部署和管理 Kubernetes 的复杂性——这部分工作吞掉了 DevOps 团队大量的时间和精力——还缓解了在众多组织中蔓延的云与集群散乱（cloud and cluster sprawl）问题。

正如 Deepak 所解释的：「自云服务出现以来就有一种趋势：开发者开始各干各的，这导致不同工具、同一件事的不同做法大量繁殖。」

Deepak 说，平台工程所做的，「是把这些五花八门的做法收敛到一套标准工具上，让开发者依然能获得他们期望从云原生平台获得的敏捷性，但以一种更一致、更具成本效益的方式」。

Deepak 解释说，通过提供一致且标准化的 Kubernetes 部署与管理方式，平台工程把开发者从与 Kubernetes 配置搏斗的负担中解放出来，让他们能专注于开发应用，生活也因此轻松一些。

Deepak 说，D2iQ 通过提供 instant platform engineering，让组织的平台工程过程更加容易——「也就是使用正确的平台、正确的工具，为开发者提供一个他们仍然感觉是自管、自助的环境，但这个环境处在平台工程所提供的 guardrails 之下」。

Deepak 说，平台工程的核心是创建可复用的标准工具，这些工具可扩展、保持一致，并让平台管理也保持一致。

D2iQ 的 Kubernetes Platform（DKP）在一个[即时平台工程方案](https://d2iq.com/blog/simplify-kubernetes-instant-platform-engineering)中提供了上述所有好处，开箱即达到生产就绪。组织不必重新发明轮子，直接部署一个由业界最熟练的 Kubernetes 工程师构建的、最先进的 Kubernetes 管理平台即可。

*想了解你的组织如何通过即时平台工程获得 Kubernetes 敏捷性的全部好处，[请联系 D2iQ 的专家](https://d2iq.com/contact)。*

> 💡 **译注**：为什么「golden path」被当成平台工程落地的标志？因为平台工程最难的不是技术，而是**说服**：平台团队一旦把标准强加给开发者，就会立刻变成新的审批瓶颈，开发者会绕过它去用云控制台。golden path 的设计思路是把「推荐路径」做到足够顺滑——模板化、脚手架、默认安全配置、开箱可用的 CI/CD——让走标准路径比绕过它更省事。于是采用率来自吸引力而非强制力，这也是 Bloomberg 强调「不强制的既定最佳实践」的原因。理解这一点，才能判断一个平台团队是在做平台工程，还是在做又一个工单系统。

## 总结

- **规模数据本身是结论**：10,000+ 到场、58% 首次参会、2,000 人等候名单——这组数字说明 Kubernetes 的采用者基数仍在快速扩张，新增人群恰恰是最缺 Kubernetes 专业知识的那批人。
- **复杂性被具体化为三件事**：全球规模的配置管理、升级、多集群。这三项都不是「会不会用」的问题，而是「规模上来之后运维成本曲线怎么走」的问题，也正是平台工程要承接的部分。
- **平台工程的信号是 golden path**：厂商集体转向提供推荐路径，说明市场已经从「卖 Kubernetes 发行版」转向「卖使用 Kubernetes 的方式」。对买方来说，这意味着选型重点应从功能列表转向「这条路径是否真的比绕过它更省事」。
- **「即时」的含义是开箱生产就绪**：Deepak 的表述里，instant 对应的是不必从零搭建平台，而是部署一个已由专家构建好的管理平台。这是一种取舍——省掉自建成本，换来对平台实现的依赖。
- **注意文章的立场**：这是 D2iQ 的客座文章，分析师引语与行业趋势部分有参考价值，而「DKP 提供所有好处」属于产品叙事。评估同类方案时，建议把「是否提供 golden path」「guardrails 的粒度」「多集群与升级路径」当作可比维度。
