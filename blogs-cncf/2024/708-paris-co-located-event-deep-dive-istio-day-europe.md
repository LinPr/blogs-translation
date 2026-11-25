# 巴黎同址活动深度解析：Istio Day Europe

> 原文标题：Paris Co-Located event deep dive: Istio Day Europe
> 原文链接：https://www.cncf.io/blog/2024/02/12/paris-co-located-event-deep-dive-istio-day-europe/
> 发布日期：2024-02-12
> 原文作者：Zack Butcher、Iris Ding

---

## 核心要点

- Istio Day 是每年举办两次的社区活动，2024 年巴黎站是**第三届**；第一届在 2023 年 KubeCon Europe（阿姆斯特丹）同址举办，它取代的是 2019 年首办、当时 Istio 尚未进入 CNCF 的 ServiceMeshCon。
- 今年的两个重点是 **ambient mode 的成熟**——包括在不同 Kubernetes 发行版与 CNI 之间的兼容性——以及组织如何用 Istio 支撑 AI、多集群、部署优化、安全与可观测性等业务需求。
- 议程是全天制：keynote、lightning talk、panel、技术深潜，主题覆盖 DNS、证书轮转、多集群部署、Istio 自身开发等；另设创始人与核心维护者的 Ask Me Anything 环节。
- 参会不要求预备知识，但对 service mesh 概念和 Istio 目标有基本了解，能更充分地用好现场机会；场次按初学到熟练分层设计。
- Istio 社区在 KubeCon 主会场设有项目展位，活动期间大部分维护者、Steering Committee 与 Technical Oversight Committee 成员都会到场。

## 导读

这篇是 Istio Day Europe 的会前说明，回答的是「这个同址活动值不值得来、来了能拿到什么」。它交代了活动的来历——第三届、接替 ServiceMeshCon——以及今年刻意的重心转移：ambient mode 从「概念演示」走向「跨发行版、跨 CNI 的兼容性验证」，同时补上 AI、多集群、安全这些真实业务场景的案例。对正在评估 service mesh 选型、或者已经在生产跑 Istio 想找同行的读者，这份议程说明能帮你判断该去听哪几场、该找谁聊。

---

[Istio Day](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/istio-day/) 是面向业界应用最广泛、功能最丰富的 service mesh 的半年一次社区活动。参会者能听到在生产环境运行 Istio 的经验教训、Istio ambient mode 的最新进展，并有机会结识整个 Istio 生态的维护者并向他们学习。

这将是第三届 Istio Day。[第一届 Istio Day](https://istio.io/latest/blog/2023/istio-at-kubecon-eu/) 与 2023 年的 KubeCon Europe 同址举办，地点在阿姆斯特丹。这个同址活动取代的是 ServiceMeshCon——后者首办于 2019 年，当时 Istio 还不是 CNCF 项目。

**哪些人参加 Istio Day 收获最大？**

开发者、运维人员、平台工程师、架构师、产品经理、开源爱好者，以及希望提升公司内微服务管理水平与生产力的 C 级高管。

**今年有什么新的、不一样的东西？**

今年 Istio Day 会强调两个关键方向：一是 ambient mode 的成熟，包括在不同 Kubernetes 厂商与 CNI 之间的兼容性；二是关于组织如何用 Istio 满足其业务需求的全新洞察与案例研究——这些需求包括交付 AI、多集群配置、部署优化、世界级的安全、完整的可观测性等等。

> 💡 **译注**：ambient mode 之所以把「跨发行版、跨 CNI 的兼容性」单列为重点，是因为它把 sidecar 从数据面拿掉之后，流量劫持改由节点级的 ztunnel 完成，这一步直接依赖宿主机的网络栈与 CNI 行为。换句话说，ambient 的可用性不再由 Istio 自己决定，而是由它下面那一层 Kubernetes 网络实现决定——这是它从 demo 走向生产时必须跨过的门槛。

**这一天会是什么样？**

Istio Day 是全天活动，安排了大量面向各技能层级的精彩场次。它包含 keynote、lightning talk、panel，以及围绕 DNS、证书轮转、多集群部署、Istio 开发等主题的技术深潜。还有多场采用历程分享，参会者可以参加由创始人和核心维护者组成的 Ask Me Anything Istio panel。Istio 社区在 KubeCon 主会场也会设有项目展位，欢迎来和我们的社区成员见面！

**需要先做点功课吗？**

虽然不需要提前准备，但对 service mesh 的概念、以及 Istio 具体想达成的目标有基本了解，能让参会者更充分地利用现场机会。场次是按从初学到熟练的所有经验层级设计的。

**想找社区？**

Istio Day 为参会者提供了极好的学习与协作机会。大部分项目维护者、Steering Committee 和 Technical Oversight Committee 成员都会在场。许多人数年的真实经验、来之不易的实战故事，以及独特而有创造力的洞见，无论你处在 service mesh 之旅的哪个阶段，都保证是一次加速。

*本文由联合主席 Iris Ding 撰写，她期待在巴黎标志性的景致与著名美食的背景之下，与多元而遍布全球的 Istio 贡献者与用户社区协作。此外，她还盼着能在塞纳河边散几次春日的步。*

CTA：现在报名 KubeCon + CloudNativeCon Paris 2024、并顺便参加 Istio Day 还来得及。全部细节见[这里](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/register/?utm_source=www&utm_medium=homepage&utm_campaign=kubeconeu24&utm_content=hero&__hstc=60185074.297be9e3027cb492e63d5e1b25832345.1706647740584.1707166896566.1707322701090.5&__hssc=60185074.2.1707322701090&__hsfp=833781297)！

---

## 总结

- **定位**：Istio Day 是 Istio 生态里唯一的「纯项目」社区活动，第三届落地巴黎，接替的是 2019 年的 ServiceMeshCon，说明 CNCF 把 service mesh 的议程收拢到了具体项目名下。
- **今年的风向标是 ambient mode**：议程把「跨 Kubernetes 厂商与 CNI 的兼容性」摆在台面上，意味着 ambient 的讨论重点已经从「省掉 sidecar」转向「在各种真实网络栈上能不能跑稳」。
- **内容结构对分层用户友好**：keynote 与 AMA 面向决策者与新手，DNS、证书轮转、多集群这类技术深潜面向已经有生产负载的团队。
- **人际价值大于内容价值**：维护者、Steering Committee、TOC 成员集中到场，加上主会场展位，这是低成本建立直接联系的机会。
- **前置门槛几乎为零**：只要求对 service mesh 有基本概念，不必提前准备。
