# 应对 ingress-nginx 归档：为什么现在就该迁到 Cilium

> 原文标题：Navigating the ingress-nginx archival: why now is the time to move to Cilium
> 原文链接：https://www.cncf.io/blog/2026/01/27/navigating-the-ingress-nginx-archival-why-now-is-the-time-to-move-to-cilium/
> 发布日期：2026-01-27
> 原文作者：Dean Lewis（Isovalent 高级技术营销工程师）

---

## 核心要点

- ingress-nginx 将于 **2026 年初归档**，此后不再有主动维护、安全补丁与 bug 修复；据 Isovalent 的 State of Kubernetes Networking 报告，**50%** 的受访者当前仍在使用它。
- 两条迁移路径：换成其他 Ingress Controller（如 Cilium Ingress、Traefik、HAProxy Ingress），或直接采用 **Kubernetes Gateway API**。
- Cilium 两条都提供：先用 Cilium Ingress 做「换 class 即可」的替代（`ingressClassName: cilium`），之后可迁到 Gateway API 而不换厂商、不换控制器、不换数据面。
- Gateway API 相对 Ingress 多出**header 路由、流量切分、跨 namespace 路由、GAMMA 东西向管理、角色/资源分离**这几项能力。
- SIG-Network 的 **ingress2gateway** 工具可把现有 Ingress 批量转成 Gateway / HTTPRoute，`--providers=cilium` 直接产出 Cilium 目标资源。
- 需要注意的坑：NGINX 专有 annotation 与自定义指令**不会自动转换**，复杂 rewrite 场景必须留出验证阶段。

## 导读

这是一篇厂商（Isovalent）撰写的迁移指南，但它要解决的问题是真实的：ingress-nginx 归档后，成千上万个集群会突然发现自己的入口层没有上游维护者了。文章把选择收敛成两条路——换控制器，或者换 API 模型——并明确推荐「先换控制器止血、再迁 API 建模」，这个顺序对大多数团队是务实的。最有价值的部分是那张能力对比表和 `ingress2gateway` 的实操示例：前者说明为什么值得多走一步到 Gateway API，后者说明这一步不必手工搬几百个 YAML。读之前先记住一个前提：本文作者是 Cilium 的维护方，比较表的终点必然是 Cilium，但判断标准你可以自己用。

---

