# Jenkins 与 Kubernetes：天作之合

> 原文标题：Jenkins and Kubernetes: The Perfect Pair
> 原文链接：https://www.cncf.io/blog/2020/07/02/jenkins-and-kubernetes-the-perfect-pair/
> 发布日期：2020-07-02
> 原文作者：Liran Haimovitch（Rookout 联合创始人兼 CTO，原文发布于 Rookout 博客）

---

## 核心要点

- 把 Jenkins 跑在 Kubernetes 上，省掉的维护成本主要来自 **Agent**：`Jenkins Kubernetes Plugin` 已足够成熟，按需拉起 agent pod 并把 agent 自身的维护成本压到接近零。
- Jenkins Master 的两个关键部署参数：用 `ExistingClaim` 把一个已存在的 PVC 传给 Persistence 配置；以及在隐藏的 `master.javaOpts` 里设 `-Xmx` / `-Xms` / `-XX:MaxPermSize`（作者用 8192m / 8192m / 2048m）。
- 在 Kubernetes 上构建容器镜像需要三步：部署官方 `docker:dind` 的 deployment + service、把持久卷挂到 `/var/lib/docker` 缓存 layer、并用 pod template 的 `DOCKER_HOST=tcp://dind-service:2375` 指向远端 docker 引擎。
- 网络入口不要直接暴露 Jenkins，让 ingress 先做 OAuth2 认证（HAProxy ingress + OAuth2 Proxy），团队只需登录一次；Master 还要用备份脚本定期备份。
- 用两个 node pool 分层：一个跑 Jenkins Master、Ingress、dind 这类长生命周期 pod（单 master，16 CPU / 64GB），另一个跑 Agent 及其工作负载并开启 autoscaling。
- Agent 的 autoscaling 要生效，必须在**两处**分别设置 resource requests/limits：helm chart 里的 `agent.resources` 与 pod template 里的工作负载资源；第二个 node pool 是上 Spot/Preemptible 省钱的理想位置，而在 GKE 上换成 24 小时自动替换的 Preemptible VM 后，集群可靠性与性能都有明显改善。

## 导读

这篇讲的是「为什么要把 Jenkins 放到 Kubernetes 上跑，以及真正动手时会撞上哪些坑」。作者的结论很直接：日常收益（构建快、CI/CD 可定制、几乎免维护）是真实的，但首次搭建远不是小事。文章按部署流程、运维考量、资源与扩缩三段，把 Helm chart 的两个必配项、dind 镜像构建链路、OAuth2 入口、双 node pool 分层这些具体做法逐条讲清。读完你能照着搭出一套 agent 按需伸缩的 Jenkins，也能知道哪些参数配漏了会以什么方式出问题。

---

随着世界在适应新的、无法预见的境况，许多传统做事方式已不复存在。其中一个显著影响是，世界几乎完全虚拟化了。不管是 Zoom 上的欢乐时光和家庭聚会，还是线上会议，过去线下的东西都数字化了。几个月前世界似乎天翻地覆之前，我本要在一个会议上讲讲我们在 Rookout 这几年把 Jenkins 跑在 Kubernetes 上的经验。可惜，没能成行。于是我想，不如把我迄今学到的东西写在这里（数字化地！），跟大家分享。世界正在虚拟化，还有什么比交流经验更好的连接方式呢？

## Jenkins 与 Kubernetes

你为什么要考虑把 Jenkins 跑在 Kubernetes 之上？

