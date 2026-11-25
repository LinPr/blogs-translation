# Telepresence 的演进：用 TUN 设备换来稳定性与可移植性

> 原文标题：Evolving CNCF’s telepresence: adopting a TUN device to deliver stability and portability
> 原文链接：https://www.cncf.io/blog/2023/02/16/evolving-cncfs-telepresence-adopting-a-tun-device-to-deliver-stability-and-portability/
> 发布日期：2023-02-16

---

## 核心要点

- Telepresence 从 2.3.0 起把「连集群」的底层实现从防火墙重定向换成 TUN 设备，效果上等价于连一个 VPN，用户不再需要改动应用代码就知道自己「跑在集群里」。
- 旧方案的五宗罪：强依赖 SOCKS 与 SSH、每个平台一套配置、Windows 上无法建立重定向、与用户既有防火墙规则冲突、大集群能堆出上千条规则且需要持续维护。
- 新方案把平台相关代码压缩到「创建并配置 TUN 设备」所需的几个系统调用，Windows 靠 wintun.net 的驱动，Mac/Linux 零额外依赖。
- 连接流程分四步：创建 TUN 设备 → 向 traffic manager 申请集群网段 → traffic manager 用启发式算法算出 Pod/Service 的 CIDR 并返回 → 把这些 CIDR 注册到 TUN 设备的路由表。
- 收益不只是「少写代码」：不再改写任何防火墙规则（除少数与隧道无关的 Linux 边界场景），因此与用户本地网络策略彻底解耦。

## 导读

在微服务环境里，服务之间靠 Kubernetes 的 DNS 解析互相寻址——跑在集群内很顺，但你想在本地跑代码时就麻烦了：总不能为了「让应用意识到自己在本地」而改代码。Telepresence 解决的就是这件事，而它的实现方式经历了一次彻底的换血。这篇文章回顾了早期防火墙方案的失败原因，讲清 TUN 设备为什么能同时带来稳定性与可移植性，并给出接入集群的四步流程与后续的优化方向。读完你会明白：一个「本地开发体验」问题，最终是靠操作系统网络栈而不是靠应用层改造解决的。

---

在微服务环境里，你的服务会向其他服务和应用发起网络请求，通常借助 Kubernetes 的 DNS 解析机制做服务发现。应用跑在集群内时这很简单，但*要在本地跑它呢*？为了「让应用意识到自己跑在本地」而修改应用，既不可行也不可持续。云原生的美妙之处正在于：你只需开发一次应用，就确信它不做任何修改也能在哪儿都表现一致。Telepresence 帮你绕过 API server 这个中间人，让你直接和集群对话。

云原生开发的目标是变得更灵活、更可扩展，从而快速构建和发布软件。云原生技术带来很多好处，但同样重要的是理解这套做法引入了哪些挑战。开发者不再享有本地、测试、生产三套环境彼此隔离的那份相对安全感；取而代之的是，开发者从本地机器操作远程 Kubernetes 集群，而且可能对集群里正在发生什么缺乏完整洞察与可见性。在本地与远程上下文之间切换还会增加认知负担和不可避免的延迟，进而拖慢开发的反馈回路。正是在这样的背景下，Telepresence 被开发出来：**让远程变得像本地一样**。

一般来说，与远程 Kubernetes 集群交互有两种方式——通过 ingress 访问某个应用，或者通过 API server（通常借助 `kubectl`）。站在开发者角度，这两种方式并不总是够用，因为要编码、交付并运行一个分布式的面向服务应用，你需要的远不止这些。

## 交给 Telepresence

