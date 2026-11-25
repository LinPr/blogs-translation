# KubeCon + CloudNativeCon 北美 2024 终极回顾：CNCF 大使版

> 原文标题：The ultimate KubeCon + CloudNativeCon North America 2024 recap: the CNCF ambassadors’ edition
> 原文链接：https://www.cncf.io/blog/2024/11/26/the-ultimate-kubecon-cloudnativecon-north-america-2024-recap-the-cncf-ambassadors-edition/
> 发布日期：2024-11-26
> 原文作者：Dotan Horovits

---

## 核心要点

- 盐湖城这届 KubeCon NA 2024 有 **9,000 多名**参会者，是疫情之后北美规模最大的一届，开场 keynote 举手统计显示约 **50%** 是首次参会。
- 彼时 CNCF 托管 **208 个**项目、**255k** 贡献者、覆盖 **193 个国家**；Flatcar 成为 CNCF 接纳的**第一个操作系统发行版**（进入 Sandbox），wasmCloud 从 Sandbox 晋升 Incubation。
- **Dapr**（3,700 名贡献者、400+ 组织）与 **cert-manager**（**86%** 的新建生产集群默认部署）在这一届双双毕业。
- 可观测性主线是向 OpenTelemetry 收敛：**Jaeger v2** 基于 OTel Collector 框架重构，**Prometheus v3** 瞄准 OTel metrics 的事实标准后端。
- OpenMetrics 已归档并入 Prometheus，并启动 **OpenMetrics 2.0** 工作组，第一阶段先做需求收集与范围界定。
- CNCF 新开 **architecture.cncf.io** 子站，首批发布 Allianz Direct 的平台工程与 Adobe 的 Cell-based 架构两份参考架构。

## 导读

这篇文章是 CNCF 官方 KubeCon+CloudNativeCon 北美 2024 回顾直播的文字版，主持人是 CNCF 大使 Dotan Horovits，嘉宾是 Viktor Farcic 和 Max Körbächer。一场一小时的对话被压缩成一条主线：CNCF 这一年新增了什么（Flatcar）、什么长大了（wasmCloud、Dapr、cert-manager），以及可观测性领域正在发生的结构性变化——Jaeger 与 Prometheus 都在向 OpenTelemetry 靠拢。文中给出的数字密度很高，适合当作这一届 KubeCon 的速查表；对只想抓重点的读者，读完「核心要点」和这篇导读就够，想看每条新闻的来龙去脉再往下读。

---

*本文是 11 月 19 日举办的 [CNCF KubeCon+CloudNativeCon NA 2024 回顾直播](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-live-with-the-experts-cloud-native-ambassadors-share-the-best-of-kubecon-2024/) 的总结。*

