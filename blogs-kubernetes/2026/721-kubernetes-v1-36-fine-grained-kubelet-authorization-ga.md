# Kubernetes v1.36：细粒度 Kubelet API 授权晋级 GA

> 原文标题：Kubernetes v1.36: Fine-Grained Kubelet API Authorization Graduates to GA
> 原文链接：https://kubernetes.io/blog/2026/04/24/kubernetes-v1-36-fine-grained-kubelet-authorization-ga/
> 发布日期：2026-04-24
> 原文作者：Vinayak Goyal（Google）

---

## 核心要点

- `KubeletFineGrainedAuthz` 在 v1.32 以 Alpha 引入、v1.33 转 Beta 默认启用，v1.36 晋级 GA 且**特性门控锁定为启用**，无法关闭。
- 核心变化：`/stats`、`/metrics`、`/logs`、`/spec`、`/checkpoint`、`/pods`、`/healthz`、`/configz` 各自有了专属子资源，不再统一映射到 `nodes/proxy`。
- 授权走双重检查：先按细粒度子资源做 `SubjectAccessReview`，失败再回退 `nodes/proxy`，所以旧 RBAC 零改动即可升级。
- 只读的 `nodes/proxy GET` 本身就能通过 WebSocket 在任意 Pod 里执行命令——因为 `GET` 被映射到 RBAC 的 `get` 动词，后续 `CREATE` 动作没有二次校验。
- 监控类负载改用 `nodes/metrics` + `nodes/stats` 后，彻底消除这条 RCE 攻击面；内置 `system:kubelet-api-admin` 会自动补齐全部新子资源，`kube-apiserver` 到 kubelet 的通信不受影响。
- 官方给出的验证方式：从 Pod 内 `curl` 节点 `/metrics`，看 `kubernetes_feature_enabled{name="KubeletFineGrainedAuthz",stage="GA"}` 是否为 1。

## 导读

过去想让 Prometheus 抓一次 kubelet 的 `/metrics`，你得把 `nodes/proxy` 授出去——而同一个权限也允许它在节点上任意容器的 `/exec` 里跑命令。2026 年初的安全研究进一步表明，连只读的 `nodes/proxy GET` 都够用：WebSocket 握手的 `GET` 被映射成 RBAC 的 `get`，握手之后的写入动作没人再查。v1.36 把这件事按住的方式不是撤权限，而是把粗粒度的子资源拆成一组细粒度的——监控只拿监控那一份。本文讲清攻击路径的原理、新子资源与路径的映射表、双重检查的兼容策略，以及怎么在集群里验证它真的生效了。

---

代表 Kubernetes SIG Auth 与 SIG Node，我们很高兴地宣布：细粒度 `kubelet` API 授权在 Kubernetes v1.36 中晋级为正式可用（GA）！

`KubeletFineGrainedAuthz` 特性门控在 Kubernetes v1.32 中作为需主动开启的 Alpha 特性引入，随后在 v1.33 晋级 Beta（默认启用）。现在，该特性正式可用，且特性门控被锁定为启用。它让针对 `kubelet` HTTPS API 的访问控制更精确、更符合最小权限原则，使常见的监控与可观测性用例不再需要授予过宽的 `nodes/proxy` 权限。

## 动机：`nodes/proxy` 的问题

`kubelet` 暴露了一个 HTTPS 端点，其上的若干 API 提供敏感度各不相同的数据，包括 Pod 列表、节点指标、容器日志，以及最关键的——在运行中的容器内执行命令的能力。

在该特性之前，`kubelet` 的授权采用粗粒度模型。当启用 webhook 授权时，几乎所有的 `kubelet` API 路径都被映射到同一个 `nodes/proxy` 子资源。这意味着任何需要从 `kubelet` 读取指标或健康状态的工作负载，都必须拥有 `nodes/proxy` 权限——而同一个权限也授予了在节点上任意运行中的容器里执行任意命令的能力。

### 这有什么问题？

把 `nodes/proxy` 授予监控 agent、日志采集器或健康检查工具，违背了最小权限原则。这些工作负载中任何一个被攻破，攻击者就能在该节点每一个容器里执行命令。`nodes/proxy` 权限实际上相当于节点级的超级用户能力，广泛授予它会极大地放大安全事件的影响半径。

