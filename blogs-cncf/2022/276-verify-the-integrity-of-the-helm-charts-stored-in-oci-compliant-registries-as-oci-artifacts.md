# 校验存放在 OCI 兼容仓库中的 Helm Chart 完整性

> 原文标题：Verify the integrity of the Helm Charts stored in OCI-compliant registries as OCI artifacts
> 原文链接：https://www.cncf.io/blog/2022/11/24/verify-the-integrity-of-the-helm-charts-stored-in-oci-compliant-registries-as-oci-artifacts/
> 发布日期：2022-11-24

---

## 核心要点

- Flux v0.36.0 把 cosign 验签能力从 `OCIRepository` 扩展到了 `HelmChart`：在 `HelmRelease` 的 `.spec.chart.spec.verify` 里写 `provider: cosign` 即可，验签不通过就不会下载与调和。
- 验签发生在下载之前，属于「准入式」校验，而不是装完之后再补检查；结果以 `SourceVerified=True` 的 condition 记录在 `HelmChart` 资源状态里。
- 支持 keyless 与 key-based 两种模式：Prometheus 社区用 keyless（Sigstore 的 Fulcio/Rekor，无需自备密钥对），自建 Chart 用 `secretRef` 引用存放公钥的 Secret。
- 前提是 Helm ≥ 3.8.0（此前 OCI 支持为实验特性，需 `HELM_EXPERIMENTAL_OCI=1`），且仓库需符合 OCI Artifact 规范；推送时拿到 digest、按 digest 而非 tag 签名，可避免 tag 漂移导致的验签绕过。
- 演示中 Prometheus Chart（15.18.0）成功验签并部署，`kubectl get pods -n monitoring` 下 5 个工作负载全部 Running。

## 导读

Helm Chart 一旦存进 OCI 仓库，它在供应链上和容器镜像没有区别：可以推送、可以打 tag、也可以被替换。Flux 在 v0.35 为 `OCIRepository` 加了 cosign 支持，v0.36 把同样的能力接到了 Helm 上，于是「Chart 有没有被篡改」这件事可以在调和之前就被拦下。这篇文章用 Prometheus 社区 Chart 走一遍 keyless 验证，再演示自建 Chart 的 key-based 流程，两步都不复杂，但每一步都有关键细节。

---

