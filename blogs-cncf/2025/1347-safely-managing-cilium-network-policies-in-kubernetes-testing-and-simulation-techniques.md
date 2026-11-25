# 在 Kubernetes 中安全管理 Cilium 网络策略：测试与模拟技术

> 原文标题：Safely managing Cilium network policies in Kubernetes: Testing and simulation techniques
> 原文链接：https://www.cncf.io/blog/2025/11/06/safely-managing-cilium-network-policies-in-kubernetes-testing-and-simulation-techniques/
> 发布日期：2025-11-06

---

## 核心要点

- Cilium 的策略在 eBPF datapath 上生效，**新建策略一旦选中某个端点，该端点会立刻从 allow-all 翻转为 deny-all**，这是绝大多数「改个策略导致全网抖动」事故的根因。
- 两种「先看再改」的手段：端点级 **audit mode**（`PolicyAuditMode=Enabled`，裁决记为 AUDIT），以及策略级 **`enableDefaultDeny: false`**（裁决记为 `policy_match_type=4` 的隐式放行）。
- `enableDefaultDeny` 优于 audit mode 的地方是：它是**策略维度而非端点维度**，可以按方向分别设置，且属于 CNP/CCNP 规范、不需要动 agent。
- 记住一条优先级：`EnableDefaultDeny` 默认值为 true，**true 永远压过 false**；多个策略叠加时要逐个确认该字段。
- 引入第一条 L7 策略的风险是「原本放行的流量被拦截」，解法是先上一条匹配全部流量的 **L7 allow-all** 骨架（DNS 用 `matchPattern: "*"`，HTTP 用空 `http: [{}]`）。
- **isopolicy simulate** 可在不碰集群的前提下比对 proposed 策略集：离线模式只用控制面数据，加 `--range 15m` 则可回放 Hubble 历史流，直接指出哪些流裁决翻转。

## 导读

网络策略的难点不在写 YAML，而在「改完之后会发生什么」这件事上——Kubernetes NetworkPolicy 是声明式的，却没有提供任何预演机制，一次 `kubectl apply` 就可能让生产流量静默中断。这篇文章给出的不是银弹，而是四条能在不同阶段拿到证据的路径：先用 Hubble 看清真实流量长什么样，再用 audit mode 或 `enableDefaultDeny` 让「本该被拒的流」以可观测的方式暴露出来，然后用 L7 allow-all 骨架平滑过渡到七层策略，最后用 isopolicy 在离线副本上把整份策略集跑一遍。如果你正处在「集群已经跑着关键负载，但又必须开始收紧网络」的阶段，这四条路径基本就是标准动作。

---

网络策略变更是 Kubernetes 集群里最频繁的操作之一，也是最微妙的操作之一——哪怕一个小错误，都可能造成大面积流量中断。

本教程会介绍几种让策略管理更安全的方法，尤其适用于 day-2 运维，或者集群上已经跑着关键负载的棕地（brownfield）部署场景。它会演示如何在策略真正生效之前做测试与验证，帮助团队建立更可靠的策略上线方式。

按这些步骤做下来，你就能对网络策略的生命周期建立信心，并降低意外中断发生的可能性。

{{< figure src="/images/posts/cncf/1347-safely-managing-cilium-network-policies-in-kubernetes-testing-and-simulation-techniques/02-safe-rollout.svg"
    caption="本文推荐的落地顺序：先灰度观测（审计模式／关掉默认拒绝），核对本该被拒的流，再用 isopolicy 离线推演，最后才切回默认拒绝。" >}}

## Cilium 网络策略的操作与施行模式是如何工作的？

Cilium 网络策略建立在 Kubernetes NetworkPolicy 之上，通过更深的可见性与更灵活的规则类型对其做了扩展。

策略用于根据定义的规则放行或拒绝流量，规则可以作用于 ingress、egress 或两者。这些规则在 datapath 层求值，也就是说，施行可以直接在 kernel 中通过 eBPF 完成。

每个由 Cilium 管理的端点都运行在某种策略施行模式（policy enforcement mode）下，它定义了策略应用前后的默认网络行为：

- Default：在端点被某条策略选中之前，所有流量都放行。一旦被选中，除显式允许之外，流量一律拒绝。
- Always：默认拒绝所有流量，只允许显式放行的连接。
- Never：对被选中的端点完全关闭策略。如果你想要一条 default-allow 的网络策略，就用这个模式。

