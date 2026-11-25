# 工作坊复盘：在生产环境运行 Linkerd

> 原文标题：Workshop recap: running Linkerd in production
> 原文链接：https://www.cncf.io/blog/2023/08/09/workshop-recap-running-linkerd-in-production/
> 发布日期：2023-08-09
> 原文作者：Flynn

---

## 核心要点

- 生产环境 Linkerd 停机的头号原因是**证书过期**，而它 100% 可避免：信任锚（trust anchor）私钥根本不放进集群，issuer 证书用 cert-manager 每 48 小时左右自动轮换。
- HA 模式给每个控制面组件跑 3 个副本，且**必须落在 3 个不同 Node 上**——这也是它不做默认值的原因：单节点 Demo 集群根本跑不起来。
- HA 模式会让 proxy-injector 成为硬前置条件，因此 `kube-system` 必须标注 `config.linkerd.io/admission-webhooks=disabled`，否则 Linkerd 等 Kubernetes、Kubernetes 等 Linkerd，直接死锁。
- 升级顺序固定为「先控制面、后数据面」，但**不允许跨大版本**：2.10.2 必须经 2.11.x 才能升到 2.12.3。
- 生产环境不要用 `linkerd viz` 自带的那套 Prometheus，指标应送到集群外的 Prometheus、Buoyant Cloud 或 Datadog，并为控制面、数据面与证书到期分别配置告警。

## 导读

这是一份面向运维者的「上线前检查清单」，作者 Flynn 把在 Buoyant 的 Service Mesh Academy 讲的一堂课整理成了文字。他先划清 Demo 与生产环境的区别——真正的差别不在技术，而在故障的影响半径——再逐条展开八项准备：证书与 CNI、配置进版本库、HA 模式、私有镜像仓库、安装与升级、最小权限、监控告警、排障手段。每一条都给出了「为什么」和「踩过的坑」，尤其是证书轮换与 HA 模式下的准入 webhook 死锁，属于不看就会中招的那类问题。如果你正准备把一个 Demo 级的 Linkerd 推到生产，可以把它当 checklist 用。

---

