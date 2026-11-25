# Citrix + Kubernetes = 一记全垒打

> 原文标题：Citrix + Kubernetes = A Home Run
> 原文链接：https://kubernetes.io/blog/2016/07/citrix-netscaler-and-kubernetes/
> 发布日期：2016-07-14
> 原文作者：Mikko Disini（Citrix Systems）

---

## 核心要点

- Citrix 与 Google Cloud Platform 团队合作，把 NetScaler CPX（Docker 版负载均衡器）接入 Kubernetes 节点，解决流量如何进入 CPX 代理的问题。
- 第一个技术障碍是让 CPX 在每台主机上作为客户端侧代理跑起来，GCP 团队提供了深入的技术支持来打通。
- 第二个障碍是把 CPX 插入 GCP ingress 负载均衡器的数据路径，NetScaler 团队改为让 CPX 监听 API Server 事件，自动创建 VIP、IP table 规则与 server 规则。
- 该用例在 Kubernetes 1.3 中得到支持，意义是让企业把本地 NetScaler 的 L4–L7 能力平移到基于容器的部署上。
- 文章本身是厂商合作叙事，没有配置细节；技术价值在于「控制器监听 API Server 事件并自我配置」这一模式。

## 导读

这是一篇 2016 年的厂商合作短文，讲 Citrix 如何把 NetScaler CPX 塞进 Kubernetes 的入口路径。它值得一读的地方不在结论，而在过程：CPX 不是被静态配置成一个代理，而是监听 API Server 的事件、自动创建 VIP 与 iptables 规则，把流量接过来。这正是后来 ingress controller 与各种 operator 的标准做法。读完之后，你能看清「外部负载均衡器 + 集群内控制器」这种组合的分工边界，也能理解为什么企业迁移时最先卡住的是入口流量。

---

技术协作就像体育运动。只要像一个团队那样配合，你就能冲过最后一段直道、把胜利拿下来。这就是我们与 Google Cloud Platform 团队合作时的体验。

最近，我们代表 Citrix 客户以及更广泛的企业市场去找 Google Cloud Platform（GCP）合作，这些客户正在考虑迁移工作负载。这次迁移需要把 [NetScaler Docker 负载均衡器](https://www.citrix.com/blogs/2016/06/20/the-best-docker-load-balancer-at-dockercon-in-seattle-this-week/) CPX 放进 Kubernetes 节点，并解决「如何让流量进入 CPX 代理」的一系列问题。

**为什么是 NetScaler 与 Kubernetes？**

1. Citrix 客户在迁移到云端、开始用 Kubernetes 部署容器与微服务架构时，希望继续获得与本地一致的 NetScaler L4 到 L7 能力
2. Kubernetes 提供了经过验证的基础设施，能以自动化的工作负载交付方式运行容器与虚拟机
3. NetScaler CPX 提供 L4 到 L7 服务，并能把高效的遥测数据送往日志与分析平台 [NetScaler Management and Analytics System](https://www.citrix.com/blogs/2016/05/24/introducing-the-next-generation-netscaler-management-and-analytics-system/)

我希望我们与技术伙伴合作的每一次经历都像跟 GCP 合作这么愉快。我们列了一串为实现用例而必须解决的问题，然后能够迅速地一起找出方案。为了解决这些问题，GCP 团队提供了深入的技术协助，与 Citrix 一起做到让 NetScaler CPX 能够启动，并作为客户端侧代理在每台主机上接管流量。

下一步，需要把 NetScaler CPX 插入 GCP ingress 负载均衡器的数据路径，这样 CPX 才能把流量分发到前端 Web 服务器。NetScaler 团队做了修改，让 NetScaler CPX 监听 API Server 事件，并自我配置以创建 VIP、IP table 规则与 server 规则，从而接住 ingress 流量并在前端应用之间做负载均衡。Google Cloud Platform 团队提供了反馈与协助，验证这些为跨越技术障碍所做的修改。完成！

{{< figure src="/images/posts/kubernetes/086-citrix-netscaler-and-kubernetes/01-flow.svg" caption="CPX 被插进 GCP ingress 负载均衡器之后的数据路径：云侧 LB 只负责把流量引到节点，节点上的 CPX 再按 Service/Endpoints 的最新状态做 L4–L7 分发，两者边界清晰才不至于互相打架。" >}}

> 💡 **译注**：为什么是「监听 API Server 事件」而不是读配置文件？因为在 Kubernetes 里 Service、Endpoints 都是持续变化的活对象——Pod 重建、副本扩缩、滚动更新都会改变后端地址集合。如果 CPX 依赖静态配置，每次变更都得有人或某个脚本去同步，很快就会漂移。改为 watch API Server（本质上就是 List-Watch），CPX 自己成为「控制器」：期望状态来自 API 对象，实际状态（VIP、iptables 规则）由它收敛过去。这正是后来 ingress controller 与各类 operator 的共同骨架。

NetScaler CPX 用例在 [Kubernetes 1.3](https://kubernetes.io/blog/2016/07/kubernetes-1-3-bridging-cloud-native-and-enterprise-workloads/) 中得到支持。Citrix 客户与更广泛的企业市场将有机会把 NetScaler 与 Kubernetes 结合起来使用，从而降低把工作负载迁移到云端的阻力。

你可以[在这里](https://www.citrix.com/networking/microservices.html)进一步了解 NetScaler CPX。

## 总结

- 入口是企业上云的第一道坎：Service 与 Pod 网络只解决集群内部，真正把外部流量接进来必须有负载均衡器与控制器配合。
- CPX 的做法是典型的「控制器模式」——不靠人工写配置，而是 watch API Server 事件（Service、Endpoints 的变化），据此重建 VIP 与转发规则，这与今天的 ingress controller 思路一致。
- 两层负载均衡的分工要划清：云厂商的 ingress LB 负责把流量引到节点上，CPX 负责节点内部到具体前端应用的 L4–L7 分发，中间的数据路径插入点是最容易出错的地方。
- 这类合作叙事的可迁移教训是：跨平台集成的难点往往不在功能本身，而在「默认值、变量初始化、事件时序」这些平台假设上，需要两边团队一起验证。
- 文章写于 2016 年，具体资源与 API 版本均已过时；阅读时应把它当作设计模式的注脚，而不是部署指南。
