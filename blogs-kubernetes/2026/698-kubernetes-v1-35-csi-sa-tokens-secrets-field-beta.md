# Kubernetes v1.35：向 CSI 驱动传递 Service Account Token 的更优方式

> 原文标题：Kubernetes v1.35: A Better Way to Pass Service Account Tokens to CSI Drivers
> 原文链接：https://kubernetes.io/blog/2026/01/07/kubernetes-v1-35-csi-sa-tokens-secrets-field-beta/
> 发布日期：2026-01-07
> 原文作者：Anish Ramasekar（Microsoft）

---

## 核心要点

- Kubernetes 1.35 让 CSI 驱动可以 opt-in，把 Service Account Token 从 `volume_context` 改放到 `NodePublishVolumeRequest.secrets` 字段（Beta，门控 `CSIServiceAccountTokenSecrets` 默认开启）。
- 切换开关是 CSIDriver 规格里的新字段 `serviceAccountTokenInSecrets`，默认 `false`；为 `false` 时行为与过去完全一致。
- 根因是 `volume_context` 不是给敏感数据设计的位置：`protosanitizer` 不把它视为敏感，gRPC 日志会把 token 一起打出来，CVE-2023-2878 与 CVE-2024-3744 都属于此类。
- 键名不变，仍是 `csi.storage.k8s.io/serviceAccount.tokens`，变的只是承载它的字段。
- 驱动侧要做的第一件事是加 **fallback 逻辑**：先查 `secrets`，再退回 `volume_context`——这段代码向后兼容，任何版本都能先发。
- 上线顺序不能错：先升 kube-apiserver，再升全部 kubelet，再全量滚动 DaemonSet，**最后**才改 CSIDriver；顺序反了会让旧节点上的卷挂载失败。

## 导读

一个 token 放在哪个字段里，看起来是纯粹的接口细节，但它直接决定了这个 token 会不会出现在日志里。CSI 规范早就为敏感数据留了 `secrets` 字段，只是历史原因让 token 落在了 `volume_context` 中——而 `protosanitizer` 恰恰不认为 `volume_context` 敏感。1.35 给出的不是一次破坏性的搬家，而是一个可以从容挪动的 opt-in 开关，配套的是一套有严格先后顺序的迁移路径。本文讲清这个开关的语义、驱动作者要写的兼容代码，以及那两条让迁移失败的具体顺序错误。

---