*本文基于我在 Buoyant 的 [Service Mesh Academy](https://buoyant.io/service-mesh-academy) 上做过的一场工作坊整理而成。如果觉得有意思，可以去看[完整录像](https://buoyant.io/service-mesh-academy/linkerd-in-production-101)！*

Linkerd 被用在全世界大量苛刻的生产环境中。我们来看看究竟是什么把 Demo 环境和生产环境区分开来，以及你需要知道什么，才能在跑 Linkerd 的同时晚上睡得着。

## Demo 与生产环境

先澄清 Demo 和生产之间真正重要的差异。老实说，这些差异与技术本身关系不大，更多在于**故障造成的影响**。

Demo 环境通常跑在本地集群里，很少长期存活。它们往往并不真的在意安全性和细致的配置管理：毕竟 Demo 环境出了问题，一般也就是点小麻烦。它们通常不值得投入太多精力，建立和配置的方式也反映了这一点。

生产环境就不一样了。生产环境通常用的是云厂商提供的、生命周期相对较长的集群，停机很可能影响到你的用户和业务。生产环境最看重**稳定性**：你不想要意外，也不想要停机。反过来说，这意味着安全在生产环境重要得多，也意味着你绝不希望有人以不受控的方式改动生产环境里的东西。

## 生产化检查清单

有了这个背景，我们来看一份 Linkerd 上生产前的检查清单：

1. 想清楚证书和 CNI 怎么处理。
2. 把配置放进版本控制系统。
3. 以高可用（HA）模式运行。
4. 使用自己的镜像仓库。
5. 弄清楚怎么安装和升级 Linkerd。
6. 尽可能收紧访问权限。
7. 搭好监控和告警。
8. 学会怎么调试 Linkerd。

你会注意到，其中大部分跟你的应用无关，讨论的是「如何搭建和运行 Linkerd」这类整体性建议，目的是让日常运维尽可能没有麻烦。

下图是这几项在生产环境里各自对应的边界：

{{< figure src="/images/posts/cncf/480-workshop-recap-running-linkerd-in-production/01-production-topology.svg"
    caption="Linkerd 生产部署的关键边界：证书的私钥不进集群、控制面副本跨 3 个节点、指标必须送出集群；数据面 proxy 由 init container 注入。" >}}

### 1. 认真考虑证书与 CNI

这两件事排在清单最前面，因为它们支撑着 Linkerd 的很多其他功能，所以最好在安装 Linkerd 之前就决定好用哪种方式。（事后当然也能改，但你得小心避免停机。）

#### 证书

证书过期是生产环境 Linkerd 停机**最**常见的原因，而这实在令人遗憾，因为它 100% 可以避免。这里有两个要点：

- 理想情况下，**你的信任锚私钥根本不应该存放在集群里**。Linkerd 只需要信任锚的公钥，把私钥挡在集群外面，作恶者想找到并使用它的难度就高得多。
- 至少要为 Linkerd 的 issuer 证书配上自动轮换。**我们推荐用 cert-manager 做自动轮换**：它在我们这里工作得很好，而且提供了几种机制，帮你实现「信任锚私钥不进集群」这个目标。

有一期 [Cloud Native Live 讲 Linkerd 的证书管理](https://www.youtube.com/watch?v=TC665X-uzcQ)，深入讨论了这些细节。但基本结论是：用 cert-manager 把信任锚私钥留在集群外，并让 issuer 证书大约每 48 小时全自动轮换一次，这个组合既能帮你绕开大量生产问题，又能保持安全。

#### CNI

**C**ontainer **N**etworking **I**nterface 是 Linkerd 为了配置 mesh 路由而必须打交道的 Kubernetes 组件。Linkerd 可以用 init container 完成这件事，也可以用 Linkerd CNI 插件。我们推荐**能用 init container 就用 init container**。

更多细节可以看 [SMA 关于 Linkerd 启动过程的这一期](https://buoyant.io/service-mesh-academy/what-really-happens-at-startup)。理由是：CNI 插件虽然灵活强大，但用它的时候出岔子的途径也更多，所以我们更偏好 init container。反过来说，如果你的 Kubernetes 运行时不允许给 Linkerd 提供 `NET_ADMIN` 和 `NET_RAW` 能力，那 init container 就用不了，只能走 CNI 插件。

### 2. 把配置纳入版本控制

生产环境里另一个常见的问题来源——不限于 Linkerd——是对生产集群做不受控的改动。如果你连集群里实际跑着什么都不知道，就不可能让它一直正常运行。好消息是，规避这个问题并不难：**用 Git 或类似工具把配置纳入版本控制**。

注意，这并不意味着你必须全面采用 GitOps（尽管至少应该考虑一下）。GitOps 非常有用（有一整期 [SMA 讲 GitOps 与 Linkerd](https://buoyant.io/service-mesh-academy/real-world-gitops-with-flagger-and-linkerd)），但事实是：只用 Helm、把 `values.yaml` 提交进 Git，你就能获得巨大的收益。

（为什么是 Helm？因为我们发布的那些 YAML 极不可能恰好适合你的部署。你应该预期需要做改动——而在很多真实场景下，把这些改动写进 Helm 的 `values.yaml` 再纳入版本控制，比维护 patch 或 `kustomization` 要简单得多。）

### 3. 以高可用模式运行

Linkerd 的**高可用（HA）模式**会改变 Linkerd 的部署方式，消除单点故障并保证集群的最大可用性，所以**生产环境请务必使用 HA 模式**。

在 HA 模式下，Linkerd 会为每个控制面组件部署三个副本，确保任何单个控制面组件故障都不会拖垮整个控制面。它还会为控制面组件设置资源限制，帮助 Kubernetes 调度器做决策；强烈建议你检查这些资源限制，确认它们适合你的应用。

HA 模式还加了一条硬性要求：**任何其他 Pod 启动之前，Linkerd 的 proxy-injector 必须已经处于完全可用状态**，以防止早期启动的 Pod 意外地没有 mTLS 就跑起来。这条要求是通过准入 webhook（admission webhook）实现的，所以**务必**给 `kube-system` 命名空间加上注解 `config.linkerd.io/admission-webhooks=disabled`：否则就会出现死锁——Linkerd 在等 Kubernetes 完全启动，而 Kubernetes 在等 Linkerd 的准入 webhook！

> 💡 **译注**：为什么这个死锁一定会发生？准入 webhook 的注册是集群级的：只要 webhook 配置存在且 `failurePolicy` 为 `Fail`，任何 Pod 创建请求都要先问一遍 proxy-injector。而 proxy-injector 自己也是 Pod，它要启动就得先过这道 webhook——于是 Linkerd 等 Kubernetes 把控制面拉起来，Kubernetes 等 Linkerd 把 webhook 拉起来。把 `kube-system` 排除在外，等于给「拉起 Linkerd 自身」这条链路留了一个豁免口。

最后注意，HA 模式**要求**三个控制面副本分别运行在不同的 Node 上，也就是说你的集群至少要有三个 Node 才能用 HA 模式。（这也是 HA 模式不是默认值的原因：它在单节点的 Demo 集群上跑不起来。）

关于 Linkerd HA 模式的更多细节，见 [Linkerd HA 模式文档](https://linkerd.io/2.13/features/ha/)。

### 4. 使用自己的镜像仓库

为上生产做准备时的另一个关键考虑是镜像管理。Linkerd 发布的镜像只发布在一个仓库里，即 GitHub Container Registry（GHCR）。这通常没什么问题，但这也意味着一旦 GHCR 不可用或不可达，Pod 就起不来。

缓解这个风险最简单的办法是**跑你自己的镜像仓库**，把镜像的可用性直接握在自己手里。这听起来吓人，其实并不难：Linkerd 的[私有 Docker 仓库文档](https://linkerd.io/2.13/tasks/using-a-private-docker-repository/)把怎么配置讲得很清楚。

### 5. 弄清楚怎么安装和升级 Linkerd

生产环境我们推荐用 Helm 安装 Linkerd，并推荐使用 HA 模式。因此，弄清楚怎么真正用 Helm 完成安装和升级就至关重要。

#### 安装

既然要用 Helm 以 HA 模式安装 Linkerd，你就需要**从 Helm chart 里取出 `values-ha.yaml`**：执行 `helm fetch --untar linkerd/linkerd-control-plane`，然后把 `linkerd-control-plane/values-ha.yaml` 拷进你的版本控制系统。`values-ha.yaml` 应该不需要任何修改，但值得读一遍确认这一点。

确认过 `values-ha.yaml` 之后，用 `helm install` 加上 `-f path/to/your/values-ha.yaml` 参数执行安装。[Linkerd 关于用 Helm 安装的文档](https://linkerd.io/2/tasks/install-helm/)对此有更详细的说明。

#### 升级

Linkerd 的升级通常很直接，但**永远要读 release notes**，并且永远先在非生产环境里测试。用 `helm upgrade` **先升级控制面**，然后通过重启工作负载、让控制面注入新版本的 proxy，逐步铺开数据面的升级。（这个流程的更多细节见 [Linkerd 升级文档](https://linkerd.io/2/tasks/upgrade/)。）

这里的顺序很重要：先动控制面总是受支持的，因为数据面被设计成能容忍临时的版本偏斜——但升级时**不要跳过大版本**。从 2.10.2 到 2.11.1 再到 2.12.3 没问题；直接从 2.10.2 到 2.12.3 则不受支持。

{{< figure src="/images/posts/cncf/480-workshop-recap-running-linkerd-in-production/02-upgrade-order.svg"
    caption="升级顺序：先 helm upgrade 控制面，再滚动重启工作负载让数据面换上新 proxy；跨度只允许逐个大版本来。" >}}

还值得一提的是一对 Helm 参数：`reuse-values` 和 `reset-values`。基本上，`reuse-values` 让 Helm 沿用上一次安装时的 values，而 `reset-values` 让 Helm 使用新 chart 里的 values。（命令行上的覆盖在任何情况下都生效。）

（希望你永远不需要降级 Linkerd，但如果真要降，流程和升级完全一样——先控制面，再数据面。由于 Helm 没有专门用于降级的命令，实际上是靠 `helm upgrade --version` 指定一个更老的版本完成的。这时候把配置放在版本控制里就显得格外有用。）

### 6. 尽可能收紧访问权限

安装完成之后，要注意访问控制。在 Linkerd mesh 里，共同组成云原生应用的若干微服务各自拥有独立身份，这让 Linkerd 能为微服务之间的通信提供非常细粒度的授权控制。举个例子：渲染 UI HTML 的那个微服务，真的需要访问权限去查某个用户的银行余额吗？多半不需要。

遵循最小权限原则——**不授予微服务并不需要的访问权限**——就能提升整个应用的安全性。有一期 [SMA 专门讲 Linkerd 的策略管理](https://buoyant.io/service-mesh-academy/a-deep-dive-into-route-based-policy)，细节讲得很透；但最简单的做法是：先按整个命名空间限制访问，之后按需逐步添加路由。一个很好的起步工具是 `linkerd viz profile --tap` 命令，它能根据观测到的流量生成 ServiceProfile。

### 7. 搭好监控与告警

最后一块你肯定需要的是高效的监控与告警。**生产环境不要用 `linkerd viz` 安装的那套 Prometheus**：生产指标应该放到集群外面，可以是 [Buoyant Cloud](https://buoyant.io/cloud)、[Datadog](https://www.datadoghq.com/) 这类指标服务商，或者你自己维护的[外部 Prometheus](https://linkerd.io/2.13/tasks/external-prometheus/)。

你应该**同时为控制面和数据面设置告警**。控制面组件基本上应该一直显示 100% 成功率：低于这个值就该去查。针对延迟和资源用量的告警会非常有帮助，但具体阈值需要你根据自己的情况实测后确定。

最后，别忘了**为 TLS 证书过期设置告警**！这是一项极简单的措施，却能帮你省掉大量痛苦。

### 8. 学会怎么调试 Linkerd

运气好的话，你永远不需要调试 Linkerd；但真需要的时候要记住：**调试 Linkerd 本质上就是在调试一个 Kubernetes 工作负载**，只不过它比较复杂。这意味着常用的 `kubectl` 命令依然有用，`linkerd` CLI 里的若干命令也同样有用：

- `kubectl events`：Pod 状态不是 Running 时用它。
- `kubectl logs`：查看容器日志。
- `kubectl get`：查看状态信息，尤其是排查 Gateway API 资源时。
- `linkerd check`：验证 Linkerd 是否正常工作。
- `linkerd diagnostics proxy-metrics po/<pod-name> -n linkerd`：查看指定 Pod 中 proxy 的指标。
- `linkerd viz tap`：观察请求流经应用的过程。
- `linkerd identity`：查看某个工作负载的 mTLS 证书信息。
- `linkerd authz` 和 `linkerd diagnostics policy`：分别于 2.11 和 2.13 引入的新命令，对排查策略问题很有帮助。

如果你在查日志，可能需要把日志级别调高。这稍微有点复杂：

- 对于控制面里的 proxy 和 controller，可以编辑 Helm chart 里的 `logLevel` 值来全局修改日志级别。
- 对于 proxy，可以对单个工作负载或命名空间加注解，例如 `config.linkerd.io/proxy-log-level: warn,linkerd2_proxy=trace`。更多选项见[设置 proxy 日志级别的文档](https://linkerd.io/2.13/tasks/modifying-proxy-log-level/)。
- 对于单个 controller，可以修改目标 controller 对应的 [Helm 模板](https://github.com/linkerd/linkerd2/blob/main/charts/linkerd-control-plane/templates/)后重装。
- 注意 Policy controller 和 proxy 用的是 Rust 的级别写法（如 `linkerd=info,warn`），其他组件用的是 Golang 格式（如 `error`）。

最后还有 Linkerd 的 debug sidecar，它自带 `tshark`、`tcpdump`、`lsof` 和 `iproute2`。如果你的运行时允许，它对调试非常有用：细节见[使用 debug sidecar 的文档](https://linkerd.io/2/tasks/using-the-debug-container)。

## 生产环境中的 Linkerd

上面有大量文字和引用，但通读下来你会发现：要让一套 Linkerd 稳定地跑在苛刻的真实生产环境中，其实并不难。Linkerd 能轻松提供安全、可靠与可观测性，同时保持运维的简洁和性能，在这类应用场景里带来的差别是巨大的。

如果你觉得有意思，可以看看 Service Mesh Academy 的工作坊 [Linkerd in Production 101：已针对 2.13 更新](https://buoyant.io/service-mesh-academy/linkerd-in-production-101)，亲手把这里讲的东西过一遍！一如既往，欢迎反馈——你可以在 [Linkerd Slack](https://slack.linkerd.io/) 上找到 `@flynn`。

## 总结

1. **先定证书，再装 Linkerd。** 信任锚私钥放在集群外，issuer 证书交给 cert-manager 每 48 小时自动轮换；这两步能消掉生产环境最常见的停机原因。
2. **HA 模式是生产的默认选项，但它有前提。** 三个副本必须落在三个不同 Node 上，而且 `kube-system` 必须豁免准入 webhook，否则集群和 Linkerd 会互相等待。
3. **配置进 Git、镜像进自己的仓库。** 前者让你知道集群里到底跑着什么，后者让你不依赖上游 GHCR 的可用性；两项都是低成本、高回报。
4. **升级只能单向逐版本进行。** 控制面先升、数据面后升是受支持的顺序；跨大版本升级则不受支持，必须中间版本一个个走过去。
5. **监控要覆盖三层：** 控制面成功率应恒为 100%，数据面的延迟与资源需要实测阈值，TLS 证书到期则是最容易被忽略、代价最高的一项告警。
6. 一句话概括：所谓「生产化」，绝大部分工作都不是改造应用，而是把 Linkerd 自身的证书、部署形态、升级路径和可观测性固定下来。
