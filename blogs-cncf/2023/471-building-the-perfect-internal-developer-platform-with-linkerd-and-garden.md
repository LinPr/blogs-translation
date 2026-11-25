# 用 Linkerd 与 Garden 构建理想的内部开发者平台

> 原文标题：Building the perfect internal developer platform with Linkerd and Garden
> 原文链接：https://www.cncf.io/blog/2023/07/31/building-the-perfect-internal-developer-platform-with-linkerd-and-garden/
> 发布日期：2023-07-31

---

## 核心要点

- 内部开发者平台（IDP）的核心价值是消除「想要」到「交付」之间的等待：开发者一条 `garden dev` 就能拿到数据库、消息中间件与自己的微服务套件。
- 分工明确：**Garden 负责构建、测试、部署到 Kubernetes，Linkerd 负责可观测性、安全与韧性**。
- 每个团队应拥有自己的集群；Garden 的 Config Template 用 5 行声明即可从源码构建镜像并部署到团队集群，集群不存在时会自动创建。
- Linkerd 的多集群实现对服务透明，带来两个直接收益：集群故障时无感切换，以及基于延迟的流量拆分与故障注入。
- Linkerd 的「黄金指标」（成功率、流量、延迟）装上即得，Civo 等云厂商已把 Linkerd 作为开箱即用的附加组件。
- 多集群共享同一个 trust anchor，可在各集群之间加密并验证身份，云上、混合与本地集群都能用同一份信任根。

## 导读

这篇文章讨论的是一个常见的落地困境：开发者本机跑 Docker Compose，生产跑 Kubernetes，两边的差异只能靠「在我机器上是好的」来填补。作者的方案是把「生产等价环境」直接发给每个团队——一个属于团队自己的集群，加上一层能透明跨集群的服务网格。文章用自动售货机（automat）的比喻讲 IDP 的意义，然后分别介绍 Garden 的自助交付体验与 Linkerd 的多集群能力，最后与 Helm Chart 做了边界对比。读完你能判断：这套组合解决的是哪一类问题，以及「给每个团队一个集群」的代价在哪里。

---

1950 年代的自动售货餐厅（automat）是个奇迹。它是一台供应热食的自动售货机，也是一家没有服务员的餐厅，是现代技术的奇迹。人们第一次可以自助取餐，不必等服务生来点单，也不必等厨房备餐。

就像 automat 一样，*内部开发者平台*（internal developer platform）消除了「想要」到「交付」之间的体验边界。如果你——开发者——想要拉起一个数据库、一个消息中间件和你的微服务套件，并且要在任意云、混合与本地拓扑上都具备网络级可观测性，那只需要一条命令：`garden dev`。开发者无需申请就能拿到所需资源。

内部开发者平台（IDP）是一个自助式平台，让开发者能够构建、测试并部署自己的应用，而不必等运维团队为他们准备资源。

没有 IDP 的本地开发，就像自己采购、备菜、下厨。工作量很大，而且很难做好。