想补上 KubeCon 的高光与结论？那就听最懂云原生这片地盘的人来讲——[CNCF 大使](https://www.cncf.io/people/ambassadors/)们。

我要感谢 KubeCon 背后的组织 *Cloud Native Computing Foundation (CNCF)*，邀请我主持它的[官方 KubeCon+CloudNativeCon 北美 2024 回顾专场](https://community.cncf.io/events/details/cncf-cncf-online-programs-presents-live-with-the-experts-cloud-native-ambassadors-share-the-best-of-kubecon-2024/)。CNCF 托管着 Kubernetes、Argo、Backstage、OpenTelemetry 以及我们知道并喜欢的 200 多个云原生项目。完整录像可以在 [CNCF 官方 YouTube 频道](https://www.youtube.com/watch?v=WHT1CisdKEE&list=PLj6h78yzYM2Pw4mRw4S-1p_xLARMqPkA7&index=310&t=4s)的 *KubeCon + CloudNativeCon Salt Lake City 2024* 播放列表里找到。

在这场回顾里，我和同为 CNCF 大使的云原生专家 [Viktor Farcic](https://www.linkedin.com/in/viktorfarcic)、[Max Körbächer](https://twitter.com/mkoerbi) 一起拆解了盐湖城传来的重大发布与关键主题：最出彩的演讲、同期举办的 co-located 活动，以及那些让人印象深刻的走廊闲聊。

本文就是那场满是高光的一小时讨论的回顾。开始吧。

## 专家阵容：Viktor Farcic 与 Max Körbächer

Viktor Farcic 是 [Upbound](https://www.upbound.io/) 的首席「捣蛋鬼」（lead rapscallion），也是出版过书的作者。他是 YouTube 频道 [DevOps Toolkit](https://www.youtube.com/c/devopstoolkit) 的主理人，也是 [DevOps Paradox](https://www.youtube.com/c/DevOpsParadox) 的联合主持。用他自己的介绍：他就是「那个 Crossplane 的人」。

Max Körbächer 是 [Liquid Reply](https://www.reply.com/liquid-reply/en/) 的联合创始人。他是 CNCF 环境可持续性技术咨询组（Environmental Sustainability TAG）的联合主席，在 Kubernetes release team 服务过 3 年。他运营着慕尼黑 Kubernetes Meetup，以及慕尼黑和乌克兰的 Kubernetes Community Days。

## KubeCon 与云原生生态的现状

盐湖城这一届 KubeCon 真是精彩！它是疫情之后北美规模最大的一届 KubeCon，**参会者超过 9,000 人**。

同样令人感慨的是开场 keynote 上的一幕：CNCF CTO Chris Aniszczyk 问「谁是第一次来」，**半个会场的人举起了手**。Chris 确认大约有 50% 是新面孔。CNCF 在这些活动之后一贯会发布透明度报告，可以留意后续。

这一届 KubeCon 也是庆祝 [Kubernetes 十年](https://horovits.medium.com/kubernetes-turns-10-a-fireside-chat-with-kelsey-hightower-on-its-impact-and-future-475bbc7137a4)的机会——正是这个项目开创了 CNCF 和整个云原生生态。它的成长幅度令人吃惊：截至这届 KubeCon，CNCF 旗下有 **208 个项目**，由来自 **193 个国家**的 **255k 贡献者**共同维护。[CNCF landscape](https://landscape.cncf.io/) 已经拥挤到这种程度：连我都开始给人讲[怎么看懂 CNCF landscape](https://www.youtube.com/watch?v=Fqm0yZif-ns) 了 :-)

下面看几条项目层面的新闻与高光。

### Flatcar 加入 CNCF：一个云原生 Linux OS

CNCF 的新成员是 Flatcar。这其实是 CNCF 第一次接纳一个操作系统发行版。正如 Chris Aniszczyk 所说：「一个安全的、社区所有的云原生操作系统，是 CNCF 技术栈此前缺失的一层。」

Flatcar 提供的是一个轻量 Linux OS，源自 CoreOS，专门为承载容器负载而定制。Max 说这个项目一直在「谁来过手」的状态里——他指出，对需要给组织挑一个「推荐黄金镜像」的平台工程师来说，它很有价值。

Viktor 则指出：虽然这是个重要的补充，但它是一个偏底层的组件，终端用户并不会直接接触、也不太关心，尤其是在用 EKS、GKE 这类托管 Kubernetes 的时候。

要向最初开发它的 Kinvolk 团队致敬，也要感谢 Microsoft 在被收购后的这些年里继续推进它，并最终把它贡献给 CNCF Sandbox。细节见[公告](https://www.cncf.io/blog/2024/10/29/flatcar-brings-container-linux-to-the-cncf-incubator/)。

### wasmCloud 晋升孵化：CNCF 里的 WebAssembly

除了有新项目进入 CNCF Sandbox，也有项目从 Sandbox 晋升到 Incubation，其中之一就是[广受欢迎的 WebAssembly 平台 wasmCloud](https://horovits.medium.com/wasmcloud-the-kubernetes-for-webassembly-02a5025c6115)。

我此前就写过，[WebAssembly 是云原生演进的下一个前沿](https://horovits.medium.com/webassembly-the-next-frontier-in-cloud-native-evolution-eef0ff965716)，而 wasmCloud 是这股潮流在 CNCF 技术栈里的基石。这个项目有 100 多名稳定贡献者，来自 73 家不同公司。

wasmCloud 的生产用户包括 Adobe、Orange、MachineMetrics、TM Forum 的成员 CSP，以及 Akamai Technologies。有意思的是 wasmCloud 的使用场景跨度极大：从工业 IoT、汽车，到数字服务与银行。Max 特别提到 Siemens 在 co-located 活动 wasmCon 上的演讲，他们分享了在嵌入式开发上的用例。

Viktor 认为 WASM 不是来取代容器的，而是与容器并存、在边缘计算这类场景里提供价值。Max 补充说，如果把 WASM 跑在 Kubernetes 里，它几乎可以借用 Kubernetes 的整个生态。wasmCloud 晋级的更多信息见[公告博客](https://www.cncf.io/blog/2024/11/12/cncf-welcomes-wasmcloud-to-the-cncf-incubator/)。

### Dapr 与 cert-manager 达到 CNCF 毕业级别

CNCF 的最高成熟度等级是 Graduation。这一届 KubeCon 上有两个重要项目毕业：Dapr 和 cert-manager。

分布式应用运行时项目 Dapr 如今有来自 400 多个组织的 **3,700 名个人贡献者**，这是项目成熟度与可持续性的有力证明。它被数万个组织使用，包括 Grafana Labs、FICO、HDFC Bank、SharperImage.com 和 ZEISS。

盐湖城现场办了一场盛大的毕业派对。恭喜创立并担任首席维护者的 Microsoft Azure 团队，恭喜同样主导该项目的 Diagrid，以及所有维护者和参与者。见[公告](https://www.cncf.io/announcements/2024/11/12/cloud-native-computing-foundation-announces-dapr-graduation/)。

另一个毕业的关键组件是 cert-manager。它毕业毫不意外——如今它几乎是签发与续期 TLS / mTLS 证书的事实标准，我们甚至已经把它当成理所当然。事实上，**86% 的新建生产集群在创建时就默认部署了 cert-manager**。

回头看十年前，我们可能要花半天时间配证书，或者因为证书过期把集群搞挂。Viktor、Max 和我一致认为：现在它能开箱即用，实在是一种幸福。见[公告](https://www.cncf.io/announcements/2024/11/12/cloud-native-computing-foundation-announces-cert-manager-graduation/)。

## Jaeger 与 Prometheus 和 OpenTelemetry 打好配合

可观测性方面最大的新闻是两个毕业项目的重大版本发布：[Jaeger v2](https://horovits.medium.com/jaeger-v2-unveiled-distributed-tracing-powered-by-opentelemetry-be612dbee774) 和 [Prometheus v3](https://horovits.medium.com/prometheus-3-0-unveiled-highlights-from-promcon-europe-2024-1c5edca32c87)。有意思的是，这两个版本背后有一条清晰的主线——OpenTelemetry。

Jaeger 被重新架构，以利用 OpenTelemetry Collector 框架；而 Prometheus 的目标是成为 OpenTelemetry metrics 的事实标准后端。看到这些 CNCF 项目之间这样协作、共同推动统一可观测性，真的很棒。

> 💡 **译注**：Jaeger v2 把自身重建在 OTel Collector 框架之上，动机不是「换个技术栈」，而是停止维护第二套 ingestion 逻辑。Collector 的 receiver / processor / exporter 已经由社区大规模验证，Jaeger 只需在其上实现自己的存储与查询，就能免费获得 OTLP 兼容、采样、批处理等能力——这也是为什么「可观测性后端向 OTel 收敛」在 2024 年从口号变成了代码。

在 OpenTelemetry 这一侧，我们在 KubeCon 上分享了 CI/CD 可观测性特别兴趣小组（OTel CI/CD）的工作。

更多信息见 [CNCF 博客](https://www.cncf.io/blog/2024/11/04/opentelemetry-is-expanding-into-ci-cd-observability/)。

另外，OpenMetrics 已被归档并合并进 Prometheus，如今正着手 OpenMetrics 2.0。Prometheus 下成立了新的工作组，第一阶段重点是需求收集与 2.0 的范围界定。这是你施加影响的机会。详见[这篇文章](https://horovits.medium.com/openmetrics-is-archived-merged-into-prometheus-d555598d2d04)。

### CNCF 终端用户分享的云原生参考架构

除了新项目，CNCF 也在研究如何帮助用户基于云原生技术栈，为不同场景设计与架构系统。End User TAB（技术咨询委员会）就是收集终端用户反馈与经验的组织。

在 TAB 之下成立了参考架构工作组，用来收集参考案例、为构建云原生应用提供可操作的指导与示例。它已发布第一批参考架构：*Allianz Direct* 的「通过平台工程实现扩展」，以及 *Adobe* 用 Cell-based 架构扩展其 Service Delivery Foundation。

作为一名前系统架构师，这类真实世界的架构模式一直是我在 KubeCon 和其他社区聚会上讨论的话题。我很期待这个新举措——它让这类讨论有了落脚点，也让社区能以有组织的方式分享大规模生产部署的设计蓝图。

为此 CNCF 开了个新的子域：[architecture.cncf.io](https://architecture.cncf.io/)。建议收藏，我相信会持续有新的参考架构加进来。事实上，你也可以在这个页面提交自己的参考架构，分享给全世界。

### 还没完

什么，没有 AI？别担心。在那场一小时的炉边谈话里，我们聊到了人工智能与机器学习——这也是本届 KubeCon 的一大主题——以及平台工程、环境可持续性倡议等等。

完整节目可以在 [YouTube](https://www.youtube.com/watch?v=1TrPev5IzB8&list=PLd57eY2edRXz4djMETYTm-2p8WGTdoX3D&index=1) 或各大播客平台的 [OpenObservability Talks](https://creators.spotify.com/pod/show/openobservability/episodes/CNCF-Ambassadors-Share-the-Best-of-KubeCon-2024---OpenObservability-Talks-S5E06-e2rffal) 上收听。

---

## 总结

- **规模信号**：9,000+ 参会者、约一半是首次参会，说明云原生的新增人口仍在源源不断地进入，而不是只靠老面孔循环。
- **成熟度分层已经很清楚**：Flatcar 补上了 OS 这一层（Sandbox），wasmCloud 证明 WebAssembly 能在 CNCF 里长大（Incubation），Dapr 与 cert-manager 则用贡献者规模与「86% 新建集群默认部署」这样的渗透率说明什么叫毕业。
- **可观测性的重心在向 OTel 迁移**：Jaeger v2 直接建在 OTel Collector 框架上，Prometheus 争夺 OTel metrics 后端的位置，OpenMetrics 归档后以 2.0 的形式回到 Prometheus 名下——三条独立新闻指向同一个方向。
- **别把「毕业」当成终点**：Jaeger v2 与 Prometheus v3 都是在毕业后立刻做大版本重构，成熟度等级衡量的是治理与可持续性，不是技术冻结。
- **参考架构是这届被低估的产出**：Allianz Direct 与 Adobe 的两份架构，加上 architecture.cncf.io 这个可投稿的子站，对正在做平台选型的人比任何发布都更直接可用。
- 一句话：这一届 KubeCon 的主题不是「又多了几个项目」，而是既有项目之间开始互相接线——OS 层、运行时层、可观测层各自归位。
