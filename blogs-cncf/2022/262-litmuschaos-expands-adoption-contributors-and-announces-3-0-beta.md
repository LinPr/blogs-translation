# LitmusChaos 采用度与贡献者双增长，并宣布 3.0 Beta

> 原文标题：LitmusChaos expands adoption, contributors, and announces 3.0 Beta
> 原文链接：https://www.cncf.io/blog/2022/10/26/litmuschaos-expands-adoption-contributors-and-announces-3-0-beta/
> 发布日期：2022-10-26

---

## 核心要点

- Litmus 3.0 进入 Beta，全新重写的 UI 控制台是最大变化，按 2.0 的惯例将保持约 6 个月 Beta 期以收集社区反馈。
- 自瓦伦西亚 KubeCon 以来的功能增量包括 HTTP Chaos 实验套件、Chaos Operator 的高可用（HA）、`litmusctl` 的 Workflow CRUD，以及对 Kubernetes 1.21+ 与 OpenShift 4.x 的适配。
- 网络链路故障（延迟、丢包、HTTP、DNS）现可在启用了 service mesh 的环境中生效，并改善了对 containerd、CRI-O 运行时与气隙（air-gapped）环境的支持。
- 新增 iFood、FIS、Adidas、Cyren、ABInbev、CI&T、HCL 七家采用者；大型企业用户每周在 QA 环境跑数千个混沌实验。
- 项目新吸纳 6 位 maintainer，分别负责控制面、执行面、实验库、测试自动化、部署发布、文档六个方向。
- 3.0 Beta 后续将带来实验资源占用优化（每节点仅一个瞬时故障 Pod）、Terraform 模板化的混沌就绪集群，以及与 OpenTelemetry、OPA Gatekeeper 的集成。

## 导读

这是一篇项目进展公告，节奏很快：先讲云原生规模下混沌工程的必要性，再列功能增量、新采用者、新贡献者，最后落到 3.0 Beta。最值得关注的信息是「QA 团队开始大规模使用 Litmus」这一转变——它把混沌工程从 SRE 的线上演练变成了发布前的常规验证。如果你在评估混沌工程工具，这份清单能让你快速判断 Litmus 当前的能力边界。

---

云原生的采用持续增长，与之相伴的是规模带来的新挑战，这并不令人意外。由云原生技术驱动的现代 DevOps 生态，正帮助软件变更以史无前例的速度交付。但交付速度不能成为降低已部署服务可靠性的借口。在 CD 流水线中使用精心编排的混沌实验，以确保部署前后可靠性都经过验证，已越来越普遍。除了 SRE 做混沌测试这一众所周知的用例之外，LitmusChaos 项目还观察到 QA 团队的使用量在增长。这个项目的架构围绕简单、高度声明式、API 驱动来设计。过去几个季度里，这一设计在新的 QA 用例中同样得到了验证，我们看到一些大型企业用户每周在 QA 环境中运行数千个混沌实验。

下面是自瓦伦西亚 KubeCon 以来构建出的重要能力与项目进展清单！

## 功能更新

- 引入 HTTP Chaos 实验套件
- 支持在新版本 Kubernetes（1.21+）与 OpenShift（>4.x）上运行网络与压力实验
- 支持在启用了 service mesh 的环境中运行网络混沌实验（延迟、丢包、HTTP、DNS）
- 故障输入支持（区间内）随机化
- Chaos Operator 支持冗余（HA）
- 支持用 CLI（`litmusctl`）对 Chaos Workflow 做 CRUD
- 改善了对气隙（air-gapped）环境的支持
- 改善了对 containerd 与 CRI-O 运行时（DNS、HTTP）的支持
- 借助 Litmus SDK，实验的引导（bootstrapping）更强大

> 💡 **译注**：为什么「支持 service mesh 环境」值得单列？Chaos Mesh、Litmus 这类工具的网络故障本质是在 Pod 的 network namespace 里注入 tc/netem 规则，而当流量被 sidecar（Envoy）接管后，注入点在宿主侧还是 sidecar 侧、故障是否会被重试策略吃掉，结论完全不同。所以这不是一句「兼容」能带过的能力，它决定了实验在 Istio 集群里究竟有没有真的生效。

## 新采用者

