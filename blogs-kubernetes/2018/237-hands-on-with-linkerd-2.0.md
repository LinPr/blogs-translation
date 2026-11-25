# 实战 Linkerd 2.0

> 原文标题：Hands On With Linkerd 2.0
> 原文链接：https://kubernetes.io/blog/2018/09/18/hands-on-with-linkerd-2.0/
> 发布日期：2018-09-18
> 原文作者：Thomas Rampelberg（Buoyant）

---

## 核心要点

- Linkerd 2.0 已正式 GA，可在任意 Kubernetes 1.9+ 集群上安装，本文用 Emojivoto 这个 gRPC 示例应用做端到端演练。
- Linkerd 通过往每个 pod 注入超轻量代理（data plane）工作，代理向控制面上报遥测、接收控制面下发的信号，因此**不需要改任何代码**，还能在线注入到正在跑的服务上。
- `linkerd inject` 是纯文本改写：输入输出都可以先检查再 apply，且 Deployment 会逐个 pod 滚动，注入过程服务不中断。
- 排障路径是「聚合指标 → 依赖关系 → 单个 endpoint → 单条请求」四步下钻：web 成功率低于 100% → voting 服务异常 → `/VotePoop` 出站调用报错 → tap 确认 gRPC status code 2。
- 界面上的一切操作都有 CLI 等价物：`linkerd top`、`linkerd stat`、`linkerd tap`；所有指标还自带 Grafana 面板。
- Linkerd 是 Apache v2 许可、CNCF 托管的开源项目，与 Kubernetes 同属一个基金会。

## 导读

这是一篇动手教程，目标很具体：在一个有故障的应用上，让读者亲手体验 Linkerd 怎么把「Kubernetes 说 pod 在跑」和「服务其实在报错」之间的鸿沟填上。文章按安装 → 注入 → 观测 → 定位的顺序推进，每一步都给出可直接复制的命令。读完之后你应该能独立装好 Linkerd、只给某一个服务加 sidecar，并用 dashboard 或 CLI 把一次跨服务调用失败定位到具体 endpoint 和响应码。

---

Linkerd 2.0 最近宣布正式可用（GA），标志着它已准备好用于生产环境。在本教程中，我们将带你走一遍如何在几秒钟内让 Linkerd 2.0 在你的 Kubernetes 集群上跑起来。

但首先，Linkerd 是什么，为什么你该关心它？Linkerd 是一个服务 sidecar，它增强 Kubernetes 中的服务，提供零配置的仪表盘和 UNIX 风格的 CLI 工具，用于运行时调试、诊断和可靠性。Linkerd 同时也是一个服务网格（service mesh），可作用于集群内多个（或全部）服务，在它们之间提供统一的遥测、安全与控制层。

> 💡 **译注**：为什么是「注入到 pod 里」而不是「在节点上跑一个代理」？sidecar 共享 pod 的网络命名空间，可以劫持本 pod 的出入向流量而不改写应用代码，也不需要 CNI 配合；代价是每个 pod 多一个容器（内存、启动时间），以及一次额外的网络跳数。Linkerd 用 Rust 写的 `linkerd2-proxy` 就是为压低这两项成本——这也是它自称「ultralight」的原因。

Linkerd 的工作原理是往服务的每个 pod 中安装超轻量代理。这些代理向控制面上报遥测数据，并从控制面接收信号。这意味着使用 Linkerd 不需要改动任何代码，甚至可以在正在运行的服务上实时安装。Linkerd 完全开源、采用 Apache v2 许可，由云原生计算基金会托管（和 Kubernetes 本身一样！）

闲话少说，让我们看看你能多快在 Kubernetes 集群上跑起 Linkerd。在本教程中，我们将带你了解如何在任意 Kubernetes 1.9+ 集群上部署 Linkerd，以及如何用它来调试一个示例 gRPC 应用中的故障。

## 第 1 步：安装演示应用 🚀

在安装 Linkerd 之前，我们先往 Kubernetes 集群安装一个叫 Emojivoto 的基础 gRPC 演示应用。要安装 Emojivoto，执行：

`curl https://run.linkerd.io/emojivoto.yml | kubectl apply -f -`

这条命令下载 Emojivoto 的 Kubernetes manifest，并用 kubectl 将其应用到你的 Kubernetes 集群。Emojivoto 由多个服务组成，都运行在 `emojivoto` 命名空间中。你可以通过执行下面的命令查看这些服务：

`kubectl get -n emojivoto deployments`

你也可以通过执行下面的命令实时访问这个应用：

`minikube -n emojivoto service web-svc --url # if you're on minikube`

……或者：

`kubectl get svc web-svc -n emojivoto -o jsonpath="{.status.loadBalancer.ingress[0].*}" #`

……如果你在别的地方。

