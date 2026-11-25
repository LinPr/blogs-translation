# Kyverno 走出 Kubernetes

> 原文标题：Kyverno expands beyond Kubernetes
> 原文链接：https://www.cncf.io/blog/2023/11/06/kyverno-expands-beyond-kubernetes/
> 发布日期：2023-11-06

---

## 核心要点

- Kyverno 原本是专为 Kubernetes 打造的开源策略引擎，现在宣布支持**非 Kubernetes 工作负载**：通过支持对 JSON 载荷（payload）生效的策略实现。
- 新增三种交付形态：面向 JSON 处理的 **CLI**、暴露策略决策的 **REST API**、以及可被应用以 Go API 方式嵌入的 **Golang library**。
- 动机来自平台团队的现实处境：一支团队往往同时管着 CI/CD、IaC（如 Terraform）、serverless（如 AWS Lambda）与其他云服务（如 EKS、ECS），策略却散在各处。
- 项目由 Nirmata 创建并于 2020 年 11 月捐赠给 CNCF，2022 年 7 月晋级 CNCF 孵化器；此后下载量增长接近 **10 倍**，GitHub star 增加 **2000+**。
- 过去 12 个月新增了三类能力：软件供应链场景的镜像校验、可规模化推广的策略例外（policy exceptions）、清理无用资源的 cleanup 策略。
- 新的 Kyverno JSON 引擎代码仓库：<https://github.com/kyverno/kyverno-json>。

## 导读

Kyverno 一直被视为「Kubernetes 原生策略引擎」的代表：策略用 YAML 写，不需要学 Rego，落地门槛低。这篇文章宣布的转折点是，它把同一套策略引擎从 Kubernetes 的准入链路里抽出来，做成了可以独立消费的三个形态——CLI、REST API 和 Go 库。背后的推力很现实：用 Kubernetes 建内部开发者平台（IDP）的团队，通常还管着 Terraform、Lambda、ECS 这些系统，而策略治理不能只覆盖其中一块。这篇文章是项目公告，篇幅不长，但透露出的方向值得注意：策略即代码（policy as code）正在从「集群准入」扩展到「配置本身」。读完你能判断自己的场景该用哪种形态，以及这种扩展带来的新边界。

---

Kyverno 是一个最初为 Kubernetes 构建的开源策略引擎，现在我们很高兴地宣布它支持非 Kubernetes 工作负载——方式是支持对 JSON 载荷生效的策略。

> 💡 **译注**：为什么「支持 JSON 载荷」这件事等于「走出 Kubernetes」？因为策略引擎的内核其实与集群无关：给它一份结构化配置，按规则判断它是该被拒绝、被改写还是被自动生成。Kubernetes 只是一个特例——它的资源本身就是 JSON/YAML。把这层依赖剥掉之后，Terraform 的 plan、CI/CD 的流水线定义、甚至一个应用自己的权限配置，都能成为策略的输入对象。这也解释了为什么新增的三种形态是 CLI、REST API 和 Go 库：它们分别对应「流水线里跑一次」「远程问一次」「代码里调一次」这三种完全不同的集成方式。

得益于其简洁性与丰富的功能，Kyverno 已被大量平台工程团队采用——这些团队把 Kubernetes 当作可组合的平台，用来为组织构建内部开发者平台（Internal Developer Platform，IDP）。然而，这些平台工程师往往还负责其他系统，例如持续集成与持续交付（CI/CD）系统、基础设施即代码（IaC）工具、serverless 工作负载以及其他云服务。

例如，一个使用 Amazon Web Services（AWS）的平台团队，可能会为容器化工作负载提供内部的 Amazon EKS 与 Amazon ECS，为 serverless 应用提供 AWS Lambda，还可能用 Terraform 做 IaC。现在，他们可以用 Kyverno 的低代码声明式策略，在所有这些系统上做统一的治理。

在之前的版本中，Kyverno 提供三种形态：在 Kubernetes 资源上应用策略的命令行界面（CLI）、与 Kubernetes 控制平面集成的准入控制器（admission controller），以及周期性扫描集群中所有资源以检查其是否符合安全与运维最佳实践的后台扫描器（background scanner）。

随着这次新版本的发布，Kyverno 现在支持三种新的形态：

