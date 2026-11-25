# Kubernetes 1.28：sidecar 的复仇？

> 原文标题：Kubernetes 1.28: revenge of the sidecars?
> 原文链接：https://www.cncf.io/blog/2023/08/30/kubernetes-1-28-revenge-of-the-sidecars/
> 发布日期：2023-08-30

---

## 核心要点

- Kubernetes 1.28 把「sidecar KEP」（KEP-753）以 alpha 形式落地：给 init 容器新增 `restartPolicy: Always`，sidecar 自此成为 API 里的一等概念。
- 新语义解决了长期存在的两个痛点：sidecar 不再阻塞 Job 正常终止，也不再与主容器发生启动竞态。
- 顺带可以拆掉两处 hack：靠 `postStart` 钩子排序容器、以及用默认容器让 `kubectl logs` 显示业务日志。
- 副作用仍然存在：改 sidecar 必须重启整个 Pod（Pod 不可变）；sidecar 的资源占用在 `kubectl` 里一眼可见，观感比共享库差得多。
- 这个 KEP 从 2019 年立项，历经四年争论、停滞与重新设计才进入 1.28，在社区里已成内部梗。

## 导读

这是一篇面向平台工程师的概念梳理：sidecar 到底是什么、它为什么在云原生里如此重要、目前用起来有哪些坑，以及 Kubernetes 1.28 究竟改了什么。作者 William Morgan 是 Linkerd 所属公司 Buoyant 的 CEO，他没有把 1.28 当作万能药——新特性确实消掉了两个最疼的问题（Job 无法终止、启动竞态），但「升级 sidecar 得重启整个 Pod」和「资源占用太显眼」这两点依然无解。

读完之后你会清楚：sidecar 的价值不在于「多跑一个容器」，而在于「在同一个运维与安全上下文里、不改应用代码就能增强应用」；而它长期被诟病的地方，多半来自 Pod 不可变模型与可见性，而不是 sidecar 模式本身。

---

如果你在用 Kubernetes，多半已经听过 *sidecar* 这个词。这个概念是云原生生态里若干重要能力的基石，其中最著名的就是服务网格。但可能让你意外的是：Kubernetes 自身一直没有内建的 sidecar 概念——至少直到现在为止。随着「sidecar KEP」在即将发布的 Kubernetes 1.28 中千呼万唤始合入，这一点终于要改变了：sidecar 被正式引入 Kubernetes API。

但这个 KEP 到底意味着什么？本文带你走一遍需要知道的全部内容：sidecar 是什么、好在哪、糟在哪，以及 Kubernetes 1.28 改变了什么。

## Pod、容器与 init 容器

在深入 sidecar 之前，先确认我们对 Kubernetes 如何组织应用组件的基本理解。

Kubernetes 中执行与寻址的核心单元是 *Pod*。一个 Pod 包含一个或多个容器。每个 Pod 会被分配一个唯一 IP 地址，Pod 内的所有容器共享这个 IP。容器可以各自监听不同端口，但它们都绑定到这个 IP、都属于这个 Pod——Pod 死了，它们一起死。

以 Pod 为基本构件，Kubernetes 又在其上提供了数量庞大的构造：复制 Pod、组织 Pod、管理 Pod 变更、给 Pod 命名、让它们互相通信等等。但对今天的讨论来说，我们并不需要理解 Pod 是*如何被使用*的，只需要知道它是大多数 Kubernetes 构造的核心积木。

虽然不同 Pod 可能有不同属性，但在 Kubernetes 眼里并不存在不同的 Pod「类型」。Pod 就是 Pod。容器则不然：Kubernetes 识别两种类型的容器——普通容器和 *init 容器*。

顾名思义，init 容器在 Pod 初始化阶段运行，早于 Pod 进入可用状态。init 容器被期望会终止；当 Pod 内所有 init 容器都终止后，普通（非 init）容器才开始运行。普通容器在全部 init 容器完成后启动，通常一直运行到 Pod 本身被终止为止。（对 Job 这类预期完成即终止的工作负载存在例外，但这是最常见的模式。）

