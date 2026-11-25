# Kubernetes v1.36：Service ExternalIPs 的废弃与移除

> 原文标题：Kubernetes v1.36: Deprecation and removal of Service ExternalIPs
> 原文链接：https://kubernetes.io/blog/2026/05/14/kubernetes-v1-36-deprecation-and-removal-of-service-externalips/
> 发布日期：2026-05-14
> 原文作者：Adrian Moisey（independent）、Dan Winship（Red Hat）

---

## 核心要点

- Service 的 `.spec.externalIPs` 在 **Kubernetes 1.36 中正式废弃**。该字段假设集群内所有用户完全可信，一旦不成立就构成 [CVE-2020-8554](https://www.cvedetails.com/cve/CVE-2020-8554/) 那类安全风险。
- 时间线是三步走：1.36 废弃并开始返回 warning → **最早 v1.40** kube-proxy 移除实现但保留显式 opt-in → **最早 v1.43** 彻底禁用，届时 conformance 将要求符合规范的实现**不得**支持该字段。
- 废弃的只是 **Service 的 `.spec.externalIPs`**。Node 的 `.status.addresses` 里的 `ExternalIP` 类型、以及 `kubectl` 中 LoadBalancer 显示的 `EXTERNAL-IP` 列，都与本次废弃无关。
- 三条替代路径：手工指定 IP 的 `type: LoadBalancer`（IP 落在 `.status`，普通用户改不了）、MetalLB 这类非云 LB controller（管理员控制地址池）、Gateway API（`.spec.addresses`，天然面向管理员）。
- 保守做法：即使你没用这个字段，也可以启用 `DenyServiceExternalIPs` 准入控制器，把该字段彻底堵死。

## 导读

一个 ClusterIP Service 只要在 `.spec.externalIPs` 里写上一个别人正在用的 IP，这个 IP 上的流量就会被 kube-proxy 静默劫持到自己的 Pod 上——不需要任何特权，只需要一份普通的 Service 写权限。这个缺陷从 1.21 起就建议所有人关闭，但 SIG Network 当时认为默认禁用是过大的破坏性变更，于是留了一个准入控制器让用户自己关。v1.36 终于把它正式废弃，并给出了明确的移除时间表。这篇文章讲清了哪些「external IP」概念受影响、三条替代方案的具体写法，以及分阶段移除的节奏。

---

Service 的 `.spec.externalIPs` 字段是为非云集群提供类云负载均衡器能力的一次早期尝试。不幸的是，这个 API 假设集群中每个用户都是完全可信的；而在任何该假设不成立的情况下，它会带来各种安全漏洞利用方式，如 [CVE-2020-8554](https://www.cvedetails.com/cve/CVE-2020-8554/) 所述。

自 Kubernetes 1.21 起，Kubernetes 项目就建议所有用户禁用 `.spec.externalIPs`。为了让这件事更容易，Kubernetes 还加入了一个准入控制器（`DenyServiceExternalIPs`）供启用后完成禁用。当时，SIG Network 认为默认封锁该功能是一个过大的破坏性变更，不予考虑。

然而安全问题依然存在，作为项目，我们越来越不满意该特性「默认不安全」的状态。此外，对于想要类负载均衡器能力的非云集群，现在已有若干更好的替代方案。

因此，Service 的 `.spec.externalIPs` 字段在 Kubernetes 1.36 中正式废弃。我们预计未来的某个次要版本会从 `kube-proxy` 中移除该行为的实现，并更新 Kubernetes [conformance](https://www.cncf.io/training/certification/software-conformance/) 标准，要求符合规范的实现**不得**提供该支持。

## 关于术语的说明，以及哪些东西没有被废弃

*external IP* 这个说法在 Kubernetes 中有些过载：

- Service API 有一个字段 `.spec.externalIPs`，可用于添加 Service 会响应的额外 IP 地址。
- Node API 的 `.status.addresses` 字段可以列出多种不同类型的地址，其中一种叫做 `ExternalIP`。
- `kubectl` 工具在默认输出格式下显示类型为 LoadBalancer 的 Service 信息时，会在 `EXTERNAL-IP` 列标题下显示负载均衡器 IP 地址。

本次废弃针对的是上述第一项。如果你没有在任何 Service 中设置 `externalIPs` 字段，那么它与你无关。

话虽如此，作为预防措施，你可能仍然希望启用 [DenyServiceExternalIPs](/docs/reference/access-authn-authz/admission-controllers/#denyserviceexternalips) 准入控制器，以阻止未来对该 `externalIPs` 字段的任何使用。

{{< figure src="/images/posts/kubernetes/734-kubernetes-v1-36-deprecation-and-removal-of-service-externalips/01-compare.svg" caption="问题根源在「IP 由谁写」：externalIPs 把 IP 放进用户可写的 .spec，kube-proxy 无条件信任；替代方案都把地址分配权交给管理员或控制器，并留有 RBAC 与归属校验的余地。" >}}

## `externalIPs` 的替代方案

如果你正在使用 `.spec.externalIPs`，有若干替代方案可选。

考虑如下这个 Service：

```
apiVersion: v1
kind: Service
metadata:
  name: my-example-service
spec:
  type: ClusterIP
  selector:
    app.kubernetes.io/name: my-example-app
  ports:
    - protocol: TCP
      port: 80
      targetPort: 8080
  externalIPs:
    - "192.0.2.4"
```

### 用人工管理的 LoadBalancer Service 取代 `externalIPs`

最简单（但也最糟）的选项是直接从 `externalIPs` 换成 `type: LoadBalancer` 的 Service，并手工指定负载均衡器 IP。这本质上与 `externalIPs` 完全相同，但有一个重要区别：负载均衡器 IP 属于 Service 的 `.status` 而非 `.spec`，在启用了 RBAC 的集群里，默认情况下普通用户无法编辑它。因此，这个 `externalIPs` 的替代品只对管理员授予了权限的用户可用（不过这些用户届时也完全有能力复刻 CVE-2020-8554；仍然没有任何进一步检查来确保一个用户没有在盗用另一个用户的 IP 等等）。

由于 Kubernetes 中 `.status` 的工作方式，你必须先创建不带负载均衡器 IP 的 Service，再以第二步添加该 IP：

```
$ cat loadbalancer-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: my-example-service
spec:
  # prevent any real load balancer controllers from managing this service
  # by using a non-existent loadBalancerClass
  loadBalancerClass: non-existent-class
  type: LoadBalancer
  selector:
    app.kubernetes.io/name: my-example-app
  ports:
    - protocol: TCP
      port: 80
      targetPort: 8080
$ kubectl apply -f loadbalancer-service.yaml
service/my-example-service created
$ kubectl patch service my-example-service --subresource=status --type=merge -p '{"status":{"loadBalancer":{"ingress":[{"ip":"192.0.2.4"}]}}}'
```

### 使用非云环境的负载均衡器控制器

虽然 `LoadBalancer` 类型的 Service 最初是为云负载均衡器设计的，但 Kubernetes 也可以通过第三方负载均衡器控制器（例如 [MetalLB](https://metallb.io/)）在非云平台上支持它们。这解决了与 `externalIPs` 相关的安全问题，因为管理员可以配置控制器会分配给 Service 的 IP 地址范围，并且控制器会确保两个 Service 不会同时使用同一个 IP。

因此，举例来说，在[安装](https://metallb.io/installation/)并[配置](https://metallb.io/configuration/) MetalLB 之后，集群管理员可以为集群内使用配置一个 IP 地址池：

```
apiVersion: metallb.io/v1beta1
kind: IPAddressPool
metadata:
  name: production
  namespace: metallb-system
spec:
  addresses:
  - 192.0.2.0/24
  autoAssign: true
  avoidBuggyIPs: false
```

之后用户就可以创建一个 `type: LoadBalancer` 的 Service，由 MetalLB 负责 IP 地址的分配。MetalLB 甚至支持 Service 中已废弃的 `loadBalancerIP` 字段，因此终端用户可以（在可用的情况下）请求一个特定的 IP，以与 `externalIPs` 的做法保持向后兼容，而不是被随机分配一个：

```
apiVersion: v1
kind: Service
metadata:
  name: my-example-service
spec:
  type: LoadBalancer
  selector:
    app.kubernetes.io/name: my-example-app
  ports:
    - protocol: TCP
      port: 80
      targetPort: 8080
  loadBalancerIP: "192.0.2.4"
```

类似的做法在其他负载均衡器控制器上同样适用。这种方案可以让集群管理员而非用户来控制哪些 IP 地址被分配。

### 使用 Gateway API

另一个可能的解决方案是使用 [Gateway API](https://gateway-api.sigs.k8s.io/) 的某个实现。

Gateway API 允许集群管理员定义 Gateway 资源，通过 `.spec.addresses` 字段可以给它挂上 IP 地址。由于 Gateway 资源在设计上就是由[集群管理员](https://gateway-api.sigs.k8s.io/concepts/security/)管理的，因此可以通过 RBAC 规则只允许特权用户管理它们。

一个示例可能长这样：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: example-gateway
spec:
  gatewayClassName: example-gateway-class
  addresses:
  - type: IPAddress
    value: "192.0.2.4"
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: example-route
spec:
  parentRefs:
  - name: example-gateway
  rules:
  - backendRefs:
    - name: example-svc
      port: 80
---
apiVersion: v1
kind: Service
metadata:
  name: example-svc
spec:
  type: ClusterIP
  selector:
    app.kubernetes.io/name: example-app
  ports:
    - protocol: TCP
      port: 80
      targetPort: 8080
```

Gateway API 项目是 Kubernetes 内下一代 Ingress、负载均衡与 Service Mesh API。Gateway API 的设计目标就是修掉 Service 与 Ingress 资源的短板，使其成为一个非常可靠健壮、且仍在活跃开发的方案。

> 💡 **译注**：为什么 `/status` 子资源能挡住普通用户？因为 Kubernetes 默认给 `edit` 与 `admin` 这类聚合角色的权限里不含 `services/status` 子资源的写权限——`.spec` 能改，`.status` 不能。于是「把 IP 写进 spec」和「把 IP 写进 status」在权限模型上是两件事：前者任何能建 Service 的人都能做，后者需要额外的 `patch` 权限。这也解释了为什么上面的 YAML 必须分两步走：`kubectl apply` 不写 status，必须再用 `--subresource=status` 单独 patch。

## `externalIPs` 废弃的时间线

本次废弃的粗略时间线如下：

1. 随着 Kubernetes 1.36 的发布，该字段被废弃；Kubernetes 现在会在用户使用该字段时发出[警告](/blog/2020/09/03/warnings/)
2. 大约一年后（最早 v1.40），对 `.spec.externalIPs` 的支持将在 kube-proxy 中被禁用，但如果用户需要更多时间迁移，会有办法重新选择启用
3. 大约再一年后（最早 v1.43），支持将被完全禁用；用户将无法重新选择启用

{{< figure src="/images/posts/kubernetes/734-kubernetes-v1-36-deprecation-and-removal-of-service-externalips/02-timeline.svg" caption="分三步走：先只发警告，再移除实现但留 opt-in，最后彻底移除并由 conformance 兜底。两次至少一年的间隔，是留给存量清单的迁移窗口。" >}}

---

## 总结

- **只影响一个字段**：Service 的 `.spec.externalIPs`。Node 的 `ExternalIP` 地址类型、`kubectl get svc` 里的 `EXTERNAL-IP` 列都不受影响，不要误删 LoadBalancer 配置。
- **升级到 1.36 不会立刻断服务**：字段仍可用，只是每次写入会得到 warning。真正的风险窗口在 v1.40（opt-in 期）和 v1.43（彻底移除），迁移要按这个节奏排期。
- **迁移优先级按「谁在设置这个字段」判断**：如果是平台团队自己的清单在设置，直接换成 MetalLB 或 Gateway API；如果是租户自助设置，那正是这个 CVE 的场景，应该立刻启用 `DenyServiceExternalIPs` 并通知租户。
- **三条替代方案的安全性排序**：MetalLB / Gateway API（管理员控制地址池 + 归属校验）> 手工 patch `.status` 的 LoadBalancer（权限收紧了，但没有任何 IP 归属检查）> 继续用 `externalIPs`（默认不安全）。
- **容易踩的坑**：`loadBalancerIP` 字段本身也已废弃，MetalLB 支持它只是向后兼容；`loadBalancerClass: non-existent-class` 是刻意的技巧，用来阻止真实 LB controller 接管这个手工管理的 Service，别把它当成配置错误删掉。
- **一句话**：这个字段的问题不是功能不好用，而是「IP 分配权在用户手里」这个前提在共享集群中永远不成立——废弃它是在修权限模型，不是在削功能。
