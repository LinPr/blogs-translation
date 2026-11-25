# KubeVela：通往云原生应用与平台工程之路

> 原文标题：KubeVela: the road to cloud native application and platform engineering
> 原文链接：https://www.cncf.io/blog/2023/03/31/kubevela-the-road-to-cloud-native-application-and-platform-engineering/
> 发布日期：2023-03-31
> 原文作者：Da Yin（阿里云工程师、KubeVela maintainer）

---

## 核心要点

- OAM（Open Application Model）由微软与阿里云共同推动，把应用抽象为 **Component**（跑什么）+ **Trait**（附加什么能力），且最初刻意不与 Kubernetes 实现绑定。
- KubeVela 是 OAM 在 Kubernetes 上的实现，用 **CUE** 做模板，把类型下沉为 `ComponentDefinition` / `TraitDefinition`，从而把「平台能力」与「应用定义」拆给两类角色。
- Trait 常需要反向修改 Component 渲染出的工作负载（如同时建 Service 并在 Deployment 上开端口），CUE 本身做不到，KubeVela 通过扩展 CUE 实现了这一点。
- 交付层用 **Workflow** + `WorkflowStepDefinition`（同样用 CUE 定义）编排多集群、人工审核、差异化发布，多应用场景再抽象为 **Pipeline**。
- 交付完成后仍持续 reconcile 消除配置漂移，并内置版本管理、权限控制、资源共享、垃圾回收等尚未进入 OAM 规范的能力。
- 2022 年 KubeVela 成为 CNCF 孵化项目，但 OAM 规范本身的演进放缓：**Workflow**、**Policy** 等扩展概念还在等待更多工业实践反馈。

## 导读

这篇文章回答一个具体问题：在 Kubernetes 已经普及、Helm Chart 已经解决「打包分发」之后，为什么还需要一层「应用模型」。作者是 KubeVela 的 maintainer，他从 Kubernetes 原语「面向实现而非面向目的」的缺陷出发，拆解 OAM 的 Component 与 Trait 两个概念，再落到 KubeVela 在抽象、交付、管理三条轨道上的工程实现。文中最有价值的部分是职责边界的划分——平台工程师写 `X-Definition`，应用开发者只组合 `Application`，以及它为什么选择 CUE 而不是继续用文本模板。你可以把它当作一篇「应用模型设计的取舍记录」来读，而不只是产品介绍。

---

## 背景

追溯到 2019 年，Kubernetes 正逐渐被广泛采纳为部署与管理基础设施的事实标准。越来越多的平台工程师开始在 Kubernetes 之上构建平台，并向自己的最终用户提供服务。容器化部署与声明式配置，极大地降低了复杂系统运维的难度。

然而，当一个集群里承载着成千上万的工作负载及相关资源时，运维者很难辨识出逻辑拓扑，也难以基于它们之间的内部关系做出恰当而准确的管理。

与此同时，Helm 或 Kustomize 这类工具已经探索出了打包与交付 Kubernetes 资源的方案。这些方案被证明非常有效，Helm Chart 如今显然是 Kubernetes 世界里，把制品与构建好的镜像一起发布、分发的最主流方式。