点一点页面。你可能会注意到应用的某些部分是坏的！如果你去查看手边那个本地 Kubernetes dashboard，你不会看到什么有意思的东西——在 Kubernetes 看来，这个应用运行得挺好。这是非常常见的情况！Kubernetes 知道你的 pod 是否在运行，但不知道它们是否在正确响应。

接下来的几步，我们将带你了解如何用 Linkerd 诊断这个问题。

## 第 2 步：安装 Linkerd 的 CLI

我们先把 Linkerd 的命令行界面（CLI）安装到你的本机。访问 [Linkerd releases 页面](https://github.com/linkerd/linkerd2/releases/)，或者直接执行：

`curl -sL https://run.linkerd.io/install | sh`

安装完成后，把 `linkerd` 命令加入 PATH：

`export PATH=$PATH:$HOME/.linkerd2/bin`

现在你应该能运行 `linkerd version` 命令，它应该显示：

```
Client version: v2.0
Server version: unavailable
```

`Server version: unavailable` 意味着我们还需要把 Linkerd 的控制面加入集群，这是下一步要做的。但首先，让我们通过执行下面的命令来确认你的集群已为 Linkerd 做好准备：

`linkerd check --pre`

这条顺手的命令会报告任何会妨碍你安装 Linkerd 的问题。希望一切正常，你可以进入下一步。

## 第 3 步：把 Linkerd 控制面安装到集群

这一步，我们将在集群上把 Linkerd 的轻量控制面安装到它自己的命名空间（`linkerd`）中。执行：

`linkerd install | kubectl apply -f -`

这条命令会生成一个 Kubernetes manifest，并用 `kubectl` 命令将其应用到你的 Kubernetes 集群。（在应用之前，你可以随意检查这个 manifest。）

（注意：如果你的 Kubernetes 集群在启用了 RBAC 的 GKE 上，你需要额外一步：必须先把 `cluster-admin` 这个 ClusterRole 授予你的 Google Cloud 账号，才能在控制面里安装某些遥测特性。执行：`kubectl create clusterrolebinding cluster-admin-binding-$USER --clusterrole=cluster-admin --user=$(gcloud config get-value account)`。）

取决于你的网络速度，Kubernetes 集群拉取 Linkerd 镜像可能需要一两分钟。在此期间，我们可以通过执行下面的命令来确认一切正常：

`linkerd check`

这条命令会耐心等待，直到 Linkerd 安装完成并运行起来。

最后，我们准备查看 Linkerd 的 dashboard 了！执行：

`linkerd dashboard`

如果你看到类似下面的内容，说明 Linkerd 已经在你的集群上运行起来了。🎉

## 第 4 步：把 Linkerd 加入 web 服务

此时我们已经在 `linkerd` 命名空间安装了 Linkerd 控制面，也在 `emojivoto` 命名空间安装了 emojivoto 演示应用。但我们还没有真正把 Linkerd 加到我们的服务上。现在来做这件事。

在这个例子里，假设我们是 `web` 服务的所有者。其他服务，比如 `emoji` 和 `voting`，属于其他团队——所以我们不想动它们。

有几种方法可以把 Linkerd 加入我们的服务。出于演示目的，最简单的是这样做：

`kubectl get -n emojivoto deploy/web -o yaml | linkerd inject - | kubectl apply -f -`

这条命令从 Kubernetes 取回 `web` 服务的 manifest，把它交给 `linkerd inject` 处理，最后重新应用到 Kubernetes 集群。`linkerd inject` 命令会增强 manifest，把 Linkerd 的 data plane 代理包含进去。和 `linkerd install` 一样，`linkerd inject` 是纯文本操作，意味着你可以在使用前检查输入和输出。由于 `web` 是一个 Deployment，Kubernetes 会很贴心地一次一个 pod 地滚动更新服务——这意味着在给 `web` 加 Linkerd 的同时，它还能继续对外提供流量！

整个注入链路是纯文本的，下图把「取 manifest → 改写 → 应用」三段拆开：

{{< figure src="/images/posts/kubernetes/237-hands-on-with-linkerd-2.0/01-inject-pipeline.svg"
    caption="linkerd inject 的纯文本链路：kubectl 取出的 YAML 经 inject 追加入 sidecar 与 initContainer，再 apply 回去；Deployment 逐个 pod 滚动，所以服务不中断。" >}}

现在，`web` 服务上已经跑着一个服务 sidecar 了！

## 第 5 步：为了乐趣与收益而调试

恭喜！你现在有一个完整的 gRPC 应用运行在 Kubernetes 集群上，并且已经在 `web` 服务上安装了 Linkerd。当然，这个应用在用的时候还是会失败——所以现在让我们用 Linkerd 来追踪这些错误。

如果你瞄一眼 Linkerd dashboard（`linkerd dashboard` 命令），应该会看到 `emojivoto` 命名空间里的所有服务都出现了。由于 `web` 上装了 Linkerd 服务 sidecar，你还会看到成功率、每秒请求数和延迟分位数。

这挺不错的，但你首先注意到的可能是成功率远低于 100%！点击 `web`，我们深入看看。

你现在应该看到的是 web 服务的 Deployment 页面。你在这里首先会看到，web 正在从 vote-bot（Emojivoto manifest 中包含的一个服务，用于持续产生低强度的实时流量）接收流量，并且有两个出向依赖：`emoji` 和 `voting`。

`emoji` 服务运行在 100%，但 `voting` 服务在失败！依赖服务的失败，很可能正是造成 web 返回错误的原因。

再往下滚一点，我们会看到 `web` 正在接收的所有流量 endpoint 的实时列表。这很有意思：

有两个调用的成功率不是 100%：第一个是 vote-bot 对 `/api/vote` endpoint 的调用。第二个是从 web 服务到 voting 服务的 `VotePoop` 调用。非常有意思！由于 `/api/vote` 是入向调用，而 `/VotePoop` 是出向调用，这很好地提示了：vote 服务的 `VotePoop` endpoint 失败，就是问题的根源！

下图把这条下钻路径画成四步，注意方向是「先宽后窄」：从聚合成功率出发，每次只问一个更具体的问题：

{{< figure src="/images/posts/kubernetes/237-hands-on-with-linkerd-2.0/02-debug-path.svg"
    caption="用 Linkerd 逐层收缩故障范围：web 成功率异常 → 发现 voting 依赖失败 → 定位到出向调用 /VotePoop → tap 确认返回 gRPC status code 2。" >}}

最后，如果我们点击最右列那一行的「tap」图标，就会进入与这个 endpoint 匹配的实时请求列表。这让我们能确认请求确实失败了（它们全都返回 [gRPC status code 2](https://godoc.org/google.golang.org/grpc/codes#Code)，表示出错）。

到这里，我们已经有了和 vote（`voting`）服务所有者沟通所需的「弹药」。我们在他们的服务上找到了一个持续返回错误的 endpoint，并且在系统中没有发现其他明显的故障源。

希望你喜欢这段 Linkerd 2.0 之旅。还有很多东西等着你探索。例如，我们上面用 Web UI 做的一切，也都可以通过纯 CLI 命令完成，例如 `linkerd top`、`linkerd stat` 和 `linkerd tap`。

另外，你注意到我们看的第一个页面上那个小小的 Grafana 图标了吗？Linkerd 自带针对所有这些指标的自动 Grafana dashboard，让你能以时间序列的形式查看在 Linkerd dashboard 里看到的一切。去看看吧！

## 想要更多？

在本教程中，我们展示了如何在集群上安装 Linkerd、把它作为服务 sidecar 只加到一个服务上——而且是在该服务接收实时流量的同时！——并用它调试一个运行时问题。但这只是冰山一角。我们甚至还没碰 Linkerd 的任何可靠性或安全特性！

Linkerd 拥有一个蓬勃发展的采用者与贡献者社区，我们很希望**你**也成为其中一员。想了解更多，请查看[文档](https://linkerd.io/docs)与 [GitHub](https://github.com/linkerd/linkerd) 仓库，加入 [Linkerd Slack](https://slack.linkerd.io/) 和邮件列表（[users](https://lists.cncf.io/g/cncf-linkerd-users)、[developers](https://lists.cncf.io/g/cncf-linkerd-dev)、[announce](https://lists.cncf.io/g/cncf-linkerd-announce)），当然，也欢迎在 Twitter 上关注 [@linkerd](https://twitter.com/linkerd)！我们期待你的加入！

---

## 总结

- **Linkerd 补的是 Kubernetes 的盲区**：Kubernetes 的探针只回答「pod 活着吗」，不回答「请求正确吗」。sidecar 代理把每次调用的成功率和延迟暴露出来，这个盲区才被填上。
- **注入是纯文本、可审计、可回滚的**：`linkerd inject` 不碰集群，只改 YAML，所以能在 apply 前 diff；Deployment 的滚动更新让注入可以发生在有流量的服务上。
- **排障顺序比工具更重要**：先看聚合成功率找可疑服务，再看依赖关系，再看 endpoint 方向（入向 vs 出向），最后 tap 抓单条请求。方向判断是关键——出向调用失败通常意味着下游有问题。
- **CLI 与 UI 等价**：`linkerd stat`、`linkerd top`、`linkerd tap` 能在没有 dashboard 的环境（CI、跳板机）里复现同样的观测，这一点决定了它能否进入生产排障流程。
- **它只加在你选择的服务上**：本例只给 `web` 注入，说明服务网格可以渐进落地，不必一次接管全集群——对多团队共管的命名空间尤其重要。
