# 介绍 Kubebuilder：一个用 CRD 构建 Kubernetes API 的 SDK

> 原文标题：Introducing Kubebuilder: an SDK for building Kubernetes APIs using CRDs
> 原文链接：https://kubernetes.io/blog/2018/08/10/introducing-kubebuilder-an-sdk-for-building-kubernetes-apis-using-crds/
> 发布日期：2018-08-10

---

## 核心要点

- Kubebuilder 是构建在 `controller-runtime` 之上的开发套件，用 CRD 快速构建并发布 Kubernetes API 与 Controller，目标是把「自己从头撸一遍」变成「脚手架 + 填业务逻辑」。
- 一个「Hello World」Controller 只需三步：`kubebuilder init` 建项目、`kubebuilder create api` 定义 API、`make install & make run` 构建运行。
- 脚手架不只生成 API 与 Controller 骨架，还一并生成集成测试、RBAC 规则、Dockerfile 与 Makefile，把过去最容易漏掉的样板补齐。
- 发布同样只有两步：`make docker-build` + `make docker-push` 出镜像，`make deploy` 把 API 部署进集群。
- 这套模式就是 Operator：把 MySQL、Spark、Cassandra 这类应用的运维知识写进一个应用专属的 API，用户用 `kubectl` 以声明式方式管理它们。
- 项目隶属 SIG API Machinery，由 Google、Red Hat、VMware、Huawei 等公司的贡献者共同开发。

## 导读

在 Kubernetes 里跑 MySQL 不难，难的是让 MySQL「像 Deployment 一样」被管理：扩容后要重新配置副本、要定时备份、主库挂了要自动切换。这些知识过去散落在运维脚本、Helm chart 和人的记忆里。Kubebuilder 给出的答案是把它编码成一个应用专属的 Kubernetes API——`MySQL` 成为和 `Deployment` 平级的资源类型，而调和管理逻辑的 Controller 用一套被验证过的脚手架来写。这篇发布公告本身不长，但它给出的开发流程值得记住：三步脚手架、两步发布，把「写一个 Operator」从需要精通 API machinery 的门槛，降到只需要专注业务逻辑。

---

我们怎样才能让 MySQL、Spark 和 Cassandra 这类应用像 Kubernetes 的 Deployment 和 Pod 一样自我管理？又怎样才能把这些应用配置成自己的第一类 API，而不是一堆 StatefulSet、Service 和 ConfigMap 的集合？