1. **面向 JSON 处理的 CLI**：新的命令行界面（CLI）可用于 CI/CD 流水线，或任何需要通过策略检查 JSON 配置数据的场景。
2. **REST API**：Kyverno 现在可以作为应用服务运行，对外暴露用于策略决策的 REST API。这使得它可用于任何需要对 Kubernetes 之外的配置应用策略的场景。
3. **Golang library**：Kyverno 引擎现在可以通过 Golang API 使用，让开发者把它用于应用授权决策，或满足其应用的策略需求。

下图示意同一套策略引擎如何被四种形态消费：

{{< figure src="/images/posts/cncf/591-kyverno-expands-beyond-kubernetes/01-form-factors.svg"
    caption="Kyverno JSON 把策略引擎与 Kubernetes 准入链路解耦：同一套声明式策略可经 CLI 在流水线中校验、经 REST API 远程决策、以 Go 库嵌入应用，或用于 Terraform / Lambda / ECS 等非 K8s 资源。" >}}

*「平台工程师喜欢 Kyverno，是因为它在安全、合规与自动化方面既简单又强大」*，[Jim Bugwadia](https://www.linkedin.com/in/jimbugwadia/) 说，他是 Nirmata 的 CEO、Kyverno 的联合创建者。*「一个反复出现的需求是：希望 Kyverno 策略能用在平台团队管理的所有系统上。有了最新版本，这已经可以轻松做到！」*

Kyverno 在希腊语中意为「治理」（govern），由 Nirmata 创建，并于 2020 年 11 月由 [Nirmata](https://nirmata.com/) 捐赠给 CNCF。该项目于 2022 年 7 月晋级到 CNCF 孵化器。自那以后，Kyverno 的下载量增长了近 **10 倍**，GitHub star 增加了 **2000 多**个，已成为使用 Kubernetes 的平台工程团队广泛采用的方案。

Kyverno 可用于校验（validate）、变更（mutate）与动态生成（generate）配置。这让平台工程团队能够超越审计与强制，把策略即代码（policy as code）用于自动化安全关注点。

在过去 12 个月里，Kyverno 增加了一组令人印象深刻的功能，包括用于软件供应链安全的集成式镜像校验、用于可规模化管理和推广策略的策略例外（policy exceptions），以及用于清理未使用资源的 cleanup 策略。

*「支持 JSON 载荷扩展了 Kyverno 的适用范围，使其可用于基础设施即代码、云服务、应用授权以及其他多种场景的治理。很显然，Kyverno 项目致力于应对云原生社区不断演进的安全与合规需求」*，[Kishore Nadendla](https://www.linkedin.com/in/kishore-nadendla-68a78062/) 说，他为 CNCF 安全技术咨询组（Security Technical Advisory Group）做贡献，并在一家大型金融服务机构从事平台与开发者体验方面的工作。

Kyverno 项目继续欢迎开源社区的贡献与协作，它始终致力于为云原生社区提供强大的策略管理能力，以自动化安全与合规。

新的 Kyverno JSON 引擎可在以下地址获取：<https://github.com/kyverno/kyverno-json>。

想进一步了解 Kyverno 或下载最新版本，请访问 [kyverno.io](http://kyverno.io)。

---

## 总结

- 本质变化是**引擎与平台解耦**：策略的输入从「Kubernetes 资源」泛化为「任意 JSON 配置」，Kubernetes 准入只是众多消费方式之一。
- 三种新形态对应三种集成场景——CLI 用于流水线内的前置校验、REST API 用于跨系统的远程决策、Go 库用于应用内的授权判断；它们共用同一套策略与同一个引擎，因此策略不必重写四遍。
- 可复用的核心能力仍是 validate / mutate / generate 三件套，加上镜像校验、策略例外与 cleanup 策略；这些能力在非 K8s 场景下的语义需要逐项确认，别默认「K8s 里怎么用，Terraform 里也一样」。
- 适用的典型画像：用 Kubernetes 建 IDP、同时管着 Terraform / Lambda / ECS 的平台团队——治理的痛点不是缺工具，而是策略分散在多个系统各自的规则里。
- 一句话概括：Kyverno 想成为「配置世界的准入控制器」，而不只是「Kubernetes 的准入控制器」。
