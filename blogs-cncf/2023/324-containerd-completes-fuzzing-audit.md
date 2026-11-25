# containerd 完成模糊测试审计

> 原文标题：containerd completes fuzzing audit
> 原文链接：https://www.cncf.io/blog/2023/03/02/containerd-completes-fuzzing-audit/
> 发布日期：2023-03-02

---

## 核心要点

- containerd 完成了一轮覆盖 **28 个 fuzzer** 的模糊测试审计，由 Ada Logics 在 2021–2022 年执行，范围包括 CRI 端点、元数据镜像处理、镜像导入、归档 diff、内容存储、流解压与过滤器解析。
- 审计期间 **OSS-Fuzz 累计跑了近 40,000 核·小时**的模糊测试，语料同时被带入每个 PR 的 CI，让新提交在合入前就接受数百至数千小时语料积累的检验。
- 共发现 **4 个唯一问题**：3 个在 containerd 自身、1 个在第三方依赖；其中 OCI 镜像导入路径上的缺陷可被恶意镜像触发节点 DoS，编号 **CVE-2023-25153**，已在 containerd **1.5.18 / 1.6.18** 修复。
- 28 个 fuzzer 只挖出 4 个问题，作者把这一「低产出」视为 containerd 代码库写得规范、维护得当的正面证据。
- fuzzer 同时存在 go-fuzz harness 与 Go 原生 fuzzing harness 两种形态，审计第二阶段已把它们从 `cncf-fuzzing` 仓库迁入 containerd 上游主仓库。

## 导读

这不是一篇讲「怎么用 containerd」的文章，而是一份安全审计的结果复盘：审计方如何在两年里给一个已毕业的 CNCF 项目补上 28 个 fuzzer、基础设施（OSS-Fuzz + CI）怎样承载这些 fuzzer，以及最终只捞出 4 个 bug 意味着什么。对读者最有价值的两个判断是——为什么「fuzzer 多、发现少」反而是好消息；以及像 CVE-2023-25153 这种只在导入镜像时才触发的 DoS，为什么常规单元测试很难覆盖。文末还给出了一份可以直接照抄的 Go fuzzing 工程实践：用 go-fuzz-headers 把随机字节流翻译成结构化 protobuf 请求。

---

