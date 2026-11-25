# 在云上部署 Linkerd：Azure、AWS 还是 GCP

> 原文标题：Deploying Linkerd in the Cloud: Azure, AWS, or GCP
> 原文链接：https://www.cncf.io/blog/2023/06/21/deploying-linkerd-in-the-cloud-azure-aws-or-gcp/
> 发布日期：2023-06-21
> 原文作者：Michael Levan

---

## 核心要点

- 三种部署方式对应三种场景：`linkerd` CLI 用于开发/测试/本地，Helm 是生产环境推荐方式，HA 模式（`values-ha.yaml`）用于必须扛住单节点故障的生产集群。
- 云厂商与部署方式可以**任意组合**——CLI 能装 GKE，HA 也能装 EKS，三种示例读全才能建立完整认知。
- mTLS 需要两级证书：`root-ca` 作信任锚、`intermediate-ca`（`--not-after 8760h`）签发 proxy 的 CSR；证书可用 `step`、OpenSSL 或 Let's Encrypt 生成。
- Linkerd **HA 模式硬性要求至少 3 个 worker 节点**，否则无法跨单节点故障运行；装好后每个 Deployment 有 3 个副本、分散在不同节点上。
- EKS 配 Kubernetes 1.23（当时 EKS 默认版本）且使用 docker 运行时，必须加 `--set proxyInit.runAsRoot=true`，否则 proxy-init 容器会报错退出。
- 应用侧的部署完全相同：`linkerd inject` 只注入会创建 Pod 的资源（Deployment），Namespace、ServiceAccount、Service 一律 skipped。

## 导读

这是一篇实操型教程，回答的是「Linkerd 到底该怎么装」这个把很多人挡在门外的问题。作者的切入点是：Service Mesh 被认为复杂，但 Linkerd 的复杂度主要来自「装法太多」而非概念本身——CLI、Helm、HA 三种路径各有适用边界。文章按 AKS→EKS→GKE 的顺序演示三种装法，每一段都给出可复制的完整命令、期望输出和校验点（`linkerd check` 的绿色 √），并把最容易踩的坑（证书、`proxyInit.runAsRoot`、节点数）就地标注出来。真正有价值的部分是它把「部署方式」和「云厂商」这两个变量解耦了：任何组合都成立，选择依据是环境用途而不是底层云。

---

Linkerd 在云上有三种装法，对应三种环境。下图是两条最主要的路径在关键差异上的对照：

{{< figure src="/images/posts/cncf/434-deploying-linkerd-in-the-cloud-azure-aws-or-gcp/01-install-paths.svg"
    caption="CLI 与 Helm 两条安装路径：控制面组件相同，差别在副本数、证书来源与升级方式。" >}}

