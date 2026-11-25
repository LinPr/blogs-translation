# 解读工作负载规范（workload specification）：让平台工程真正落地

> 原文标题：Decoding workload specification for effective platform engineering
> 原文链接：https://www.cncf.io/blog/2023/11/13/decoding-workload-specification-for-effective-platform-engineering/
> 发布日期：2023-11-13
> 原文作者：Atulpriya Sharma

---

## 核心要点

- 开发者的认知负担来自环境差异：本地用 Docker Compose，上线却要写 Kubernetes YAML，同一套应用要维护多份配置。
- 工作负载规范（workload specification）是一份**平台无关的声明式蓝本**，只描述「需要什么」，把「怎么供给」交给各环境的实现。
- **Score** 用一份 `score.yaml`，经 `score-compose` / `score-helm` 等实现分别产出 `docker-compose.yaml` 与 Helm `values.yaml`。
- **Acorn** 把镜像、配置、部署打包成符合 OCI 规范的单一产物（Acornfile），一条 `acorn run .` 即可在 Kubernetes 上跑起来，无需写 Helm。
- **Dagger** 用 Go / Python / NodeJS SDK 以代码定义流水线，由 Dagger engine 算出操作的 DAG，并在标准 OCI 容器里执行，因此本地与 CI 环境一致。
- 作者给结论：自研（DIY）工作负载规范会持续消耗团队精力且易错过行业最佳实践，优先选开源方案。

## 导读

这篇是平台工程主题的科普文，回答一个很具体的问题：同一份应用要在 Docker Compose、Helm、Kubernetes 之间来回搬，能不能只写一次？作者的答案是「能」，办法就是工作负载规范——把意图与实现分离。文章后半段用 Score、Acorn、Dagger 三个开源项目各自演示了一遍「声明一次、多处落地」的做法，代码片段可以直接照抄。最后还花了一节论证为什么不该自研这类工具。适合正在搭 IDP（内部开发者平台）、不确定该用哪个抽象层的平台工程师阅读。

---

在理想世界里，开发者专心写应用代码，运维团队负责把工作负载无缝部署到各个环境。然而现实远非如此。

开发者常常要费很大劲去理解每个部署目标的细节，这加重了他们的认知负担。比如他们本地开发用 Docker Compose，但工作负载最终要部署到 Kubernetes 环境。这个落差会导致错误与不一致，影响工作负载的开发与部署。

这就是为什么迫切需要一种标准化的方式来配置工作负载。平台工程尝试用内部开发者平台（IDP，internal developer platform）来解决这个问题——为开发者提供管理负载的工具。

本文会剖析工作负载规范的细节：它如何简化代码从一个环境迁移到另一个环境，以及如何降低开发者的认知负担。听起来不错？我们深入看看。

## 什么是工作负载规范

工作负载规范像软件开发与部署的指南针。它是一份结构化的蓝图，列出应用所需的各种配置、资源需求、依赖关系、扩缩容策略等等。它让部署过程保持一致与准确，从而更高效、更少出错。

我们来看几个能说明「为什么需要工作负载规范」的场景。

### 一致的部署

把工作负载部署到不同环境，意味着每次部署都是一次独立的挑战：配置项不同、扩缩容参数不同、资源需求不同。这会导致不一致与错误，让部署和迁移变成噩梦。有了工作负载规范，团队就有了遵循最佳实践的标准化模板，既减少错误，也让部署保持一致。

### 降低认知负担

开发者面对 staging、集成、生产等多个环境，必须盯着每个环境的不同配置，部署时还得记住并套用这些差异，配置出错的风险因此升高。工作负载规范降低了这种认知负担，为工作负载提供一份统一而完整的模板。

### 更好的协作

环境一多，开发和运维两边都得把需求对上：开发者难以准确表达工作负载的需求，运维又难以在多个环境里一致地实现这些配置。工作负载规范成了开发与运维的共同语言，促进协作与清晰沟通，流程因此更顺畅。

理解了工作负载规范是什么、为什么需要，下一节我们来看有哪些可用于描述工作负载的方案。

