# Kubernetes 与更远处：与 Kelsey Hightower 的年终对谈

> 原文标题：Kubernetes and beyond: a year-end reflection with Kelsey Hightower
> 原文链接：https://www.cncf.io/blog/2024/01/22/kubernetes-and-beyond-a-year-end-reflection-with-kelsey-hightower/
> 发布日期：2024-01-22

---

## 核心要点

- Kelsey Hightower 认为可观测性的问题不是「采得不够多」，而是「不知道为什么采」——观测应当由目标驱动，而不是无目的囤数据。
- 他把 Kubernetes 与 Linux 类比：Linux 退到下层、不再被终端用户直接谈论；如果 20 年后 Kubernetes 还是「前端」，说明没有进步。
- 关于 AI 与可观测性 UI，他反对用 AI 取代现有界面，理由是现有 UI 已经承载了资深工程师的心智模型。
- 他区分「选择」与「复杂」：CNCF 项目多带来的是可见的透明度，而非纯粹的复杂度；类比是镂空机械表与密封表。
- 他认为云原生的成功在于标准化：S3 协议这类能力已经可以跨厂商使用，离开云不等于放弃云的技术。
- 对 AI/ML 这类专用负载，他的答案是「Kubernetes 做底座、框架和平台建在上面」，而不是把 Kubernetes 本身撑到无所不包。

## 导读

这是 OpenObservability Talks 的年度对谈，主持人是 Dotan Horovits，嘉宾是 Kelsey Hightower。话题从 2023 年的开源、DevOps、可观测性讲起，但真正的主线只有一条：技术成熟之后应当「消失」到下层去，而不是持续占据前台。Kelsey 用 Linux、容器运行时与 S3 协议三个例子反复论证这一点，并把同一逻辑推到可观测性上——系统越可预测，需要观测的就越少。文中的立场未必都成立，但它是理解「平台工程为什么强调抽象」的一把钥匙。

---

随着 2023 年走向尾声，本年度最后一期 OpenObservability Talks 聚焦这一年里开源、DevOps、可观测性等领域发生了什么，并展望未来。

我很高兴请到一位特别嘉宾：Kelsey Hightower，技术社区中的知名人物，尤其以他对 Kubernetes 生态的贡献为人熟知。

我们回顾了开源的科技图景中的意义——协作的力量如何孕育突破性的想法。我们深入探讨了多个项目的成熟度，包括 Kubernetes，并认识到随着这些项目成熟，稳定性变得至关重要。Kelsey 谈到了云原生技术不断演进的格局，并指出「离开云」并不意味着放弃类云的技术。

讨论还强调，行业在标准化云这件事上的努力取得了成效：像 S3 协议这样的技术，已经可以跨厂商平台使用。

## 2024 及以后，可观测性走向何方？

