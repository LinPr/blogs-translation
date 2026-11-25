# CNCF 对开源项目做模糊测试：为了安全与可靠性

> 原文标题：CNCF fuzzing open source projects for security and reliability
> 原文链接：https://www.cncf.io/blog/2023/04/18/cncf-fuzzing-open-source-projects-for-security-and-reliability/
> 发布日期：2023-04-18
> 原文作者：Chris Aniszczyk、Adam Korczynski、David Korczynski

---

## 核心要点

- 自 2022 年 6 月以来，CNCF 为各项目新增约 **100 个 fuzzer**，并把模糊测试接入 Cilium、Cluster API、Crossplane、Notary、Knative 和 Dapr。
- 截至 2023 年 3 月，已有 **24 个 CNCF 项目**接入 OSS-Fuzz，包括 Kubernetes、Envoy、Istio、Prometheus、etcd、Helm、FluxCD 等。
- CNCF 项目目前约有 **110 个 Go 原生 fuzzer**，因为 Go 原生模糊测试大幅降低了编写 fuzz driver 的门槛。
- OSS-Fuzz 累计报告并验证 **200 个 issue**；只看总报告数，2022 年 2 月至 2023 年 3 月间从约 **1200 增至 2000**。
- 剔除 Envoy、Fluent Bit、Istio 三个内存不安全的大项目后，验证通过的 issue 数从约 **150 增至 500**。
- 已产出多个 CVE：Helm 四个（CVE-2022-36055、CVE-2022-23524、CVE-2022-23526、CVE-2022-23525）、Notary 的 CVE-2023-25656、containerd 的 CVE-2023-25153、Crossplane 的两个、FluxCD 的 CVE-2022-36049。

## 导读

这篇是 CNCF 模糊测试工作的年度复盘：先对照 2022 年 6 月那篇博客定下的两个目标（扩大 fuzzer 数量并接入更多项目、通过提高维护者参与度让这件事可持续），再给出数据与个案。最值得读的是后半部分——Helm、Notary、containerd、Crossplane、FluxCD 五个项目各有一个由 fuzzer 挖出的真实漏洞，从代码层面解释了「模糊测试到底能发现什么类型的 bug」。结论也很直接：这批漏洞几乎全是拒绝服务型的内存耗尽，根因都落在「解析不可信输入」的那一层。

---

## 引言

在这篇博客中，我们将概述 CNCF 项目模糊测试（fuzzing）的现状。

我们曾在 2022 年 6 月就此发布过一篇博客，题为 [Improving Security by Fuzzing the CNCF landscape](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/)。本文会重点介绍自那以后我们做的工作，并给出未来的计划。过去一年的努力与我们当时设定的目标密切相关，因此本文也是对当初目标及达成情况的一次回顾。