## 工作负载规范的实践

采用工作负载规范，是对前面那些挑战的实用解法。它把配置、部署、管理工作负载的过程理顺，带来一致性、减少错误，并改善开发与运维之间的协作。

描述工作负载的方式与工具有很多。本节探讨三个流行的开源方案，以及它们的用法。

### Score

[Score](https://github.com/score-spec/spec) 是一份面向容器、平台无关的工作负载规范。用 Score 可以为工作负载写一份统一定义，再通过 Score CLI 翻译到 Helm、Docker Compose 等其他平台。

它用一个 `score.yaml` 文件简化工作负载描述，让配置生成变得自动化、标准化。用 `score-compose` 或 `score-yaml` 之类的 Score 实现执行这份规范，会分别产出平台特定的配置文件，如 `docker-compose.yaml` 和 Helm 的 `values.yaml`。这些文件可以直接在对应环境执行，也可以进一步定制。

下图示意同一份 `score.yaml` 如何被不同实现翻译成目标平台的配置：

{{< figure src="/images/posts/cncf/601-decoding-workload-specification-for-effective-platform-engineering/01-score-fanout.svg" caption="Score 的核心思路：开发者只写一份平台无关的 score.yaml，由不同实现翻译成 docker-compose.yaml、Helm values.yaml 或平台自定义配置。" >}}

#### Score 转 YAML 示例

前面说过，Score 提供多种实现，用来处理 `score.yaml` 并生成特定格式的工作负载配置文件。我们来看看怎么把 `score.yaml` 转换成可配合 Helm 使用的 `values.yaml`。

下面是一个示例 `score.yaml`，描述你的工作负载：

```yaml
apiVersion: score.dev/v1b1
metadata:
  name: hello-world
containers:
  hello:
    image: busybox
    command: ["/bin/sh"]
    args: ["-c", "while true; do echo Hello World!; sleep 5; done"]
```

执行 `score-helm run -f ./score.yaml -o ./values.yaml`，Score 就会把你的 `score.yaml` 转成合法的 `values.yaml`：

```yaml
containers:
  hello:
    args:
    - -c
    - while true; do echo Hello World!; sleep 5; done
    command:
    - /bin/sh
    image:
      name: busybox
```

然后可以用 `helm install hello --values ./values.yaml` 部署这个工作负载。

这样，你就能用 Score 为工作负载只写一份规范，再把它转成 Docker Compose、Helm 或自定义格式。

#### Score 的好处

在工作负载规范这件事上，Score 带来的收益很实在，例如：

- **声明式**：Score 让开发者以声明方式定义工作负载所需的资源。你只声明「需要什么」，不必操心「这些资源怎么供给」。「怎么供给」通常是与环境相关的实现细节，由 Score 负责。
- **可集成**：`score.yaml` 可以经 Score 实现转换成可与不同环境无缝配合的规范，并成为你工作流的一部分。你只改一个文件，无论底层技术栈怎么变，Score 都会处理。

想进一步了解并上手 Score，请参考 [Score 文档](https://docs.score.dev/docs/get-started/)。

### Acorn

[Acorn](https://github.com/acorn-io/runtime) 是另一个用于在 Kubernetes 上部署应用的开源打包工具。它把 docker 镜像、设置与部署描述打包成一个 Acorn 镜像包，这个包可以上传到任何 OCI 容器仓库，因此适用于任意 Kubernetes 环境。

开发者用 Acornfile 描述应用。这个文件覆盖应用的各个方面，开发者不必再啃复杂的 Kubernetes YAML。你可以用 Acorn CLI 在 Kubernetes 集群上创建、部署、管理 Acorn 镜像，从而简化在 Kubernetes 上部署应用的过程。

#### Acornfile 示例

Acornfile 沿用类似 YAML 的熟悉语法，所以作为开发者你不需要再学新东西。模板包含多种组件，如 containers、volumes、secrets、jobs、services、permissions 等，[它们共同定义了一个工作负载](https://docs.acorn.io/authoring/structure)。

下面是一个简单的 Acornfile，用一个 Nginx 容器和一个 index.html 在页面上打印一行字：

```
containers: {
  web: {
    image: "nginx"
    ports: {
      publish: "80/http"
    }
    files: {
      // Simple index.html file
      "/usr/share/nginx/html/index.html": "<h1>My First Acorn!</h1>"
    }
  }
}
```

执行 `acorn run .` 就能部署上面的 Acornfile，Acorn 会把应用部署到目标 Kubernetes 集群，并替你配置好网络与存储。也就是说，即便不懂 Helm，你也能把应用部署到 Kubernetes 集群。

#### Acorn 的好处

作为工作负载规范与应用打包工具，Acorn 对开发者和 DevOps 团队都有明显收益，例如：

- **应用级定义**：用 Acornfile，开发者不仅能定义基础设施层面的构造，也能定义应用级配置。从环境变量、secret 到服务地址与端口，Acornfile 让你在一个文件里定义所有需要的配置，为应用部署带来结构。
- **符合 OCI 的镜像**：OCI 合规是容器领域的关键标准，保证容器可互操作、能跨不同运行时运行。Acorn 镜像产物（包含 docker 镜像、配置与部署规范）遵循 OCI 标准，简化部署过程并提升应用的可移植性。

想了解更多，可以阅读[使用 Acorn 的文档](https://docs.acorn.io/)。

### Dagger

如果你是一位平台工程师，正在构建统一组织内持续交付的自研工具，那么 [Dagger](https://github.com/dagger/dagger) 值得一试。Dagger 让你用与应用相同的编程语言来编写 CI/CD 流水线，因此更快也更容易。它把流水线作为标准 OCI 容器运行。

你可以用与所用语言对应的 Dagger SDK，以编程方式准备工作流。以此为输入，底层的 Dagger engine 计算出执行所需操作的**有向无环图（DAG）**。写作本文时，Dagger 提供 [Go](https://docs.dagger.io/sdk/go)、[Python](https://docs.dagger.io/sdk/python) 和 [NodeJS](https://docs.dagger.io/sdk/nodejs) 三种 SDK。

> 💡 **译注**：Dagger 的关键设计是把「流水线定义」和「执行环境」解耦：SDK 调用在客户端只是构建出一张操作图，真正执行发生在 Dagger engine 里，每个步骤都跑在独立的容器中，并且图是惰性求值、按依赖缓存结果的。这就是为什么同一条流水线在本地和 CI 上行为一致——不存在「我这能跑，CI 上不行」。

#### Dagger 流水线示例

由于 Dagger 允许你用任意喜欢的语言来写流水线，我们快速看一下 [Dagger Python SDK](https://docs.dagger.io/sdk/python) 的用法。安装 SDK 后，新建一个类似下面的 Python 文件：

```python
"""Execute a command."""

import sys

import anyio
import dagger


async def test():
    async with dagger.Connection(dagger.Config(log_output=sys.stderr)) as client:
        python = (
            client.container()
            # pull container
            .from_("python:3.11-slim-buster")
            # get Python version
            .with_exec(["python", "-V"])
        )

        # execute
        version = await python.stdout()
        print(f"Hello from Dagger and {version}")


anyio.run(test)
```

上面的文件创建了一个 Dagger client，作为与 Dagger Engine 交互的接口。它还从镜像（这里是 Python 3.11 slim）初始化了一个新容器，返回容器对象；随后用这个容器执行指定的命令。

用 `dagger run python test.py` 执行它，就会创建容器、执行命令并返回结果：

```
Hello from Dagger and Python 3.11.1
```

你可以按工作负载需要给容器配置各种参数，Dagger 会用容器把它们创建出来，因此每次都能得到一致的环境。

#### Dagger 的好处

Dagger 让开发者更容易把流水线当作代码来写，并始终提供一致的环境。以下是它区别于其他方案的一些优势：

- **可移植性**：Dagger 最大的优势是可移植。你用 Dagger 创建的工作流可以在本地机器、任何容器托管服务或服务器上执行，无需大改配置，部署因此更顺畅、更一致。
- **跨语言支持**：Dagger 支持用你偏好的语言编写工作流，这让团队能复用彼此的工具与资源，而不用再学一门新语言。多元的团队可以各用自己的技术栈协作，没有学习新东西的认知负担，开发周期因此加快。

想了解更多用 Dagger 创建工作流的内容，请参考 [Dagger 文档](https://docs.dagger.io/)。

以上就是一些流行的、可用于描述工作负载的开源工具。我们理解并非所有人的工作负载需求都一样——但这是否意味着你该自研一套工具来定义和管理工作负载呢？

## 开源工具还是自研：工作负载规范怎么选

本文前面讨论的都是开源方案。但并非所有情况都能被现成方案覆盖，这时你可能会考虑针对自己的需求造点什么。

然而，在开源方案与自研（Do-It-Yourself）方案之间做选择可能很关键。自研看起来很有吸引力——一切尽在掌控——但它可能带来额外的责任。

比如，构建并维护一套自研方案会消耗团队生产力，把注意力从核心开发任务上引开。此外，自研方案往往需要持续维护与更新，一旦跟不上，就可能带来安全漏洞与兼容性问题。

以下是几点关于**为什么选开源方案更好**的想法。

### 更优的资源利用

如果你选择自研一套工作负载规范工具，很可能要投入大量时间与资源。不只是构建需要资源，维护同样需要。自研方案需要持续投入来处理 bug、实现新特性、适应变化的需求。

### 借鉴最佳实践

自研方案也许能满足你的需求，但你可能错过业界的最佳实践。因此你可能在效率与质量上做出妥协。这样的工具可能缺少若干优化，导致结果不够高效。

### 避免重复造轮子

既然已有高效且功能丰富的现成方案，为什么要从零开始？选择开源方案让你能直接用一个打磨成熟的产品，省下时间与资源，并获得行业最佳实践、社区支持与专业经验。还想再造一次轮子吗？

## 小结

随着环境数量增加，开发者常常要学习每个环境的细节才能部署应用。这正是工作负载规范的用武之地：它定义一份蓝图，让开发者只写一份规范，就能把应用部署到不同环境，而无需额外的认知负担。

Score、Acorn、Dagger 这类工具通过提升开发者生产力，简化了工作负载规范的创建过程。这些开源工具帮助开发者与 DevOps 团队轻松地把工作负载部署到不同环境。

自研方案虽然诱人，但开源方案提供业界领先的功能，同时节省你的时间与精力。也正是在这里，[InfraCloud 可以提供定制化方案](https://www.infracloud.io/platform-engineering-consulting/)来帮你管理工作负载。

另外，欢迎就本文以及平台工程的话题与我交流。可以通过 [LinkedIn](https://www.linkedin.com/in/atulpriyasharma) 或 [Twitter](https://twitter.com/TheTechMaharaj) 联系我。

## 总结

- **工作负载规范解决的是「意图与实现分离」**，不是又一个 YAML 方言；它的价值在于同一份声明可以落到 Compose、Helm、Kubernetes 等不同执行环境。
- **三种工具其实对应三种抽象层次**：Score 是「规范 + 翻译器」，Acorn 是「应用打包 + 运行」，Dagger 是「流水线即代码」。它们不互斥，可以同时出现在一个平台里。
- **选型的判断依据是团队已有的技术栈**：已经在写 Helm chart 的团队从 Score 切入摩擦最小；想让开发者完全不碰 Kubernetes 细节，Acorn 更彻底；流水线本身要编程化的，看 Dagger。
- **自研的隐性成本在「长期」**：不是写不出来，而是持续维护、跟进上游 API 变化、补齐最佳实践，这些都会稀释平台团队真正该做的抽象设计。
- 适用边界要清楚：这些都是「定义与交付」层的工具，不解决运行时编排、网络策略、可观测性——那些仍要回到 Kubernetes 与周边生态。
- 一句话：先用一份平台无关的规范把「要什么」写清楚，再让实现去决定「怎么给」。