[开源的 CNCF Telepresence 工具](https://www.telepresence.io/)通过在你的本地机器与*远程集群之间*建立一条直接网络连接来解决这些问题。Telepresence 让你可以用 DNS 名称调用服务，并得到与在集群内运行时完全相同的响应。它把远程变成本地，让你无需任何特殊逻辑就能在本地运行应用，就像它跑在生产环境里一样。

那么它是怎么做到的？Telepresence 如何把你连上 Kubernetes？答案全在网络层。通常 Telepresence 的网络方案包含一个运行在你机器上的本地守护进程（daemon），它向集群里的一个 Pod——traffic manager——打开一条隧道，并在这条隧道上双向搬运流量。

那么流量是如何从本地应用走到守护进程的？这就轮到 TUN 设备登场了。

## 接入 TUN 设备

更准确地说，这里**本该**是 TUN 设备的用武之地——而它确实来了。不过先让我们看看是什么背景促成了 TUN 设备的引入。

### 网络层的问题

早期版本的 Telepresence 用防火墙规则来实现集群连通性。这算不上什么奇怪的做法，因为防火墙本就常被用来过滤流量，或把流量从一个端点重定向到另一个端点。但这条路坑太多。举几个例子，它会：

- 引入对 SOCKS 与 SSH 的依赖，而这两个组件并非每台用户机器上都有。
- 与平台绑定，每个平台都要一套不同的配置。
- 让 Telepresence 在 Windows 上几乎无从建立这类防火墙重定向。
- 当用户已有防火墙规则与 Telepresence 冲突时制造麻烦，或者需要人工清理这些规则。
- 无法扩展。大集群会创建出成千上万条规则，且必须持续维护。

### TUN 方案

于是，较新版本的 Telepresence（2.3.0 起）的目标就是用 TUN 设备来解决其中一部分挑战。如今通过 Telepresence 连接集群，体验上更像是连接一个 VPN。TUN 设备的主要用例正是让 VPN 客户端接入私有网络；作为附带收益，这种新的网络方案还带来了稳定性与可移植性的提升。

TUN 设备是一种虚拟的点对点连接，或者说一张虚拟网卡，它按路由把流量导向某个特定网络，而实际承载流量的是某个物理设备。举个例子，想想 Linux 系统是如何连上互联网的。机器上有一张物理以太网卡，卡上插着一根网线，Linux 内核把这张网卡表示为一个*网络接口*，通常命名为 eth0 之类。内核知道这个网络接口被分配了特定 IP 地址，比如 192.168.1.103，并使用特定的网关，比如 192.168.1.1，把流量路由到特定网络；如果机器上只有一张网卡，这个目标网络通常是 0.0.0.0，也就是整个互联网。

TUN 设备在内核里的表示方式与之相同——它有 IP 地址，可能有网关，并把访问路由到某个给定网络。唯一的区别是：TUN 设备并不代表某个底层物理设备。相反，当数据包被发送到 TUN 设备时，内核期待一个用户态进程把它们读走，并以任意方式处理。换句话说，TUN 设备是一个并不直接对应物理网络设备的网络接口。

> 💡 **译注**：TUN 之所以是个「接口」而不是「驱动」，关键在于**转发权交给了用户态**。内核只负责按路由表把包投进这个虚拟接口，之后由谁读走、怎么加密、发往哪里，全部由用户态程序决定。这就是 VPN 和 Telepresence 能复用同一套机制的根因——它们都在用户态接管了「去往某个网段的包」，而内核完全不需要知道隧道另一头是什么。

如前所述，VPN 是 TUN 设备最常见的用例。在 VPN 里，客户端从 TUN 设备读出数据包、加密、塞进通往 VPN 服务器的开放隧道；VPN 服务器收到包后解密，再把它们路由到目的地。

当然，Telepresence 不是 VPN，那它是怎么用 TUN 设备的？[完整细节在另一篇更详细的博客里](https://blog.getambassador.io/implementing-telepresence-networking-with-a-tun-device-a23a786d51e9)，另有一场[近期的 Dev House 活动演讲](https://www.youtube.com/watch?v=Yl7QoRkH8y4)，不过概括来说它可以：

1. 创建一个新的 TUN 设备。
2. 向 traffic manager 申请集群网络信息。
3. 让 traffic manager 运行各种启发式算法，判定集群内 Pod 与 Service 的 CIDR 范围，并把结果回复给 root daemon。
4. 把 traffic manager 提供的 CIDR 注册到 TUN 设备上，让操作系统把发往这些网段的流量经由该设备路由。

下图示意这条数据路径：

{{< figure src="/images/posts/cncf/312-evolving-cncfs-telepresence-adopting-a-tun-device-to-deliver-stability-and-portability/01-tun-path.svg" caption="本地应用按 Service DNS 名发包，内核按已注册的 CIDR 把包投进 TUN 设备，root daemon 读出后经隧道送到集群内的 traffic manager，再由它转发给目标工作负载。" >}}

## 换成 TUN 之后：是否如我们所愿？

所以问题解决了——对吧？我们现在有了一个接入集群的办法，就像接入任意一个网络（或任意一个 VPN）一样，但它真的解决了防火墙方案带来的那些问题吗？以下是我们目前的判断：

- 平台相关代码大幅减少。现在只需要创建并配置 TUN 设备所需的系统调用，其余部分与平台无关。
- 多亏 wintun.net 的诸位，Windows 上创建 TUN 设备已有简便途径。
- 依赖大幅减少：Windows 上需要 wintun，Mac 与 Linux 上什么都不需要。
- 不再与防火墙冲突——我们彻底不再操作防火墙规则（除了少数与连接隧道无关的 Linux 边界场景）。

Telepresence 一直在演进。基于这一思路，我们继续优化 TUN 设备，包括提升其有效性的若干改进：

- 引入 TCP 压力测试。
- 优化流量处理逻辑，改善延迟与吞吐。
- 与社区保持沟通，确保它能配合所有 VPN 服务商工作，并让用户有直接的办法去调试不工作的 VPN 配置。
- 扩展 traffic manager，让它能承受用户抛来的任意流量规模。

两种方案的差异可以并排看：

{{< figure src="/images/posts/cncf/312-evolving-cncfs-telepresence-adopting-a-tun-device-to-deliver-stability-and-portability/02-firewall-vs-tun.svg" caption="防火墙重定向方案的复杂度随平台与集群规模增长，而 TUN 方案把平台相关工作收敛为一次虚拟网卡配置，其余全是平台无关逻辑。" >}}

## 结语：从 Telepresence 开始

在 Telepresence「为 Kubernetes 提供快速本地开发」的承诺之上，TUN 设备的引入简化了网络层，带来更强的稳定性与可移植性，同时为性能和可扩展性的提升铺平了道路。

与所有 CNCF 项目一样，Telepresence 的成功取决于社区参与。面对如此多样的笔记本、集群和应用——以及它们带来的网络挑战——我们始终期待听到反馈，无论是 bug 还是成功用例。欢迎加入我们的 [Slack 提问或分享你的故事](https://a8r.io/slack)！

如果你想亲自试试 [Telepresence](https://www.getambassador.io/products/telepresence)，上手很容易。你也可以为开源的 [Telepresence 项目](https://github.com/telepresenceio/telepresence/contribute)做贡献。Ambassador Labs 定期举办「[与维护者见面](https://www.getambassador.io/about-us/events/meet-the-maintainers-sessions/)」活动，新手与老手都欢迎参加。

---

## 总结

- **一句话结论**：Telepresence 的 TUN 改造，本质是把「跟每个平台的防火墙搏斗」换成「让内核把包交给用户态」，一次投入换来跨平台一致的行为。
- **为什么必须换**：防火墙方案在 Windows 上根本走不通，在大集群上又会产生上千条需要长期维护的规则——这两点都属于结构性缺陷，靠打补丁无法解决。
- **TUN 的代价边界**：它对 VPN 类流量天然友好，但前提是用户态守护进程能稳定运行；本文也承认仍在与各家 VPN 服务商做兼容性打磨，说明「兼容所有 VPN」是持续工作而非既成事实。
- **可复用的设计经验**：把平台差异收敛到最薄的一层（创建网卡的系统调用），其余逻辑保持平台无关——这是可移植性的通用做法。
- **读者下一步**：想理解实现细节，看文中链接的深度博客与 Dev House 演讲；想验证效果，直接用 `telepresence` 连一次集群并观察路由表变化即可。