只用两个工具，我们就能把开发体验变成一头高度可观测、V8 引擎般喷火的猛兽——它以开发者习惯的方式与之对接，而不必陷进 Kubernetes YAML 那片玫瑰丛般的复杂性里。你说这不可能？有 Linkerd 和 [Garden](https://garden.io/) 就可能。

## TL;DR：为你的内部开发者平台（IDP）配一张服务网格

Linkerd 对厂商无关多集群的支持，让一个自助式 IDP 既能与生产等价，又在体感上轻盈如薄纱。Linkerd 抹平了可观测性、安全与韧性上的痛苦，Garden 抹平了构建、测试与部署到 Kubernetes 的痛苦。

- 开发者仍在用 Docker Compose 在本地开发微服务
- 因为 Kubernetes manifest 是一长串复杂的祷文，围绕它已经长出了一整个配套产业。但这也带来代价：隔离地测试服务很难；开发者的笔记本是不一致的宠物而非牛群；工作负载以及承载它们的节点本应与生产一致。
- 解决方案：给每个团队一个集群。

> 💡 **译注**：为什么是「一个集群」而不是「一个 namespace」？因为需要被隔离的不只是对象，还有控制面本身：CRD、准入 webhook、控制器版本、节点池与网络策略，这些在共享集群里要么互相污染，要么只能靠 RBAC 与 NetworkPolicy 精雕细琢地维持，成本随团队数量非线性上升。代价也很真实——每个集群都要单独付控制面费用、单独做升级与备份。所以这条建议适合「团队数量有限、且平台团队有能力做集群即代码」的组织；如果一年只有两个团队，namespace 加资源配额仍然是更划算的起点。
- 把天堂带到人间
- *平台团队*（Platform Team）的兴起，孵化出一批批提供给开发者的开发栈。这些栈是*灵活的抽象*，把生产环境的能力带到开发者机器上，而免去那些折腾。
- 在 Garden 里，这个抽象只需 5 行就能从源码构建镜像并部署到 bravo 团队的 K8s 集群！如果目标集群不存在，它会被自动创建。开发者看不到的是：让这一切*自动生效*、且无需任何现成集群或资源的 Terraform 程序、Dockerfile 与 Kubernetes manifest。

```
  kind: RenderTemplate
template: k8s-container
name: my-service
team: bravo
inputs:
  containerPort: 8080
  servicePort: 80
```

- 通过给团队提供他们自己拥有的、有韧性的平台，开发者得以以思维的速度前进

团队拿到的是一个可用来构建应用、也可按需定制的同像（homoiconic）平台。借助 Linkerd 的多集群支持，团队可以跨多个集群工作，甚至跨多个云与本地数据中心，如同在单一集群里一样。

- Linkerd + Garden = ❤️

下图把这条自助交付链路串起来：

{{< figure src="/images/posts/cncf/471-building-the-perfect-internal-developer-platform-with-linkerd-and-garden/01-idp-flow.svg"
    caption="开发者只写目标状态，Garden 负责渲染并按依赖顺序建集群、部署，Linkerd 在集群之上提供多集群连通与黄金指标。" >}}

## Linkerd 在自助式开发者平台中的位置

有了 Kubernetes，我们把一台台独立的计算机抽象成了牛群。自计算诞生以来，我们一直在朝着越来越大、越容易推理、部署与维护的提喻（synecdoche）演进。只剩下一头神圣的牛还站着：Kubernetes 集群。

在金融服务公司 Lunar，团队被组织成小队（squad）——「小型、解耦、自包含且自治的团队，[它们] 掌握自己的命运」。把 automat 式的便利带给你的开发者，意味着要彻底重新思考自助模型，一路重新思考到集群本身。

> 我们现在可以把生产集群当作牛而非宠物来对待，或者更准确地说，当作牛群。给这个团队点个大大的赞！🙌 [1](https://twitter.com/phennex/status/1470377278047924232?ref_src=twsrc%5Etfw)
>
> *—— 𝚔𝚊𝚜𝚙𝚎𝚛 𝚗𝚒𝚜𝚜𝚎𝚗 (@phennex)*[12 月 13 日](https://twitter.com/phennex/status/1470377278047924232?ref_src=twsrc%5Etfw)

现在团队拥有自己那套与生产相似的集群，可以用它来构建、测试与部署应用。[与生产相似的开发环境](https://garden.io/blog/production-like-dev-environments)对团队的操作效率至关重要。

（原文此处配有一张 Wardley Map：一个敏捷组织从一堆 bash 脚本演进到完整内部开发者平台、并采纳服务网格的过程。）

## 多集群为内部开发者平台带来的优势

据 Buoyant 的 Linkerd 维护者 Alejandro Pedraza 说，安全、韧性与可靠性是多集群三大支柱性的收益。我们会讲其中两个，再附赠第三个——运行微服务时用 Linkerd 就能得到的可观测性。

Linkerd 的多集群实现对服务是透明的。对开发者来说有两个关键收益：

- **轻松故障切换**：如果一个集群出毛病或不可访问，可以把它删掉而不影响开发者的生产力。服务也可以被*测试*于恶劣网络条件下，这在开发者的笔记本上做不到。你的开发环境应当始终呈现这种程度的现实：全球网络起伏的山丘与河谷，以及当这片原始地貌发生变化时应用的表现。
- **延迟；流量拆分与故障注入**：随着 Vercel、Cloudflare、Fly.io 这类平台即服务商的推动，边缘计算已成大势。借助 Linkerd 的网络级黄金指标与流量拆分能力，开发者可以运行金丝雀发布，让流量自动触达离用户尽可能近的位置。

#### 可观测性

安装 Linkerd 只需几分钟，Civo 等一些云厂商还直接把 Linkerd 作为开箱即用的附加组件提供。平台团队会希望利用基础设施即代码的可组合特性，把「一个集群 + 它的微服务套件」提供给任意团队，Linkerd 的「黄金指标」即刻可用。黄金指标是集群中应用的成功率、流量与延迟。

#### 韧性

多集群服务对任意单个集群的故障都具有韧性。如果一个集群挂了，服务仍然可用。平台团队提供一份跨多个集群的 kubeconfig，开发者就能像依赖生产一样依赖自己的测试环境。无需专门培训，本地除 Linkerd 与 Garden 之外也不需要装别的工具。

#### 安全

共享的 trust anchor 让集群之间可以加密并验证身份。对平台团队来说，云端、混合与本地集群可以共享这同一个可信来源。

服务可以按平台团队偏好的任意拜占庭式拓扑被镜像与切分。在团队自有的集群下，安全边界从开发者工作中那些重要的任务上退开了。

### Garden 的自助式开发者体验

#### 开发者速度

开发者速度是平台团队的北极星。开发者在小而坚韧、独立的团队里跑得最快——每个团队照料自己的工具、服务与集群花园。把权限推向不可见之处，开发者就能以思维的速度前进。

Lunar 的小队是「团队掌握自身命运之后会发生什么」的理想范例：它们变得有创造力地独立。业界对微服务的反弹趋势，本质上是「没能按团队希望的方式与之对接」的症状，而不是你的 YAML 花园里那些细节没照料好。

## Config Template

如果你和云原生版图沾过边，那你一定很熟悉 Helm chart。拿它来对比 IDP 的 Config Template 很合适，因为 Helm chart 也是一种模板化抽象，只不过它纯粹作用于 Kubernetes 资源。

Config Template 和 Helm Chart 的 values.yaml 一样，向你的开发者团队暴露键值字段。但与 Helm Chart 不同的是，Config Template 能利用 Garden 广泛的插件目录，从而提供：

- 一份 Terraform 配置，用于在任意云上创建集群
- 从同一个集群取到的 kubeconfig，可在开发者笔记本上直接使用
- 在这个同一集群内启动的 Redis Helm chart，凭据已准备好，可直接接收 pub/sub 消息
- 团队按需定制的微服务套件
- 针对这些服务的测试

以上全部按依赖顺序执行，并在整个 SDLC 范围内共享缓存。

{{< figure src="/images/posts/cncf/471-building-the-perfect-internal-developer-platform-with-linkerd-and-garden/02-compare.svg"
    caption="Helm Chart 的抽象边界在 Kubernetes 资源内；Config Template 把「集群、中间件、微服务、测试」整体当作一个可渲染单元。" >}}

我们还可以更进一步：初始化新集群，然后把它绑定到你现有的集群拓扑上。开发者只需要等集群创建一次，之后就可用上网络级黄金指标、多集群故障切换与延迟感知的服务。把这种自动化，以及数据库、服务与编排的广度与深度都做到与生产一致，在一台开发者笔记本上是不可能实现的。

### 把开发者速度与生产级可靠性带进你的内部开发者平台

如果你想自己试一下，几分钟内就能用上 Garden 与 Linkerd。前往仓库[构建你自己的集群与微服务栈](https://github.com/worldofgeese/multicluster-linkerd-garden-example)，消息中间件与测试都已备好。

### 结论

大多数平台团队面对的问题，其实就是 CNCF 版图的*庞大规模*。解决方案*不是*外科医生那一套 Cronenburg 式的器具，而是少数几件轻度交织的工具，就能给前台与后台提供一个简单、全覆盖的方案。

访问 Garden 的博客，了解更多关于在组织中[提升开发者速度](https://garden.io/blog/developer-velocity)的内容；也欢迎滑进 [Garden 的 Discord](https://go.garden.io/discord)，加入我们这群可爱的 Garden 社区。

---

## 总结

- **问题定义清晰**：本地 Docker Compose 与生产 Kubernetes 之间的落差，是所有「在我机器上是好的」问题的源头。作者的处方是「给每个团队一个与生产相似的集群」，而不是让开发者模拟生产。
- **两个工具的分界线**：Garden 管交付链路（渲染、建集群、按依赖顺序部署、缓存、测试），Linkerd 管运行期（多集群连通、黄金指标、流量拆分、mTLS）。这条分界线值得记住，因为二者功能并不重叠。
- **多集群的真实代价**：文章强调「删掉一个坏集群不影响生产力」，却没展开运维成本——集群数量一多，Terraform 状态、kubeconfig 分发、trust anchor 轮换都会成为新的负担，这部分恰恰是平台团队要自己承担的。
- **Config Template 与 Helm Chart**：Helm 的抽象边界止于 Kubernetes 资源；Config Template 能先建集群再部署应用，这是「一条命令跑通」的关键差异。
- **一句话**：IDP 的成败不在工具数量，而在能否让开发者不必理解 Kubernetes 的 YAML 就能拿到与生产等价的环境。
