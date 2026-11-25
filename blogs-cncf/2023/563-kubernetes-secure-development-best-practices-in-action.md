# Kubernetes 安全开发最佳实践实战

> 原文标题：Kubernetes secure development best practices in action
> 原文链接：https://www.cncf.io/blog/2023/10/11/kubernetes-secure-development-best-practices-in-action/
> 发布日期：2023-10-11
> 原文作者：Saylor Berman、Ciara Stacke（F5 NGINX）

---

## 核心要点

- NGINX Gateway Fabric 的运行时镜像基于 `scratch`，里面只有一个 Go 二进制，体积基本等于二进制本身，没有基础镜像可攻击。
- 构建用多阶段 Dockerfile：先在 `alpine:3.18` 里装 `libcap`、`setcap 'cap_kill=+ep'` 给二进制授权，再拷进 `scratch`，并以 `USER 102:1001` 非 root 运行。
- 安全扫描分两路：Trivy 扫镜像里的 CVE（能覆盖编进二进制的库），CodeQL 扫 pull request 与主分支的代码，结果统一进 GitHub Security 面板。
- Dependabot 持续监控依赖并在有更新或 CVE 时自动开 PR，把「打补丁」变成常态而不是事件。
- 部署侧四条硬规则：RBAC 只给必需权限、单容器单一职责、丢弃全部 capabilities 再按需加回、`readOnlyRootFilesystem` + `runAsNonRoot`。

## 导读

很多团队做镜像的默认路径是挑一个 `ubuntu` 或 `python` 基础镜像，把应用塞进去——能跑，但里面带着一整套用不上的工具链和库，攻击面与内存占用随之膨胀。这篇文章记录了 NGINX 团队在实现 Kubernetes Gateway API 的 NGINX Gateway Fabric 时的取舍：镜像做到极简（`scratch` + 静态二进制），扫描做到常态化（Trivy + CodeQL + Dependabot），部署侧则严格按最小权限与不可变基础设施来配置 SecurityContext。四个部分各自独立、都能直接照抄，尤其适合正在写 Operator 或控制面组件、需要在集群里跑高权限逻辑的团队。

---

使用极简的 Docker 容器是容器化世界里一种流行的策略，因为它在安全与资源效率上都有好处。这类容器是传统容器的精简版，被设计成只包含运行应用所必需的最小组件。在某些情况下，基础容器可以什么都不包含（也就是 `scratch` 容器）。

很多人创建 Docker 镜像的方式，是让应用尽可能简单地跑起来：选一个 `ubuntu` 或 `python` 之类的基础镜像，里面已经带好了所有必需的库和工具。这么做确实省事，但这些镜像因为内含各种「多余的东西」，攻击面和内存占用都更大。

