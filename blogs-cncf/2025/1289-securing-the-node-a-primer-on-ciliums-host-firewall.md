# 保护节点：Cilium Host Firewall 入门

> 原文标题：Securing the Node: A Primer on Cilium’s Host Firewall
> 原文链接：https://www.cncf.io/blog/2025/09/03/securing-the-node-a-primer-on-ciliums-host-firewall/
> 发布日期：2025-09-03

---

## 核心要点

- Kubernetes 原生 NetworkPolicy 不管主机层流量，SSH、kubelet、外部监控 agent 这些直连节点的通信在策略体系里几乎是盲区。
- Cilium 把节点当成一个特殊 endpoint，打上 `reserved:host` 标签，于是可以用写 Pod 策略的方式写节点策略，粒度到接口级（`eth0`、`eth1`）。
- Host 策略必须用 `CiliumClusterwideNetworkPolicy`（CCNP），按 `nodeSelector` 而不是 `podSelector` 选目标，且只能作用于 L3/L4——没有 L7。
- 上线流程是「先 Audit 后 Enforce」：Audit Mode 只记录 verdict 不丢包，配合 `cilium-dbg monitor -t policy-verdict` 核对，避免一刀切断 SSH 或 kube-apiserver。
- Hubble 把节点流量归到特殊 identity `1`，`hubble observe --to-identity 1 --port 22` 就能只看节点 22 端口的流。

## 导读

讨论 Kubernetes 网络安全时，注意力几乎都在 Pod 到 Pod 的流量、Ingress controller 和 service mesh 上，但真正承载一切的是节点本身。这篇文章补的正是这块空白：节点暴露的攻击面既大又不受 NetworkPolicy 管辖，靠 firewalld 手工维护规则既脆又和 Kubernetes 脱节。Cilium 的做法是用 eBPF 把 host network namespace 也纳入声明式策略模型——给节点打一个保留标签，让它变成可被策略选中的 endpoint。文章从「节点为什么是盲区」讲到「怎么开关、怎么先审计、怎么写第一条策略、怎么排错」，是一篇可以照着做的入门，而不是概念综述。

---

在讨论 Kubernetes 网络安全时，大部分注意力集中在 Pod 到 Pod 的流量、Ingress controller 和 service mesh 上。但那层承载所有工作负载的地基——节点本身呢？Kubernetes 节点暴露的攻击面非常广，一旦不加保护，就可能成为攻击者的万能钥匙。

Cilium Host Firewall 正是为锁住 host network namespace 而生的，它带精度、可见性和控制力，把大家熟悉的声明式 Kubernetes 网络策略模型延伸到底层主机。本文会讲清 Cilium Host Firewall 是什么、怎么工作，以及为什么它应该成为你 Kubernetes 安全体系的核心一环。

## **节点：一个被忽略的盲区**

Kubernetes 原生网络策略不适用于主机层流量。这意味着任何直接进出主机的通信（例如 SSH、kubelet 或外部监控 agent）在传统 Kubernetes 策略执行体系里基本是不可见的。虽然可以通过 firewalld 或外部系统做一部分防火墙，但管理这些规则既脆弱，也缺乏与 Kubernetes 的集成。这正是 Cilium Host Firewall 要解决的核心问题：借助 eBPF，Cilium 把主机防火墙直接织进了集群的基础结构。

## **Cilium Host Firewall 如何工作**

Cilium 把节点当作一种特殊的 endpoint，标签是 `reserved:host`。这样我们就能像给 Pod 写策略一样写策略，只不过这些策略作用于进出节点本身的流量。Cilium host firewall 工作在接口层：你可以显式指定它挂载在哪些设备上（`eth0`、`eth1` 等），也可以让 Cilium 自动探测。

{{< figure src="/images/posts/cncf/1289-securing-the-node-a-primer-on-ciliums-host-firewall/01-host-endpoint.svg" caption="Cilium 把节点建模为 reserved:host 的 endpoint：eBPF 钩在节点网卡上，CCNP 按节点标签裁决进出 host network namespace 的流量。" >}}

> 💡 **译注**：为什么「把节点当 endpoint」这个建模选择很重要？因为 Kubernetes 的 NetworkPolicy 语义天然绑定在 Pod 上——选择器是 `podSelector`，作用域是 Pod 的网络命名空间。节点根本不在这个模型里，所以无论你写多少 NetworkPolicy，都管不到 `ssh` 进节点这件事。Cilium 的取巧之处是复用同一套 policy engine，只是给节点换了个「身份」：一个保留标签 + 一个保留 identity（`1`）。这样策略的编写方式、下发路径、裁决日志都不用变，运维人员的心智模型也不用重建——这是它能快速被接受的关键。

