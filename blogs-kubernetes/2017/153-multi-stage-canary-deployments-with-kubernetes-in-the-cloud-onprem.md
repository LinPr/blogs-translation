# Bitmovin 如何在云端与本地用 Kubernetes 做多阶段 Canary 部署

> 原文标题：How Bitmovin is Doing Multi-Stage Canary Deployments with Kubernetes in the Cloud and On-Prem
> 原文链接：https://kubernetes.io/blog/2017/04/multi-stage-canary-deployments-with-kubernetes-in-the-cloud-onprem/
> 发布日期：2017-04-21
> 原文作者：Daniel Hoelbling-Inzko（Bitmovin）

---

## 核心要点

- Bitmovin 把视频编码服务迁到 Kubernetes 后，实现了「每次主干合并即上线、且零停机」：四阶段 canary 流水线逐级放流量，三道关卡全部通过才进生产层。
- 阶段顺序是 internal（仅内部测试与集成测试套件）→ free（随机 5% 免费用户）→ paid（5% 付费用户）→ production（剩余用户与企业客户，企业客户永不被路由到 canary）。
- 每个 canary 阶段最小 2 副本，约 30 个微服务、每服务最少 10 个 Pod（8 应用 + 2 HAProxy），实际标准配置约 700 个 Pod、150 个 Service。
- 路由不依赖 Service 的负载均衡能力，而是一小簇 HAProxy Pod 读 `X-Traffic-Group` 请求头分流，权重按 5/95 在 canary 与 production 之间分配。
- 为适配裸金属客户，方案只用任意 Kubernetes 都有的能力：不用 `type: LoadBalancer`，改由集群内的 BitmovinAgent 轮询自家 API 拉取编码任务，甚至能在 Minikube 里跑。
- 配套工具用 client-go 写，检查「`tier: service` 的 Service 背后 HAProxy 是否 4 副本、四个下游是否各至少 2 个 endpoint」，不满足就发 Slack 和邮件告警。

## 导读

这是一篇来自用户侧的经验文章，回答一个很实际的问题：既要「每次合并主干就上生产」，又要「客户完全无感、不出事故」，这两件事怎么同时成立。Bitmovin 的答案是把发布拆成四道闸门——内部测试环境、5% 免费用户、5% 付费用户、全量生产——用同一套 Deployment 模板复制出多条 track，再由一簇 HAProxy 按 API Gateway 打上的 `X-Traffic-Group` 请求头把流量分到对应 track。文章交代了这套架构的副本数与规模、给出了 Service 与 HAProxy 配置的真实片段，也讲了他们为什么刻意不用 `LoadBalancer` 类型的 Service：客户机房往往不开外网端口。后半部分是他们围绕这套架构自建的可观测性与一致性工具，以及在裸金属和 Minikube 上的部署经验。读完你能照着复刻一套分级灰度的流水线，也能理解它在规模变大后需要补哪些工具。

---