在引入或修改策略时，这个区分很关键。

一条新应用的策略一旦选中某个端点，该端点会立刻从「allow-all」翻转为「deny-all」。任何没有被规则显式覆盖的流量都会被丢弃。

有两种情形下，这个翻转会造成破坏：

1. **应用第一条策略**——这把端点的默认模式从开放改成限制，可能切断你原本没打算拦的流量。
2. **更新已有策略**——取决于规则怎么改，某些具体的流可能被意外拒绝或放行。

下面几节会探讨安全处理这两种情形的实用方法：在施行前观测真实流量、审计变更、模拟结果，从而确保行为一致。

{{< figure src="/images/posts/cncf/1347-safely-managing-cilium-network-policies-in-kubernetes-testing-and-simulation-techniques/01-enforcement-modes.svg"
    caption="Default 是「被选中才收紧」，Always 是「天生就收紧」；理解这条分界线才能预判一次 apply 会不会切断既有连接。" >}}

## 测试环境搭建

作为测试应用，我们用一个带 `isovalent=cilium-tutorial` 标签的 Pod，可以用这条命令部署：

```
kubectl run example -l isovalent=cilium-tutorial --image ghcr.io/nicolaka/netshoot:v0.13 -- sleep infinite
```

为了触发网络流量，我们会连到这个 Pod 并从它的 shell 里执行命令，例如：

```
kubectl exec example -- curl https://1.1.1.1
```

在继续之前，请记下 `identity`、`endpoint` 以及管理该测试应用的 cilium Pod 名字。这些值会在后续命令中用来收窄输出范围。

```
# Namespace where Cilium runs
CILIUM_NAMESPACE=kube-system

# Locate the test pod by its label
PODNAME=$(kubectl get pod -l isovalent=cilium-tutorial -o jsonpath='{.items[0].metadata.name}')
PODNS=$(kubectl get pod "$PODNAME" -o jsonpath='{.metadata.namespace}')
NODENAME=$(kubectl get pod "$PODNAME" -o jsonpath='{.spec.nodeName}')

# Get the CiliumEndpoint info for that pod
ENDPOINT=$(kubectl get cep "$PODNAME" -n "$PODNS" -o jsonpath='{.status.id}')
IDENTITY=$(kubectl get cep "$PODNAME" -n "$PODNS" -o jsonpath='{.status.identity.id}')

# Find the cilium-agent pod on the same node
CILIUM_POD=$(kubectl -n "$CILIUM_NAMESPACE" get pod -l k8s-app=cilium -o jsonpath="{.items[?(@.spec.nodeName=='$NODENAME')].metadata.name}")

# Quick sanity check
echo "POD=$PODNAME NS=$PODNS NODE=$NODENAME CEP=$ENDPOINT IDENTITY=$IDENTITY CILIUM_POD=$CILIUM_POD"
```