如果你维护的 CSI 驱动用到了 Service Account Token，那么 Kubernetes v1.35 带来了一项值得了解的改进。自从 [TokenRequests 特性](https://kubernetes-csi.github.io/docs/token-requests.html)引入以来，CSI 驱动所请求的 Service Account Token 一直是经由 `volume_context` 字段传给它们的。这种做法虽然能用，但它并不是存放敏感信息的理想位置，而且我们已经见过多起 token 被意外记录到 CSI 驱动日志里的事故。

Kubernetes v1.35 引入了一个 Beta 阶段的方案来解决这个问题：*CSI Driver Opt-in for Service Account Tokens via Secrets Field*。它允许 CSI 驱动通过 `NodePublishVolumeRequest` 中的 `secrets` 字段接收 Service Account Token——在 CSI 规范里，那才是存放敏感数据的恰当位置。

## 理解现有做法

当 CSI 驱动使用 [TokenRequests 特性](https://kubernetes-csi.github.io/docs/token-requests.html)时，它们可以通过在 CSIDriver 规约里配置 `TokenRequests` 字段，为工作负载身份（workload identity）请求 Service Account Token。这些 token 会作为卷属性（volume attributes）映射的一部分传给驱动，使用的键是 `csi.storage.k8s.io/serviceAccount.tokens`。

`volume_context` 字段确实能用，但它并不是为敏感数据设计的。正因如此，这里存在几个问题：

首先，CSI 驱动使用的 [`protosanitizer`](https://github.com/kubernetes-csi/csi-lib-utils/tree/master/protosanitizer) 工具并不把卷上下文当作敏感数据，因此当 gRPC 请求被记录日志时，Service Account Token 可能会一并落到日志里。Secrets Store CSI Driver 的 [CVE-2023-2878](https://github.com/kubernetes-sigs/secrets-store-csi-driver/security/advisories/GHSA-g82w-58jf-gcxx) 和 Azure File CSI Driver 的 [CVE-2024-3744](https://github.com/kubernetes/kubernetes/issues/124759) 都属于这种情况。

其次，每个想避免这个问题的 CSI 驱动都得自己实现脱敏逻辑，这导致驱动之间的行为不一致。

CSI 规范里的 `NodePublishVolumeRequest` 本来就有 `secrets` 字段，正是为这类敏感信息设计的。难点在于：我们不能在破坏那些期望从卷上下文拿到 token 的既有 CSI 驱动的前提下，直接改变 token 的放置位置。

下图对比了 token 的两条投递路径：

{{< figure src="/images/posts/kubernetes/698-kubernetes-v1-35-csi-sa-tokens-secrets-field-beta/01-two-paths.svg" caption="同一个 Service Account Token，放进 volume_context 会被 gRPC 日志带出来，放进 secrets 字段则由 protosanitizer 自动脱敏；开关默认关闭，驱动 opt-in 后才切换。" >}}

## opt-in 机制如何工作

Kubernetes v1.35 引入了一套 opt-in 机制，让 CSI 驱动自行选择以哪种方式接收 Service Account Token。这样一来，既有驱动继续按当前方式工作，而驱动可以在准备好之后迁移到更合适的 secrets 字段。

CSI 驱动可以在其 CSIDriver 规约中设置一个新字段：

```
#
# CAUTION: this is an example configuration.
#          Do not use this for your own cluster!
#
apiVersion: storage.k8s.io/v1
kind: CSIDriver
metadata:
  name: example-csi-driver
spec:
  # ... existing fields ...
  tokenRequests:
  - audience: "example.com"
    expirationSeconds: 3600
  # New field for opting into secrets delivery
  serviceAccountTokenInSecrets: true  # defaults to false
```

具体行为取决于 `serviceAccountTokenInSecrets` 字段：

当它被设为 `false`（默认值）时，token 会被放进 `VolumeContext`，键为 `csi.storage.k8s.io/serviceAccount.tokens`，与今天完全一样。
当它被设为 `true` 时，token **只**会被放进 `Secrets` 字段，键名相同。

> 💡 **译注**：为什么可以「默认关闭」还能称作一个改进？因为安全隐患的触发条件是「有驱动被配置成 opt-in」，而不是「集群升级了」。Kubernetes 把默认值设为 `false`，等于把切换的决定权留在驱动作者手里：升级集群不会改变任何一个现有卷的行为，这既是兼容性保证，也是官方敢直接从 Beta 起步（跳过 Alpha）的原因——Beta 的语义是「API 稳定、默认开启」，而这里默认开启的只是「支持 opt-in 的能力」，不是「opt-in 本身」。对使用者来说，这意味着风险窗口只在你主动改 CSIDriver 的那一刻打开。

## 关于这次 Beta 发布

`CSIServiceAccountTokenSecrets` 特性门控在 kubelet 与 kube-apiserver 上默认开启。由于 `serviceAccountTokenInSecrets` 字段默认是 `false`，开启特性门控不会改变任何既有行为。所有驱动都继续通过卷上下文接收 token，除非它们显式 opt-in。这也是我们觉得可以从 Beta 而不是 Alpha 起步的原因。

## 面向 CSI 驱动作者的指南

如果你维护的 CSI 驱动用到了 Service Account Token，下面是采用该特性的方式。

### 增加 fallback 逻辑

首先，更新你的驱动代码，在两个位置都查一遍 token。这能让你的驱动同时兼容旧做法与新做法：

```
const serviceAccountTokenKey = "csi.storage.k8s.io/serviceAccount.tokens"

func getServiceAccountTokens(req *csi.NodePublishVolumeRequest) (string, error) {
    // Check secrets field first (new behavior when driver opts in)
    if tokens, ok := req.Secrets[serviceAccountTokenKey]; ok {
        return tokens, nil
    }
    
    // Fall back to volume context (existing behavior)
    if tokens, ok := req.VolumeContext[serviceAccountTokenKey]; ok {
        return tokens, nil
    }
    
    return "", fmt.Errorf("service account tokens not found")
}
```

这段 fallback 逻辑向后兼容，可以安全地发到任何驱动版本里，甚至在集群升级到 v1.35 之前就可以发。

### 上线顺序

CSI 驱动作者在采用该特性时必须遵循特定的顺序，以避免破坏既有卷。

**驱动侧准备**（随时可做）

你可以立刻开始准备驱动：加上同时检查 secrets 字段与卷上下文的 fallback 逻辑。这个代码改动向后兼容，可以安全地发到任何驱动版本里，甚至在集群升级到 v1.35 之前就可以发。我们鼓励你尽早加上这段 fallback 逻辑、发布版本，并在可行的情况下 backport 到维护分支。

**集群升级与特性启用**

在驱动已经部署了 fallback 逻辑之后，下面是在集群中启用该特性的安全上线顺序：

1. 完成 kube-apiserver 到 1.35 或更高版本的升级
2. 完成所有节点上 kubelet 到 1.35 或更高版本的升级
3. 确认已部署带 fallback 逻辑的 CSI 驱动版本（如果准备阶段已经做过则可跳过）
4. 完成 CSI 驱动 DaemonSet 在所有节点上的全量滚动
5. 更新 CSIDriver 清单，设置 `serviceAccountTokenInSecrets: true`

下图把这个顺序串成时间线：

{{< figure src="/images/posts/kubernetes/698-kubernetes-v1-35-csi-sa-tokens-secrets-field-beta/02-rollout-order.svg" caption="切换开关的安全顺序：驱动先具备 fallback 能力，控制面与节点依次升级，DaemonSet 全量滚动完成后，才把 CSIDriver 上的开关翻到 true。" >}}

### 重要约束

最需要记住的是时序。如果你的 CSI 驱动 DaemonSet 与 CSIDriver 对象在同一个清单或 Helm chart 里，你需要**两次独立**的更新。先部署带 fallback 逻辑的新驱动版本，等 DaemonSet 滚动完成，然后再更新 CSIDriver 规约，设置 `serviceAccountTokenInSecrets: true`。

另外，不要在所有驱动 Pod 滚动完成之前更新 CSIDriver。如果这么做，仍运行旧版驱动的节点上卷挂载会失败，因为那些 Pod 只检查卷上下文。

## 这件事为什么重要

采用该特性带来几个好处：

- 它消除了 Service Account Token 作为卷上下文的一部分、在 gRPC 请求中被意外记录到日志的风险
- 它使用了 CSI 规范为敏感数据指定的字段，这才是正确的位置
- `protosanitizer` 工具会自动正确处理 secrets 字段，因此你不需要驱动侧的专属变通方案
- 它是 opt-in 的，因此你可以按自己的节奏迁移，而不会破坏既有部署

## 行动号召

我们（Kubernetes SIG Storage）鼓励 CSI 驱动作者采用该特性，并就迁移体验提供反馈。如果你对 API 设计有想法，或者在采用过程中遇到问题，请通过 Kubernetes Slack 上的 [#csi](https://kubernetes.slack.com/archives/C8EJ01Z46) 频道联系我们（邀请链接见 <https://slack.k8s.io/>）。

你可以关注 [KEP-5538](https://kep.k8s.io/5538)，跟踪该特性在后续 Kubernetes 版本中的进展。

---

## 总结

- **这是一次「换信封」而非「换钥匙」**：token 本身、过期时间、audience 都没变，键名也没变，只是承载字段从 `volume_context` 变成 `secrets`。理解这一点，迁移时就不会去动 `tokenRequests` 的配置。
- **兼容靠 fallback 而非双写**：服务端只往一处写（由开关决定），读取端两处都查。这种单向写入 + 双向读取的组合，是滚动升级期间唯一不会丢 token 的形态。
- **两次发布是硬约束**：DaemonSet 与 CSIDriver 同 chart 时，必须拆成两步。这是本文最具体、也最容易在 Helm 里踩到的坑——`helm upgrade` 一次就把两者都改了，旧节点上的挂载会立刻失败。
- **默认值的设计值得借鉴**：特性门控默认开启、字段默认 `false`，把「能力可用」和「行为改变」彻底分离，于是升级集群本身没有风险，风险只集中在运维者主动改 CSIDriver 的那一刻。
- **它消除的是一整类 CVE，而非单个 CVE**：`protosanitizer` 对 `secrets` 字段的脱敏是内建的，驱动不用各写一套，这从根上解决了「驱动之间脱敏行为不一致」的问题。