我们在开发 [NGINX Gateway Fabric](https://github.com/nginxinc/nginx-gateway-fabric)——也就是我们对新版 Kubernetes Gateway API 的实现——时，借助了若干工具和策略来确保安全性与优化。本文介绍我们的设计决策：

- [缩小攻击面](#缩小攻击面)
- [镜像安全扫描](#镜像安全扫描)
- [代码质量与安全](#代码质量与安全)
- [部署安全最佳实践](#部署安全最佳实践)

## 缩小攻击面

我们选择从尽可能小开始。事实上，我们已经小到不能再小了。基于 `scratch` 的 `nginx-gateway-fabric` 镜像里只有一个 Golang 二进制，别的什么都没有。在产出最终构建之前我们做了几步操作，但最终构建里只包含必需的东西，也就是那个二进制。Dockerfile 大致如下：

```Dockerfile
FROM alpine:3.18
RUN apk add --no-cache libcap
COPY ./build/out/gateway /usr/bin/
RUN setcap 'cap_kill=+ep' /usr/bin/gateway
FROM scratch
USER 102:1001
ENTRYPOINT [ "/usr/bin/gateway" ]
```

这个多阶段 Dockerfile 让我们能用 `alpine` 搭配最新版本的 libcap，把预构建好的二进制拷到正确位置，并设置好管理 nginx 所需的权限。随后我们用 `scratch` 作为生产镜像的基础，并设置用户与组 ID，以便控制和限制容器可用的权限。

用这种方式，`nginx-gateway-fabric` 镜像大小大致就是二进制本身，没有任何额外膨胀。这个二进制运行时不需要任何额外依赖，我们把体积和攻击面都保持在了最小。

## 镜像安全扫描

保持产品安全最有效的方式之一是做常态化安全扫描。借助 [Trivy](https://trivy.dev/)，我们在 GitHub CI/CD 流水线里定期做镜像安全扫描。Trivy 会扫描容器镜像，找出其中库或二进制文件里已知的漏洞（CVE）。使用 `scratch` 镜像让我们免受基础镜像漏洞的影响，但 Trivy 仍能捕获编译进我们 Golang 二进制的库里存在的漏洞。扫描结果被上传到仓库的 GitHub Security 标签页，方便团队一眼看到发现的问题。

## 代码质量与安全

除了最小化容器镜像，我们还优先保证应用内部的代码质量与安全，秉持「安全优先」的思路。我们从一开始就把安全放在前面，带着安全视角彻底评审每个设计与功能。我们在流程早期主动识别并保护关键资产，确保它们在整个开发生命周期中受到保护；我们遵循安全设计的最佳实践，包括恰当的认证、授权与加密机制。维护这些标准的一个重要环节是我们严格的代码评审流程。项目的每位贡献者都必须为任何改动提交 pull request，且每个 pull request 至少要得到两位项目 maintainer 的批准。除这套流程之外，我们还引入 linter 与相关工具，以维持我们在代码安全与质量上的高标准。

### 静态代码分析

提升代码质量的一种方式是使用静态代码分析工具（通常缩写为 SAST）。使用 SAST 的关键优势之一是能在开发过程早期发现漏洞。我们把 GitHub 开发的静态分析工具 [CodeQL](https://codeql.github.com/docs/codeql-overview/about-codeql/) 集成进 CI/CD 流水线，它会在 pull request 以及主分支上扫描并识别潜在问题。这让我们能在把改动合入主分支之前修复任何潜在的代码质量或安全问题。与 Trivy 扫描类似，任何潜在问题都会上传到仓库的 GitHub Security 标签页，方便团队看到发现的问题。

### 保持依赖更新

让项目依赖保持最新，对安全与性能都至关重要。在 NGINX Gateway Fabric 项目中，我们使用 [Dependabot](https://docs.github.com/en/code-security/dependabot) 来自动化这件事：它持续监控项目依赖，并在有更新可用时自动开 pull request。这确保我们始终使用最新、最安全的依赖版本。

Dependabot 还通过监控通用漏洞披露（CVE）数据库来提供安全告警。当项目某个依赖被识别出安全漏洞时，Dependabot 会及时通知我们，并自动开一个包含必要更新的 pull request。这一点加上镜像扫描，让我们能快速修补漏洞。

## 部署安全最佳实践

作为 Kubernetes 环境里的一个关键组件，我们尽可能遵循 Kubernetes 安全最佳实践，包括：

- **最小权限**——我们把 RBAC（Role Based Access Control）规范设计成只包含 NGINX Gateway Fabric 访问所需资源的最小权限。只有正常运行时明确需要的权限才会被定义。
- **单一职责原则**——每个容器化应用应该只有一个职责，也就是只完成一项任务或功能。遵循这一原则，我们把 NGINX Gateway Fabric 设计成多容器应用，让我们的二进制与 NGINX 二进制跑在不同的容器里。
- **加固的容器 SecurityContext**——我们为每个容器配置了 SecurityContext，包含以下内容：
  - 我们遵循「最小 Linux capabilities」模型，从 NGINX Gateway Fabric Pod 中的容器里丢弃全部 capabilities，只显式添加项目运行所必需的那几个。这有助于降低容器上发生权限提升攻击的风险。
  - 我们确保容器内运行的任何进程都无法获得比其父进程更多的权限。这通过在容器 security context 中把 `AllowPrivilegeEscalation` 标志设为 false 实现。
  - 我们的容器配置了只读根文件系统。只读根文件系统有助于落实不可变基础设施策略。为此，我们让容器写入挂载的 volume，并在容器 security context 中把 `readOnlyRootFilesystem` 标志设为 true。
  - 我们把 `runAsUser` 与 `runAsGroup` 标志设为非 root 值。此外，我们在 Pod Security Context 中把 `runAsNonRoot` 标志设为 true，以强制容器必须以非 root 用户运行。

> 💡 **译注**：为什么这几条要一起看，而不是挑一条做？容器逃逸利用的往往不是单个配置缺陷，而是「可写根文件系统 + 持有 CAP_KILL/CAP_SYS_ADMIN + 可提权 + root 用户」的组合。只丢 capabilities 但仍是 root，攻击者还能从别的路径拿到权限；只设 runAsNonRoot 但保留特权 capabilities，进程仍可 kill 宿主上的其他进程。这些开关的语义是**相乘**而不是**相加**，任一处漏掉都会让其余几处白做。

下图把这条从源码到部署的防线串起来：

{{< figure src="/images/posts/cncf/563-kubernetes-secure-development-best-practices-in-action/01-security-gates.svg"
    caption="NGINX Gateway Fabric 的安全关卡：PR 阶段的 CodeQL 与人工评审、构建阶段的 scratch 打包与 Trivy 扫描、运行期的 RBAC 与 SecurityContext，每道关卡的结果都回流到 GitHub Security 面板。" >}}

## 接下来

希望这些安全开发实践能给你一些启发，帮助你在开发有韧性的应用、选择平台工具时把暴露风险降到最低。如果你有兴趣用 [NGINX Gateway Fabric](https://github.com/nginxinc/nginx-gateway-fabric) 提升 Kubernetes 平台的安全态势，我们很想听到你的声音。我们鼓励你：

- 作为贡献者加入项目
- 在你的实验环境里试用这个实现
- 测试并提供反馈

---

## 总结

- **镜像小是安全收益，不只是省磁盘。** `scratch` 基础镜像意味着没有 shell、没有包管理器、没有可复用的系统库，攻击者即使拿到代码执行，能做的事也少得多。代价是调试困难，需要靠 distroless/debug 变体或临时 sidecar 补足。
- **多阶段构建承担了两件事。** 一是把编译期工具留在构建阶段，二是先 `setcap` 再拷进最终镜像——这样运行时不需要 root 也能获得单一 capability。
- **扫描要分层，不能只扫镜像。** 镜像扫描（Trivy）覆盖 OS 包与编入二进制的库，SAST（CodeQL）覆盖自己写的代码，依赖监控（Dependabot）覆盖供应链。三者的盲区不重叠，缺一层就有漏网之处。
- **评审人数也是安全控制。** 「至少两位 maintainer 批准」把单点判断失误的概率压低，是成本最低、也最容易被跳过的一道关卡。
- **部署侧的四条要成套落地。** 最小权限 RBAC、单一职责、丢弃 capabilities、只读根文件系统 + 非 root，任一条单独存在都可能被其他三条的疏漏抵消。