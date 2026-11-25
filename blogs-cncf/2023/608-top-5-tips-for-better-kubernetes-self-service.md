# 改进 Kubernetes 自助服务的 5 条建议

> 原文标题：Top 5 tips for better Kubernetes self service
> 原文链接：https://www.cncf.io/blog/2023/11/21/top-5-tips-for-better-kubernetes-self-service/
> 发布日期：2023-11-21
> 原文作者：Robert Brennan（Fairwinds 开源软件总监）

---

## 核心要点

- **平台不等于 Kubernetes**：裸集群之外还需要四块东西——集群 add-on（证书、入口、策略、资源用量监控）、应用部署通道、面向开发者的反馈回路、以及治理机制，缺哪块就得靠人手工补。
- **第一步是审计现状**：用审计工具查清各类组件的版本、应用数量、有多少团队走 CI/CD、多少人还在手工 `kubectl`，再据此决定先上什么策略。
- **把发现左移进 CI/CD**：扫描 Helm chart、Docker 镜像、Terraform，先在 PR 里以评论形式警告（例如「这个新 workload 没有配 liveness probe」「这个镜像有 10 个漏洞，2 个是 critical」），再逐步升级为阻止合并。
- **CI/CD 拦不住就白拦**：开发者可以 force merge PR，也可以绕过流水线直接用 `kubectl`/Helm 改集群，所以策略必须在 admission controller 这一层做硬拦截，例如「没有 memory/CPU requests 的资源一律拒绝」。
- **护栏让开发变快而不是变慢**：开发者知道不会误炸生产环境，才敢频繁发版，自助服务的前提是这种确定性。
- **反馈是双向的**：既要向开发者推送监控结论（例如某个应用每月花掉 900 美元，而它本应只花 100 美元），也要主动问开发者卡在哪里、触发一次部署要多久。

## 导读

中大型公司几乎都需要一个平台，让应用团队以标准化方式把代码送进生产；但平台做出来之后，开发者能不能自己用起来，是另一个问题。这篇来自 Fairwinds 的实践总结把「自助服务」拆成五步：先审计摸清现状，再把审计发现左移进 CI/CD，然后用 admission controller 立起护栏，接着把监控结论推回给开发者，最后反过来向开发者收集反馈。它反复强调的一点是：这五步本质上都在解决同一件事——把正确的信息在正确的时间送到正确的人手上。而且这不是一次性项目，需求、团队、合规标准都在变，平台必须持续迭代。

---

当公司到了中大型规模，你就需要一个平台，帮助应用团队以标准化的方式把代码送进生产环境。这样才能让应用更易维护、可扩展、安全且成本可控。平台可以提供标准化的开发环境、自动化的部署与扩缩容、集中的监控与日志，以及成本优化。换句话说，平台能提升应用开发与部署流程的质量和效率。