我们选 Jenkins 的 TL;DR 是：我们需要对构建流程有高度控制权，以及 Jenkins Pipeline 带来的代码复用能力（在我们做出这个选择之后，[CircleCI](https://circleci.com/) 和 [GitHub Actions](https://github.com/features/actions) 在满足我们部分需求上已有很大进展）。那次选型的完整细节可以看[这篇博客](https://www.rookout.com/blog/why-on-earth-did-we-choose-jenkins-for-2019)，这里我们聚焦另一个话题。

把 Jenkins 跑在 Kubernetes 之上，能免掉大部分维护工作，尤其是 Jenkins Agent 的管理。`Jenkins Kubernetes Plugin` 已相当成熟，用它按需拉起 agent，可以把 agent 自身的维护成本压到几乎为零。

下图是这套部署里请求与构建两条链路的走向：

{{< figure src="/images/posts/cncf/070-jenkins-and-kubernetes-the-perfect-pair/01-flow.svg" caption="团队只与 ingress 打交道，认证在入口完成；构建发生在可弹性伸缩的 node pool 上的 agent pod 里，镜像构建则通过 DOCKER_HOST 转交给独立的 dind 服务。" >}}

## 难看的那些部分

虽然我们非常享受这套配置的日常好处——构建快、CI/CD 流程高度可定制、几乎零维护——但把它跑起来绝不是件轻松的事。

一路上，我们撞到了 Jenkins 和 Kubernetes 各自的种种限制，也「掀开引擎盖」发现了些鲜为人知的细节。把它们分享在这里，希望你自己部署时能顺利得多。

## 部署过程

把 Jenkins 部署到 Kubernetes 集群上最省事的做法（我们给 Jenkins 用了独立集群，但这不是必须的），是构建你自己的 Helm chart（如果你不熟悉 [Helm](https://helm.sh/)，去了解一下），把已有的 helm chart 作为依赖，再加上你需要的额外资源。

你要加的第一个 chart 依赖，很明显，就是 Jenkins 本身。我们选了 stable helm 仓库里的[这个 helm chart](https://github.com/helm/charts/tree/master/stable/jenkins)。最重要的配置项是：

1. 务必把一个 [Persistent Volume Claim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/#persistentvolumeclaims) 作为 **ExistingClaim** 传给 Jenkins 的 [Persistence](https://github.com/helm/charts/tree/master/stable/jenkins#persistence) 配置。
2. 根据你运行的 job 数量估算 Jenkins Master 需要多少内存，并在隐藏的 **master.javaOpts** 参数里设置 JVM 参数 `-Xmx`、`-Xms` 和 `-XX:MaxPermSize`（我们分别用 8192m、8192m 和 2048m）。

在 Kubernetes 上跑 Jenkins，最有挑战的部分是为构建容器镜像准备环境。为此，按以下三个简单步骤来：

1. 往你的 Helm chart 里加一个 deployment 和一个 service，运行用于构建容器的官方 Docker 镜像 [**docker:dind**](https://hub.docker.com/_/docker)。
2. 把一个持久卷挂载到 **/var/lib/docker**，确保镜像层被持久缓存，从而获得极佳的构建性能。
3. 配置 [pod template](https://jenkins.io/doc/pipeline/steps/kubernetes/#podtemplate-define-a-podtemplate-to-use-in-the-kubernetes-plugin)，通过添加 **DOCKER\_HOST** 环境变量指向相关 pod（即 `tcp://dind-service:2375`）来使用[远端 docker 引擎](https://nickjanetakis.com/blog/docker-tip-73-connecting-to-a-remote-docker-daemon)。

> 💡 **译注**：为什么必须单独跑一个 `docker:dind`，而 agent 里不能直接用 docker？因为容器内默认没有 docker daemon，而把宿主机的 `/var/run/docker.sock` 挂进构建 pod 等于把宿主机 root 权限交给任意构建脚本。dind（Docker-in-Docker）通过一个独立的、带特权但隔离的 daemon 提供构建能力，再配合挂到 `/var/lib/docker` 的持久卷，镜像层在多次构建之间得以复用——这正是「第 2 步换来构建性能」的原因。注意 `DOCKER_HOST` 的写法要与 service 名一致，否则 agent 会静默地连不上 daemon。

## 运维考量

旅程的下一步，是让你的团队能访问 Jenkins，同时避免把它暴露给全世界。Jenkins 有大量插件和配置项，想靠人工把一切保持最新且安全，几乎不可能。

我们的处理方式是让 ingress controller [HAProxy](https://github.com/jcmoraisjr/haproxy-ingress) 在把任何入站请求转给 Jenkins 之前先完成 OAuth2 认证。按照这份[指南](https://github.com/jcmoraisjr/haproxy-ingress/tree/master/examples/auth/oauth)来配置 HAProxy 的 OAuth2 插件，使用 [OAuth2 Proxy Container](https://quay.io/repository/pusher/oauth2_proxy)。如果你把 Jenkins 也配置成使用同一个 OAuth2 身份提供方（例如用这个 [Google 认证插件](https://wiki.jenkins.io/display/JENKINS/Google+OAuth+Plugin)），你的团队就只需要登录一次。另外，你也可以直接买现成的商业方案，比如 Odo。

一切搭好之后，你会希望 Jenkins Master 被定期备份。最简单的做法是用这个[小脚本](https://github.com/sue445/jenkins-backup-script)。

## 资源与扩缩容

如前所述，我们发现这套做法最大的好处之一是能轻松地随时扩缩资源。我们在集群上用了两个独立的 Node Pool：一个跑长生命周期的 pod，比如 Jenkins Master、Ingress、Docker-In-Docker；另一个 node pool 跑 Jenkins Agent 以及它们承载的工作负载。

对 Master 本身，我们选择了单 master 部署。它跑在一个 16 CPU、64GB 内存的节点上。这意味着 master 升级和其他意外事件会导致短时间的停机。如果你需要多 master 部署，那就得靠自己了 🙂

第二个 node pool 跑 Jenkins Agent 及其工作负载，并开启了 auto-scaling。要让 Kubernetes 聪明地为那个 node pool 管理资源，你必须正确设置 Kubernetes 的 [Resource Requests 和 Limits](https://kubernetes.io/docs/concepts/configuration/manage-compute-resources-container/#resource-requests-and-limits-of-pod-and-container)。

这需要在两处分别配置：

1. 在 helm chart 里通过 [agent.resources](https://github.com/helm/charts/tree/master/stable/jenkins#jenkins-agent) 设置 Jenkins Agent 的资源。
2. 在 [Jenkins Kubernetes Plugin](https://github.com/jenkinsci/kubernetes-plugin) 的 [Pod Templates](https://jenkins.io/doc/pipeline/steps/kubernetes/#podtemplate-define-a-podtemplate-to-use-in-the-kubernetes-plugin) 里为工作负载本身设置资源。

请记住，第二个 node pool 实际上是省钱的大好机会，也是 Spot 实例的完美候选——无论是直接使用，还是通过 [Spot](https://spot.io/) 来利用。另一个额外好处是：在 GKE 上运行时我们发现节点性能会随时间下降，大概是因为 pod 调度过于密集。改用 Google 每 24 小时（或更短）自动替换的 Preemptible VM 之后，我们注意到集群的可靠性和性能都有显著改善。

## 归根结底……

在与客户以及 Rookout 研发团队的合作中，我发现部署往往是拖慢日常运维和工程效率的[瓶颈](https://www.rookout.com/blog/deployment-bottlenecks-and-how-to-tame-them)。希望通过分享我们在 Kubernetes 上跑 Jenkins 学到的几条经验，你能改进自己的 CI/CD 流程。

话虽如此，仍然要强调：选对工具能让你做到更多。所以放手去干吧，我很期待[听到](https://www.rookout.com/company/contact)你的经验！

## 总结

- 这套方案的收益与代价都很明确：agent 侧维护成本趋近于零，代价是首次搭建要处理 PVC、dind、OAuth2、双 node pool 这些非默认配置。
- `ExistingClaim` 这个参数容易被漏掉：用新建的 PVC 而不是既有 claim，会导致升级或重建后 Jenkins home 目录数据丢失。
- dind 链路有三个必须同时成立的条件——dind service 存在、`/var/lib/docker` 挂了持久卷、`DOCKER_HOST` 指向正确的 service 名；任一条断了都表现为构建时报「连不上 docker daemon」。
- autoscaling 的效果取决于 requests/limits 是否**在两处都设全**：只设 agent 不设工作负载，调度器就无法准确判断节点容量，扩缩会失真。
- 单 master 是有意的取舍：升级与意外会带来短时停机，作者明确表示多 master 场景不在这套方案覆盖范围内。
- Spot/Preemptible 适合放在第二个 node pool，但前提是 Agent 上的构建能容忍被中断；这也是它比 Master 更适合放在可抢占节点上的原因。
