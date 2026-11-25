# Kubernetes 的生成式 AI：认识 K8sGPT 开源项目

> 原文标题：Generative AI for Kubernetes: meet K8sGPT open source project
> 原文链接：https://www.cncf.io/blog/2024/06/07/generative-ai-for-kubernetes-meet-k8sgpt-open-source-project/
> 发布日期：2024-06-07
> 原文作者：Dotan Horovits

---

## 核心要点

- K8sGPT 用生成式 AI 把集群异常翻译成自然语言解释与修复建议，项目已满一年并进入 **CNCF Sandbox**。
- 它只采集相关字段并先做脱敏（如 Pod 名），不会把原始集群数据整体丢给 AI 提供商。
- 内置对接 **OpenAI、Azure、Cohere、Amazon Bedrock、Amazon SageMaker、Google Gemini、Vertex**，也支持本地模型。
- 形态从一次性 CLI 演进为 **Kubernetes Operator**：在集群内持续巡检并把问题写入资源。
- 上线一两周即获约 **1,000** GitHub star，目前约 **5,000** star、**500+** fork、**30–40** 名贡献者。
- 已采用者包括 **Kubermatic、SpectroCloud、Nethopper**；项目本身没有公司背书，也没有商业计划。

## 导读

Kubernetes 排障的日常是：看事件、翻日志、读配置，靠经验猜根因。K8sGPT 想做的事很直接——让一个 AI「顾问」把已经采集到的集群状态读一遍，用自然语言告诉你哪里不对、大概怎么修。这篇文章是 OpenObservability Talks 主持人 Dotan Horovits 与项目核心维护者 Thomas Schuetz 的对话，覆盖三件事：它到底怎么工作（采集 → 脱敏 → 交给 AI 提供商 → 生成解释）、为什么脱敏和本地模型支持是设计前提而不是附加功能、以及一个没有公司背书、纯社区驱动的 CNCF 项目是如何长起来的。读它最有价值的不是「AI 能排障」这个结论，而是它把 AI 放在「解释已有信号」而非「替代监控」的位置。

---

在 Kubernetes 环境里排障是件让人头疼的事。要是我们有一个神奇的人工智能顾问，能收集系统上发生的一切数据，告诉我哪里出了问题、甚至怎么解决，那该多好？

