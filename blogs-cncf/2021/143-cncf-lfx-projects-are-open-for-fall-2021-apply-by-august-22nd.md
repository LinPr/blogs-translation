# CNCF LFX 项目开放 2021 秋季申请——截止 8 月 22 日！

> 原文标题：CNCF LFX projects are open for Fall 2021 – Apply by August 22nd!
> 原文链接：https://www.cncf.io/blog/2021/08/16/cncf-lfx-projects-are-open-for-fall-2021-apply-by-august-22nd/
> 发布日期：2021-08-16
> 原文作者：Chris Abraham

---

## 核心要点

- 2021 秋季 LFX 实习共 12 个 CNCF 项目参与，放出 30 个 project idea，实习期为 9 月起的三个月全职。
- 申请截止 2021 年 8 月 22 日，结果于 8 月 31 日前通知本人；申请走 LFX 平台，题目清单同步在 GitHub 的 `cncf/mentoring` 仓库。
- 参与项目覆盖毕业、孵化、沙箱三个成熟度层级：Kubernetes、Vitess、Kyverno、Chaos Mesh、KubeVela、WasmEdge、LitmusChaos、Tremor、Thanos、etcd、Buildpacks、OpenEBS。
- 技术栈以 Go 为绝对主流（多数题目只要求 Golang），另有 4 个 WasmEdge 题目要求 C++/Rust，一个 etcd 文档题几乎不需要写代码。
- 题目形态包括性能与可扩展性测试、e2e 测试基础设施、协议/规范实现、CLI 与 Operator 功能、文档与 SEO 改进。
- LFX 是 Linux Foundation 旗下的平台，用于让组织向有兴趣参与开源的开发者提供带薪实习与导师指导。

## 导读

这是一篇招募公告，回答的是「想参与 CNCF 开源项目、但不知道从哪进」这个问题。它把 30 个 mentor 带队的题目一次性列全，每条都标明所需技能、导师和对应的 upstream issue，等于给了一份可以直接投递的清单。如果你只想知道自己该报哪个，可以从「技能匹配」入手：Go 背景的可选项最多，C++/Rust 背景的直奔 WasmEdge，会写文档的看 etcd。注意公告本身有明确的截止日期，所有时间点都以原文为准。

---

