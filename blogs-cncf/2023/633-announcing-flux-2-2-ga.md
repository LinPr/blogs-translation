# Flux 2.2 正式发布（GA）

> 原文标题：Announcing Flux 2.2 GA
> 原文链接：https://www.cncf.io/blog/2023/12/12/announcing-flux-2-2-ga/
> 发布日期：2023-12-12

---

## 核心要点

- **Flux v2.2.0 的主题是 helm-controller 重构**：`HelmRelease` 的协调模型被重写，控制器现在能判断 release 当前处于什么状态，再决定该执行哪个 Helm action。
- **协调过程从「事后观察」变成「过程记录」**：回滚时能精确回到控制器上一次发布的那个版本；状态不确定时一律重新执行 upgrade。
- **新增 `Reconciling` 与 `Stalled` 两种 Condition 并兼容 `kstatus`**，Helm release 的可观测性显著改善。
- **可自动从 `pending-*` 卡死状态恢复**：控制器被强杀后遗留的 `another operation (install/upgrade/rollback) is in progress` 错误，现在会解锁为 `failed` 并重新 upgrade。
- **漂移检测可按 `HelmRelease` 单独开启**，并可用 JSON Pointer 忽略特定字段（如 Deployment 的 `.spec.replicas`），修正方式是 patch 而非 upgrade。
- **性能基准（单应用 podinfo、间隔 60m）**：1000 个 HelmRelease 全量部署耗时 8m2s、峰值内存 620Mi。

## 导读

这是一篇发布公告，但里面藏着社区反复反馈的几个问题的答案：release 卡在 `pending-install` 之后怎么救、回滚为什么偶尔会回到一个「不是上次发布」的版本、漂移检测为什么在大规模集群里没法开。Flux 2.2 的做法是把 helm-controller 的协调模型整个重写，让控制器在 release 进行过程中就掌握状态，而不是等它结束再回头观察。读者能在文中拿到具体的升级动作、新的 CRD 版本，以及一份可以对照自己集群规模看性能的数字表。

---

