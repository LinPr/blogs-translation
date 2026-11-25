# 用混沌工程与 Litmus 构建韧性

> 原文标题：Building resilience with Chaos Engineering and Litmus
> 原文链接：https://www.cncf.io/blog/2023/07/19/building-resilience-with-chaos-engineering-and-litmus/
> 发布日期：2023-07-19
> 原文作者：Ruturaj Kadikar

---

## 核心要点

- 微服务故障的来源高度分散：网络通信、服务间依赖、外部依赖、扩缩容问题，Slack、Twitter、Robinhood、Amazon、Microsoft、Google 近两年都因各类故障付出过显著的宕机成本。
- 混沌工程是在受控条件下**主动**注入故障，目的是在真实事故之前找出系统的失效边界；Netflix 用 Chaos Monkey / Chaos Kong / ChAP 分层验证 SLA，AWS 把 Gamedays 写进了 Well-Architected Framework。
- 混沌（手段）、韧性（能力）、可靠性（时间维度上的表现一致性，用 uptime、可用性、MTBF 衡量）是三个不同概念，不能混用。
- 在 Kubernetes 上做韧性测试的理由有三条：底层基础设施本身就是应用的一部分、它是分布式系统、它还在快速演进；可测的故障面包括节点故障、Pod 故障、网络分区、资源饱和、DNS 故障与集群升级。
- 选 Litmus 的关键原因是它既能覆盖 Kubernetes 原生故障，又能通过 AWS SSM document 把混沌打到 EC2 / AZ 这一层云资源上，一套工作流跨两边。
- 落地不只是跑实验：需要定义稳态与假设、回滚并验证、出报告，再叠加韧性评分、Gamedays、CI/CD 前置检查与可观测性补全。

## 导读

这篇文章回答的是一个很实际的问题：系统在 Kubernetes 和云上跑着，怎么知道它到底扛不扛得住故障？作者先把混沌工程、韧性测试、可靠性三个容易混用的概念拆开，再用一张表对比 Litmus、Chaos Mesh、Chaos Monkey、Gremlin、AWS FIS 五个工具，然后给出两个可复现的实验：在 Kubernetes 里删 Pod，在 AWS 上通过 SSM document 终止 EC2 实例。最后落到方法论——稳态、假设、实验、回滚、验证、报告这一整套循环，以及怎么把韧性检查塞进 CI/CD。读完你可以直接照着一份流程开始第一次混沌实验。

微服务架构因其可扩展性、敏捷性和持续交付能力，如今是企业的主流选择。然而，微服务架构并不能免疫宕机。宕机的成因多种多样，包括网络通信、服务间依赖、外部依赖以及可扩展性问题。