*Kubernetes Pod 内的容器顺序。init 容器按序先跑，随后普通容器并行运行直至终止。*

init 容器与普通容器的这个区分，正是 Kubernetes 1.28 解锁的新 sidecar 能力的关键。不过在展开之前，先来看看 sidecar 本身。

## 那么，什么是 sidecar？

在迄今为止的整个 Kubernetes 历史中，sidecar 一直只是一个模式的名字，而不是 Kubernetes 的真实特性。sidecar 是运行在「主应用容器旁边」的容器，就像摩托车的边车一样挂在侧面。这纯粹是一种约定——「sidecar 容器」与其他容器之间唯一的区别，就是它干的事不同。

但「一个容器可以跑在另一个容器旁边」这个想法，为什么如此有趣、如此值得单独命名？因为 sidecar 模式提供了非常强大的东西：**一种在运行时增强应用、却不要求改代码的方式，同时与应用本身运行在相同的运维与安全上下文里。** 这句话是理解 sidecar 威力的关键，我认为也是理解 Kubernetes Pod 模型威力的关键。

*在运行时增强应用而不改代码。* sidecar 让你能给应用加功能，而不需要重新编译应用、链接新库或以任何方式改动它。这意味着不仅开发者不必参与，而且 sidecar 能与任何语言编写的应用协作。

*同时与应用运行在相同的运维与安全上下文里。* 这才是真正强大的部分。因为 sidecar 跑在同一个 Pod 里（而不是系统别处），它实际上被当作应用的一部分对待。sidecar 挂了，等价于它所在的 Pod 挂了；sidecar 被攻破，影响范围局限于该 Pod；sidecar 狂吃资源，就等同于应用自己吃了这些资源。Kubernetes 处理这些情况的所有机制，对启用了 sidecar 的应用无需任何改动即可适用。

「我可以增强应用而不用惊动开发者」加上「我可以把这些增强与应用同等对待」——这个组合对平台所有者是极大的利好，尤其是因为服务网格这类 sidecar 项目提供的大多数增强属于*平台特性*，而非业务逻辑。

Kubernetes 里 sidecar 的常见例子包括：为应用容器做埋点、把数据上报到中心指标存储的指标 agent，或抓取容器日志并转发到别处的日志聚合器。但 sidecar 最主要的应用场景，大概还是服务网格。