## **启用 Host Firewall**

想试 Cilium host firewall，又希望体验尽量贴近生产集群，最方便的办法是用一个能在本地拉起虚拟机的工具来搭 Kubernetes 环境。这样测试 SSH 访问、模拟真实网卡、施加节点级策略都更容易。我推荐 [Minikube](https://minikube.sigs.k8s.io/docs/) 配 [Virtualbox driver](https://minikube.sigs.k8s.io/docs/drivers/virtualbox/)，或者用 [k3s](https://k3s.io/) 配 [Multipass](https://canonical.com/multipass) 起轻量 VM 节点，可以 SSH 进去。为篇幅计，这里不展开搭集群的步骤。不过你可以按自己的方式搭，只要它能让你在带主机层可见性和网络的前提下测试 Cilium。

如果你用 Cilium CLI 安装 Cilium，可以用下面的参数启用 host firewall：

```
cilium install \
  --version 1.17.4 \
  --set hostFirewall.enabled=true \
  --set kubeProxyReplacement=true
```

通过 Helm 也可以这样启用：

```
helm install cilium ./cilium \
  --namespace kube-system \
  --set hostFirewall.enabled=true \
  --set devices='{eth0}'
```

Cilium 部署完成后，就会开始管理选定的接口和 host endpoint。可以用下面的命令确认状态：

```
kubectl exec -n kube-system ds/cilium -- cilium-dbg status | grep \
'Host firewall'
```

也可以用 Cilium CLI 确认 Host Firewall 特性已激活：

```
cilium config view | grep host-firewall
```

要施加策略，先给目标节点打标签：

```
kubectl label node k8s1 node-access=ssh
```

这样你就能按用途或职能把策略限定到特定节点（例如 `node-access=ssh`、`type=ingress-worker`）。

## **Audit 模式**

在真正执行一条新的 host 策略之前，可以先开启 Policy Audit Mode。该模式只记录「本来会被丢弃」的流量，并不实际执行规则。这是避免自伤式故障的关键一步，比如不小心切断了到 kube-apiserver 或 SSH 的访问。

```
kexec cilium-dbg endpoint config $HOST_EP_ID \
PolicyAuditMode=Enabled
```

用下面的命令监控流量裁决：

```
kexec cilium-dbg monitor -t policy-verdict --related-to \
$HOST_EP_ID
```

这能实时看到哪些流本来会被拒绝，让你在打开执行开关之前把策略调准。

## **用 Hubble 观察网络流量**

Cilium 给集群中的节点分配了一个特殊 identity `1`。我们可以用这个 identity 过滤并观察节点的网络流量。

```
hubble observe --to-identity 1 --port 22 -f
```

## **编写 Host 网络策略**

Host 网络策略用 `CiliumClusterwideNetworkPolicy`（CCNP）自定义资源定义。从结构上看，host 策略和网络策略最主要的区别在于：流量匹配基于 `nodeSelector` 字段，而不是 Cilium 网络策略里的 `podSelector` 或 `endpointSelector`。这实质上意味着策略的作用域是节点本身，而不是特定 Pod 或工作负载。

下表总结了 Cilium host 策略与 Cilium 网络策略的关键差异：

|  |  |  |
| --- | --- | --- |
| **特性** | **Cilium Network Policy** | **Cilium Host Policy** |
| 选择器类型 | `endpointSelector`（Pod 级） | `nodeSelector`（节点级） |
| 命名空间作用域 | 命名空间级或集群级 | 始终集群级 |
| 作用于 | Pod（含或不含 host networking） | host namespace + 使用 host 网络的 Pod |
| L3/L4 规则 | ✅ | ✅ |
| L7 规则 | ✅ | ❌ |

下面这条 host 网络策略示例，只允许来自集群外部的 SSH（TCP/22）和 ICMP（ping），同时允许集群内部到该主机的全部通信：

```yaml
apiVersion: 'cilium.io/v2'
kind: CiliumClusterwideNetworkPolicy
metadata:
  name: 'demo-host-policy'
spec:
  nodeSelector:
    matchLabels:
      node-access: ssh
  ingress:
    - fromEntities:
        - cluster
    - toPorts:
        - ports:
            - port: '22'
              protocol: TCP
    - icmps:
        - fields:
            - type: EchoRequest
              family: IPv4
```

## **执行策略**

一旦你确信策略不会破坏任何东西，就可以关掉 audit 模式：

```
kexec cilium-dbg endpoint config $HOST_EP_ID \
PolicyAuditMode=Disabled
```

Cilium 会立即开始执行该 host 策略。任何不被允许的通信，比如一次不怀好意的外部 SSH 尝试，都会被阻断并记录下明确的裁决：

```
Policy verdict log: action deny, match none, 10.0.2.2:49038 \
-> 10.0.2.15:21 tcp SYN
```

下面是一条真实的生产策略示例：它只放行 worker 节点必需的最小入站流量：

```yaml
apiVersion: 'cilium.io/v2'
kind: CiliumClusterwideNetworkPolicy
metadata:
  name: 'lock-down-ingress-worker-node'
spec:
  nodeSelector:
    matchLabels:
      type: ingress-worker
  ingress:
    - fromEntities:
        - remote-node
        - health
    - toPorts:
        - ports:
            - port: '22'
              protocol: TCP
            - port: '6443'
              protocol: TCP # kube-apiserver
            - port: '2379'
              protocol: TCP # etcd
            - port: '4240'
              protocol: TCP # health checks
            - port: '8472'
              protocol: UDP # VXLAN
```

> 💡 **译注**：注意这条策略里 `fromEntities` 与 `toPorts` 是**并列的两个 ingress 规则**，语义是「或」而不是「且」——第一个规则放行来自 `remote-node` 和 `health` 实体的全部流量，第二个规则再开放那组端口给任意来源。想表达「只允许这几类来源访问这几个端口」的「且」语义，需要把 `fromEntities` 和 `toPorts` 写进同一个 ingress 条目。这个细节在 Cilium 里很容易踩，因为它和某些策略语言里「条件累加」的直觉相反。

## **最佳实践与排错提示**

- 把节点标签打清楚：确认策略里的 `nodeSelector` 标签与节点上实际设置的标签一致。
- 先用 Audit Mode：永远先在 audit 模式下测试，避免切断控制面或 SSH 访问。
- 盯住 monitor 日志：用 `cilium-dbg monitor` 获得被丢弃或被允许数据包的清晰可见性。
- 核对网卡：如果 host firewall 看起来没生效，用 `cilium-dbg status` 确认 Cilium 正在管理正确的接口。
- Hubble 是好帮手：编写和调试策略时，Hubble 的 flow 日志非常有用。

{{< figure src="/images/posts/cncf/1289-securing-the-node-a-primer-on-ciliums-host-firewall/02-audit-to-enforce.svg" caption="上线一条 host 策略的标准路径：写 CCNP → 开 Audit 只观察 → 用 monitor 核对 verdict → 关 Audit 开始真正丢包；一旦发现误伤就回到第一步改策略。" >}}

## **结论**

Cilium Host Firewall 把 Kubernetes 原生、由 eBPF 驱动的网络安全带到了主机层，让运维者能对进出 Kubernetes 节点本身的流量做细粒度控制。借助同样熟悉的 Kubernetes 网络策略声明式模型，把节点当作一等公民来管理，比以往任何时候都更容易。

## **延伸资源**

- [Cilium Host Firewall Lab](https://isovalent.com/labs/cilium-host-firewall/)
- [eCHO Episode 40: Cilium Host Firewall](https://www.youtube.com/watch?v=GLLLcz398K0&t=288s)
- [eCHO Episode 184: Securing Kubernetes Nodes with Cilium Host Firewall](https://www.youtube.com/watch?v=fLYHG07VdNc)
- [Kubernetes Node Firewalling from the Inside Out – Jef Spaleta & Justin Garrison](https://www.youtube.com/watch?v=-3Fbb3BNjjE)

---

## 总结

- **盲区的根源是模型不匹配，不是工具不够多。** NetworkPolicy 的语义挂在 Pod 上，节点天然不在其中；Cilium 的做法是给节点补一个身份（`reserved:host` + identity `1`），而不是另建一套防火墙体系。
- **选择器一变，作用域就变了。** 从 `endpointSelector` 换成 `nodeSelector`，意味着策略从「管哪些 Pod」变成「管哪些节点」，并且 CCNP 永远是集群级资源，不存在命名空间隔离。
- **能力上有明确取舍：L3/L4 有，L7 没有。** 想在节点上做 HTTP 层的东西得换思路，host 策略只解决「谁能连哪个端口」。
- **Audit Mode 是这类策略的必备前置。** 节点策略写错会直接把你锁在机器外面，`PolicyAuditMode=Enabled` + `policy-verdict` 监控是唯一安全的验证手段。
- **规则语义要读仔细。** `fromEntities` 与 `toPorts` 并列是「或」，组合成同一条才是「且」——这类语义差异比配置语法更容易出事。

一句话概括：节点也是 endpoint，用同一套声明式策略把它管起来，但务必先审计、后执行。
