# k8s.gcr.io 重定向到 registry.k8s.io：你需要知道的一切

> 原文标题：k8s.gcr.io Redirect to registry.k8s.io - What You Need to Know
> 原文链接：https://kubernetes.io/blog/2023/03/10/image-registry-redirect/
> 发布日期：2023-03-10
> 原文作者：Bob Killen (Google)、Davanum Srinivas (AWS)、Chris Short (AWS)、Frederico Muñoz (SAS Institute)、Tim Bannister (The Scale Factory)、Ricky Sadowski (AWS)、Grace Nguyen (Expo)、Mahamed Ali (Rackspace Technology)、Mars Toktonaliev (independent)、Laura Santamaria (Dell)、Kat Cosgrove (Dell)

---

## 核心要点

- 2023 年 3 月 20 日（周一）起，旧仓库 `k8s.gcr.io` 的流量会被重定向到社区自有的 `registry.k8s.io`，最终目标是彻底下线旧仓库。
- 如果你的环境做了严格的域名或 IP 白名单、只允许 `k8s.gcr.io`，重定向生效后**镜像将无法拉取**——这是本次变更中最需要提前处置的风险点。
- 少数不处理 HTTP 重定向的非标准客户端也需要直接指向 `registry.k8s.io`。
- `k8s.gcr.io` 上的**所有**镜像都受影响，不只 Kubernetes 发行版：`dns/k8s-dns-node-cache`、`ingress-nginx/controller`、`node-problem-detector/node-problem-detector` 等子项目镜像也在其中。
- 重定向只是过渡手段，旧仓库会在未来被彻底淘汰；官方要求尽快把清单改到新仓库，或把镜像复制到自建仓库 / 配置 pull-through cache。
- 与重定向独立的是：`k8s.gcr.io` 自 2023 年 4 月 3 日起冻结，不再有新版本、补丁或安全更新。

## 导读

这是一篇纯运维向的变更通告，回答的是一个很具体的问题：3 月 20 日之后我的集群会不会拉不到镜像。答案对绝大多数人是「不会」——重定向对正常客户端是透明的；但对网络安全策略严格限制出网目标的环境是「会」，因为白名单里只有 `k8s.gcr.io`，重定向引入的新域名和新 IP 段会直接被拦掉，表现为 `ErrImagePull`、`ImagePullBackOff` 或 `FailedCreatePodSandBox`。文章给了完整的排查与处置路径：先用一条 `kubectl run` 测连通性，再用五种方法把还在引用旧仓库的镜像找出来（jsonpath 一行命令、krew 插件 `community-images`、直接扫清单和 chart、Gatekeeper/Kyverno 策略阻断），最后按需复制镜像或配置缓存。文末还解释了「为什么要换成社区自有仓库」以及「为什么要加重定向」这两件事背后的成本账。

---

