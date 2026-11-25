# Karmada v1.11 发布：工作负载获得跨集群滚动升级能力

> 原文标题：Karmada v1.11 version released! New cross-cluster rolling upgrade capability for workload!
> 原文链接：https://www.cncf.io/blog/2024/10/01/karmada-v1-11-version-released-new-cross-cluster-rolling-upgrade-capability-for-workload/
> 发布日期：2024-10-01
> 原文作者：Karmada 维护者

---

## 核心要点

- v1.11 最核心的新能力是联邦工作负载的跨集群滚动升级，用 `PropagationPolicy.suspension.dispatchingOnClusters` 逐个集群放行新版本。
- 升级不再是"三集群同时变更"，而是可按集群分批、中途可暂停：v1 → v2 的推进节奏完全由用户控制。
- `karmadactl` 补齐了一批 kubectl 等价命令，新增 `--operation-scope` 参数，可在控制面与成员集群两种视角间切换。
- 联邦层 `observedGeneration` 语义标准化：只有当所有成员集群的 `status.observedGeneration` >= `metadata.generation` 时，联邦对象的 `observedGeneration` 才跟进，CD 系统因此可以一步判断发布是否完成。
- 该语义已适配 Deployment、DaemonSet、StatefulSet、Kruise 的 CloneSet、Flux 的 HelmRelease / Kustomization / GitRepository 等一批资源；Karmada Operator 同时支持自定义 CRD 下载策略，为离线部署提供更灵活的路径。
- 本版本包含来自 36 位贡献者的 223 个提交。

## 导读

多集群发布最容易出错的地方，从来不是"能不能推下去"，而是"推下去之后能不能停下来"。v1.11 之前的 Karmada 把工作负载按 PropagationPolicy 一次性分发到所有匹配集群，一旦新版本有问题，爆炸半径就是全部成员集群。这个版本给出的答案很直接：在分发环节加一个可按集群粒度的暂停开关，让发布系统自己决定什么时候放行下一个集群。同一版本里另外三项改动——karmadactl 的命令补全、generation 语义对齐、Operator 的 CRD 下载策略——分别解决了运维体验、CD 集成的正确性，以及离线场景的落地问题。

---

Karmada 是一个开放的多云、多集群容器编排引擎，旨在帮助用户在多云环境中部署和运行业务应用。凭借对原生 Kubernetes API 的兼容性，Karmada 可以平滑迁移单集群工作负载，同时保持与周边 Kubernetes 生态工具的协同。

本版本包含以下新特性：

- 支持联邦工作负载的跨集群滚动升级，让用户的版本发布过程更灵活、更可控。
- karmadactl 增加了多项运维能力，提供独特的多集群运维体验。
- 为联邦工作负载提供标准化的 generation 语义，使 CD 能够一步执行。
- Karmada Operator 支持自定义 CRD 下载策略，让离线部署更灵活。

## 新特性概览

### 联邦工作负载的跨集群滚动升级

在最新发布的 v1.11 版本中，Karmada 新增了联邦工作负载的跨集群滚动升级特性。该特性特别适用于部署在多个集群中的工作负载，允许用户在工作负载发布新版本时采用更灵活、更可控的滚动升级策略。用户可以精细控制升级过程，确保每个集群在升级期间平滑过渡，把对生产环境的影响降到最低。该特性不仅提升了用户体验，也为复杂的多集群管理提供了更强的灵活性与可靠性。

下面用一个例子演示如何对联邦工作负载执行滚动升级。

假设用户已经通过 PropagationPolicy 把 Deployment 分发到了三个成员集群：`ClusterA`、`ClusterB`、`ClusterC`：

```yaml
apiVersion: policy.karmada.io/v1alpha1
kind: PropagationPolicy
metadata:
  name: nginx-propagation
spec:
  resourceSelectors:
    - apiVersion: apps/v1
      kind: Deployment
      name: nginx
  placement:
    clusterAffinity:
      clusterNames:
        - ClusterA
        - ClusterB
        - ClusterC
```

此时该 Deployment 的版本是 v1。要把这个 Deployment 资源的版本升级到 v2，用户可以按顺序执行下面的步骤。

首先，用户配置 PropagationPolicy，暂时停止向 `ClusterA` 和 `ClusterB` 分发资源，使 Deployment 的变更只发生在 `ClusterC`：

```yaml
apiVersion: policy.karmada.io/v1alpha1
kind: PropagationPolicy
metadata:
  name: nginx-propagation
spec:
  #...
  suspension:
    dispatchingOnClusters:
      clusterNames:
        - ClusterA
        - ClusterB
```