我们很高兴宣布又一批参与 [LFX](https://mentorship.lfx.linuxfoundation.org/) 秋季学期的优秀 CNCF 项目——提供 9 月开始的、为期三个月的全职实习。LFX 是一个让组织向有兴趣参与开源项目的开发者提供带薪实习与导师指导的平台。

12 个毕业（Graduated）、孵化（Incubating）和沙箱（Sandbox）项目将参与其中，共提供 30 个可供学员（mentee）着手的 project idea。

如果你对下面某个项目感兴趣（清单也放在 [GitHub](https://github.com/cncf/mentoring/blob/main/lfx-mentorship/2021/03-Fall/project_ideas.md) 上），可以直接在 LFX 平台上申请，截止 [8 月 22 日](https://github.com/cncf/mentoring/blob/main/lfx-mentorship/2021/03-Fall/README.md)。

学员会在 8 月 31 日前收到申请结果的通知。

如有任何疑问，欢迎直接联系我们，或到 [CNCF Slack](https://slack.cncf.io/) 的 #mentoring 频道提问。

\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

前往 [LFX 平台](https://mentorship.lfx.linuxfoundation.org/#projects)申请下面某个 [CNCF 项目](https://github.com/cncf/mentoring/blob/main/lfx-mentorship/2021/03-Fall/README.md#participating-projects)！

## Kubernetes

#### [*改进 GCP 的 Cluster API provider（CAPG）*](https://mentorship.lfx.linuxfoundation.org/project/9e7f18e3-68ee-44f8-ac74-55e802fce8e3)

- 描述：Cluster API 是 Kubernetes 的一个项目，旨在把声明式的、Kubernetes 风格的 API 带到集群创建、配置和管理中。CAPG 为 GCP 提供这种 Kubernetes 原生的声明式基础设施。项目会从 quick start 和文档相关的一些 help wanted issue 入手，这有助于学员理解 CAPI/CAPG 的概念与当前实现。之后我们会转向下面 issue 链接里记录的一些长期待办的改进。
- 推荐技能：Golang、单元测试与功能测试。
- 导师：Davamum Srinivas (@dims)、Carlos Tadeu Panato Junior (@cpanato)
- Issue：<https://github.com/kubernetes-sigs/cluster-api-provider-gcp/issues>

#### [*用 Kubetest2 改进 SIG-Node 测试*](https://mentorship.lfx.linuxfoundation.org/project/1c860c94-b1d3-401c-b2c1-20527cb80391)

- 描述：Kubernetes 目前使用 Kubetest 作为启动和运行 e2e 测试的接口。有一个新的 [kubetest2](https://github.com/kubernetes-sigs/kubetest2) 正在开发中，需要推广到各种 CI harness 和 job 上。作为这个项目的一部分，我们会聚焦 SIG-Node 相关的 CI job。这里是我们目前测试 SIG-Node 相关代码的方式——[e2e-node-tests.md](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-node/e2e-node-tests.md)。会有很多有意思的问题要解决，而且这项工作对今后我们如何在 GCP 之外、跨所有其它云厂商测试 Kubernetes 都至关重要。
- 推荐技能：Golang、python、bash、单元测试与功能测试。
- 导师：Davamum Srinivas (@dims)、Amit Watve (@amwat)
- 增强提案：<https://github.com/kubernetes/enhancements/tree/master/keps/sig-testing/2464-kubetest2-ci-migration>

#### *Kubernetes 策略工作组（WG）*

Kubernetes 策略工作组专注于开发让 Kubernetes 更安全、更易用的工具与方案。

#### [*KubeArmor 支持 Policy Report CRD*](https://mentorship.lfx.linuxfoundation.org/project/b6b2b30f-1663-4902-a6a5-1c3ebd927a38)

- 描述：这个项目会基于从 KubeArmor 采集到的事件，定期生成或更新 [Policy Report Custom Resource（CR）](https://github.com/kubernetes-sigs/wg-policy-prototypes/blob/master/policy-report/README.md)。这可以作为 KubeArmor 的一个功能实现，也可以开发成外部 adapter。候选人会学到 Kubernetes 控制器以及多种安全主题。
- 推荐技能：Linux、Golang、CLI、Kubernetes
- 导师：Jim Bugwadia (@JimBugwadia)、Mritunjay Kumar Sharma (@mritunjaysharma394)
- 上游 issue（URL）：<https://github.com/kubernetes-sigs/wg-policy-prototypes/issues/59>

## Vitess

#### [*补齐对 MySQL 语法的完整解析支持*](https://mentorship.lfx.linuxfoundation.org/project/bc94a28d-ca38-4df1-9a19-7bee42efa08c)

- 描述：Vitess 是一个为 MySQL 水平扩展而生的数据库集群系统。Vitess 的关键目标之一是：即使运行多个 MySQL 实例，也要模拟 MySQL 的行为，从而让 ORM 和框架无缝工作。Vitess 有自己内建的 SQL parser，用来理解查询并表示为 struct 以便后续处理。到目前为止，很多 MySQL 语法还没有被解析，会导致语法错误。例如我们还没有完整支持解析 [partition 语法](https://dev.mysql.com/doc/refman/5.7/en/partitioning-overview.html)。MySQL 8.0 中很多较新的特性也缺少解析支持。学员的任务就是为这类语法补上解析支持。
- 推荐技能：go、SQL、yacc、编译器和词法分析器
- 导师：Manan Gupta (@GuptaManan100)
- Issue：<https://github.com/vitessio/vitess/issues/8604>

#### [*支持用 collation 与字符集比较字符串*](https://mentorship.lfx.linuxfoundation.org/project/058a41fd-79e8-43f7-a5f7-1840c1f759be)

- 描述：Vitess 目前还不支持 collation 和字符集。因此要比较 varchar 字符串，Vitess 暂时只能依赖 [WEIGHT\_STRING](https://dev.mysql.com/doc/refman/5.7/en/string-functions.html#function_weight-string) 函数。按 MySQL 文档，WEIGHT\_STRING 是一个调试用的函数，仅供内部使用。具备基于 collation 与字符集支持来比较字符串的能力之后，我们才能更好地实现 ORDER BY、GROUP BY、JOIN，也能用上比当前实现更高级的 join 技术。
- 推荐技能：go、SQL
- 导师：Vicent Marti (@vmg)
- Issue：<https://github.com/vitessio/vitess/issues/8606>

#### [*支持升级/降级测试*](https://mentorship.lfx.linuxfoundation.org/project/57c710e5-4498-48f1-a2ab-b920183b4982)

- 描述：目前 Vitess 有一套丰富的功能测试，在每次提交时运行以尽早发现回归。然而它们不足以评估产品用于生产上线的质量。我们目前没有测试升级引入的不兼容问题，也没有确保用户在需要从失败的升级中回退时能够降一个版本。需要先把场景写下来，然后用 GitHub Actions 写测试：
  - 记录受支持的升级/降级场景
  - 编写 GitHub Actions 测试，checkout 两个版本并测试这些场景。
- 推荐技能：go、GitHub Actions、docker
- 导师：Harshit Gangal (@harshit-gangal)
- Issue：<https://github.com/vitessio/vitess/issues/4989>

## Kyverno

#### [*Kyverno 的可扩展性测试*](https://mentorship.lfx.linuxfoundation.org/project/8b8276b1-cb02-48e5-885b-31c59592ee1b)

- 描述：为 Kyverno 在拥有大量命名空间和资源的大型 Kubernetes 集群上定义并执行可扩展性测试。候选人需要提出并执行性能测试方案，帮助优化 Kyverno 在不同负载下、针对大型 Kubernetes 集群的资源占用。
- 推荐技能：Kubernetes、Golang、测试
- 导师：Shuting Zhao (@realshuting)
- 上游 issue（URL）：<https://github.com/kyverno/kyverno/issues/2248>

#### [*扩展 Kyverno test 命令以覆盖 generate 策略，并提升测试覆盖率*](https://mentorship.lfx.linuxfoundation.org/project/0e34db3f-99c3-471d-a114-e3c89f57eab5)

- 描述：扩展 Kyverno CLI 以覆盖 generate 策略，并提升 Kyverno 的测试覆盖率。候选人需要基于测试结果补充更多单元测试/E2E 测试。
- 推荐技能：Golang、测试
- 导师：Shuting Zhao (@realshuting)、Jim Bugwadia (@JimBugwadia)
- 上游 issue（URL）：<https://github.com/kyverno/kyverno/issues/2249>

#### [*Kyverno 的安全模型与流程*](https://mentorship.lfx.linuxfoundation.org/project/fdaeb9be-5863-4cfa-937d-b5f1fc044f40)

- 描述：改进 Kyverno 的安全模型与流程。记录安全流程，帮助定义包含风险与缓解措施的威胁模型，并加入发布签名镜像等最佳实践流程。
- 推荐技能：Kubernetes、安全、文档
- 导师：Jim Bugwadia (@JimBugwadia)
- 上游 issue（URL）：<https://github.com/kyverno/kyverno/issues/2250>

## Chaos Mesh

#### [*监控 Chaos Mesh 的指标*](https://mentorship.lfx.linuxfoundation.org/project/8db683b0-0273-4a83-9ed9-4c33ee2cfcf0)

- 描述：可观测性对每个应用都很重要，我们想监控 Chaos Mesh 组件的更多方面，为逻辑模式和性能数据都丰富指标。我们希望让用户可以在 Grafana 看板里观察 Chaos Mesh 的状态，也让开发者能用时序指标做调试和 profiling。
- 推荐技能：golang、prometheus、grafana
- 导师：[@ZhiqiangZhou](https://github.com/strrl)
- Issue：<https://github.com/chaos-mesh/chaos-mesh/issues/2198>

## KubeVela

#### [*与开发期工具集成，提供一致的体验*](https://mentorship.lfx.linuxfoundation.org/project/15bb5d46-4d54-4a81-a5e4-016450cc780c)

- 描述：用户可以用 KubeVela 做应用交付与管理。在这个项目里，我们希望把 KubeVela 与研发阶段（developing time）集成起来，让开发者在本地开发和生产部署之间获得一致的体验。有多种开发工具，比如 Tilt 或 Nocalhost，它们都能通过支持 KubeVela Application YAML 与 KubeVela 集成。
- 推荐技能：Golang、Kubernetes
- 导师：Jianbo Sun (@wonderflow)
- 上游 issue（URL）：<https://github.com/oam-dev/kubevela/issues/795>

#### [*在 KubeVela 上构建机器学习平台*](https://mentorship.lfx.linuxfoundation.org/project/4ac88eda-21e8-4b15-97dd-1cd3caa045c5)

- 描述：数据科学家需要一个 ML 平台来方便地开发、测试和部署 ML 模型。这个项目里，我们会在 KubeVela 之上设计和构建一个自助式 ML 平台。我们会用 KubeVela 提供高层 workflow 和 API，把部署流水线粘合与简化；也会用云资源来支撑域名路由、监控、健康检查等部署与运维任务。
- 推荐技能：Golang、Kubernetes
- 导师：Hongchao Deng (@hongchaodeng)
- 上游 issue（URL）：<https://github.com/oam-dev/kubevela/issues/2061>

#### [*在 Terraform Controller 中支持远程 Terraform HCL（Git 仓库或 ConfigMap）*](https://mentorship.lfx.linuxfoundation.org/project/1c387c2c-8c17-49e2-82b2-429c012472e6)

- 描述：目前 Terraform Controller 支持内联 HCL，但社区用户通常已经把 Terraform HCL 存在远端（Git 仓库或 ConfigMap）。Terraform Controller 应该支持远程 HCL。
- 推荐技能：Golang、Terraform
- 导师：ZhengXi Zhou (@zzxwill)
- 上游 issue（URL）：<https://github.com/oam-dev/terraform-controller/issues/46>

#### [*在 kubevela 上构建 GitOps 持续部署工具*](https://mentorship.lfx.linuxfoundation.org/project/76c1d526-6369-4094-babf-90cf6af1c187)

- 描述：Kubevela 就像乐高，你可以基于它搭建任何需要的平台。而 GitOps 非常流行且对用户友好。这个项目里，我们会在 kubevela 上构建 GitOps 持续部署工具。
- 推荐技能：Golang、Kubernetes
- 导师：Jian Li (@leejanee)
- 上游 issue（URL）：<https://github.com/oam-dev/kubevela/issues/2062>

## WasmEdge

#### [*支持 WASI-Crypto 提案*](https://mentorship.lfx.linuxfoundation.org/project/2d95e888-ef43-4710-b505-56b3682d5741)

- 描述：在 WasmEdge 提供了实验性 API（WASI Socket）以在 Wasm 中支持 Berkeley Sockets API 之后，WasmEdge 具备了打开新 socket、监听已有 socket、收发数据的新方式。而且，如果能在相关特性上做更多事，比如支持 SSL，那就更好了。要实现这个特性，一种可能的方式是把 OpenSSL 库编译成 Wasm 并作为库链接；但性能可能不好，因为所有计算都在 wasm 层完成。另一种替代方式是把 OpenSSL 库包装成 Wasm 外部函数，例如把 `ssl_connect` 绑定为（import "openssl" "ssl_connect" …）。遗憾的是这并不容易。为了简化工作量，我们决定先实现 WASI-crypto 提案，再用这个提案去实现上面这些事情。
- 推荐技能：C++、Rust
- 导师：Hung-Ying Tai (@hydai)、Shen-Ta Hsieh (@ibmibmibm)
- 上游 issue（URL）：<https://github.com/WasmEdge/WasmEdge/issues/345>

#### [*支持 Wasm-Signature 提案*](https://mentorship.lfx.linuxfoundation.org/project/9101857e-88c7-4fd9-b166-a18cf698003a)

- 描述：Wasm-Signature 提案专门针对 WebAssembly 模块内嵌的数字签名，而不是包/OCI 签名。分发 WebAssembly 模块时，如果能有办法校验就更好了。为达成这个目标，我们选择 Wasm-Signature 提案作为实现标准。有了这个提案，WasmEdge 就能提供签名与验签功能。
- 推荐技能：C++、Rust
- 导师：Hung-Ying Tai (@hydai)、Shen-Ta Hsieh (@ibmibmibm)
- 上游 issue（URL）：<https://github.com/WasmEdge/WasmEdge/issues/344>

#### [*支持 WASI-NN 提案*](https://mentorship.lfx.linuxfoundation.org/project/95074422-1740-4cf8-bcce-917798c3f840)

- 描述：机器学习是当下的热门话题。WasmEdge 已经提供了[一组 TensorFlow host function](https://github.com/second-state/wasmedge_tensorflow_interface)，以便在 WebAssembly 中做 ML 推理。然而这些 TensorFlow host function 是由我们自己定义的，只是 [TensorFlow C API](https://github.com/tensorflow/tensorflow/blob/master/tensorflow/c/c_api.h) 的 Wasm 函数绑定。这时出现了一个标准——[WASI-NN 提案](https://github.com/WebAssembly/wasi-nn)，它提供了一种新的方式来做神经网络推理：使用运行时提供的实现，从而利用宿主原生优化、CPU 多线程，或 GPU、TPU 之类的强力硬件。
- 推荐技能：C++、Rust
- 导师：Hung-Ying Tai (@hydai)、Yi-Ying He (@q82419)
- 上游 issue（URL）：<https://github.com/WasmEdge/WasmEdge/issues/343>

#### [*支持 Wasm-C-API 提案*](https://mentorship.lfx.linuxfoundation.org/project/90e18b5c-0ac5-4b24-aa06-ca7affc4da7e)

- 描述：wasm-c-api 提案为 WASM 运行时提供 C 与 C++ API。尽管 WasmEdge 已经提供了 C API，但实现 wasm-c-api 提案以提供通用的 C/C++ API 是更合适的做法。目前状态是，我们已经在该分支上实现了非运行时的数据结构，接下来需要完成运行时的实现。
- 推荐技能：C++
- 导师：Hung-Ying Tai (@hydai)、Yi-Ying He (@q82419)
- 上游 issue（URL）：<https://github.com/WasmEdge/WasmEdge/issues/306>

## LitmusChaos

#### [*开发带 CI/CD 流水线详情的 E2E 看板，并增强 litmus e2e 网站*](https://mentorship.lfx.linuxfoundation.org/project/6f1497c6-f583-462e-bd67-b3f0bb3df5cb)

- 描述：这个项目旨在构建一个 E2E Web 看板，展示定时和[手动](https://github.com/litmuschaos/litmus-e2e/tree/master/.github/workflows)运行的 CI/CD 流水线详情。它应包含 litmus 所有 backend 与 portal 的流水线，并能方便地切换或新增流水线。目前 e2e 里的流水线是[这些](https://github.com/litmuschaos/litmus-e2e/tree/master/.github/workflows)。
- 推荐技能：Golang、JavaScript、ReactJS
- 导师：Udit Gaurav (@uditgaurav)、Soumya Ghosh Dastidar (@gdsoumya)
- 上游 issue（URL）：<https://github.com/litmuschaos/litmus/issues/3112>

#### [*为 ChaosCenter 开发/增强 E2E 测试用例*](https://mentorship.lfx.linuxfoundation.org/project/8e9537fe-fdea-4f92-941d-e86d2fcb48ba)

- 描述：这个项目旨在为 ChaosCenter 开发/增强 E2E 测试用例。ChaosCenter 是控制 Litmus 周围所有各类混沌活动的单一事实来源。从 ChaosCenter 出发，你可以自由管理 Litmus 的每一个部分，并完全按自己想要的方式塑造工作流。
- 推荐技能：Golang、JavaScript、Kubernetes
- 导师：Vedant Shrotria (@Jonsy13)、Raj Babu Das (@rajdas98)
- 上游 issue（URL）：<https://github.com/litmuschaos/litmus/issues/3114>

## Tremor

#### [*固化并泛化运行时的错误处理代码*](https://mentorship.lfx.linuxfoundation.org/project/8e429646-09ee-4579-8ed8-0acae0a53d9c)

- 描述：运行时的错误处理代码来自很久以前——那时 Rust 还年轻，我们也更天真。因此在很多地方，它是长出来的而不是设计出来的。凭借过去三年的知识和代码库的稳定，现在是打磨它、让错误成为令人愉快的用户体验的好时机。
- 推荐技能：rust
- 导师：[@Matthias Wahl](https://github.com/mfelsche)、[@Heinz Gies](https://github.com/Licenser)、[@Darach Ennis](https://github.com/darach)
- Issue：<https://github.com/tremor-rs/tremor-runtime/issues/1175>

#### [*AWS（S3）connector*](https://mentorship.lfx.linuxfoundation.org/project/e2496a2f-3068-4f1f-b22a-850f1081d126)

- 描述：Tremor 支持连接多种其它系统，但云世界里最广泛的 API 之一（S3）还不支持。这是一个出彩并为众多用户带来价值的机会。
- 推荐技能：rust
- 导师：[@Matthias Wahl](https://github.com/mfelsche)、[@Heinz Gies](https://github.com/Licenser)、[@Darach Ennis](https://github.com/darach)
- Issue：<https://github.com/tremor-rs/tremor-runtime/issues/1176>

## Thanos

#### [*为 Thanos Store 的 caching bucket 增加 groupcache 后端（并加以改进）*](https://mentorship.lfx.linuxfoundation.org/project/ea9d68a3-7201-4395-a6bc-66ccd939f9ee)

- 描述：这个项目是为 caching bucket 实现 [groupcache](https://github.com/golang/groupcache) 后端。caching bucket 是对远端对象存储请求做缓存的一套通用机制。目前所有其它缓存机制都受[缓存击穿（cache stampede）](https://en.wikipedia.org/wiki/Cache_stampede)问题困扰，且无法用它们「正确」解决这个问题。groupcache 就是为此而来。已经有人做了一些[前期工作](https://github.com/GiedriusS/thanos/commit/d269ce25b744b02c6d4d99f0e2e72af812e45f37)，所以你有可以接着做的基础。groupcache 在一次性获取多个 key 方面也需要一些改进，以进一步提升性能。最终你的工作不仅会让 Thanos 更快，还会让它更省钱，因为对远端对象存储的请求会更少。
- 推荐技能：Go
- 导师：Giedrius Statkevičius (@GiedriusS)、Prem Saraswat (@onprem)
- 上游 issue（URL）：<https://github.com/thanos-io/thanos/issues/2962>

#### [*把 Thanos 迁移到新的 Protocol Buffers v2 API*](https://mentorship.lfx.linuxfoundation.org/project/32c7f43b-b580-4236-bc8f-dd934a6ea940)

- 描述：这个项目是关于更新并优化 Thanos 项目内部通信所用的 [protocol buffers](https://developers.google.com/protocol-buffers) 实现。Thanos 严重依赖 gRPC 和 protocol buffers 在其众多组件之间通信，而随着[新的 Protocol Buffers Golang API 发布](https://blog.golang.org/protobuf-apiv2)以及旧 API 被废弃，Thanos 应该跟上这次更新以享受生态改进。作为项目的一部分，Thanos 使用的 protocol buffers 生成器会迁移到支持新 API 的版本，并带来其它改进，比如减少内存分配。这个项目会让 Thanos 更快，并确保我们跟上最新库。
- 推荐技能：Go、protocol buffers
- 导师：Lucas Servén Marín (@squat)、Kemal Akkoyun (@kakkoyun)、Giedrius Statkevičius (@GiedriusS)
- 上游 issue（URL）：<https://github.com/thanos-io/thanos/issues/4557>

#### [*增加用于跟踪 compaction 和 downsampling 进度的指标*](https://mentorship.lfx.linuxfoundation.org/project/4c06915e-8e72-4321-95c5-ed0ee9428a32)

- 描述：这个项目是改进 Thanos compactor 组件的可观测性，帮助用户跟踪当前进度。Thanos compactor 通常要处理大型 TSDB block 来做 compaction 和 downsampling。数据量大时，完成 compaction 或 downsampling 需要很长时间。现在用户只能手动查看 bucket UI 来判断工作是否完成。更好的做法是提供更细粒度的方式来告知 compaction 与 downsampling 的进度。我们可以加一些指标来跟踪这项工作，甚至把统计信息集成进 UI。
- 推荐技能：Go
- 导师：Ben Ye (@yeya24)
- 上游 issue（URL）：
  - <https://github.com/thanos-io/thanos/issues/3985>
  - <https://github.com/thanos-io/thanos/issues/3478>

## etcd

#### [*Etcd.io 文档/SEO 改进计划（续）*](https://mentorship.lfx.linuxfoundation.org/project/45d3c78d-79bd-4bdf-9fb2-1d136aee2367)

- 描述：这个项目是 [etcd.io 网站](https://etcd.io/)文档改进工作的延续。主要文档的迁移、SEO、站点外观与体验已经完成，但仍有更多工作要做，以实现已提出的新信息架构（IA）。这包括与导师和项目维护者合作撰写新页面、改写现有页面，以及写博客文章。
- 推荐技能：
  - 技术写作
  - 文档
  - 英语
  - git/GitHub
  - 一些网页设计与编码能力可能有帮助，但不是必需的。
- 导师：
  - 主导师
    - [Nate Waddington](https://github.com/nate-double-u)
    - [Celeste Horgan](https://github.com/celestehorgan)
  - 辅助
    - [Josh Berkus](https://github.com/jberkus)
    - [Sahdev Zala](https://github.com/spzala)
- 上游 issue（URL）：
  - [Etcd.io Docs/SEO Improvement Plan](https://github.com/etcd-io/website/issues/65)
  - [New IA implementation](https://github.com/etcd-io/website/issues/267)

## Buildpacks

#### [*把 Builder 实现更新到 0.1 Builder Spec*](https://mentorship.lfx.linuxfoundation.org/project/98f6b50e-d097-42ca-b42f-3f51e6f91f0b)

- 描述：在 Cloud Native Buildpacks 中，[Builder](https://buildpacks.io/docs/concepts/components/builder/) 是以 OCI 镜像形式分发的、作为应用构建完整上下文的产物。它们因需要而出现，如今已成长为必须被规范化的核心概念。作为这个项目的一部分，你会帮我们对 [pack](https://github.com/buildpacks/pack) 做必要改动以符合该规范，同时*最终定稿*规范本身。做这些改动时必须考虑现有实现，以免无意中破坏任何人的既有工作流。
- 推荐技能：Go、OCI 容器
- 导师：Javier Romero (@jromero)
- 上游 issue（URL）：<https://github.com/buildpacks/pack/issues/945>

#### [*特性对比页面的网页改版*](https://mentorship.lfx.linuxfoundation.org/project/386ea576-b9a6-4fad-b76d-f954daefbf1f)

- 描述：Cloud Native Buildpacks 是一套规范和工具集，帮你把源代码转换成 OCI 镜像。听起来耳熟？也许你听说过 Docker、Source-2-Image、Kaniko 等等。你并不孤单。这个项目的目标是重构现有的[「features」页面](https://buildpacks.io/features/#comparison)，提供更易理解的、与其它类似方案的横向对比。通过这个项目，你会研究每个替代方案、了解它们如何比较，并力求以易于消化的形式把信息呈现给用户。这包括设计并实现更好的格式，把各项目及其特性并排对比。
- 推荐技能：OCI 容器、JavaScript、CSS、HTML、设计
- 导师：Javier Romero (@jromero)
- 上游 issue（URL）：<https://github.com/buildpacks/docs/issues/389>

## OpenEBS

#### [*一个 Kubernetes Operator：清理失败 StatefulSet 副本遗留的陈旧 PV*](https://mentorship.lfx.linuxfoundation.org/project/927caaff-2278-4c56-92f5-4b22d0e2c24f)

- 描述：在临时节点（Ephemeral Node）上使用 StatefulSet 配合 Local Volume 时，一旦节点被移出集群，StatefulSet 的 Pod 会卡在 pending 状态。这种情况下需要手工操作：确认节点已移出集群、删除 PV 和 PVC、删除失败的 StatefulSet 副本，才能触发在新节点上用新的 PVC/PV 重建副本。这个增强需求是构建一个由配置驱动的通用 Operator，把手工步骤自动化。
- 推荐技能：Go、Kubernetes、StatefulSet、Local Volume、OpenEBS
- 导师：Kiran Mova (@kmova)、Amit Kumar Das (@AmitKumarDas)
- 上游 issue（URL）：<https://github.com/openebs/dynamic-localpv-provisioner/issues/87>

#### [*为 OpenEBS CLI 增加升级 Jiva Volume 的子命令*](https://mentorship.lfx.linuxfoundation.org/project/64e3add3-060b-4ffa-9408-1289e2f2fdc5)

- 描述：升级 OpenEBS 控制面之后，用户/管理员需要启动一个 Kubernetes Job 来升级 Jiva Volume。这个增强需求是改进现有的 OpenEBS CLI `jiva` 子命令，帮用户拿到创建 Kubernetes Job 所需的信息，并新增一个能自动启动升级 job 的子命令。
- 推荐技能：Go、Kubernetes、OpenEBS
- 导师：Kiran Mova (@kmova)、Harsh Vardhan (@vharsh)
- 上游 issue（URL）：<https://github.com/openebs/openebsctl/issues/81>

> 💡 **译注**：LFX 的实习岗位是**项目制**而非「进某个公司」——mentor 来自项目维护团队，产出直接进 upstream 仓库，报酬由 Linux Foundation 侧发放。因此申请时最有说服力的材料不是简历，而是你在对应 repo 里已经提过的 issue 或 PR：30 个题目都附了 upstream issue 链接，先去那条 issue 下读懂上下文再提交申请，命中率会高得多。

---

## 总结

- **这是一次「按技能选项目」的招募**：Go 是通用门票，C++/Rust 对应 WasmEdge 四个题，纯文档能力对应 etcd，前端能力对应 Litmus 的 E2E 看板与 Buildpacks 的对比页改版。
- **时间点很硬**：8 月 22 日截止申请、8 月 31 日前出结果、9 月开工、为期三个月全职。公告类内容有保质期，看到时务必核对原文链接里的最新状态。
- **题目含金量差异很大**：Thanos 的 groupcache 后端、Vitess 的 SQL parser 扩展、kubetest2 迁移都是能长期留在上游的基础设施类工作；相对地，文档与看板类题目上手快、竞争也可能更激烈。
- **每个题目都挂了 upstream issue**，这是最值得利用的信息——issue 里的讨论就是题目的真实边界和验收标准，比描述文字更准。
- **别把「推荐技能」当成硬门槛**：它写的是 mentor 期望的起点，而不是筛选条件；缺哪块就先去对应 repo 补几个 PR 证明。
- 一句话：想进 CNCF 项目，LFX 是路径最短的入口之一，但前提是你在截止日期之前动手，而不是之后。
