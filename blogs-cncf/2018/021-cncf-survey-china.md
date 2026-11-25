# CNCF 调研：中国正借助云走向云原生

> 原文标题：CNCF survey: China is going native with cloud
> 原文链接：https://www.cncf.io/blog/2018/03/26/cncf-survey-china/
> 发布日期：2018-03-26
> 原文作者：Swapnil Bhartiya（TFiR 创始人）

---

## 核心要点

- 2017 年 12 月那次双年调研共 700+ 人响应，其中英文版 500 人、中文版 187 人——CNCF 第一次拿到足够体量的中文样本，因问卷是中文，结论更贴近中国市场而非泛亚洲（不含日本等主要经济体）。
- 中国的云形态与北美相反：60% 用 on-prem、24% 用私有云、仅 16% 用公有云；北美为 81% 公有云、61% on-prem、44% 私有云（多选口径）。中国公有云由阿里云主导（55%+），AWS 30%、OpenStack Cloud 28%、Azure 12%、GCP 约 6%。
- Kubernetes 占容器管理平台 35%，Azure Container Service 19%、Docker Swarm 16%、ECS 13%、Cloud Foundry 11%；49% 受访者已在生产使用 Kubernetes，另 49% 在评估，52% 把 Kubernetes 跑在阿里公有云上。
- 容器规模偏小：仅 6% 使用超过 5,000 个容器，约 32% 少于 50 个；36% 在开发阶段使用，32% 已上生产，57% 计划未来用于生产；仅 6% 在生产运行超过 50 个集群。
- 最大挑战是中国口径的复杂度（44%）、可靠性（43%）、选型编排方案困难（40%）、监控（38%）；北美则是安全（43%）、存储（41%）、网络（38%）、监控（38%），复杂度只排第五——中国市场更年轻，仍在过西方已过的关。
- serverless：25%+ 已在使用，约 23% 计划 12–18 个月内采用；平台选择上 Apache OpenWhisk 以 30%+ 居首，AWS Lambda 24%、Azure 14%、Google Cloud Functions 9%。

## 导读

这篇是 CNCF 双年调研的「中国分册」，回答的问题是「中国采用云原生的路径和北美到底差在哪」。结论不是「中国落后」这么简单，而是三条结构性差异：一是云形态——中国以 on-prem 与私有云为主，公有云集中度极高（阿里云一家过半）；二是阶段——容器规模小、Kubernetes 刚上生产、痛点是复杂度与可靠性而非安全合规；三是技术偏好——serverless 上明显偏向开源实现（OpenWhisk 反超 Lambda）。读完你能拿到一整套可与北美逐项对照的数字，也能理解为什么 CNCF 在 2018 年要把 KubeCon 首次搬到中国。

---