K8sGPT 是一个年轻的开源项目，用生成式 AI 把 Kubernetes 的超能力交给所有人。它最近满一岁，现在已经是[云原生计算基金会](https://logz.io/blog/fireside-chat-with-cncf-cto-opentelemetry-more/?utm_medium=referral&utm_source=cncf)（CNCF）的一部分。

这个开源项目是只停留在生成式 AI 的热度上，还是真的让我们更接近用大白话诊断和分诊问题？我请到了 [Thomas Schuetz](https://www.linkedin.com/in/ACoAACkX6_kBZph6m08Zz9rFg0IQ_TAzfDXaDoQ) ——K8sGPT 的核心维护者、同时也是 CNCF Ambassador——在最近一期 OpenObservability Talks 里聊了聊。Thomas 还是 Kapsch TrafficCom AG 的首席云架构师，并在奥地利应用科学大学教授云原生技术相关课程。

## 生成式 AI 为 Kubernetes 带来的承诺

[Kubernetes 管理员面对的挑战](https://logz.io/blog/completing-kubernetes-monitoring-puzzle/?utm_medium=referral&utm_source=cncf)是多方面的，而且往往反复出现。像缺少 service account、或 service 没有 endpoint 这类简单的配置错误，就可能导致部署失败，成为 DevOps 和 SRE 的噩梦。

传统上，SRE 要手动在日志、事件和配置文件里翻找，试图辨明问题的根因。这个过程耗时且容易出错，往往导致解决延迟和业务中断。正是这些痛点促使 Alex Jones 创建了 K8sGPT，后来 Thomas 作为第二位维护者加入。

{{< figure src="/images/posts/cncf/843-generative-ai-for-kubernetes-meet-k8sgpt-open-source-project/01-architecture.svg"
    caption="K8sGPT 的诊断链路：analyzers 只挑相关字段，脱敏后再把 prompt 发给外部或本地 AI 后端，最后输出自然语言解释与修复建议。" >}}

## K8sGPT 如何工作

[K8sGPT](https://k8sgpt.ai/) 的运作方式很像一位经验丰富的 SRE：持续监控 Kubernetes 集群的异常与问题，分析相关数据，识别潜在问题，并借助外部 AI 引擎给出洞察与建议。

旅程从数据采集开始，K8sGPT 有选择地从 Kubernetes 集群中收集相关信息。与误解相反，K8sGPT 不会不加区分地把原始集群数据灌给 AI 提供商；它采取的是有针对性的方式，过滤掉无关信息，并对采集到的数据做匿名化处理，以保护隐私与安全。

一旦收集到相关数据，K8sGPT 就会用 AI 算法分析和解读这些信息，方式和 SRE 判断问题差不多。例如，它会识别 Pod 未运行之类的问题，并检查事件流以寻找潜在原因，比如某个 replica set 对应的 service account 缺失。在此基础上，就可以提示生成式 AI 模型来解释这个问题。

有时候这些洞察甚至会令 Alex 和 Thomas 这样经验丰富的 SRE 感到意外：「有一次我们为某些资源写了一个 analyzer，Alex 跑完说这不可能对，但最后证明它是对的。」

继续阅读

- 本地 AI 遇上 [K8sGPT](https://www.cncf.io/online-programs/cncf-on-demand-webinar-localai-meets-k8sgpt/)（网络研讨会）
- 用 AI 做 [Kubernetes 排障](https://www.cncf.io/blog/2024/07/11/now-what-kubernetes-troubleshooting-with-ai/)？
- 面向 Kubernetes 的 AI 是[好是坏](https://www.cncf.io/blog/2023/09/05/ai-for-kubernetes-good-or-evil/)？
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

## 自带你的生成式 AI 提供商

K8sGPT 会连接多种 AI 提供商来完成分析。目前它开箱即用集成了 OpenAI、Azure、Cohere、Amazon Bedrock、Amazon SageMaker、Google Gemini 和 Vertex。

需要强调的是，K8sGPT 在派发 prompt 之前，会先对 Pod 名这类信息做匿名化。K8sGPT 也支持连接本地模型，这对无法把信息发送给外部提供商的组织非常有用。

K8sGPT 功能的关键在于它能生成描述性的问题摘要和务实的解决方案。Thomas 强调，项目的重点已经超越了最基础的问题场景，正在扩展到包括外部集成在内的各类问题。

K8sGPT 最初是一个 CLI，被触发时以一次性方式给出这些诊断。后来项目演进为一个自动化的 SRE 助手，增加了一个运行在集群内的 Kubernetes Operator，持续寻找问题并把它们写入资源。持续监督不仅省去了管理员在出问题时手动调用 CLI 的麻烦，还能在管理员或最终用户注意到之前，主动发现事情开始偏离正常状态。

## 热度与采用率持续上升

K8sGPT 的采用情况印证了它在 Kubernetes 生态中日益增长的重要性。Thomas 分享说，项目上线一两周后，[GitHub 仓库](https://github.com/k8sgpt-ai/k8sgpt)就已经有约 **1,000** 颗 star，发布后第一天就出现了第一个 fork。到目前为止，项目已有约 **5,000** 颗 GitHub star 和 **500 多个** fork。

比起 star 排名，更实在的是 Kubermatic、SpectroCloud 和 Nethopper 等公司已经热情地采用了 K8sGPT 的能力，把它集成进自家基础设施以简化排障流程。Thomas 呼吁其他采用者主动联系并分享用例，这样维护者能根据实际使用情况更好地把握项目方向，并支持它在 CNCF 内走向成熟。

维护者团队也成长得不错。Thomas 分享说项目目前有 **30 到 40** 名贡献者。他还强调，与许多热门项目不同，这个项目背后没有公司，也没有商业计划。

## K8sGPT 加入 CNCF Sandbox

K8sGPT 刚满一岁，这段旅程本身就是创新与成长的记录，而它最近的收尾动作是被 CNCF sandbox 接纳。这个里程碑不仅验证了项目的技术实力，也打开了更多协作与采用的大门。

Thomas 分享了一份颇有意思的路线图。重点放在集成云厂商基础设施（如 Amazon、Google 等），以便在基础设施层面发现更多问题。他还列出了扫描 CRD，以及与 AI 领域更多工具集成。

目前项目已集成 Slack 用于下发通知，Thomas 提到正在研究接入更多目标，比如 MS Teams 和 Mattermost。

想了解更多？可以听我的 OpenObservability Talks 播客这期：[KubeCon Paris 亮点与 K8sgpt 的 AI 聚光](https://podcasters.spotify.com/pod/show/openobservability/episodes/KubeCon-Paris-Highlights-and-AI-Spotlight-on-K8sGPT---OpenObservability-Talks-S4E11-e2ickaj)。

> 💡 **译注**：为什么 K8sGPT 要先脱敏、还要支持本地模型？因为它把「数据出集群」变成了一个必须显式处理的合规问题：prompt 里一旦带上 Pod 名、镜像仓库地址、命名空间或标签，就等于把内部拓扑和业务命名发给了第三方 LLM 提供商。做法是先做匿名化（替换标识符），再让用户自己选后端——SaaS 提供商、云厂商托管模型，或者完全本地的模型。这也是它和「把 kubectl describe 直接贴进 ChatGPT」的根本差别：后者没有可审计的边界，前者把边界做进了工具本身。同样重要的是定位——它不采集新指标，只是解释已有信号，所以它替代不了 Prometheus 和事件系统，只是在它们之上加了一层翻译。

---

## 总结

- **定位清晰**：K8sGPT 是「解释层」而不是「采集层」，输入是已有的 Pod 状态、事件与资源描述，输出是自然语言诊断与建议。
- **隐私是设计前提**：先过滤无关字段、再匿名化标识符，最后才组 prompt；支持本地模型是为了让不能出网的组织也能用。
- **形态演进决定价值**：CLI 适合一次性排查，Operator 才能持续巡检、在用户察觉之前发现偏离——后者才是它被称为「自动化 SRE 助手」的原因。
- **社区驱动的样本**：一年内约 5,000 star、500 多 fork、30–40 名贡献者，无公司、无商业计划，靠 CNCF Sandbox 获得中立性与协作入口。
- **边界要自己判断**：AI 给出的解释可能对、也可能「看起来对」，而对 K8sGPT 的信任应当建立在「它能指出具体是哪个资源、哪条事件」上，而不是它说得像不像人。
