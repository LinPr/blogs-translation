# Flux v2.3.0 发布：Helm 相关 API 全部正式 GA

> 原文标题：Announcing Flux 2.3 GA
> 原文链接：https://www.cncf.io/blog/2024/05/17/announcing-flux-2-3-ga/
> 发布日期：2024-05-17

---

## 核心要点

- 经过近四年开发，helm-controller 与 Helm 相关 API 正式 GA：`HelmRelease` 晋升 `helm.toolkit.fluxcd.io/v2`，`HelmChart` 与 `HelmRepository` 晋升 `source.toolkit.fluxcd.io/v1`。
- `HelmRelease` v2 新增 `.spec.chartRef` 字段，官方推荐用 `OCIRepository` 而非 `HelmRepository` 引用容器仓库中的 chart，支持 `tag`、`semver`、OCI `digest` 三种锁定方式。
- helm-controller 的内存占用大幅下降：Flux v2.2 在 Kubernetes v1.28 上注册 100 个 CRD 就会 OOM，v2.3 在 v1.29 上可无压力支撑 500+ 个 CRD。
- MTTP 基准（GitHub runner，16 核）：1000 个 `HelmRelease` 全量 reconcile 耗时 8 分 1 秒、峰值内存 490Mi；1000 个 `HelmChart` 为 1 分 30 秒、110Mi。
- `ImageUpdateAutomation` 升到 `v1beta2`，新增提交信息模板与 `.spec.policySelector`；source-controller 支持用 Notation 校验 OCI artifact 签名。
- Flux v2.3 支持 Kubernetes 1.28/1.29/1.30 与 OpenShift 4.15，是首个端到端在 OpenShift 上测试的版本；Flux v2.0 已 EOL。

## 导读

这是一篇版本发布公告，但信息密度不低：它同时交代了 API 冻结（Helm 三件套 GA）、性能回归数据（CRD 数量与内存的关系）、以及一次推荐做法变更（从 `HelmRepository` 转向 `OCIRepository`）。值得注意的是那条「v2.2 在 100 个 CRD 就 OOM」的记录——它是升级到 v2.3 最硬的理由，比任何新特性都更有说服力。文末的升级步骤和弃用清单需要逐条对照，因为 `valuesFile`、`patchesJson6902`、`patchesStrategicMerge` 三个字段在 v2 里是**被删除**而不是被弃用。读完之后你应该能判断：这次升级对小集群几乎无感，对 Helm 发布规模大的集群则是必须做的一次内存与稳定性修复。

---

