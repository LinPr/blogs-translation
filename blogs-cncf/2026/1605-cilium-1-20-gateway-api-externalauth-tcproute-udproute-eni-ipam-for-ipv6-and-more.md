# Cilium 1.20：Gateway API ExternalAuth、TCPRoute/UDPRoute、面向 IPv6 的 ENI IPAM 及更多

> 原文标题：Cilium 1.20: Gateway API ExternalAuth, TCPRoute/UDPRoute, ENI IPAM for IPv6, and more
> 原文链接：https://www.cncf.io/blog/2026/09/14/cilium-1-20-gateway-api-externalauth-tcproute-udproute-eni-ipam-for-ipv6-and-more/
> 发布日期：2026-09-14

---

## 核心要点

- Cilium 1.20 是 2026 年第二个大版本（继 1.19 之后），Gateway API 支持从 **v1.4 跳到 v1.6**，新增 ExternalAuth、CORS filter、ListenerSets、TCPRoute 与 UDPRoute。
- AWS **ENI IPAM 模式正式支持 IPv6**（beta），通过 Prefix Delegation 给节点 ENI 挂 **/80 前缀**，距离该需求首次提出已过去四年。
- 新增 **datapath plugins**（beta）：第三方以独立进程形式扩展 eBPF 数据面，无需 fork Cilium，插件崩溃也不会带崩 agent。
- `bpf.datapathMode=auto` 让混合内核集群自动在 netkit 与 veth 之间选择；`cilium-cni` 二进制从 **76MB 降到 16MB（-79%）**。
- 传统 Mutual Authentication 被标记为 deprecated，由 ztunnel（Beta）接替；`cluster` 与 `cluster-mesh` 的 policy map 条目大幅聚合。

## 导读

这是一篇版本发布说明，回答的是「1.20 里哪些改动会真正影响我的集群」。全文可以按三条主线读：Gateway API 从 HTTP 扩展到 L4 并补上外置认证，Cilium 从「一个网络插件」变成「云厂商可扩展的网络操作系统」，以及创新特性与上游 Kubernetes 标准（MCS-API、ClusterNetworkPolicy）的同步推进。文章里既有可直接抄的 YAML，也有几处需要注意的弃用与迁移路径——尤其是 BGP 命令行和 Mutual Authentication 的变化。

---