然后，更新 PropagationPolicy 资源，允许系统把新版本的资源同步到 `ClusterB` 集群：

```yaml
  suspension:
    dispatchingOnClusters:
      clusterNames:
        - ClusterA
```

最后，从 PropagationPolicy 资源中移除 `suspension` 字段，允许系统把新版本的资源同步到 `ClusterA` 集群。

从上面的例子可以看出，借助联邦工作负载的跨集群滚动升级能力，新版本的工作负载可以逐个集群地铺开，实现精确控制。

下图把这三个动作按顺序串起来：

{{< figure src="/images/posts/cncf/951-karmada-v1-11-version-released-new-cross-cluster-rolling-upgrade-capability-for-workload/01-rolling-upgrade.svg"
    caption="跨集群滚动升级的三个动作：先只放行 ClusterC，再放行 ClusterB，最后移除 suspension 让 ClusterA 跟上——每一步都可以停下来观察。" >}}

> 💡 **译注**：为什么这个能力要用「暂停分发」而不是「分批更新」来实现？因为 Karmada 的模型里，成员集群里的工作负载是控制面持续同步的结果，不是一个一次性下发的任务。只要 PropagationPolicy 还允许向某个集群分发，控制面就会在每一轮调谐中把最新版本推过去；反过来，把该集群列入 `dispatchingOnClusters` 的 suspend 列表，就等于切断了这条同步路径，该集群会停在当前版本上继续运行。这种实现的好处是幂等、无需额外的发布状态机；代价是它控制的是「分发」而不是「集群内滚动」，集群内部仍由 Deployment 自己的 rollingUpdate 策略负责。

此外，该特性还可以应用于其他场景：

- 作为开发者，当 Karmada 控制面与成员集群争抢资源的控制权时，会出现资源被频繁更新的情况。暂停向成员集群同步资源的过程，有助于快速定位问题。

### Karmadactl 能力增强与运维体验改进

在本版本中，Karmada 社区聚焦于增强 Karmadactl 的能力，以提供更好的多集群运维体验，从而降低用户对 kubectl 的依赖。

**更丰富的命令集**

Karmadactl 现在支持更丰富的命令集，包括 `create`、`patch`、`delete`、`label`、`annotate`、`edit`、`attach`、`top node`、`api-resources` 和 `explain`。这些命令让用户既可以在 Karmada 控制面上、也可以在成员集群上对资源执行更多操作。

**功能增强**

Karmadactl 引入 `--operation-scope` 参数来控制命令操作的范围。借助这个新参数，`get`、`describe`、`exec`、`explain` 等命令可以在不同集群视角之间灵活切换，从而操作 Karmada 控制面或成员集群上的资源。

**更详细的命令输出信息**

`karmadactl get cluster` 命令的输出现在包含更多细节，例如集群对象的 `Zones`、`Region`、`Provider`、`API-Endpoint` 和 `Proxy-URL`。

通过这些能力增强，使用 karmadactl 的运维体验得到改善。关于 karmadactl 的新特性与更详细信息，可以用 `karmadactl --help` 查看。

### 联邦工作负载 generation 语义的标准化

在本版本中，Karmada 在联邦层标准化了工作负载的 generation 语义。这一更新为发布系统提供了可靠的参照，提升了跨集群部署的准确性。通过标准化 generation 语义，Karmada 简化了发布流程，确保工作负载状态可被一致地追踪，从而更容易在多集群间管理与监控应用。

标准化的具体做法是：只有当分发到所有成员集群的资源状态满足 `status.observedGeneration` >= `metadata.generation` 时，联邦工作负载 status 中的 `observedGeneration` 值才会被设置为它自己的 `.metadata.generation` 值。这确保了各成员集群中对应的控制器已经完成对该工作负载的处理。这一举措让联邦层的 generation 语义与 Kubernetes 集群的语义保持一致，使用户能更方便地把单集群应用迁移到多集群部署。

本版本已适配以下资源：

- GroupVersion: apps/v1 Kind: Deployment、DaemonSet、StatefulSet
- GroupVersion: apps.kruise.io/v1alpha1 Kind: CloneSet、DaemonSet
- GroupVersion: apps.kruise.io/v1beta1 Kind: StatefulSet
- GroupVersion: helm.toolkit.fluxcd.io/v2beta1 Kind: HelmRelease
- GroupVersion: kustomize.toolkit.fluxcd.io/v1 Kind: Kustomization
- GroupVersion: source.toolkit.fluxcd.io/v1 Kind: GitRepository
- GroupVersion: source.toolkit.fluxcd.io/v1beta2 Kind: Bucket、HelmChart、HelmRepository、OCIRepository