另一方面，各类项目也开始了「定义应用」的探索。这些尝试不再只是简单地打包资源，而是从更自上而下的视角寻找方案。与「把离散对象分组以便使用」相比，应用被设计用来弥合应用使用者与底层基础设施之间的认知鸿沟。[Open Application Model（OAM）](https://oam.dev/)的诞生，以及它的实现 KubeVela，正是从这里开始。

*OAM 的提出，是为了弥合应用开发者与底层基础设施使用之间的鸿沟。*

## 应用模型的诞生

Open Application Model（OAM）由微软与阿里云共同支持，目的是为「一个云原生应用应该长什么样」给出理论模型。它最初就被设计为不与 Kubernetes 实现绑定，并倾向于为应用运维提供统一的接口。

OAM 提出 **Component** 与 **Trait** 两个概念，对应用的架构做抽象。对原生 Kubernetes 用户来说，这是很大的变化，但它有其原因。

在 Kubernetes 中，Deployment 或 Service 这类资源关注的是「实现」。每一种资源类型提供特定的功能：一些偏底层的能力，比如运行容器，落在 Pod 这样的基础单元上；一些建立在更底层之上的高层能力，比如编排容器、处理回滚，则落在 Deployment 或 StatefulSet 上。毫无疑问，这个「为平台构建者而生的平台」取得了巨大成功。但对应用开发者而言，社区实际上在迫使他们变成 Kubernetes 专家才能把事做成。此外，对底层资源的理解若只停留在表面，错误的操作还可能带来相当大的风险。

### Component

OAM 选择了一个不同的起点：究竟是什么构成了一个应用？应用开发者真正需要的是什么？

**某种能把应用跑起来的东西。** 这毫无疑问是应用的核心部分。在 Kubernetes 内部，它可以是 Deployment、Pod 或其他东西；在 Kubernetes 之外，它可以是 Docker 容器、虚拟机或云上的执行引擎。99.9% 的应用开发者做的事情就是写程序并把它跑起来。OAM 把「运行应用的那一整套东西」定义为 **Component**。它并不只是一组资源；没有 **Component**，你就无从知道这个应用是用来做什么的。

```yaml
apiVersion: core.oam.dev/v1beta1
kind: Application
metadata:
  name: webserver-demo
spec:
  components:
    - name: hello-world
      type: webserver               # claim to deploy webserver component definition
      properties:                   # setting parameter values
        image: crccheck/hello-world
        port: 8000                  # this port will be automatically exposed to public
        env:
        - name: "foo"
          value: "bar"
        cpu: "100m"
```

*一个 OAM 应用中的 Component 示例*

随着微服务越来越普遍，大量应用开发者开始把巨大的单体程序拆成小块。在 OAM 的定义里，每一个可运行的部分都可以被建模为一个 **Component**，它们合在一起构成一个完整的 OAM **Application**。它们之间的内部逻辑关系，同样在 **Component** 内部被勾勒出来。

### Trait

要让一个应用正常运行，还需要其他东西。例如在 Kubernetes 中，我们有 Service、ConfigMap、PersistentVolumeClaim 以及许多其他资源，为 Deployment 提供特定的能力。但这些资源是为满足某些技术需求而创建的，并非面向目的。ConfigMap 为 Kubernetes 用户提供了存储配置数据的方式，但要让容器真正用上这份配置，用户还得在 Deployment 里加 volume 段、设置容器参数或环境变量。

如果我们再换一次视角，想想应用开发者在使用这些资源时真正想做什么，大概会得出这样一个结论：很多资源实际上是在为应用的 **Component** 提供额外能力。Service 或 Ingress 对象是为了给应用提供访问入口；PersistentVolumeClaim 以及 Deployment 里的 volume 段是为了提供存储；Prometheus 的 ServiceMonitor 这类第三方对象是为了提供观测规则。这些为提供能力而存在的辅助资源与修改，在 OAM 中被定义为 **Trait**。

**Trait** 不能独立工作。这些能力附着在 **Component** 上，起到装饰作用。没有它，应用的主要目的不会改变，但会变成一个不完整的应用。

```yaml
apiVersion: core.oam.dev/v1beta1
kind: Application
metadata:
  name: my-example-app
spec:
  components:
    - name: publicweb
      type: web-ui
      properties: # properties targeting component parameters.
        image: example/web-ui:v1.0.2@sha256:verytrustworthyhash
        param_1: "enabled" # param_1 is defined on the web-ui component
      traits:
        - type: ingress # ingress trait providing a public endpoint for the publicweb component of the application.
          properties: # properties are defined by the trait CRD spec. This example assumes path and port.
            path: /
            port: 8080
    - name: backend
      type: company/test-backend # test-backend is referenced from other namespace
      properties:
        debug: "true" # debug is a parameter defined in the test-backend component.
      traits:
        - type: scaler # scaler trait to specify the number of replicas for the backend component
          properties:
            replicas: 4
```

*一个包含两个 Component、并各自挂载 Trait 的 OAM 应用示例*

### 还有更多

除了主要从功能角度描述应用的 **Component** 与 **Trait**，还有其他东西在不同层面上为应用服务。

每个应用可以包含多个原子功能单元，也就是 **Component**；每个 **Component** 又可以被若干 **Trait** 装饰。如果我们想定义一些应用级别的行为或策略——它们与运行中的 **Component** 没有清晰的一一对应关系——那么应用定义还需要更多内容。

到目前为止，OAM 对这一部分建模还没有决定性的方案。**Scope**、**Policy**、**Workflow** 等概念被提出：**Scope** 用来定义应用的使用范围，**Policy** 用来描述通用策略与行为，**Workflow** 关注应用的交付环节。其中一部分已在 KubeVela 中被采用——KubeVela 是 OAM 基于 Kubernetes 的实现之一，它让我们能用真实世界的实践来驱动设计。

## 从理论到实践

Open Application Model 规范从概念上为那些希望从应用开发者视角建模应用、构建平台的开发者提供了指引。包括 [KubeVela](https://kubevela.io/)、[Crossplane](https://github.com/crossplane/oam-kubernetes-runtime)、[Verrazzano](https://verrazzano.io/latest/) 和 [Intuit](https://thenewstack.io/how-intuits-platform-engineering-team-chose-an-app-definition/) 在内的采用者，在过去几年里做了各种尝试。部分由于技术限制，尽管 OAM 规范被提出时是基础设施无关的，但迄今为止大多数实现都基于 Kubernetes。

回望历史后可以总结出：应用建模在 Kubernetes 上尤其关键。在把 OAM 规范落到 Kubernetes 上时，KubeVela 做了大量工作来处理各种细节技术问题，可以归为三条不同的轨道：抽象、交付与管理。

### 抽象

OAM 中的 **Component** 定义了应用的运行实例。不同类型的 **Component** 对应不同类型的运行实例，在 Kubernetes 上就对应不同的工作负载实现，比如 Deployment 或 StatefulSet。KubeVela 把这些「类型」声明为 **ComponentDefinition**，并引入 [CUE](https://cuelang.org/) 作为可扩展的方案。CUE 用于为 Kubernetes 资源做模板化，平台构建者因此可以做任意定制。

下图是从应用声明到实际资源的路径，也是「抽象」这一层的落点：

{{< figure src="/images/posts/cncf/357-kubevela-the-road-to-cloud-native-application-and-platform-engineering/01-model-to-resource.svg"
    caption="KubeVela 的渲染链路：Application 中的 Component 与 Trait 由平台方定义的 X-Definition（CUE 模板）渲染成 Kubernetes 资源，再由 Workflow 按 dependsOn 交付，最后由控制器持续调谐。" >}}

*KubeVela 借助 CUE 为 Component 与 Trait 做模板化。*

就 **Trait** 而言，抽象方式类似，也就是用 **TraitDefinition** 声明不同类型。与 **Component** 的关键差异之一是：某些类型的 **Trait** 需要对 **ComponentDefinition** 抽象出的资源做修改。例如，要暴露端口，我们需要同时新增 Service 对象并在 Deployment 的 spec 里暴露端口。CUE 本身并不提供这种能力，而 KubeVela 通过对 CUE 做扩展，设法实现了它。

> 💡 **译注**：为什么这里非 CUE 不可，而不是继续用 Helm 的 Go template？因为 Trait 要做的不是「渲染一份新模板」，而是「在别人已经渲染出的对象上打补丁」。文本模板只能拼字符串，无法对一份已存在的 YAML 做字段级合并；CUE 的 unify 语义天然支持「把两个结构合并成一个」，还能带类型与约束校验。这正是一个 Trait 需要同时改 Service 和 Deployment 时的核心诉求。

除了静态渲染，KubeVela 的抽象层还是运行时感知的（runtime-aware）。这意味着渲染逻辑可以根据运行环境变化，例如它当前所对接的 Kubernetes 版本。当 KubeVela 被用作跨集群的统一控制面时，这一点尤其有用。

*在传统系统里，应用开发者需要自己应对跨集群的版本升级。*

总结一下：与 Helm Chart 使用 Go Template，或通过 Kustomization 做 spec overlay 类似，KubeVela 抽象层的实现在技术上并没有巨大差异。但另一方面，KubeVela 把这些抽象固化为 **ComponentDefinition** 与 **TraitDefinition** 以便复用。相比用 Helm Chart 直接对整个应用做模板化，这给平台构建者提供了更细粒度的选择空间。这反过来也在平台工程师与应用开发者之间划出了更清晰的职责边界：前者在 **X-Definition** 上工作，后者在 **Application** 上工作。

下图对比了两种抽象粒度，差别不在模板语法，而在「谁能改哪一层」：

{{< figure src="/images/posts/cncf/357-kubevela-the-road-to-cloud-native-application-and-platform-engineering/02-abstraction-compare.svg"
    caption="以整包为单位的模板化，与以 Component/Trait 类型为单位的抽象，区别在于职责边界：前者的参数面即整个 values.yaml，后者由平台方以 X-Definition 收口。" >}}

*KubeVela 把抽象的实现交给平台工程师，应用开发者则用预定义好的 Component 与 Trait 类型来组合 Application。*

### 交付

抽象层主要解决应用的构建、打包与分发。当事情推进到「交付应用、并把它们作为一个整体」时，情况会复杂得多。在 KubeVela 中，应用整体被当作交付的基本单元。一个应用内部不同 **Component** 之间的内部关系，可以决定这些 **Component** 应该按什么顺序交付，这些关系由 `dependsOn` 字段表达。

除了下发资源，应用交付有时还涉及更多内容，比如风险较高的生产发布需要人工审核、自动交付完成后发通知、跨多集群的差异化交付等等。为了让用户能自定义交付流程，KubeVela 在应用模型里加入了 **Workflow**，其中 **WorkflowStepDefinition** 借助 CUE 来定义原子执行单元。

*KubeVela 提供了一致、可编程、声明式的工作流来编排应用交付过程。*

有些用户还会遇到需要交付多个相互关联应用的场景，KubeVela 为此提供了更高层的方案，称为 **Pipeline**。

另一个经常被争论的问题是：应用模型是否应该与交付一起设计。Tekton、Argo Workflow 这类独立的交付工具已经出现了多年，Jenkins、GitHub Actions 等其他 CI 工具也在不断演进以支持各种交付场景。KubeVela 在把应用模型与交付过程结合这件事上做了开创性的尝试，因为它认为这种方法才是把应用模型落到生产使用的可行方案。但 OAM 规范的演进因此受到牵制——理论建模的答案仍在等待更广泛的讨论。

### 管理

应用模型不只用于交付。声明出来的状态始终是被需要的，所以实践中应用模型也被用于 KubeVela 的一致性调谐（reconciliation）。交付过程成功完成后，KubeVela 确保实际状态与期望状态之间不出现漂移，这与 Kubernetes 面向最终状态的哲学一致。

*KubeVela 持续确保已交付应用不出现配置漂移。*

此外，KubeVela 还内置了许多其他管理动作，包括版本管理、权限控制、资源共享与垃圾回收。这些目前尚未被纳入 OAM 规范，但被视为通用能力，未来可能成为 OAM 规范的一部分。

总的来说，为了满足在 Kubernetes 上使用应用的各种需求，KubeVela 在 OAM 之外做了持续尝试，探索更多运维应用的可能方式。

如果你对更多技术细节感兴趣，请参阅[这篇博客](https://kubevela.net/blog/2022/11/29/retro-2022)。

## 未来

很多人问过，为什么 OAM 最近似乎停止了演进。对于主要关心生产使用的人来说，答案是：作为 OAM 的实现，KubeVela 一直在演进，用户数量在增长，而且它刚刚成为 CNCF 孵化项目。

至于理论模型，KubeVela 仍在等待来自工业界使用的更多反馈与证据，之后才会把 **Workflow**、**Policy** 这类额外增加的概念提回 OAM 规范。希望有更多人借助 CNCF 加入社区，让在当今混合、多云环境中部署与运维应用变得更容易、更快速、更可靠。

---

## 总结

- **应用模型解决的是认知问题，不是渲染问题。** Helm 已经解决了「怎么把一堆 YAML 发出去」，OAM 要解决的是「应用开发者不需要知道这是一堆 YAML」。
- **Component 与 Trait 的边界在于「是否改变应用的主要目的」**：Component 定义跑什么，Trait 只是附着其上的装饰，去掉 Trait 应用会不完整，但不会变成另一个应用。
- **职责边界比技术选型更重要。** 平台工程师写 `ComponentDefinition` / `TraitDefinition`，应用开发者只组合 `Application`，这条边界是 KubeVela 相对「整包 Chart」最实质的差异。
- **Trait 需要反向 patch 是这套设计的技术难点**：文本模板做不到字段级合并，这也是 KubeVela 必须选 CUE 并对它做扩展的原因。
- **把交付与调谐拉进应用模型是一把双刃剑**：它让模型能覆盖生产落地，但也让模型本身的演进与 OAM 规范的演进互相牵制。
- 一句话概括：OAM 定义了「应用该长什么样」，KubeVela 证明了「在 Kubernetes 上可以这样长」，而规范层面的收敛仍在进行中。