这个问题在社区中已被理解多年（见 [kubernetes/kubernetes#83465](https://github.com/kubernetes/kubernetes/issues/83465)），也是本增强 [KEP-2862](https://kep.k8s.io/2862) 的核心动机。

### `nodes/proxy GET` 的 WebSocket RCE 风险

情况比第一眼看上去更严重。安全研究人员在 [2026 年初演示了](https://grahamhelton.com/blog/nodes-proxy-rce)：仅凭 `nodes/proxy GET`——即例行授予监控工具的最小只读权限——就能被滥用来在可达节点上的任意 Pod 中执行命令。

根因在于 WebSocket 连接的工作方式与 `kubelet` 把 HTTP 方法映射到 RBAC 动词的方式之间存在错配。[WebSocket 协议（RFC 6455）](https://datatracker.ietf.org/doc/html/rfc6455#section-1.2)要求初始连接握手使用一个 HTTP `GET` 请求。`kubelet` 把这个 `GET` 映射为 RBAC 的 `get` 动词并授权该请求，却没有做二次检查以确认请求所引发的写操作也具备 `CREATE` 权限。使用类似 `websocat` 的 WebSocket 客户端，攻击者可以在 10250 端口上直接访问 `kubelet` 的 `/exec` 端点并执行任意命令：

```
websocat --insecure \
  --header "Authorization: Bearer $TOKEN" \
  --protocol v4.channel.k8s.io \
  "wss://$NODE_IP:10250/exec/default/nginx/nginx?output=1&error=1&command=id"

uid=0(root) gid=0(root) groups=0(root)
```

> 💡 **译注**：为什么这种「方法映射错配」特别难在事后补救？因为授权发生在连接建立的那一刻，而连接的**语义**是在之后才协商出来的：`GET wss://…/exec` 在 HTTP 层看是一次读取，升级成 WebSocket 之后才开始发送 `command=id` 这类执行请求。RBAC 的动词是绑在 HTTP 方法上的（`get`、`create`、`update`），一旦握手用 `GET` 通过，后续帧就没有可对应的动词了。这也是为什么修复方向只能是「让 `/exec` 走一个专属子资源」，让 `/exec` 不再落在只读权限的覆盖范围内——光靠收紧 `nodes/proxy GET` 的判定，会连带打断大量合法的只读场景。

## 细粒度 `kubelet` 授权的工作方式

启用 `KubeletFineGrainedAuthz` 后，`kubelet` 会先执行一次更具体的额外授权检查，然后再回退到 `nodes/proxy` 子资源。若干常用的 `kubelet` API 路径被映射到了各自专属的子资源：

| `kubelet` API | Resource | Subresource |
| --- | --- | --- |
| `/stats/*` | nodes | stats |
| `/metrics/*` | nodes | metrics |
| `/logs/*` | nodes | log |
| `/pods` | nodes | pods, proxy |
| `/runningPods/` | nodes | pods, proxy |
| `/healthz` | nodes | healthz, proxy |
| `/configz` | nodes | configz, proxy |
| `/spec/*` | nodes | spec |
| `/checkpoint/*` | nodes | checkpoint |
| all others | nodes | proxy |

对那些现在有了细粒度子资源的端点（`/pods`、`/runningPods/`、`/healthz`、`/configz`），`kubelet` 会先针对该子资源发送一次 `SubjectAccessReview`。如果该检查成功，请求即获授权；如果失败，`kubelet` 会用粗粒度的 `nodes/proxy` 子资源重试，以保持向后兼容。

下图是这条判定链路：

{{< figure src="/images/posts/kubernetes/721-kubernetes-v1-36-fine-grained-kubelet-authorization-ga/01-authz-flow.svg" caption="kubelet 先按路径对应的细粒度子资源做 SubjectAccessReview，失败才回退到 nodes/proxy；上表「all others」一行是这条回退路径的兜底。" >}}

这种双重检查的做法保证了平滑的迁移路径：已有 `nodes/proxy` 权限的工作负载继续可用，而新的部署可以从第一天就采用最小权限。

## 实践中的含义

设想一个 Prometheus node exporter，或一个需要从 `kubelet` 抓取 `/metrics` 的监控 `DaemonSet`。此前，你需要一个这样的 RBAC `ClusterRole`：

```
# 旧做法：过宽
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: monitoring-agent
rules:
- apiGroups: [""]
  resources: ["nodes/proxy"]
  verbs: ["get"]
```

这授予监控 agent 的权限远超其所需。使用细粒度授权，你现在可以精确地划定权限范围：

```
# 新做法：最小权限
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: monitoring-agent
rules:
- apiGroups: [""]
  resources: ["nodes/metrics", "nodes/stats"]
  verbs: ["get"]
```

监控 agent 现在可以从 `kubelet` 读取指标与 stats，而永远无法在容器里执行命令。

## 更新后的 `system:kubelet-api-admin` `ClusterRole`

当启用 RBAC 授权时，内置的 `system:kubelet-api-admin` `ClusterRole` 会被自动更新，纳入所有新的细粒度子资源的权限。这确保已经在使用该角色的集群管理员（包括 API server 的 `kubelet` 客户端）无需任何手工配置变更即可继续拥有完整访问权。

该角色现在包含以下权限：

- `nodes/proxy`
- `nodes/stats`
- `nodes/metrics`
- `nodes/log`
- `nodes/spec`
- `nodes/checkpoint`
- `nodes/configz`
- `nodes/healthz`
- `nodes/pods`

## 升级注意事项

由于 `kubelet` 会执行双重授权检查（先细粒度，再回退到 `nodes/proxy`），对大多数集群而言升级到 v1.36 应当是无缝的：

- **已有工作负载**：拥有 `nodes/proxy` 权限的工作负载无需改动即可继续工作，回退到 `nodes/proxy` 保证了向后兼容。
- **API server**：始终通过 `system:kubelet-api-admin` 拥有 `nodes/proxy` 权限，因此无论特性门控处于何种状态，`kube-apiserver` 到 `kubelet` 的通信都不受影响。
- **混合版本集群**：会被优雅处理。如果 `kubelet` 支持细粒度授权而 API server 不支持（或反之），`nodes/proxy` 权限作为回退依然有效。

## 验证特性已启用

你可以通过检查 `kubelet` 的指标端点，确认某个节点上该特性是否生效。由于 10250 端口上的指标端点需要授权，你需要先为发起请求的 Pod 或 `ServiceAccount` 创建相应的 RBAC 绑定。

**第 1 步：创建 `ServiceAccount` 与 `ClusterRole`**

```
apiVersion: v1
kind: ServiceAccount
metadata:
  name: kubelet-metrics-checker
  namespace: default
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: kubelet-metrics-reader
rules:
- apiGroups: [""]
  resources: ["nodes/metrics"]
  verbs: ["get"]
```

**第 2 步：把 `ClusterRole` 绑定到 `ServiceAccount`**

```
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: kubelet-metrics-checker
subjects:
- kind: ServiceAccount
  name: kubelet-metrics-checker
  namespace: default
roleRef:
  kind: ClusterRole
  name: kubelet-metrics-reader
  apiGroup: rbac.authorization.k8s.io
```

应用这两份 manifest：

```
kubectl apply -f serviceaccount.yaml
kubectl apply -f clusterrole.yaml
kubectl apply -f clusterrolebinding.yaml
```

**第 3 步：用该 `ServiceAccount` 运行一个 Pod 并检查特性标记**

```
kubectl run kubelet-check \
  --image=curlimages/curl \
  --serviceaccount=kubelet-metrics-checker \
  --restart=Never \
  --rm -it \
  -- sh
```

然后在 Pod 内取得节点 IP 并查询指标端点：

```
# 取 token
TOKEN=$(cat /var/run/secrets/kubernetes.io/serviceaccount/token)

# 查询 kubelet 指标并过滤该特性门控
curl -sk \
  --header "Authorization: Bearer $TOKEN" \
  https://$NODE_IP:10250/metrics \
  | grep kubernetes_feature_enabled \
  | grep KubeletFineGrainedAuthz
```

如果该特性已启用，你应当看到类似输出：

```
kubernetes_feature_enabled{name="KubeletFineGrainedAuthz",stage="GA"} 1
```

> **注意：** 把 `$NODE_IP` 替换为你想检查的节点 IP。你可以用 `kubectl get nodes -o wide` 获取节点 IP。

## 从 Alpha 到 GA 的历程

| Release | Stage | Details |
| --- | --- | --- |
| v1.32 | Alpha | 引入特性门控 `KubeletFineGrainedAuthz`，默认关闭 |
| v1.33 | Beta | 默认启用；`/pods`、`/runningPods/`、`/healthz`、`/configz` 走细粒度检查 |
| v1.36 | GA | 特性门控锁定为启用；细粒度 `kubelet` 授权始终生效 |

## 接下来是什么？

细粒度 `kubelet` 授权如今已 GA，Kubernetes 社区可以开始推荐、并最终强制监控与可观测性工作负载使用特定子资源，而不是 `nodes/proxy`。[研究表明 `nodes/proxy GET` 可被滥用于不留下日志的远程代码执行](https://grahamhelton.com/blog/nodes-proxy-rce)（经由 WebSocket 协议），这突显了这次迁移的紧迫性。这一风险存在于数十个被广泛部署的 Helm chart 的默认 RBAC 配置中。随着时间推移，我们预期会看到：

- **生态采纳：** Prometheus、Datadog agent 等监控工具与其他 `DaemonSet` 可以更新各自的默认 RBAC 配置，改用 `nodes/metrics`、`nodes/stats` 与 `nodes/pods` 而不是 `nodes/proxy`。这直接为这些工作负载消除了 WebSocket RCE 攻击面。
- **策略强制：** 当存在细粒度替代方案时，准入控制器与策略引擎可以标记或拒绝授予 `nodes/proxy` 的 RBAC 绑定，帮助组织在规模化场景下推行最小权限。
- **弃用路径：** 随着采纳增长，`nodes/proxy` 最终可能因监控用例而被弃用，进一步减小 Kubernetes 集群的攻击面。

## 参与进来

这项增强由 SIG Auth 与 SIG Node 推动。如果你有兴趣为 Kubernetes 的安全与授权特性做贡献，欢迎加入我们：

- [SIG Auth](https://github.com/kubernetes/community/tree/master/sig-auth)
- [SIG Node](https://github.com/kubernetes/community/tree/master/sig-node)
- Slack：`#sig-auth` 与 `#sig-node`
- [KEP-2862: Fine-Grained Kubelet API Authorization](https://github.com/kubernetes/enhancements/issues/2862)

我们期待听到你对该特性的反馈与实践经验！

---

## 总结

- **拆子资源是本次唯一的实招**：把原本全部归到 `nodes/proxy` 的路径，按用途分配 `stats`、`metrics`、`log`、`spec`、`checkpoint`、`pods`、`healthz`、`configz`。监控只需 `get nodes/metrics`，执行能力彻底不在授权范围内。
- **双重检查保证了零破坏升级**：细粒度检查失败即回退 `nodes/proxy`，所以已有 RBAC 不用改；代价是短期内「旧配置仍然宽松」，收益要靠主动收窄权限才能兑现。
- **`nodes/proxy GET` 不是只读**：WebSocket 握手用 `GET` 通过 RBAC 的 `get` 检查，后续执行动作没有对应动词可查，这就是 `websocat` 那条命令能成立的原因。判断某个权限是否安全，不能只看它的动词。
- **内置角色自动补齐**：`system:kubelet-api-admin` 在 v1.36 自动包含全部新子资源，`kube-apiserver` 到 kubelet 的通道不受影响，混合版本集群也有回退兜底。
- **落地动作**：先审计 Helm chart 与自有 `DaemonSet` 里对 `nodes/proxy` 的授予，把只读场景换成 `nodes/metrics`/`nodes/stats`；再用文中 `kubernetes_feature_enabled{...stage="GA"} 1` 的查询确认节点侧已生效。
- 一句话概括：v1.36 之后，「能读节点指标」不再等价于「能在节点上执行命令」。