模糊测试是 CNCF 为保障 CNCF 生态安全所采取的若干步骤之一。模糊测试工作与我们的[安全审计](https://www.cncf.io/blog/2023/03/13/an-overview-of-the-cncf-and-ostif-impact-report-for-the-second-half-of-2022-and-early-2023/)工作是正交的两条线。模糊测试是软件开发者应当用来确保软件安全性与可靠性的一种技术。它是一种已被验证的发现软件缺陷的方法，其好处在于与开发者的工作流紧密相关——它和测试很像。模糊测试的另一个优势是有一个庞大的社区在持续改进和扩展围绕它的基础设施。这也是 CNCF 专注于把项目接入 [OSS-Fuzz](https://github.com/google/oss-fuzz) 模糊测试基础设施的原因：那是一项通过模糊测试持续分析项目的免费服务。

下图示意这条闭环如何运转：

{{< figure src="/images/posts/cncf/377-cncf-fuzzing-open-source-projects-for-security-and-reliability/01-fuzzing-loop.svg"
    caption="OSS-Fuzz 的持续模糊测试闭环：fuzzer 与项目代码同仓维护，崩溃自动进入 issue 跟踪，修复合并后再次运行即为回归验证。" >}}

## 2022 与 2023 年：改善 CNCF 模糊测试的现状

在 2022 年 6 月的 CNCF 博客 [Improving Security by Fuzzing the CNCF landscape](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/) 中，我们为未来列出了两个主要目标：

1. 扩展现有的测试装置，纳入更多 fuzzer，同时把更多项目接入 OSS-Fuzz。
2. 通过提高维护者的参与度，改善模糊测试工作的可持续性。

下面我们更具体地说明为达成这些目标所做的工作：

**目标 1：扩展现有测试装置以纳入更多 fuzzer，并把更多项目接入 OSS-Fuzz**

关于第一个目标，自 2022 年 6 月以来，我们为多个 CNCF 项目的模糊测试套件新增了约 100 个 fuzzer，并把模糊测试接入了 Cilium、Cluster-API、Crossplane、Notary、Knative 和 Dapr。同时，我们也扩展了许多现有 CNCF 项目的模糊测试套件。这意味着，截至本文撰写时，以下 CNCF 项目（按字母序）都已接入 OSS-Fuzz：

- Argo
- Cilium
- Containerd
- Cri-o
- Cluster API
- CoreDNS
- Crossplane
- Dapr
- Distribution
- Envoy Proxy
- Etcd
- Fluent-bit
- FluxCD
- Helm
- Istio
- Knative
- Kubernetes
- KubeEdge
- Linkerd
- Linkerd2-proxy
- Notary
- Prometheus
- RunC
- Vitess

**目标 2：通过提高维护者参与度与教育投入，改善模糊测试工作的可持续性**

关于第二个目标，我们做了几方面工作。相比第一个目标，这个目标更偏定性，因为每个项目对于如何管理自己的软件开发都有一套独特的偏好。我们采取的措施包括：

**Go 原生模糊测试**：用 Go 原生模糊测试（<https://go.dev/security/fuzz/>）为项目编写 fuzzer，并确保它们能在 OSS-Fuzz 上运行。相比 Go 原生模糊测试出现之前的状态，它让开发者编写 fuzz driver 容易得多。OSS-Fuzz 支持 Go 原生模糊测试，这意味着开发者可以在自己熟悉的开发环境里编写 fuzzer，同时仍能指望它们在云上持续运行。这对开发者直观地管理 fuzzer 产生了积极影响。事实上，CNCF 项目目前大约有 110 个 Go 原生 fuzzer。

> 💡 **译注**：为什么「用 Go 原生方式写 fuzzer」这件事值得单列一段？因为模糊测试长期有个隐性成本：fuzz driver 要用 C/C++ 的 libFuzzer 接口写，Go 项目得额外维护一层 `cgo` 桥接代码，而且这套代码往往放在独立仓库里，与业务代码分离，改动一次就漂移一次。Go 1.18 起 `testing.F` 让 fuzz 目标变成普通测试文件的一部分，于是 fuzzer 可以与它所测的函数一起 review、一起重构——「可持续性」的真正含义是维护成本，而不是技术先进程度。

**社区参与**：让模糊测试成为 CNCF 项目开发中一等公民的关键一环，是促进知识分享与经验公开交流。自 2022 年 6 月以来，已有多场公开演讲等活动宣传模糊测试对 CNCF 项目的价值，包括：

- [Finding Bugs and Vulnerabilities Automatically, KubeCon North America, 2022](https://www.youtube.com/watch?v=DSJePjhBN5E)
- [Fuzzing the CNCF Landscape, Cloud Native SecurityCon Europe, 2022](https://www.youtube.com/watch?v=zIyIZxAZLzo)
- [Security Fluent Bit by Way of Fuzzing, Fluent Con Europe, 2022](https://www.youtube.com/watch?v=Yp6IClswWQ)
- [Fuzz Testing of Envoy, EnvoyCon North America, 2022](https://www.youtube.com/watch?v=s-wXKdSIKZo)
- [Getting More Confident with Your Security Helper Libraries, Cloud Native SecurityCon North America, 2022](https://www.youtube.com/watch?v=2xT40DLGjMU)

**与维护者紧密合作**：把维护者纳入模糊测试过程是我们目标的关键部分。我们采取的行动之一，是按照维护者期望的方式，把 fuzzer 从我们专用的模糊测试仓库迁移到上游仓库。我们也通过维护者偏好的沟通渠道保持密切交流，尽我们所能协助与模糊测试相关的任务。

**协助相关但非模糊测试的任务**：协助相关但并非模糊测试本身的任务。例如，当 fuzzer 在 Crossplane 中发现[一个安全漏洞](https://github.com/crossplane/crossplane/security/advisories/GHSA-v829-x6hh-cqfq)时，维护者认为建立一套上报安全漏洞的流程很重要。这促使 Crossplane 维护者实施了一项安全策略，用于今后的安全报告 <https://github.com/crossplane/crossplane/security/policy>。Crossplane 安全团队有机会在 fuzzer 发现的问题上检验这套新策略。

**KubeCon 上的模糊测试展位**

CNCF 在 KubeCon North America 2022 的项目区安排了一个专门聚焦 CNCF 模糊测试工作的展位。这个展位的目的是与维护者谈模糊测试、回答问题，并整体上宣传模糊测试的价值。整个会议期间，展位上有两位模糊测试专家，回答来访者的问题、做演示并与维护者交流。

## CNCF 项目模糊测试的成果

本节将介绍以 issue 形式体现的模糊测试成果的洞察与细节。

### 从 issue 看整体情况

从整体上看，我们可以通过查询 OSS-Fuzz 的 bug tracker 来了解模糊测试的结果。这个 tracker 会报告 OSS-Fuzz 发现的所有 issue，其中也包括可能与安全无关的问题，例如错误的 fuzzer 导致的误报、可靠性 bug 而非安全 bug，以及因 fuzzer 过度近似而产生的 bug。

统计上，接入 OSS-Fuzz 的 CNCF 项目中被 OSS-Fuzz 报告并处理的 bug 情况如下。*Verified* 标记表示该 issue 由 OSS-Fuzz 报告，随后 OSS-Fuzz 通知该问题已修复。这些数据通过搜索 Monorail 中所有 CNCF 项目得到，可用[这个查询](https://bugs.chromium.org/p/oss-fuzz/issues/list?groupby=status&mode=chart&q=proj%3Dargo%2Ccilium%2Ccontainerd%2Ccri-o%2Ckubernetes-cluster-api%2Ccoredns%2Ccrossplane%2Cdapr%2Cdistribution%2Cetcd%2Cfluxcd%2Chelm%2Cknative%2Ckubernetes%2Ckubeedge%2Clinkerd%2Clinkerd2-proxy%2Cnotary%2Cprometheus%2Crunc%2Cvitess%2Cenvoy%2Cfluent-bit%2Cistio&can=1&start-date=2022-02-01&end-date=2023-03-21)复现。

截至 2023 年 3 月，共有 200 个 issue 被报告并验证通过；而在 2022 年 2 月至 2023 年 3 月之间，总数从约 1200 增至 2000。

部分规模较大的项目与内存不安全的项目在上述 issue 中占了很大比例。把 *Envoy、Fluent Bit* 和 *Istio* 从查询中剔除后，得到的结果如下：

2022 年 2 月至 2023 年 3 月间，被报告并随后验证的 issue 数从约 150 增至 500。上述数据可用[这个查询](https://bugs.chromium.org/p/oss-fuzz/issues/list?groupby=status&mode=chart&q=proj%3Dargo%2Ccilium%2Ccontainerd%2Ccri-o%2Ckubernetes-cluster-api%2Ccoredns%2Ccrossplane%2Cdapr%2Cdistribution%2Cetcd%2Cfluxcd%2Chelm%2Cknative%2Ckubernetes%2Ckubeedge%2Clinkerd%2Clinkerd2-proxy%2Cnotary%2Cprometheus%2Crunc%2Cvitess&can=1&start-date=2022-02-01&end-date=2023-03-21)得到。

从宏观层面了解 bug 可以掌握数量规模。需要说明的是，几乎每一个这样的 issue 都需要有人投入精力做 triage。如果没有众多项目维护者的支持，这是不可能做到的。

### 对 issue 的详细剖析

上面的宏观概览缺少关于 bug 究竟是什么的洞察。为了更好地理解具体层面的问题以及它们在代码中如何表现，我们挑选了一组 issue，从代码层面给出简要的技术描述。

**Helm**

Helm 的模糊测试审计（[报告](https://github.com/helm/community/blob/main/security-audit/FUZZING_AUDIT_2022.pdf)）发现了若干安全与可靠性问题，其中 4 个被分配了 CVE。

**Helm，CVE-2022-36055，通过字符串值解析造成拒绝服务（1）**

这是 Helm 的 strvals 解析器中发现的第一个漏洞。该解析器接收单个字符串作为参数，返回 `map[string]interface{}`。strvals 解析器的一个使用场景是用户在 Helm 客户端上设置 `--set` 或 `--set-string` 标志时。fuzzer 能够构造出一个字符串，当它被传入 Helm 的 strvals 解析器时，会以不可恢复的 out-of-memory panic 让 Helm 崩溃。

Github advisory：<https://github.com/helm/helm/security/advisories/GHSA-7hfp-qfw3-5jxh>

**Helm，CVE-2022-23524，通过字符串值解析造成拒绝服务（2）**

这是 Helm 的 strvals 解析器 fuzzer 发现的第二个漏洞。与第一个漏洞类似，fuzzer 能够构造出使 Helm 以不可恢复的 out-of-memory panic 崩溃的字符串。

Github Advisory：<https://github.com/helm/helm/security/advisories/GHSA-6rx9-889q-vv2r>

**Helm，CVE-2022-23526，通过 schema 文件造成拒绝服务**

Helm 的 chartutil 包实现了加载 JSON schema 校验文件的功能。当 Helm 渲染 chart 时，会依据已加载的 schema 文件校验 chart 的字段。有 fuzzer 能够构造出一个 schema 文件，当它被 Helm 的 chartutil schema 文件加载器加载时会让 Helm 崩溃。该崩溃不可恢复，而且由于这个 API 属于 Helm SDK（必须接受不可信输入），该问题被认定为安全漏洞。

Github advisory：<https://github.com/helm/helm/security/advisories/GHSA-67fx-wx78-jx33>

**Helm，CVE-2022-23525，通过仓库索引文件造成拒绝服务**

Helm chart 仓库是一个 HTTP 服务器，其中包含打包的 chart 以及一个索引文件 index.yaml，后者是该仓库中所有 chart 的索引。Helm SDK 有一个 API 用于解析仓库索引文件，以便更轻松地管理其中的值。Helm 的一个 fuzzer 能够构造出恶意的 index.yaml 文件，使 Helm 以不可恢复的 panic 崩溃。

Github advisory：<https://github.com/helm/helm/security/advisories/GHSA-53c4-hhmh-vw5q>

**Notary**

Notary 的模糊测试审计在 <https://github.com/notaryproject/notation-go> 中发现了一个漏洞。该库基于 Notary v2 标准，提供对 OCI 工件进行签名、验证、推送与拉取的一组库。

该漏洞发现于 notation-go 的签名验证 API，即 https://github.com/notaryproject/notation-go.Verify()。fuzzer 能够构造恶意的 trustpolicy，导致 notation-go 的一个依赖项分配过多内存，从而以不可恢复的 out-of-memory panic 造成拒绝服务。该问题被分配 **CVE-2023-25656**。

Github advisory：[https://github.com/notaryproject/notation-go/security/advisories/GHSA-87x9-7grx-m28v](https://github.com/notaryproject/notation-go/security/advisories/GHSA-87x9-7grx-m28v)

**containerd**

containerd 实现了一套用于导入 OCI 镜像的 API，模糊测试在 containerd 的 OCI 镜像导入器中发现了一个漏洞：镜像中经过恶意构造的文件会耗尽机器内存，造成拒绝服务。**该问题被分配 CVE-2023-25153**。

Github advisory：<https://github.com/containerd/containerd/security/advisories/GHSA-259w-8hf6-59c2>

**Crossplane**

模糊测试在 Crossplane-runtime 中发现了一个漏洞，允许用户直接控制 Crossplane-runtime 分配的内存。Crossplane-runtime 项目是一组用于编写 Crossplane 控制器的库。当用户可以控制 Paved 对象的 `SetValue()` 的取值时，该漏洞就会被触发。有漏洞的代码被 Crossplane 项目使用，因此两个项目因同一根因而都存在漏洞，共分配了两个 CVE：**CVE-2023-28494** 和 **CVE-2023-27483**。

Github advisories：

1. <https://github.com/crossplane/crossplane/security/advisories/GHSA-v829-x6hh-cqfq>
2. <https://github.com/crossplane/crossplane-runtime/security/advisories/GHSA-vfvj-3m3g-m532>

**FluxCD**

模糊测试在 FluxCD 的 flux2 项目（<https://github.com/fluxcd/flux2>）中发现了一个高危漏洞。该漏洞的根因与模糊测试发现的某个 Helm 漏洞相同，Helm 与 Flux 团队合作完成了问题的 triage 与缓解。该问题由一个针对 Flux 的 helm controller 的 fuzzer 发现，这个 fuzzer 连续运行了约 6 个月才找到崩溃——这恰好说明了模糊测试中「持续性」的重要性。

该漏洞被分配 **CVE-2022-36049**。

Github advisory：<https://github.com/fluxcd/flux2/security/advisories/GHSA-p2g7-xwvr-rrw3>。

## 未来工作与展望

我们期待继续通过模糊测试支持 CNCF 项目。总体而言，我们维持去年的两个目标：

1. 扩展现有的测试装置以纳入更多 fuzzer，并把更多项目接入 OSS-Fuzz。
2. 通过提高维护者参与度，改善模糊测试工作的可持续性。

这两个目标都还有更多工作要做，我们预计未来 12 个月的推进过程会与过去 12 个月有很多相似之处。

除此之外，我们新增了一组目标：

3. 改进自定义 sanitizer 的使用。我们在代码覆盖率方面有大量数据，也有大量可触发代码路径的输入。一个选择是检查我们还能验证哪些额外的安全不变量（invariant）。

4. 通过 [Fuzz Introspector](https://github.com/ossf/fuzz-introspector) 增加内省能力，以此衡量 CNCF 项目被模糊测试覆盖的程度，从而找出可能缺失的空白与机会。

今年我们还会在 Kubecon North America 设置模糊测试展位，期待你的到来！

如果你想参与，请查看 <https://github.com/cncf/cncf-fuzzing/> 仓库。

---

## 总结

- 这套工作的组织方式值得借鉴：CNCF 不自己运营 fuzzing 集群，而是把项目接进 OSS-Fuzz，把 fuzzer 移进上游仓库——基础设施与代码归属分开，前者集中化，后者跟着项目和维护者走。
- 数据要看分母：200 个已验证 issue 与从 1200 涨到 2000 的总报告数不是同一件事，后者包含误报、可靠性 bug 和过度近似产生的噪声，真正需要人判断的是 triage 环节。
- 剔除 Envoy、Fluent Bit、Istio 后曲线明显下移，原因是这三个项目用 C/C++ 编写、内存不安全，而 OOM 与内存破坏类缺陷在模糊测试中占比最高；这不是说它们质量差，而是语言与攻击面决定的。
- 五个个案指向同一个根因类别：**解析不可信输入时的资源分配没有上界**（strvals 字符串、JSON schema、index.yaml、trustpolicy、OCI 镜像层）。这也解释了为什么修复方式几乎都是加限制。
- FluxCD 的 helm controller fuzzer 运行约 6 个月才命中崩溃，说明覆盖率达到之后仍需时间积累——模糊测试的收益是长期的，不适合当作一次性验收手段。
- 下一阶段的两条新目标是「更深的检查」与「更好的度量」：自定义 sanitizer 用于检查内存安全之外的不变量，Fuzz Introspector 用于回答「哪些代码还没被 fuzz 到」。