正如我在 [Linkerd 入门](https://buoyant.io/blog/introduction-to-the-linkerd-service-mesh)一文中所讨论的，Service Mesh 提供了重要且强大的安全性、可靠性和可观测性能力。尽管不少工程师因为觉得它复杂而对落地 Service Mesh 望而却步，但如果你用的是 Linkerd，就没有任何理由再等下去。

今天我们演示 Linkerd 的三种不同部署方式：

1. 用 **linkerd CLI** 在 Azure 上部署 Linkerd。CLI 适合开发、测试或本地环境。
2. 接着用 **Helm** 在 AWS 上部署 Linkerd。Helm 是生产环境部署 Linkerd 的推荐方式。
3. 最后用 Helm 在 GKE 上以 **HA 模式**部署 Linkerd。生产环境强烈推荐 HA 模式。

部署方式和云厂商可以**任意混搭**。用 CLI 装 GKE；或者在 AWS 上用 HA 模式的 Helm——任何方式在任何云上都可用。把三个示例都读完，你会得到最完整的图景。

## 准备：生成证书

我们要探讨的是生产可用的方法，其中一些方案需要你自己的 mTLS 证书。因此你需要一种生成它们的手段。本教程里我用 [Step](https://smallstep.com/docs/step-cli/installation/index.html)。当然，证书怎么生成完全由你决定：可以用 OpenSSL、Let's Encrypt 或任何其他证书工具。如果你想按我的方式来，可以看[这里的 Step 安装指南](https://smallstep.com/docs/step-cli/installation/index.html)。

Step 的安装方式随操作系统而异。在 MacOS 和多数 Linux 系统上可以用 [homebrew](https://brew.sh/)：

```
brew install step
```

如果你跑的是 Ubuntu 这类 Debian 系 Linux，可以用下面的 Debian 方式：

```
wget https://dl.step.sm/gh-release/cli/docs-cli-install/v0.23.1/step-cli_0.23.1_amd64.deb sudo dpkg -i step-cli_0.23.1_amd64.deb
```

安装完成后，用这条命令创建 mTLS 所需的证书和私钥：

```
step certificate create root.linkerd.cluster.local ca.crt ca.key \
     --profile root-ca --no-password --insecure
```

输出很简单——**step** 只是确认信息已保存到你指定的文件里。

```
Your certificate has been saved in ca.crt.
Your private key has been saved in ca.key.
```

接着，创建用于签发 Linkerd proxy CSR 的证书和私钥。

```
step certificate create identity.linkerd.cluster.local issuer.crt issuer.key \
     --profile intermediate-ca --not-after 8760h --no-password --insecure \
     --ca ca.crt --ca-key ca.key
```

同样，输出只是确认密钥保存位置的简单信息：

```
Your certificate has been saved in issuer.crt.
Your private key has been saved in issuer.key.
```

现在你有了证书和私钥，就可以在各种环境里用它们了。下面看看在 AKS 上怎么用。

两级证书的分工如下图所示：

{{< figure src="/images/posts/cncf/434-deploying-linkerd-in-the-cloud-azure-aws-or-gcp/02-cert-chain.svg"
    caption="Linkerd 的 mTLS 证书链：信任锚只注入控制面，中间 CA 由 identity 组件持有，proxy 的身份证书在运行时动态签发。" >}}

> 💡 **译注**：为什么必须是两级而不是一张自签证书？因为 Linkerd 的 proxy 证书默认 24 小时就轮换一次，签发动作由控制面的 `linkerd-identity` 组件在 Pod 启动时完成。如果只有一张根证书，那么轮换就等于换根——所有已注入的 proxy 都要重新配置信任锚，滚动更新期间必然出现中断。拆成「根只做信任锚、中间 CA 负责日常签发」之后，轮换只是中间层的事，根证书可以几年不动。这也是 `--not-after 8760h`（一年）的含义：中间 CA 有明确有效期，到期前需要重新签发并 `helm upgrade`。

## 在 Azure Kubernetes Service（AKS）上部署 Linkerd

拿着刚创建的证书和私钥，你就可以在 Azure Kubernetes Service（AKS）上部署 Linkerd 了。这一节我们用 CLI 部署 Linkerd（记住，这只推荐用于开发、测试或本地环境——生产环境请按下一节所述使用 Helm）。虽然用 CLI 安装 Linkerd 时并不强制自己生成证书和私钥，但推荐这么做，这样你清楚自己在用哪套证书，并且对密钥管理有完全掌控。

好，回到我们的 CLI。先确保 Linkerd 的 Custom Resource Definition（CRD）已正确安装：

```
linkerd install --crds | kubectl apply -f -
```

要检查并确认 CRD 安装成功，运行：

```
kubectl get crd | grep linkerd
```

输出大致如下（日期当然会不同）：

```
NAME                                           CREATED AT
meshtlsauthentications.policy.linkerd.io       2023-05-15T13:58:22Z
httproutes.policy.linkerd.io                   2023-05-15T13:58:22Z
serviceprofiles.linkerd.io                     2023-05-15T13:58:22Z
servers.policy.linkerd.io                      2023-05-15T13:58:22Z
networkauthentications.policy.linkerd.io       2023-05-15T13:58:22Z
authorizationpolicies.policy.linkerd.io        2023-05-15T13:58:22Z
serverauthorizations.policy.linkerd.io         2023-05-15T13:58:22Z
dataplanes.linkerd.buoyant.io                  2023-05-15T13:59:47Z
controlplanes.linkerd.buoyant.io               2023-05-15T13:59:47Z
```

CRD 安装成功后，用 CLI 安装 Linkerd：

```
linkerd install \
        --identity-trust-anchors-file ca.crt \
        --set proxyInit.runAsRoot=true \
        --identity-issuer-certificate-file issuer.crt \
        --identity-issuer-key-file issuer.key \ 
    | kubectl apply -f -
```

这里的 **kubectl** apply 会输出大量内容；**linkerd install** 创建的 Kubernetes 资源相当多！等它跑完，检查一下一切正常：

```
linkerd check
```

这同样会产生不少输出：重要的是每一项状态都显示绿色对勾（√）。最后你应该看到：

```
Status check results are √
```

……这说明 Linkerd 已经就绪！

我们用一个 demo 应用来测试 Linkerd。我会用 [Emojivoto demo 应用](https://github.com/BuoyantIO/emojivoto)配合 **linkerd inject** 命令，它会把 sidecar 注入到 Pod 中。

```
curl -sL https://run.linkerd.io/emojivoto.yml \
    | linkerd inject - | kubectl apply -f -
```

在输出中你会看到 Deployment 被「injected」，意味着 Linkerd 的 sidecar 容器被部署了，而其他资源被「skipped」。这符合预期，因为 **linkerd inject** 只会注入那些会创建 Pod 的资源。

```
namespace "emojivoto" skipped
serviceaccount "emoji" skipped
serviceaccount "voting" skipped
serviceaccount "voting" skipped
service "emoji-svc" skipped
service "voting-svc" skipped
service "web-svc" skipped
deployment "emoji" injected
deployment "vote-bot" injected
deployment "voting" injected
deployment "web" injected

namespace/emojivoto created
serviceaccount/emoji created
serviceaccount/voting created
serviceaccount/voting created
service/emoji-svc created
service/voting-svc created
service/web-svc created
deployment/emoji created
deployment/vote-bot created
deployment/voting created
deployment/web created
```

现在你可以在 AKS 上测试应用了！

## 在 Elastic Kubernetes Service（EKS）上部署 Linkerd

上例中我们用 Linkerd CLI 部署了 Linkerd。在 Minikube 或 Kind 这类工具的开发或本地环境里，这是个很好的方法。而这次的 Elastic Kubernetes Service（EKS）部署，我们用 Helm。

先添加 Linkerd 的 Helm 仓库：

```
helm repo add linkerd https://helm.linkerd.io/stable
```

接着安装 Linkerd 的 CRD：

```
helm install linkerd-crds linkerd/linkerd-crds \
             -n linkerd --create-namespace
```

和 **linkerd apply** 或 **linkerd check** 一样，Helm 会输出信息告诉你进展。关键是要以这句结束：

```
The linkerd-crds chart was successfully installed. 🎉
```

之后，用 Helm 安装 Linkerd 控制面。Helm install 命令会包含：

- 第一节创建的 mTLS 证书与 mTLS 私钥；以及
- 用于安装 Linkerd 的 linkerd Namespace。

```
helm install linkerd-control-plane linkerd/linkerd-control-plane \
     -n linkerd \
     --set-file identityTrustAnchorsPEM=ca.crt \
     --set-file identity.issuer.tls.crtPEM=issuer.crt
```

### 警告

如果你在 EKS 上用的是 Kubernetes 1.23 版本（这是当时 EKS 的默认版本），需要在 Helm 命令中加上 **--set proxyInit.runAsRoot=true**：

```
helm install linkerd-control-plane linkerd/linkerd-control-plane \
     -n linkerd \
     --set-file identityTrustAnchorsPEM=ca.crt \
     --set-file identity.issuer.tls.crtPEM=issuer.crt \
     --set proxyInit.runAsRoot=true
```

不加的话会得到报错：

```
There are nodes using the docker container runtime and proxy-init container must run as root user.
```

回到刚才的进度。

Helm 同样会输出信息告诉你它刚刚做了什么。只要它以这句结束：

```
The linkerd control plane was successfully installed. 🎉
```

那就一切正常。最后运行 **linkerd check**，看它以

```
Status check results are √
```

结束。

此时，你可以按「Azure Kubernetes Service（AKS）」一节末尾给出的步骤部署 Emojivoto 应用。应用的部署方式不会随集群不同而改变。

> 💡 **译注**：`proxyInit.runAsRoot=true` 这个坑值得展开一句。Linkerd 的 sidecar 注入依赖一个 init container（`linkerd-init`）去改 Pod 的 iptables 规则，把进出流量重定向到 proxy。Kubernetes 1.23 时代很多集群仍用 dockershim/docker 运行时，其网络命名空间的权限模型要求 init container 以 root 运行；1.24 之后换成 containerd/CRI-O 且支持 `securityContext` 的细粒度能力，才允许非 root 完成同样的操作。所以这不是「版本越新越要加」，而是「旧运行时才要加」——升级集群后应当把这个 flag 去掉，让 proxy-init 以最小权限运行。

## 在 Google Kubernetes Engine（GKE）上部署 Linkerd

最后一节，我们在 Google Kubernetes Engine（GKE）上用同样的 Helm 方式部署 Linkerd，但这次使用 Linkerd 的高可用（HA）模式。

Linkerd HA 模式的第一项要求是：Kubernetes 集群至少有 3 个 worker 节点，这样集群才能扛住单节点故障。节点少于 3 个时 Linkerd HA 无法工作。运行 **kubectl get nodes** 应该看到类似这样的输出：

```
NAME                                  STATUS  ROLES   AGE  VERSION
gke-gke01-default-pool-47a0bc0a-jgql  Ready     14m  v1.24.8-gke.2000
gke-gke01-default-pool-47a0bc0a-qq88  Ready     14m  v1.24.8-gke.2000
gke-gke01-default-pool-47a0bc0a-wcbl  Ready     14m  v1.24.8-gke.2000
```

关键不在于节点是什么类型、有多旧，而在于至少有 3 个。

这里的开头部分和 EKS 一节完全相同：如果还没添加 Helm 仓库，先添加：

```
helm repo add linkerd https://helm.linkerd.io/stable
```

然后安装 Linkerd 的 CRD：

```
helm install linkerd-crds linkerd/linkerd-crds \
             -n linkerd --create-namespace
```

并等待 Helm 输出以

```
The linkerd-crds chart was successfully installed. 🎉
```

结束。

用 Helm 安装 Linkerd HA 时，你会使用 Linkerd Helm chart 里附带的 **values-ha.yaml** 文件，而不是非 HA 的 **values.yaml**。先用 **helm fetch** 命令把 chart 解出来，这样你才能访问到 **values-ha.yaml**：

```
helm fetch --untar linkerd/linkerd-control-plane
```

最后一步是用 Helm 安装 Linkerd。注意这次安装与 EKS 安装的关键区别——多了一个指向 **values-ha.yaml** 的 **-f** 参数。

```
helm install linkerd-control-plane linkerd/linkerd-control-plane \
     -n linkerd \
     --set-file identityTrustAnchorsPEM=ca.crt \
     --set-file identity.issuer.tls.crtPEM=issuer.crt \
     --set-file identity.issuer.tls.keyPEM=issuer.key \
     -f linkerd-control-plane/values-ha.yaml
```

同样，Helm 的输出需要以这句结束：

```
The linkerd control plane was successfully installed. 🎉
```

与上文 EKS 部署截图不同，你最终会得到每个 Deployment 三个副本而不是一个（而且再仔细看，你会发现每个副本跑在不同节点上）。运行 **kubectl get pods -n linkerd** 应该看到类似这样的结果：

```
NAME                                      READY   STATUS    RESTARTS   AGE
linkerd-identity-7c95d8cb9d-gsbfc         2/2     Running   0          2m30s
linkerd-identity-7c95d8cb9d-sz88b         2/2     Running   0          2m30s
linkerd-identity-7c95d8cb9d-18epx         2/2     Running   0          2m30s
linkerd-proxy-injector-56cbd84b46-hkfvx   2/2     Running   0          2m30s
linkerd-proxy-injector-56cbd84b46-fhxm1   2/2     Running   0          2m30s
linkerd-proxy-injector-56cbd84b46-j6ahg   2/2     Running   0          2m30s
linkerd-destination-cf56fc5c5-h2mm6       4/4     Running   0          2m30s
linkerd-destination-cf56fc5c5-mlm1z       4/4     Running   0          2m30s
linkerd-destination-cf56fc5c5-6ghuz       4/4     Running   0          2m30s
```

与 EKS 和 AKS 一样，现在 Linkerd 已在运行，你可以按「Azure Kubernetes Service（AKS）」一节末尾给出的步骤部署 Emojivoto 应用：应用的部署方式不会随集群不同而改变。

## 三朵云，三次简单部署

以上就是三个直白的示例：如何在三种不同的云上、用三种不同的部署方式部署 Linkerd。

- 首先展示了 Linkerd CLI，这是在开发、测试或本地环境部署 Linkerd 最简单的方式。我们用的是 AKS，但它当然在任何地方都可用。
- 其次展示了用 Helm 安装，这是生产环境部署 Linkerd 的推荐方式。例子是在 EKS 上做非 HA 安装；这同样适用于其他云。
- 第三、也是最后，展示了 HA 安装，同样用 Helm，这次落在 GKE 上，把主流云厂商补齐。

希望这能很好地说明：Service Mesh 不必复杂。Linkerd 的[设计原则](https://linkerd.io/design-principles/)是尽量减少配置、保持操作简单，确保最重要的特性默认就部署好、无需额外调整。你不需要等待就能为云原生应用获得安全、可观测性和可靠性能力：从第一天起就可以用 Linkerd，从一开始就给自己省掉麻烦。

## 总结

- **先选环境，再选装法。** CLI / Helm / HA 不是「新旧」关系而是「用途」关系：开发环境用 CLI 最快，生产用 Helm 便于版本化管理，需要扛单节点故障才上 HA。
- **证书是唯一必须提前做的功课。** `root-ca` 只做信任锚、`intermediate-ca` 负责签发，这个两级结构让 24 小时轮换不会触发全量重配。用 CLI 可以省掉这步，但那意味着放弃对密钥的掌控。
- **HA 的门槛是节点数，不是配置项。** 少于 3 个 worker 节点时 `values-ha.yaml` 装出来的只是「声明了 3 副本但调度不开」，反而不如老老实实用默认模式。
- **`--set proxyInit.runAsRoot=true` 是运行时补丁，不是长期配置。** 它对应 docker 运行时的权限模型；集群升级到 containerd 之后应当移除，否则等于把 init container 永久留在 root 权限下。
- **应用侧零差异。** 三个云上的应用部署步骤完全一致，`linkerd inject` 的行为也一致（只碰会创建 Pod 的资源）——这正是「任意混搭」能成立的底层原因。
- 一句话：Linkerd 的复杂度被作者压缩成了三张命令清单，剩下的复杂度在证书管理上，而那一部分无法靠工具消除。