Cilium 1.20 终于发布了，这是继 [Cilium 1.19](https://isovalent.com/blog/post/cilium-119-ztunnel-transparent-encryption-multi-pool-ipam-goes-stable-ipv6-progress-and-more/) 之后 2026 年第二个 Cilium 开源大版本。这个版本里有三条主线：

- **Gateway API 变成一个覆盖面广得多的流量管理层。** Cilium 从 Gateway API v1.4 跳到 v1.6，新增 ExternalAuth、CORS filter、ListenerSets，以及面向非 HTTP 流量的 TCPRoute 和 UDPRoute。平台团队和安全团队可以用同一套 API 管理更多南北向流量，认证与授权在请求到达应用之前完成。如果你还在跑 Ingress NGINX，现在是让已经在跑的 CNI [把这块流量管理也接过去](https://isovalent.com/blog/post/navigating-the-ingress-nginx-archival-why-now-is-the-time-to-move-to-cilium/)的时候了。
- **Cilium 正在变成一个云厂商可以扩展的平台。** Cilium 已经是[超大规模云厂商与 neocloud 普遍采用的网络底座](https://isovalent.com/blog/post/cilium-neocloud-sovereign/)。由 Google 开发的 **datapath plugins** 让 Cilium 不再像一个封闭的网络设备，而更像一个*网络操作系统*：稳定的内核，云厂商可以用自己的 eBPF 程序扩展它，且独立于 Cilium 的发布节奏。
- **创新与标准化同步推进。** Cilium 继续用 [netkit](https://isovalent.com/blog/post/cilium-netkit-a-new-container-networking-paradigm-for-the-ai-era/) 这样的创新推动数据面，同时通过稳定的 MCS API 支持和 Kubernetes ClusterNetworkPolicy 与更大的 Kubernetes 生态靠得更近。当 Cilium 早期支持的能力——包括多集群服务和集群级策略——逐步成形为上游 Kubernetes API 时，Cilium 在自己的既有 CRD 之外也支持这些 API。用户在 Cilium 原生特性和可移植的 Kubernetes 资源之间有了选择。

感谢每一位让 Cilium 1.20 成为可能的贡献者、评审者和维护者，包括来自 Datadog、Google、Microsoft 以及 Cilium 社区中许多其他组织的工程师。

## 网络

### 支持 IPv6 的 ENI IPAM 模式

阻碍我们宣称 Cilium 在 IPv4 与 IPv6 之间功能对等的最后几个缺口之一，现在补上了。它甚至让 [*Cilium: Up and Running*](https://isovalent.com/books/cilium-up-and-running/) 第 4 章里的一个脚注变得多余——虽然书出版没多久一条注释就过时让我们有点遗憾，但我们很高兴 AWS 上的 ENI 模式终于支持 IPv6，距离[这个需求首次提出](https://github.com/cilium/cilium/issues/18405)已经过去四年。

先回顾一下。到目前为止，在 AWS ENI IPAM 模式（AWS 特有的、给 pod 分配真实 VPC 地址的模式）下运行 Cilium 只能在 IPv4 上进行。现在，作为 Cilium 1.20 的 beta 特性，ENI IPAM 也能分配和下发 IPv6 了。operator 通过 Prefix Delegation 给每个节点的 ENI 挂一个 IPv6 /80 前缀（我们在早前一篇讲[如何解决 Kubernetes IP 地址耗尽](https://isovalent.com/blog/post/overcoming-kubernetes-ip-address-exhaustion-with-cilium/#ipam-eni-mode-prefix-delegation-for-aws-eks)的博客里详细讲过），agent 从中给 pod 分配地址。

同时启用 ENI IPAM 和 IPv6：

```
ipam:
  mode: eni
eni:
  enabled: true
ipv6:
  enabled: true
```

EKS 上的 pod 随后以双栈启动，带有 VPC 内可路由的 IPv6 地址：

```
NAME                              IPS
dualstack-demo-7f8876746b-5xvnk   192.168.128.71,2a05:d01c:38d:4c02:909e::e771
dualstack-demo-7f8876746b-8lj6z   192.168.177.118,2a05:d01c:38d:4c00:1cf5::57d1
dualstack-demo-7f8876746b-p84p7   192.168.169.190,2a05:d01c:38d:4c00:1cf5::f7ea
```

AWS 控制台里的另一面是这样：一个 `/80 IPv6` 前缀被委派给某个 worker 节点的 ENI。上面第一个 pod 的 IPv6 地址就直接来自这个 `2a05:d01c:38d:4c02:909e::/80` 段。

感谢 Datadog 的同事——他们是多年来对 Cilium 贡献最大的组织之一——构建了 ENI IPv6 支持，终于把这个缺口补上。可以看这个[视频](https://www.youtube.com/watch?v=Sk1mhWmcVhE)快速了解。

如果想进一步了解这个特性，请查阅[文档](https://docs.cilium.io/en/v1.20/network/concepts/ipam/eni/#ipv6-usage)。

### [**自动数据面模式选择（netkit auto）**](https://isovalent.com/blog/post/cilium-1-20/#automatic-datapath-mode-selection-netkit-auto)

在我们[介绍 netkit 的那篇博客](https://isovalent.com/blog/post/cilium-netkit-a-new-container-networking-paradigm-for-the-ai-era/)里，我们把这个更新的 pod 网络设备称作「容器网络性能的最后一块边疆」。这个夸张说法你可以来质疑我们，但自它发布以来，[Meta 已经在数百万个容器上推广](https://archive.fosdem.org/2025/schedule/event/fosdem-2025-4045-an-introduction-to-netkit-the-bpf-programmable-network-device/)，而 [ByteDance 也在相似规模上部署](https://thenewstack.io/bytedance-to-network-a-million-containers-with-netkit/)，并报告测试中性能提升 10%。

netkit 的一句话版本是：它替代传统 veth pair 及其开销，把 pod 网络性能带到物理机级别的吞吐。

它最初在 Cilium 中发布时需要较新的内核（>= 6.8），所以在内核版本混杂的机群上，你要么全局放弃 netkit，要么按内核版本把节点切成不同的池并分别配置。

Cilium 1.20 新增 `bpf.datapathMode=auto`：每个 agent 在启动时探测自己的宿主，内核支持就用 netkit，不支持就安静地回退到 `veth`。这意味着在混合机群上你只需要配一个设置，netkit 在整个环境里的采用因此容易得多。你可以通过 `cilium-dbg` 状态和 `cilium_feature_datapath_config` 指标看到每个节点实际落在哪个模式：

```
$ cilium-dbg status | grep Device
Device Mode:             netkit [Configured: auto]
 
$ cilium-dbg metrics list | grep datapath_config
cilium_feature_datapath_config		configured_mode=auto operational_mode=netkit 1.000000
```

默认值仍然是 veth（也就是说你不主动启用就什么都不变），但我们认为 veth 的日子已经不多了。

更多信息见[文档](https://docs.cilium.io/en/v1.20/operations/performance/tuning/#netkit-device-mode)。

### **Datapath Plugins**

以前，如果想在项目已支持的范围之外扩展或观测 Cilium 的 eBPF 数据面，你只有两个硬选项：把改动推到上游，或者维护一个 fork。两者成本都很高，而且 fork 意味着每次 Cilium 升级都要搬一遍数据面补丁。

大多数最终用户只是用开箱即用的 Cilium，但一些云厂商——比如这个新特性的作者 Google——会维护自己的 Cilium fork，随之而来的是维护负担。

现在，Cilium 1.20 引入了 **datapath plugins**（beta）：第三方代码可以作为自己的插件来观测 Cilium 的 eBPF 数据面，插件以独立进程运行，由 Cilium 主动调用，既不打补丁也不 fork Cilium。由于插件是自己的镜像，它按自己的节奏构建、版本化和发布，可以独立于 Cilium 升级。又因为它是独立运行的，插件崩溃不会把 agent 一起带崩。这为专用可观测性、安全和网络扩展打开了一扇门，这些扩展可以独立于 Cilium 的发布周期交付和演进，无需 fork。

插件通过一个刻意保持很小的 `CiliumDatapathPlugin` 自定义资源向 Cilium 注册自己：

```
apiVersion: cilium.io/v2alpha1
kind: CiliumDatapathPlugin
metadata:
  name: example
spec:
  # Fail closed if Cilium cannot reach the plugin.
  attachmentPolicy: Always
  # Bump this to reinitialise the datapath for a new plugin release.
  version: 0.0.
```

感谢 [jrife](https://github.com/jrife) 贡献该特性。

如果想进一步了解这个特性，请查阅[文档](https://docs.cilium.io/en/v1.20/contributing/development/plugins/)。

### **按 pod 关闭源 IP 校验**

默认情况下 Cilium 强制源 IP 校验：一个 pod 只能发送源 IP 与自身地址匹配的报文。这阻止被攻陷或行为异常的 pod 伪造其他工作负载的地址。确实存在——虽然罕见——一些工作负载合法地需要用不同的源 IP 发包：例如 NAT 网关、防火墙以及其他设备型 pod（比如 VPN/Tailscale）。

到目前为止，源 IP 校验是一个集群级开关（`enable-source-ip-verification`，默认开启），没有按 pod 的粒度——所以想让一个工作负载使用外部源 IP，就意味着在整个集群关掉它，从而削弱所有地方的防欺骗能力。

Cilium 1.20 把它变成按 pod 的选择加入决策，并在两个层级上把关。第一层，集群管理员通过给命名空间打上 `config.cilium.io/delegate-source-ip-verification`: "true" 注解来允许该命名空间使用；只有在此之后，pod 属主才能给具体工作负载打上 `config.cilium.io/disable-source-ip-verification`: "true" 注解，让该工作负载退出源 IP 校验。两个注解都必须存在，因此命名空间属主无法自行悄悄关掉防欺骗，而其他所有地方的防护依然生效。这个特性解决了确有需要的工作负载的问题，但请务必用 Kubernetes RBAC 限制谁可以修改命名空间注解，以免不小心降低整体安全水位。

> 💡 **译注**：为什么是两级注解而不是一个开关？因为源 IP 校验本质上是一道**防横向移动**的防线：pod 只能以自己的身份发包，攻击者拿下容器后无法冒充别的服务去访问那些「只信任某 IP」的后端。把它按 pod 开放，风险并不在那些确实需要伪装源 IP 的 NAT/防火墙设备上，而在「谁能决定某个 pod 可以伪装」这件事上。把决定权拆成「命名空间管理员授权 + 工作负载属主启用」，等于强制留下两级书面授权记录；再加上 RBAC 限制谁能改命名空间注解，才不至于让这个开关变成后门。

如果想进一步了解这个特性，请查阅[文档](https://docs.cilium.io/en/v1.20/network/pod-annotations/#disable-source-ip-verification-for-a-pod)。

### **把 cluster-pool IPAM 迁移到 multi-pool IPAM**

Multi-pool IPAM 正在稳步成为 Cilium 中分配 pod IP 的首选方式。它不再从一个扁平的集群级地址段里取所有地址，而是把地址空间切成命名池，然后按你的意愿分配——按命名空间、按工作负载、按租户。在此之前比较困难的是从默认的 cluster scope 模式迁移过来。在此之前，如果你的集群已经跑在 cluster-scope IPAM 上，切换到 multi-pool 意味着新起一个集群再把工作负载迁移过去，这在运行中的平台上没人愿意做。

Cilium 1.20 增加了原地迁移路径。通过 operator 选项 `enable-cluster-pool-to-multi-pool-migration`，你可以把现有集群从 `cluster-pool` 切到 `multi-pool`，不用重建、不用重新分配 IP。更多信息见[迁移文档](https://docs.cilium.io/en/v1.20/network/concepts/ipam/cluster-pool-to-multi-pool/)。

### **流量分布 PreferSameZone / PreferSameNode**

[Service Traffic Distribution](https://isovalent.com/blog/post/cilium-1-16/#service-traffic-distribution) 在 Cilium 1.16 引入，后来成为让 Service 流量靠近客户端的首选方法，取代更早的 topology-aware hints。正如 Dean 在这篇[出色文章](https://isovalent.com/blog/post/multi-az-by-default-local-by-design-cutting-cross-zone-traffic-with-cilium/)里讲的，Service Traffic Distribution 让用户可以降低延迟并避免跨可用区的数据传输费用。

到目前为止，Cilium 只支持 `PreferClose` 一个值，表示倾向于把流量路由到与客户端拓扑接近的 endpoint。

在 Cilium 1.20 中，Cilium 遵循上游 Kubernetes `trafficDistribution` 规范的最新变更，现在支持两个更新的值。`PreferSameZone` 在客户端所在可用区有健康后端时把流量保留在该区，`PreferSameNode` 则优先选择同一节点上的后端。

```
apiVersion: v1
kind: Service
metadata:
  name: frontend
spec:
  trafficDistribution: PreferSameZone
  selector:
    app: frontend
  ports:
    - protocol: TCP
      port: 80
      targetPort: 80
  type: ClusterIP
```

当本地没有健康后端时，这两个值都会优雅地回退到集群其余后端，所以你既得到本地性收益，又不必拿可用性去换。因为这用的是标准 Kubernetes 字段而不是 Cilium 专有注解，同一个 Service spec 在所有符合规范的实现上行为一致。

关于 service traffic distribution 的更多信息，请查阅[Kubernetes 官方文档](https://kubernetes.io/docs/concepts/services-networking/service/#traffic-distribution)。

### **Maglev 后端的 EndpointSlice 权重**

自 [Cilium 1.10](https://cilium.io/blog/2020/11/10/cilium-19/) 起，Cilium 就支持 Maglev 作为负载均衡哈希机制。Maglev 起源于 [Google](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/44824.pdf)，以日本磁悬浮列车命名，提供一致性哈希以最小化节点或后端变更时的扰动（关于 Maglev 和其他性能优化特性的更多信息见 [Cilium Up and Running](https://isovalent.com/books/cilium-up-and-running/) 第 8 章）。

在之前的版本里，没有办法给某个 Service 的部分后端分配比其它后端更大的 Maglev 流量份额，也没有办法优雅地下线一组后端。流量在所有可用后端之间平均分配。

现在，Cilium 1.20 直接从 EndpointSlice 上读取 `service.cilium.io/weight` 注解。权重作用于该 slice 里的每个后端，有效值从 0 到 65535（注意权重是相对的，所以不必加总到 100）。这直接针对由多个手工管理的 EndpointSlice 支撑的无 selector Service——每个 slice 可以带不同权重：像两个 slice 按 70/30 加权切分这样的经典场景，变成两行注解改动。

```
apiVersion: v1
kind: Service
metadata:
  name: example-service
  annotations:
    service.cilium.io/lb-algorithm: maglev
spec:
  type: ClusterIP
  ports:
    - name: http
      port: 8080
      protocol: TCP
      targetPort: 8080
  # no selector: endpoints come from the manual EndpointSlices below
---
apiVersion: discovery.k8s.io/v1
kind: EndpointSlice
metadata:
  name: example-service-1
  labels:
    kubernetes.io/service-name: example-service
  annotations:
    service.cilium.io/weight: "70"     # applies to every backend in this slice
addressType: IPv4
ports:
  - name: http
    protocol: TCP
    port: 8080
endpoints:
  - addresses: ["10.0.0.11"]
  - addresses: ["10.0.0.12"]
---
apiVersion: discovery.k8s.io/v1
kind: EndpointSlice
metadata:
  name: example-service-2
  labels:
    kubernetes.io/service-name: example-service
  annotations:
    service.cilium.io/weight: "30"     # set to "0" to drain these backends
addressType: IPv4
ports:
  - name: http
    protocol: TCP
    port: 8080
endpoints:
  - addresses: ["10.0.0.21"]
  - addresses: ["10.0.0.22"]
```

特殊情形是权重 0。它不是移除后端，而是把这些后端标记为维护中：已有连接继续工作，但这些后端会离开 Maglev 查找表，因此不会有新连接被导向它们。这给你一个干净的、保留连接的排空过程——正是把一组后端撤出轮转做维护时想要的。非法值会被忽略并回退到默认行为，所以一个拼写错误永远不会让 Service 挂掉。

### [**Gateway API**](https://isovalent.com/blog/post/cilium-1-20/#gateway-api)

Cilium 1.19 引入了对 Gateway API v1.4 的支持。Cilium 1.20 从 v1.4 走到 v1.6，并实现了这几次发布中毕业的若干能力。

从 v1.5 起，TLSRoute（Cilium 在 [1.14](https://isovalent.com/blog/post/cilium-release-114/#gateway-api-improvements) 就引入的特性）、HTTPRoute 的 CORS filter 和 ListenerSets 都进入 Standard 通道并正式可用，Gateway（以及 HTTPRoute）级别的认证作为实验特性落地。从 v1.6 起，TCPRoute 和 UDPRoute 也毕业进入 Standard。

Gateway API 持续是一个活跃的项目。它加速演进对任何考虑从 Ingress——以及它最流行的实现 Ingress NGINX——迁移出来的人都是好事，而 Cilium 一直跟得上它的节奏。

### **Gateway API ExternalAuth filter**

Cilium 的安全特性一直很突出。网格内与跨网格集群的内置流量加密、用于[集群分段](https://isovalent.com/blog/post/network-segmentation-spectrum/)的网络策略、双向 TLS（现在通过 ztunnel 提供，后面会讲）构成了一套有说服力的安全能力。但在南北向边界上还留着一个缺口：对从外部进来的用户、脚本和 agent 做认证，此前不容易原生完成，需要定制 Cilium 内置的 Envoy 代理。

Cilium 1.20 补上了这个缺口，支持 Gateway API 中的 ExternalAuth filter（[GEP-1494](https://gateway-api.sigs.k8s.io/geps/gep-1494/)）。

思路很简单。你把 filter 挂到 HTTPRoute 上，对每个匹配的请求，gateway 会在转发任何流量之前先向外置授权服务确认。如果调用方还没认证，授权服务会先把它送进认证流程——浏览器里的人类会收到 `302` 重定向到登录页，而没有携带有效凭证的请求会收到 `401 / 403`。只有当调用方完成认证、授权服务返回 `200 OK` 之后，gateway 才把请求转发给你的后端。在这个过程中，授权服务还可以注入身份相关的 header（调用方是谁、属于哪些组），这样你的应用做最终授权判断，而完全不需要接触密码或 token。

这个特性适用于同一个 gateway 上差异极大的调用方。浏览器里打开 dashboard 的人被重定向到 SSO 提供方（比如 [Authelia](https://www.authelia.com/) 或 [Duo](https://duo.com/)），带着 session cookie 回来。CI 任务或脚本出示 JWT，由 [oauth2-proxy](https://oauth2-proxy.github.io/oauth2-proxy/) 向身份提供方（比如 [Keycloak](https://www.keycloak.org/)、[Duo](https://duo.com/) 或 [Okta](https://www.okta.com/)）校验。而通过 MCP 通信的 AI agent 用服务账号客户端认证，完全没有交互式登录。

filter 直接挂在 `HTTPRoute` 上：

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: hr-dashboard
spec:
  parentRefs:
    - name: acme-gateway
  rules:
    - matches:
        - path:
            type: PathPrefix
            value: /
      filters:
        - type: ExternalAuth
          externalAuth:
            protocol: HTTP
            backendRef:
              name: authelia
              port: 80
            http:
              path: /api/authz/ext-authz
              allowedHeaders:
                - cookie
              allowedResponseHeaders:
                - Remote-User
                - Remote-Email
                - Remote-Name
                - Remote-Groups
      backendRefs:
        - name: hr-dashboard
          port: 8080
```

授权服务的响应决定 gateway 的行为：

- `200`：把请求转发到后端。
- `302`：重定向调用方，例如重定向到 SSO 登录页。
- `401 或 403`：在 gateway 处阻断请求。

{{< figure src="/images/posts/cncf/1605-cilium-1-20-gateway-api-externalauth-tcproute-udproute-eni-ipam-for-ipv6-and-more/01-externalauth-flow.svg"
    caption="ExternalAuth 的请求路径：客户端先到 gateway，gateway 向外部授权服务发子请求；只有拿到 200 OK 才转发到后端，并把身份 header 一并带上。" >}}

关键在中间那次「子请求」：gateway 把原始请求的 header（你可以用 `allowedHeaders` 限定只转发哪些，例如 `cookie`）交给授权服务，再把授权服务返回的身份 header 一并带给后端。这样认证与授权就完整地发生在应用之前。

如果想了解更多，可以看我们的 External Auth 实验环境！

### **Gateway API TCPRoute 与 UDPRoute 支持**

自 Gateway API 随 1.13 发布进入 Cilium 以来，Cilium 一直与每个 Gateway API 版本同步，陆续加入 TLS 终止、[TLS Passthrough](https://isovalent.com/blog/post/cilium-release-114/#gateway-api-improvements)、[GRPCRoute](https://isovalent.com/blog/post/cilium-1-15/#grpc-routing)、[GAMMA](https://isovalent.com/blog/post/cilium-1-16/#gateway-api-gamma-support)（面向东西向场景）等大量特性。

Cilium 1.20 延续这条路线。在上面提到的 ExternalAuth 之外，Cilium 的 Gateway API 支持还有一个大补充：**TCPRoute** 和 **UDPRoute**。在这个版本之前，要暴露一个纯 TCP 或 UDP 服务（数据库、DNS 服务器、游戏服务器），你得跳出 Gateway API 模型、退回裸的 LoadBalancer 或 NodePort Service。有了 TCPRoute 和 UDPRoute，你现在可以用同一套已经在用于 HTTP 或 gRPC 的 Gateway API 来管理 L4 服务。

UDPRoute 适合 DNS、VoIP、游戏、流媒体、IoT 和遥测这类应用（[GEP-2645](https://gateway-api.sigs.k8s.io/geps/gep-2645/)），TCPRoute 则适合数据库、消息中间件、邮件协议等基于 TCP 的服务（[GEP-2644](https://gateway-api.sigs.k8s.io/geps/gep-2644/)）。

你可以把 HTTP、TCP 和 UDP 路由挂到同一个共享 Gateway 上：

```
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: demo-gateway
  namespace: default
spec:
  gatewayClassName: cilium
  listeners:
    - name: web
      protocol: HTTP
      port: 80
      allowedRoutes:
        kinds:
          - kind: HTTPRoute
    - name: mongo
      protocol: TCP
      port: 27017
      allowedRoutes:
        kinds:
          - kind: TCPRoute
    - name: dns
      protocol: UDP
      port: 53
      allowedRoutes:
        kinds:
          - kind: UDPRoute
```

在这个例子里，一个 HTTPRoute 服务于 Dean 的 [eBee Pac-Man 应用](https://github.com/saintdle/pacman-for-k8s)，一个 TCPRoute 连接到保存高分记录的 MongoDB 数据库，一个 UDPRoute 把 DNS 查询送到 CoreDNS：

```
apiVersion: gateway.networking.k8s.io/v1
kind: TCPRoute
metadata:
  name: mongo
  namespace: default
spec:
  parentRefs:
    - name: demo-gateway
      sectionName: mongo
  rules:
    - backendRefs:
        - name: pacman-mongo
          port: 27017
---
apiVersion: gateway.networking.k8s.io/v1
kind: UDPRoute
metadata:
  name: dns
  namespace: default
spec:
  parentRefs:
    - name: demo-gateway
      sectionName: dns
  rules:
    - backendRefs:
        - name: coredns
          port: 53
```

每个后端都通过同一个 Gateway 地址（`172.18.255.200`）的各自端口可达。通过 HTTPRoute 打一局 eBee Pac-Man 之后，分数落进 MongoDB，可以通过 TCPRoute 读回来：

```
$ mongosh mongodb://172.18.255.200:27017/pacman --quiet \
    --eval 'db.highscore.find({}, {_id:0, name:1, score:1, level:1}).sort({score:-1})'
[ { name: 'Nico', score: 400, level: 1 } ]
```

CoreDNS 通过 UDPRoute 可用：

```
$ dig @172.18.255.200 -p 53 ebeepacman.cilium.rocks
 
; <<>> DiG 9.20.23 <<>> @172.18.255.200 -p 53 ebeepacman.cilium.rocks
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 15177
;; flags: qr aa rd; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 1
 
;; QUESTION SECTION:
;ebeepacman.cilium.rocks.       IN      A
 
;; ANSWER SECTION:
ebeepacman.cilium.rocks. 3600   IN      A       192.0.2.42
 
;; Query time: 1 msec
;; SERVER: 172.18.255.200#53(172.18.255.200) (UDP)
```

感谢外部贡献者 [eminaktas](https://github.com/eminaktas) 落地了这个长期存在的需求。

### **Gateway API ListenerSets**

共享 Gateway 带来一个别扭的归属问题：平台团队控制 Gateway 对象，但应用团队拥有它背后的 endpoint。因此新增一个 hostname 或端口，需要某个拥有该中心资源写权限的人来改动，这在多租户集群里可能成为瓶颈。没有委派机制，这就有重演 Ingress API 集中式配置问题的风险——而那正是 Gateway API 当初要解决的局限之一。

Cilium 1.20 实现了 **Gateway API ListenerSets**，允许应用团队从自己的命名空间挂载并管理额外的 Listener。这些 Listener 共享父 Gateway 的地址与基础设施，而平台团队保留 Gateway 的所有权，并控制哪些命名空间可以扩展它。结果是一个干净的委派模型：按命名空间归属，并且对挂载的路由做正确的 hostname 过滤。

下面的 manifest 展示了这种委派的实际效果：一个平台方拥有的 Gateway 授权一个带标签的应用命名空间添加自己的 Listener，而该命名空间里的 HTTPRoute 直接挂到被委派的 Listener 上。

```
---
apiVersion: v1
kind: Namespace
metadata:
  name: listenerset-demo
  labels:
    gateway-access: "true"
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: shared-gateway
  namespace: default
spec:
  gatewayClassName: cilium
  allowedListeners:
    namespaces:
      from: Selector
      selector:
        matchLabels:
          gateway-access: "true"
  listeners:
  - name: base-http
    protocol: HTTP
    port: 8081
---
apiVersion: gateway.networking.k8s.io/v1
kind: ListenerSet
metadata:
  name: delegated-listeners
  namespace: listenerset-demo
spec:
  parentRef:
    name: shared-gateway
    namespace: default
  listeners:
  - name: echo
    hostname: echo.example.com
    protocol: HTTP
    port: 80
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: echo
  namespace: listenerset-demo
spec:
  parentRefs:
  - group: gateway.networking.k8s.io
    kind: ListenerSet
    name: delegated-listeners
    sectionName: echo
  hostnames:
  - echo.example.com
  rules:
  - backendRefs:
    - name: echo-1
      port: 8080
```

关于 ListenerSet 的更多细节，请查阅[文档](https://docs.cilium.io/en/latest/network/servicemesh/gateway-api/listenerset/)。

### **更多 Gateway API 改进**

除了从 Gateway API v1.4 到 v1.6 的迁移，Cilium 1.20 还补上了 HTTP 流量处理中若干较小但有用的缺口。

Cilium 现在原生支持 Gateway API 的 CORS filter。你可以直接在路由上声明允许的 origin、method 和 header、暴露的响应 header、凭证处理以及缓存时长。

```
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: echo-cors
  namespace: default
spec:
  parentRefs:
    - name: cors-gateway
  rules:
    - filters:
        - type: CORS
          cors:
            allowOrigins:
              - "https://www.foo.com"
              - "https://*.bar.com"
            allowMethods:
              - GET
              - OPTIONS
            allowHeaders:
              - "x-custom-header"
            exposeHeaders:
              - "x-response-header"
            allowCredentials: true
            maxAge: 3600
      backendRefs:
        - name: echo-1
          port: 8080
```

重定向处理也更完整了。除了我们在「[用 Cilium Gateway API 做 Redirect、Rewrite 和 Mirror HTTP](https://isovalent.com/blog/post/alter-http-traffic-with-cilium-gateway-api/)」深入教程里讲过的 301 和 302 重定向码，Cilium 现在正式支持并测试可选的重定向码 303、307 和 308。这让用户能更精确地控制重定向是临时还是永久，以及原始的 HTTP method 与 body 是否应被保留。你可以在 [Advanced Gateway API Use Cases 实验](https://isovalent.com/labs/advanced-gateway-api-use-cases/)里试试重定向。

最后，CiliumGatewayClassConfig 现在可以控制 HTTP Server 的响应 header。它的 `OVERWRITE`、`APPEND_IF_ABSENT` 和 `PASS_THROUGH` 模式让运维者可以替换该 header、仅在后端未提供时添加，或保留后端的值。这对于应用一致的值或避免暴露后端实现细节很有用。

## 安全

### **ztunnel：无 sidecar 的 mTLS 服务网格**

Cilium 1.19 引入了 [ztunnel](https://isovalent.com/blog/post/cilium-119-ztunnel-transparent-encryption-multi-pool-ipam-goes-stable-ipv6-progress-and-more/#connectivity)，这是一个专门构建的、每节点的代理，为 pod 到 pod 流量带来无 sidecar 的双向 TLS，Cilium 1.20 继续推进这项工作。

更长远的方向是让 ztunnel 取代 Cilium 原有的双向认证特性——该特性自 1.14 起处于 Beta。那个特性有意把认证与加密分离。Cilium agent 通过带外的 mTLS 握手来认证每一对新的身份，而 Cilium 既有的 IPsec 或 WireGuard 透明加密负责保护工作负载流量。这让双向认证得以建立在 Cilium 已提供的加密能力之上。这个设计的一个后果是，在认证握手完成之前第一个包可能被丢弃。此外，由于透明加密作用于节点之间，同一节点上 pod 之间的流量并未加密。

ztunnel 采取不同的方式，在流量路径上同时提供认证与加密。一旦你通过打上 `io.cilium/mtls-enabled=true` 标签把命名空间纳入，ztunnel 会挂起每一个新连接，先通过 HBONE（HTTP-Based Overlay Network Environment）隧道用 TLS 1.3 建立 mTLS 会话。这避免了首包丢弃，并加密了已纳入的 pod 之间所有受支持的 TCP 流——包括运行在同一节点上的 pod。

ztunnel 仍处于 Beta，但 Cilium 1.20 提升了它的运维就绪度。证书颁发机构现在可配置：默认的 `internal` 模式让 ztunnel mTLS 不依赖 SPIRE 即可运行，而 `spire` 模式使用 SPIFFE 工作负载身份，由 SPIRE 为那些想要 CNCF 毕业项目 SPIFFE 与 SPIRE 身份栈的团队签发和轮换证书。此外还有新的用于纳入状态与连接健康状况的 Prometheus 指标。下面这个看板把这些指标与 Kubernetes 工作负载数据结合起来，展示受保护的工作负载、纳入活动、失败情况以及每个节点 ztunnel 的连接状态。

这些改进延续了 Microsoft 与 Isovalent 的联合工程投入，并建立在上游 ztunnel 项目之上——后者最初是为 Istio 的 ambient mesh 创建的。

随着 ztunnel 成熟，它正成为原有双向认证特性明确的继任者。在 Cilium 1.20 中，维护者把旧的 Mutual Authentication 标记为 deprecated，并计划在后续版本中移除。

> 💡 **译注**：为什么 ztunnel 能解决「首包丢弃」这个老问题？关键在于认证发生的位置。旧方案里认证是带外握手，数据面和握手是两条独立的路径，所以在握手完成前到达的包没有可用的身份上下文，只能丢弃。ztunnel 是在连接建立时同步完成 mTLS 握手——连接没建立起来，就没有包要处理，所以不存在「包先到、身份后到」的窗口。代价是每个连接多一次握手往返，以及必须由 ztunnel 全程代理连接（而不是像 IPsec 那样在节点间加密后透传）。

Cilium 中的 ztunnel 支持目前仍处于 Beta。在生产环境推出之前，请务必查阅文档了解当前的[限制](https://docs.cilium.io/en/v1.20/security/network/encryption-ztunnel/#limitations)与配置指引。更多信息见这篇[博客](https://cilium.io/blog/2026/03/23/native-mtls-cilium/)以及 [Cilium 1.19 发布博客中的 ztunnel 介绍](https://isovalent.com/blog/post/cilium-119-ztunnel-transparent-encryption-multi-pool-ipam-goes-stable-ipv6-progress-and-more/#introducing-support-for-ztunnel)。

### **支持 Kubernetes ClusterNetworkPolicy（KCNP）**

Kubernetes NetworkPolicy（KNP）是命名空间级且叠加生效的：它由应用团队编写，集群管理员没有原生方式设置一条集群级生效、或优先于命名空间属主所写内容的规则。上游 [network-policy-api 子组](https://network-policy-api.sigs.k8s.io/)一直在努力填补这个缺口，其最新迭代把早前的 AdminNetworkPolicy 和 BaselineAdminNetworkPolicy 合并成单一的 ClusterNetworkPolicy。

Cilium 1.20 实现了 ClusterNetworkPolicy。它是集群级且分层的：**Admin** 层优先于命名空间级 NetworkPolicy，**Baseline** 层作为默认值可被命名空间级策略覆盖。

一条策略选中一个 subject（按命名空间或 pod）、设置优先级，并列出 action 为 `Accept`、`Deny` 或 `Pass` 的 ingress/egress 规则。这些选择器除了 `matchLabels` 还接受 `matchExpressions`，所以你可以用 In、NotIn 和 Exists 这类集合式规则来指定一批命名空间或 pod。这让平台团队得到了他们想要的护栏：强制一条集群级基线，或者硬性拒绝某些任何命名空间都无法重开的流量。

例如，一条 Admin 层策略可以拒绝所选命名空间的所有 ingress：

```
apiVersion: policy.networking.k8s.io/v1alpha2
kind: ClusterNetworkPolicy
metadata:
  name: deny-to-server
spec:
  tier: Admin
  priority: 10
  subject:
    namespaces:
      matchLabels:
        kubernetes.io/metadata.name: kcnp-server
  ingress:
    - name: deny-all
      action: Deny
      from:
        - namespaces: {}
```

对于更愿意使用 KNP、KCNP 这类上游 API、而不是 Cilium 专有的 Cilium Network Policies 和 ClusterWide Cilium Network Policies 的用户，这是分段工具箱里一个受欢迎的补充。

如果想进一步了解这个特性，请查阅[文档](https://docs.cilium.io/en/latest/network/kubernetes/policy/#kubernetes-clusternetworkpolicy)。

### **新的 cluster-mesh 策略 entity 与 policy map 聚合**

在以前的 Cilium 版本中，要在 Cilium Network Policy 里允许「来自我 Cluster Mesh 中任何地方」的流量，要么按名字枚举远端集群，要么退回到跨网格的标签选择器，因为 `cluster` entity 只覆盖本地集群。这样的策略写起来冗长、集群增减时容易出错，而且在规模上很贵——每个远端身份都占用自己的一条 BPF policy map 条目。

现在，Cilium 1.20 增加了一个 cluster-mesh 策略 entity，用一个词就能选中每一个网格内集群的每一个 endpoint。你写一次 `fromEntities: cluster-mesh`，它就会在集群加入或离开网格时持续匹配。在底层，`cluster` 和 `cluster-mesh` 现在都把身份聚合进远更少的 policy map 条目，所以跨网格规则同时也是规模下更便宜的那一条。

策略就是这么简单，用上新 entity：

```
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: backend-ingress
spec:
  endpointSelector:
    matchLabels:
      app: backend
  ingress:
    - fromEntities:
        - cluster-mesh
```

下面的示意图说明了这些变化：

{{< figure src="/images/posts/cncf/1605-cilium-1-20-gateway-api-externalauth-tcproute-udproute-eni-ipam-for-ipv6-and-more/02-policy-map-aggregation.svg"
    caption="policy map 占用对比：1.19 把宽泛 entity 展开成每个身份一条条目，1.20 改为插入单条聚合通配条目，verdict 不变而占用大幅下降。" >}}

如果想进一步了解这个特性，请查阅[文档](https://docs.cilium.io/en/v1.20/security/policy/layer3/#entities-based)。

### **Hubble 为 audit verdict 关联策略**

以前，当一个 flow 被默认拒绝（没有任何策略匹配它）而丢弃，或在 Policy Audit Mode 下被记录时，Hubble 会显示丢弃，但策略相关字段是空的。你能看到某个 flow 被拒绝，但看不到是哪条策略——或者缺少策略——导致的。这个缺口让 audit mode 变得更难信任：audit mode 的全部意义就是在落地执行之前预览某条策略会阻断什么，但 verdict 并不告诉你什么会捕获这个 flow。

现在，在 Cilium 1.20 中，Hubble 会为 audit verdict 关联策略信息。Audit flow（`Verdict_AUDIT`）会填充 `ingress_allowed_by / egress_allowed_by` 以及 `ingress_denied_by / egress_denied_by` 字段，因此你可以在打开强制之前确切看到什么会拒绝这个 flow。

例如，给定这条 ingress deny 策略：

```
# Explicitly deny alliance ships to the deathstar.
apiVersion: "cilium.io/v2"
kind: CiliumNetworkPolicy
metadata:
  name: "deny-alliance"
spec:
  endpointSelector:
    matchLabels: {class: deathstar}
  ingressDeny:
    - fromEndpoints:
        - matchLabels: {org: alliance}
```

当带 alliance 标签的 xwing 尝试 curl deathstar 时，一条 audit 后的 flow 现在会点名那条本该在 ingress 上拒绝它的策略：

```
$ hubble observe --type policy-verdict --verdict AUDIT 
--print-policy-names
Jul 15 10:11:40.451: default/xwing:40218 (ID:41050) -> 
default/deathstar:80 (ID:11009) \
  policy-verdict:L3-Only INGRESS AUDITED BY deny-alliance (CiliumNetworkPolicy) (TCP Flags: SYN)
```

下面是一个在 egress 上被允许的包的关联 flow 日志示例，附对应网络策略：

```
apiVersion: "cilium.io/v2"
kind: CiliumNetworkPolicy
metadata:
  name: "xwing-egress"
spec:
  endpointSelector:
    matchLabels: {org: alliance, class: xwing}
  egress:
    - toEndpoints:
        - matchLabels: {class: deathstar}
      toPorts:
        - ports: [{port: "80", protocol: TCP}]
    - toEndpoints:
        - matchLabels:
            io.kubernetes.pod.namespace: kube-system
            k8s-app: kube-dns
      toPorts:
        - ports: [{port: "53", protocol: UDP}]
```

```
$ hubble observe --type policy-verdict --verdict FORWARDED 
--print-policy-names
  Jul 15 10:11:40.449: default/xwing:40218 (ID:41050) -> 
default/deathstar:80 (ID:11009) \
    policy-verdict:L3-L4 EGRESS ALLOWED BY xwing-egress
 (CiliumNetworkPolicy) (TCP Flags: SYN)
```

感谢 [Rajneesh180](https://github.com/Rajneesh180) 的贡献。

## Day 2 运维与规模

### **MCS-API 在 ClusterMesh 中达到稳定支持**

[Cilium Cluster Mesh](https://www.youtube.com/watch?v=4bJkk7ghx7A) 提供跨集群的服务发现与负载均衡，默认最多支持 255 个集群，并内置网络策略（如前文所述）、可观测性和服务亲和性支持。

虽然 Cluster Mesh 是 Cilium 很受欢迎的特性，但它与 Cilium 紧耦合，不可移植、也不厂商中立。Kubernetes SIG 多集群工作组推动了可移植、厂商中立的 [Multi-Cluster Services API](https://multicluster.sigs.k8s.io/concepts/multicluster-services-api/) 标准的制定。Cilium 在几个版本前引入了 beta 的 MCS-API 支持，而在 1.20 中把它提升到稳定支持级别。

MCS-API 提供了让一个 Service 跨多个集群可被发现的标准方式。设想一个应用运行在两个集群里，分别叫 site-a 和 site-b，位于 default 命名空间一个名为 web 的 Service 之后。正常情况下，每个 Service 只在自己的集群内可见。要让 web 在整个网格中可用，你在两个集群里各创建一个同名同命名空间的 `ServiceExport`。这是应用团队唯一需要额外管理的资源。

```
apiVersion: multicluster.x-k8s.io/v1beta1
kind: ServiceExport
metadata:
  name: web
  namespace: default
```

随后 Cilium 把导出的 Service 及其后端合并成一个多集群 Service。任何已连接集群里的工作负载都可以通过标准 MCS-API DNS 名 `web.default.svc.clusterset.local` 访问它。因为这个命名约定和 `ServiceExport` 资源都是 Kubernetes MCS-API 的一部分，同一套应用 manifest 可以用于任何符合规范的实现。

在底层，Cilium operator 创建对应的 `ServiceImport`、分配 clusterset 虚拟 IP，并协调用于跨网格连接后端的派生 Kubernetes Service。Cilium 1.20 把这个实现迁移到 `multicluster.x-k8s.io/v1beta1` CRD，并自动安装所需的 CRD。

当然，Cilium Global Services 依然可用，但你现在还多了一个稳定的、受支持的跨集群服务发现替代方案，它使用可移植的标准 Kubernetes API。

感谢 Ledger 的 [Arthur Outhenin-Chalandre (@MrFreezeex)](https://github.com/MrFreezeex)，他同时编写了[迁移到 v1beta1 API](https://github.com/cilium/cilium/pull/45404) 和[把 Cilium 的 MCS-API 支持提升到稳定](https://github.com/cilium/cilium/pull/46953)这两项工作。

如果想进一步了解这个特性，请查阅[文档](https://docs.cilium.io/en/v1.20/network/clustermesh/mcsapi/)。

### **把 cilium-cni 二进制缩小 80%**

每个 Cilium agent 都会带上 `cilium-cni` 插件，默认安装到节点的 `/opt/cni/bin/cilium-cni`，kubelet 调用它来给每个 pod 接线。随着时间推移，原本很小的二进制越长越大：CNI 插件通过 Go import 拉进了 agent 代码库的大块内容，到 1.19 时已达 76 MB。在 1.20 中，插件不再导入它从不需要的包，同一个二进制变成 16 MB，缩减 79%。

```
# In a 1.19 cluster
root@cilium-119-worker:/# ls -la /opt/cni/bin/cilium-cni
-rwxr-xr-x 1 root root 76625528 Jun 16 12:06 /opt/cni/bin/cilium-cni
# In a 1.20 cluster
root@cilium-120-worker:/# ls -la /opt/cni/bin/cilium-cni
-rwxr-xr-x 1 root root 16210104 Jul 17 08:59 /opt/cni/bin/cilium-cni
```

每个节点上更小的二进制意味着要拉取的镜像层更小，每次 CNI 安装要拷贝的东西也更少。

### **remote-node / world 策略身份聚合**

在以前的 Cilium 版本中，选中类似 world 或 `remote-node` 这种宽泛 entity 的策略，在底层会展开成 BPF policy map 里每个匹配身份一条条目。在大型或网格密集的集群上，一条规则就可能意味着上千条条目，最坏情况下 policy map 会被填满。

现在，Cilium 1.20 给 policy map 引入了一种新的通配符，专门用于这些语义分组。选中 world 或 remote-node 现在会插入单条聚合通配条目，而不是每个匹配身份一条，数据面做一次额外的通配查找来匹配。verdict 完全一致，但占用从上千条条目坍缩到寥寥几条，所以随着集群和网格增长，策略执行依然便宜。

### **BGP 工具改进**

Cilium 的 BGP 支持常用于自管理 Kubernetes 集群，与既有的网络 fabric 互联。Cilium BGP 依赖 [GoBGP](https://github.com/osrg/gobgp) 平台，这是一个健壮成熟的 Go 语言 BGP 实现。在以前的版本里，从 agent 侧调试 Cilium BGP 会话有时很有挑战：agent 上的 BGP 命令输出有限，也无法看到哪些路由策略实际上被应用到了 speaker 上。

Cilium 1.20 改进了 agent 上的 BGP 工具，现在通过 Cilium agent 内部的 [hive-shell](https://docs.cilium.io/en/latest/cmdref/cilium-dbg_shell/) 暴露（`cilium-dbg shell -- bgp/...`）。一个全新的 `bgp/route-policies` 命令展示 Cilium 实际编程进 GoBGP 的路由策略——这是以前完全无法检查的内容。

```
$ cilium-dbg shell -- bgp/route-policies
Instance   Policy Name       Type     Statement Name   Match Peers   Match Families   Match Prefixes (Min..Max Len)   RIB Action
64513      allow-local       import   accept-local                                                                    accept
           peer-frr-export   export   PodCIDR-ipv4     172.18.0.5                     10.0.0.0/24 (24..24)             accept
```

此外，`bgp/peers` 增加了 `--format` 选项（table、JSON 或 detailed），提供每个 peer 的定时器、协商能力和 `graceful-restart` 状态的详细视图。

```
$ cilium-dbg shell -- bgp/peers --format detailed
Instance: 64513
  Peer: frr
    Address: 172.18.0.5
    PeerAsn: 64512
    LocalAsn: 64513
    Session State: established
    Uptime: 12m10s
    Address Families:
      ipv4/unicast:
        Received Routes: 0
        Advertised Routes: 1
    Timers:
      Hold Time:      { Configured: 1m30s, Applied: 1m30s }
      Keep Alive Time:{ Configured: 30s,   Applied: 30s }
    Local Capabilities:  multiprotocol (ipv4-unicast), route-refresh, extended-message, 4-octet-as
    Remote Capabilities: multiprotocol (ipv4-unicast), route-refresh, extended-message
```

需要提醒的一点：`on-agent cilium-dbg bgp` 子命令和本地 `REST BGP API` 在 1.20 中已弃用。请迁移到 hive-shell 的对应命令——`cilium-dbg shell` 下的 `bgp/peers`、`bgp/routes`、`bgp/route-policies`。面向用户的 `cilium bgp` CLI 没有变化。

## 结语

Cilium 1.20 是一个持续在代码之外成长的社区的产物。[Asana](https://www.youtube.com/watch?v=mxjiSCnrb3c)、[Etraveli](https://www.youtube.com/watch?v=KWS-NaZd62M&list=PLDg_GiBbAx-mSQHa1y9Z9sjBYUmG2FBCZ&index=7)、[Michelin](https://www.cncf.io/case-studies/michelin-2/)、[OpenAI](https://isovalent.com/blog/post/openai-isovalent-networking-kubernetes-case-study/)、[Suse](https://www.youtube.com/watch?v=bgCg1tS72ME&list=PLDg_GiBbAx-mSQHa1y9Z9sjBYUmG2FBCZ&index=8)、[Telefónica 的 acens](https://blogs.cisco.com/sp/telefonicas-acens-and-cisco-driving-the-next-generation-of-cloud-native-services-with-isovalent) 以及 [Zynga](https://www.cncf.io/case-studies/zynga/) 都分享过在生产环境运行 Cilium 的故事。如果你的组织也有故事要讲，我们很想听。

社区还在阿姆斯特丹的 [CiliumCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-europe/co-located-events/ciliumcon/) 和 [Cilium Developer Summit](https://github.com/cilium/dev-summits/tree/main/2026-EU) 相聚，CiliumCon 的演讲现在可以[在线观看](https://www.youtube.com/playlist?list=PLDg_GiBbAx-mSQHa1y9Z9sjBYUmG2FBCZ)。下一次线下见面的机会是在盐湖城的 KubeCon + CloudNativeCon North America，[CiliumCon](https://events.linuxfoundation.org/kubecon-cloudnativecon-north-america/co-located-events/ciliumcon/) 和另一场 Developer Summit 将于 11 月 9 日至 12 日举行。期待在那里见到你！

---

## 总结

- **Gateway API 是本次最大的功能面**：从 v1.4 到 v1.6，ExternalAuth 把认证/授权前移到 gateway，TCPRoute/UDPRoute 让纯 TCP/UDP 服务（数据库、DNS、游戏）不必再退回 LoadBalancer/NodePort，ListenerSets 则解决共享 Gateway 在多租户下的归属瓶颈。
- **认证与授权的分界线要划清**：ExternalAuth 让 gateway 负责「你是谁」（注入 `Remote-User`、`Remote-Groups` 等身份 header），应用负责「你能做什么」。不要把最终授权逻辑也塞进授权服务，否则应用侧的细粒度判断会失去上下文。
- **datapath plugins 改变的是扩展模型**：以前扩展 eBPF 数据面只有「推上游」或「维护 fork」两条路；现在插件是独立镜像、独立版本、独立崩溃域，代价是多了一个需要监控和部署的进程，以及 `attachmentPolicy: Always` 这种 fail-closed 选择带来的可用性权衡。
- **几处必须先读迁移说明的变更**：`on-agent cilium-dbg bgp` 与本地 `REST BGP API` 在 1.20 弃用，改用 `cilium-dbg shell -- bgp/...`；旧 Mutual Authentication 被标记 deprecated（ztunnel 仍是 Beta），不要在新集群上继续押注旧特性。
- **默认值不变是这次的一个重要设计**：`bpf.datapathMode` 仍默认 veth，只有显式配 `auto` 才会用 netkit；Maglev 的 EndpointSlice 权重、权重 0 的排空行为也都是选择加入。升级本身相对安全，但收益要主动开启才能拿到。
- **规模优化集中在策略与镜像两处**：`cluster`/`cluster-mesh` 与 `world`/`remote-node` 从「每身份一条」改为聚合通配条目，policy map 条目大幅下降；`cilium-cni` 从 76 MB 降到 16 MB，直接影响每个节点的镜像层与 CNI 安装开销。

一句话概括：1.20 把 Cilium 的南北向能力从 HTTP 扩到 L4 并补上外置认证，同时用 datapath plugins 把「谁来扩展数据面」这个问题从 fork 变成了插件——其余改动大多是让这些能力在规模上跑得动、在混合环境里配得动。
