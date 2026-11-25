# LFX 2022 春季导师计划开放——请在 2 月 13 日前申请 CNCF 项目

> 原文标题：LFX Spring 2022 Mentorships are open – Apply for CNCF projects by February 13th!
> 原文链接：https://www.cncf.io/blog/2022/02/09/lfx-spring-2022-internships-are-open-apply-for-cncf-projects-by-february-13th/
> 发布日期：2022-02-09

---

## 核心要点

- CNCF 连续第四年参与 LFX，本期提供创纪录的 42 个项目想法，覆盖 18 个 Graduated、Incubating 与 Sandbox 项目。
- 实习是全职、为期三个月，3 月 1 日开始；申请截止 2 月 13 日，未入选者会在 2 月 25 日前收到结果通知。
- 申请入口是 LFX 平台，项目清单同时维护在 CNCF mentoring 仓库的 `lfx-mentorship/2022/01-Spring` 目录下。
- 名额密度最高的是 Kyverno（5 个）与 WasmEdge（4 个），其次是 KubeEdge、Karmada、Kuma、Tremor、Meshery 各 3 个。
- 技能门槛从 Go + Kubernetes 这类主流组合，一直铺到 C++（WasmEdge、Pixie）、Rust（Tremor）、PHP（OpenTelemetry PHP）、SQL 解析器（Vitess，需 yacc 与编译器基础）。

## 导读

这是一篇招募公告：CNCF 的 LFX 春季导师计划开放申请，本期有 42 个项目想法，2 月 13 日截止。文章主体是一份按项目分类的清单，每条包含项目描述、推荐技能、导师 GitHub handle、上游 issue 链接和 LFX 申请页链接。如果你打算申请，读完能直接定位到自己技能匹配的那几条，并知道该先去读哪个上游 issue 判断工作量。

---