几家知名公司近期都经历过程度不一的[宕机，造成了显著的停机成本](https://uptimeinstitute.com/about-ui/press-releases/2022-outage-analysis-finds-downtime-costs-and-consequences-worsening)，包括 [Slack](https://www.spiceworks.com/tech/tech-general/news/slack-outage-service-disruption/#:~:text=On%20Tuesday%2C%20the%20business%20communication,out%20from%20the%20desktop%20application.)、[Twitter](https://techcrunch.com/2023/05/04/twitters-mobile-web-app-is-currently-down-for-some/)、[Robinhood Trading](https://www.usatoday.com/story/money/markets/2021/06/30/robinhood-fined-70-million-over-outages-and-misleading-customers/7811627002/)、[Amazon](https://www.crn.com/news/cloud/amazon-alexa-down-more-than-15-000-reports-of-outages)、[Microsoft](https://www.bleepingcomputer.com/news/microsoft/microsoft-365-hit-by-new-outage-causing-connectivity-issues/)、[Google](https://www.financialexpress.com/life/technology-google-outage-services-back-up-for-us-users-confirms-company-3053719/) 以及[更多公司](https://www.crn.com/news/cloud/the-10-biggest-cloud-outages-of-2022-so-far-)。这些事故说明微服务架构中的故障来源极其多样：从配置错误、数据库问题，到基础设施扩容失败与代码缺陷。

要把故障的影响降到最低、提升系统可用性，企业应当在微服务架构的设计、开发与运维中把韧性原则放在优先位置。本文中，我们将了解如何借助混沌工程提升系统的韧性、减少系统宕机。我最近在 [Chaos Carnival](https://chaoscarnival.io/) 上就同一主题做过分享，你也可以在[这里](https://www.infracloud.io/cloud-native-talks/testing-resiliency-within-beyond-kubernetes/)观看我的演讲。

## 什么是混沌工程？

混沌工程是一种通过向复杂系统故意引入受控故障，来测试其韧性与可靠性的方法。它的目标是在故障酿成真实问题——宕机、数据丢失、安全事件——之前，先把系统中的缺陷找出来。

具体做法是模拟各种故障场景，例如网络中断、服务器故障或流量的意外尖峰，并观察系统如何响应。通过在受控环境中主动诱发故障，混沌工程使团队能更好地理解系统的极限与故障域，并制定策略在未来规避或缓解这类故障。

Netflix、Amazon、Google、Microsoft 等众多大公司都把混沌工程视为站点可靠性工作的关键部分。[Netflix 推出了 Chaos Monkey、Chaos Kong 和 ChAP 等工具](https://netflixtechblog.com/tagged/chaos-engineering)在不同基础设施层级上测试混沌，以维持其 SLA。Amazon 把 [Gamedays](https://wa.aws.amazon.com/wellarchitected/2020-07-02T19-33-23/wat.concept.gameday.en.html) 的概念纳入了 [AWS Well-Architected Framework](https://wa.aws.amazon.com/wellarchitected/2020-07-02T19-33-23/index.en.html)：不同团队协作、在各自环境中测试混沌，以教育团队、强化对系统的理解，从而提升整体可靠性。

## 什么是韧性测试？

韧性测试主要关注评估系统从中断或故障中恢复、并继续按预期运行的能力。其目标是提升系统的整体可靠性与可用性，把潜在中断或故障的影响降到最低。通过发现并处理系统设计或实现中的潜在脆弱点与弱点，韧性测试可以帮助确保系统在意外事件或条件下仍能正常运行。

## 为什么需要做韧性测试？

韧性测试之所以必要，有以下几方面原因，举几个例子：

- **避免高昂的停机成本**：韧性测试有助于发现系统中潜在的故障点，这些点若不处理可能导致昂贵的停机。通过测试系统从中断或故障中恢复的能力，你可以确保它在意外事件发生时仍按预期运行。
- **提升可靠性**：它有助于改善系统的整体可靠性。通过发现并处理潜在脆弱点，你可以构建一个更健壮、更有韧性的系统，使其更不容易失败或受干扰。
- **改善用户体验**：一个具有韧性、能从中断或宕机中快速恢复的系统，往往能提供更好的用户体验。它更不容易发生宕机或数据丢失，从而提升用户对系统的满意度。
- **合规要求**：[许多行业与法规要求系统具备一定水平的韧性与在线时间](https://www.linkedin.com/pulse/cloud-resilience-testing-ana-biazetti/)。你可以用这类测试确保系统满足这些要求，避免潜在的法律或监管问题。

总的来说，韧性测试对于确保系统可靠、可用、能快速从故障或宕机中恢复非常重要。通过发现并修复潜在故障点，你可以构建一个更健壮、更有韧性的系统，提供更好的用户体验并满足监管要求。

## 为什么要在 Kubernetes 上做韧性测试？

在 Kubernetes 上测试韧性很重要，因为 Kubernetes 是一个为大规模、关键任务应用而设计的复杂分布式系统。Kubernetes 提供了许多保证韧性的特性，例如 [Kubernetes 自动扩缩容](https://www.infracloud.io/blogs/3-autoscaling-projects-optimising-kubernetes-costs/)、自愈和滚动更新，但 Kubernetes 集群仍然可能出故障或出问题。

以下是在 Kubernetes 上做韧性测试的几个主要理由：

- **底层基础设施对应用至关重要**：如果你的应用依赖 Kubernetes 来管理与编排其组件，那么集群的任何中断都可能导致宕机或数据丢失。你可以用韧性测试确保 Kubernetes 集群能从中断中恢复并继续按预期运行。
- **分布式系统**：Kubernetes 由节点、控制器、API 等许多组件构成，它们协同工作，形成一个用于部署与管理应用的统一平台。审计 Kubernetes 的韧性有助于发现这个复杂系统中的潜在故障点，并确保它能从中断中恢复。
- **持续演进**：Kubernetes 是一个快速演进的平台，新特性与更新不断发布。你可以用韧性测试确保 Kubernetes 集群能承受这些变化与更新，而不出现宕机或中断。

考虑到以上各点，在 Kubernetes 上测试韧性对于确保应用能应对中断、继续按预期运行非常重要。

## 混沌 vs 韧性 vs 可靠性

混沌、韧性与可靠性是相关但不可互换的概念。下面概述各自含义：

- **混沌（Chaos）**：混沌是向系统故意引入受控的故障或中断，以测试其韧性、发现潜在脆弱点。混沌工程就是模拟这些故障并评估系统响应的方法。
- **韧性（Resiliency）**：韧性指系统从中断或故障中恢复、继续按预期运行的能力。韧性测试就是评估系统从故障中恢复的能力，并找出潜在故障点。
- **可靠性（Reliability）**：可靠性指系统性能随时间推移的一致性与可预测性。可靠的系统可以被信任按预期执行，不出现意外故障或中断。可靠性通常用 uptime、可用性和平均故障间隔时间（MTBF）来衡量。

简而言之，混沌工程是一种把故障内置到系统中以测试韧性的方式；韧性是系统从故障中恢复的能力；可靠性则是系统在一段时间内一致且可预测的表现。这三个概念对于构建和维护健壮、可信的系统都很重要，各自在保障系统整体质量与韧性上扮演不同角色。

> 💡 **译注**：这三者的关系可以这样理解——混沌是**方法**（我主动制造故障），韧性是**属性**（系统扛不扛得住），可靠性是**度量**（长期看它有多稳）。很多团队踩过的坑是把「混沌实验通过」当成「系统可靠」：一次 Pod 删除实验成功只说明该故障域可控，而可靠性看的是 MTBF 这类长期统计量。反过来，MTBF 很高也可能是「故障根本没被触发过」——不做混沌实验，你测不出那些从未被踩到的路径，而这恰恰是韧性的盲区。

## 有哪些可用的系统韧性测试工具？

[Litmus](https://github.com/litmuschaos/litmus)、[Gremlin](https://www.gremlin.com/chaos-engineering/)、[Chaos Mesh](https://chaos-mesh.org/) 和 [Chaos Monkey](https://netflix.github.io/chaosmonkey/) 都是流行的混沌工程开源工具。由于我们会使用 AWS 云基础设施，也会考察 AWS 的 [Fault Injection Simulator](https://aws.amazon.com/fis/)（FIS）。它们的目标一致，都是测试并提升系统韧性，但彼此存在一些差异。对比如下：

| **范围** | **Chaos Mesh** | **Chaos Monkey** | **Litmus** | **Gremlin** | **AWS FIS** |
| --- | --- | --- | --- | --- | --- |
| Kubernetes 原生 | 是 | 是 | 是 | 是 | 否 |
| 云原生 | 否 | 否 | 是 | 是 | 是（AWS） |
| 裸金属 | 否 | 否 | 否 | 是 | 否 |
| 内置实验库 | 基础 | 基础 | 丰富 | 丰富 | 基础 |
| 定制方式 | 用 YAML | 用 YAML | 用 Operator | 用 DSL | 用 [SSM 文档](https://docs.aws.amazon.com/systems-manager/latest/userguide/documents.html) |
| Dashboard | 无 | 无 | 有 | 有 | 无 |
| 开源 | 是 | 是 | 是 | 是 | 否 |

结论是：四个工具功能相似，而我们选择 Litmus，因为它提供了灵活的[能力](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-resource-ssm-document.html)，可以借助 AWS SSM document 在我们的 AWS 基础设施上执行混沌。接下来看看如何用 Litmus 分别在 Kubernetes 与 AWS 环境中执行诸如终止 Pod、终止 EC2 实例这类混沌。

在跑实验之前，先看清一次 Litmus 实验在集群里是被谁、按什么顺序执行出来的：

{{< figure src="/images/posts/cncf/459-building-resilience-with-chaos-engineering-and-litmus/01-litmus-flow.svg"
    caption="Litmus 的执行路径：Portal 把实验编排成 CRD 提交，workflow-controller 与 chaos-operator 派生 runner Pod，由 runner 对被测系统注入故障，结果写入 ChaosResult 供 Portal 或外部告警工具消费。" >}}

## 在 Kubernetes 中安装 Litmus

首先，我们看看如何在 Kubernetes 中安装 Litmus，以便在环境中执行混沌。

以下是 LitmusChaos 的基本安装步骤：

1. 准备一个 Kubernetes 集群：LitmusChaos 需要一个运行中的 Kubernetes 集群。如果你还没有，可以用 kubeadm 或 kops 之类的工具在自建基础设施上搭一个，或者使用 GKE、EKS、AKS 这类托管 Kubernetes 服务。本文我们使用 k3d。

   ```
   k3d cluster create
   $ kubectl cluster-info
   Kubernetes control plane is running at https://0.0.0.0:38537
   CoreDNS is running at https://0.0.0.0:38537/api/vl/namespaces/kube-system/services/kube-dns:dns/proxy
   Metrics-server is running at https://0.0.0.0:38537/api/vl/namespaces/kube-system/services/https:metrics-server:https/proxy

   To further debug and diagnose cluster problems, use 'kubectl cluster—info dump'.
   ```

2. 安装 Helm：Helm 是 Kubernetes 的包管理器，安装 Litmus 需要用到它。你可以按 [Helm 官网](https://helm.sh/)的说明安装。然后添加 LitmusChaos 的 chart 仓库：

   ```
   helm repo add litmuschaos https://litmuschaos.github.io/litmus-helm/
   ```

3. 安装 LitmusChaos：

   ```
   helm install litmuschaos litmuschaos/litmus --namespace=litmus
   ```

   这会把 LitmusChaos 控制面安装到 `litmus` 命名空间。你可以按喜好更换命名空间。

4. 验证安装：运行以下命令确认 LitmusChaos 正在运行：

   ```
   kubectl get pods -n litmus
   ```

   输出：

   ```
   $ kubectl get pods -nlitmus
   NAME                                          READY   STATUS    RESTARTS   AGE
   chaos-litmus-frontend-6££c95c884-x2452        1/1     Running   0          6m22s
   chaos-litmus-auth-server-b8dcdf66b-v8hf9      1/1     Running   0          6m22s
   chaos-litmus-server-585786dd9c-16x37          1/1     Running   0          6m22s
   ```

   这应当显示 LitmusChaos 控制面的 Pod 正在运行。

5. 通过端口转发登录 Litmus portal：

   ```
   kubectl port-forward svc/chaos-litmus-frontend-service -nlitmus 9091:9091
   ```

   登录后，会有一个 webhook 在集群中安装 litmus-agent（称为 self-agent）组件。验证一下：

   ```
   $ kubectl get pods -n litmus
   NAME                                          READY   STATUS    RESTARTS   AGE
   chaos-litmus-frontend-6£fc95c884-x245z        1/1     Running   0          9m6s
   chaos-litmus-auth-server-b8dcdf66b-v8he9      1/1     Running   0          9m6s
   chaos-litmus-server-585786dd9c-16x37          1/1     Running   0          9m6s
   subscriber-686d9b8dd9-bjgih                   1/1     Running   0          9m6s
   chaos-operator-ce-84bc885775-kzwzk            1/1     Running   0          92s
   chaos-exporter-6c9b5988cd-1wmpm               1/1     Running   0          94s
   event-tracker-744b6fd8cf-rhrfc                1/1     Running   0          94s
   workflow-controller-768b7d94dc-xr6vy          1/1     Running   0          92s
   ```

完成这些步骤后，你应该已经在 Kubernetes 集群上安装好并可以开始使用 LitmusChaos 了。

## 动手做混沌实验

在云原生环境中做混沌实验，通常是用混沌工程工具模拟各种故障场景，测试系统的韧性。大多数云原生应用基础设施由 Kubernetes 和相应的云组件构成。本文我们会分别在 Kubernetes 与云环境（即 AWS）中看混沌。

### Kubernetes 中的混沌

要评估 Kubernetes 集群的韧性，我们可以测试以下故障场景：

- **Kubernetes 节点故障**：通过关停节点或断开其网络来模拟节点故障。这测试集群能否承受节点故障、受影响的 Pod 能否被迁移到其他节点。Pod 从一个节点迁移到另一个节点的延迟，可能引发级联故障。
- **Pod 故障**：我们可以通过关停 Pod 或向 Pod 容器注入故障来模拟 Pod 故障。这测试集群检测并恢复 Pod 故障的能力。
- **网络故障**：包括模拟网络分区或网络拥塞，以测试集群处理节点与 Pod 之间通信故障的能力。你可以使用 [Linux Traffic Control](https://man7.org/linux/man-pages/man8/tc.8.html) 工具来操控进出系统的流量。
- **资源饱和**：模拟 CPU 或内存耗尽这类资源饱和，以测试集群处理资源竞争、优先保障关键工作负载的能力。你可以用 [stress-ng](https://manpages.ubuntu.com/manpages/bionic/man1/stress-ng.1.html) 工具来压满内存或 CPU。
- **DNS 故障**：引入 DNS 故障，测试集群解析 DNS 名称、处理服务查找失败的能力。
- **集群升级**：模拟 Kubernetes 集群升级（包括控制面与工作节点），测试集群能否执行滚动升级并在升级过程中保持可用。

通过测试这些故障场景，你可以发现集群韧性方面的潜在脆弱点，并改进系统以确保高可用与可靠。

#### 场景：杀掉一个 Pod

在这个实验中，我们用 Litmus 杀掉一个 Pod。我们会用一个 Nginx Deployment 作为被测应用（AUT）。

```
kubectl create deploy nginx --image=nginx -nlitmus
```

输出：

```
$ kubectl get deploy -nlitmus | grep nginx

NAME   READY   UP-TO-DATE   AVAILABLE   AGE
nginx  1/1     1            1           109m
```

进入 Litmus portal，点击 Home。

点击 Schedule a Chaos Scenario 并选择 Self Agent。

接着从 ChaosHubs 中选择混沌实验。

然后把这个 scenario 命名为 `kill-pod-test`。

接着点击「Add a new chaos Experiment」。

选择 `generic/pod-delete` 实验。

调整实验参数，选中正确的 Deployment 标签与命名空间。

启用 Revert Schedule，点击 Next。

为实验分配所需权重，这里我们保持 10 分。

点击 Schedule Now，然后点击 Finish。混沌场景的执行将开始。

要查看混沌场景，点击「Show the Chaos Scenario」。

你会看到混沌场景与实验 CRD 被部署、相应的 Pod 被创建。

混沌场景完成后，你会看到原有的 Nginx Pod 被删除，新的 Pod 已启动并运行。

```
$ kubectl get pods -nlitmus
NAME                                       READY   STATUS    RESTARTS   AGE
chaos-litmus-frontend-6ffc95c884-x245z     1/1     Running   0          32m
chaos-mongodb-68f8b9444c-w2kkm             1/1     Running   0          32m
chaos-litmus-auth-server-b8dcdf66b-v8hf9   1/1     Running   0          32m
chaos-litmus-server-585786dd9c-16xj7       1/1     Running   0          32m
subscriber-686d9b8dd9-bjgjh                1/1     Running   0          24m
chaos-operator-ce-84bc885775-kzwzk         1/1     Running   0          24m
chaos-exporter-6c9b5988c4-1wmpm            1/1     Running   0          24m
event-tracker-744b6fd8cf-rhrfc             1/1     Running   0          24m
workflow-controller-768f7d94dc-xr6vv       1/1     Running   0          24m
kill-pod-test-1683898747-869605847         0/2     Completed 0          9m36s
kill-pod-test-1683898747-2510109278        2/2     Running   0          5m49s
Pod-delete-tdoklgkv-runner                 1/1     Running   0          4m29s
Pod-delete-swkok2-pj48x                    1/1     Running   0          3m37s
nginx-76d6c9b8c-mnk8f                      1/1     Running   0          4m29s
```

你可以查看事件序列来理解整个过程。下面列出了一些主要事件，分别说明实验 Pod 被创建、Nginx Pod（AUT）被删除、Nginx Pod 再次被创建，以及实验成功执行。

```
$ kubectl get events -nlitmus
66s   Normal    Started            pod/pod-delete-swkok2-pj48x                  Started container pod-delete-swkok2
62s   Normal    Awaited            chaosresult/pod-delete-tdoklgkv-pod-delete   experiment: pod-delete, Result: Awaited
58s   Normal    PreChaosCheck      chaosengine/pod-delete-tdok1gkv              AUT: Running
58s   Normal    Killing            pod/nginx-76d6c9b8c-c8vv7                    Stopping container nginx
58s   Normal    Successfulcreate   replicaset/nginx-76d6c9b8c                   Created pod: nginx-76d6c9b8c-mnk8f
44s   Normal    Killing            pod/nginx-76d6c9b8c-mnk8f                    Stopping container nginx
44s   Normal    Successfulcreate   replicaset/nginx-76d6c9b8c                   Created pod: nginx-76d6c9b8c-kqtgq
43s   Normal    Scheduled          pod/nginx-76d6c9b8c-kqtgq                    Successfully assigned litmus/nginx-76d6c9b8c-kqtgq to k3d-k3s-default-server-0
128   Normal    PostChaosCheck     chaosengine/pod-delete-tdok1gkv              AUT: Running
8s    Normal    Pass               chaosresult/pod-delete-tdoklgkv-pod-delete   experiment: pod-delete, Result: Pass
8s    Normal    Summary            chaosengine/pod-delete-tdok1gkv              pod-delete experiment has been Passed
3s    Normal    Completed          job/pod-delete-swkok2                        Job completed
```

> 💡 **译注**：注意事件里 `PreChaosCheck` 与 `PostChaosCheck` 这对钩子——它们定义了「稳态」在实验前后的判定。Litmus 只有在实验前确认 AUT 处于 Running、实验后再确认 AUT 仍处于 Running，才会把结果记为 `Pass`。这正是「不是把 Pod 删掉就算成功」的关键：删掉之后应用自己起不来，实验应当是失败的。写自定义实验时，这对检查往往是比注入逻辑更容易被忽略、也更容易造成假阳性的地方。

### AWS 中的混沌

以下是可用于评估运行在 AWS 上的应用从故障中恢复能力的一些潜在故障场景：

- **可用区故障**：模拟 AWS 某个区域的可用区故障，测试应用承受数据中心故障的能力。你可以通过修改 NACL 或路由表规则、然后再恢复来模拟这类故障。注意：做这类操作时必须极其谨慎。
- **实例故障**：通过终止实例来模拟 EC2 实例故障，测试应用处理节点故障、保持可用的能力。
- **Auto Scaling 组故障**：通过挂起或终止组内所有实例来模拟 Auto Scaling 组故障，测试应用处理扩缩容事件、保持可用的能力。
- **网络故障**：模拟网络拥塞或网络分区等网络故障，测试应用处理节点间通信故障的能力。你还可以模拟 [Network Time Protocol](https://www.techtarget.com/searchnetworking/definition/Network-Time-Protocol)（NTP）不同步，看看一个或一组节点时间失准时会发生什么。
- **数据库故障**：通过关停数据库或向数据库系统注入故障来模拟数据库故障，测试应用处理数据库故障、保持数据一致性的能力。你可以检查备份与恢复机制是否正常工作；可以验证故障发生时从节点是否被提升为主节点，以及这需要多长时间。
- **安全入侵**：模拟未授权访问或数据泄露等安全入侵，测试应用处理安全事件、保持数据机密性的能力。

#### 场景：终止 EC2 实例

在这个场景中，我们会加入一个终止 EC2 实例的混沌实验。Litmus 借助 AWS SSM document 在 AWS 中执行实验。这个场景需要两个清单文件：一个是 ConfigMap，包含 SSM document 所用的脚本；另一个是完整的场景工作流。这两个清单文件都可以在[这里](https://github.com/rutu-k/litmus-ssm-docs/tree/main)找到。

先在 `litmus` 命名空间中应用这个 ConfigMap：

```
Kubectl apply -f https://raw.githubusercontent.com/rutu-k/litmus-ssm-docs/main/terminate-instance-cm.yaml
```

然后进入 Litmus portal，点击 Home。

点击 Schedule a Chaos Scenario 并选择 Self Agent。（参见[安装](https://www.infracloud.io/blogs/building-resilience-chaos-engineering-litmus/#installing-litmus-in-kubernetes)与 [Kubernetes 中的混沌](https://www.infracloud.io/blogs/building-resilience-chaos-engineering-litmus/#chaos-in-kubernetes)两节。）

这一次，我们不再从 ChaosHubs 中选择混沌实验，而是选择「Import a Chaos Scenario using YAML」并上传我们的工作流清单。

点击 Next 和 Finish。

要查看混沌场景，点击 Show the Chaos Scenario。

你会看到混沌场景与实验 CRD 被部署、相应的 Pod 被创建。

验证实验 Pod 的日志。它会显示整个过程以及每一步的状态。

```
$ kubectl logs aws-ssm-chaos-by-id-vSoazu-w6tmj -n litmus -f
time="2023-05-11T13:05:10Z" level=info msg="Experiment Name: aws-ssm-chaos-by-id"
time="2023-05-11T13:05:14Z" level=info msg="The instance information is as follows" Chaos Namespace=litmus Instance ID=i-0da74bcaa6357ad60 Sequence=parallel Total Chaos Duration=960
time="2023-05-11T13:05:14Z" level=info msg="[Info]: The instances under chaos(IUC) are: [i-0da74bcaa6357ad60]"
time="2023-05-11T13:07:252" level=info msg="[Status]: Checking SSM command status"
time="2023-05-11T13:07:26Z" level=info msg="The ssm command status is Success"
time="2023-05-11T13:07:28Z" level=info msg="[Wait]: Waiting for chaos interval of 120s"
time="2023-05-11T13:09:28Z" level=info msg="[Info]: Target instanceID list, [i-0da74bcaa6357ad60]"
time="2023-05-11T13:09:28Z" level=info msg="[Chaos]: Starting the ssm command"
time="2023-05-11T13:09:28Z" level=info msg="[Wait]: Waiting for the ssm command to get in InProgress state"
time="2023-05-11T13:09:28Z" level=info msg="[Status]: Checking SSM command status"
time="2023-05-11T13:09:30Z" level=info msg="The ssm command status is InProgress"
time="2023-05-11T13:09:32Z" level=info msg="[Wait]: waiting for the ssm command to get completed"
time="2023-05-11T13:09:32Z" level=info msg="[Status]: Checking SSM command status"
time="2023-05-11T13:09:32Z" level=info msg="The ssm command status is Success"
```

混沌场景完成后，你会看到 SSM document 被执行。

你可以验证 EC2 实例正被终止。

## 接下来做什么？

### 设计一套韧性框架

韧性框架指的是借助混沌工程来构建韧性、确保整体可靠性的一套结构化方法或原则与策略集合。以下是韧性框架通常包含的步骤或生命周期：

- **定义稳态**：系统的稳态指系统处于平衡、在典型条件下正常运行的状态。它代表一种稳定的、期望的结果：系统的组件、服务与依赖都正常工作、履行各自的职责。
- **定义假设**：这一步你要假设或预测系统在遭遇特定混沌时的行为，例如高负载、某个特定组件故障、网络中断等等。假设我们把工作负载策略性地分布在四个不同的可用区（AZ）上，以确保强可用性。现在想象我们故意向系统注入混沌，让其中一个 AZ 失效。在这种情形下，系统能否有效应对并适应这一意外事件、同时保持整体功能？
- **制定并执行实验**：确定实验的范围与参数，包括要引入的混沌类型（如网络延迟、资源耗尽、随机终止 Pod/实例）、实验时长，以及需要设置的任何约束或安全措施。通过向目标系统引入受控的中断或故障来执行混沌实验。混沌应当逐步引入并密切监控，确保其保持在可接受的边界内。
- **回滚混沌**：撤销注入系统的混沌，让系统回到稳态。
- **验证稳态**：分析混沌实验期间收集的数据，判断系统的韧性，找出任何弱点或脆弱点。把观察到的行为与期望结果（假设）对比，评估系统恢复并保持期望性能与功能水平的能力。
- **报告**：把实验细节、发现与建议记录归档，供将来参考。把结果分享给更广的团队或组织，以培育学习与持续改进的文化。这些文档可以作为未来混沌工程实验的宝贵资源，加深你对系统的理解，并帮助积累组织知识。
- **周期性韧性检查**：这是一个持续过程，而非一次性事件。定期重复上述步骤以验证系统韧性，尤其是在对系统做改动或升级之后。随着对系统韧性的信心增长，逐步提升实验的复杂度与强度。基于实验得到的洞察，对系统架构、设计或运维流程做必要的调整与改进。这可能包括修复已发现的问题、优化资源分配、增强容错机制，或改进自动化与监控能力。

### 给系统打一个韧性评分

韧性评分是用来衡量并量化系统韧性或健壮性水平的指标（[参见](https://www.infracloud.io/blogs/building-resilience-chaos-engineering-litmus/#chaos-in-kubernetes)）。韧性评分通常基于多种因素计算，包括系统架构、平均恢复时间（MTTR）、平均故障间隔时间（MTBF）、冗余措施、可用性、可扩展性、容错能力、监控能力与恢复策略。它因系统而异、因组织而异，取决于各自的优先级与需求。

韧性评分帮助组织评估其系统的韧性状况，并找出需要改进的地方。评分越高，说明系统越有韧性，能在对功能与用户体验影响最小的前提下应对故障。通过持续测量与监控韧性评分，组织可以跟踪自身在提升系统韧性方面的进展。

### Gamedays

Gamedays 是受控的、有计划的活动：组织模拟真实故障场景，在安全可控的环境中测试系统韧性。在 Gameday 期间，团队故意引入故障或向系统注入混沌，以观察并分析系统的行为与响应。

组织应当开展 Gamedays，因为它给团队提供了演练并提升事件响应与排障能力的机会。它能增强团队在高压力情境下的协作、沟通与协调能力，而这些在应对真实故障或事件时非常有价值。它也体现了组织在确保系统能承受意外事件、继续运行而不出现重大中断方面的主动姿态。

总的来说，Gamedays 是提升系统韧性、验证恢复机制、在组织内构建「有备无患」与持续改进文化的宝贵实践。

### 把韧性检查纳入 CI/CD 流水线

把韧性检查集成进 CI/CD 流水线有若干好处，有助于提升软件系统的整体健壮性与可靠性。以下是把韧性检查纳入这些流水线的一些关键收益：

- **尽早发现韧性问题**：通过在 CI/CD 流水线中加入韧性检查，组织可以在软件开发生命周期的早期发现潜在的韧性问题，从而让团队在生产环境出现严重故障之前主动处理。
- **改善用户体验**：有韧性的软件系统更能应对故障而不影响最终用户体验。通过纳入韧性检查，组织可以发现并缓解可能影响用户交互的问题，确保体验顺畅不中断。
- **提升系统稳定性**：与系统稳定性相关的韧性检查可以在 CI/CD 流水线中验证。这有助于防止级联故障，确保系统在严苛条件下依然稳定、性能最优。
- **为生产环境做更充分的准备**：CD 流水线提供了模拟真实场景（包括故障与中断）的环境。通过纳入韧性检查，团队可以更好地让软件为生产环境做准备，在部署前发现并弥补韧性缺口。
- **节约成本**：在 CD 流水线早期处理韧性问题，组织可以减少生产环境系统故障可能带来的财务损失。
- **合规要求**：通过把韧性检查集成进 CI/CD 流水线，组织可以确保其软件系统满足 [SoC/SoX](https://www.tigera.io/blog/extend-ci-cd-with-cr-for-continuous-app-resilience/) 等合规要求，并证明其遵循行业标准。

### 改善可观测性状况

这里的前提是：系统已被主动监控，相关的[指标](https://www.infracloud.io/blogs/prometheus-architecture-metrics-use-cases/)、[日志](https://www.infracloud.io/blogs/grafana-loki-log-monitoring-alerting/)、[追踪](https://www.infracloud.io/blogs/opentelemetry-auto-instrumentation-jaeger/)及其他事件在向系统注入混沌之前就已被采集与分析。要确保你的可观测性工具与流程能提供对系统健康、性能与潜在问题的可见性，并在检测到异常或偏离稳态时触发告警或通知。

如果在混沌期间出现的问题没有任何可见性，你就必须相应地补充并改进可观测性措施。借助多种不同的混沌实验，你可以分析缺失的可观测性数据，并把它们补进系统。

## 结论

本文中，我们了解了什么是混沌工程、韧性与可靠性，以及三者之间的关系。我们看到了可用于执行混沌的工具，以及我们为什么在自己的用例中选择了 Litmus。

进一步地，我们探索了可以在 Kubernetes 与 AWS 环境中执行哪些类型的混沌实验，也看了两个环境中的实验演示。除此之外，我们还了解了如何设计韧性框架，并纳入韧性评分、Gamedays 与韧性检查，以提升平台的整体可观测性。

感谢阅读！希望这篇博客对你有帮助。如果有任何问题或建议，欢迎联系 [Ruturaj](https://www.linkedin.com/in/ruturaj-kadikar/)。

## 参考资料

- [Chaos engineering on Amazon EKS using AWS Fault Injection Simulator](https://aws.amazon.com/blogs/devops/chaos-engineering-on-amazon-eks-using-aws-fault-injection-simulator/)
- [Chaos Engineering in the cloud](https://aws.amazon.com/blogs/architecture/chaos-engineering-in-the-cloud/)
- [Chaos engineering for Kubernetes](https://opensource.com/downloads/chaos-engineering-kubernetes)
- [Comparing Chaos Engineering Tools for Kubernetes Workloads](https://blog.container-solutions.com/comparing-chaos-engineering-tools)
- [The DevOps Toolkit](https://www.amazon.in/DevOps-Toolkit-Kubernetes-Chaos-Engineering/dp/B086Y5M9CW)
- [The Chaos Engineering Collection](https://medium.com/the-cloud-architect/the-chaos-engineering-collection-5e188d6a90e2)

---

## 总结

- **故障来源的分散性决定了测试必须分层**：网络、依赖、扩缩容、配置都可能成为故障点，Kubernetes 层与云资源层（AZ、EC2、ASG、NTP）要分开测，一套工具覆盖两边能显著降低维护成本。
- **工具选型的真实差异在扩展能力而非功能列表**：五个工具功能相似，Litmus 胜出的关键是借助 AWS SSM document 把实验打到云资源上，以及 Operator + Dashboard 带来的可管理性。
- **实验失败不等于系统失败，实验通过也不等于系统可靠**：`PreChaosCheck` / `PostChaosCheck` 决定结果判定，而 MTBF 这类长期指标要靠周期性实验与 Gamedays 累积。
- **做混沌前必须先有可观测性**：如果实验期间的问题你根本看不见，那么实验不会带来任何信息，只会带来风险；反过来，混沌实验也是发现可观测性盲区的手段。
- **落地路径是流程而非单次实验**：定义稳态 → 假设 → 执行 → 回滚 → 验证 → 报告，再串成周期性检查并接进 CI/CD，才是「韧性工程」；把实验当一次性演练，收益会在几周后归零。
- 一句话：混沌工程的产出不是「一次成功的实验」，而是「一套你相信它会在故障时踩刹车的系统」和「一支知道该看哪里的团队」。