cosign 集成是 Flux [v0.35 版本](https://github.com/fluxcd/flux2/releases/tag/v0.35.0)中最重要的特性之一。此后我们写了一篇[博客](https://fluxcd.io/blog/2022/10/prove-the-authenticity-of-oci-artifacts/)，讲解如何把该特性用在 [OCIRepository](https://fluxcd.io/flux/components/source/ocirepositories/) 资源上——它可以从容器仓库拉取 OCI artifact。如果你还没读过，建议先去看一遍。

Flux v0.36.0 允许借助 `cosign` 集成来证明 [HelmChart](https://fluxcd.io/flux/components/source/helmcharts/) 资源的真实性。下面我们演示如何用它校验存放在 OCI 兼容仓库中、以 OCI artifact 形式保存的 Helm Chart 的完整性。

> 没去 [#kubecon](https://twitter.com/hashtag/kubecon?src=hash&ref_src=twsrc%5Etfw)，所以有时间准备 Flux 和 Flagger 的发布。Flagger v1.24 带来签名发布与 OCI Helm Chart，Flux v0.36 增加了用 Cosign 校验 Helm Chart 的支持。<https://t.co/6MYwzfMA3W>
>
> —— Stefan Prodan (@stefanprodan) [2022 年 10 月 27 日](https://twitter.com/stefanprodan/status/1585710554018037761?ref_src=twsrc%5Etfw)

从 Helm [v3.8.0](https://helm.sh/blog/storing-charts-in-oci/) 起，Helm 支持把 OCI 仓库作为 Helm Chart 的一种存储方式，作为 Helm 仓库的替代。[Helm CLI](https://helm.sh/docs/helm/helm/) 可以向 OCI 兼容仓库推送、从中拉取 Helm Chart。

**注意：** 在 Helm v3.8.0 之前，OCI 支持是实验性的。要在那些版本里使用，需要把环境变量 `HELM_EXPERIMENTAL_OCI` 设为 `1` 来启用该特性。

既然 Helm Chart 是以 OCI artifact 的形式存放在 OCI 兼容仓库里，我们就能用 cosign 集成来签名和验签。同时，得益于 Flux，你可以用 `OCIRepository` 资源从 OCI 兼容仓库调和纯文本 Kubernetes YAML manifest、Terraform 模块等各类资源。对 Helm Chart，等价的做法是用 [HelmRepository](https://fluxcd.io/flux/components/source/helmrepositories/#helm-oci-repository) 资源。也就是说，把 Helm Chart 以 OCI artifact 存进 OCI 兼容仓库后，你可以让 Flux 这样调和它：

```
---
apiVersion: source.toolkit.fluxcd.io/v1beta2
kind: HelmRepository
metadata:
  name: podinfo
  namespace: default
spec:
  type: "oci"
  interval: 5m0s
  url: oci://ghcr.io/stefanprodan/charts
```

**注意：**

支持 OCI artifact 规范的完整仓库列表可以在这里查看：[OCI-Conformant Products](https://conformance.opencontainers.org/#distribution-spec)。

你打开列表会发现其中还没有 DockerHub，但它很快会被加入——DockerHub 最近宣布了 OCI Artifacts 支持，详情可以读[这里](https://www.docker.com/blog/announcing-docker-hub-oci-artifacts-support/)。

接下来就直接进入正题，看实际怎么用。

我们将部署 [Prometheus](https://prometheus.io/)，用的是它社区的 [Helm Chart](https://github.com/prometheus-community/helm-charts)，该 Chart 以 OCI artifact 形式存放在 OCI 仓库中。最近 Prometheus 社区开始把 Helm Chart 发布到 OCI 仓库，并用 cosign 的 [keyless](https://github.com/sigstore/cosign/blob/main/KEYLESS.md) 方式签名，过程可以看[这里](https://github.com/prometheus-community/helm-charts/pull/2631)。随后我们用 *cosign* 校验，并配置 Flux 在下载与调和之前先校验 Chart 的签名。由于 Prometheus 社区在签名时没有提供密钥对，我们不需要在 HelmChart 资源的 `provider.cosign` 里指定任何 key，就能为 Flux 启用 keyless 验证。

> 为简单起见，我们这里只部署 Prometheus。如果你想安装包含 Grafana、Alertmanager 等组件的完整 Prometheus 套件，请参考 Flux 官方[页面](https://fluxcd.io/flux/guides/monitoring)。

完成这个演示需要三样东西：

- *cosign* CLI
  - <https://docs.sigstore.dev/cosign/installation/>
- 一个 Kubernetes 集群
  - <https://kind.sigs.k8s.io/#installation-and-usage>
- *Flux* CLI
  - <https://fluxcd.io/flux/cmd/>

先创建一个简单的 Kubernetes 集群：

```
kind create cluster
```

用 Flux CLI 做预检：

```
$ flux check --pre
► checking prerequisites
✔ Kubernetes 1.25.3 >=1.20.6-0
✔ prerequisites checks passed
```

检查通过后，就可以在集群上安装 Flux 了。

我们把 Flux 装上——如果需要其他安装选项，请看[安装页面](https://fluxcd.io/flux/installation/)。

```
export GITHUB_USER=developer-guy
export GITHUB_TOKEN=$GITHUB_TOKEN

flux bootstrap github \
  --owner=$GITHUB_USER \
  --repository=flux-cosign-helm-oci-demo \
  --branch=main \
  --path=./clusters/my-cluster \
  --personal
```

**注意：** 别忘了把上面的值换成你自己的信息！

项目遵循 GitOps 实践，因此我们只创建包含 `HelmRepository` 与 `HelmRelease` 资源的文件。把这些改动提交并推送到上游仓库后，Flux 会监听变化，并以其作为配置的 source-of-truth：

```
git clone git@github.com:developer-guy/flux-cosign-helm-oci-demo.git
cd flux-cosign-helm-oci-demo
```

先创建 *HelmRepository* 资源：

```
flux create source helm prometheus-community \
    --url=oci://ghcr.io/prometheus-community/charts \
    --interval=10m \
    --export > ./clusters/my-cluster/prometheus-community-helmrepository.yaml
```

接着创建 *HelmRelease* 资源：

```
flux create helmrelease prometheus \
    --source=HelmRepository/prometheus-community \
    --chart=prometheus \
    --interval=10m \
    --release-name prometheus \
    --target-namespace=monitoring \
    --create-target-namespace \
    --export > ./clusters/my-cluster/prometheus-helmrelease.yaml
```

然后运行下面的命令，向 *HelmRelease* 资源的 `.spec.chart.spec` 加入 `verify` 段，以启用 keyless 验证：

```
yq e '.spec.chart.spec|=({"verify": { "provider": "cosign" } } +.)' ./clusters/my-cluster/prometheus-helmrelease.yaml
```

上面的命令会把下面这段加到 `HelmRelease` 资源的 `.spec.chart.spec` 里：

```
verify:
  provider: cosign
```

然后提交并推送改动：

```
git commit -m "Add prometheus HelmRelease and HelmRepository resources"
git push
```

几秒钟后 Flux 就会应用这些改动。现在检查它们的状态：

> 或者，运行 `flux reconcile source git flux-system` 这条简单命令，立即触发调和。

*HelmRepository* 资源：

```
$ flux get sources helm
NAME                    REVISION        SUSPENDED       READY   MESSAGE
prometheus-community                    False           True    Helm repository is ready
```

*HelmRelease* 资源：

```
$ flux get helmreleases
NAME            REVISION        SUSPENDED       READY   MESSAGE
prometheus      15.18.0         False           True    Release reconciliation succeeded
```

一切正常的话，看看 `monitoring` 命名空间里的 Pod：

```
$ kubectl get pods -n monitoring
NAME                                             READY   STATUS    RESTARTS   AGE
prometheus-alertmanager-54b7d7cf45-2b7zf         2/2     Running   0          115s
prometheus-kube-state-metrics-67f68d64bb-vlmvd   1/1     Running   0          115s
prometheus-node-exporter-46gm6                   1/1     Running   0          115s
prometheus-pushgateway-596cd99697-t79zt          1/1     Running   0          115s
prometheus-server-c458cf6f9-nvstw                2/2     Running   0          115s
```

很好！现在你已经用 Flux 安装了存放在 OCI 仓库里的 Prometheus Helm Chart，并用 *cosign* 完成了校验。

既然它被允许部署进了集群，我们可以认为 Chart 签名已通过验证，但还是再核对一下 *HelmRelease* 的状态，确认验证确实成功：

```
$ kubectl get helmcharts -n flux-system flux-system-prometheus -ojsonpath='{.status.conditions[?(@.type=="SourceVerified")]}'
{"lastTransitionTime":"2022-11-09T13:27:38Z","message":"verified signature of version 15.18.0","observedGeneration":1,"reason":"Succeeded","status":"True","type":"SourceVerified"}
```

这非常酷！Flux 会在 HelmChart 资源的 status 段里加一条 condition 来表示验证状态，验证成功就会写入上面这样的 condition。

下面的流程图把「验签挡在调和之前」这条链路画出来：

{{< figure src="/images/posts/cncf/276-verify-the-integrity-of-the-helm-charts-stored-in-oci-compliant-registries-as-oci-artifacts/01-verify-flow.svg"
    caption="Flux 的验签发生在下载 Chart 之前：source-controller 先向 OCI 仓库取 artifact 与签名，cosign 校验通过后才写入 HelmChart，再由 helm-controller 渲染部署。验签失败时 HelmRelease 不会进入安装阶段。" >}}

## 自己动手（DIY）做法

Prometheus 社区的 Chart 只是一个例子。下面说明如何对自己的 Helm Chart 做同样的事。

1. 创建一个 Helm Chart
2. 把 Helm Chart 打包成 .tar.gz 文件
3. 登录你打算用来存放 Chart 的 OCI 兼容仓库
4. 把 Helm Chart 作为 OCI artifact 推送上去

先创建一个用于存放 Helm Chart 的示例目录：

```
mkdir -p helm-oci-demo
cd helm-oci demo
```

现在把 Helm Chart 打包成 .tar.gz 文件：

```
 helm create nginx
```

打包 Helm Chart：

```
helm package nginx
```

接着登录你打算用来存放 Chart 的 OCI 兼容仓库。本例使用 GitHub Container Registry（ghcr.io）：

```
echo $GHCR_PAT | helm registry login ghcr.io -u $USER --password-stdin
```

**注意：** 别忘了把上面的值换成你自己的信息！

到这里就可以把 Helm Chart 作为 OCI artifact 推送了：

```
$ helm push nginx-0.1.0.tgz oci://ghcr.io/$USER
Pushed: ghcr.io/developer-guy/nginx:0.1.0
Digest: sha256:21f92cbd63ab495d8fc44d54dabc4815c88d37697b3f8b757ca8e51ef178a2e7
```

Chart 已经推到 OCI 仓库了。接下来用 *cosign* 签名。正如 [cosign 所建议](https://github.com/sigstore/cosign#sign-a-container-and-store-the-signature-in-the-registry)的，应始终基于 digest（`@sha256:`）而不是 tag 来签名镜像。因此我们要从上面的输出里取出 digest（本例是 `21f92cbd63ab495d8fc44d54dabc4815c88d37697b3f8b757ca8e51ef178a2e7`），在签名时使用它。

前面看到的是 keyless 方式，这次试试 key-based 方式。为此需要先生成公钥/私钥对：

```
cosign generate-key-pair
```

该命令会生成两个文件：公钥 `cosign.pub` 和私钥 `cosign.key`，存放在当前目录。

现在用私钥给镜像签名：

```
cosign sign --key cosign.key ghcr.io/$USER/nginx@21f92cbd63ab495d8fc44d54dabc4815c88d37697b3f8b757ca8e51ef178a2e7
```

很好！现在已用私钥完成签名。检查一下签名：

```
cosign verify --key cosign.key ghcr.io/$USER/nginx@21f92cbd63ab495d8fc44d54dabc4815c88d37697b3f8b757ca8e51ef178a2e7
```

验证通过！但为了让 Flux 能访问公钥，需要创建一个 Kubernetes Secret 来存放它：

```
kubectl -n flux-system create secret generic cosign-pub \
  --from-file=cosign.pub=cosign.pub
```

现在就能在 Flux 配置里使用它了。其余步骤与上一节相同，为简单起见这里不再重复，只保留 *HelmRepository* 与 *HelmRelease* 资源的创建步骤。

先创建 *HelmRepository* 资源：

```
flux create source helm $USER-charts\
    --url=oci://ghcr.io/$USER \
    --interval=10m \
    --export > ./clusters/my-cluster/nginx-helmrepository.yaml
```

继续创建 *HelmRelease* 资源：

```
flux create helmrelease nginx \
    --source=HelmRepository/$USER-charts \
    --chart=nginx \
    --interval=10m \
    --release-name nginx \
    --target-namespace=default \
    --export > ./clusters/my-cluster/nginx-helmrelease.yaml
```

别忘了运行下面的命令，向 *HelmRelease* 资源的 `.spec.chart.spec` 加入 `verify` 段以启用验证：

```
yq e '.spec.chart.spec|=({"verify": { "provider": "cosign", "secretRef": { "name": "cosign-pub" } } } +.)' ./clusters/my-cluster/nginx-helmrelease.yaml
```

上面的命令会把下面这段加到 `HelmRelease` 资源的 `.spec.chart.spec` 里：

```
verify:
  provider: cosign
  secretRef:
    name: cosign-pub
```

朋友们，就这些，不需要更多操作了！

恭喜！你已经用 *cosign* 的 key-based 方式成功为自己的 Helm Chart 签名，并把它用在了 Flux 里。

> 💡 **译注**：为什么这里反复强调「按 digest 签名」而不是按 tag？因为 tag 是可变的，`nginx:0.1.0` 今天指向 digest A，明天可以被重新推成 digest B，而签名仍挂在原来的 digest 上——如果验签只查 tag，攻击者换掉内容后仍可能通过校验。按 digest 绑定签名，才能让「这份字节」与「这个签名」一一对应，Flux 侧也才敢于在下载前就做放行判断。

---

## 总结

- **验签位置很关键**：Flux 把 cosign 校验放在 source-controller 获取 artifact 之后、helm-controller 渲染之前，验签失败的表现是 `HelmChart` 拿不到 artifact，而不是「装完再回滚」。
- **两种模式按场景选**：公共社区 Chart 用 keyless（Fulcio 签发短期证书 + Rekor 透明日志），自建 Chart 用 `secretRef` 挂公钥 Secret 更简单；前者省去密钥分发，后者省去对 Sigstore 服务的依赖。
- **版本与仓库是硬前提**：Helm 必须 ≥ 3.8.0 才有稳定的 OCI 支持（此前为实验特性），仓库需在 OCI Conformant 列表中，DockerHub 在本文写作时才刚宣布支持。
- **容易被忽略的细节**：`verify` 段加在 `HelmRelease` 的 `.spec.chart.spec` 而不是 `spec` 顶层；keyless 场景下不要画蛇添足地加 `secretRef`，否则会去找并不存在的 Secret。
- 一句话：把 Chart 当镜像对待——签名、按 digest 校验、在调和前拦截，供应链安全才真正闭环。