这是 CNCF 连续第四年参与 [LFX](https://mentorship.lfx.linuxfoundation.org/)，为学员提供创纪录的 **42** 个项目想法。LFX 是一个让组织为有兴趣参与开源项目的开发者提供带薪实习与导师指导的平台——提供全职、为期三个月的实习，从 3 月 1 日开始。

18 个 Graduated、Incubating 与 Sandbox 项目将参与其中。如果你对下列某个项目（同样在 GitHub 上）有兴趣，可以在 [2 月 13 日](https://github.com/cncf/mentoring/blob/main/lfx-mentorship/2022/01-Spring/README.md)前直接在 [LFX 平台](https://mentorship.lfx.linuxfoundation.org/#projects)上申请。

学员会在 2 月 25 日前收到申请结果通知。

如有疑问，欢迎在 [CNCF Mentoring GitHub 仓库](https://github.com/cncf/mentoring/discussions)下的 Discussions 里提问。

> 💡 **译注**：LFX 与常见的「开源之夏」式项目有一个关键差别——它是带薪的全职实习，三个月里学员是把这当成一份工作来做的，而不是业余时间贡献补丁。这决定了申请材料的写法：与其罗列「我读过你们的文档」，不如在对应的上游 issue 下先交一个能跑的小 PR 或复现步骤，让导师看到你能在三个月里持续推进。

---

[访问 LFX 平台](https://mentorship.lfx.linuxfoundation.org/#projects)，申请下列某个 [CNCF 项目](https://github.com/cncf/mentoring/blob/main/lfx-mentorship/2022/01-Spring/README.md)！

## LitmusChaos

### 为 LitmusCTL 开发新功能并补充集成测试

- 描述：LitmusChaos 是一个开源混沌工程平台，让团队能通过受控方式注入混沌测试，来发现基础设施中的弱点与潜在故障。本项目为 litmusctl 开发新的命令/功能，并为其补上集成测试。
- 推荐技能：Golang、Kubernetes、CLI
- 导师：Raj Babu Das (@rajdas98)、Sarthak Jain (@SarthakJain26)、Saranya Jena (@Saranya-jena)
- 上游 issue（URL）：<https://github.com/litmuschaos/litmus/issues/3440>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/b86dbdc2-6bef-41f1-9fc4-c0a354ef3702>

## KubeArmor

### 扩展 kubearmor-cli-tool 的过滤选项

- 描述：[KubeArmor](https://github.com/kubearmor/KubeArmor/) 是一套云原生运行时安全执行系统，它借助 Linux 内核 LSM（Linux Security Modules）与 eBPF，在系统层面限制容器与节点的行为（例如进程执行、文件访问、网络操作）。KubeArmor 的 cli-tool（又名 karmor）连接 kubearmor-relay 服务，提供命令行的遥测/可观测能力。karmor 的 CLI 选项可以扩展，以支持给定 issue 中描述的各种其他参数。
- 推荐技能：golang、k8s
- 导师：Barun Acharya (@daemon1024)、Rahul Jadhav (@nyrahul)
- 上游 issue（URL）：<https://github.com/kubearmor/kubearmor-client/issues/40>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/aebb67b1-c918-4eee-8c25-df0cf7e38bee>

### 用 mutating webhook 来施加 pod/container 的 kubearmor annotation

- 描述：[KubeArmor](https://github.com/kubearmor/KubeArmor/) 是一套云原生运行时安全执行系统，它借助 Linux 内核 LSM（Linux Security Modules）与 eBPF，在系统层面限制容器与节点的行为。KubeArmor 通过施加 container/pod annotation 来达成部分目标。目前这些 annotation 是用 k8s 的滚动更新特性施加的，会导致 pod 被终止并重建。mutating webhook 可以用更干净的方式实现同样功能，而不必终止 pod。
- 推荐技能：golang、k8s
- 导师：Jaehyun Nam (@nam-jaehyun)、Rahul Jadhav (@nyrahul)、Barun Acharya (@daemon1024)
- 上游 issue（URL）：<https://github.com/kubearmor/KubeArmor/issues/360>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/81f0d863-30ca-43b5-a368-fd422ec681a6>

## Chaos Mesh

### 为混沌实验示例做交互式 Katacoda Playground

- 描述：[Chaos Mesh](https://chaos-mesh.org/) 是一个强大的 Kubernetes 混沌工程平台。现在有一个 Katacoda playground 作为交互式教程，我们希望构建更多 Katacoda 场景，作为每一类混沌实验的最小示例。基本工作是为 <https://github.com/chaos-mesh/chaos-mesh/tree/master/examples> 中提到的场景创建新的 katacoda 场景，并在需要时构建小型应用（带完善的可观测性）作为混沌实验的目标。本项目不要求你深入 Chaos Mesh 的硬核部分，相反，它更像一次学习和探索 Chaos Mesh 的旅程。
- 推荐技能：golang、Kubernetes、Shell 脚本
- 导师：Zhiqiang Zhou (@STRRL)
- 上游 issue：<https://github.com/chaos-mesh/chaos-mesh/issues/2842>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/09847d84-5d14-4c05-8644-57cdde5b6466>

## KubeVela

### 增强多集群可观测性

- 描述：[KubeVela](https://github.com/oam-dev/kubevela) 是一个基于 Kubernetes 的现代应用交付平台，目前是 CNCF Sandbox 项目。KubeVela 支持在多集群中管理应用交付。一个基本问题是校验被管理集群的健康状态。此外，集成 CPU 核使用量、可用显卡数量等其他指标也很有用。本项目旨在建立一套机制来支持这些特性。
- 推荐技能：golang、k8s
- 导师：Jianbo Sun (@wonderflow)、Da Yin (@somefive)
- 上游 issue（URL）：<https://github.com/oam-dev/kubevela/issues/3177>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/d4cca618-f091-415e-a74d-bb11267795e7>

### 通过 VelaQL 扩展监控能力

- 描述：[KubeVela](https://github.com/oam-dev/kubevela) 是一个基于 Kubernetes 的现代应用交付平台，目前是 CNCF Sandbox 项目。在 KubeVela 中开发了一套基于 CUE 的查询机制，用于满足 Kubernetes 资源背后高级查询的需求，这套机制叫 VelaQL。本项目旨在扩展这套机制，支持通过 VelaQL 监控 Kubernetes 资源。例如，在 Grafana 背后监控 KubeVela Application 中 pod 的日志。
- 推荐技能：golang、k8s
- 导师：Jianbo Sun (@wonderflow)、Da Yin (@somefive)
- 上游 issue（URL）：<https://github.com/oam-dev/kubevela/issues/3178>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/849ac80c-2086-4df6-b2f8-b57b0a78b51d>

### Terraform state 的管理

- 描述：在某种程度上，Terraform state 是 Terraform Controller 所开通的云资源最关键的部分。我们需要更好地管理这份 state。
- 推荐技能：Golang、Terraform
- 导师：ZhengXi Zhou (@zzxwill)
- 上游 issue（URL）：<https://github.com/oam-dev/terraform-controller/issues/239>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/2a182d3b-f5cd-4ca7-9ede-4e8b5158c6a2>

## WasmEdge

### 提升运行 miniruby 的性能

- 描述：[WasmEdge](https://github.com/WasmEdge/WasmEdge) 是一个面向云原生、边缘与去中心化应用的轻量、高性能、可扩展的 WebAssembly 运行时。WasmEdge 是由 CNCF 托管的官方 sandbox 项目。WasmEdge 被设计为通用 wasm 运行时。然而在运行 miniruby 时，我们发现其性能不如 wasmtime 等其他运行时，即便用上了 AOT 编译。
- 推荐技能：性能分析工具、c++
- 导师：Hung-Ying Tai (@hydai)、Shen-Ta Hsieh (@ibmibmibm)
- 上游 issue（URL）：<https://github.com/WasmEdge/WasmEdge/issues/1062>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/4fe23ece-633c-488a-93a4-0501cae5a6f5>

### 提升运行 rustpython 的性能

- 描述：[WasmEdge](https://github.com/WasmEdge/WasmEdge) 是一个面向云原生、边缘与去中心化应用的轻量、高性能、可扩展的 WebAssembly 运行时。WasmEdge 是由 CNCF 托管的官方 sandbox 项目。WasmEdge 被设计为通用 wasm 运行时。然而在运行 rustpython 时，我们发现其性能不如 wasmtime 等其他运行时，即便用上了 AOT 编译。
- 推荐技能：性能分析工具、c++
- 导师：Hung-Ying Tai (@hydai)、Shen-Ta Hsieh (@ibmibmibm)
- 上游 issue（URL）：<https://github.com/WasmEdge/WasmEdge/issues/1061>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/08d37da9-56cb-42bd-ae17-99fec51c9e1d>

### 为 WASI-NN 启用 OpenVINO 后端

- 描述：[WasmEdge](https://github.com/WasmEdge/WasmEdge) 是一个面向云原生、边缘与去中心化应用的轻量、高性能、可扩展的 WebAssembly 运行时。WasmEdge 是由 CNCF 托管的官方 sandbox 项目。WasmEdge 已经实现了 WASI-NN 的一些特性，但后端用的是 ONNX。这个任务希望同时拥有 ONNX 与 OpenVINO 两套后端。
- 推荐技能：c++、OpenVINO
- 导师：Hung-Ying Tai (@hydai)、Yi-Ying He (@q82419)
- 上游 issue（URL）：<https://github.com/WasmEdge/WasmEdge/issues/1063>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/3d219bc9-0d8f-4ca3-b2fb-9058aad4067d>

### 实现 typed function references 提案

- 描述：[WasmEdge](https://github.com/WasmEdge/WasmEdge) 是一个面向云原生、边缘与去中心化应用的轻量、高性能、可扩展的 WebAssembly 运行时。WasmEdge 是由 CNCF 托管的官方 sandbox 项目。这个提案是 GC 提案的前置要求之一。typed function references 提案增加了带类型、可被直接调用的函数引用。
- 推荐技能：c++
- 导师：Hung-Ying Tai (@hydai)、Yi-Ying He (@q82419)
- 上游 issue（URL）：<https://github.com/WasmEdge/WasmEdge/issues/1123>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/47dbcdfb-7468-4f31-8701-a51f705ac87f>

## Kyverno

### 为 Generate 策略规则扩展 Kyverno CLI 的 test 命令

- 描述：[Kyverno](https://kyverno.io/) 是一个 Kubernetes 原生的策略引擎，用于加固与自动化 Kubernetes 配置。本项目扩展 Kyverno CLI 以覆盖 generate 策略，并根据测试结果提升 Kyverno 的测试覆盖率。这项增强包括为 generate 策略规则扩展 test 命令、为示例补充更多测试用例，以及自动化测试执行。
- 推荐技能：Golang、Kubernetes、测试、自动化
- 导师：Prateek Pandey (@prateekpandey14)
- 上游 issue（URL）：<https://github.com/kyverno/kyverno/issues/3114>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/6b79b7b7-7f30-4891-bdb1-5798ea207bef>

### 为示例策略补 e2e 测试与 CLI 测试

- 描述：[Kyverno](https://kyverno.io/) 是一个 Kubernetes 原生的策略引擎，用于加固与自动化 Kubernetes 配置。本项目为缺失测试的示例策略创建自动化测试用例，并自动化测试执行。这项增强包括补充更多单元/E2E 测试。
- 推荐技能：Golang、Kubernetes、测试、自动化
- 导师：Vyankatesh Kudtarkar (@vyankyGH)、Prateek Pandey (@prateekpandey14)
- 上游 issue（URL）：<https://github.com/kyverno/kyverno/issues/3121>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/5eb8e708-86e6-4650-b5ed-1614f1cbfc0e>

### 自动化性能测试

- 描述：[Kyverno](https://kyverno.io/) 是一个 Kubernetes 原生的策略引擎，用于加固与自动化 Kubernetes 配置。本项目自动化 Kyverno 在拥有多个 namespace 与资源的大型 Kubernetes 集群上的可扩展性测试。候选人需要提出一套自动化方案来创建集群与资源，并帮助优化 Kyverno 在大规模集群不同负载下的资源占用。
- 推荐技能：Golang、Kubernetes、测试、自动化
- 导师：Shuting Zhao (@realshuting)
- 上游 issue（URL）：<https://github.com/kyverno/kyverno/issues/3113>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/2d65b3c2-bf6c-4290-bb9b-4edf181a4d97>

### 安全加固

- 描述：[Kyverno](https://kyverno.io/) 是一个 Kubernetes 原生的策略引擎，用于加固与自动化 Kubernetes 配置。本项目改进 Kyverno 的安全态势与流程：提升 OSSF Security Scorecard 结果、定义安全流程，并引入发布签名镜像、为 SLSA 合规提供构建证明（build attestation）等最佳实践流程。
- 推荐技能：安全、Golang
- 导师：Jim Bugwadia (@JimBugwadia)
- 上游 issue（URL）：<https://github.com/kyverno/kyverno/issues/2250>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/e2d82cb0-f150-4a25-b96d-8fd4d255fd96>

### 为 Kyverno 做 OpenTelemetry exporter

- 描述：[Kyverno](https://kyverno.io/) 是一个 Kubernetes 原生的策略引擎，用于加固与自动化 Kubernetes 配置。本项目为 Kyverno 加插桩，导出 metrics、logs、flows 与 policy report 的 OpenTelemetry 数据。项目包含与 OpenTelemetry collector 的联调测试，以及集成步骤的文档编写。
- 推荐技能：可观测性、Prometheus、OpenTelemetry、Golang
- 导师：Shuting Zhao (@realshuting)、Jim Bugwadia (@JimBugwadia)
- 上游 issue（URL）：<https://github.com/kyverno/kyverno/issues/3120>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/e5515661-956e-49f2-8cef-8e9a14d52052>

## Kuma

### 跨 Zone 通信的主动监控

- 描述：[Kuma](https://github.com/kumahq/kuma) 是一个基于 Envoy 的现代服务网格，可以跑在任何云上，以单 zone 或多 zone 形态运行，同时覆盖 Kubernetes 与虚拟机。它目前是 CNCF Sandbox 项目。由于 Kuma 在设计上高度重视多 zone，它需要为这些 zone 之间的连通性提供足够好的可观测性。本项目旨在对各个 zone 之间的连接做主动监控，并创建新的 API 把这些信息呈现在 GUI 与 Grafana 看板上。本项目从设计一路做到完整实现、文档与演示。
- 推荐技能：golang、k8s
- 导师：Jakub Dyszkiewicz (@jakubdyszkiewicz)、Bart Smykla (@bartsmykla)、Charly Molter (@lahabana)
- 上游 issue（URL）：<https://github.com/kumahq/kuma/issues/1907>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/bf31f5d2-21a3-4dc4-bd85-c23f9088bad3>

### 在 Kubernetes CRD 中加入 status 信息

- 描述：[Kuma](https://github.com/kumahq/kuma) 是一个基于 Envoy 的现代服务网格，可以跑在任何云上，以单 zone 或多 zone 形态运行，同时覆盖 Kubernetes 与虚拟机。它目前是 CNCF Sandbox 项目。Kuma 目前在其 [api](https://kuma.io/docs/1.4.x/documentation/http-api/#mesh-insights) 中暴露状态信息，但 Kubernetes 用户通常期望这些信息也出现在自己资源的 Status 字段里。本项目旨在为所有 Kuma CRD 添加 status，并改进控制器在集群状态变化时设置这些 status。
- 推荐技能：golang、k8s
- 导师：Jakub Dyszkiewicz (@jakubdyszkiewicz)、Bart Smykla (@bartsmykla)、Charly Molter (@lahabana)
- 上游 issue（URL）：<https://github.com/kumahq/kuma/issues/3734>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/c70ff3c2-f145-4396-bc48-559a03000a3c>

## Karmada

### 重构 get 命令以利用 Aggregated API

- 描述：目前 karmadactl 的 get 命令通过 Cluster 对象里存储的 Cluster token 获取资源，我们希望重构它，改用 Aggregated API。
- 推荐技能：golang、k8s
- 导师：Hongcai Ren (@RainbowMango)
- 上游 issue（URL）：<https://github.com/karmada-io/karmada/issues/1329>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/3adb1a6d-73db-44db-8ae8-bf57367e345f>

### 重构调度器框架

- 描述：重构 karmada-scheduler 的框架，使其更易扩展、能采纳更多调度策略。
- 推荐技能：golang、k8s
- 导师：Kevin Wang (@kevin-wangzefeng)
- 上游 issue（URL）：<https://github.com/karmada-io/karmada/issues/1330>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/6b2d49dd-fcd3-480e-838d-7310d63c5823>

### 增强控制器的可扩展性

- 描述：确保这些控制器适合生产场景下的大规模部署。
- 推荐技能：golang、k8s
- 导师：Hongcai Ren (@RainbowMango)
- 上游 issue（URL）：<https://github.com/karmada-io/karmada/issues/1331>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/74840708-0989-4983-88f6-9f43034ae351>

### Dashboard 开发

- 描述：karmada-dashboard 的初始版本刚刚落地，还有更多页面等待开发。
- 推荐技能：golang、k8s
- 导师：Hongcai Ren (@RainbowMango)
- 上游 issue（URL）：<https://github.com/karmada-io/dashboard/issues/10>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/aedf6276-0aff-417c-96a6-ecc94697e378>

## Kubernetes

### 文档评估（SIG-Network Gateway API）

- 描述：[Gateway API](https://gateway-api.sigs.k8s.io/) 是 Kubernetes Ingress 与 Service 网络能力的演进，目标是升级并改进这些 API。本项目要做一次[文档评估](https://github.com/cncf/techdocs/blob/main/assessments/howto.md)，帮助我们形成改进文档的计划。具体来说，我们希望有人审视内容组织、语言与概念的清晰度，并确保文档对实现者与最终用户都尽可能易读。你将与项目的导师和维护者合作，进阶目标是把初始评估中提出的改动真正落地。
- 申请时请附一份写作样例。
- 推荐技能：
  - 技术写作
  - 文档
  - 英语
  - git/GitHub
  - 熟悉 Kubernetes 与 Ingress 会有帮助，但不是必需。
- 导师：
  - 主导师：[Nick Young](https://github.com/youngnick)
  - 辅助导师：[Nate Waddington](https://github.com/nate-double-u)
- 上游 issue（URL）：<https://github.com/kubernetes-sigs/gateway-api/issues/1003>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/0e4c9797-2dc5-4621-b46a-f1b7371a2495>

### 为 Cluster API Provider AWS（CAPA）自动化 AMI 构建/测试/发布流水线

- 描述：Cluster API（CAPI）是 Kubernetes 的子项目，聚焦于提供声明式 API 与工具来简化 Kubernetes 集群的生命周期管理。CAPA 是扩展 Cluster API、在 AWS 上管理 Kubernetes 集群的基础设施提供方。作为学员，你会先学习 CAPI/CAPA 的概念，然后投入主项目：用 Prow、GitHub 以及其他 Kubernetes 自动化工具，实现 AMI 构建、测试与发布工作流的自动化。
- 推荐技能：Golang、GitHub、测试、自动化、CI/CD 流水线
- 导师：Sedef Savas (@sedefsavas)
- 上游 issue（URL）：<https://github.com/kubernetes-sigs/cluster-api-provider-aws/issues/1982>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/ce535d43-16a5-4db8-a048-2f56327b7939>

### 改进 Kubernetes 维护者相关自动化（SIG Contributor Experience）

- 描述：Kubernetes 使用 OWNERS 文件把代码库不同部分的职责下放。这些文件也用于代码评审流程。不幸的是，随着时间推移，有大量 OWNERS 文件被搁置、信息陈旧。由于项目的推进速度也取决于评审代码的人数，保持 OWNERS 文件最新至关重要。为此，maintainers 项目被创建出来。这个实习涉及改进 maintainers：增加新特性、把工具集成到合适的自动化里，让社区真正用它来标出过期的 OWNERS 文件。进阶目标是改进处理社区 GitHub 成员资格的同类自动化工具。
- 推荐技能：golang（必需）、有 GitHub API 使用经验（优先但非必需）
- 导师：Nikhita Raghunath (@nikhita)、Nabarun Pal (@palnabarun)
- 上游 issue（URL）：<https://github.com/kubernetes/org/issues/3208>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/1db3f29c-30cb-4018-82c9-63b135caa6d5>

## 创建 Katacoda 场景以帮助新贡献者（SIG Contribex：Mentoring 子项目）

- 描述：Kubernetes 各方面已有各种 Katacoda 场景，但它们面向的是最终用户视角。我们需要创建交互式教程，帮助有兴趣为项目做贡献的人上手。作为第一步，一个用来搭建 Kubernetes 并在本地跑测试的 Katacoda 场景已经创建，可在[这里](https://github.com/kubernetes-sigs/contributor-katacoda)看到。

这个实习涉及改进现有 Katacoda 场景，并新增场景以进一步覆盖贡献相关的内容，例如用自己做的改动拉起一个 kind 集群并把这些改动测一遍。在实习过程中，你还会学到如何为 Kubernetes 社区的其他项目（例如 Kubernetes 网站）做贡献，并把这些流程写成 Katacoda 场景，帮助新贡献者踏上贡献之旅。

- 推荐技能：技术写作、Kubernetes、Golang（优先但非必需）
- 导师：Debabrata Panigrahi (@Debanitrkl)、Madhav Jivrajani (@MadhavJivrajani)
- 上游 issue（URL）：<https://github.com/kubernetes/community/issues/5576>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/682ea527-4a16-4310-b104-aa00a15d1786>

## Kubernetes（SIG Cluster Lifecycle）

### 提升单元测试覆盖率（CAPV）

- 描述：Cluster API（CAPI）是 Kubernetes 的子项目，聚焦于提供声明式 API 与工具来简化 Kubernetes 集群的生命周期管理。CAPV 是扩展 Cluster API、在 vSphere 上管理 Kubernetes 集群的基础设施提供方。作为学员，你会先学习 CAPI/CAPV 的概念，然后投入主项目：提升单元测试覆盖率。
- 推荐技能：Golang、GitHub、测试、自动化、CI/CD 流水线
- 导师：Ankita Swamy (@Ankitasw)、Geetika Batra (@geetikabatra)
- 上游 issue（URL）：<https://github.com/kubernetes-sigs/cluster-api-provider-vsphere/issues/1392>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/fcf265aa-57d4-4ec4-aa2d-365ca2d97349>

## Elekto 与 Kubernetes SIG-ContribEx

### 选举安全性改进

- 描述：[Elekto](https://elekto.dev/) 是一个为 CNCF 托管的开源项目运行偏好选举（preference election）的项目。它被用于 Kubernetes 与 Knative 项目的选举，很快还会有其他项目使用。在 2021 年的选举中，一次安全审计在 Elekto 的安全性与隐私性、以及 Kubernetes 部署的安全性两方面识别出了若干改进点。本项目的学员将实施这些建议，让 Elekto 与 Kubernetes 的选举更安全。
- 推荐技能：
  - Python/Flask 编程
  - 理解基本 HTML/CSS
  - 具备 SQL 与数据库迁移的中等知识
  - 会使用现有库中提供的基本密码学函数
- 导师：Josh Berkus (@jberkus)
- Issue：[Implement Security Recommendations](https://github.com/elekto-io/elekto/issues/51)
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/63faaa29-00a2-43af-b874-fa1b90630318>

## Vitess

### 为 MySQL 函数补全解析支持

- 描述：Vitess 是一个用于 MySQL 水平扩展的数据库集群系统。Vitess 的关键目标之一是：即使在跑多个 MySQL 实例时也模拟 MySQL 的行为，让 ORM 与框架能无缝工作。Vitess 有自己内置的 SQL 解析器，用来理解查询并表示为结构体以供后续处理。目前，大量 MySQL 函数无法被正确解析，会报语法错误；MySQL 8.0 很多较新特性的解析支持也缺失。学员的任务就是为这些函数与特性补上解析支持。
- 推荐技能：go、SQL、yacc、编译器与词法分析器
- 导师：Manan Gupta (@GuptaManan100)
- Issue：<https://github.com/vitessio/vitess/issues/8604>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/759a56fe-5e07-4078-9ad9-165ae85a0939>

## Tremor

### 数据库连接器

- 描述：连接器是 Tremor 通往外界的接口，让我们能集成第三方系统。目前 Tremor 只有少量数据库连接器，对象存储方面支持 s3 与 Google Cloud Storage，还有一个提供简单内建键值存储的 k/v 连接器。这是一个不错的起点，但接入更多数据库会让 Tremor 对最终用户更易用。首要目标是集成 Yandex Clickhouse。
- 推荐技能：Rust、数据库、测试
- 导师：Matthias Wahl、Darach Ennis
- 上游 issue（URL）：<https://github.com/tremor-rs/tremor-runtime/issues/1453>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/5c828028-f91c-4969-b4de-9efdb27bb869>

### CI 与发布流程改进

- 描述：Tremor 在 CI 与构建流程上有很大改进空间。这些改进会让贡献者的日常体验更好，也能给最终用户提供更频繁、更新的构建产物，让他们能以更云原生的方式使用。目标是让围绕贡献与发布的开发者体验和用户体验都更好。这个项目很适合对 DevOps/SRE 领域感兴趣的人，同时也提供了伸向其他主题的进阶目标。
- 推荐技能：Make、Git/GitHub、CI/GitHub Actions、GitOps、DevOps、打包
- 导师：Heinz Gies、Darach Ennis
- 上游 issue（URL）：<https://github.com/tremor-rs/tremor-runtime/issues/1452>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/06ecd0e0-8d29-44e4-b249-80dd07704564>

## KubeEdge

### 节点组管理方案

- 描述：在边缘计算场景中，节点地理上分散。同一个应用可能部署在不同位置的节点上。我们已有在节点组之间做 Pod 调度的方案。
- 推荐技能：Kubernetes、KubeEdge
- 导师：Vincent Lin(@vincentgoat)、Kevin Wang(@kevin-wangzefeng)
- 上游 issue（URL）：<https://github.com/kubeedge/kubeedge/issues/3582>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/60e31adc-64b2-4ddf-9e09-01c64350aac1>

### 把边缘原生 k8s api 接口推进到 GA

- 描述：现在我们已经加入了边缘原生 k8s api 接口，跑在边缘侧的 operator 之类应用可以访问 apiserver 并获取资源。我们仍需要修 bug 并提升稳定性。
- 推荐技能：Kubernetes、KubeEdge
- 导师：Shelley Bao(@Shelley-BaoYue)、Fisher Xu(@fisherxu)
- 上游 issue（URL）：<https://github.com/kubeedge/kubeedge/issues/3596>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/83b6042d-25e9-4e02-b9b7-e17e7f6fbf1b>

### 设计并补充更多 e2e 测试，尤其是边缘场景

- 描述：我们有很多面向边缘场景的特性，例如边缘自治、可靠消息传输等。我们需要为它们补上 e2e 测试。
- 推荐技能：Kubernetes、KubeEdge
- 导师：Wack Xu(@wackxu)、Fisher Xu(@fisherxu)
- 上游 issue（URL）：<https://github.com/kubeedge/kubeedge/issues/3595>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/3d992848-6dfe-4760-8b30-6a2cd4a5895d>

### 更新 kubeedge 文档

- 描述：现在我们有很多新特性，需要为它们补充更多文档。
- 推荐技能：Kubernetes、KubeEdge
- 导师：Fisher Xu(@fisherxu)
- 上游 issue（URL）：<https://github.com/kubeedge/website/issues/189>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/0afab514-1094-4363-b700-d5116b2d62de>

## Thanos

### 运行一个社区版 Thanos demo 实例

- 描述：Thanos 是一个分布式系统，其用户界面用 React 编写。我们来创建一个带持续集成的社区实例，方便测试 Thanos 的工作方式。它也可以作为新 React 组件的试验场。服务器由 CNCF 提供（<https://github.com/cncf/cluster/issues/190>）。
- 推荐技能：Linux、Ansible、Python、Shell 脚本
- 导师：Giedrius Statkevičius (@GiedriusS)
- 上游 issue（URL）：<https://github.com/thanos-io/thanos/issues/4606>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/e49f92f3-4cca-4f10-a0c2-806df1ea63b5>

## OpenTelemetry PHP

### 帮助把 OpenTelemetry PHP 推进到 Beta

- 描述：帮助推进 OpenTelemetry PHP 的[项目看板](https://github.com/open-telemetry/opentelemetry-php/projects/1)。这包括校验规范符合性，以及编写 PHP 代码实现其中部分特性。
- 推荐技能：PHP
- 导师：@bobstrecansky、@tidal、@brettmc
- 上游 issue（URL）：<https://github.com/open-telemetry/opentelemetry-php/projects/1>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/9ec7fc38-8850-46b9-8b7b-4d648a903bb3>

## Pixie

### 为协议追踪器增加新协议支持

- 描述：[Pixie](https://github.com/pixie-io/pixie) 能自动追踪并解析多种协议（例如 HTTP、MySQL、Kafka），但还有很多协议等待加入。你可以帮助为 Mongo、AMQP（RabbitMQ 等消息队列使用）或你自选的另一种协议添加协议解析器。
- 推荐技能：C++
- 导师：Omid Azizi (@oazizi000)
- 上游 issue（URL）：<https://github.com/pixie-io/pixie/issues/332>、<https://github.com/pixie-io/pixie/issues/341>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/61da37e0-a485-4b8e-aaa0-7e5b32578572>

## Service Mesh Performance

### MeshMark 的定义

- 描述：创建 MeshMark，提供一个通用的性能指标，用来衡量你的网格相对于其他组织环境中部署的效率。MeshMark 作为服务网格性能指标（一把标尺），让人能权衡自己服务网格的价值与它带来的开销，评估投入是否换回了应得的东西。与来自 Layer5、Intel、Red Hat、HashiCorp 的维护者合作，研究云原生基础设施性能。实习内容涉及：机器学习、自适应算法、运行并分析性能统计数据。
- 推荐技能：分析、算法、数据科学（Golang 和/或 C++ 有帮助，但非必需）
- 导师：Lee Calcote（[@lcalcote](https://twitter.com/lcalcote)）、[Aditya Chatterjee](http://github.com/warunicorn19)
- Issue：<https://github.com/service-mesh-performance/service-mesh-performance/issues/227>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/2ba7b837-6385-46d7-9bdd-f8f5d4d570c5>

## Meshery

### 服务网格 playground

- 描述：创建世界上第一个服务网格 playground。Meshery 的起点就是帮助人们学习服务网格技术、并有信心地运维这类云原生基础设施。这个项目旨在推进这一使命：让交互式 API 文档连接到一个服务网格学习 playground（一个运行中的 Meshery 实例）。
- 推荐技能：Golang、ReactJS
- 导师：Lee Calcote（[@lcalcote](https://twitter.com/lcalcote)）、[Debopriya Bhattacharjee](https://github.com/debo19)
- Issue：<https://github.com/layer5io/meshery/issues/2931>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/0fa2c3b1-f9e5-4f87-bdac-adb72d6a0752>

### 工作流引擎

- 描述：为 Meshery 集成一个新的架构组件：工作流引擎。本项目涉及把 Meshery 从 bitcask 和 sqlite 迁移到基于 gorm（golang）的 postgres。实习生会熟悉编排引擎的相关概念，包括串联工作流与内容生命周期管理。
- 推荐技能：Golang、Temporal、ReactJS
- 导师：Lee Calcote（[@lcalcote](https://twitter.com/lcalcote)）、[Ashish Tiwari](https://github.com/revolyssup)
- Issue：<https://github.com/meshery/meshery/issues/3934>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/da75a8fa-0174-47f2-a5be-0a31c62b053f>

## Service Mesh Interface

### 一致性（Conformance）项目

- 描述：确保服务网格配置正确、行为符合官方 SMI 规范。推进一致性测试与测试框架的定义，框架即 Meshery（见[设计说明](https://docs.google.com/document/d/1HL8Sk7NSLLj-9PRqoHYVIGyU6fZxUQFotrxbmfFtjwc/edit)）。
- 推荐技能：Golang、ReactJS、GitHub Actions
- 导师：Lee Calcote（[@lcalcote](https://twitter.com/lcalcote)）、[Abhishek Kumar](https://github.com/Abhishek-kumar09)
- Issue：<https://github.com/servicemeshinterface/smi-spec/issues/70>
- LFX URL：<https://mentorship.lfx.linuxfoundation.org/project/74cd9106-ed71-427c-a4ec-1dafe39a73c9>

---

## 总结

- **先看截止时间**：2 月 13 日申请截止，2 月 25 日前出结果，3 月 1 日开始全职三个月的实习。错过这一期就要等秋季。
- **按技能而非按项目名挑**：本期技能谱系很宽——Go + Kubernetes 是最大公约数（Kyverno、Karmada、KubeVela、Kuma、KubeEdge、LitmusChaos），但也有纯 Rust（Tremor）、纯 C++（WasmEdge、Pixie）、纯 PHP（OpenTelemetry PHP）、纯技术写作（Gateway API 文档评估）。
- **技术写作类项目要有作品集**：Gateway API 的文档评估明确要求随申请附写作样例，这类岗位的筛选标准和代码岗完全不同。
- **判断工作量的方法是读上游 issue**：每条都给了 issue 链接，issue 里的讨论与已有关联 PR 能告诉你这个想法的真实边界，比描述文字可靠。
- **容易踩的坑**：把「推荐技能」当成硬性门槛。像 KubeEdge 的文档更新、Thanos 的 demo 实例这类项目，描述本身很轻，但真正做起来需要能独立排障；反过来，像 Vitess 的 SQL 解析器、WasmEdge 的 typed function references 这类项目写的是「c++ / go」，实际要先补编译原理或 Wasm 规范的前置知识。
- 一句话：42 个想法里挑一个，标准不是「哪个听起来酷」，而是「三个月里我能交付什么别人能验收的东西」。