containerd 项目很高兴地宣布，一轮全面的模糊测试审计已经完成。这次审计新增了 28 个 fuzzer，覆盖容器运行时相当大范围的功能。审计过程中，在 OCI 镜像导入器里[发现了一个漏洞](https://github.com/containerd/containerd/security/advisories/GHSA-259w-8hf6-59c2)。

本次审计是 CNCF [一项更大计划](https://www.cncf.io/blog/2022/06/28/improving-security-by-fuzzing-the-cncf-landscape/)的一部分：通过模糊测试来改善云原生生态整体的安全状况。审计由 [Ada Logics](https://adalogics.com/) 在 2021 至 2022 年间执行。Ada Logics 团队感谢有机会帮助改善 containerd 的安全状况，并且对「建了这么多 fuzzer、却只发现这么少问题」这一结果印象深刻——这印证了 containerd 项目的代码库写得规范、维护得当。

containerd 审计的完整结果在这里：<https://containerd.io/img/ADA-fuzzing-audit-21-22.pdf>

## containerd

从高层看，容器运行时是一个生命周期管理器：它在提供了容器隔离原语的 Linux 之上，创建、运行并管理容器化进程的状态。容器运行时一般分为两类：

1. 低级（low-level）容器运行时
2. 高级（high-level）容器运行时

一般来说，低级容器运行时负责抽象 Linux 的容器原语；高级容器运行时负责容器镜像管理，并与低级运行时配合管理状态和生命周期操作。

containerd 是一个高级容器运行时，强调简单、健壮和可移植。它 2014 年在 Docker 内部启动，用来管理 Docker engine 的低级运行时。在大多数场景下，低级引擎是 OCI 的 runc 实现，但 [containerd-shim](https://github.com/containerd/containerd/tree/8cb00f45c973b017f403d05d4d208ab2971ff335/runtime/v2) 提供了一种简便方式，把 runc 替换成其他低级隔离技术，比如 micro VM。containerd 于 2017 年捐赠给 CNCF，受到社区热烈欢迎；此后两年间，为项目贡献代码的公司数量从 53 家增长到 136 家，增幅 157%。containerd 于 2019 年从 CNCF 毕业。

containerd 实现了一个长期驻留的守护进程，监听启动、停止容器以及上报容器状态的请求。它还管理镜像传输操作——例如向符合 OCI 规范的容器镜像仓库拉取和推送镜像——并处理 task、label、annotation 等资源的元数据操作。containerd 同时实现了 [Kubernetes Container Runtime Interface](https://kubernetes.io/docs/concepts/architecture/cri/)（CRI），被广泛用作 Kubernetes 部署中的底层运行时。

## 模糊测试

模糊测试（fuzzing）是一种为发现软件缺陷而做的测试技术。要用模糊测试来测你的软件，需要两样东西：

1. 一个模糊测试引擎（fuzzing engine）
2. 一个测试 harness

模糊测试引擎负责生成测试用例，并把它交给测试 harness 使用；harness 的职责则是把这个测试用例送入它要测试的 API。containerd 用 Go 实现，最初的 fuzzer 使用 [go-fuzz 引擎](https://github.com/dvyukov/go-fuzz)，那是当时最成熟的引擎。审计期间，Go 发布了[原生模糊测试引擎](https://go.dev/security/fuzz/)，社区于是开始用这个引擎写新的 fuzzer，同时也把已有的 go-fuzz harness 迁移过去。结果是，containerd 的 fuzzer 既有 go-fuzz harness 形态，也有原生 Go harness 形态。

下图就是这三个角色的关系——真正决定覆盖面的是 harness 如何把引擎吐出的字节流翻译成有意义的请求：

{{< figure src="/images/posts/cncf/324-containerd-completes-fuzzing-audit/01-fuzz-pipeline.svg"
    caption="模糊测试链路：引擎只负责变异字节流，harness 把字节流填进 protobuf 请求，被测 API 才是真正触发缺陷的地方。" >}}

模糊测试是发现软件缺陷的宝贵手段。在 Go 里，它能覆盖的缺陷包括 nil 解引用、越界 panic、下标越界 panic、内存不足 panic，以及逻辑错误。

> 💡 **译注**：这里的关键不是「随机输入」本身，而是 harness 的质量。单纯把随机字节丢进一个只做 `len(b) > 0` 检查的函数，覆盖率几乎为零；把随机字节解释成 `CreateContainerRequest` 这样的结构化对象，才能让每个字段都被探索到。后面 go-fuzz-headers 那段代码正是这个思路的落地。

## 给 containerd 做模糊测试

审计分两个阶段推进。第一阶段，审计人员编写 fuzzer，提高 containerd 代码库的测试覆盖率。这一步他们先把 fuzzer 加到 CNCF 专门的模糊测试仓库：<https://github.com/cncf/cncf-fuzzing>。审计人员一共写了 28 个 fuzzer，覆盖 containerd 大量功能，包括：

- containerd 的 CRI 端点
- 元数据中的镜像处理
- 镜像导入
- 归档 diff
- 内容存储（content store）处理
- 流式解压
- 过滤器解析

第二阶段，containerd 的 maintainer 把这些 fuzzer 从 cncf-fuzzing 迁移到上游的 <https://github.com/containerd/containerd>，现在它们就在那里。在整个审计过程中，[OSS-Fuzz](https://github.com/google/oss-fuzz) 持续对 containerd 最新的 master 分支运行这些 fuzzer。OSS-Fuzz 是 Google 面向关键开源项目提供的服务，它会用大量硬件资源跑这些 fuzzer，让它们可以跑在数千个核上。审计结束时，OSS-Fuzz 累计运行的 fuzzer 时长接近 40,000 小时。

此外，这些 fuzzer 也会在 PR 的 CI 中运行，并复用来自 OSS-Fuzz 的语料——这使得新的 PR 能直接用数百乃至数千小时模糊测试积累下来的语料来测试。在 CI 中做模糊测试，是「在缺陷合入代码库之前拦住它」的重要一步。

> 💡 **译注**：语料（corpus）是模糊测试里最容易被忽视的资产。fuzzer 每一次触发新路径的输入都会被存进语料库，下次运行从语料出发继续变异，路径探索因此是滚雪球式的。把 OSS-Fuzz 的语料接进 PR 的 CI，等于让每个 PR 继承历史上万小时的探索成果，而不是从零重新开始。

containerd 模糊测试套件里有一个很重要的工具：[go-fuzz-headers](https://github.com/AdamKorcz/go-fuzz-headers-1)，它负责把模糊测试引擎提供的测试用例转换成结构化数据。containerd 的 CRI fuzzer 就是这么做的——用 go-fuzz-headers 构造发往 containerd CRI 端点的请求。举个例子，看下面这段程序，其中 `testcase` 代表 fuzzer 提供的测试用例；这段程序里，fuzzer 会把 `CreateContainerRequest` 的字段随机化。

```
package main

import (
	"fmt"

	fuzz "github.com/AdaLogics/go-fuzz-headers"
	runtime "k8s.io/cri-api/pkg/apis/runtime/v1"
)

func main() {
	testcase := []byte{0, 0, 0, 13, 112, 111, 100, 115, 97, 110, 100, 98, 111, 120, 49, 50, 51}
	ff := fuzz.NewConsumer(testcase)
	r := &runtime.CreateContainerRequest{}
	ff.GenerateStruct(r)
	fmt.Printf("%+v\n", r)
}
```

最后一行会打印出这个请求，此时 `PodSandboxId` 的值已经是 `podsandbox123`：

```
&CreateContainerRequest{PodSandboxId:podsandbox123,Config:&ContainerConfig{Metadata:&ContainerMetadata{Name:,Attempt:0,},Image:nil,Command:[],Args:[],WorkingDir:,Envs:[]*KeyValue{},Mounts:[]*Mount{},Devices:[]*Device{},Labels:map[string]string{},Annotations:map[string]string{},LogPath:,Stdin:false,StdinOnce:false,Tty:false,Linux:nil,Windows:nil,},SandboxConfig:nil,}
```

随着时间推移，fuzzer 会生成出同时也随机化了 `Config` 与 `SandboxConfig` 字段（以及这些结构体内部取值）的测试用例。在 [containerd 的 CRI fuzzer](https://github.com/containerd/containerd/blob/6b7e237fc7f68602b362c89edd0038c7b22a3922/contrib/fuzz/cri_fuzzer.go) 里，每个请求都以类似方式随机化，例如：

```
func createContainerFuzz(c server.CRIService, f *fuzz.ConsumeFuzzer) error {
	r := &runtime.CreateContainerRequest{}
	err := f.GenerateStruct(r)
	if err != nil {
		return err
	}
	_, _ = c.CreateContainer(context.Background(), r)
	...
}
```

## 发现的问题

审计期间，这些 fuzzer 一共发现了四个唯一问题：三个在 containerd 自身，一个在第三方依赖中。审计完成时，所有问题都已在上游项目中修复。

最值得注意的是 OCI 镜像导入处理中发现的问题：如果受害者导入了恶意构造的镜像，可能导致节点上的拒绝服务（Denial-of-Service）。该问题被分配编号 CVE-2023-25153，containerd 已在 1.5.18 和 1.6.18 中修复。详情见 <https://github.com/containerd/containerd/security/advisories/GHSA-259w-8hf6-59c2>。

总的来看，28 个 fuzzer 只发现四个问题，这个数量低得令人印象深刻，也印证了这是一个写得规范、维护得当的代码库。

## 致谢

感谢 containerd 的 maintainer 与社区在过去几年里对实现和改进 containerd 模糊测试的帮助。

特别感谢：

- Kazuyoshi Kato（@kzys，containerd committer）
- Sebastiaan van Stijn（@thaJeztah，containerd reviewer）
- Samuel Karp（@samuelkarp，containerd committer）

同时感谢 containerd maintainer 团队的其他成员，他们在评审、合并 PR，以及在模糊测试实现随功能块在项目间搬迁时协助重构方面提供了帮助。

如果你想参与 containerd 项目，可以加入 [CNCF Slack](https://slack.cncf.io) 的 #containerd-dev 频道，或参加每月两次、列在 [CNCF 日历](https://www.cncf.io/calendar/)上的项目例会。

---

## 总结

- **审计口径**：28 个 fuzzer、两年周期、近 40,000 核·小时，覆盖面从 CRI 请求解析一直延伸到镜像导入、归档 diff 与流式解压——这些都是「解析不可信输入」的代码，也正是模糊测试最该投入的地方。
- **产出**：4 个唯一问题，其中 CVE-2023-25153 是镜像导入路径上的节点级 DoS。如果你还在 containerd 1.5.18 / 1.6.18 以下，这轮审计给了你一个明确的升级理由。
- **工程方法可复用**：go-fuzz-headers 解决的是「随机字节如何变成结构化 protobuf」这一核心难题；语料持久化 + CI 复跑则让每次 PR 都继承历史探索成果。这两点是任何 Go 项目都能照搬的模式。
- **如何解读「发现得少」**：在 fuzzer 数量充足、覆盖路径明确的前提下，低缺陷率才是有意义的信号；如果只有两三个 fuzzer，发现得少只能说明覆盖不足。这也是审计方敢于把「4 个问题」当作质量背书的原因。
- **一句话**：这是一次以第三方审计形式补上的持续模糊测试能力建设，产物除了 4 个修复，还有一套留在上游仓库、会随每次 PR 继续运行的 fuzzer。