如果你需要适配更多资源（包括 CRD），可以向 Karmada 社区反馈，或用 Resource Interpreter 进行扩展。

> 💡 **译注**：为什么 generation 语义值得单独做一个版本特性？因为 CD 工具（Argo CD、Flux）判断"发布是否完成"靠的就是 `observedGeneration` 这个字段：控制器观察到 spec 变更后会把它追平到 `metadata.generation`。在多集群场景里，控制面把 spec 改完之后很快就能观察到自己的变更，若此时就把 `observedGeneration` 追平，CD 会误判发布成功——而成员集群可能还没开始处理。要求"所有成员集群都追平"才更新联邦层的值，等于把"发布完成"的定义从"控制面接受"改成"所有集群落地"。

### Karmada Operator 支持自定义 CRD 下载策略

CRD（Custom Resource Definition）资源是 Karmada Operator 配置新的 Karmada 实例时所依赖的关键前置资源。这些 CRD 包含 Karmada 系统的关键 API 定义，例如 PropagationPolicy、ResourceBinding 和 Work。

在 v1.11 版本中，Karmada Operator 支持自定义 CRD 下载策略。借助该特性，用户可以指定 CRD 资源的下载路径，并定义额外的下载策略，从而获得更灵活的离线部署方式。

关于该特性的详细说明，请参见[提案：Karmada Operator 的自定义 CRD 下载策略支持](https://github.com/karmada-io/karmada/tree/master/docs/proposals/operator-custom-crd-download-strategy)。

## 致谢贡献者

Karmada v1.11 版本包含来自 36 位贡献者的 223 个代码提交。我们向所有贡献者致以诚挚的感谢：

|  |  |  |  |
| --- | --- | --- | --- |
| @08AHAD | @a7i | @aditya7302 | @Affan-7 |
| @Akash-Singh04 | @anujagrawal699 | @B1F030 | @chaosi-zju |
| @dzcvxe | @grosser | @guozheng-shen | @hulizhe |
| @iawia002 | @mohamedawnallah | @mszacillo | @NishantBansal2003 |
| @jabellard | @khanhtc1202 | @liangyuanpeng | @qinguoyi |
| @RainbowMango | @rxy0210 | @seanlaii | @spiritNO1 |
| @tiansuo114 | @varshith257 | @veophi | @wangxf1987 |
| @whitewindmills | @xiaoloongfang | @XiShanYongYe-Chang | @xovoxy |
| @yash | @yike21 | @zhy76 | @zhzhuang-zju |

更多信息：

Karmada 网站：<https://karmada.io/>

GitHub：<https://github.com/karmada-io/karmada>

Slack：<https://slack.cncf.io/>（#karmada）

Karmada v1.11：<https://github.com/karmada-io/karmada/releases/tag/v1.11.0>

Karmada Operator 的自定义 CRD 下载策略支持：<https://github.com/karmada-io/karmada/tree/master/docs/proposals/operator-custom-crd-download-strategy>

---

## 总结

- **滚动升级的粒度是集群，不是 Pod**：`suspension.dispatchingOnClusters` 控制的是"控制面是否继续向这个集群同步"，集群内部如何滚动仍交给 Deployment 自身的策略。
- **它本质上是一个可中断的发布闸门**：因为分发是持续调谐而非一次性任务，挂起某个集群就等于让它停在当前版本，无需额外的发布状态机。
- **CD 集成的正确性靠 generation 语义兜底**：只看控制面的 `observedGeneration` 会把"已接受"误读成"已落地"，v1.11 把判定条件收紧到所有成员集群都已追平。
- **karmadactl 的目标是减少 kubectl 依赖**：`--operation-scope` 让同一条命令能在控制面与成员集群两种视角间切换，这才是多集群运维的实际痛点。
- **离线部署的门槛在 CRD**：Operator 要能创建实例，先得拿到 PropagationPolicy、ResourceBinding、Work 这些 CRD，下载策略可定制意味着可以在隔离环境里准备这些资源。
- 一句话概括：v1.11 让多集群发布从"一次全推"变成"逐个放行"，并把"发布完成"的定义对齐到了成员集群的真实状态。
