# 证明 OCI artifact 的真实性

> 原文标题：Prove the authenticity of OCI artifacts
> 原文链接：https://www.cncf.io/blog/2022/10/31/prove-the-authenticity-of-oci-artifacts/
> 发布日期：2022-10-31

---

## 核心要点

- Flux v0.35 起支持在拉取 OCI artifact 前用 Sigstore Cosign 校验签名：在 `OCIRepository` 里加 `spec.verify`，把公钥放进 Secret 即可。
- 校验结果落在 `.status.conditions`：`type: SourceVerified` 为 `True` 才会去 registry 拉内容，为 `False` 则直接不拉。这是关键的工程细节——校验失败不是告警，而是阻断。
- 完整链路三步：`flux push artifact` 把 manifest 目录推成 OCI artifact、`cosign sign` 签名、Flux 侧 `OCIRepository` + `Kustomization` 拉取并 apply。
- 若不填 `.verify.secretRef`，Flux 会用 Cosign 的 Keyless 模式校验；但该模式当时仍是实验性，且不支持自定义根 CA 或自建 Rekor。
- Helm v3.8.0 起 chart 可存进 OCI registry，因此同样能签名与校验；Flux 对「以 OCI artifact 形式存放的 Helm chart」的校验还在开发中（fluxcd/source-controller#914）。

## 导读

供应链攻击的常见形态不是攻破你的集群，而是让你从 registry 里拉下一个「看起来正确」的东西。这篇文章是 Flux 团队的一个实操演示：把 cert-manager 的安装清单打成 OCI artifact、用 cosign 签名、再让 Flux 在下载前验签。它真正想说明的是「声明式部署工具必须自带来源校验」这件事——否则 GitOps 的「唯一可信源」只是个假设。想直接上手的读者可以按命令顺序走一遍，注意 Flux 版本要在 v0.35 以上。

---