Kubernetes 为操作云基础设施提供了一套通用语言。它用一个统一接口来置备运行 workload 的机器、置备磁盘、配置 ingress、为应用签发证书、扩缩容应用与服务，以及做很多别的事。这意味着 Kubernetes 完全可以成为你基础设施的骨干。但 Kubernetes 有点像 AWS：你不会想把集群的密钥直接甩给开发者，说一句「随便玩」。你确实需要[在 K8s 之上再加一层抽象](https://www.fairwinds.com/blog/7-building-blocks-for-a-successful-internal-developer-platform-for-kubernetes)，确保开发团队以安全、高效、可靠的方式做事。

## TL;DR

- 要真正运营一个平台，你需要 Kubernetes 本身，还需要集群 add-on 来签发 SSL 证书、把流量接进集群、落地策略、监控资源用量；需要一条在 K8s 集群里部署和运行应用的通道；需要一种一致且集成的、向开发团队传递反馈的方式；以及一套 Kubernetes 治理方法，让实践对齐最佳实践、把问题压到最少
- Kubernetes 提供很多机会，但你还得让开发者上手，让他们在遵循最佳实践的前提下轻松部署和运行应用与服务——换句话说，就是改进 Kubernetes 自助服务
  1. 改进 K8s 自助服务的第一步是了解地形——多问问题，搞清楚哪些做法有效、哪些无效
  2. 等你开始拿到答案，几乎必然会发现一堆待处理的问题——那就扫描你的环境，把发现左移到 SDLC（软件开发生命周期）中，用开发者已经在用的工具（如 Slack 和 Jira）把信息送回去，然后决定哪些问题要阻止、哪些只警告
  3. 用 admission controller 建立护栏，自动强制执行 Kubernetes 最佳实践，这会让开发者更有信心快速交付代码，因为他们不必担心搞坏东西
  4. 护栏能让事情保持有序、让开发者专注交付代码，但你仍然需要监控环境以评估改进空间，尤其是安全、可用性和成本效率方面——监控并向开发者反馈，是改进自助服务的另一条好路子
  5. 你还需要向开发团队收集反馈，理解他们的痛点并解决它——多问问题、认真听答案，想办法让流程对所有人都更顺

按原文的拆法，平台要补齐的是下面四块能力，它们各自解决一类问题，缺一块就要靠人肉流程去补：

{{< figure src="/images/posts/cncf/608-top-5-tips-for-better-kubernetes-self-service/01-platform-parts.svg"
    caption="平台需要补齐的四块能力：集群 add-on 提供外围基础设施，部署通道负责把应用送进集群，反馈回路与治理机制分别解决「开发者怎么求助」和「不该做什么」。" >}}

### 集群 add-on

当你在云环境里新建一个集群（例如 AWS 上的 EKS 集群，或 GCP 上的 GKE 集群），你拿到的只是一个什么都没装的裸 Kubernetes 集群。它功能很多，但还不具备生产应用所需的一切。你需要为下面这些事找解决方案：

- 部署应用
- 签发 SSL 证书
- 把流量接进集群
- 落地策略
- 监控每个人用了多少资源

为此你需要[安装 add-on](https://www.fairwinds.com/kube-clinic-installing-addons-reg)，由它们承担核心 Kubernetes 不负责的外围任务。

### 部署

你还需要一条通道，让开发团队把应用送进集群并跑起来。早期你可能让工程师直接跑 `kubectl` 把资源推进集群，但你真正想要的是[一套 CI/CD 流程](https://www.fairwinds.com/blog/building-a-kubernetes-platform-guide-to-ci-cd-deployment)：开发者每次推代码或给某个 commit 打 tag，就触发完整的部署流程。底层你可能用 Helm 把资源送进集群；具体选什么方案，由平台团队根据组织情况决定。

### 反馈

有了集群 add-on 和部署通道，就有东西在跑了……但开发者迟早会遇到问题：部署失败、应用扩缩容表现不佳，或者应用崩溃。你需要给他们提供路径去：

1. 弄清怎么排查当前发生了什么
2. 弄清怎么给应用加一个环境变量
3. 在有疑问时提出问题

无论是开发者开一个 pull request、在 [Slack](https://www.fairwinds.com/blog/fairwinds-insights-basics-tutorial-how-to-integrate-slack-and-fairwinds-insights) 里提一句，还是开一张 [Jira ticket](https://www.fairwinds.com/blog/kubernetes-basics-tutorial-how-to-integrate-jira-and-fairwinds-insights)，想清楚平台团队与开发团队之间这些交互怎么处理，非常重要。

### 治理

[治理](https://www.fairwinds.com/blog/what-is-kubernetes-governance)和反馈有什么区别？听起来很像，但确实不同。治理关注的是确保开发团队不做他们不该做的事，以及如何防止问题重复发生。反馈关注的是开发团队如何把平台团队的问题暴露出来。

做治理最好的方式是给开发团队定策略，例如：

- [不允许任何 workload 以 root 运行](https://www.fairwinds.com/blog/kubernetes-basics-tutorial-ensure-containers-do-not-run-as-root)
- 不允许 workload 为单个 pod 申请超过 5 个 CPU

每当你看到开发团队在生产环境里搞出问题，都可以[落地一条策略](https://www.fairwinds.com/blog/kubernetes-policy-control-kyverno-integration)，用警告模式或强制模式，确保同样的问题以后不再出现。

## Kubernetes 中更好的自助服务

### 1. 评估现状

如果你想让团队走向自助模式，第一件要搞清楚的事就是：现在到底是怎么运转的。下面这几个问题值得拿到答案：

- 开发者现在是怎么部署的？
- 生产环境里的东西有多乱？
- 它们的一致性如何？

这些答案会帮你判断该上哪些策略。举个例子：所有人都应该配好自动扩缩容——那么现在有多少人配了，如果你落地一条强制策略，会影响多少人？要弄清这些，就得部署审计工具，了解你运行的每个组件是什么版本、有多少个应用、多少人走 CI/CD、多少人手工部署。和开发团队聊，对环境做自动化审计，翻日志。这些能让你对「什么在正常工作、什么不正常」形成感觉。

### 2. 把发现左移

做现状评估时，你会发现问题，比如大家[用了远超所需的资源](https://www.fairwinds.com/blog/how-to-correctly-set-resource-requests-and-limits)，或者申请的额度远超实际需要；没有配自动扩缩容；[Docker 镜像里有安全漏洞](https://www.fairwinds.com/blog/introducing-base-image-finder-an-open-source-tool-for-identifying-base-images)；没有遵循最佳实践；没有配[健康探针](https://www.fairwinds.com/blog/a-guide-to-understanding-kubernetes-liveness-probes-best-practices)，等等。你可以跑去 Slack 上给每个开发者发消息，告诉他们别这么干。但这种方式既不友好，也无法规模化。最好的办法是把发现左移（把开发者想成在部署流程的左侧，SRE 则在最右侧）。

最好的做法是开始把审计工具集成进 CI/CD 流水线，扫描最佳实践问题和策略违规。你应该扫描：

- Helm chart
- Docker 镜像
- Terraform

最开始先用警告的方式告知开发者。例如在每张 GitHub PR 上加评论说：「你在这里新增了一个 workload，但它没有配任何 [liveness probe](https://www.fairwinds.com/blog/a-guide-to-understanding-kubernetes-liveness-probes-best-practices)。」或者发一条消息说：「你在这里新建了一个 Docker 镜像，里面有 10 个漏洞，其中 2 个是 critical。」这能帮开发者理解自己做错了什么。最终你还会想阻止问题进入。如果某人开的 pull request 引入了新问题或新漏洞，除非他拿到审批或修好问题，否则不应允许合并。

「到底扫多少、暴露多少反馈、阻止哪些问题」是一个需要摸索的过程。用第一步审计环境得到的发现，来决定先扫什么、先阻止什么、以及最该在流水线多早的位置开始强制执行。

### 3. 建立护栏

CI/CD 很容易被绕过。开发团队可以 force merge PR，也可以不经过 CI/CD 流程、直接用 `kubectl` 和 Helm 改集群。所以重要的是在更底层开始强制执行策略，确保开发团队没法在 CI/CD 这一层绕过最佳实践。Kubernetes admission controller 就是一堵相当硬的墙，阻止那些会引发问题的东西进入你的集群。

你可以在 Kubernetes 集群里配置 admission controller：如果看到某个资源没有 memory requests 或 CPU requests，就拒绝它，不让它进集群。这样你就有相当强的保证——生产环境里永远不会出现这个问题，哪怕开发者 force merge 了，或者 CI/CD 没抓到。[护栏](https://www.fairwinds.com/enforce-kubernetes-policy)是确保「什么能进集群、什么不能」的绝佳机制。

> 💡 **译注**：为什么必须补上 admission controller 这一层，而不是把检查都放在 CI/CD？因为 CI/CD 只是流程上的约定，不是技术上不可绕过的边界：一个能 `kubectl apply` 的人，可以完全不走流水线；一个能 force merge 的人，可以让红色流水线变绿。admission controller 是 API Server 在**写入前**调用的准入钩子，它看到的是最终要落盘的对象，因此是唯一能对「资源长什么样」做终局裁决的位置。实践上的分工是：CI/CD 负责尽早、低成本地告知（反馈体验好），准入层负责兜底（保证强度）；只用前者会漏，只用后者开发者会在最后一刻才被拒绝。

有时平台工程团队担心护栏会给开发团队设置路障、拖慢他们。实际上这些护栏反而帮开发者跑得更快，因为他们知道自己不会无意中造成灾难性破坏。这让开发者更有信心快速交付，也改善了自助服务。

### 4. 交付反馈

护栏到位之后，你就有了一个不错的基线环境。但你仍然需要对环境做一些审计，让 SRE 能查看并判断各个应用的健康状况，评估它们的扩缩容表现，以及是否有应用在内存、CPU 或水平扩容能力上已经见顶。

你需要能把这样的反馈暴露出来：某个应用每月浪费了 900 美元，而它实际上只该花 100 美元。你需要做一些[监控](https://www.fairwinds.com/blog/building-a-kubernetes-platform-what-you-need-to-monitor-and-why)，并把反馈发给开发者。允许团队对比自己 workload 的安全性、可靠性和成本效率也会很有帮助，这样他们知道该把平台团队的精力投向哪里。

### 5. 收集反馈

你还需要主动收集反馈。问问开发者什么好用、什么不好用。和他们聊，才能理解他们日常遇到什么问题。衡量平台成功与否的最大指标之一，就是开发者能跑多快。要确保开发者能自助，很重要的一点是问他们：你觉得自己手上的工具够不够用？还有几个问题值得问：

- 你多久会卡住一次？
- 触发一次新的部署要花多久？
- 做点小改动要花多久，比如改自动扩缩容配置或加一个环境变量？
- 你对应用在安全、效率等方面的表现有多了解？

无论正式还是非正式，与开发团队保持沟通渠道畅通都极其重要。确保他们在出问题时有个地方能反馈，确保他们能干得动活，确保他们不是把 50% 的时间耗在和基础设施搏斗上。收集反馈是拿到这些信息的唯一途径。

## 让 Kubernetes 自助服务更好用

这五条建议会帮助你的开发团队在 Kubernetes 环境里更好地自助，而其中很大一部分都关乎沟通。无论是评估现状、把发现左移到 SDLC 更早阶段、建立护栏，还是交付反馈或收集反馈，本质上都是[把正确的信息在正确的时间送到正确的人手上](https://www.fairwinds.com/blog/kubernetes-governance-the-top-5-best-practices-of-k8s-deployment)。

另外请记住，这是一个持续的过程。你不可能在第四季度搭好自助平台就一劳永逸。你必须不断迭代，因为需求一直在变：团队会随着招聘和离职而变化；你也会有新的业务要求，比如要遵守新的合规标准。这是一个持续改进和迭代的过程。保持团队之间沟通渠道畅通，才能让自助服务这条路走通。

## 总结

- **平台的四个零件**：集群 add-on、部署通道、反馈回路、治理机制。缺哪个，就要靠人肉流程去补，而人肉流程是不可扩展的。
- **先测量再立法**：不审计就上策略，你会不知道影响了谁、影响多大；审计结果同时决定了扫描什么、阻止什么、多早开始拦。
- **两层防御缺一不可**：CI/CD 扫描负责「早」和「好沟通」，admission controller 负责「硬」。只做前者，一个 `kubectl apply` 就能绕过全部最佳实践。
- **护栏的真实收益是速度**：开发者确信自己不会炸掉生产，发版频率才会上去。把护栏当成「安全换速度」的交易是误解。
- **成本问题要具体到钱**：「这个应用每月浪费 800 美元」比「注意资源利用率」有效得多。
- **唯一的失败模式是停止迭代**：团队在变、合规要求在变，平台如果按季度交付后就冻结，很快会变成新的瓶颈。

一句话概括：自助服务的本质不是给开发者更多权限，而是把正确的信息在正确的时刻送到正确的人手上。
