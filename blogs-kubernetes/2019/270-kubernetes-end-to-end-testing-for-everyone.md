# 人人都能用的 Kubernetes 端到端测试

> 原文标题：Kubernetes End-to-end Testing for Everyone
> 原文链接：https://kubernetes.io/blog/2019/03/22/kubernetes-end-to-end-testing-for-everyone/
> 发布日期：2019-03-22

---

## 核心要点

- **Kubernetes 1.13 让 E2E 框架可以脱离 Kubernetes 仓库使用**：把 cloud provider 相关代码移进可选的 `test/e2e/framework/providers`，通过 `--provider` 参数激活，不引入就用内置的 "skeleton"/"local" 两个通用 provider。
- 三处硬依赖被解耦：**bindata 变成可选**（文件改由 `--repo-root` 相对路径 + 可选的 bindata 块提供）、**Viper 配置变成可选**、**测试参数改用标准 `flag` 包**且名字必须带点分层（如 `my.test.parameter`）。
- 测试参数的生命周期是固定的三步：包 init 里定义测试与参数 → 测试套件 init 里解析参数与配置文件 → 测试运行时才能读参数值。
- 1.13 里 storage 测试已经可以**为不同驱动多次实例化**；1.14 进一步修掉它对 in-tree 驱动定义的依赖，并让 `e2e.test` 二进制**无需重新编译就能测已安装的外部存储驱动**。
- 性能数据：在较快的集群上，仅"为测试创建 namespace"这一步就要 **5 秒**，因此 1.14 改为先检查前置条件（集群能力、驱动能力）再做昂贵的 setup，而不是把不支持的测试整段跳过。
- 算力账要算清：重新部署 CSI 驱动会拖慢执行且覆盖不到驱动的并发操作，更真实的做法是**集群起来时部署一次、所有测试复用**——这是 E2E 最终要迁移的模型。

## 导读

这篇文章解决一个具体而现实的问题：当存储驱动这类组件从 Kubernetes 树内搬到树外（从编译进二进制，到 FlexVolume，再到以 CSI 驱动的形式跑在 pod 里），开发者怎么对它们做端到端测试？作者的答案是"复用 Kubernetes 自己的 E2E 框架"，而难点在于 1.12 及更早版本把这个框架和一大堆 provider SDK 绑死了。文章逐项说明了 1.13 做了什么解耦、1.14 还会做什么，最后给出一个从零搭测试套件的 HOWTO，并用 Intel 的 OIM 与 PMEM-CSI 两个真实 CSI 驱动作为样例。读完你能判断自己该不该自建 E2E 套件、该引入框架的哪些可选部分，以及 vendoring 和编译运行的具体命令。

---