我们非常高兴地宣布 [Flux v2.3.0](https://github.com/fluxcd/flux2/releases/tag/v2.3.0) 发布！本文将重点介绍这个版本中新增的一些特性与改进。

## Flux Helm 特性与 API 正式 GA

经过近四年的开发，这个版本对 Flux 项目而言是一个重要里程碑：helm-controller 以及 Helm 相关的 API 已经达到正式可用（GA）。

以下 Kubernetes CRD 已晋升为 GA：

- [HelmRelease](https://fluxcd.io/flux/components/helm/helmreleases/) – `helm.toolkit.fluxcd.io/v2`
- [HelmChart](https://fluxcd.io/flux/components/source/helmcharts/) – `source.toolkit.fluxcd.io/v1`
- [HelmRepository](https://fluxcd.io/flux/components/source/helmrepositories/) – `source.toolkit.fluxcd.io/v1`

这些 Helm 特性与 API 已经在社区的生产环境中经过充分实战检验，现在被视为稳定。未来对 Helm API 的变更将以向后兼容的方式推进，我们也将在可预见的未来持续支持与维护它们。

### 增强的 Helm OCI 支持

`HelmRelease` v2 API 新增了 [`.spec.chartRef`](https://fluxcd.io/flux/components/helm/helmreleases/#chart-reference) 字段，支持在 `HelmRelease` 中引用 `OCIRepository` 与 `HelmChart` 对象。当使用 `.spec.chartRef` 而不是 `.spec.chart` 时，控制器允许在多个 `HelmRelease` 资源之间复用同一个 Helm chart 版本。

从这个版本开始，引用存放在容器仓库中的 Helm chart 时，推荐方式是通过 [OCIRepository](https://fluxcd.io/flux/components/source/ocirepositories/)。

用 `OCIRepository` 对象替代 `HelmRepository` 可以提升控制器性能并简化调试过程。`OCIRepository` 在管理 Helm chart 时更灵活，因为它支持通过 `tag`、`semver` 或 OCI `digest` 锁定来指定 chart 版本。如果某个 chart 版本在容器仓库中被覆盖，控制器会检测到上游 OCI digest 的变化，并相应地 reconcile `HelmRelease` 资源。

> 💡 **译注**：为什么官方要把推荐做法从 `HelmRepository` 换成 `OCIRepository`？因为 `HelmRepository` 的工作方式是「先拉取整个仓库的 `index.yaml`，再在版本列表里挑一个」——仓库里的 chart 越多，index 越大，控制器就要解析和缓存越多的元数据，选版本这一步的延迟和内存开销都随仓库规模线性增长。`OCIRepository` 则直接按引用拉取**单个** chart artifact，锁定的还可以是不可变的 digest；因此它的开销与仓库里有多少 chart 基本无关。这也是本节后面那条「100 个 CRD 就 OOM」的内存故事的一部分：helm-controller 要为注册的 CRD 维护缓存，减少无关元数据的解析能直接省下这部分开销。

下面是一个引用 `OCIRepository` 的 `HelmRelease` 示例：

```yaml
apiVersion: helm.toolkit.fluxcd.io/v2
kind: HelmRelease
metadata:
  name: metrics-server
spec:
  interval: 10m
  chartRef:
    kind: OCIRepository
    name: metrics-server
  driftDetection:
    mode: enabled
  values:
    apiService:
      create: true
---
apiVersion: source.toolkit.fluxcd.io/v1beta2
kind: OCIRepository
metadata:
  name: metrics-server
spec:
  interval: 12h
  layerSelector:
    mediaType: "application/vnd.cncf.helm.chart.content.v1.tar+gzip"
    operation: copy
  url: oci://docker.io/bitnamicharts/metrics-server
  ref:
    semver: ">=7.0.0"
```

{{< figure src="/images/posts/cncf/820-announcing-flux-2-3-ga/01-chartref.svg" caption="HelmRelease v2 通过 chartRef 指向 OCIRepository，由它从 OCI 仓库拉取单个 chart artifact，helm-controller 再渲染并交付到集群；版本可以由 tag、semver 或 digest 锁定。" >}}

### 改进 Helm release 的可观测性

由于需求强烈，helm-controller 现在除了 `version` 信息之外，还会发出带 Helm chart `appVersion` 注解的 Kubernetes 事件。在为 Helm release 配置[告警](https://fluxcd.io/flux/components/notification/alerts/)时，`appVersion` 现在作为告警元数据中的一个字段可用，并会显示在通知消息里。`appVersion` 字段同样被包含在 `HelmRelease` 的状态（status）以及 `gotk_resource_info` Prometheus 指标中。

当使用 `OCIRepository` 作为 `HelmRelease` 的 chart 来源时，控制器还会把 Helm chart artifact 的 OCI digest 写进 Kubernetes 事件和 `HelmRelease` 状态。

### 基准测试结果

为了衡量 helm-controller GA 带来的实际影响，我们搭建了测量 MTTP（Mean Time To Production，平均到达生产时间）的基准测试。MTTP 基准衡量的是 Flux 把应用变更部署到生产环境所花的时间。下面是该基准在 GitHub 托管 runner（Ubuntu，16 核）上运行的结果：

| 对象数 | 类型 | Flux 组件 | 耗时 | 峰值内存 |
| --- | --- | --- | --- | --- |
| 100 | HelmChart | source-controller | 25s | 40Mi |
| 100 | HelmRelease | helm-controller | 28s | 190Mi |
| 500 | HelmChart | source-controller | 45s | 68Mi |
| 500 | HelmRelease | helm-controller | 2m45s | 250Mi |
| 1000 | HelmChart | source-controller | 1m30s | 110Mi |
| 1000 | HelmRelease | helm-controller | 8m1s | 490Mi |

与 Flux v2.2 相比，这个版本里 helm-controller 的内存消耗改善很多，尤其在集群注册了数百个 CRD 时。在 Flux v2.2 中，跑在 Kubernetes v1.28 上的 helm-controller 只要注册 100 个 CRD 就会内存耗尽；而在 Flux v2.3 中，跑在 Kubernetes v1.29 上可以无压力处理 500+ 个 CRD。鉴于这些结果，建议把 Kubernetes 控制面升级到 v1.29，同时把 Flux 升级到 v2.3。

## 镜像更新自动化改进

`ImageUpdateAutomation` API 已晋升为 `v1beta2`，image-automation-controller 也做了重构，以改进 reconcile 流程。

v1beta2 API 带来一个全新的[模板模型](https://fluxcd.io/flux/components/image/imageupdateautomations/#message-template)，可用于自定义控制器更新 Git 仓库中的镜像引用时使用的提交信息。提交模板支持访问被修改文件的旧值与新值——这些文件里含有策略标记（policy markers）。此外，提交信息也会被写入控制器发出的 Kubernetes 事件，让自动化过程更可见。

`ImageUpdateAutomation` API 现在支持在新字段 [`.spec.policySelector`](https://fluxcd.io/flux/components/image/imageupdateautomations/#policyselector) 中用标签选择器挑选 `ImagePolicy`。

### 迁移到 v1beta2 模板模型

要迁移到 v1beta2 API，请把 `ImageUpdateAutomation` 资源中的 `apiVersion` 字段更新为 `image.toolkit.fluxcd.io/v1beta2`，并修改 `messageTemplate` 以使用 `Changed` 模板数据。

模板示例：

```yaml
apiVersion: image.toolkit.fluxcd.io/v1beta2
kind: ImageUpdateAutomation
metadata:
  name: <automation-name>
spec:
  git:
    commit:
      messageTemplate: |-
        Automated image update
                
        Changes:
        {{ range .Changed.Changes -}}
        - {{ .OldValue }} -> {{ .NewValue }}
        {{ end -}}
        
        Files:
        {{ range $filename, $_ := .Changed.FileChanges -}}
        - {{ $filename }}
        {{ end -}}
```

生成的提交信息示例：

```
Automated image update

Changes:
- docker.io/nginx:1.25.4 -> docker.io/nginx:1.25.5
- docker.io/org/app:1.0.0 -> docker.io/org/app:1.0.1

Files:
- apps/my-app/deployment.yaml
```

更多示例与细节见 [ImageUpdateAutomation 文档](https://fluxcd.io/flux/components/image/imageupdateautomations/#message-template)。

## 用 Notation 校验签名

Flux 的 source-controller 现在支持校验用 [Notation](https://github.com/notaryproject/notation)（CNCF Notary 项目）签名的 OCI artifact 的真实性。

要启用 Notation 签名校验，请参考以下文档：

- [HelmChart verify](https://fluxcd.io/flux/components/source/helmcharts/#notation)
- [OCIRepository verify](https://fluxcd.io/flux/components/source/ocirepositories/#notation)

此外，Flux CLI 现在支持用 `flux create secret notation` 命令生成带 Notation 信任策略（trust policy）的 Kubernetes Secret。

非常感谢 Microsoft 对本特性开发的贡献！

## Terraform provider 改进

[Flux Terraform provider](https://github.com/fluxcd/terraform-provider-flux) 经历了一次大规模重构，现在支持离线（air-gapped）bootstrap、Flux 组件的漂移检测与纠正，以及在集群内升级和恢复 Flux 控制器。从这个版本开始，该 provider 与 OpenTofu 完全兼容。

[provider 文档](https://github.com/fluxcd/terraform-provider-flux?tab=readme-ov-file#guides)也已经更新，补充了示例与详细的使用说明。

#### 新维护者

我们非常高兴地宣布，[Steven Wade](https://github.com/swade1987) 已作为 Terraform provider 的维护者加入 Flux 项目。Steven 长期以来一直是 Flux 项目的贡献者，很高兴他能加入！

## 控制器改进

- Flux 的 `Kustomization` API 新增两个可选字段 `.spec.namePrefix` 与 `.spec.nameSuffix`，用于为所有被管理资源的名称添加前缀和后缀。
- kustomize-controller 现在支持 `--feature-gates=StrictPostBuildSubstitutions=true` 标志。开启后，如果文件中声明了没有默认值的变量、而输入变量里缺少该变量，post-build substitution 会直接失败。
- notification-controller 的 `Receiver` API 已扩展，支持 [CDEvents](https://fluxcd.io/flux/components/notification/receivers/#cdevents)。
- `OCIRepository` API 已扩展，支持 [semver 过滤](https://fluxcd.io/flux/components/source/ocirepositories/#semverfilter-example)。
- `HelmChart` API v1 新增可选字段 [`.spec.ignoreMissingValuesFiles`](https://fluxcd.io/flux/components/source//helmcharts/#ignore-missing-values-files)。

## CLI 改进

- bootstrap 能力已扩展，支持 [Oracle VBS](https://fluxcd.io/flux/installation/bootstrap/oracle-vbs-git-repositories/) 仓库。
- 针对 [Azure DevOps](https://fluxcd.io/flux/installation/bootstrap/azure-devops/#bootstrap-using-ssh-keys) 仓库的 bootstrap 流程已更新，支持 SSH RSA SHA-2 密钥。
- `flux bootstrap` 命令新增 `--ssh-hostkey-algos` 标志，用于指定 SSH 连接使用的主机密钥算法。
- `flux bootstrap` 与 `flux install` 命令现在支持 `--registry-creds` 标志，用于为存放在私有仓库中的容器镜像生成 image pull secret。
- 新增命令 `flux envsubst`，可用于复现 Flux `Kustomization` 的 post-build substitution 行为。
- `flux create source oci` 命令现在支持 `--verify-subject` 与 `--verify-issuer`，用于 cosign keyless 校验。
- 新增用于管理 HelmChart 对象的命令：`flux create|delete|export source chart`。

## 破坏性变更与弃用

以下弃用字段已从 `HelmRelease` v2 API 中**移除**：

- `.spec.chart.spec.valuesFile` 由 `.spec.chart.spec.valuesFiles` 替代
- `.spec.postRenderers.kustomize.patchesJson6902` 由 `.spec.postRenderers.kustomize.patches` 替代
- `.spec.postRenderers.kustomize.patchesStrategicMerge` 由 `.spec.postRenderers.kustomize.patches` 替代
- `.status.lastAppliedRevision` 由 `.status.history.chartVersion` 替代

以下 API 已被弃用，将在未来的版本中移除：

- `HelmRelease` v2beta2 与 v2beta1
- `HelmChart` v1beta2 与 v1beta1
- `HelmRepository` v1beta2 与 v1beta1
- `ImageUpdateAutomation` v1beta1

## 支持的版本

Flux v2.0 已到达生命周期终点（EOL），不再受支持。

Flux v2.3 支持以下 Kubernetes 版本：

| 发行版 | 版本 |
| --- | --- |
| Kubernetes | 1.28、1.29、1.30 |
| OpenShift | 4.15 |

Flux v2.3 是首个做过端到端测试的 OpenShift 版本。非常感谢 [Replicated](https://www.replicated.com/) 为 Flux 项目赞助按需的 OpenShift 集群。关于如何在 OpenShift 上 bootstrap Flux，见 [OpenShift 安装指南](https://fluxcd.io/flux/installation/configuration/openshift/)。

#### 企业支持

请注意，CNCF Flux 项目只支持 Kubernetes 最新的三个 minor 版本。

对更老版本 Kubernetes 与 OpenShift 的向后兼容，由 [ControlPlane](https://control-plane.io/enterprise-for-flux-cd/) 这类为 Flux 提供企业支持的厂商提供。

## 安装或升级 Flux

要安装 Flux，请查看[安装](https://fluxcd.io/flux/installation/)与[快速上手](https://fluxcd.io/flux/get-started/)指南。

要把 Flux 从 `v2.x` 升级到 `v2.3.0`，可以[重新执行 `flux bootstrap`](https://fluxcd.io/flux/installation/#bootstrap-upgrade)，或者使用 [Flux GitHub Action](https://github.com/fluxcd/flux2/tree/main/action)。

要升级存放在 Git 中 manifest 里的 API：

1. 升级前，确认 `HelmRelease` v2beta2 的 YAML manifest 没有使用已弃用字段。搜索 `valuesFile` 并替换为 `valuesFiles`，把 `patchesJson6902` 和 `patchesStrategicMerge` 替换为 `patches`。
2. 提交并推送改动到 Git 仓库，然后等待 Flux reconcile 这些改动。
3. 使用 Flux v2.3 版本升级集群上的控制器与 CRD。
4. 把 `HelmRelease` 资源的 `apiVersion` 字段更新为 `helm.toolkit.fluxcd.io/v2`。
5. 把 `HelmRepository` 资源的 `apiVersion` 字段更新为 `source.toolkit.fluxcd.io/v1`。
6. 把 `ImageUpdateAutomation` 资源的 `apiVersion` 字段更新为 `image.toolkit.fluxcd.io/v1beta2`。
7. 提交并推送改动到 Git 仓库。

在 manifest 里提升 API 版本可以逐步进行。但建议不要拖延这个过程，因为被弃用的版本将在 6 个月后移除。

## Flux 的下一步

Flux 项目的下一个里程碑是 v2.4，计划在 2024 年 Q3 发布，重点放在镜像自动化 API 与 S3 兼容存储 API 上。关于即将推出的特性与改进的更多细节，见 [Flux 项目路线图](https://fluxcd.io/roadmap/)。

2022 年引入 OCI Artifact 之后，用户反复提出一个诉求：改善「完全脱离 Git 运行 Flux」时的使用体验。为此我们提出了一个 `flux bootstrap oci` 命令的提案，以及一个新的 Terraform/OpenTofu provider——它把容器仓库作为 Kubernetes 集群期望状态的统一数据存储。RFC 见 [fluxcd/flux2#4749](https://github.com/fluxcd/flux2/pull/4749)，欢迎社区反馈。

## 收尾

如果你有任何问题，或者只是喜欢读到的东西并想参与进来，这里有几种不错的方式可以联系到我们：

- 参加我们[即将举行的开发者会议](https://fluxcd.io/community/#meetings)。
- 加入 [Flux 邮件列表](https://lists.cncf.io/g/cncf-flux-dev)，告诉我们你需要什么帮助。
- 在 [CNCF Slack](https://slack.cncf.io/) 的 #flux 频道与我们交流。
- 参与[规划讨论](https://github.com/fluxcd/flux2/discussions)。
- 在 [Twitter 上关注 Flux](https://twitter.com/fluxcd)，或加入 [Flux LinkedIn 群组](https://www.linkedin.com/groups/8985374/)。

---

## 总结

- **GA 的实际含义是「API 不再动」**：`HelmRelease` v2 与 `HelmChart`/`HelmRepository` v1 之后只会做向后兼容变更，这意味着现在把 manifest 迁到新版本，是未来几年内一次性成本最低的时刻。
- **升级的主要动机是内存，不是新特性**：v2.2 在 100 个 CRD 上就 OOM 是硬故障，v2.3 在 500+ CRD 上正常工作。CRD 数量多的集群（装了大量 operator）应该把这次升级当成修复而不是功能迭代。
- **`chartRef` + `OCIRepository` 是长期方向**：它把 chart 引用从「仓库级」收敛到「artifact 级」，版本锁定可以细到 digest，且开销与仓库规模解耦。新写的 `HelmRelease` 不必再走 `HelmRepository` 这条路。
- **迁移的顺序有讲究**：先改 manifest 里的字段（`valuesFile` → `valuesFiles`，两个 patches 字段 → `patches`），让 Flux 用旧 API 版本先 reconcile 一遍，再升级控制器和 CRD，最后改 `apiVersion`。反过来做会卡在 webhook 校验上。
- **注意「弃用」和「移除」是两件事**：v2 里那四个字段是直接删除的，而 v2beta1/v2beta2 这类旧 API 版本还有 6 个月窗口。前者不做迁移就会 reconcile 失败。
- 一句话概括：Flux 2.3 用一次 API 冻结把 Helm 支持从「能用」推到「可依赖」，并用内存数据证明了大规模场景下的可行性。