服务网格用 sidecar 模型给每个 Pod 加一个网络代理。这些 sidecar 拦截进出应用的所有 TCP 连接，对连接上的请求「做点什么」，从而实现一长串令人印象深刻的能力——这些代理可以提供 Pod 间的双向 TLS、按组件粒度的细颗粒 HTTP 指标、请求重试、透明的跨集群通信等等。这些代理具体是什么，在不同实现中差异很大。许多服务网格使用流行的 Envoy 项目，但 Linkerd 用的是用 Rust 编写的超轻量「micro-proxy」，这种方案在提升性能与安全性的同时大幅降低了复杂度与资源消耗。（关于[我们为什么选择 Rust](https://linkerd.io/2020/12/03/why-linkerd-doesnt-use-envoy/)，可以读更多。）

sidecar 模型的威力意味着：Linkerd 这样的服务网格不仅能透明地加上这些能力，还能随应用一起伸缩，且不会给集群引入单点故障。

## 我们真的需要 sidecar 吗？网络层不能做这件事吗？

尽管很流行，sidecar 一直是个有争议的话题。对从应用或平台所有者背景接触服务网格的人来说，sidecar 模型的价值很清晰：你获得了共享库的好处，却几乎没有它的缺点。这基本上就是我上面表达的观点。

但对那些认为服务网格属于*网络层*的人来说，「L7 网络逻辑应该贴近应用，而不是『放进内核』，或者至少不该是『我看我的应用时看不见的地方』」——这与应用和网络之间的传统关系相悖。毕竟，每次你 `kubectl` 看一个 Pod，服务网格的 sidecar 就在那儿盯着你！从网络视角看，这像是一种怪异且不受欢迎的侵入。

事实上，这种分歧随着「无 sidecar」服务网格的出现而走向高潮。撇开这些方案附带的夸张营销不谈（我们会用名为 eBPF 或 HBONE 之类的奇迹技术「解决服务网格」），这些服务网格最终都是把核心逻辑从 sidecar 移到按节点或按命名空间的代理上。换句话说，代理仍然存在——只是不再待在你的 Pod 里了。

我们仔细评估过这些方案，最终没有在 Linkerd 中采用。这里的取舍值得长篇讨论，如果你对那个话题感兴趣到能睡着，我在[关于 eBPF 及其对服务网格价值的详细评估](https://buoyant.io/blog/ebpf-sidecars-and-the-future-of-the-service-mesh)里覆盖了大部分内容。简而言之：L7 流量不同于 L4 流量，你会丢掉 sidecar 带来的关键隔离与安全保证，我认为这在运维和安全上都是大幅退步。

但就本文而言，我们可以忽略我的这堆观点。我们聊的是 sidecar！而 sidecar 的世界并不完美——sidecar 确实带来了一些真实的缺点和烦恼。来看看为什么。

## sidecar 有哪些麻烦？

让 Kubernetes 能给我们 Pod 的那套强大 Pod 模型，同时也是围绕 sidecar 的若干烦恼之源。主要的几条是：

1. **升级 sidecar 需要重启整个 Pod**。因为 Kubernetes Pod 是不可变的，我们不能只改其中一个容器而不重启整个 Pod（包括应用）。当然，Kubernetes 应用本应按「随时可能被重启或关停」来设计，Kubernetes 也提供了滚动重启等各种机制，让整体工作负载可以零停机完成这件事——但它依然很烦。
2. **sidecar 会阻止 Job 正常终止**。还记得上面关于 Job 的注解吗？Job 是一类预期在完成后自行终止的 Kubernetes 工作负载。不幸的是，Kubernetes 没有办法通知 sidecar 该终止了，这意味着默认情况下 Job 的 Pod 会永远运行下去。有一些变通办法（我们那个叫 [linkerd-await](https://github.com/linkerd/linkerd-await)），但它们需要改动应用容器，破坏了服务网格的透明性。
3. **sidecar 可能在启动时与应用程序竞争**。Kubernetes 按特定顺序运行 init 容器，但对普通容器不提供顺序保证。这意味着启动期间应用无法确定 sidecar 是否已就绪，如果你需要 sidecar 来建立对外网络连接，这就会成为问题。（Linkerd 使用了一些 hack 来绕开它。）

这些都不是致命问题，但都很烦，某些情况下还需要 hack 或变通。

什么样的 hack？举个例子：为了防止竞态，其实容器有一个 **postStart** 钩子——虽然这不在规范里——它会阻塞下一个容器启动，直到钩子执行完毕。于是 Linkerd 把代理作为 Pod 中的第一个容器，并用 postStart 钩子确保它在其他应用之前启动并就绪。竞态解决了！但由于 Linkerd 现在是 Pod spec 里的第一个容器，像 **kubectl logs** 这样的工具默认会输出 Linkerd 代理日志，而不是应用日志。这对用户来说是巨大的困扰！不过别担心，Kubernetes 1.27 引入了「默认容器」的概念，可以设置在应用容器上，用它能帮 kubectl 做出正确选择。但不是每个集群都在 1.27……等等。整套配置既混乱又脆弱，但这就是今天的最先进水平。

就像我说的：hack。

迄今为止，这就是在 Kubernetes 中使用 sidecar 的状态——大部分能跑，但有些粗糙的边缘偶尔会割到你。而现在，Kubernetes 1.28 来救场了！

## Kubernetes 1.28 里发生了什么？

终于可以聊聊 Kubernetes 1.28 和 [sidecar KEP](https://github.com/kubernetes/enhancements/issues/753) 了。这个 KEP（Kubernetes Enhancement Proposal）最初在 2019 年立项，此后经历了多年争论、停滞、重新设计和数次擦肩而过。它在 Kubernetes 圈子里已经成了一个内部笑话！

*Reddit 的 Kubernetes 社区又一次看到 KEP 从某个 Kubernetes 版本中滑落时的反应。*

四年之后的现在，sidecar KEP 似乎终于以 alpha 特性的形式进入了即将发布的 1.28。而这个 KEP 改变的东西，其实都要回到 init 容器。

该 KEP 为 init 容器的规范引入了一个新的 *RestartPolicy* 字段。这个字段的描述是：

> RestartPolicy 定义 Pod 中单个容器的重启行为。该字段只能为 init 容器设置，且唯一允许的值是「Always」。对于非 init 容器或未指定该字段时，重启行为由 Pod 的重启策略与容器类型决定。为 init 容器设置 RestartPolicy 为「Always」将产生以下效果：该 init 容器在退出后会被持续重启，直到所有普通容器都已终止。当所有普通容器完成后，所有 restartPolicy 为「Always」的 init 容器会被关闭。这一生命周期不同于普通 init 容器，通常被称为「sidecar」容器。尽管该 init 容器仍然在 init 容器序列中启动，但它不会等待该容器完成后再进入下一个 init 容器。相反，下一个 init 容器会在该 init 容器启动后立即开始，或在任何 startupProbe 成功完成后立即开始。

逐条拆开看：

1. 现在可以为 init 容器指定新的 **RestartPolicy: Always** 配置。
2. 加上这个新配置，你就得到了一个 *sidecar 容器*。
3. sidecar 容器在所有普通容器*之前*启动（因为它是 init 容器），而且——这是重点——它会在所有普通容器终止*之后*才终止。
4. 如果 sidecar 容器在普通容器运行期间意外死亡，它会被自动重启。（这就是「Always」的含义。）
5. 最后，与「每个普通 init 容器都要等上一个完成才能开始」不同，其他 init 容器不会等待 sidecar 容器完成再启动。这很好，因为它们要很久以后才会完成。

> 💡 **译注**：为什么是加在 init 容器上而不是新增一种容器类型？因为 Pod 的字段组合已经很多，新增类型会牵动调度、探针、日志、`kubectl` 等一大片代码；而复用 init 容器只需要加一个字段，就同时拿到了「早于普通容器启动」这一既有语义，改造成本最小。真正的争议点在于「不阻塞后续 init 容器」这条，它悄悄改变了 init 容器「必须串行完成」的老约定。

{{< figure src="/images/posts/cncf/501-kubernetes-1-28-revenge-of-the-sidecars/01-container-lifecycle.svg"
    caption="Kubernetes 1.28 前后的容器生命周期对比：过去 sidecar 与业务容器同时启动、顺序无保证；1.28 中 sidecar 作为 init 容器先启动，且直到所有普通容器退出后才终止。" >}}

本质上，这个 KEP 引入了一种几乎像「后台容器」的模式（或者古人所说的 [TSR](https://en.wikipedia.org/wiki/Terminate-and-stay-resident_program) 容器）。这些新的 sidecar 容器在普通容器之前启动、在它们之后终止。一步到位解决了我们 sidecar 烦恼清单上的第 2、3 条：我们现在可以在 Job 终止时自动终止，*并且*不再有与普通容器的启动竞态，还能把 postStart 钩子和默认容器那些蠢事全部撤掉。

*Kubernetes 1.28 引入 sidecar 容器后的 Pod 内容器顺序。sidecar 容器不阻塞非 sidecar 的 init 容器，并在普通容器终止后才终止。*

胜利！有了这个新特性，sidecar 又酷起来了。真的吗？

## Kubernetes 1.28 等待我们的光荣未来

我把这篇文章命名为「sidecar 的复仇」，但显然这有点夸张。sidecar KEP 确实去掉了 Kubernetes 中 sidecar 使用的两个最大疮疤：对 Job 的支持，以及容器启动时的竞态。这两个问题今天都有变通方案，但这些方案给网格维护者带来了不愉快的后果；在 Kubernetes 1.28 及以后，我们可以把这些变通彻底删掉。

那是否意味着 sidecar 的世界从此一切安好？个人而言，我认为要让 sidecar 被更广泛地接受，还有一些挑战。最大的挑战（说来讽刺）在于*可见性*：因为你在每个 Pod 里都能看到 sidecar，a) 这跟我们传统的网络观不符，b) sidecar 的资源影响*非常*显眼。如果一个共享库用了 200MB 内存和 5% CPU，你大概不会注意；如果是 sidecar 干的，那就非常扎眼。（令人欣慰的是，Linkerd 的资源占用极低，部分归功于 Rust 出色的内存分配控制。）

去年我开玩笑说，我们要[把 sidecar 从 Linkerd 中移除……方式是让它们不出现在 kubectl 的输出里](https://twitter.com/wm/status/1577081662848241664)（用的还是 eBPF）！不幸的是，这个想法反响过于热烈，以至于我不得不[发一条后续推文解释这只是玩笑](https://twitter.com/wm/status/1577437965969940480?lang=en)。我们并没有真的要 fork kubectl。但就像所有好（？）笑话一样，里面有一点真相：我想知道，如果 sidecar 还在、只是不可见或被藏在某个开关后面，「我们必须干掉 sidecar」的情绪会消退多少。

话虽如此，我们在 Linkerd 上的工作是提供地球上最快、最轻、最简单（也就是 TCO 最低）的服务网格，而至今没有什么能说服我们 sidecar 不是实现这一目标的最佳方式。所以在可预见的未来，等待 Linkerd 用户的光荣未来，是更多 sidecar、更少疮疤。希望还有：不用 fork kubectl。

## 用 Linkerd 玩转网格！

如果你正在物色服务网格，希望你能试试 Linkerd。[Adidas](https://buoyant.io/case-studies/adidas)、[Plaid](https://buoyant.io/case-studies/plaid)、[Microsoft（Xbox Cloud）](https://buoyant.io/case-studies/xbox)等许多公司都依赖 Linkerd 支撑其关键生产基础设施。无论你是走[纯开源](https://linkerd.buoyant.io/t/linkerd-getting-started-guide/55/4)路线，还是[作为商业伙伴](https://buoyant.io/linkerd/)，我们都乐于帮你起步。我们帮助世界各地的公司穿透炒作、把稳固的服务网格部署到生产，无论是为了[零信任安全策略](https://buoyant.io/resources/zero-trust-in-kubernetes-with-linkerd)、[双向 TLS](https://buoyant.io/mtls-guide)、[FIPS-140-2 合规](https://buoyant.io/fips-kubernetes-service-mesh)，还是别的目标。[今天就联系我们](https://buoyant.io/contact)！

---

## 总结

- **1.28 的新特性只改了一个字段，语义却很关键**：init 容器加 `restartPolicy: Always`，它就从「跑完即走」变成「跑在 Pod 生命周期两端」——早于普通容器启动，晚于所有普通容器退出。
- **收益集中在两处**：Job 的 Pod 终于能正常结束；应用容器与 sidecar 之间不再有「谁先就绪」的竞态，因此 postStart 钩子和「默认容器」这类绕行手段可以全部删掉。
- **代价没有消失**：Pod 不可变意味着升级 sidecar 仍要重启业务容器；sidecar 的 CPU/内存占用在 `kubectl top`、`describe` 里一览无遗，这种「可见性成本」是共享库方案不需要付的。
- **适用边界**：这一特性对以 Pod 为单位注入代理的方案（服务网格、日志/指标 agent）收益最大；对已经把 L7 逻辑挪到节点级代理的「无 sidecar」方案，它不构成威胁也不构成替代。
- **一个容易忽略的细节**：sidecar 容器启动后，后续 init 容器不再等待它完成——这正是它不阻塞启动的原因，但也意味着你不能再靠 init 容器的「串行完成」语义来做先后依赖，需要改用 startupProbe 或显式探活。