[Swapnil Bhartiya](https://www.tfir.io/) 是 TFiR: The Fourth Industrial Revolution 的创始人兼撰稿人，报道 Linux 与开源已有十年，同时也写科幻小说。

为了更好地衡量亚洲企业对 Kubernetes、Prometheus 这类开源与云原生技术的采用速度，CNCF 最近用中文开展了一次云原生调研。这项一年两次的调研为社区「量体温」，用来观察云原生技术的采用情况。2017 年 12 月的调研有 700 多人响应，其中 500 人回答英文版，187 人回答中文版。

这是我们第一次拥有足够全面、足够有代表性的样本与数据，用来理解云原生技术在中国的采用情况。由于问卷以中文进行，它反映的是中国市场，而不是包含日本等主要经济体在内的整个亚洲市场。我们预期未来的调研会用更多语言开展，以得到越来越清晰的图景。随着 CNCF 触达世界其他地区新的开发者、厂商与用户，代表性与回答会如何变化，会很有意思。

*附注：本文是《[Cloud Native Technologies Are Scaling Production Applications](https://www.cncf.io/blog/2017/12/06/cloud-native-technologies-scaling-production-applications/)》的续篇，那篇分析了英文版全球调研的趋势与数据。*

## **中国：开源的云原生重镇**

收集到的调研数据印证了一个事实：中国正以惊人的速度拥抱云原生与开源技术。

我们已经知道著名的 BAT（Baidu、Alibaba、Tencent）在用开源技术构建服务，用户数以十亿计。比如我最近采访了腾讯首席架构师 Bowyer Liu，他们用 OpenStack 构建了自己的公有云 TStack，运行 12,000 多台虚拟机（VM），覆盖 4 个区域的 7 个数据中心、17 个集群。TStack 管理着 300 多项服务，其中包括 QQ 与微信。TStack 同时也在使用 CoreOS、Docker、Kubernetes、KVM、HAProxy、Keepalived、Clear Container、Rabbitmq、MariaDB、Nginx、Ansible、Jenkins、Git、ELK、Zabbix、Grafana、InfluxDB、Tempest 和 Rally 等开源项目。

CNCF 的 18 家白金会员中有 4 家在亚洲，8 家黄金会员中有 3 家在亚洲。社区在亚洲运营 18 个 CNCF Meetup，其中 8 个在中国。此外，上一季度[贡献最活跃的前 10 家公司](https://all.devstats.cncf.io/d/4/companies-stats?orgId=1&var-period=q&var-full_name=All%20CNCF&var-metric=activity&var-repogroup_name=All&var-repogroup=all&var-companies=All)中有 3 家——Huawei、Fujitsu 和 Treasure Data——位于亚洲。

## **调研方法与受访者构成**

受访者覆盖从小型创业公司到大型企业的各种规模：

- 5,000 人以上：22%
- 1,000–4,999 人：16%
- 500–999 人：14%
- 100–499 人：27%
- 50–99 人：12%
- 10–49 人：8%

在所有受访者中，26% 来自科技行业，13% 来自容器/云方案厂商，12% 来自金融服务，11% 来自消费行业，6% 来自政府，6% 来自制造业。作为对比，北美调研中科技行业占 44%，第二大是容器/云厂商 14%，金融服务以 7% 排第三。中国在全方位拥抱云原生技术，而中国的金融服务行业相比西方同行似乎对云原生更开放。

## **他们跑在什么云上？**

公有云在美国市场继续占主导，而中国市场更多元。24% 的受访者使用私有云，仅 16% 使用公有云，60% 使用 on-prem。对照北美：81% 以上受访者使用公有云，61% 运行 on-prem，44% 使用某种私有云（该题可多选）。

在中国，阿里云仍是领先者，55% 以上受访者表示在用；30% 用 AWS，28% 用 OpenStack Cloud，12% 用 Microsoft Azure，约 6% 用 Google Cloud Platform。

在北美，AWS 仍是领先者，70% 的受访者在 AWS 环境部署容器；Google Cloud Platform 以 40% 居第二，Microsoft Azure 以 23% 排第三。与中国相比，北美只有 22% 的受访者表示使用 OpenStack。

> 💡 **译注**：这几组百分比之所以加起来超过 100%，是因为「你用哪些云」是多选题，而且 on-prem 与私有云并非互斥——一个自建 OpenStack 的团队既算 on-prem 也算私有云。真正值得读的是**相对排序**而非绝对值：中国样本里 on-prem 60% 高于公有云 16%，说明 2017 年底中国企业的容器主要还是跑在自己的机房里；而北美 81% 公有云说明托管云已是默认选项。同一个「云原生」，落在两种完全不同的基础设施底座上，后面的 Kubernetes 部署位置、OpenStack 使用率（中国 26% vs 北美 16%）都是这条差异的下游结果。

## **容器的增长**

在所有受访者中，仅 6% 使用超过 5,000 个容器。多数受访者（约 32%）使用少于 50 个容器，约 30% 使用 50–249 个。36% 的受访者在开发阶段使用容器，32% 已用于生产，57% 表示计划未来在生产中使用容器。多数受访者（22%）的机群规模在 6–20 台机器，21–50 台以 17% 紧随其后；只有 6% 拥有超过 5,000 台机器（含 VM 与裸金属）。

## **Kubernetes 的情况呢？**

不出所料——Kubernetes 仍是管理容器的第一平台。35% 的亚洲受访者表示用 Kubernetes 管理容器。Azure Container Service 占 19%，Docker Swarm 16%。ECS 以 13% 排第四，11% 表示使用另一个 Linux Foundation 项目 Cloud Foundry，6% 用 OpenShift，另有 6% 用 CoreOS Tectonic。这组数据说明，与美国的市场相比，中国的云原生生态要多元得多。

## **他们跑在什么环境上？**

调研中最有意思的发现是：49% 以上的受访者在生产中使用 Kubernetes，另有 49% 在评估使用。一些最知名的例子包括 [Jinjiang Travel International](https://www.linux.com/blog/managing-production-systems-kubernetes-chinese-enterprises)——全球前五大 OTA 与酒店公司之一，销售酒店、旅行套餐与租车。他们用 Kubernetes 容器把软件发布速度从数小时提升到数分钟，并借助 Kubernetes 提升在线工作负载的可扩展性与可用性。中国移动用容器替代 VM，以轻量方式在平台上运行各类应用，借助 Kubernetes 提升资源利用率。中国的国有供电企业国家电网用容器与 Kubernetes 提供故障韧性与快速恢复。京东（中国最大的公司之一，也是第一家进入《财富》全球 500 强的中国互联网公司）在去年这篇[博客](http://blog.kubernetes.io/2017/02/inside-jd-com-shift-to-kubernetes-from-openstack.html)里记录了它从 OpenStack 转向 Kubernetes 的过程。

如预期，52% 的受访者在阿里公有云上使用 Kubernetes，26% 用 AWS。相比北美市场（16%），中国是 OpenStack 更大的消费方，约 26% 的受访者使用 OpenStack。多数受访者在生产环境运行 10 个或更少的集群：14% 运行 1 个集群，40% 运行 2–5 个，26% 运行 6–10 个。只有 6% 运行 Kubernetes 的受访者在生产中有超过 50 个集群。

> 💡 **译注**：注意「49% 在生产用 + 49% 在评估」这组数字的陷阱——它看起来像「采用率 49%」，但问卷只覆盖了 187 名中文受访者，且是通过 CNCF 社区渠道触达的，天然偏向已经在关注云原生的人群。同一份文章前面说「Kubernetes 占容器管理平台 35%」，后面说「49% 在生产用」，两个数字口径不同：前者问的是「管理容器的平台选型」，分母包含不用任何编排器的人；后者问的是「Kubernetes 的使用阶段」，分母是「用 Kubernetes 的人」。读调研时先确认分母，比记住百分比更重要。

## **一枚戒指统御众戒……**

CNCF 是这场云原生运动的基石，调研显示 CNCF 项目在中国的采用正在快速上升。Kubernetes 仍是王冠上的宝石，但其他 CNCF 项目也在进入生产：20% 的受访者已在生产运行 OpenTracing，16% 用 Prometheus，13% 用 gRPC，10% 用 CoreDNS，7% 用 Fluentd。中国对 Istio 这类较新的项目仍在热身，仅 3% 的受访者在生产中使用。

谈到新的 CNCF 项目，就不能忽略 serverless 或 function as a service。CNCF Serverless 工作组最近发布了一份[白皮书](https://github.com/cncf/wg-serverless/blob/master/whitepapers/serverless-overview/cncf_serverless_whitepaper_v1.0.pdf)，用来定义 serverless 计算。调研发现，25% 以上的受访者已在使用 serverless 技术，约 23% 计划在未来 12–18 个月内使用。

在 serverless 技术上，中国明显偏向开源。Apache OpenWhisk 是中国主流的 serverless 平台，30% 以上受访者把它作为首选；AWS Lambda 以 24% 居第二，Azure 被 14% 提到，Google Cloud Functions 被 9% 提到。


## **前方的挑战**

尽管调研结果令人印象深刻，但我们讨论的仍是一些相当年轻的技术。受访者提到了许多新老挑战。复杂度仍是第一大担忧，44% 以上的受访者把它列为最大挑战，其次是可靠性（43%）、监控（38%）与「选择编排方案困难」（40%）。

相比之下，北美受访者的第一大担忧仍是安全，43% 把它列为最大挑战，其次是存储（41%）、网络（38%）、监控（38%）、复杂度（35%）与日志（32%）。

这清楚地说明中国市场更年轻，仍在经历西方同行已经克服的基础性挑战。为了帮助中国企业向前走，文档在任何技术的普及中都扮演着关键角色，因此看到[把 Kubernetes 文档翻译成中文](https://github.com/kubernetes/kubernetes-docs-cn)的大量工作令人振奋。

好消息是，「找到合适的厂商」在两个市场都不是最大的挑战之一。随着 Certified Kubernetes Conformance Program 的发布，CNCF 让用户更有信心挑选厂商，而不必担心被锁定。

## **准备好迎接云原生世界了吗？**

没有一本现成手册能带你走上云原生之旅。不过有一些可遵循的最佳实践。不到一年前，华为云计算首席架构师熊英博士在 KubeCon + CloudNativeCon Europe 上[谈到](https://www.youtube.com/watch?v=2mMnAp8nCoA)该公司向云原生架构的迁移。熊博士给出了一些建议——从合适的一组应用开始云原生之旅；有些应用很难用微服务架构重新设计，不要从那些开始。选容易的，随着成功你会获得信心，以及一套可在组织内复制的模式。他还建议用一个平台同时管理容器与非容器应用。

## 总结

- 读这篇的首要纪律是确认分母：本文所有比例来自 187 名中文受访者，且经 CNCF 社区渠道触达，用于观察「趋势与相对排序」可靠，用于推断中国整体市场占有率则不可靠。
- 中国与北美的云形态差异是根因：on-prem 60% + 私有云 24% vs 公有云 16%，直接决定了后面 Kubernetes 跑在哪、OpenStack 使用率为何反而更高（26% vs 16%）。
- 「复杂度 44%、选型编排方案困难 40%」排在安全之前，反映的是阶段差而非能力差——市场年轻，还在解决「怎么装、怎么选」，尚未全面进入「怎么合规、怎么防」。
- 容器规模数据（32% < 50 个、仅 6% > 5,000 个）说明 2017 年底中国多数团队还在小规模与开发阶段，这与「49% 已上生产」并不矛盾：上了生产，但生产规模还小。
- serverless 上 OpenWhisk 30%+ 反超 AWS Lambda 24%，是全文最能说明「中国偏好开源、避免单一云锁定」的一组数字，也和前面公有云里阿里云过半的集中度形成对照。
- 落地建议可直接借用熊英博士的两条：先挑容易改造的应用建立信心，再用一个平台统一管理容器与非容器应用——后者是避免两套运维体系并行的关键。