举个例子，下面这条命令可以用来查看测试应用的 Hubble 流日志。Hubble 是 Cilium 的可观测性组件，提供对集群内网络流量与策略决策的细致可见性。如果你想读更多或动手试试，我们准备了[详细的文章](https://isovalent.com/blog/post/hubble-series-re-introducing-hubble/)和[可用的 showcase lab](https://isovalent.com/labs/?solution-topic=observability)。

```
kubectl exec -n kube-system $CILIUM_POD -- hubble observe --identity $IDENTITY 

Oct  8 15:47:40.461: default/example:52358 (ID:96720) -> 1.1.1.1:443 (world) to-stack FORWARDED (TCP Flags: SYN)
Oct  8 15:47:40.461: 172.18.0.2:52358 (ID:96720) -> 1.1.1.1:443 (world) to-network FORWARDED (TCP Flags: SYN)
```

本文描述的某些技术，在能访问历史网络流数据时效果最好。若需要长期可见性与更丰富的模拟，Isovalent Networking for Kubernetes 提供了 [Hubble Timescape](https://isovalent.com/features/hubble-timescape/)，它提供 Hubble 流日志的集中式存储与查询能力。

## 场景一：应用第一条 default-deny 策略

应用第一条网络策略会触发 default-deny 行为，这可能意外阻断尚未在你定义中考虑到的流量。

Cilium 提供了两套机制，让你在施行前预览这些变更的影响。

我们先从一条简单的、仅作用 egress 的策略开始，它只允许连接到单一目标（`1.1.1.1/32`）：

```
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: cnp-cidr-example
spec:
  endpointSelector:
    matchLabels:
      isovalent: cilium-tutorial
  egress:
    - toCIDR:
      - 1.1.1.1/32
```

你可以用 Hubble 观测被放行的流量。如果测试 Pod 连接 https://1.1.1.1，输出可能长这样：

```
kubectl exec example -- curl https://1.1.1.1

kubectl exec -n kube-system $CILIUM_POD -- hubble observe --identity $IDENTITY --verdict FORWARDED

default/example:37276 (ID:9264) -> 1.1.1.1:443 (ID:16777217) policy-verdict:L3-Only EGRESS ALLOWED (TCP Flags: SYN)
```

上面的输出只展示了实际流日志中的一部分信息。要看到完整的内容——包括是哪条策略放行了这类流量——可以在上面的命令里加上 `--output json` 参数，例如：

```
kubectl exec -n kube-system $CILIUM_POD -- hubble observe --identity $IDENTITY -f --verdict FORWARDED -ojson | jq '.flow.egress_allowed_by'
[
  {
    "name": "cnp-cidr-example",
    "namespace": "default",
    "labels": [
      "k8s:io.cilium.k8s.policy.derived-from=CiliumNetworkPolicy",
      "k8s:io.cilium.k8s.policy.name=cnp-cidr-example",
      "k8s:io.cilium.k8s.policy.namespace=default",
      "k8s:io.cilium.k8s.policy.uid=6dffbcf2-f2fe-4fdb-920f-02d9b8948ace"
    ],
    "revision": "20",
    "kind": "CiliumNetworkPolicy"
  }
]
```

现在我们把重点转向：如何在不真正施行 deny 行为的前提下，安全地发现被丢弃的流。

## 方案 1.a：端点审计模式

审计模式让你可以给某个端点应用策略，同时关掉施行。裁决在 Hubble 中会显示为 `AUDIT`，而不是 `DROP` 或 `FORWARDED`。

为特定端点启用审计模式：

```
kubectl -n kube-system exec $CILIUM_POD -c cilium-agent -- \
    cilium-dbg endpoint config $ENDPOINT PolicyAuditMode=Enabled

Endpoint 35 configuration updated successfully
```

请记住这个设置不会被持久化，所以 Cilium agent 重启后它就会失效。

要筛选出那些「本来会被拒绝」的流对应的审计日志：

```
kubectl exec example -- curl https://8.8.8.8

kubectl exec -n kube-system $CILIUM_POD -- hubble observe --identity $IDENTITY --verdict AUDIT

default/example:33270 (ID:9264) -> 8.8.8.8:443 (world-ipv4) policy-verdict:none EGRESS AUDITED (TCP Flags: SYN)
```

上面这条流日志，就是我们的测试应用试图访问一个策略未显式许可的目标（例如 https://8.8.8.8）时产生的。

一旦你对观测结果满意，可以用下面的命令关闭该端点的审计模式。

```
kubectl -n kube-system exec $CILIUM_POD -c cilium-agent -- \
    cilium-dbg endpoint config $ENDPOINT PolicyAuditMode=Disabled

Endpoint 35 configuration updated successfully
```

这个方法的缺点是它按端点生效：这意味着要么必须小心设计策略、避免选中非审计模式的端点，要么就得在所有被选中的端点上开启审计模式。

> 💡 **译注**：audit mode 之所以「不持久」，是因为它被写进 `cilium-dbg endpoint config` 这个运行时配置，而不是 CRD。一旦 agent 重启，端点会从 Kubernetes 里的策略重新计算状态，审计标记就丢了。这也解释了它为什么只适合做一次性的变更预演——把它当成长期状态来依赖，你会在某次例行节点重启后突然发现策略开始真的拦流量。

## 方案 1.b：策略级 default-deny 模式

你也可以直接在 CiliumNetworkPolicy 里用 `enableDefaultDeny` 字段控制默认施行行为。相比前一个方案，这个方法有以下优势：

- 它是**策略维度**而不是端点维度，因此更容易实施。
- 它按**方向**生效，给控制施行模式带来额外灵活性。
- 它属于 CNP/CCNP 规范的一部分，不需要在 agent 层做改动。

下面是用当前方案审计第一条策略的写法。拿上面示例中的策略，通过设置 `spec.enableDefaultDeny.egress` 为 `false` 来关掉 default-deny 行为。

```
spec:
  enableDefaultDeny:
    egress: false
  endpointSelector:
    matchLabels:
      isovalent: cilium-tutorial
  egress:
    - toCIDR:
      - 1.1.1.1/32
```

为了看到并区分出隐式放行的流量，你需要基于 Hubble 流日志里的 `policy_match_type` 字段做过滤。这可以通过在 `hubble observe` 查询里加一条 [CEL](https://cel.dev/overview/cel-overview) 表达式来完成，用它筛出「allow-all」匹配——对应 `policy_match_type` 值为 4（更多信息见下面的提示）：

```
kubectl exec -n kube-system $CILIUM_POD -- hubble observe --identity $IDENTITY -f --verdict FORWARDED --cel-expression "_flow.policy_match_type == uint(4)"

default/example:57634 (ID:9264) -> 8.8.8.8:443 (world-ipv4) policy-verdict:all EGRESS ALLOWED (TCP Flags: SYN)
```

上面这条命令能让你看到所有「如果 default-deny 模式打开就会被阻断」的流量。你可以用这些流来评估所应用策略的潜在影响；当结果令你满意时，把 default-deny 模式翻回默认值 `true`。

用这个方案时你必须记住：每条策略都有自己的 `EnableDefaultDeny` 标志，默认值是 true，而 **true 永远优先于 false**。所以当你叠加应用多条策略时，要确保它们都把这个标志设成了正确的值。

总的来说，我们的建议是：从一小批理解透彻的策略开始，并在集群生命周期的早期就过渡到完整的「default-deny」模式，以限制潜在变更的爆炸半径。

提示：

`policy_match_type` 字段记录了是策略逻辑的哪一部分放行或拒绝了这条流。

你可以用它来理解 Cilium 为什么做出某个特定决策。常见取值包括：

|  |  |  |
| --- | --- | --- |
| 值 | 含义 | 裁决示例 |
| 0 | 无（没有策略匹配） | policy-verdict:none |
| 1 | 匹配到纯 L3 规则 | policy-verdict:none EGRESS ALLOWED |
| 2 | 匹配到 L3/L4 规则 | policy-verdict:L3-L4 EGRESS ALLOWED |
| 3 | 匹配到 L7 规则（HTTP、DNS 等） | policy-verdict:L7 EGRESS ALLOWED |
| 4 | 隐式 allow-all（default-deny 已关闭） | policy-verdict:all EGRESS ALLOWED |
| 5 | 显式 deny 规则 | policy-verdict:none EGRESS DENIED |
| 6 | 审计模式生效（该流本会被拒绝） | policy-verdict:none EGRESS AUDITED |

你可以在原始 Hubble 输出中确认这个映射，下面的例子是执行 `kubectl exec example -- curl https://1.1.1.1` 之后的输出：

```
kubectl exec -n kube-system $CILIUM_POD -- hubble observe -o json | jq '.flow | {match_type: .policy_match_type, verdict: .verdict}'

{
  "match_type": 2,
  "verdict": "FORWARDED"
}
```

## 场景二：对已有策略做变更

接续场景一（我们引入了第一条策略），现在重点转向如何安全地维护与演进你的配置。

端点一旦进入「default-deny」模式，做增量变更就应该安全得多。下面是各类潜在变更及其最坏情况影响的拆解：

|  |  |
| --- | --- |
| 变更类型 | 最坏情况影响 |
| 新增一条 allow 规则 | 流量被允许访问原先被阻断的目标 |
| 新增一条 deny 规则 | 原先被允许的流量现在被阻断 |
| 修改一条已有规则 | 流量被允许访问原先被阻断的目标 |
| 新增第一条 L7 策略 | 原先被允许的流量现在被阻断 |

与上一个场景类似，我们的目标是确保能做成这些变更，同时把意外丢弃的风险降到最低。下面我们从最后一种变更类型开始，逐个看可用的方案。

## 方案 2.a：L7 allow-all

这个方案专门针对「新增第一条 L7 策略」这类变更。它的做法是构造一条能匹配——因而放行——所有流量的 L7 策略。根据 L7 流量的类型，有两种特殊情况，分别由下面两个例子覆盖。

### 用例 1：放行所有 DNS 流量

下面这条策略会放行发往 kube-dns 的所有 DNS 流量。如果以 CiliumClusterwideNetworkPolicy 的形式应用，你还可以用 `enableDefaultDeny` 来避免对那些尚未应用任何策略的 Pod 意外开启 default-deny。

```
egress:
   enableDefaultDeny:
      egress: false
   - toEndpoints:
     - matchLabels:
         k8s:io.kubernetes.pod.namespace: kube-system
         k8s:k8s-app: kube-dns
     toPorts:
       - ports:
         - port: "53"
           protocol: UDP
         rules:
           dns:
             - matchPattern: "*"
```

把这条策略应用到测试应用之后，你应该能在 Hubble 流日志里看到 DNS 查询：

```
kubectl exec example -- curl https://isovalent.com

kubectl exec -n kube-system $CILIUM_POD -- hubble observe --identity $IDENTITY --protocol DNS

default/example:58384 (ID:9264) -> kube-system/coredns-668d6bf9bc-w6sft:53 (ID:1366) dns-request proxy FORWARDED (DNS Query isovalent.com. A)
```

### 用例 2：放行所有 HTTP 流量

用类似的办法放行所有 HTTP 流量，就能获得 L7 HTTP 可见性。

```
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: http-egress-visibility
spec:
  egress:
  - toEntities:
    - all
  - toPorts:
    - ports:
      - port: "80"
        protocol: TCP
      rules:
        http:
        - {}
  endpointSelector:
    matchLabels: {}
```

Hubble 流日志会提供 L7 相关信息，在下面的示例中包括 HTTP Request、Method、Latency 与响应码。

```
kubectl exec example -- curl http://veducate.co.uk

hubble observe --pod example --protocol HTTP
Oct 10 11:33:49.345: default/example:48386 (ID:96720) -> veducate.co.uk:80 (ID:16777218) http-request FORWARDED (HTTP/1.1 GET http://veducate.co.uk/)
Oct 10 11:33:49.390: default/example:48386 (ID:96720) <- veducate.co.uk:80 (ID:16777218) http-response FORWARDED (HTTP/1.1 301 45ms (GET http://veducate.co.uk/))
```

## 方案 2.b：用 IsoPolicy 做网络策略模拟

### 认识 isopolicy

isopolicy 是一个命令行工具，用来简化 Cilium 网络策略的管理与验证。它会做静态分析、基于实时或历史 Hubble Timescape 数据给出优化建议，并模拟拟定策略变更的结果。通过把 CiliumNetworkPolicy 对象、CiliumEndpoint 与 Hubble 流的信息结合起来，它能帮你识别过期或冗余的规则、微调策略范围，并在常见配置错误影响工作负载之前把它们揪出来。

它最强大的功能之一是 `simulate` 命令，它为测试策略更新创建了一个安全的「what-if」环境。用户可以在不改变线上集群的前提下，预览新增、修改或删除策略会如何影响跨身份或跨命名空间的网络访问。当接入 Hubble Timescape 时，isopolicy 甚至能回放历史流，展示在新配置下裁决会有何不同，从而提供一种可靠的方式来验证预期结果、并增强整体的策略卫生（policy hygiene）。

你可以在下面的技术演示视频里看到 isopolicy 的实际操作，也可以继续跟着本文接下来的部分动手。

[Safer Cilium Network Policies: How to Simulate and Tune with Isopolicy](https://www.youtube.com/watch?v=zz2j2f5HbQk)

### 使用 isopolicy

isopolicy CLI 工具支持 Linux 与 macOS，客户可以从 Isovalent Enterprise 文档页面下载，或通过我们的支持台与客户成功团队索取。

### 为一次模拟做准备

我们回到测试应用及其那条简单的 CiliumNetworkPolicy，它只允许 egress 访问 isovalent.com。为了让下面这条策略正常工作，集群里已经存在一条 CiliumClusterwideNetworkPolicy，允许工作负载向 kube-dns 服务发起 DNS 请求。如果这条既有策略不存在，那么如前几个场景所述，就会适用 default-deny 规则：

```
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: isopolicy-cnp-example
spec:
  endpointSelector:
    matchLabels:
      isovalent: cilium-tutorial
  egress:
    - toFQDNs: 
      - matchName: isovalent.com
```

测试应用会尝试访问被允许的域名，同时也会访问另外几个在当前阶段被隐式拒绝的目标：

```
kubectl exec example -- curl -s -I https://isovalent.com

kubectl exec example -- curl -s -I https://cisco.com --connect-timeout 1

kubectl exec example -- curl -s -I https://example.com --connect-timeout 1
```

只有第一条命令应该成功，因为其余 FQDN 都落在隐式拒绝规则之下。

现在设想你想改这条策略，把访问许可从 isovalent.com 换成 cisco.com。

我们会把下面这条策略保存到一个名叫 `proposed` 的目录里：

```
cat << 'EOF' >proposed/isopolicy-cnp-example-update.yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: isopolicy-cnp-example
spec:
  endpointSelector:
    matchLabels:
      isovalent: cilium-tutorial
  egress:
    - toFQDNs: 
      - matchName: cisco.com
EOF
```

### 运行一次模拟

现在你可以模拟这个变更会如何影响你的工作负载，而无需把它应用到线上集群：

```
./isopolicy simulate --include-ns default --sim-dir proposed/
```

这条命令会把 `proposed/` 目录里的拟定策略集与集群当前状态做对比。模拟引擎会评估两套配置，并展示如果应用新 manifest，实际生效的策略会如何变化。

第一张表「Simulated Network Policies」列出了应用变更后将存在的所有 egress 规则，包括既有条目与新增条目。每一行会展示源 Pod、目标、身份 ID、协议与端口、裁决，以及放行该流量的策略。

第二张表「Simulation Results」高亮了当前状态与拟定状态之间的差异。

以 `+` 为前缀的行表示新增放行的连接，以 `-` 为前缀的行表示因这次更新而被移除或拒绝的流。这样一眼就能看出在修订后的策略下，哪些端点或域名获得或失去了访问权。为简洁起见，下面的输出中与「允许访问 kube-dns 服务的既有网络策略」相关的行已被移除。

```
🎭 Simulated Network Policies

  🏹 Egress Traffic

    SOURCE               DESTINATION          SRC-ID    DST-ID  PORT  PROTO  VERDICT  POLICIES
    ———————————————————————————————————————————————————————————————————————————————————————————————————————————————           
    default/example  ->  cisco.com             96720  16777220   ANY  ANY    allow    default/isopolicy-cnp-example            


————————————————————————————————————————————————————————————————————————————————————————————————————
🩻 Simulation Results

  🏹 Egress Traffic

       SOURCE               DESTINATION          SRC-ID    DST-ID  PORT  PROTO  VERDICT  POLICIES                       REASON
    —————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
    +  default/example  ->  cisco.com             96720  16777220  ANY   ANY    allow    default/isopolicy-cnp-example  added: 96720->16777220 ANY[ANY]  
    -  default/example  ->  isovalent.com         96720  16777217  ANY   ANY    allow    default/isopolicy-cnp-example  deleted: 96720->16777217 ANY[ANY]
```

上面的模拟运行在所谓的「离线」模式下，因为它不依赖历史流数据，只用控制面数据来估算结果。

如果 Hubble Relay 或 Timescape 可用，你可以回放真实的流历史以获得更准确的结果。`--range` 参数指定回溯多久，isopolicy 会自动发现 Hubble Timescape 并消费其历史数据。下面的输出显示，拟定更新后的 Cilium Network Policy 会放行原先被拒绝的前往 cisco.com 的流，而原先被放行的前往 isovalent.com 的流量则会被拒绝：

```
./isopolicy simulate --include-ns default --sim-dir proposed/ --range 15m

🎭 Loading simulations...

  ◦ 💹 default/isopolicy-cnp-example updated

————————————————————————————————————————————————————————————————————————————————————————————————————
💦 Evaluating flows...

  > 117s   𐄂 L3_L4 [TCP] [32914] default/example (65323)                            → [  443] isovalent.com (2)                                          (                    )  
  < 117s   ✓ L3_L4 [TCP] [32914] default/example (65323)                            → [  443] cisco.com (16777218)                               (                    )  [default/isopolicy-cnp-example]


😱 Verdict changed for 1 flow(s). Examined (8) flow(s).

————————————————————————————————————————————————————————————————————————————————————————————————————
🩻 Simulation Results

  🏹 Egress Traffic

       SOURCE               DESTINATION          SRC-ID    DST-ID  PORT  PROTO  VERDICT  POLICIES                       REASON
    ————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
    +  default/example  ->  cisco.com             65323  16777218  443   TCP    allow    default/isopolicy-cnp-example  added: 65323->16777218 443[TCP]  
    -  default/example  ->  isovalent.com         65323  16777217  443   TCP    allow    default/isopolicy-cnp-example  deleted: 65323->16777217 443[TCP]
       default/example  ->  kube-system/coredns   65323     51148  53    UDP    allow    default/dns-visibility
```

有了流数据作为参照，我们就能正确预测一次变更对全部三个流量目标的影响，并用会受影响的示例流加以佐证。

{{< figure src="/images/posts/cncf/1347-safely-managing-cilium-network-policies-in-kubernetes-testing-and-simulation-techniques/03-simulate-modes.svg"
    caption="isopolicy simulate 的两种评估模式：离线只看控制面，加 --range 后回放历史流，直接指出裁决翻转。" >}}

这套模拟流程还可以延伸到其他若干场景。你可以拿它对着 sysdump 离线分析策略，评估拟定的 DNS 或其他 L7 规则会如何影响既有流量，甚至在引入第一条网络策略时就用它预览施行结果，然后再切到 default-deny 模式。

## 总结与后续

这篇文章讲了如何更安全地管理 Cilium 网络策略。我们探讨了两个主要的变更场景——应用第一条 default-deny 策略、以及编辑已有策略——并介绍了审计模式、default-deny 开关、L7 allow-all 骨架、以及用 isopolicy 做策略模拟等实用技术。用得恰当的话，这些方法能帮你在策略变更进入生产之前完成验证，降低流量中断的风险。

如果你想进一步探索 Cilium 策略设计与最佳实践，可以下载我们的免费资料：

- 📘 [Cilium Network Policy Deep Dive](https://isovalent.com/books/cilium-network-policy-deep-dive/)：一份构建、测试并加固高级 Cilium 策略的实践指南。
- 📗 [Kubernetes Network Policies Done the Right Way by Isovalent](https://isovalent.com/books/kubernetes-network-policies-done-the-right-way-by-isovalent/)：一本关于网络策略战略、验证与真实落地的分步电子书。
- 🎥 [加入我们的线上 webinar：Network Policies Done the Right Way](https://isovalent.com/events/2025-10-30-network-policy-webinar/)：看这些概念如何实际运作，学习如何用 Cilium 与 Isovalent Enterprise 在工作负载之间实现有效分段。

下一篇预告：在下一篇文章中，我们会看 isopolicy 的 Tune 能力——如何利用实时与历史 Hubble 流，自动为现有策略提出改进建议、删减冗余规则，并持续增强集群的安全态势。

---

## 总结

- **先理解施行模式的翻转语义**：`Default` 模式下「被选中即收紧」，所以第一条策略的下发就是一次 allow-all → deny-all 的硬切换；`Always` 则从创建起就拒绝；`Never` 完全关闭策略。
- **两种预演手段各有取舍**：端点级 audit mode 简单直接但需要逐端点开启、且不持久；策略级 `enableDefaultDeny: false` 更易批量管理、可按方向设置，但要注意多条策略叠加时 true 的优先级更高。
- **学会读 `policy_match_type`**：4 表示隐式 allow-all（说明 default-deny 被关了），6 表示审计模式生效，5 是显式 deny——这个字段是判断「为什么这条流被放行／拒绝」的唯一线索。
- **L7 策略要先用 allow-all 骨架垫一步**：DNS 用 `matchPattern: "*"`、HTTP 用空的 `http: [{}]`，先拿到七层可见性，再逐条收紧，避免第一次引入 L7 时切断既有连接。
- **isopolicy 解决的是「改完会怎样」**：离线模式只用控制面数据即可给出 ± 差异，`--range` 配合 Hubble Timescape 回放历史流则能直接指出哪条流的裁决会翻转。
- 一句话：网络策略的安全不在于写得对，而在于**每一次变更都有证据**。