我们很高兴宣布 [Flux v2.2.0](https://github.com/fluxcd/flux2/releases/tag/v2.2.0) 发布！在这篇文章里，我们会介绍这个版本中的一些新特性和改进，其主题是围绕 [helm-controller](https://fluxcd.io/flux/components/helm/) 所做的大量改动。

Priyanka “Pinky” Ravi 和 Max Werner 将在 12 月 18 日（周一）对这个新版本做演示。想参加演示并提出问题，[可以在这里注册](https://www.meetup.com/weave-user-group/events/297818586/)。

## 先说重要的：API 变更

这个版本伴随一系列（向后兼容的）API 变更与新增。完整列表请参阅 [release notes](https://github.com/fluxcd/flux2/releases/tag/v2.2.0)，升级 Flux 安装之前请务必先读一遍。

## 增强的 `HelmRelease` 协调模型

helm-controller 的协调模型被重写，目的是更准确地判断一个 Helm release 当前处于什么状态，进而决定应该执行哪个 Helm action 才能到达期望状态。

实际效果是：控制器现在能从上次中断的地方继续，并且在 [Helm test](https://fluxcd.io/flux/components/helm/helmreleases/#test-configuration) 被启用后立即执行它，而不必先做一次 Helm upgrade 才能触发。

{{< figure src="/images/posts/cncf/633-announcing-flux-2-2-ga/01-reconcile-loop.svg"
    caption="新的协调模型：控制器在执行过程中就记录 release 状态，因此回滚能精确回到自己上次发布的版本；状态判断不确定时，一律重新执行 upgrade。" >}}

此外，它现在会在 release *正在进行的过程中*记录状态，而不是*事后*再观察。这样在需要回滚补救时，我们回退到的版本永远与控制器此前发布的版本完全一致。在无法确定状态的情况下，它总会选择（重新尝试）执行一次 Helm upgrade。

这还带来一个确定性：只有那些确实对 Helm storage 产生了变更的 release 尝试，才会被计入重试次数的失败统计。由于失败后会立即重试而不再先做补救，连续性因此得到改善。

## Helm release 的可观测性改进

增强后的协调模型还让我们有余力改进向用户回报状态的方式。

改进包括：引入 `Reconciling` 与 `Stalled` 两种 Condition 类型以兼容 [`kstatus`](https://github.com/kubernetes-sigs/cli-utils/tree/master/pkg/kstatus)；在 Status 中提供 Helm release 直至上一次成功发布的更丰富概览；以及信息量更大的 Kubernetes Event 与 Condition 消息。

```
Events:
  Type    Reason            Age   From             Message
  ----    ------            ----  ----             -------
  Normal  HelmChartCreated  25s   helm-controller  Created HelmChart/demo/demo-podinfo with SourceRef 'HelmRepository/demo/podinfo'
  Normal  InstallSucceeded  20s   helm-controller  Helm install succeeded for release demo/podinfo.v1 with chart podinfo@6.5.3
  Normal  TestSucceeded     12s   helm-controller  Helm test succeeded for release demo/podinfo.v1 with chart podinfo@6.5.3: 3 test hooks completed successfully
```

关于这些改动的更多细节，请参阅 HelmRelease v2beta2 规范中的 [Status 一节](https://fluxcd.io/flux/components/helm/helmreleases/#helmrelease-status)。

## 从 `pending-*` 的 Helm release 状态恢复

一个被大量反馈的问题是：当 Helm release 处于 `another operation (install/upgrade/rollback) is in progress` 错误的卡死状态时，helm-controller 无法恢复——这种情况可能在控制器 Pod 被强制杀死后出现。从这个版本起，控制器会把 release 从 `pending-*` 解锁为 `failed`，然后用一次 Helm upgrade 重试，从而从这类错误中恢复。

## Helm release 的漂移检测与修正

大约在 4 月，我们以实验性特性的形式发布了 Helm release 的集群状态漂移检测与修正。当时它只能通过控制器的全局 feature flag 开启，由于 chart 之间差异极大、对某些 chart 的影响也难以预测，在大规模场景下并不实用。

对于带有 lifecycle hook 的 chart，或者像 Horizontal/Vertical Pod Autoscaler 这类控制器会把自己的更新写回 spec 的集群资源，这些更新总是会被 helm-controller 判定为漂移——除非把该资源整体忽略掉。

为了解决上述痛点，现在可以在 `HelmRelease` 上直接开启 Helm 漂移检测，同时允许通过 [JSON Pointer](https://datatracker.ietf.org/doc/html/rfc6901) 忽略特定字段：

```
spec:
  driftDetection:
    mode: enabled
    ignore:
      - paths: ["/spec/replicas"]
        target:
          kind: Deployment
```

使用这些配置后，检测到的任何漂移都会通过重建并 patch Kubernetes 对象来修正（而不是执行一次 Helm upgrade），而对 Deployment 的 `.spec.replicas` 字段的变更会被忽略。

更多信息请参阅 HelmRelease v2beta2 规范中的 [漂移检测一节](https://fluxcd.io/flux/components/helm/helmreleases/#drift-detection)。

## 强制与重试 Helm release

另一个被大量反馈的问题是：从「retries exhausted」错误中恢复所需的步骤非常不实用。要让 helm-controller 在重试次数耗尽后重新安装或升级一个 Helm release，你现在可以：

- 让它重置失败计数，从而按补救策略中配置的次数重新重试

```
flux reconcile helmrelease <release> --reset
```

- 让它强制执行一次性的 Helm install 或 upgrade

```
flux reconcile helmrelease <release> --force
```

关于这些新命令选项的深入解释，请参阅 HelmRelease v2beta2 规范中的 [「重置补救重试」](https://fluxcd.io/flux/components/helm/helmreleases/#resetting-remediation-retries)与[「强制发布」](https://fluxcd.io/flux/components/helm/helmreleases/#forcing-a-release)两节。

## 基准测试结果

为了衡量 helm-controller 重构带来的真实世界影响，我们搭建了衡量 Mean Time To Production（MTTP）的基准测试。MTTP 基准衡量 Flux 把应用变更部署到生产环境所需的时间。以下是在 GitHub 托管的 runner（Ubuntu，16 核）上跑出的结果：

| Objects | Type | Flux component | Duration | Max Memory |
| --- | --- | --- | --- | --- |
| 100 | OCIRepository | source-controller | 25s | 38Mi |
| 100 | Kustomization | kustomize-controller | 27s | 32Mi |
| 100 | HelmChart | source-controller | 25s | 40Mi |
| 100 | HelmRelease | helm-controller | 31s | 140Mi |
| 500 | OCIRepository | source-controller | 45s | 65Mi |
| 500 | Kustomization | kustomize-controller | 2m2s | 72Mi |
| 500 | HelmChart | source-controller | 45s | 68Mi |
| 500 | HelmRelease | helm-controller | 2m55s | 350Mi |
| 1000 | OCIRepository | source-controller | 1m30s | 67Mi |
| 1000 | Kustomization | kustomize-controller | 4m15s | 112Mi |
| 1000 | HelmChart | source-controller | 1m30s | 110Mi |
| 1000 | HelmRelease | helm-controller | 8m2s | 620Mi |

> 基准测试对所有用例使用同一个应用（[podinfo](https://github.com/stefanprodan/podinfo)），间隔设置为 `60m`。用不同配置部署 Flux 对象时结果可能不同。

关于基准测试的搭建方式以及如何在你自己机器上运行，请查看 [fluxcd/flux-benchmark](https://github.com/fluxcd/flux-benchmark) 仓库。

> 💡 **译注**：这张表要按「每千对象」来读，而不是按单对象耗时读。注意 `HelmRelease` 那一行：从 500 到 1000，耗时从 2m55s 跳到 8m2s、内存从 350Mi 涨到 620Mi，增长明显快于线性，因为 helm-controller 的单次协调要访问 Helm storage 并持有 release 锁。这也是为什么大规模集群里通常要把 HelmRelease 拆到多个 Flux 实例、或按租户分片，而不是简单堆一台控制器。

## Kustomization 的破坏性变更

所有 Flux 组件都已从 Kustomize v5.0.3 升级到 [v5.3.0](https://github.com/kubernetes-sigs/kustomize/releases/tag/kustomize%2Fv5.3.0)。

需要注意，这次升级带来一个 Kustomize 的破坏性变更：component 现在在 generator 之后应用。如果你在 Kustomization 里使用了 Kustomize component 或 `.spec.components`，且同时使用了 generator，请在升级前做必要调整，以免出现非预期行为。更多信息见相关的 [Kustomize issue](https://github.com/kubernetes-sigs/kustomize/issues/5141)。

## 其他值得注意的变更

- `flux install` 与 `flux bootstrap` 现在带有防护措施，避免用户执行破坏性操作。
- `flux bootstrap` 新增了 Gitea 支持。要以 Gitea 作为 Git provider 把 Flux 引导到集群上，运行 `flux bootstrap gitea --repository <repo> --owner <owner>`。
- 对于用 Cosign 签名的镜像，现在可以校验 OIDC issuer 与 identity subject。更多信息请参阅 [HelmChart](https://fluxcd.io/flux/components/source/helmcharts/#keyless-verification) 与 [OCIRepository](https://fluxcd.io/flux/components/source/ocirepositories/#keyless-verification) 的规范。
- Bucket API 对 `generic`、`aws`、`gcp` 三种 provider 新增了[基于前缀的文件过滤](https://fluxcd.io/flux/components/source/buckets/#prefix)支持。
- [ImageRepository](https://fluxcd.io/flux/components/image/imagerepositories/#insecure) 与 [HelmRepository](https://fluxcd.io/flux/components/source/helmrepositories/#insecure) API 新增了对不安全（非 TLS HTTP）容器镜像仓库的支持。
- Flux 的告警能力扩展到支持 [NATS](https://fluxcd.io/flux/components/notification/provider/#nats) 以及 [Bitbucket Server & Data Center](https://fluxcd.io/flux/components/notification/provider/#bitbucket-serverdata-center)。

## 安装或升级 Flux

安装 Flux 请参阅我们的[安装](https://fluxcd.io/flux/installation/)与[快速开始](https://fluxcd.io/flux/get-started/)指南。

要把 Flux 从 `v2.x` 升级到 `v2.2.0`，可以[重新运行 `flux bootstrap`](https://fluxcd.io/flux/installation/#bootstrap-upgrade)，或使用 [Flux GitHub Action](https://github.com/fluxcd/flux2/tree/main/action)。

要升级 API，请先确保新的 Custom Resource Definition 与控制器已经部署，然后修改 Git 中的 manifest：

1. 在包含 `HelmRelease` 定义的 YAML 文件中设置 `apiVersion: helm.toolkit.fluxcd.io/v2beta2`。
2. 在包含 `Alert` 与 `Provider` 定义的 YAML 文件中设置 `apiVersion: notification.toolkit.fluxcd.io/v1beta3`。
3. 提交、推送并协调这些 API 版本变更。

manifest 中的 API 版本可以逐步提升。但建议不要拖延这个过程，因为已废弃的版本会在 6 个月后移除。

## 结束语

如果你有任何问题，或者只是喜欢读到的内容并希望参与进来，这里有几种不错的联系方式：

- 参加我们[即将举行的开发者会议](https://fluxcd.io/community/#meetings)。
- 加入 [Flux 邮件列表](https://lists.cncf.io/g/cncf-flux-dev)，告诉我们你需要什么帮助。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道与我们交流。
- 参与[规划讨论](https://github.com/fluxcd/flux2/discussions)。
- 在 [Twitter 上关注 Flux](https://twitter.com/fluxcd)，或加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)。

---

## 总结

- **升级动作分两步**：先让新 CRD 与控制器上线，再改 Git 里的 `apiVersion`（`HelmRelease` → `v2beta2`，`Alert`/`Provider` → `v1beta3`），废弃版本 6 个月后移除。
- **`pending-*` 卡死不再是死局**：控制器会主动把 release 从 `pending-*` 解锁为 `failed` 并重新 upgrade，这是本次最实用的修复之一。
- **漂移检测终于可以按对象粒度开启**，配合 JSON Pointer 忽略 `.spec.replicas` 这类会被其他控制器改写的字段，避免误判成漂移后反复 patch。
- **先看清性能画像再扩容**：HelmRelease 的耗时与内存随对象数超线性增长，1000 个对象时需 8 分钟、620Mi 内存，规模化时要考虑分片。
- **Kustomize 5.3.0 的 component 顺序变更**是本次唯一需要注意的破坏性变更，用到 `.spec.components` + generator 的组合要先改再升。
- 一句话：Flux 2.2 把 Helm 交付从「尽力而为」推向「状态可判定」——这既是可靠性提升，也是排障体验的提升。
