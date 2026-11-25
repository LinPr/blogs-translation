# 用 Cilium 与 eBPF 解锁云原生安全

> 原文标题：Unlocking cloud native security with Cilium and eBPF
> 原文链接：https://www.cncf.io/blog/2025/01/02/unlocking-cloud-native-security-with-cilium-and-ebpf/
> 发布日期：2025-01-02

---

## 核心要点

- Cilium 把 Kubernetes 的 NetworkPolicy 和 CiliumNetworkPolicy **编译成 eBPF 程序**，直接挂到内核的 veth / tc 挂载点上执行，省掉用户态防火墙那一层。
- 策略的身份依据是 **Pod 的 label**（identity），不是 IP 地址——Pod 重建换 IP 后策略依然生效。
- 三大能力：身份感知的安全策略 + 透明加密、Hubble 提供的流量可观测、以及可替换 kube-proxy 的高性能数据面。
- 部署三步走：`helm repo add cilium` → `helm install` 时设 `kubeProxyReplacement=strict` → 可选加装 Hubble（relay + UI）。
- 性能优势来自内核内处理：包不必上行到用户态再下来，延迟和 CPU 开销都更低。
- 与 Istio、Envoy 是协同而非替代关系：Cilium 管 L3/L4 与身份，Envoy 侧车补 L7 策略。

## 导读

这是一篇面向入门者的 Cilium 概览，作者把「Cilium 是什么、为什么快、怎么装」压缩在了一个很短的篇幅里。文章先解释 Cilium 用 eBPF 在 Linux 内核里做包处理这件事与iptables 式防火墙的本质区别，再逐条列出网络安全、可观测性、可伸缩性、服务网格四块能力，最后给出可直接粘贴的 Helm 部署命令和 Hubble 开启方式。它没有深入 Cilium 的架构细节，适合当作「一小时建立心智模型」的读物，读完你应该能判断自己的集群是否值得把网络层换成 Cilium。

---

## 引言 🌐🔒🚀

随着云原生应用规模扩大，在保证性能的同时保护工作负载安全变得至关重要。这正是 Cilium 大放异彩的地方——它是一个开源的网络、可观测性与安全工具。借助 eBPF（Extended Berkeley Packet Filter）的能力，Cilium 在 Kubernetes 环境中为微服务之间提供安全、高性能的通信。

## Cilium 是什么？🔍💻🔧

Cilium 是一个云原生网络方案，负责保护并监控服务到服务的通信。它利用 eBPF 在 Linux 内核内运行，从而实现动态可编程，并降低传统防火墙带来的性能开销。

## Cilium 的核心特性

1. **网络安全：**
   - 基于 Kubernetes label 的身份感知安全策略。
   - 用于安全数据传输的透明加密。
2. **可观测性：**
   - 通过 Hubble——Cilium 的可观测性平台——获得对网络流量的细粒度可见性。
   - 实时的服务依赖图与网络流监控。
3. **可伸缩性与性能：**
   - 用 eBPF 在内核层处理数据包，实现低延迟。
   - 在大型 Kubernetes 集群中可平滑扩展。
4. **服务网格集成：**
   - 提供服务网格能力，如流量管理、负载均衡与安全。
   - 可与 Istio、Envoy 等现有工具协同工作。

> 💡 **译注**：原文这个列表的编号是坏的——1 到 12 平铺下来，子项被排成了同级条目，真正的四项能力反而被拆散了。这里按内容重新归位成「能力 + 子项」，文字未做增删。另外「身份感知」值得解释一句：Cilium 给每个 Pod 依据 label 分配一个数值 identity，策略匹配的是 identity 而不是 CIDR。好处是 Pod 滚动更新换了 IP 之后策略完全不用改，也避免了在几千个 Pod 的场景下维护成千上万条 IP 规则。

## Cilium 如何工作 ⚙️📡📈

Cilium 把 eBPF 程序挂到 Linux 内核的多个点上，比如网络接口和系统调用。这让它能实时地检查、修改和路由网络数据包。Kubernetes 的网络策略会被自动翻译成 eBPF 代码，从而保证通信安全。

包在数据面里的判定路径大致是这样：

{{< figure src="/images/posts/cncf/1078-unlocking-cloud-native-security-with-cilium-and-ebpf/01-packet-path.svg"
    caption="Cilium 的数据面：包从 Pod A 出来后，在 veth / tc 挂载点被 eBPF 程序按 identity 匹配策略，决定放行还是丢弃。" >}}

