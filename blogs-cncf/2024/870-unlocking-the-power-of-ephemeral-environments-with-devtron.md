# 用 Devtron 释放临时环境（ephemeral environment）的威力

> 原文标题：Unlocking the power of ephemeral environments with Devtron
> 原文链接：https://www.cncf.io/blog/2024/07/12/unlocking-the-power-of-ephemeral-environments-with-devtron/
> 发布日期：2024-07-12
> 原文作者：Abhinav Dubey

---

## 核心要点

- 临时环境（ephemeral environment）的价值不在「多一套环境」，而在把环境变成随分支创建、随任务结束消失的流水线产物。
- 成本差距相当可观：`dev-env`、`non-prod` 这类低端环境的开销可能达到生产环境的五倍，而它们恰恰最常被闲置。
- 传统脚本方案（Terraform / Ansible 拉起整机或整集群）能自动化但仍然慢、仍然要 DevOps 介入、仍然要靠人记得删除。
- 在 Kubernetes 上改用 namespace 做隔离，创建从分钟级降到秒级，不必为每条分支准备独立集群。
- 真正让闲置成本归零的是「缩到零」：Devtron 的路径是从 chart store 装 KEDA HTTP Add-on，再用 `HTTPScaledObject` 让环境按 HTTP 请求自动扩容、空闲缩回 0 副本。
- 云上叠加 spot 实例，原文给出的成本节省区间是 70–90%，前提是环境本身能接受中断。

## 导读

这篇文章要回答的是：为一个特性分支或一次测试拉起一整套环境，怎样才能既快又便宜。作者先算清传统方案的账——脚本能自动化，但拉起的是一整台机器或一整个集群，等待时间长、生命周期容易失控；然后指出 Kubernetes 的 namespace 提供了更轻的隔离单位，配上 KEDA 的事件驱动伸缩就能做到「有请求才起、没请求就归零」。最后用 Devtron 的六个操作步骤演示了这套组合拳怎么落地。读完后你能判断自己的团队该不该上临时环境，以及最小可行的实现路径是什么。

---

TL;DR：这篇博客讲的是用 Devtron 做临时环境会容易很多——降低复杂度、把流程自动化，并优化基础设施成本。

在软件开发的世界里，**临时环境（ephemeral environment）** 是为特定目的（例如测试或预发布新特性）而存在的临时搭建。这类环境生命周期很短，只在用例存续期间存在——比如测试一条特性分支——用完就拆掉。

临时环境与传统的静态环境形成对照。静态环境是长期存在的，容易造成效率低下，尤其是在利用率不足的时候。临时环境提供了一种动态方式：开发者可以按需创建一个隔离环境，而不影响主代码库或其他正在进行的开发活动。

## 临时环境的技术价值与商业价值

临时环境在不同方面都能带来明显优势，具体如下：

- **成本效率**：只在需要时创建环境、用完即拆，组织就不必为闲置资源付费。对那些 `dev-env`、`non-prod` 这类低端环境开销可能达到生产环境五倍的公司来说，这一点尤其划算。
- **敏捷与速度**：开发者可以快速拉起环境来测试新特性或修 bug，不用排队等共享环境的访问权限。这种敏捷性会加快开发周期与上市时间。
- **降低风险**：在隔离环境里测试，可以确保不稳定的代码不影响系统其余部分，降低缺陷流入生产的风险。

## 临时环境适合你吗？

要判断临时环境是否适合你的组织，需要同时考虑开发需求和组织的目标。关键问题包括：

- 你的开发团队是否经常需要隔离环境来做测试？
- 你是否想优化与生产之外环境相关的成本？
- 是否有提升部署速度、降低生产风险的需求？

如果以上任一问题回答「是」，临时环境可能对你很有价值。

继续阅读