在可观测性方面，我们探讨了 logs、traces、metrics 的融合，Kelsey 就这些可观测性组件的演进给出了有价值的见解。我们深入讨论了在各类[可观测性工具](https://logz.io/learn/observability-tools-platforms-guide/)之间统一语义约定（semantic conventions）与规范时所面临的挑战与机会。

Kelsey 分享了对 [AI](https://logz.io/news-posts/logzio-integrates-generative-ai-open-360/) 在可观测性中角色的务实看法，并质疑了「AI 应当取代现有 UI」这一主张。他认为，现有的 UI 已经反映了资深从业者的心智模型。

他设想的未来是：AI 辅助做出数据驱动的决策，但他同时警告不要被围绕 AI 的炒作带偏。

「未来其实是回到人类本来就在用的工作方式，只是教我们的系统允许那种程度的定制化，」他说。

> 💡 **译注**：这里的分歧点值得展开——「AI 生成查询/图表」和「AI 取代界面」是两件不同的事。前者是降低操作成本，后者要重新定义人与系统的信息接口。Kelsey 的反对理由在于：界面是领域知识的外化产物，把它换掉等于丢掉那些知识，除非新界面能承载同样的判断力。

## Kubernetes 的未来：从诞生到成熟

Kelsey 把 Kubernetes 的发展轨迹与 Linux 相类比，认为 Kubernetes 是一个超越具体实现的基础性组件。他探讨了面向特定工作负载的平台的可能性，并预测会出现一种转变：Kubernetes 可能变得没那么显眼，但依然是关键的基础构件。

Kelsey 分享了他对 Kubernetes 演进性质的看法，强调把声明式 API 结构化、把控制循环与 CRD 实现分离的重要性。对话最后展望了「基础设施即数据」（infrastructure as data）的未来，认为这为用户体验与界面设计打开了新的可能。

我们还深入讨论了容器化的趋势，把源头追溯回 Docker。Docker 让容器走入聚光灯下，普及了 Linux Containers，并驾驭了 Linux 内核里的容器运行时能力，比如 LXC。然而，正如 Kelsey 指出的，曾经的兴奋点最终变成了商品。

Kubernetes 作为一股变革力量出现，把 Docker 与其他容器运行时推到了更下一层。Kelsey 用 Linux 的演进作类比，暗示 Kubernetes 可能走上相似的轨迹。Kelsey 指出，如果 20 年后我们还在把 Kubernetes 当作我们所做事情的前端来讨论，那意味着没有发生进步。

「我认为，如果你足够诚实，并且真的希望延续那场把我们带到 Kubernetes 的演进，你大概也应该希望延续那场让 Kubernetes 消失的演进，」他说。

## Kubernetes 与专用工作负载将走向何处

对话随后转向 Kubernetes 的广泛用例，从传统后端应用到边缘计算和 IoT。我表达了对把 Kubernetes 摊得太薄的担忧，尤其是当它被用于 AI/ML（人工智能与机器学习）这类专用工作负载时。

Kelsey 用演示 Kubernetes 如何有效处理 AI 工作负载来回应，他拆解了在 Kubernetes 环境中运行 AI 流程所涉及的各个步骤。他强调，Kubernetes 的通用性允许组件可插拔，使它能够适应各种用例。

Kelsey 讨论了在支持专用工作负载与保持 Kubernetes 简洁之间的平衡。他强调需要把框架和平台建在 Kubernetes 之上，并举了 Cloud Foundry 和 Heroku 作为例子。

尽管他承认 Kubernetes 未必适合每个用例，但他强调它作为基础层的角色，这一层可以被专用平台增强。我仍然认为，扩展 API 以支持专用工作负载会影响稳定性、可靠性与[安全性](https://logz.io/blog/strengthen-kubernetes-secure-observability/)，这需要被纳入考量。

## 拆解可观测性中的复杂性与抽象

对话绕到了 Kubernetes 的复杂性上，这是许多开源用户都体验过的。很多人甚至拿它和虚拟机的「简单」作对比。Kelsey 剖析了管理 VM 的种种挑战：从配置操作系统，到负载均衡与网络连通性。Kelsey 甚至一路讲到机架、供电与制冷——对我来说这有点扯远了，因为如今无论是 Kubernetes 用户还是 VM 用户，都不直接管数据中心。

他论证说，Kubernetes 虽然同样需要管理，但通过提供一层抽象简化了这些复杂性。在 VM 世界里，等效的做法需要大量额外的工具与框架去搭建，而 Kubernetes 把这些打包在一起，并透明地把这些要素暴露给最终用户。

超出 Kubernetes 之外，对话深入到云原生计算基金会（[CNCF](https://logz.io/blog/fireside-chat-with-cncf-cto-opentelemetry-more/)）以及云原生版图不断增长的复杂性。我表达了对 CNCF 内项目与选项数量多到让人困惑的担忧。

Kelsey 的回应是区分「选择」与「复杂」，断言以各种项目形式呈现的透明度是有益的。他拿手表作比：一块能看见零件的复杂机械表，往往比一块把机构藏起来的密封表更让人觉得精妙。

关于可观测性的讨论引出了一个关键问题：我们为什么观测？Kelsey 质疑了当前那种没有明确目的、只管大量采集数据的做法。他设想的未来是：可观测性由具体目标驱动，从而产出可行动的洞察。

借用汽车的类比，他强调可观测性应当聚焦于关键指标，比如速度，并且心里有明确目的——在这个例子里是避免吃超速罚单。对话凸显了行业需要成熟起来，走向构建更可预测的系统，以减少对大规模可观测性的依赖。

「我们为了某个目的而观测，」他说。「我认为接下来的方向是，更多系统会向『我们观测的原因』靠拢，而那将成为新的 UI。」

## 可观测性的未来：走向成熟的呼吁

在谈到可观测性的未来时，Kelsey 强调系统变得更接近可预测的有限状态机很重要。他主张软件工程要成熟起来，重点是构建规格清晰、副作用有限的软件。

虽然他承认改变「稳定就是无聊」这一认知并不容易，但他强调必须摆脱当前这种持续救火的范式，采取更成熟的做法。

与 Kelsey 的对话为可观测性的演进、Kubernetes 与云原生生态的角色，以及软件行业面临的挑战提供了有价值的见解。当行业继续与复杂性缠斗时，软件工程与可观测性走向成熟的呼吁就变得越来越切题。

当可观测性由目的、以及对系统行为的清晰理解驱动时，它握有通往更稳定、更高效的软件开发未来的钥匙。

想了解更多？收听 OpenObservability Talks 最新一期完整讨论：*Kubernetes and Beyond: A Year-End Reflection with Kelsey Hightower*。

[Spotify](https://open.spotify.com/episode/47Ab6NXu94yAcUpY6Sy1Qp?si=EwSrjJ-dSOmjzHCha_kyvg) · [Google Podcasts](https://podcasts.google.com/feed/aHR0cHM6Ly9hbmNob3IuZm0vcy8yNmVmNTM4Yy9wb2RjYXN0L3Jzcw/episode/MDg0OGMzYzEtOTI5YS00MGEyLTk0ZTktMmU2NTgxNGY3Zjdh) · [Apple Podcasts](https://podcasts.apple.com/gb/podcast/kubernetes-and-beyond-a-year-end-reflection/id1521240652?i=1000639302744) · [Spotify for Podcasters](https://podcasters.spotify.com/pod/show/openobservability/episodes/Kubernetes-and-Beyond-A-Year-End-Reflection-with-Kelsey-Hightower---e2d2ak4) · [YouTube](https://www.youtube.com/watch?v=OVSIUMJxtLk)

---

## 总结

- **主论点**：成熟技术的标志是「不再被谈论」——Linux、容器运行时都走过这条路，Kelsey 认为 Kubernetes 也应如此，而他判断「20 年后还在当前端」就是失败。
- **对可观测性的批评**：问题不在采样率或存储成本，而在采集之前没定义目的。目标不清晰时，数据量增长只会放大排查成本，不会提高可解释性。
- **AI 的边界**：AI 可用于辅助决策与降低操作门槛，但不应以「替换现有 UI」为目标，因为 UI 里沉淀了资深工程师对系统的判断方式。
- **平台分层**：Kubernetes 保持通用与可插拔，AI/ML 这类专用负载由建在其上的框架与平台承接（如 Cloud Foundry、Heroku 的思路）。反对无限扩展 API 的一方担心的是稳定性、可靠性与安全。
- **对 CNCF 规模的看法**：项目数量多不等于复杂度高，透明度本身有价值；真正的成本在于用户要自己完成选择。
- **一句话**：这套论证的落点是「把复杂性收敛进抽象、把可预测性做进系统」，可观测性的终极形态是变得不那么被需要。