3 月 20 日（周一），`k8s.gcr.io` 仓库[将被重定向到社区自有的仓库](https://kubernetes.io/blog/2022/11/28/registry-k8s-io-faster-cheaper-ga/)，也就是 **`registry.k8s.io`**。

![重定向之后的拉取路径：kubelet 先向 k8s.gcr.io 发起请求，拿到 307 后被送往 registry.k8s.io 的区域后端。受限环境的断点就在这一步——被拦截的新域名会以证书错误的形态暴露出来。](/images/posts/kubernetes/496-image-registry-redirect/01-redirect-path.svg)

## TL;DR：这次变更你需要知道什么

- 3 月 20 日（周一）起，来自旧仓库 `k8s.gcr.io` 的流量会被重定向到 `registry.k8s.io`，最终目标是让 `k8s.gcr.io` 退役。
- 如果你运行在受限环境中，并且应用了只允许 `k8s.gcr.io` 的严格域名或 IP 访问策略，那么 `k8s.gcr.io` 开始重定向到新仓库之后，**镜像将无法拉取**。
- 少数不按标准处理镜像仓库发出的 HTTP 重定向的客户端，需要被直接指向 `registry.k8s.io`。
- 重定向只是帮助用户完成切换的临时手段。已废弃的 `k8s.gcr.io` 仓库会在某个时间点被淘汰。**请尽快更新你的清单，改为指向 `registry.k8s.io`**。
- 如果你自建镜像仓库，也可以把需要的镜像复制过去，以减少对社区自有仓库的流量压力。

如果你认为自己可能受影响，或者想进一步了解这次变更，请继续往下读。

## 如何判断自己是否受影响

要测试到 `registry.k8s.io` 的连通性、并确认能否从那里拉取镜像，可以在你选定的命名空间里执行下面这条示例命令：

```
kubectl run hello-world -ti --rm --image=registry.k8s.io/busybox:latest --restart=Never -- date
```

运行上面的命令，一切正常时你会看到类似下面的输出：

```
$ kubectl run hello-world -ti --rm --image=registry.k8s.io/busybox:latest --restart=Never -- date
Fri Feb 31 07:07:07 UTC 2023
pod "hello-world" deleted
```

## 受影响时会看到什么报错

报错形式取决于你使用的容器运行时以及被路由到的端点，但通常会表现为 `ErrImagePull`、`ImagePullBackOff`，或者容器创建失败并给出 `FailedCreatePodSandBox` 警告。

下面是一个示例报错，展示了一个经过代理的部署因为证书未知而拉取失败：

```
FailedCreatePodSandBox: Failed to create pod sandbox: rpc error: code = Unknown desc = Error response from daemon: Head "https://us-west1-docker.pkg.dev/v2/k8s-artifacts-prod/images/pause/manifests/3.8": x509: certificate signed by unknown authority
```

## 哪些镜像会受影响

`k8s.gcr.io` 上的**所有**镜像都会受这次变更影响。`k8s.gcr.io` 上托管的不只是 Kubernetes 发行版镜像，大量 Kubernetes 子项目也把镜像放在这里。举例来说，`dns/k8s-dns-node-cache`、`ingress-nginx/controller` 和 `node-problem-detector/node-problem-detector` 都在其中。

## 我确实受影响了，该怎么办

对于运行在受限环境中、确实受影响的用户，最佳选择是把所需镜像复制到私有仓库，或者在自己的仓库上配置 pull-through cache。

在仓库之间复制镜像有不少工具，[crane](https://github.com/google/go-containerregistry/blob/main/cmd/crane/doc/crane_copy.md) 就是其中之一，用 `crane copy SRC DST` 即可把镜像复制到私有仓库。也有厂商专用工具，比如 Google 的 [gcrane](https://cloud.google.com/container-registry/docs/migrate-external-containers#copy)，功能类似，但针对自家平台做了优化。

## 如何找出哪些镜像还在用旧仓库，并修掉它们

**方案 1**：用我们[早前那篇博客](https://kubernetes.io/blog/2023/02/06/k8s-gcr-io-freeze-announcement/#what-s-next)里的一行 `kubectl` 命令：

```
kubectl get pods --all-namespaces -o jsonpath="{.items[*].spec.containers[*].image}" |\
tr -s '[[:space:]]' '\n' |\
sort |\
uniq -c
```

**方案 2**：社区开发了一个 `kubectl` 的 [krew](https://krew.sigs.k8s.io/) 插件 [`community-images`](https://github.com/kubernetes-sigs/community-images#kubectl-community-images)，它会扫描并报告所有还在使用 `k8s.gcr.io` 端点的镜像。

如果你装了 krew，可以用下面的命令安装：

```
kubectl krew install community-images
```

然后生成报告：

```
kubectl community-images
```

其他安装方式与示例输出见仓库：[kubernetes-sigs/community-images](https://github.com/kubernetes-sigs/community-images)。

**方案 3**：如果你没法直接访问集群，或者要管很多集群，最好的办法是在清单和 chart 里搜索 *"k8s.gcr.io"*。

**方案 4**：如果你想禁止基于 `k8s.gcr.io` 的镜像在集群中运行，[Gatekeeper](https://open-policy-agent.github.io/gatekeeper-library/website/) 和 [Kyverno](https://kyverno.io/) 的示例策略可以在 [AWS EKS Best Practices 仓库](https://github.com/aws/aws-eks-best-practices/tree/master/policies/k8s-registry-deprecation)里找到，它们会阻止这类镜像被拉取。这些第三方策略可以用在任何 Kubernetes 集群上。

**方案 5**：作为**最后**的选择，你可以用[变更准入 Webhook（Mutating Admission Webhook）](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#what-are-admission-webhooks)动态改写镜像地址。这只能算过渡手段，直到你的清单更新完毕。[k8s-gcr-quickfix](https://github.com/abstractinfrastructure/k8s-gcr-quickfix) 里有一个（第三方）变更 Webhook 和 Kyverno 策略可以参考。

> 💡 **译注**：为什么一个 HTTP 重定向会让镜像拉不下来？因为容器运行时拉镜像不是「跟着跳转走」那么简单：它先向 `/v2/` 发请求协商协议，再按 manifest、layer 逐个下载，每一步都是独立的 HTTPS 请求。当 `k8s.gcr.io` 返回 307 时，运行时会去请求重定向目标——而这个目标域名（例如 `us-west1-docker.pkg.dev`）和它背后的 IP 段，很可能不在你的出网白名单里。所以「白名单只放了 `k8s.gcr.io`」的环境会在这里断开，报错常常伪装成证书问题（`x509: certificate signed by unknown authority`），因为被拦截的其实是中间代理。方案 1–3 是「找出来」，方案 4–5 是「硬拦截」，官方明确说方案 5 只应作为过渡：它把镜像地址的真相藏进了 Webhook 里，日后排查会非常痛苦。

## 为什么 Kubernetes 要换镜像仓库

`k8s.gcr.io` 托管在一个专为 Kubernetes 项目搭建的 [Google Container Registry（GCR）](https://cloud.google.com/container-registry)自定义域名上。自项目诞生以来这套方案一直运转良好，我们也感谢 Google 提供这些资源；但今天，其他云厂商和供应商也愿意托管镜像，以便为自家平台上的用户提供更好的体验。除了 Google 去年[重申捐赠 300 万美元](https://www.cncf.io/google-cloud-recommits-3m-to-kubernetes/)支持项目基础设施之外，Amazon Web Services 也在 [KubeCon NA 2022 底特律站的主题演讲](https://youtu.be/PPdimejomWo?t=236)中宣布了一笔对等金额的捐赠。这会让用户体验更好（服务器更近 = 下载更快），同时也降低了 GCR 的出网带宽与成本。

关于这次变更的更多细节，请参阅 [registry.k8s.io：更快、更便宜、正式可用（GA）](https://kubernetes.io/blog/2022/11/28/registry-k8s-io-faster-cheaper-ga/)。

## 为什么要设置重定向

项目在去年[随 1.25 版本切换到了 registry.k8s.io](https://kubernetes.io/blog/2022/11/28/registry-k8s-io-faster-cheaper-ga/)；但大部分镜像拉取流量仍然指向旧端点 `k8s.gcr.io`。这对项目来说已经不可持续：流量没有用上其他供应商捐赠给项目的资源，而且我们正面临因承担这部分流量成本而资金耗尽的危险。

重定向能让项目用上这些新资源，显著削减出网带宽成本。我们预计这次变更只会影响一小部分用户——运行在受限环境中的，或者使用不正确处理重定向的陈旧客户端的。

## k8s.gcr.io 后续会怎样

与重定向这件事独立，`k8s.gcr.io` 会被冻结，[2023 年 4 月 3 日之后不再更新新镜像](https://kubernetes.io/blog/2023/02/06/k8s-gcr-io-freeze-announcement/)。`k8s.gcr.io` 不会再有新版本、补丁或安全更新。它会继续可用以帮助大家迁移，但**一定**会在未来被彻底淘汰。

## 我还有问题，该去哪里

想进一步了解 `registry.k8s.io` 以及它为什么被开发出来，请看 [registry.k8s.io：更快、更便宜、正式可用](https://kubernetes.io/blog/2022/11/28/registry-k8s-io-faster-cheaper-ga/)。

想了解镜像冻结以及最后一批可用镜像，请参阅这篇博客：[k8s.gcr.io 镜像仓库将于 2023 年 4 月 3 日起冻结](https://kubernetes.io/blog/2023/02/06/k8s-gcr-io-freeze-announcement/)。

关于 `registry.k8s.io` 的架构与它的[请求处理决策树](https://github.com/kubernetes/registry.k8s.io/blob/8408d0501a88b3d2531ff54b14eeb0e3c900a4f3/cmd/archeio/docs/request-handling.md)，可以在 [kubernetes/registry.k8s.io 仓库](https://github.com/kubernetes/registry.k8s.io)里找到。

如果你认为在新仓库或重定向中遇到了 bug，请在 [kubernetes/registry.k8s.io 仓库](https://github.com/kubernetes/registry.k8s.io/issues/new/choose)里开一个 issue。**在创建新 issue 之前，请先检查是否已有类似的 issue**。

---

## 总结

- **绝大多数人不需要做任何事**：重定向对正常的 CRI 运行时是透明的，`imagePullBackOff` 只会出现在「白名单只放 `k8s.gcr.io`」或「客户端不跟重定向」这两类环境里。先跑文中的 `kubectl run` 命令测一次，比读十遍通告更有效率。
- **要改的是清单，不是集群**：真正的待办项是人写过的 YAML、Helm chart、CI 脚本、离线镜像清单里硬编码的 `k8s.gcr.io`。`community-images` 插件与 jsonpath 命令能一次性把它们列全。
- **报错可能骗人**：受限环境下的失败常表现为 `x509: certificate signed by unknown authority` 或 `FailedCreatePodSandBox`，看起来像证书或 CRI 的问题，实际是出网策略拦住了重定向目标。排查顺序应该是「先看网络策略，再看镜像地址」。
- **重定向与冻结是两条独立的时间线**：3 月 20 日是重定向开始，4 月 3 日是旧仓库冻结。前者的影响是「拉不到新地址」，后者的影响是「没有新镜像」，两个日期都要进运维日历。
- **镜像地址最终应当唯一**：官方建议把镜像复制到私有仓库或做 pull-through cache，或者干脆只用 `registry.k8s.io`。用 Mutating Webhook 动态改写只是临时补丁——它会让「镜像是从哪来的」这个问题在日后变得难以追踪。
