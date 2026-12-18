# registry.k8s.io：更快、更省，且已正式可用（GA）

> 原文标题：registry.k8s.io: faster, cheaper and Generally Available (GA)
> 原文链接：https://kubernetes.io/blog/2022/11/28/registry-k8s-io-faster-cheaper-ga/
> 发布日期：2022-11-28
> 原文作者：Adolfo García Veytia (Chainguard), Bob Killen (Google)

---

## 核心要点

- 从 Kubernetes 1.25 开始，镜像仓库从 `k8s.gcr.io` 迁到 [registry.k8s.io](https://registry.k8s.io)，新仓库把负载分散到多个云厂商与区域，等于给 Kubernetes 镜像做了一层 CDN。
- 从 ~~1.25~~ **1.27** 起，Kubernetes 发行版的容器镜像不再发布到 `k8s.gcr.io`，只发到 `registry.k8s.io`。
- 2022 年 12 月的补丁版本会把新的默认仓库域名回移植到所有仍在支持的分支（1.22、1.23、1.24）。
- **没有稳定的域名/IP 清单**：这是一个安全 blob 重定向器，客户端会被送到任意一个后端；用固定 IP/域名白名单或中间人代理的环境会在迁移后**拉取失败**。
- 受限环境的正解是把发行镜像 mirror 到自建私有仓库，而不是去猜后端地址。
- 典型报错是 Pod 沙箱创建失败，出现 `FailedCreatePodSandBox`，常见细节是 `x509: certificate signed by unknown authority`。

## 导读

这次迁移的技术核心只有一句：`registry.k8s.io` 不是一个仓库，而是一个把请求重定向到最近后端的入口。这个设计让下载变快、让项目的带宽成本从单一厂商分摊到多家，但也意味着「把 `k8s.gcr.io` 写进防火墙白名单」这种做法必然失效——后端集合会持续变化，官方不会给出固定清单。文章给了三类实用信息：受影响的时间点、受限环境的应对方式（mirror）、以及要把仓库改回旧域名时 kubeadm 与 kubelet 分别该改哪里。

---

从 Kubernetes 1.25 开始，我们的容器镜像仓库已从 k8s.gcr.io 改为 [registry.k8s.io](https://registry.k8s.io)。新仓库把负载分散到多个云厂商与区域，作用类似于 Kubernetes 容器镜像的内容分发网络（CDN）。这一变化降低了项目对单一实体的依赖，并为大量用户带来更快的下载体验。

## TL;DR：关于这次变化你需要知道什么

- 从 ~~1.25~~ 1.27 起，Kubernetes 发行版的容器镜像不再发布到 k8s.gcr.io，只发布到 registry.k8s.io。
- 在即将到来的 12 月补丁版本中，新的仓库域名默认值会回移植到所有仍在支持中的分支（1.22、1.23、1.24）。
- 如果你运行在受限环境中，并施加了仅允许 k8s.gcr.io 的严格域名/IP 地址访问策略，那么迁移到这个新仓库后**镜像拉取将无法工作**。对这类用户，推荐做法是把发行镜像 mirror 到私有仓库。

如果你想了解我们为什么做这个改动，或者可能遇到哪些问题，请继续往下读。

## Kubernetes 为什么换了镜像仓库？

k8s.gcr.io 托管在为 Kubernetes 项目专门设立的一个自定义 [Google Container Registry](https://cloud.google.com/container-registry)（GCR）域名上。自项目创立以来这一直运作良好，我们感谢 Google 提供这些资源；但今天有其他云厂商与供应商愿意托管镜像，以便为自己平台上的用户提供更好的体验。除了 Google [再次承诺捐赠 300 万美元](https://www.cncf.io/google-cloud-recommits-3m-to-kubernetes/)支持项目基础设施之外，Amazon 也在底特律 KubeCon NA 2022 的主题演讲中宣布了同等金额的捐赠。这将为用户带来更好的体验（服务器更近 = 下载更快），同时也减少 GCR 的出网带宽与成本。registry.k8s.io 会把负载分摊到 Google 与 Amazon 之间，未来还会有更多供应商加入。

## 为什么没有稳定的域名/IP 清单？为什么我不能限制镜像拉取？

registry.k8s.io 是一个[安全的 blob 重定向器](https://github.com/kubernetes/registry.k8s.io/blob/main/cmd/archeio/docs/request-handling.md)，它把客户端连接到最近的云厂商。这一改动的本质意味着：拉取镜像的客户端可能被重定向到大量后端中的任意一个。我们预计后端集合会持续变化，而且随着越来越多云厂商与供应商加入帮忙镜像发行镜像，后端只会增加。

像中间人代理，或限制访问特定 IP/域名清单的网络策略这类限制性控制机制，会因这次改动而失效。对于这些场景，我们建议你把发行镜像 mirror 到由你严格管控的本地仓库。

下图说明为什么「固定一份 IP/域名白名单」这个需求无法被满足：

![registry.k8s.io 把请求重定向到就近的后端，客户端真正连的是后端自己的域名（如 us-west1-docker.pkg.dev）；后端集合随合作方持续变化，所以白名单与中间人代理会在重定向之后的第二跳失效。](/images/posts/kubernetes/469-registry-k8s-io-faster-cheaper-ga/01-blob-redirector.svg)

> 💡 **译注**：为什么「给个固定 IP 清单」这么合理的请求会被拒绝？因为清单一旦公布就会被写进防火墙，而后端是会随合作厂商增减、区域扩容而变的。任何发布出去的清单，在下一次扩容时立刻变成故障源，而且是那种「昨天还好、今天全挂」的故障。把不稳定性收在 DNS 与重定向这一跳里，用 mirror 把稳定性交回给需要它的环境，是唯一能同时满足两边的分工。

更多关于该策略的信息，请参阅 [registry.k8s.io 文档的稳定性一节](https://github.com/kubernetes/registry.k8s.io#stability)。

## 我会看到什么报错？怎么知道我还在用旧地址？

报错取决于你使用的容器运行时类型以及被路由到的端点，但表现形式应该是容器创建失败，并带有 `FailedCreatePodSandBox` 警告。

下面是一条示例错误信息，展示了一个经过代理的部署因证书未知而拉取失败：

```
FailedCreatePodSandBox: Failed to create pod sandbox: rpc error: code = Unknown desc = Error response from daemon: Head “https://us-west1-docker.pkg.dev/v2/k8s-artifacts-prod/images/pause/manifests/3.8”: x509: certificate signed by unknown authority
```

> 💡 **译注**：这条报错里最值得留意的是 URL 中的 `us-west1-docker.pkg.dev`——它已经暴露出客户端实际被重定向到了某个具体后端。中间人代理用自己的证书拆解 TLS，遇到这张意料之外的证书链就判定不可信，于是报 `x509`。所以看到 `unknown authority` 时，先确认是不是代理或白名单拦在了重定向之后的第二跳上，而不是急着怀疑镜像本身。

## 我受这次改动影响，怎么切回旧的仓库地址？

如果使用新的仓库域名不可行，对低于 1.25 的集群版本，你可以切回旧域名。但请记住，最终你还是得切换到新仓库，因为新的镜像 tag 不会再推送到 GCR。

### 在 kubeadm 中改回仓库名

kubeadm 拉取镜像所使用的仓库可以通过两种方式控制：

设置 `--image-repository` 标志。

```
kubeadm init --image-repository=k8s.gcr.io
```

或者在 [kubeadm config](https://kubernetes.io/docs/reference/config-api/kubeadm-config.v1beta3/) 的 `ClusterConfiguration` 中设置：

```
apiVersion: kubeadm.k8s.io/v1beta3
kind: ClusterConfiguration
imageRepository: "k8s.gcr.io"
```

### 在 kubelet 中改回仓库名

kubelet 用于 Pod 沙箱（`pause`）的镜像，可以根据你使用的 Kubernetes 版本，通过配置容器运行时或设置 `--pod-infra-container-image` 标志来覆盖。

其他运行时：[containerd](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#override-pause-image-containerd)、[CRI-O](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#override-pause-image-cri-o)、[cri-dockerd](https://kubernetes.io/docs/setup/production-environment/container-runtimes/#override-pause-image-cri-dockerd-mcr)。

在 v1.23 之前使用 dockershim 时：

```
kubelet --pod-infra-container-image=k8s.gcr.io/pause:3.5
```

## 旧容器仓库冻结

[k8s.gcr.io 镜像仓库将于 2023 年 4 月 3 日起冻结](https://kubernetes.io/blog/2023/02/06/k8s-gcr-io-freeze-announcement/) 一文宣布了旧 k8s.gcr.io 镜像仓库的冻结。更多细节请阅读那篇文章。

## 致谢

**改变是困难的**，但演进我们的镜像服务平台对于确保项目可持续的未来是必要的。我们努力让每一位使用 Kubernetes 的人都能获得更好的体验。来自社区各个角落的众多贡献者长期努力工作，确保我们做出尽可能最好的决策、执行计划，并尽最大努力把这些计划传达出去。

感谢 SIG K8s Infra 的 Aaron Crickenberger、Arnaud Meukam、Benjamin Elder、Caleb Woodbine、Davanum Srinivas、Mahamed Ali 和 Tim Hockin，SIG Node 的 Brian McQueen 和 Sergey Kanzhelev，SIG Cluster Lifecycle 的 Lubomir Ivanov，SIG Release 的 Adolfo García Veytia、Jeremy Rickard、Sascha Grunert 和 Stephen Augustus，SIG Contribex 的 Bob Killen 和 Kaslin Fields，以及安全响应委员会的 Tim Allclair。还要特别感谢作为联络人与我们云厂商伙伴对接的朋友们：Amazon 的 Jay Pipes 与 Google 的 Jon Johnson Jr.。

*本文于 2023 年 2 月 28 日更新。*

---

## 总结

- **本质是重定向器，不是镜像站**：`registry.k8s.io` 把客户端导向最近的云厂商后端，后端集合会持续变动，因此官方永远不会提供一份稳定的域名/IP 清单。
- **受限环境只有一条正路**：把发行镜像 mirror 到自建私有仓库。靠白名单、限特定 IP、中间人代理这类手段，在重定向之后必然失效，典型症状是 `FailedCreatePodSandBox` 加 `x509: certificate signed by unknown authority`。
- **时间线要记准**：1.25 起默认域名改为新仓库；~~1.25~~ 1.27 起旧仓库彻底不再接收新镜像；2022 年 12 月的补丁版本把新默认值回移植到 1.22/1.23/1.24 分支；旧仓库在 2023 年 4 月 3 日冻结。
- **回退只对 <1.25 有效**：kubeadm 用 `--image-repository` 或 `ClusterConfiguration.imageRepository`，kubelet 用运行时配置或 `--pod-infra-container-image`，两处都要改，只改一处仍会拉到新域名。
- **省钱与提速是同一件事**：负载分摊到多家厂商既缩短了下载路径，也把 GCR 的出网带宽成本摊薄——Google 300 万美元的续捐与 Amazon 的等额捐赠是这次改造的资金背景。
