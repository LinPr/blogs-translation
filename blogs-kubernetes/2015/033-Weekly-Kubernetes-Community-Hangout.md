# Kubernetes 社区周会纪要 —— 2015 年 7 月 31 日

> 原文标题：Weekly Kubernetes Community Hangout Notes - July 31 2015
> 原文链接：https://kubernetes.io/blog/2015/08/Weekly-Kubernetes-Community-Hangout/
> 发布日期：2015-08-04

---

## 核心要点

- 私有 registry 演示给出的土办法是：把 docker-registry 跑成 RC/Pod/Service，在每个节点上跑一个代理，让容器统一通过 `localhost:5000` 拉镜像，从而绕开当时的镜像拉取认证难题。
- 会上对这条路线提出了三个质疑：能不能用 GCS/S3 做后端、该不该每节点跑一个真实的、由对象存储支撑的 registry、以及用 DNS 取代 localhost 是否更好。
- 大集群议题已进入实际测试阶段：Samsung 关心 O(1000) 节点规模并已在 AWS 上动手，Red Hat 也有兴趣但明确要求先出测试计划。
- Resource API 提案（issue #11951）试图让 apiserver 直接回答 pod 的资源信息，讨论集中在快照、时间序列、聚合值三种数据形态的选择上。
- 容器化 kubelet 有两个具体阻碍：Docker 的 mount propagation 需要 Red Hat 带 patch，以及 boot-docker / system-docker 双运行时的引导问题；Web UI 则倾向从主干拆出、以容器镜像形式随发布流程构建。

## 导读

这篇纪要比上一周更务实：没有宏大方向，全是「这件事卡在哪」。四个议题分别对应四个后来都成真的方向——节点本地 registry 代理、千节点规模验证、metrics 接口、以及把 Web UI 从主干剥离。最有价值的是那些被记录下来的反对意见，例如「kube-in-docker 很好但不是关键，先做小事」和「用 DNS 取代 localhost 意味着要拆镜像字符串」。读完你能看到 2015 年社区是怎么在没有 metrics-server、没有 containerd、没有独立 dashboard 仓库的情况下，一点点把这些零件拆出来的。

---

2015 年 8 月 4 日，星期二

每周 Kubernetes 贡献社区都会通过 Google Hangouts 线上聚会。我们希望任何感兴趣的人都能了解这个论坛上讨论了什么。

以下是今天会议的纪要：

- 私有 registry 演示 —— Muhammed
  - 把 docker-registry 跑成 RC/Pod/Service
  - 在每个节点上跑一个代理
  - 通过 localhost:5000 访问
  - 讨论：
    - 有机会时是否应该用 GCS 或 S3 做后端？
    - 在每个节点上跑一个由 `$object_store` 支撑的真实 registry
    - 用 DNS 而不是 localhost？
      - 要拆解镜像字符串吗？
      - 更像是 DNS 策略？
- 运行大集群 —— Joe
  - Samsung 很想看到 O(1000) 的大规模
    - 从 AWS 开始
  - Red Hat 也有兴趣 —— 需要测试计划
  - 下周的计划：讨论 working group
  - 如果你有兴趣加入关于集群可扩展性的讨论，请发邮件到 joe@0xBEDA.com
- Resource API 提案 —— Clayton
  - 新东西希望对资源有更多信息
  - 关于 resources API 的提案 —— 向 apiserver 询问 pod 的信息
  - 反馈请发到：#11951
  - 关于快照、时间序列、聚合值三者的讨论
- 容器化的 kubelet —— Clayton
  - 有一个待处理的 PR
  - Docker 的 mount propagation —— Red Hat 带着补丁
  - 系统整体引导方面有重大问题
    - 双份：boot-docker / system-docker
  - kube-in-docker 确实很好，但可能不是关键
    - 先做小事情以取得进展
    - 继续对 docker 施压
- Web UI（preilly）
  - Web UI 现在是什么状态？
    - 可以把它拆出去
    - 把它当作容器镜像使用
    - 在 kube 发布流程中构建镜像
    - 再 vendor 回来？也许，也许不。
  - DNS 会被拆出去吗？
    - 相反，可能会集成得更紧
  - 其他可能拆出去的东西：
    - apiserver
    - clients

下图示意这次讨论里私有 registry 方案的两种走向——节点本地代理，与每节点直连对象存储的 registry：

![两条路线共享同一个目标（让 kubelet 从本地地址拉到镜像），差别在于代理后面接的是什么：接一个上游 registry，还是接每节点自己的对象存储后端。](/images/posts/kubernetes/033-Weekly-Kubernetes-Community-Hangout/01-compare.svg)

> 💡 **译注**：为什么 2015 年要在每个节点上跑一个 registry 代理？因为当时 kubelet 的镜像拉取认证能力很有限：凭据得放在节点上，而各节点共享同一套凭据既不安全也不好轮转。把 registry 伪装成 `localhost:5000` 之后，认证问题就被降级成「节点本地的信任问题」——kubelet 以为自己在拉一个不需要认证的本地镜像。这条思路一直延续到今天的 `kubelet` 凭据提供者（credential provider）与节点级镜像缓存；而会上提出的「用 DNS 取代 localhost」其实是在问：能不能不靠固定端口约定，改用服务发现来定位 registry，但那要求解析镜像引用里的 host 部分，也就是他们说的「拆解镜像字符串」。

- [←上一篇](https://kubernetes.io/blog/2015/07/the-growing-kubernetes-ecosystem/)
- [下一篇→](https://kubernetes.io/blog/2015/08/using-kubernetes-namespaces-to-manage/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **节点本地 registry 代理是用架构换认证复杂度**。它把「集群级凭据分发」变成「单机信任」，代价是每节点多一个守护进程和一块镜像缓存，这也是后来节点镜像缓存方案的雏形。
- **大规模验证要先有测试计划**。Samsung 已经在 AWS 上动 O(1000) 的测试，Red Hat 有兴趣但要先看到计划——这说明「能跑一千节点」在当时仍是待验证命题，不是既定事实。
- **Resource API 的真问题不是接口，是数据形态**。快照、时间序列、聚合值对应完全不同的存储与查询成本，选错一种后面很难改；这个分歧就是后来 metrics 接口分层的起点。
- **容器化 kubelet 卡在两个底层依赖**：mount propagation 需要内核与 Docker 两侧配合，双运行时（boot-docker / system-docker）则让引导顺序变成一个鸡生蛋问题。
- **「先做小事、持续对上游施压」是当时对 kube-in-docker 的务实判断**。一个技术上漂亮但依赖外部进展的方案，正确做法是拆出能独立推进的部分先落地。