在多朵公有云上运行大规模视频编码基础设施是件苦差事。在 [Bitmovin](http://bitmovin.com/)，我们过去几年一直做得挺成功，但从工程角度看，这既不令人愉快，也谈不上有趣。

所以，真正说服我们采用 Kubernetes 的主要原因之一，是它对所支持的不同云厂商给出了统一的抽象，以及经过深思熟虑的编程接口。更重要的是，Kubernetes 项目并没有退而求其次去取「最小公分母」方案——它加入了在云上运行容器化工作负载所需且有用的抽象概念，然后把这些概念映射到各家云厂商及其产品上，把那些硬活都干完了。

2016 年中期早期测试中看到的稳定性、速度和运维可靠性，让迁移到 Kubernetes 成了一个不需要犹豫的决定。

而且，Kubernetes 项目一直追求的规模愿景与我们公司自身的目标高度一致，这一点也很加分。瞄准 1,000+ 节点的集群也许是个高远目标，但对我们这样快速成长的视频公司来说，让基础设施有能力支撑未来增长是必需的。另外，在为新基础设施做初步头脑风暴之后，我们立刻就知道自己会运行数量巨大的容器，而一个明确以「在全球规模上工作」为目标的系统，对我们再合适不过。如今随着 [Kubernetes 1.6](https://kubernetes.io/blog/2017/03/kubernetes-1-6-multi-user-multi-workloads-at-scale/) 发布、[支持 5,000 节点集群](https://kubernetes.io/blog/2017/03/scalability-updates-in-kubernetes-1-6/)，我们对自己选择的容器编排系统更有信心了。

在把基础设施跑上 Kubernetes 的测试与迁移阶段，我们对 Kubernetes API 及其整个生态已经相当熟悉。所以当我们考虑把云视频编码服务扩展到客户的机房或客户自己的云环境时，很快就决定用 Kubernetes 作为通用的「云操作系统」来承载这个方案。

仅仅几个月后，这项工作就变成了我们最新的服务：[Bitmovin Managed On-Premise encoding](https://bitmovin.com/managed-on-premise-encoding/)。由于所有 Kubernetes 集群共享同一套 API，把云编码服务改造为也能跑在 Kubernetes 上，就让我们可以向客户的机房部署，而不管底下跑的是什么硬件。借助社区提供的工具（例如 kube-up）和开箱即用的方案（例如 Google Container Engine），任何人都能轻松在自己的基础设施内或自己的云账号里开出一个新的 Kubernetes 集群。

为了给那些部署在裸金属上、可能还没有任何自定义云集成的客户最大的灵活性，我们决定把方案完全建立在「任何 Kubernetes 安装都有、且不需要与周边基础设施集成」的能力之上（它甚至能跑在 [Minikube](https://github.com/kubernetes/minikube) 里！）。我们不依赖 `type: LoadBalancer` 的 Service，主要原因是企业 IT 通常不愿意把端口开到公网，而且并不是每个裸金属 Kubernetes 安装都开箱支持外部供给的负载均衡器。为规避这些问题，我们部署了一个运行在集群内的 BitmovinAgent，它轮询我们自家的 API 来获取新的编码任务，不需要任何网络配置；这个 agent 再用本地可用的 Kubernetes 凭据，通过 Kubernetes API 启动新的 Deployment，在可用硬件上运行编码器。

即使没有完整的云集成，Kubernetes API 提供的这种一致的调度、健康检查和监控能力，也确实让我们能把精力放在「让编码器在容器里跑起来」上，而不是把宝贵的工程资源花在集成一堆不同的 hypervisor、机器供给器和监控系统上。

**多阶段 Canary 部署**

我们第一次接触 Kubernetes API 并不是为了本地部署（On-Premise）编码产品。把容器化的编码工作流建立在 Kubernetes 上，其实是我们在 Bitmovin API 基础设施的开发和上线过程中，看到这个平台有多简单、多强大之后才做出的决定。我们大约四个月前迁到 Kubernetes，它让我们能够为服务提供快速的迭代开发，同时满足零停机部署和稳定「开发到生产」流水线的要求。为此我们设计了一套架构，运行着将近一千个容器，并满足我们第一天就定下的这些要求：

1. 对客户零停机部署
2. 每次 git 主干推送都持续部署到生产
3. 已部署服务对客户保持高稳定性

显然第 2 点和第 3 点是互相矛盾的：如果每个合并的功能都立刻部署到生产，我们如何保证这些发布没有 bug、不会给客户带来负面影响？

为了化解这个矛盾，我们为每个微服务设计了一条四阶段的 canary 流水线：一边向生产部署，一边把变更挡在客户视线之外，直到新构建在生产环境中证明自己可靠且正确。

一旦有新构建被推送，我们先把它部署到一个只对内部测试和集成测试套件开放的内部阶段。内部测试套件通过、QA 报告没有问题、我们也没有检测到异常行为之后，就把新构建推到 free 阶段——这意味着 5% 的免费用户会被随机分配到新构建上。在这个阶段待一段时间后，构建被晋升到下一个阶段，把 5% 的付费用户路由过去。只有在成功通过全部三道关卡之后，构建才被部署到 production 层，接收剩余所有用户以及企业客户的流量；企业客户不属于付费桶，他们的流量永远不会被路由到 canary 轨道。

这套设计默认就让我们的 Kubernetes 安装规模相当大，因为所有 canary 层的最小副本数都是 2。由于我们目前往集群里部署约 30 个微服务（还在增长），每个服务加起来最少 10 个 Pod（8 个应用 Pod + 至少 2 个做 canary 路由的 HAProxy Pod）。而实际上我们偏好的标准配置通常是 2 个 internal、4 个 free、4 个 others、10 个 production Pod，加上 4 个 HAProxy Pod——总计约 700 个 Pod。这也意味着我们至少运行着 150 个 Service，为底层的微服务 canary 层提供固定的 ClusterIP。

一个典型的部署长这样：

| Service（ClusterIP） | Deployment | Pod 数 |
| --- | --- | --- |
| account-service | account-service-haproxy | 4 |
| account-service-internal | account-service-internal-v1.18.0 | 2 |
| account-service-canary | account-service-canary-v1.17.0 | 4 |
| account-service-paid | account-service-paid-v1.15.0 | 4 |
| account-service-production | account-service-production-v1.15.0 | 10 |

生产轨道上 Service 定义的 label selector 大致如下：

```yaml
apiVersion: v1
kind: Service
metadata:
  name: account-service-production
  labels:
    app: account-service-production
    tier: service
    lb: private
spec:
  ports:
  - port: 8080
    name: http
    targetPort: 8080
    protocol: TCP
  selector:
    app: account-service
    tier: service
    track: production
```

在 Kubernetes Service 之前、负责对服务的不同 canary 版本做负载均衡的，是一小簇 HAProxy Pod，它们从 Kubernetes [ConfigMap](/docs/tasks/configure-pod-container/configmap/) 获取 `haproxy.conf`，内容大致是这样：

```
frontend http-in
  bind *:80
  log 127.0.0.1 local2 debug

  acl traffic_internal   hdr(X-Traffic-Group) -m str -i INTERNAL
  acl traffic_free       hdr(X-Traffic-Group) -m str -i FREE
  acl traffic_enterprise hdr(X-Traffic-Group) -m str -i ENTERPRISE

  use_backend internal   if traffic_internal
  use_backend canary     if traffic_free
  use_backend enterprise if traffic_enterprise
  default_backend paid

backend internal
  balance roundrobin
  server internal-lb  user-resource-service-internal:8080 resolvers dns check inter 2000

backend canary
  balance roundrobin
  server canary-lb    user-resource-service-canary:8080 resolvers dns check inter 2000 weight 5
  server production-lb user-resource-service-production:8080 resolvers dns check inter 2000 weight 95

backend paid
  balance roundrobin
  server canary-paid-lb user-resource-service-paid:8080 resolvers dns check inter 2000 weight 5
  server production-lb user-resource-service-production:8080 resolvers dns check inter 2000 weight 95

backend enterprise
  balance roundrobin
  server production-lb user-resource-service-production:8080 resolvers dns check inter 2000 weight 100
```

每个 HAProxy 都会检查一个由我们的 API Gateway 打上的请求头 `X-Traffic-Group`，它决定该请求属于哪一类客户桶。基于这个值，请求被决定去某个 canary Deployment，还是去 production Deployment。

下图把「四道闸门」和「请求头驱动的分流」这两件事放在一起：新构建沿上面的台阶逐级晋升，而每一次请求由 HAProxy 按 `X-Traffic-Group` 决定落在哪一级。

{{< figure src="/images/posts/kubernetes/153-multi-stage-canary-deployments-with-kubernetes-in-the-cloud-onprem/01-canary-tiers.svg"
    caption="四级 canary track 与请求路由：构建自上而下逐级晋升，流量由 API Gateway 打上的 X-Traffic-Group 决定进入哪条 track，canary 与 production 之间再按 5/95 加权。" >}}

> 💡 **译注**：为什么把灰度判断放在请求头而不是 Service 的 selector 上？Kubernetes 的 Service 只按 label 选 Pod，本身没有「按用户比例分流」的能力——同一个 Service 后面的 Deployment 是平权的。要在不改客户端的前提下做到「同一批用户始终命中同一版本」，就得把「用户属于哪个桶」的判定提前到 API Gateway，用请求头承载这个身份，再由 HAProxy 做有状态的路由决策。代价是 HAProxy 从「可选组件」变成了每请求上的关键路径，所以它必须有足够副本并被纳入健康检查。

显然，在这样的规模下，kubectl（虽然仍是我们日常操作集群的主要工具）并不能很好地让我们总览一切是否按预期运行、哪些服务副本过多或过少。

由于我们做蓝绿部署，有时会在新版本起来后忘记关掉旧版本，于是某些服务可能副本过多；在 kubectl 列出的 25 个 Deployment 里找出这类问题，至少可以说并不轻松。

所以，像 Kubernetes 这样高度 API 驱动的容器编排器对我们真是天赐之物，因为它让我们能写工具来处理这些事。

我们写的工具有的直接基于 kubectl（例如 bash 脚本），有的直接与 API 交互并理解我们这套特殊架构，从而给我们一个系统的快速总览。这些工具大多用 Go 配合 [client-go](https://github.com/kubernetes/client-go) 库写成。

其中一个工具值得一提，因为它基本上是我们一眼看清服务健康状况的唯一手段。它会遍历我们所有带 `tier: service` selector 的 Kubernetes Service，检查配套的 HAProxy Deployment 是否可用、所有 Pod 是否都在 4 副本下运行；它还会检查 HAProxy 后面的 4 个 Service（internal、free、others 和 production）是否各有至少 2 个 endpoint 在运行。只要有任一条件不满足，我们立刻会在 Slack 和邮件里收到通知。

用我们之前的编排器管理这么多 Pod 非常不可靠，overlay 网络经常出问题。Kubernetes 则不然——即使为测试目的把当前工作负载翻倍也能顺利跑起来，总体而言，自从装上它，集群就一直像钟表一样精准运行。

切换到 Kubernetes 的另一个好处是，除了 API 之外还有 Kubernetes 资源描述规范可用（我们此前用 API 写过一些内部部署工具）。这让我们可以用一个 Git 仓库保存所有 Kubernetes 规范，其中每条 track 都从公共模板生成，只保留 canary 轨道和名字这类可变部分的占位符。

对集群的所有改动都必须通过修改这些资源规范的工具来完成，并自动提交到 git。这样每当发现问题，我们都能调试基础设施在一段时间内经历了哪些变更。

总结本文——通过把基础设施迁移到 Kubernetes，Bitmovin 能够获得：

- 零停机部署，让客户可以 7×24 不间断编码
- 快速的开发到生产周期，让我们更快交付新特性
- 多级质量保障，以及对生产部署的高置信度
- 跨云架构和本地部署的统一抽象
- 稳定可靠的健康检查与服务调度
- 围绕基础设施的自定义工具，用于检查和验证系统
- 部署历史（git 中的资源规范 + 自定义工具）

我们要感谢 Kubernetes 社区在这个项目上所做的出色工作。项目前进的速度简直令人屏息！在如此多样的环境中维持如此高的质量和健壮性，确实令人惊叹。

- 在 [Stack Overflow](http://stackoverflow.com/questions/tagged/kubernetes) 上提问（或回答问题）
- 加入面向布道者的社区门户 [K8sPort](http://k8sport.org/)
- 在 [GitHub](https://github.com/kubernetes/kubernetes) 上参与 Kubernetes 项目
- 在 Twitter 上关注 [@Kubernetesio](https://twitter.com/kubernetesio) 获取最新动态
- 在 [Slack](http://slack.k8s.io/) 上与社区交流
- [下载](http://get.k8s.io/) Kubernetes

---

## 总结

- **核心是把「发布」和「暴露」拆成两件事。** 代码合并即部署，但部署不等于所有客户都能看到——四条 track 由同一份模板生成，流量按客户分组逐级放开。这解决了「持续交付」与「生产稳定」的表面矛盾：矛盾来自把两者当成同一个动作。

- **灰度单位是「用户桶」而不是「请求比例」。** 分流依据是 API Gateway 打在请求头上的 `X-Traffic-Group`，HAProxy 据此选 backend，再在 canary 与 production 之间按 5/95 加权。企业客户被显式排除在 canary 之外，因为他们不在付费桶里——这个设计让「VIP 永不吃新版本的亏」成为架构属性，而不是流程约束。

- **副本数是这套架构的隐性成本。** 每多一条 track 就多一份最小副本；30 个微服务 × 每个至少 10 个 Pod，加上 HAProxy，轻松到 700 个 Pod。想复刻这套方案，先算清集群容量和镜像拉取开销，别只盯着 HAProxy 配置。

- **刻意不用 `LoadBalancer` 是个重要的取舍。** 客户机房常常不开公网端口，裸金属也未必支持外部 LB。改用集群内 agent 主动轮询外部 API 拉任务，牺牲了「服务端主动推送」的实时性，换来的是在任何 Kubernetes 上都能装——包括 Minikube。

- **规模一大，kubectl 就不够了。** 蓝绿部署遗留的旧 Deployment 会让副本数悄悄偏多，靠肉眼看 25 个 Deployment 找不出来。他们的做法是用 client-go 写一个「结构感知」的健康检查：`tier: service` 的 Service 后面 HAProxy 是否 4 副本、四个下游是否各 ≥2 个 endpoint，异常直接告警。

- **资源规范进 git 是这套流水线的地基。** 所有变更只能通过改规范文件完成并自动提交，于是「基础设施过去发生过什么」变成可回溯的提交历史——没有这一条，多阶段灰度出问题时你无法定位是哪次变更引入的。

一句话：多阶段 canary 的难点不在分流算法，而在「让每次变更都可回滚、可观察、可追责」的工程配套。