- 与 Devtron 一起[精通 DevSecOps](https://www.cncf.io/blog/2024/06/20/mastering-devsecops-with-devtron-a-strategic-approach/)
- 在 Devtron 上用 Flagger 和 Istio 做[金丝雀发布](https://www.cncf.io/blog/2023/08/23/canary-deployment-with-flagger-and-istio-on-devtron/)
- 选对[自动伸缩工具](https://www.cncf.io/blog/2024/05/22/aws-karpenter-vs-kubernetes-cluster-autoscaler-choosing-the-right-auto-scaling-tool/)
- 现在就注册 [KubeCon + CloudNativeCon North America 2024](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/register/)

## 临时环境的传统做法

如前所述，临时环境是短生命周期环境，任务完成即创建、即销毁。我们可以写 Terraform、Ansible 或者 python/shell 脚本，拉起一整套全新的环境——可能是虚拟机，也可能是 Kubernetes 集群。尽管自动化可以实现，这种做法仍有几个缺点：

- **发布延迟**：把整套基础设施拉起来所需的时间，会导致特性测试或 bug 修复的健全性检查被推迟，进而拉长上市时间。
- **复杂度高**：为不同阶段编写和维护标准化环境的脚本，既复杂又容易出错。
- **需要人工介入**：即便有自动化脚本，按应用的特定需求配置和安装依赖时往往仍需人工操作，增加了准备时间。
- **依赖 DevOps**：开发者通常不具备 Terraform 或 Ansible 这类工具的专业能力，只能依赖 DevOps 或 SRE 团队来改配置、装依赖，这会拖慢开发进度。
- **资源管理**：管理临时环境的生命周期很有挑战。任务完成后这些环境必须被删掉，否则就会浪费资源、抬高成本。
- **基础设施成本高**：拉起并维护临时环境的成本，尤其在云上，会显著抬高整体基础设施支出。

## 重新思考临时环境

放到 Kubernetes 语境下，搭建临时环境比传统做法容易得多。Kubernetes 有个很好的东西叫 namespace，它对一组资源做逻辑隔离，让工作负载在同一个集群内部彼此隔离。

借助 namespace 和更进阶的自动伸缩方式，创建一个成本可控、复杂度更低、能在需要时动态拉起、不用时休眠的临时环境，就变得容易得多。

下图对比两种做法的资源边界：

{{< figure src="/images/posts/cncf/870-unlocking-the-power-of-ephemeral-environments-with-devtron/01-approach-compare.svg"
    caption="两代做法对比：左侧为每条分支拉起独立集群或虚拟机，隔离彻底但创建慢、闲置贵；右侧在同一集群内用 namespace 划分，配合 KEDA 把副本数在 0 与 N 之间自动摆动。" >}}

### 如何在 K8s 里手动搭一个临时环境？

搭临时环境，尤其在 Kubernetes 生态里，涉及几个关键步骤，用以确保敏捷、高效与成本可控。下面详细说明创建和管理这类临时环境的一套直接做法。

**Step 1：明确基础设施需求**
创建临时环境之前，必须先弄清被测应用或特性的具体需求。这包括所需的计算资源、依赖的服务，以及任何需要从生产环境复刻的依赖。

**Step 2：把环境搭建自动化**
自动化对管理临时环境至关重要，它保证环境能被高效地拉起和拆掉。可以用 Terraform 或 Ansible 这类工具把基础设施创建过程脚本化。在 Kubernetes 里，你可以通过 CI/CD 流水线自动化 namespace 的创建、容器镜像的部署和网络策略的配置。

**使用 Kubernetes namespace**
在 Kubernetes 中，namespace 提供了把集群资源划分给多个使用方的方式。每个临时环境都可以创建在自己的 namespace 里，从而把它运行的进程与资源同其他环境隔离开。

```
kubectl create namespace your-environment-name
```

**Step 3：部署应用**
namespace 就绪后，用 Kubernetes manifest 或 Helm chart 部署应用。这一步通常还涉及配置 config map 和 secret，让应用适配该环境。

```
kubectl apply -f your-application-deployment.yaml -n your-environment-name
```

或者用 Helm：

```
helm install your-application-release your-helm-chart/ -n your-environment-name
```

**Step 4：配置自动伸缩与监控**
为了优化成本与资源使用，要为应用工作负载配置自动伸缩。可以用 Kubernetes 的 Horizontal Pod Autoscaler（HPA），也可以用 KEDA 这类更进阶的工具，按流量或其他指标自动调整 Pod 数量。

```
apiVersion: autoscaling/v2beta2
kind: HorizontalPodAutoscaler
metadata:
  name: your-application-hpa
  namespace: your-environment-name
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: your-application-deployment
  minReplicas: 1
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 50
```

监控同样必不可少，用来跟踪这个临时环境的性能与健康状况。可以接入 Prometheus 做监控、Grafana 做可视化，来观察环境指标。

**Step 5：实现清理流程**
为确保资源不被浪费，要设置自动清理流程，在用完之后拆除环境。可以用 cron job 定时触发，也可以集成进 CI/CD 流水线，在测试完成时销毁环境：

```
kubectl delete namespace your-environment-name
```

或者用 Helm 做更可控的清理：

```
helm uninstall your-application-release -n your-environment-name
```

**Step 6：文档与培训**
最后，把整个流程写成文档，并对团队做培训。这样能确保每个人都理解如何高效使用临时环境，从而在最大化收益的同时，把潜在的中断或误用降到最低。

手工创建和删除 namespace、再把它集成进流水线，在开发者效率上可能是个大痛点。对 DevOps / SRE 工程师来说，集成 Grafana、Prometheus、Jenkins、ArgoCD、KEDA 等不同工具同样是件繁琐的事。一旦涉及自定义脚本，复杂度又上去了，人为出错的风险也高。借助 Devtron 简化的流程，自动化这件事会容易得多，既能提升开发者效率，也能减少对 DevOps / SRE 团队的高度依赖。

### Devtron 如何简化临时环境？

Devtron 通过现代化的仪表盘、简化的工作流、自动化以及有效的成本管理策略，增强了对临时环境的管理。关键特性如下：

- **namespace 利用率**：在 Kubernetes 中，namespace 提供逻辑隔离，让同一个集群里可以并存多个临时环境而无需额外成本。Devtron 利用这一点，把环境的搭建与拆除开销降到最小。
- **成本管理**：Devtron 实施了若干策略，例如利用 spot 实例、做资源规格优化（right-sizing），确保基础设施成本保持在最低水平。举例来说，使用 spot 实例相比标准价格最高可省 70–90%。
- **自动伸缩**：Devtron 采用 KEDA 这类工具做事件驱动的自动伸缩，确保资源被高效使用。环境可以在空闲时自动缩容、有需要时再扩容，进一步优化成本。
- **简化工作流**：Devtron 为所有 Kubernetes 操作提供了直观的仪表盘，提供 Kubernetes 原生 CI/CD 流水线，把大量脚本编写与多工具缝合的工作简化掉，从而打通端到端流程。

除此之外，还有很多因素让整个过程更顺畅，比如工作负载可见性、应用指标、配置管理等。

## 用 Devtron 搭建临时环境

Devtron 是一个为 Kubernetes 设计的软件分发平台。在它「让 Kubernetes 民主化」的使命里，临时环境只是众多让生活更轻松的特性之一。借助 Devtron 直观的仪表盘，Kubernetes 上的操作变得顺畅，临时环境也不例外。要开始使用临时环境，按下面的步骤操作。

Step 1：从 chart 市场安装 `keda-add-on-http`。进入 [charts store](https://docs.devtron.ai/usage/deploy-chart/overview-of-charts?ref=devtron.ai)，搜索 Keda，如下图你可以看到所有与 Keda 相关的 chart。选一个合适的 Helm chart 部署。如果想添加 charts store 里没有列出的 Helm chart，[可以看看这篇博客](https://devtron.ai/blog/helm-chart-deployment/)。

*原文图 1：KEDA HTTP Add-on 控制器*

Step 2：控制器安装成功后，你可以看到一个已部署 Helm chart 的聚合视图，以及它包含的资源。

*原文图 2：控制器部署成功*

Step 3：现在来为我的微服务 `payment-svc` 配置临时环境。为任何应用配置临时环境的流程都一样，你应该能够为不同应用配置/克隆这些工作流。进入 `Workflow Editor`，为你想部署应用的目标环境添加工作流——在我们的场景里是 `dev-testing` 环境，如下图。想进一步了解 Devtron 里的工作流，可以参考[官方文档](https://docs.devtron.ai/usage/applications/creating-application/workflow/ci-pipeline?ref=devtron.ai)。

*原文图 3：添加部署流水线*

Step 4：工作流创建完成后，Devtron 会自动为部署环境创建 `environment-overrides`。[Environment overrides](https://docs.devtron.ai/usage/applications/creating-application/environment-overrides?ref=devtron.ai) 帮你更高效地管理特定环境的 Kubernetes 配置。在 `environment override` > `dev-testing` 环境下，我们可以在部署模板里加入所需配置，这些配置会创建 `HttpScaledObject`，负责在收到任何 HTTP 请求时把环境动态拉起。

*原文图 4：配置 `HTTPScaledObject`*

Step 5：提供相关配置后，进入 `Build & Deploy` 区块，选择相应镜像，部署到 `dev-testing` 环境。部署成功后，你可以看到应用状态为 Healthy，部署的所有细节如下图。

*原文图 5：应用详情*

你还可以在资源分组视图里看到随部署一起创建的所有资源，并执行查看日志、事件、manifest，或者 exec 进终端等操作。在下图里你会注意到，我们有一个 Deployment 对象，但当前没有任何 Pod 在跑。这是因为没有 HTTP 请求打到给定主机名/服务上，工作负载已经被自动缩容了。

*原文图 6：Deployment 与 ReplicaSet*

Step 6：在 Devtron 仪表盘里，它会自动识别 ingress 的 host 并显示在仪表盘右上角的 `URLs` 区块（见原文图 5）；一旦有请求打到该主机名，它会自动扩容 Pod 并开始服务流量，如下图。

*原文图 7：动态扩容后的 Pod*

下图是这套按需伸缩的时序：

{{< figure src="/images/posts/cncf/870-unlocking-the-power-of-ephemeral-environments-with-devtron/02-http-scale-sequence.svg"
    caption="从零副本到可服务流量：HTTPScaledObject 拦截首个请求，KEDA 把 Deployment 从 0 拉到 1；空闲一段时间后 interceptor 判定无流量，再缩回 0。" >}}

> 💡 **译注**：为什么「缩到零」在 Kubernetes 上需要额外一层组件，而不是 HPA 直接搞定？标准 HPA 只能基于已有的指标（CPU、内存、自定义指标）做伸缩，而副本数为 0 时既没有 Pod 也没有指标，HPA 自己的规则就形成了死循环——没有流量→没有指标→无法判断该不该扩容→永远起不来。KEDA 的 HTTP Add-on 用 interceptor 在 Service 前面挂了常驻的代理：请求先到这里，代理据此把副本数从 0 拉起，同时把请求挂住等 Pod 就绪，然后再转发。代价是这条关键路径上多了一个必须高可用的组件，interceptor 挂了整个环境的冷启动入口就没了。

## 结论

临时环境为管理开发阶段提供了一种灵活、成本可控的方案，尤其在动态、快节奏的软件开发环境里。Devtron 的做法不仅简化了这类环境的管理，还提升了成本效率与部署敏捷度。

希望梳理开发流程、降低成本的组织，都应该考虑落地临时环境，尤其是已经在用 Kubernetes 的那些。有了 Devtron，这个过渡会更平滑，让团队能把更多精力放在创新上，而不是基础设施管理上。

如果有任何问题，欢迎加入我们的 [Discord 社区](https://discord.devtron.ai/?ref=devtron.ai)，很乐意解答。如果你喜欢 Devtron，不妨到 [GitHub 上给个 Star ⭐️](https://github.com/devtron-labs/devtron?ref=devtron.ai)。

---

## 总结

- **临时环境的收益来自「用多久付多久」**：它牺牲的是环境的持久性（每次重建都要付启动代价），换来的是闲置成本归零，因此适合特性分支、验收测试这类短周期场景。
- **Kubernetes 上最轻的隔离单位是 namespace，不是集群**：绝大多数团队的隔离需求（同名资源、网络策略、配额）在 namespace 层就能满足，为每条分支开集群是把成本放大了两三个数量级。
- **缩到零必须有人接管入口**：KEDA HTTP Add-on 的 interceptor 承担了「挂住请求 + 触发扩容」的职责，HPA 本身做不到零副本，这是这套方案的关键依赖，也是需要重点保障可用性的环节。
- **六个手动步骤里最容易漏掉的是清理**：Step 5 的 `kubectl delete namespace` 如果没进流水线，临时环境会悄悄变成永久环境，成本优化前功尽弃。
- **spot 实例的 70–90% 节省有前提**：spot 随时可能被回收，只有那些能接受中断、且启动足够快的无状态环境才适合。
- 一句话：临时环境的价值不在「多一套环境」，而在「环境变成一条可以随分支创建、随合并消失的流水线产物」。