越来越多的组件过去属于 Kubernetes 的一部分，现在则在 Kubernetes 之外开发。例如，存储驱动过去被编译进 Kubernetes 二进制，后来被移到主机上的[独立 FlexVolume 二进制](https://github.com/kubernetes/community/blob/master/contributors/devel/sig-storage/flexvolume.md)，现在则以 [Container Storage Interface（CSI）驱动](https://github.com/container-storage-interface/spec)的形式交付，被部署在 Kubernetes 集群内部的 pod 里。

这给开发这类组件的开发者带来了挑战：如何对这类外部组件在 Kubernetes 集群上做端到端（E2E）测试？用于测试 Kubernetes 自身的 E2E 框架具备所有必要的功能。然而，试图在 Kubernetes 之外使用它却很困难，只有精心挑选大量依赖的正确版本才可能做到。在 Kubernetes 1.13 中，E2E 测试变得简单多了。

本文总结了进入 Kubernetes 1.13 的那些改动。对 CSI 驱动开发者来说，文章还会介绍让 storage 测试也能用于测试第三方 CSI 驱动的持续工作。我们将基于 Intel 的两个 CSI 驱动来展示如何使用它们：

- [Open Infrastructure Manager (OIM)](https://github.com/intel/oim/)
- [PMEM-CSI](https://github.com/intel/pmem-csi)

测试这两个驱动是上述大部分改进背后的主要动机。

## E2E 概览

E2E 测试由几个阶段组成：

- 实现测试套件。这是本文的重点。Kubernetes E2E 框架用 Go 编写，依赖 [Ginkgo](https://onsi.github.io/ginkgo/) 管理测试、依赖 [Gomega](http://onsi.github.io/gomega/) 做断言。这些工具支持"行为驱动开发"，用 "spec" 描述期望行为。本文中"测试"指单个 `Ginkgo.It` spec。测试通过 [client-go](https://godoc.org/k8s.io/client-go/kubernetes) 与 Kubernetes 集群交互。
- 拉起一个测试集群。像 [kubetest](https://github.com/kubernetes/test-infra/blob/master/kubetest/README.md) 这样的工具可以在这里帮忙。
- 针对该集群运行 E2E 测试套件。Ginkgo 测试套件可以用 `ginkgo` 工具运行，也可以作为普通的 Go 测试用 `go test` 运行。不带任何参数时，Kubernetes E2E 测试套件会像 kubectl 一样，根据 KUBECONFIG 等环境变量连接默认集群。kubetest 也知道如何运行 Kubernetes E2E 套件。

下图示意这三个阶段与框架的可选组件之间的关系：

{{< figure src="/images/posts/kubernetes/270-kubernetes-end-to-end-testing-for-everyone/01-e2e-phases.svg" caption="E2E 的三个阶段：自建测试套件按需引入框架的可选部分（providers / viperconfig / bindata），再针对已拉起的集群运行。" >}}

## Kubernetes 1.13 中的 E2E 框架改进

以下所有改进都遵循同一个基本模式：让 E2E 框架在 Kubernetes 之外更有用、更好用，同时不改变原有 Kubernetes `e2e.test` 二进制的行为。

### 把 provider 支持拆分出去

在 Kubernetes <= 1.12 中使用 E2E 框架之所以困难，主要原因是对 provider 特定 SDK 的依赖，这些依赖会拽进大量包。仅仅把它编译出来就不容易。

这些包中有很多只被特定测试需要。例如，测试挂载一个预置卷时，必须先像管理员那样，通过某些非 Kubernetes 的 API 直接与特定存储后端通信来预置这样一个卷。

社区正在努力把[云厂商特定的测试](https://github.com/kubernetes/kubernetes/issues/70194)从 Kubernetes 核心中移除。[PR #68483](https://github.com/kubernetes/kubernetes/pull/68483) 采用的方式可以看作朝该目标迈出的渐进一步：不是立刻把代码拔掉、破坏所有依赖它的测试，而是把所有云厂商特定代码移到可选包中，放在 [test/e2e/framework/providers](https://github.com/kubernetes/kubernetes/tree/release-1.13/test/e2e/framework/providers) 下。E2E 框架随后通过[一个接口](https://github.com/kubernetes/kubernetes/blob/6c1e64b94a3e111199c934c39a0c25bc219ed5f9/test/e2e/framework/provider.go#L79-L99)访问它，该接口由每个厂商的包分别实现。

E2E 测试套件的作者决定这些包中哪些被导入到测试套件里。厂商支持随后通过 `--provider` 命令行参数激活。1.13 与 1.14 中的 Kubernetes `e2e.test` 二进制仍然包含与 1.12 相同的 provider 支持。也可以一个包都不引入，这意味着只有通用 provider 可用：

- "skeleton"：仅通过 Kubernetes API 访问集群，不做其他任何事
- "local"：与 "skeleton" 类似，但另外允许 kubernetes/kubernetes/cluster 下的脚本在测试套件运行后通过 ssh 抓取日志

> 💡 **译注**：这个改动之所以重要，不是因为"代码更干净了"，而是因为它把**依赖图的形状**从"引入框架 = 引入所有 provider SDK"改成了"按需引入"。之前开发者被迫 pin 住几十个间接依赖的版本才能编译，本质上是在跟 Go 的依赖解析较劲；接口 + 可选包的组合让"编译得出来"不再是一项独立工程。这也是为什么文章后面反复强调"可选"——可选是能在树外使用的前提。

### 外部文件

测试可能在运行时需要读取额外文件，例如 .yaml manifest。但 Kubernetes 的 `e2e.test` 二进制应当是完全可独立使用的，因为这样能简化分发和运行。Kubernetes 构建系统中的方案是用 [go-bindata](https://github.com/jteeuwen/go-bindata) 把 `test/e2e/testing-manifests` 下的所有文件链接进二进制。E2E 框架过去对 `go-bindata` 的输出有硬依赖，现在 [bindata 支持是可选的](https://github.com/kubernetes/kubernetes/pull/69103)。当通过 [testfiles 包](https://github.com/kubernetes/kubernetes/blob/v1.13.0/test/e2e/framework/testfiles/testfiles.go)访问文件时，文件会从不同来源检索：

- 相对于 `--repo-root` 参数指定的目录
- 零个或多个 bindata 块

### 测试参数

`e2e.test` 二进制接受一些控制测试执行的额外参数。2016 年曾启动一项工作，想用 Viper 配置文件取代所有 E2E 命令行参数，但这项工作[停滞了](https://github.com/kubernetes/kubernetes/blob/0ed33881dc4355495f623c6f22e7dd0b7632b7c0/test/e2e/framework/test_context.go#L318-L319)，导致开发者不清楚该如何处理测试特定的参数。

v1.12 中的做法是把所有 flag 加到中央的 [test/e2e/framework/test_context.go](https://github.com/kubernetes/kubernetes/blob/v1.12.0/test/e2e/framework/test_context.go)，这对独立于框架开发的测试行不通。自 [PR #69105](https://github.com/kubernetes/kubernetes/pull/69105) 起，推荐做法是在自己的源码中用标准的 `flag` 包定义参数。flag 名必须以点分级、用点分隔不同层级，例如 `my.test.parameter`，并且必须唯一。唯一性由 `flag` 包强制：重复注册同一个 flag 会 panic。新的 [config](https://github.com/kubernetes/kubernetes/blob/v1.13.0/test/e2e/framework/config/config.go) 包简化了多个选项的定义，这些选项存放在单个 struct 中。

总结一下，现在参数是这样处理的：

- 测试包中的 init 代码定义测试与参数。此时实际的参数*值*还不可用，因此测试定义不能使用它们。
- 测试套件的 init 代码解析参数，并（可选地）解析配置文件。
- 测试开始运行，此时才能使用参数值。

然而，最近[有人指出](https://github.com/kubernetes/kubernetes/pull/69105#discussion_r267960062)，不把测试设置暴露为命令行 flag、只通过配置文件设置，是可行的也更理想。目前有一个[未解决的 bug](https://github.com/kubernetes/kubernetes/issues/75590) 和一个[待处理的 PR](https://github.com/kubernetes/kubernetes/pull/75593) 与此相关。

Viper 支持得到了增强。与 provider 支持一样，它完全是可选的。通过导入 `viperconfig` 包并在解析常规命令行 flag 之后[调用它](https://github.com/kubernetes/kubernetes/blob/ddf47ac13c1a9483ea035a79cd7c10005ff21a6d/test/e2e/e2e_test.go#L49-L57)，它就被拉进 `e2e.test` 二进制。这样实现的目的是：所有能通过命令行 flag 设置的变量，当该 flag 出现在 Viper 配置文件中时也能被设置。例如，Kubernetes v1.13 的 `e2e.test` 二进制接受 `--viper-config=/tmp/my-config.yaml`，当该文件内容如下时，会把 `my.test.parameter` 设为 `value`：

```yaml
my:
  test:
    parameter: value
```

在更早的 Kubernetes 版本中，该选项只能从当前目录加载文件，且必须省略后缀，并且实际上只有少数参数能这样设置。要注意 Viper 的一个限制依然存在：它的工作方式是把配置文件条目与已知 flag 匹配，不会对未知的配置条目给出警告，因此拼写错误无法被发现。供 Kubernetes 使用的[更好的配置文件解析器](https://github.com/kubernetes/kubeadm/issues/1040)仍在开发中。

### 从 .yaml manifest 创建对象

在 Kubernetes 1.12 中，已经有一些支持可以从 .yaml 文件加载单个条目，但创建该条目还得靠手写代码。现在框架有了[新方法](https://github.com/kubernetes/kubernetes/blob/v1.13.0/test/e2e/framework/create.go)，可以加载包含多个条目的 .yaml 文件、对这些条目打补丁（例如设置当前测试创建的 namespace），然后创建它们。目前这被[用于部署 CSI 驱动](https://github.com/kubernetes/kubernetes/blob/ddf47ac13c1a9483ea035a79cd7c10005ff21a6d/test/e2e/storage/drivers/csi.go#L192-L209)：每个测试都从与 `kubectl` 部署所用完全相同的 .yaml 文件重新部署一次。如果 CSI 驱动支持以不同名字运行，那么各测试完全独立，可以并行运行。

然而，重新部署驱动会拖慢测试执行，而且覆盖不到针对该驱动的并发操作。更真实的测试场景是在拉起测试集群时部署一次驱动，然后让所有测试针对这个部署运行。最终，一旦明确了如何扩展测试集群的拉起流程、使其也能安装 CSI 驱动这类额外实体，Kubernetes E2E 测试就会迁移到那个模型。

## Kubernetes 1.14 中的后续改进

### 复用 storage 测试

能在 Kubernetes 之外使用框架，才可能构建自定义测试套件。但一个没有测试的测试套件仍然没用。若干现有测试——特别是 storage 相关的——也可以应用到树外组件上。得益于 Masaki Kimura 的工作，Kubernetes 1.13 中的 [storage 测试](https://github.com/kubernetes/kubernetes/tree/v1.13.0/test/e2e/storage/testsuites)可以被多次实例化，用于不同的驱动。

但历史总爱重演。与 provider 一样，定义这些测试的包也拽进了所有 in-tree 存储后端的驱动定义，进而拽进了超出需要的更多包。这一问题在即将发布的 Kubernetes 1.14 中已[被修复](https://github.com/kubernetes/kubernetes/pull/70862)。

### 跳过不支持的测试

部分 storage 测试依赖集群的能力（例如运行在支持 XFS 的主机上）或驱动的能力（例如支持 block volume）。这些条件在测试运行时检查，条件不满足时测试被跳过。好处是这会记录下测试未运行的原因。

启动一个测试很慢，特别是必须先部署 CSI 驱动的时候，其他场景下也一样。在较快的集群上，为测试创建 namespace 实测需要 5 秒，而且会产生大量嘈杂的测试输出。本来可以通过[跳过不支持测试的定义](https://github.com/kubernetes/kubernetes/pull/70992)来解决，但那样一来"说明某测试为何根本不在测试套件中"就变得棘手。该方案已被放弃，改为重排 storage 测试套件，使其在做更昂贵的测试 setup 步骤之前[先检查条件](https://github.com/kubernetes/kubernetes/pull/72434)。

### 更可读的测试定义

同一个 PR 还重写了这些测试，使其像常规 Ginkgo 测试那样运作，把测试用例及其局部变量放在[单个函数](https://github.com/pohly/kubernetes/blob/ec3655a1d40ced6b1873e627b736aae1cf242477/test/e2e/storage/testsuites/provisioning.go#L82)中。

### 测试外部驱动

构建自定义 E2E 测试套件仍然是相当多的工作。将在 [Kubernetes 1.14 测试归档](https://dl.k8s.io/v1.14.0/kubernetes-test.tar.gz)中分发的 `e2e.test` 二进制将[具备](https://github.com/kubernetes/kubernetes/pull/72836)在无需重新构建测试套件的情况下测试已安装存储驱动的能力。进一步说明见这个 [README](https://github.com/pohly/kubernetes/blob/6644db9914379a4a7b3d3487b41b2010f226e4dc/test/e2e/storage/external/README.md)。

## E2E 测试套件 HOWTO

### 测试套件初始化

第一步是搭好定义测试套件所需的样板代码。在 [Kubernetes E2E](https://github.com/kubernetes/kubernetes/tree/v1.13.0/test/e2e) 中，这在 `e2e.go` 与 `e2e_test.go` 两个文件里完成，也可以只放在单个 `e2e_test.go` 文件里。Kubernetes 在 `e2e_test.go` 中导入了各种 provider、in-tree 测试、Viper 配置支持以及 bindata 文件查找。`e2e.go` 控制实际执行，包括一些集群准备与指标收集。

更简单的起点是 PMEM-CSI 的 `e2e_[test].go` [文件](https://github.com/intel/pmem-csi/tree/586ae281ac2810cb4da6f1e160cf165c7daf0d80/test/e2e)。它不使用任何 provider、没有 Viper、没有 bindata，只导入 storage 测试。

与 PMEM-CSI 一样，OIM 也去掉了所有额外特性，但稍微复杂一些，因为它把自定义的集群启动直接集成进了[测试套件](https://github.com/intel/pmem-csi/blob/a7b0d66b59771bf615e07fcd3d4f0ba08cfdf90f/test/e2e/e2e.go)——在这个场景下这样做很有用，因为有些额外组件必须在主机侧运行。把它们直接跑在 E2E 二进制里，用 `dlv` 做交互式调试会更容易。

两个 CSI 驱动都沿用 Kubernetes 的示例，把测试套件放在 `test/e2e` 目录下，但其他任何目录和其他文件名也可以。

### 添加 E2E storage 测试

测试由被导入测试套件的包定义。E2E 测试唯一特殊的地方是：它们用 `framework.NewDefaultFramework` 实例化一个 `framework.Framework` 指针（通常叫 `f`）。该变量在每个测试的 `BeforeEach` 中重新初始化，在 `AfterEach` 中释放。它在运行时（且仅在运行时！）拥有 `f.ClientSet` 与 `f.Namespace`，可供测试使用。

[PMEM-CSI storage 测试](https://github.com/intel/pmem-csi/blob/devel/test/e2e/storage/csi_volumes.go#L51)导入 Kubernetes storage 测试套件，并为 PMEM-CSI 驱动（该驱动必须已安装在测试集群中）配置一个 provisioning 测试实例。storage 测试套件会改动 storage class，以便用不同的文件系统类型运行测试。因为这个要求，storage class 是从 .yaml 文件创建的。

解释框架中所有可用的各种工具方法超出了本文范围。阅读现有测试与框架源码是入门的好方法。

### Vendoring

即使消除了许多不必要的依赖，给 Kubernetes 代码做 vendoring 仍然不容易。`k8s.io/kubernetes` 并不打算被其他项目引入，它也没有以 `dep` 这类工具能理解的方式定义自己的依赖。其他 `k8s.io` 包是可以引入的，但它们[尚未遵循语义化版本](https://github.com/kubernetes/kubernetes/issues/72638)，或者根本没有打任何 release tag（`k8s.io/kube-openapi`、`k8s.io/utils`）。

PMEM-CSI 使用 [dep](https://golang.github.io/dep/)。它的 [Gopkg.toml](https://github.com/intel/pmem-csi/blob/0ad8251c064b1010c91e7fc1dd423b95d5594bba/Gopkg.toml) 文件是一个很好的起点。它启用了 pruning（dep 默认不启用），并把某些项目锁定到与所用 Kubernetes 版本兼容的版本上。当 `dep` 挑不到兼容版本时，查看 Kubernetes 的 [Godeps.json](https://github.com/kubernetes/kubernetes/blob/master/Godeps/Godeps.json) 有助于确定哪个 revision 可能是正确的。

### 编译并运行测试套件

`go test ./test/e2e -args -help` 是检验测试套件能否编译的最快方式。

一旦编译通过、集群也准备好了，命令 `go test -timeout=0 -v ./test/e2e -ginkgo.v` 会运行所有测试。要并行运行测试，请改用 `ginkgo -p ./test/e2e`。

## 参与进来

Kubernetes E2E 框架归属 [SIG-testing](https://github.com/kubernetes/community/tree/master/sig-testing) 中的 testing-commons 子项目。联系方式见该页面。

有各种任务可以做，包括但不限于：

- 把 test/e2e/framework 移到一个 staging 仓库，并重构得更模块化（[#74352](https://github.com/kubernetes/kubernetes/issues/74352)）。
- 通过把 `e2e.go` 的更多代码移入 `test/e2e/framework` 来简化它（[#74353](https://github.com/kubernetes/kubernetes/issues/74353)）。
- 从 Kubernetes E2E 测试套件中移除 provider 特定代码（[#70194](https://github.com/kubernetes/kubernetes/issues/70194)）。

特别感谢本文的审阅者：

- Olev Kartau（<https://github.com/okartau>）
- Mary Camp（<https://github.com/MCamp859>）

---

## 总结

- **"能在树外用"是靠三个可选化换来的**：provider 支持、bindata 文件、Viper 配置全部变成按需导入。自己搭套件时按需裁剪，这既是编译成功的关键，也决定了二进制要不要带那份体积。
- **参数的三段式生命周期是最容易写错的地方**：init 阶段只定义不读值，套件 init 才解析，测试运行体里才能用。在 `Ginkgo.Describe` 的闭包里读参数值是常见错误——那时值是空的。
- **`--provider` 的默认值决定了日志能力**：默认是 "skeleton"（只有 API 访问），需要运行后抓取诊断日志才选 "local"，两者都不是就自己实现接口。
- **测试成本要前置检查**：单是创建 namespace 就 5 秒，所以 1.14 的改动是把条件检查提到 setup 之前。自建套件时同理，别让"跳过"只能发生在昂贵的准备之后。
- **1.14 的 `e2e.test` 才是分水岭**：从 1.14 起可以直接对已安装的外部存储驱动跑测试而无需重新编译；在此之前只能自建套件，或从同一份 .yaml 反复部署驱动（既慢又测不到并发）。
- **vendoring 仍是痛点**：`k8s.io/kubernetes` 本就不为被引入而设计，其他 `k8s.io` 包还没语义化版本。用 `dep` 启 pruning、锁定版本、必要时回查 `Godeps.json`，是当时唯一可靠的路径。