许多人加入了 Litmus 项目，但要特别感谢以下公司中主动声明使用 Litmus 的团队。

iFood

FIS

Adidas

Cyren

ABInbev

CI&T

HCL

关于完整采用者名单及其故事的更多细节，见我们的[采用者列表](https://github.com/litmuschaos/litmus/blob/master/ADOPTERS.md)。

## 新贡献者与 maintainer

围绕云原生混沌工程的认知提升，以及业界对「整体性实践方法」的需求，促使各组织为其投入时间与人力。这自然让 Litmus 项目受益：随着采用度提升，贡献者的兴趣也出现了令人欣喜的增长。过去几个季度里一些重要的社区贡献包括：

- 通过专用 Helm chart 简化 Kubernetes 集群上 Chaos Agent 的部署
- 新增应用特定混沌实验类别（从 Spring Boot 开始）
- 新增以 Kubernetes 节点为中心的故障（面向存储卷、节点网络）
- 让假设验证更强大（扩展 command probe 的适用范围）
- 重构 Chaos Server API，使其更易用
- 改进自动化 e2e 测试套件
- 创建基于 Google CodeLabs 的 Litmus 使用教程
- 改进安全态势（优化执行权限、简化文档）

这些贡献来自众多组织的开发者，包括 Orange、RedHat、Microsoft、Oracle、Klanik、T-Mobile、VoerEir AB、FIS、Lowes、Wipro、JFrog、HCL。

社区活跃度的提升要求更好的治理与维护投入，Litmus 项目现已新纳入 6 位 maintainer，分别照看以下具体方向：

- Chaos Control Plane
- Chaos Execution Plane
- Chaos Experiments
- Test automation & e2e
- Deployment & Releases
- Documentation

## 宣布 Litmus 3.0 Beta

LitmusChaos 的 maintainer 已公布下一个大版本 Litmus 3.0 的开发计划。项目团队现在[鼓励](https://github.com/litmuschaos/litmus/discussions/3801)大家针对这个 Beta 版本做评审、贡献与反馈。Litmus 3.0 将带来一个全新重写的 UI 控制台，以及更直观地创建新实验的改进 UX。与此前的大版本 Litmus 2.0 一样，这个版本将保持约 6 个月的 Beta 状态，以收集社区反馈，之后才会成为使用上的首选版本。发布细节见[这里](https://github.com/litmuschaos/litmus/releases/tag/3.0-beta0)。

3.0 Beta 计划中其他值得注意的即将推出的特性包括：

- 提升 Litmus 实验的可扩展性（更少资源占用，每个节点只用一个瞬时故障 Pod）
- Chaos Provisioned Clusters —— Terraform 模板
- 与 OpenTelemetry、OPA Gatekeeper 及其他 CNCF 项目集成

要快速上手 Litmus，可注册 [litmuschaos.cloud](https://litmuschaos.cloud) 上的托管版 Litmus，或参考[入门](https://docs.litmuschaos.io/docs/getting-started/installation#install-litmus-using-helm)指南。

此致，

LitmusChaos 团队。

---

## 总结

- **使用者的迁移**：从 SRE 的线上演练扩展到 QA 环境的发布前验证，这个转变是本篇最有价值的信号；它意味着混沌实验被当成了「可重复执行的测试资产」，而不是一次性的事故演练。
- **3.0 的核心是 UX 而非能力**：全新 UI 控制台 + 更直观的实验创建流程，说明项目的瓶颈已经从「能不能注入故障」变成了「人能不能学会用它」。
- **资源模型在向下降本**：每节点一个瞬时故障 Pod 是 3.0 的关键优化，直接决定了在几百节点的集群里跑大规模实验是否可行。
- **治理跟上增长**：6 位 maintainer 按控制面/执行面/实验/测试/发布/文档切分职责，这是项目从「少数人驱动」走向「可长期维护」的典型动作。
- **生态位明确**：与 OpenTelemetry、OPA Gatekeeper 的集成计划，指向的是「混沌实验结果要能被可观测性数据验证、被策略门禁拦截」这一闭环。
- 容易踩的坑：Beta 期约 6 个月，2.0 的既有 Workflow 定义与 3.0 新 UI 之间可能并存两套操作路径，团队接入前先确认文档与版本对应关系。