放大到组件视角，Cilium 可以看成从上到下四层：

{{< figure src="/images/posts/cncf/1078-unlocking-cloud-native-security-with-cilium-and-ebpf/02-layers.svg"
    caption="Cilium 的分层结构：声明式策略从 CRD 进入 agent，编译成 eBPF 程序交给内核执行，Hubble 旁路复用数据面的流信息。" >}}

## 部署 Cilium 🚀📦🔧

1. 准备环境：

- 确保你有一个运行中的 Kubernetes 集群。
- 如果尚未安装，先装好 kubectl 和 helm。

2. 添加 Cilium 的 Helm 仓库：

```bash
helm repo add cilium https://helm.cilium.io/
helm repo update
```

3. 用 Helm 部署 Cilium：

```bash
helm install cilium cilium/cilium --version <latest-version> \
  --namespace kube-system \
  --set kubeProxyReplacement=strict \
  --set k8sServiceHost=<your-k8s-api-server> \
  --set k8sServicePort=<your-k8s-api-port>
```

4. 验证部署：

```bash
kubectl get pods -n kube-system
```

确认所有与 Cilium 相关的 Pod 都处于 Running 状态。

5. 启用 Hubble（可选，用于可观测性）：

```bash
helm upgrade cilium cilium/cilium --namespace kube-system \
  --set hubble.enabled=true \
  --set hubble.relay.enabled=true \
  --set hubble.ui.enabled=true
```

> 💡 **译注**：`kubeProxyReplacement=strict` 是这套命令里唯一不能照抄的参数。它表示「完全用 eBPF 替代 kube-proxy」，此时 Cilium 必须自己知道 API Server 的地址才能启动，所以 `k8sServiceHost` / `k8sServicePort` 必须填对，否则 agent 起不来、节点直接 NotReady。如果只是想先试试水，用默认值（`disabled`）装一遍、确认网络通了再改成 `strict` 升级，比一上来就锁死要安全得多。

## 上手使用 Cilium 🛡️👨‍💻📊

1. **定义策略**：创建 Kubernetes NetworkPolicy，或 Cilium 特有的策略（CiliumNetworkPolicy）。
2. **监控流量**：用 Hubble UI 或 CLI 做可观测性。

## 为什么选 Cilium？⚡🔐👀

1. **性能**：内核层处理，性能影响极小。
2. **安全**：内置加密与身份感知的访问控制。
3. **可见性**：对云原生工作负载提供深度可观测。

## 真实场景 🌍🏦🛒

1. – **金融服务**：为敏感工作负载实施严格的网络安全策略。
2. – **电子商务**：以安全可靠的方式扩展微服务。
3. – **医疗健康**：确保数据合规与可观测性。

## 结论 🎯✅📈

Cilium 正在用 eBPF 重新定义云原生安全与可观测性。它与 Kubernetes 的无缝集成、出色的性能以及深度可见性，使其成为现代云原生架构的首选方案。无论是保护微服务应用，还是构建可伸缩的 Kubernetes 平台，Cilium 都能两者兼得：强大的安全性与无与伦比的性能。

## 行动号召 📢📚✨

准备好提升你的 Kubernetes 安全了吗？去读 Cilium 官方文档，开始你通往更安全、更可观测的云原生环境之旅吧。

感谢阅读。

---

## 总结

- **Cilium 的核心不是「又一个 CNI」**，而是把策略执行从 iptables / 用户态代理搬进了内核 eBPF 程序，这既是性能优势的来源，也是它与 Calico 等方案的根本分歧点。
- **identity 是关键抽象**：策略基于 label 派生出的 identity 匹配，而不是 IP/CIDR；这让 Pod 重建、弹性扩缩容不会破坏策略语义。
- **落地顺序建议**：先默认配置装通、验证连通性，再开 `kubeProxyReplacement=strict`，最后才加 Hubble——一次改三样，出问题很难定位是哪一步。
- **`strict` 模式的两个必填项**：`k8sServiceHost` 与 `k8sServicePort` 填错会直接让节点起不来，这是新手最常见的部署失败原因。
- **与 Istio/Envoy 的关系要分清**：Cilium 负责 L3/L4 的身份与策略、以及可选的 L7 感知，复杂 L7 路由仍交给 Envoy；两者是叠加关系，不是二选一。
- **本文的边界**：这是一篇概览，没有覆盖 Cluster Mesh、BGP、WireGuard 加密实现、性能调优等生产落地必须面对的话题，真要上生产还得读官方文档。