软件供应链攻击是当今软件面临的最关键风险之一，已经开始像乌云一样笼罩整个软件行业。对 Flux 项目家族而言，我们在针对这些威胁采取预防措施。除了实现安全特性与最佳实践，教育用户对我们同样重要。Flux 的全部安全文章见[这里](https://fluxcd.io/tags/security/)。今天我们聊一个新安全特性。

先简要回顾一下我们是怎么走到这一步的。一切始于下面这句话：

> Flux 应当能够分发并调和以 OCI artifact 形式打包的 Kubernetes 配置。
>
> *[RFC-0003: Flux OCI support for Kubernetes manifests](https://github.com/fluxcd/flux2/tree/main/rfcs/0003-kubernetes-oci)*

从那之后，Flux 社区辛勤工作，[Flux v0.32](https://github.com/fluxcd/flux2/releases/tag/v0.32.0) 带来了这个特性。于是你可以用 [Flux CLI](https://fluxcd.io/flux/cmd/flux_push_artifact/#flux-push-artifact) 把 Kubernetes manifest、Kustomize overlay、Terraform module 等各种源以 OCI（Open Container Initiative）artifact 形式存储与分发，并让 Flux 去调和存放在 OCI artifact 里的源——Flux 会替你做这件事。🕺🏻

但这只覆盖了整个实现的第一阶段。还有更多。☝️

这个 RFC 中最令人兴奋的特性之一是 [artifact 校验](https://github.com/fluxcd/flux2/tree/main/rfcs/0003-kubernetes-oci#verify-artifacts)。但为什么需要它、它是什么、是必需品还是炒作？这是个需要展开讨论的长话题。假设你把集群的期望状态以 OCI artifact 形式存放在容器 registry 里，你如何百分之百确定 Flux 调和出来的资源，与你自己推送到 OCI registry 里的资源是同一份？这就是 artifact 校验发挥作用的地方。但我们要怎么做？🤔

多亏 [Sigstore](https://www.sigstore.dev/) 社区，我们拥有了一套用于签名与校验真实性的优秀服务与工具。其中之一是 [cosign](https://docs.sigstore.dev/cosign/overview)，可用于容器签名、校验以及在 OCI registry 中存储。我们就用它来校验 Flux 中 OCI artifact 的真实性。从 [v0.35](https://github.com/fluxcd/flux2/releases/tag/v0.35.0) 起，Flux 支持校验用 Sigstore Cosign 签名的 OCI artifact。配置文档见[这里](https://fluxcd.io/flux/components/source/ocirepositories/#verification)。

下面直接进入细节，看看实际怎么用。

我们会把 [cert-manager](https://cert-manager.io/docs/) 的 manifest 以 OCI artifact 形式打包存进 OCI registry，用 *Flux CLI* 完成；然后用 *cosign* 对它签名，并配置 Flux 在下载与调和之前校验 artifact 签名。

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

然后在上面安装 Flux —— 如果你需要用其他选项，参见[安装页面](https://fluxcd.io/flux/installation/)。

```
export GITHUB_USER=developer-guy
export GITHUB_TOKEN=$GITHUB_TOKEN

flux bootstrap github \
  --owner=$GITHUB_USER \
  --repository=flux-cosign-demo \
  --branch=main \
  --path=./clusters/my-cluster \
  --personal
```

> ⚠️ 注意：别忘了把上述取值换成你自己的信息！

首先从 GitHub 下载 cert-manager 的安装 manifest：

```
curl -sSLO https://github.com/cert-manager/cert-manager/releases/download/v1.9.1/cert-manager.yaml
```

> <https://github.com/cert-manager/cert-manager/releases/tag/v1.9.1>

接着用 *Flux CLI* 把 manifest 推送到 GitHub container registry：

```
mkdir -p ./manifests
 cp cert-manager.yaml ./manifests
$ flux push artifact oci://ghcr.io/$GITHUB_USER/manifests/cert-manager:v1.9.1 \
  --path="./manifests" \
  --source="https://github.com/cert-manager/cert-manager.git" \
  --revision="v1.9.1/4486c01f726f17d2790a8a563ae6bc6e98465505"
► pushing artifact to ghcr.io/developer-guy/manifests/cert-manager:v1.9.1
✔ artifact successfully pushed to ghcr.io/developer-guy/manifests/cert-manager@sha256:d1fb0442865148a4e9b4c3431c71d8e44af56c3eb658ea495c5ec48d48c6638b
```

在用 Cosign 给 OCI artifact 签名之前，我们需要生成一对密钥，一个公钥一个私钥：

```
cosign generate-key-pair
```

> 上面的命令会在磁盘上输出两个文件：`cosign.pub` 与 `cosign.key`。`cosign.pub` 是公钥，`cosign.key` 是私钥。公钥用于校验容器镜像，私钥用于给容器镜像签名。

为了让 Flux 能够校验 OCI artifact 的签名，我们需要创建一个包含公钥的 Secret：

```
kubectl -n flux-system create secret generic cosign-pub \
  --from-file=cosign.pub=cosign.pub
```

现在签名：

```
$ cosign sign --key cosign.key ghcr.io/$GITHUB_USER/manifests/cert-manager:v1.9.1
Enter password for private key:
Pushing signature to: ghcr.io/developer-guy/manifests/cert-manager
```

既然我们坚持 GitOps 实践，就应该创建一个包含 *OCIRepository* 资源的文件，然后把改动提交并推送到 Flux 所监听的上游仓库：

```
git clone git@github.com:developer-guy/flux-cosign-demo.git
cd flux-cosign-demo
```

创建一个包含 GitHub token 的 secret：

```
$ flux create secret oci ghcr-auth \
  --url=ghcr.io \
  --username=${GITHUB_USER} \
  --password=${GITHUB_TOKEN}
► oci secret 'ghcr-auth' created in 'flux-system' namespace
```

配置 Flux 拉取 cert-manager artifact、校验其签名并应用其内容：

```
cat << EOF | tee ./clusters/my-cluster/cert-manager-sync.yaml
apiVersion: source.toolkit.fluxcd.io/v1beta2
kind: OCIRepository
metadata:
  name: cert-manager
  namespace: flux-system
spec:
  interval: 5m
  url: oci://ghcr.io/${GITHUB_USER}/manifests/cert-manager
  ref:
    semver: "*"
  secretRef:
    name: ghcr-auth
  verify:
    provider: cosign
    secretRef:
      name: cosign-pub
---
apiVersion: kustomize.toolkit.fluxcd.io/v1beta2
kind: Kustomization
metadata:
  name: cert-manager
  namespace: flux-system
spec:
  interval: 1h
  timeout: 5m
  sourceRef:
    kind: OCIRepository
    name: cert-manager
  path: "."
  prune: true
  wait: true
EOF
```

提交并推送这些改动：

```
git add .
git commit -m"Add cert-manager OCIRepository and Kustomization"
git push
```

过几秒钟 Flux 就会应用这些改动。现在检查它们的状态：

> 或者，你可以通过执行这个简单命令立即触发调和：*flux reconcile source git flux-system*

对于 *Kustomization* 资源：

```
$ flux get kustomizations
NAME            REVISION                                                                SUSPENDED       READY   MESSAGE                                        
cert-manager    v1.9.1/d1fb0442865148a4e9b4c3431c71d8e44af56c3eb658ea495c5ec48d48c6638b False           True    Applied revision: v1.9.1/d1fb0442865148a4e9b4c3431c71d8e44af56c3eb658ea495c5ec48d48c6638b
flux-system     main/14f1e66                                                            False           True    Applied revision: main/14f1e66
```

对于 *OCIRepository* 资源：

```
$ flux get sources oci
NAME            REVISION                                                                SUSPENDED       READY   MESSAGE                                        
cert-manager    v1.9.1/d1fb0442865148a4e9b4c3431c71d8e44af56c3eb658ea495c5ec48d48c6638b False           True    stored artifact for digest 'v1.9.1/d1fb0442865148a4e9b4c3431c71d8e44af56c3eb658ea495c5ec48d48c6638b'
```

如果你看到 *OCIRepository* 的状态为 `True`，说明 Flux 已成功校验容器镜像的签名。因为 Flux 会向 OCIRepository 的 `.status.conditions` 添加一个带有以下属性的 condition：

- type: SourceVerified
- status: "True"
- reason: Succeeded

如果校验失败，Flux 会把 `SourceVerified` 状态置为 `False`，并且不会从 registry 拉取 artifact 内容。如果你看到 *Kustomization* 的状态为 `True`，说明 Flux 已成功应用存放在容器镜像中的 manifest。

检查 *cert-manager* deployment 的状态：

```
$ kubectl get pods --namespace cert-manager
NAME                                       READY   STATUS    RESTARTS   AGE
cert-manager-cainjector-857ff8f7cb-l469h   1/1     Running   0          76s
cert-manager-d58554549-9fbgj               1/1     Running   0          76s
cert-manager-webhook-76fdf7c485-9v82g      1/1     Running   0          76s
```

下图把这条链路串起来：

{{< figure src="/images/posts/cncf/265-prove-the-authenticity-of-oci-artifacts/01-verify-chain.svg"
    caption="带签名校验的 OCI 交付链路：manifest 目录经 flux push 打成 OCI artifact，cosign 把签名作为独立 artifact 推到同一 registry，Flux 侧 OCIRepository 先验签再拉取，Kustomization 才把内容 apply 到集群。" >}}

## 更进一步

随着 Helm [v3.8.0](https://helm.sh/blog/storing-charts-in-oci/) 的发布，我们可以把 *Helm Chart* 存进 OCI registry，这也意味着我们可以用 *cosign* 给它们签名，并用 Flux 校验。Flux 社区已经在做这件事，希望在后续版本中增加「校验以 OCI artifact 形式存放在 OCI registry 中的 Helm chart」的支持。你可以在下面这个 issue 里跟进进展：[fluxcd/source-controller#914](https://github.com/fluxcd/source-controller/issues/914)。

Sigstore 社区清楚管理公私钥对的风险与繁琐，因此 cosign 提供了另一种签名与校验模式，名为 [Keyless](https://github.com/sigstore/cosign/blob/main/KEYLESS.md)，无需手工管理任何密钥。Flux 也支持它。如果你省略 `.verify.secretRef` 字段，Flux 会尝试用 Keyless 模式校验签名。值得一提的是，Keyless 校验是实验性特性，目前不支持使用自定义根 CA 或自建 Rekor 实例。

> 💡 **译注**：为什么 Flux 把「校验失败」实现成不下载、而不是只报个 Warning？因为 GitOps 的正确性前提是「registry 里的内容 = 你期望的内容」，这个前提一旦被打破，任何一次调和都可能把攻击者的 manifest 落到集群里。把校验放进 source 阶段（拉取之前）而不是 kustomize 阶段（应用之前），是为了让「不可信内容」连进入 Flux 缓存的机会都没有——这也解释了为什么 `SourceVerified` 挂在 OCIRepository 的 condition 上，而不是 Kustomization 上。另一个容易被忽略的点：`cosign sign` 签的是 digest，不是 tag，所以 `ref.semver: "*"` 这种跟随 tag 的写法并不削弱保护——tag 被改写后 digest 变了，验签就会失败。

---

## 总结

- **要把「来源校验」当成 GitOps 的前置条件，而不是附加功能**。`spec.verify` 放在 `OCIRepository` 上，决定的是「能不能拉」，比放在部署侧的校验更早拦住问题。
- **密钥管理是这套方案的主要成本**。公钥进 Secret、私钥留在 CI 或本地；一旦私钥泄露，攻击者可以签出任意「合法」artifact，校验形同虚设。所以 Keyless 模式的吸引力在于把密钥托管交给 OIDC 身份与透明日志。
- **实操注意三点**：Flux 版本 ≥ v0.35、registry 凭据用 `flux create secret oci` 单独配、验签失败时先看 `OCIRepository` 的 condition 再怀疑网络。
- **别把这套做法限定在 Flux**：cosign 对 OCI artifact 的签名与校验是通用的，任何能处理 OCI 的供应链工具（策略准入、镜像扫描、SLSA provenance）都能消费同一份签名。
- 一句话概括：GitOps 解决的是「集群状态是否等于仓库状态」，签名校验解决的是「仓库状态是否等于我推的状态」——后者不做，前者就是把信任外包给了 registry。