如果你在跑 Kubernetes，很可能正依赖 ingress-nginx 把外部流量路由到你的工作负载。多年来 ingress-nginx 一直是首选的开放源代码入口控制器，以可靠性和广泛的社区支持著称。近期一份 [State of Kubernetes Networking 报告](https://isovalent.com/blog/post/state-of-kubernetes-networking-report-2025/)采集的数据显示，50% 的受访者目前在使用 Ingress-nginx。但这种情况即将改变。

## Ingress-nginx 归档：对你意味着什么？

ingress-nginx 的维护者已经宣布[项目将在 2026 年初归档](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/)。这意味着它不再接受主动维护、安全补丁或 bug 修复。这个消息[在 KubeCon 期间公布](https://kccncna2025.sched.com/event/27No6/to-ingate-and-beyond-ingress-nginx-james-strong-isovalent-cisco-marco-ebert-giant-swarm)，对成千上万个把入口策略建立在它之上的 Kubernetes 用户和组织而言，是一个重要转折点。

> 💡 **译注**：「归档」在这里不是「停止新功能」的意思，而是**连安全补丁都不再提供**。入口控制器处于集群最外层，直接解析来自公网的 HTTP 请求、持有 TLS 私钥、还可能可写地注入 header 或改写路径——这是暴露面最大的一类组件。一个不再接收 CVE 修复的 ingress controller，风险不等同于一个不再发版的普通工具，它等同于一台放在 DMZ、永不打补丁的反向代理。这也是为什么 2026 年初这个时间点具有强制性：它不是「有空再迁」，而是「迁之前每一天都在累积未修复的暴露」。

## 你有哪些选择？

随着 ingress-nginx 进入退役期，平台团队面临一个选择：继续保留一个没有上游维护的关键控制面组件，还是迁移到仍在积极支持的替代方案。

Kubernetes 社区已经就 Gateway API 作为流量管理的长期标准达成一致。这个方向决定了你的两条主要迁移路径：

1. **迁移到另一个 Ingress Controller**（例如 Cilium Ingress、Traefik 或 HAProxy Ingress）。
2. **采用 Kubernetes Gateway API**——入口与流量管理的下一代标准——使用 Cilium Gateway API 这样的控制器。

Cilium 两条路都提供。你可以先用 Cilium Ingress 做直接替换，之后再过渡到 Gateway API，全程不必更换厂商、控制器或数据面。

下图示意两条路径的关系：

{{< figure src="/images/posts/cncf/1395-navigating-the-ingress-nginx-archival-why-now-is-the-time-to-move-to-cilium/01-migration-path.svg"
    caption="从 ingress-nginx 迁出的两条路径：先换 ingressClassName 到 cilium 可立即止血，再把 Ingress 规则改写成 HTTPRoute 以获得 Gateway API 的能力，数据面始终是同一套 eBPF。" >}}

## 方案一 —— 最快：迁移到 Cilium Ingress

Cilium Ingress 是一个可直接替换的入口控制器，支持标准的 Kubernetes Ingress 资源。它运行在 Cilium 由 eBPF 驱动的数据面上，提供出色的性能、深度可见性，以及与 Cilium Network Policy 的无缝集成。

**为什么团队选择这条路**

- 对应用 manifest 和 CI/CD 流水线的改动最小。
- 继续使用一个积极维护的产品，并且有一条干净的路径摆脱 NGINX 专有 annotation。
- 通过 Cilium 的工具链获得内建可观测性与更强的安全性。

**需要注意什么**

- 仅 NGINX 支持的 annotation 与自定义指令不会直接转换。
- 如果你依赖复杂的 rewrite 或 NGINX 的高级行为，需要规划一个验证阶段，把这些能力映射到 Cilium 的等价实现；或者考虑用 Gateway API 获得更丰富的路由能力。

如何从 ingress-nginx 迁移到 Cilium Ingress：

1. **清点当前 Ingress 用法**：记录 host、path、TLS 设置、annotation、rewrite 规则和限流配置。

2. **安装或确认 Cilium**：参照 [Cilium Getting Started 指南](https://docs.cilium.io/en/stable/gettingstarted/)。

3. **启用 Cilium Ingress**：见 [Cilium Ingress 文档](https://docs.cilium.io/en/stable/network/servicemesh/ingress/)。

4. **把 manifest 改为指向 Cilium 的 ingress class**：把 `ingressClassName` 改成 `cilium`，并在合适的地方移除 NGINX 专有 annotation。

```
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: my-app
  namespace: apps
spec:
  ingressClassName: cilium
  rules:
  - host: my-app.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: my-app-svc
            port:
              number: 80
```

5. **验证并切换**：在 staging 环境测试 TLS、路径路由和网络策略，然后再把生产流量切过去。

## 方案二 —— 推荐：升级到 Cilium 的 Gateway API 实现

虽然切到 Cilium Ingress 是离开 ingress-nginx 最快的方式，但 Kubernetes 生态正在转向 Gateway API。

Gateway API 是 [SIG-Network](https://github.com/kubernetes/community/tree/master/sig-network) 的子项目，是 Ingress 的后继者，覆盖的不只是南北向流量，也通过一致、可扩展的模型覆盖东西向流量和服务网格入口。

Cilium 的实现支持所有 Core Gateway API 资源与特性，此外还支持大多数 Extended（可选）特性，并以 eBPF 驱动的性能、可观测性和策略集成对其加以增强。

### 为什么选择 Cilium 的 Gateway API 实现？

Cilium 的 Gateway API 实现不只是替代品，它是一次升级，带来从增强的流量控制到精简运维的一系列收益。

- **高级流量管理**：原生支持基于 header 的路由、流量切分与跨 namespace 路由。
- **统一流量管理（GAMMA）**：用单一、一致的 API（Gateway API）同时管理外部（南北向）入口流量与内部（东西向）服务网格流量，简化运维与策略执行。
- **角色分离**：把基础设施与应用路由解耦，获得更好的安全性与多租户能力。
- **丰富的策略集成**：把 L7 路由与 Cilium Network Policy、Hubble 可观测性组合在一起。
- **面向未来**：Gateway API 是 Kubernetes SIG-Network 与主流云厂商共同认可的标准。

### 相比 Ingress 的关键特性有哪些？

Ingress 一直很好地服务着我们，但它的设计天然限制了高级流量管理能力。Gateway API——尤其是配 Cilium 的实现——开启了全新层次的控制力与灵活性。下表列出 Gateway API 超越传统 Ingress 的一些关键领域，它能对你的流量提供更健壮、更细粒度的控制。

| 特性 | Ingress-nginx | Cilium Ingress | Cilium Gateway API |
| --- | --- | --- | --- |
| 基础 HTTP 路由 | ✔️ | ✔️ | ✔️ |
| 基于路径的路由 | ✔️ | ✔️ | ✔️ |
| 基于 header 的路由 | ❌ | ❌ | ✔️ |
| 流量切分 | ❌ | ❌ | ✔️ |
| 跨 namespace 支持 | ❌ | ❌ | ✔️ |
| 东西向流量管理（GAMMA） | ❌ | ❌ | ✔️ |
| 角色/资源分离 | ❌ | ❌ | ✔️ |
| 增强可观测性 | ❌ | ✔️ | ✔️ |
| 高级安全策略 | ❌ | ✔️ | ✔️ |

下图示意 Cilium 上一条入口请求的转发路径：

{{< figure src="/images/posts/cncf/1395-navigating-the-ingress-nginx-archival-why-now-is-the-time-to-move-to-cilium/02-traffic-path.svg"
    caption="南北向流量在 Cilium 上的路径：eBPF 在 L4/L7 完成转发与路由匹配后交给 Service，再由网络策略校验后送达后端 Pod，全程不经过 kube-proxy 的 iptables 链。" >}}

### 迁移到 Cilium 的 Gateway API 实现：

1. **确保 Cilium 已安装并配置好 Gateway API**：[Cilium Gateway API 文档](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/)
2. **安装 Gateway API CRD**：如果你的 Kubernetes 发行版不自带 Gateway API，按 [Gateway API 安装指南](https://gateway-api.sigs.k8s.io/guides/#installing-gateway-api)安装 CRD。
3. **定义 GatewayClass 与 Gateway 资源**：下面是一个简单示例，更多 Gateway API 的[详细示例见此教程博客](https://isovalent.com/blog/post/tutorial-getting-started-with-the-cilium-gateway-api/)：

```
apiVersion: gateway.networking.k8s.io/v1beta1
kind: GatewayClass
metadata:
  name: cilium
spec:
  controllerName: io.cilium/gateway-controller
---
apiVersion: gateway.networking.k8s.io/v1beta1
kind: Gateway
metadata:
  name: my-gateway
  namespace: default
spec:
  gatewayClassName: cilium
  listeners:
  - name: http
    protocol: HTTP
    port: 80
```

4. **把 Ingress 规则翻译成 HTTPRoute 对象**：Gateway API 提供的新模型允许应用团队定义路由与后端，并可选地使用跨 namespace 引用。这把这项工作从平台所有者的职责中移了出去。

```
apiVersion: gateway.networking.k8s.io/v1beta1
kind: HTTPRoute
metadata:
  name: my-app
  namespace: apps
spec:
  parentRefs:
  - name: shared-gw
    namespace: infra
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /
      headers:
      - name: X-Canary
        value: "true"
    backendRefs:
    - name: my-app-svc
      port: 80
```

5. **测试高级特性**：在 staging / 开发环境按需试用基于 header 的路由、流量切分和跨 namespace 场景，再按需推到生产。这些是 Kubernetes Ingress 之前不具备的能力。

### 使用 Ingress 到 Gateway 的迁移工具

对于拥有大量 Ingress 资源的团队，手工翻译相当枯燥。

为了让迁移保持简单，这里有一份指南——[如何从 Kubernetes Ingress 迁移到 Gateway API](https://isovalent.com/blog/post/migrate-from-kubernetes-ingress-to-gateway-api/)——介绍了用迁移工具自动化大部分转换过程。

对于大规模场景，逐个翻译 Ingress 既慢又容易出错。Kubernetes SIG Network 的 `ingress2gateway` 工具可以把既有 Ingress 资源转换成 Gateway API 资源，数据来源可以是当前 kubeconfig 指向的集群，也可以是输入文件。这为你提供了一个扎实的起点：在启用 Cilium Gateway API 之后，你可以先审阅再应用这些资源。

下面是运行该工具的示例，把 Cilium 指定为输出目标。

```
ingress2gateway print \
  --providers=cilium

Notifications from CILIUM:
+--------------+----------------------------------------------------------------------------------------------------------------+-----------------------------------------------------------+
| MESSAGE TYPE |                                                  NOTIFICATION                                                  |                      CALLING OBJECT                       |
+--------------+----------------------------------------------------------------------------------------------------------------+-----------------------------------------------------------+
| INFO         | parsed "ingress.cilium.io/force-https" annotation of ingress and patched httproute.spec.rules[].filters fields | HTTPRoute: default/basic-ingress-https-httpbin-cilium-com |
+--------------+----------------------------------------------------------------------------------------------------------------+-----------------------------------------------------------+

apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  annotations:
    gateway.networking.k8s.io/generator: ingress2gateway-0.4.0
  creationTimestamp: null
  name: cilium
  namespace: default
spec:
  gatewayClassName: cilium
  listeners:
  - hostname: httpbin.cilium.com
    name: httpbin-cilium-com-http
    port: 80
    protocol: HTTP
  - hostname: httpbin.cilium.com
    name: httpbin-cilium-com-https
    port: 443
    protocol: HTTPS
    tls:
      certificateRefs:
      - group: null
        kind: null
        name: demo-cert
status: {}
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  annotations:
    gateway.networking.k8s.io/generator: ingress2gateway-0.4.0
  creationTimestamp: null
  name: basic-ingress-https-httpbin-cilium-com
  namespace: default
spec:
  hostnames:
  - httpbin.cilium.com
  parentRefs:
  - name: cilium
  rules:
  - filters:
    - requestRedirect:
        scheme: https
        statusCode: 301
      type: RequestRedirect
    matches:
    - path:
        type: PathPrefix
        value: /
status:
  parents: []
```

该工具也可以针对集群运行，打印出等价的 Gateway 与 HTTPRoute，你可以重定向到文件纳入版本控制。

还有一些选项，可以配合一个动手实操的 Cilium Ingress Controller 实验环境来试用该工具，在其中你会学到如何用 Cilium 部署 Ingress 资源并迁移到 Gateway API。

## 你该先走哪条路？

大多数团队会先用 Cilium Ingress 立即消除维护风险，再随着路由需求和组织需求演进而迁向 Gateway API。

如果你的平台已经把基础设施团队与应用团队分开，Gateway API 从一开始就会显得自然。如果你的环境较小或没那么复杂，Cilium Ingress 是用最小改动替换 ingress-nginx 最快的路径。

**一个务实的迁移计划**：

- **记录当前行为**：采集 host、path、TLS、健康检查以及所有 NGINX annotation。
- **选定目标**：需要快速替换就选 Cilium Ingress，需要长期灵活性就选 Gateway API。
- **部署与测试**：安装 Cilium，配置 DNS 与证书，启用 Hubble 获得可见性。
- **并行运行**：镜像流量并在切换前验证行为。
- **切换生产**：重定向 DNS 或负载均衡目标，密切监控，并保留回滚方案。
- **迭代**：稳定之后，找出能受益于 Gateway API 特性的服务，作为下一批迁移对象。

## 为什么 Cilium 是个合理的默认选择：为未来做准备

ingress-nginx 的退役是 Kubernetes 网络的一个关键时刻。与其把多个点状方案拼凑起来，不如把这次机会用于采用一个统一的、由 eBPF 驱动、为性能、可见性和安全而构建的平台。

Cilium 给你的是：

- **一个可直接替换的 Ingress**：迁移痛苦最小，可靠性最高。
- **一流的 Gateway API 实现**：解锁强大的新特性，让你的栈不会过时。
- **统一的可观测性与安全**：开箱即得的深度洞察与细粒度控制。
- **积极的支持与快速创新**：Cilium 受到主流云厂商和社区领袖的信任。

---

## 总结

- **迁移的硬约束是「上游还在维护」，不是功能多寡**：ingress-nginx 归档意味着入口层将长期处于无补丁状态。止血动作可以极小——把 `ingressClassName` 改成 `cilium` 就能完成替换，这一步应当优先于任何「要不要上 Gateway API」的架构讨论。
- **Gateway API 的实质收益在「谁拥有路由」**：Gateway 归平台团队、HTTPRoute 归应用团队，跨 namespace 引用让应用可以把自己的路由挂到共享网关上。Ingress 模型里这个边界是模糊的，这也是多租户集群里 annotation 滥用和配置冲突的根源。
- **别低估 annotation 迁移的成本**：比较表里没写的一行是 `nginx.ingress.kubernetes.io/*` 那几十个 annotation。`ingress2gateway` 能转的是结构，不能转的是语义——尤其是 `rewrite-target` 这类与 NGINX 内部处理顺序绑定的行为，必须在 staging 用真实请求逐条比对。
- **`ingress2gateway` 是起点不是终点**：它产出的资源仍需要人工审阅，`--providers=cilium` 只是让它输出 Cilium 能消费的形态，例如把 `ingress.cilium.io/force-https` 转成 `RequestRedirect` 过滤器。生成结果要纳入版本控制，并作为后续差异对比的基线。
- **并行运行是唯一可靠的回滚保障**：把 DNS 或 LB 目标切过去之前，先镜像流量验证行为；切换期间保留旧控制器与旧 DNS 记录，直到监控指标与错误率稳定。归档的产品仍有已知行为，这比任何「应该没问题」的判断都更可靠。