我们一直在做这方面的解决方案，很高兴介绍 [*kubebuilder*](https://github.com/kubernetes-sigs/kubebuilder)：一套完整的开发套件，用于借助 CRD 快速构建并发布 Kubernetes API 与 Controller。Kubebuilder 为项目与 API 定义生成脚手架，并构建在 [controller-runtime](https://github.com/kubernetes-sigs/controller-runtime) 库之上。

### 为什么需要 Kubebuilder 与 Kubernetes API？

应用和集群资源通常都需要一些运维工作——无论是用新副本替换失败的副本，还是在重新分片数据的同时调整副本数量。运行 MySQL 应用可能需要安排备份、在扩容后重新配置副本、建立故障检测与修复机制等等。

在 Kubernetes API 模型下，管理逻辑被直接嵌入到一个应用专属的 Kubernetes API 中，比如一个「MySQL」API。用户随后通过 YAML 配置、借助 kubectl 这类工具以声明式方式管理该应用，就像他们管理 Kubernetes 对象一样。这种做法被称为 Application Controller，也叫 Operator。Controller 是支撑 Kubernetes 核心 API 的一种强大技术，除了应用之外，它还可以用来构建许多种类的解决方案，比如 Autoscaler、Workload API、Configuration API、CI/CD 系统等等。

然而，尽管先行者已经可以在裸的 API machinery 之上构建新的 Controller，那也是一种 DIY 式的「从零开始」体验：开发者必须了解 Kubernetes 库实现的底层细节，手写样板代码，并自行封装集成测试、RBAC 配置、文档等方案。Kubebuilder 通过应用构建 Kubernetes 核心 API 过程中积累的经验，让这种体验变得简单轻松。

### 开始构建 Application Controller 与 Kubernetes API

通过为创建 Controller 与 Kubernetes API 提供一套有明确主张、结构化的方案，开发者获得了「开箱即用」的体验，而这套体验沿用了开发 Kubernetes 核心 API 时学到的经验与最佳实践。用 `kubebuilder` 创建一个新的「Hello World」Controller 就这么简单：

1. 用 `kubebuilder init` 创建项目
2. 用 `kubebuilder create api` 定义一个新的 API
3. 用 `make install & make run` 构建并运行提供的 main 函数

这会为用户生成待修改的 API 与 Controller 脚手架，同时生成集成测试、RBAC 规则、Dockerfile、Makefile 等。

在把实现加入项目之后，用户通过以下方式创建用于发布 API 的产物：

1. 用 `make docker-build` 和 `make docker-push` 命令，从提供的 Dockerfile 构建并推送容器镜像
2. 用 `make deploy` 命令部署 API

无论你已经是 Controller 的爱好者，还是只想弄明白大家在热议什么，都可以看看 [kubebuilder 仓库](https://github.com/kubernetes-sigs/kubebuilder)，或者翻一翻 [kubebuilder book](https://book.kubebuilder.io) 里的示例，了解构建 Controller 有多简单轻松。

{{< figure src="/images/posts/kubernetes/234-introducing-kubebuilder-an-sdk-for-building-kubernetes-apis-using-crds/01-scaffold-flow.svg"
    caption="kubebuilder 的开发与发布流程：init、create api、make install & make run 三步得到可运行的 Controller，再用 docker-build / docker-push / deploy 三步把 API 交给集群；RBAC、集成测试、Dockerfile、Makefile 都由脚手架生成。" >}}

> 💡 **译注**：为什么这件事值得单独做一个 SDK？因为「写一个 Controller」的难点从来不是那几十行 `Reconcile` 逻辑，而是它周围的一整圈配套：如何把 CRD 装进集群、如何为 Controller 生成最小权限的 RBAC、如何写集成测试、如何把镜像构建进部署流程。这些环节每一个都不难，但每一个都容易做错，且做错之后往往以「权限不足」「测试跑不起来」这类间接症状暴露。Kubebuilder 的价值在于把这些「周边」变成脚手架的一部分：它替你做了一遍被 Kubernetes 核心 API 验证过的选择，于是你可以只关心业务逻辑，而不是 API machinery 的细节。

### 参与其中

Kubebuilder 是 [SIG API Machinery](https://github.com/kubernetes/community/tree/master/sig-api-machinery) 下的项目，正由来自 Google、Red Hat、VMware、Huawei 等多家公司的贡献者积极开发。欢迎通过以下渠道给我们反馈、参与进来：

- Kubebuilder 的 [Slack 聊天室](https://slack.k8s.io/#kubebuilder)
- SIG 的[邮件列表](https://groups.google.com/forum/#!forum/kubernetes-sig-api-machinery)
- [GitHub issues](https://github.com/kubernetes-sigs/kubebuilder/issues/new)
- 在 [kubebuilder 仓库](https://github.com/kubernetes-sigs/kubebuilder)提交 pull request

---

## 总结

- **Operator 的本质是把运维知识变成一个 API**：`MySQL` 成为与 `Deployment` 平级的资源类型，用户声明「我要一个三副本、每天备份的 MySQL」，而不是自己拼 StatefulSet + Service + ConfigMap + CronJob。
- **Kubebuilder 站在 controller-runtime 之上**：前者负责脚手架与代码生成，后者提供 watch、缓存与调和的运行时。理解这个分工，出问题时才知道该往哪一层找。
- **脚手架省下的是「周边」而不是「核心」**：RBAC、集成测试、Dockerfile、Makefile 都由生成器给你，但 `Reconcile` 里的业务逻辑仍然要自己写——这也正是这个工具的价值边界。
- **三步开发、三步发布**：`init` → `create api` → `make install & make run`；`docker-build` → `docker-push` → `deploy`。流程短，意味着反馈快，也意味着每一步都该进 CI。
- **适合的场景**：需要自定义运维逻辑的有状态服务、Autoscaler、配置下发、CI/CD 系统的控制面；不适合只是把几个原生对象打包在一起——那用 Helm 或 Kustomize 更划算。
