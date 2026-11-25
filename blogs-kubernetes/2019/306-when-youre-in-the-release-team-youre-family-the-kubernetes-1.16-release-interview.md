# 进了 release team，就是一家人：Kubernetes 1.16 发布访谈

> 原文标题：When you're in the release team, you're family: the Kubernetes 1.16 release interview
> 原文链接：https://kubernetes.io/blog/2019/12/06/when-youre-in-the-release-team-youre-family-the-kubernetes-1.16-release-interview/
> 发布日期：2019-12-06
> 原文作者：Craig Box (Google)

---

## 核心要点

- Kubernetes 1.16 共 31 项增强：8 项进入 stable、8 项进入 beta、其余 15 项仍在 alpha，起点是约 60 项提案，其余都在 enhancement freeze 或 code freeze 阶段被摘掉。
- 三个头条特性：Custom Resources 达到 GA（1.7 引入）、metrics 全面按同一套标准重做、CSI 增加卷在线扩容。
- 发布负责人 Lachlan Evenson 个人最看重双栈（pod 与 service 同时拿 IPv4/IPv6）和 Endpoint Slices——后者把 endpoints 切成每片 100 个，避免一次变更触发数万次更新。
- 1.16 是首次做大范围 API 弃用（`apps/v1` 自 1.9 起可用，按三次发布公告策略推进），作者预期会打破一批依赖旧 API 的工具。
- release team 共 32 人、来自五大洲，团队本身在通过 shadow 计划与 Emeritus Advisor 角色解决「人走了知识也走了」的连续性问题。

## 导读

这是 Kubernetes Podcast 与博客的一个传统栏目：每个版本发布后，主持人采访该版本的 release lead。这一次的对象是 Lachlan Evenson，他刚在 KubeCon 拿下 CNCF「Top Ambassador」奖。访谈从他 2014 年用一周时间比较 Mesos 与 Kubernetes 讲起，一路聊到 1.16 的三个头条特性、为什么 sidecar containers 没能进这个版本、首次大范围 API 弃用会带来什么，以及一个横跨五大洲的 32 人团队是怎么协调发布、又该怎么把重复劳动自动化掉的。读完之后你会对「一个 Kubernetes 版本是怎么发出来的」有具体的体感。

---

很高兴能跟 Adam Glick 一起联合主持每周的 [Kubernetes Podcast from Google](https://kubernetespodcast.com/)。我们得以和社区里的新老朋友聊天，也每周给大家播报云原生新闻。

同样让我高兴的是，看到 Kubernetes 1.16 的 release team lead Lachlan Evenson 在 KubeCon 上[拿下 CNCF「Top Ambassador」奖](https://www.cncf.io/announcement/2019/11/19/cloud-native-computing-foundation-announces-2019-community-awards-winners/)。1.16 发布时我们[和 Lachie 聊过](https://kubernetespodcast.com/episode/072-kubernetes-1.16/)，而按照[已经](https://kubernetes.io/blog/2018/07/16/how-the-sausage-is-made-the-kubernetes-1.11-release-interview-from-the-kubernetes-podcast/)成[传统](https://kubernetes.io/blog/2019/05/13/cat-shirts-and-groundhog-day-the-kubernetes-1.14-release-interview/)的做法，我们很高兴把那次访谈的删节版分享给 Kubernetes 博客的读者。

如果你在关注发布日历，会看到 1.17 马上就要出了。在你常用的播客客户端里[订阅我们的节目](https://kubernetespodcast.com/subscribe/)，可以收听下一次发布访谈！

---

**CRAIG BOX：Lachie，我想跟你聊很久了。我们第一次见面是 2017 年在柏林 KubeCon，那时你还在 Deis。让我们从一个大家都好奇的问题开始——你来自英格兰的哪个部分？**

LACHLAN EVENSON：监狱那部分！你看，去澳大利亚这事我们没得选，但我得说长期来看是我们占了上风。我们拿到了那个美丽的国家，所以，是的，我来自澳大利亚，也就是英格兰的南部——最南端。

**CRAIG BOX：这个问题我们确实设计过一下。我这周其实就在澳大利亚，我告诉你这地方相当不错。我想不出你为什么要离开。**

LACHLAN EVENSON：是啊，一个澳大利亚人在澳大利亚采访一个澳大利亚人，而这个澳大利亚人在旧金山，感觉挺应景的。

**CRAIG BOX：哦，那非常感谢你配合我们完成这次录制。这是我们不定期发布的 release lead 访谈系列的第三期。我们在[第 10 期](https://kubernetespodcast.com/episode/010-kubernetes-1.11/)采访了来自 Red Hat 的 Josh 和来自 VMware 的 Tim，在[第 46 期](https://kubernetespodcast.com/episode/046-kubernetes-1.14/)采访了来自 Google 的 Aaron。我们问了这三个人同一个问题：他们的云原生之旅是怎么开始的。你的云原生起点是什么？**

LACHLAN EVENSON：我记得 2014 年初，我在一家叫 Lithium Technologies 的公司工作。我们已经用容器用了挺久，当时的老板给我出了个难题——去找一种方式来编排这些容器，因为它们似乎对提升我们的开发者效率很有价值。

他给了我一周时间，让我去看看 Mesos 和 Kubernetes。那一周结束时，我已经把 Kubernetes 跑起来了，也能调度工作负载了。Mesos 那边我遇到的挑战稍多一点，但 Kubernetes 就在那儿，我把它跑起来了。从那儿开始，2014 年我被邀请在波特兰 OSCOM 的 Kubernetes 1.0 发布会上做演讲，我记得是那次。

**CRAIG BOX：所以是真正的早期采用者？**

LACHLAN EVENSON：非常非常早期。我记得我应该是从 0.8 开始的，那会儿 CrashLoopBackOff 还不存在。我记得那东西是我自己写的。

[笑声]

**CRAIG BOX：那时候你也在给代码做贡献了吗？**

LACHLAN EVENSON：我只是个用户。那时候我是社区的一部分，但从用户视角参与。我会出现在社区会议之类的场合。我记得在社区会议的早期见过 Sarah Novotny，我也在 SIG Apps 里待过一段时间，重点关注人们是怎么把工作负载放到 Kubernetes 上的——把整个流程走了一遍。

结果是我们在 Helm 出现之前就自己造了一些类似的工具，用来简化发布和把应用部署到 Kubernetes 上。后来 Helm 出现了，那时我遇到了 Deis 的人，我说，嘿，我觉得你们应该把我们内部这套代码扔掉，去用 Helm 提供的开源代码。

于是我们就进入了 Helm 生态，我随后去了 Deis 工作，具体是做专业服务——帮助社区里的人在他们的 Kubernetes 旅程上解决问题。那也就是我们真正认识的时候，Craig，在柏林。你看，容器年就像狗年，比例是 7:1。

**CRAIG BOX：对。**

LACHLAN EVENSON：七年前，我们大概有 50 岁了——比现在年轻多了。

**CRAIG BOX：听起来和澳大利亚袋鼠对人口的比例一样。**

LACHLAN EVENSON：算术上确实差不多，是的。

**ADAM GLICK：那时候你遇到过的最有意思的实现是什么？**

LACHLAN EVENSON：那时候工作负载 API 还不多。回到 1.0，连 Deployments 都没有，没有 Ingress。当年有很多人在那个时间点试图在 Kubernetes 之上构建这些工作负载 API，但他们实际上没有任何扩展 Kubernetes 自身的手段。没有第三方资源，没有 operator，没有自定义资源。

很多人其实在想办法与 Kubernetes API 交互并交付类似 deployment 的东西，因为在那些日子里——你没有 replica set，你有一个 ReplicationController，当年我们叫它 RC。今天我们认为理所当然的很多东西当时都没有。没有 RBAC。没有今天我们有的大量东西。

所以能从 0.8 一路看到 1.16 并参与 Kubernetes 社区，而且实际领导了那次发布，这很棒。我见得很多，它是我开源冒险中非常美好的一部分。

**ADAM GLICK：你也是 Deis 团队的一员，这个团队后来转型成了 Microsoft 团队的一部分。那次转型是什么样的，从小创业公司到加入云与技术社区里的大玩家？**

LACHLAN EVENSON：非常棒。我们加入 Microsoft 时，他们还没有托管 Kubernetes 产品，我们被招进来就是要在这块播下种子。还有更大的一部分是我们在构建开源工具，帮助社区里的人做集成。我们有自主权——Brendan Burns 在团队里，Gabe Monroy 也在。我们确实拥有那种自上而下的自主权，那种相信并在开源上押注、帮助我们造工具、给我们自主权去解决开源问题的氛围，同时也能为 Kubernetes 之类的东西做贡献。

从 PM 的角度我是上游团队的一员，我们有一批工程师、一批 PM 在 Cloud Native Compute Foundation 里做这些事，帮助大家把工作负载集成进 Kubernetes 之类的东西，助力他们的云原生旅程。

**CRAIG BOX：在 Deis 这个品牌下，Microsoft 还在不断推出一些新工具和规范等等。作为最初从 Deis 加入的人之一，这一定让你很兴奋。**

LACHLAN EVENSON：是的，绝对如此。我们确实保留了这个 Deis 品牌——现在叫 Deis Labs——但我们真的希望它成为向社区释放信号的地方：我们造这些东西，是希望把它们交给基金会。你可能会看到 CNAB（Cloud Native Application Bundles）。我知道[你们之前请过 Ralph 和 Jeremy 上节目](https://kubernetespodcast.com/episode/061-cnab/)聊 CNAB、SMI（Service Mesh Interface），以及生态里其他一些工具，我们想向社区传达：我们愿意把这些交给基金会。我们确实想要一个中立的场所来启动这些尚处早期的工作，但后来像 Virtual Kubelet 这样的东西也是从那里起步、然后走进了 Cloud Native Compute Foundation。

**ADAM GLICK：在[这一家捐赠角色](https://www.cncf.io/phippy/)里，Phippy 成了大家真正关注的角色，而不是「Captain Kube」那只猫头鹰，这会不会让人有点郁闷？**

LACHLAN EVENSON：是的，有意思的是我其实没在 Deis 参与那个项目，但 Deis 的 Karen Chu 和 Matt Butcher 确实创作了《The Children's Guide to Kubernetes》，我觉得那太棒了。

**ADAM GLICK：完全同意。**

LACHLAN EVENSON：因为我可以坐下来读给我的父母听，告诉他们——这书其实不是给小孩的，我更愿意说它是给我生活里的成年人看的。所以当我送出一本那本书时，我会说，拿回家读给你妈听，读完她可能就真的明白你是做什么的了。

但这确实是一种很有创造力的方式，因为那还是 Kubernetes 的早期，人们正努力搞懂那些概念——什么是 pod？什么是 secret？什么是 namespace？有那样一组有趣的角色作为载体——

**ADAM GLICK：对。**

LACHLAN EVENSON：而 Phippy 是个 PHP 应用，还记得吗？所以是的，这跟我们看到人们想把什么东西容器化、放到 Kubernetes 上的趋势完全一致。不过 Phippy 依然很可爱。上周还有人问我发布 logo 上的 Captain Kube，所以我们可以再多聊一点。那里面有一堆相当可爱的角色，展示了 Kubernetes 社区背后有趣的理念。

**CRAIG BOX：[1.16 刚刚发布](https://kubernetes.io/blog/2019/09/18/kubernetes-1-16-release-announcement/)。你是那一版的 release team lead——恭喜。**

LACHLAN EVENSON：非常感谢。为社区服务是我的荣幸。

**CRAIG BOX：Kubernetes 1.16 的头条公告有哪些？**

LACHLAN EVENSON：嗯，我觉得有几个。Custom Resources 达到 GA。这对可扩展性和 Kubernetes 来说是个大里程碑。我知道我们聊它们聊了一段时间——custom resources 在 1.7 引入，我们一直在生态里努力把 API 提升到 GA 标准。所以它 GA 了，而且我认为随 GA 发布进去的很多特性会帮助社区里写 operator 的人。

有大量生命周期管理、大量可以放进 API 本身的工具。做严格的依赖检查——你可以做类型化、做校验、做冗余字段裁剪，让社区里 operator 与可扩展性的生态能建立在 Kubernetes 之上。

Custom Resources 走到 GA 是条很长的路，但现在它们来了，人们可以真正指望它是一个用来扩展 Kubernetes 的 API。所以我会说那是个大头条特性。metrics 的大改也是——我知道这在发布博客里提过。

metrics 团队实际上在尝试把 Kubernetes 里的 metrics 标准化，并让它们经历和进入 Kubernetes 的其他所有增强一样的流程。所以他们真的在梳理：标准是什么？怎么让它们成为标准？怎么测试它们？怎么确保它们可扩展？看到那个团队站出来、创建出所有人都能构建和叠加的稳定 metrics，这很棒。

最后，CSI 也有一些新增。加了卷扩容。这是围绕 Container Storage Interface 的成熟度故事，CSI 在几个版本前已经 GA。但你确实看到卷 provider 在这个接口上构建，接口本身也变宽了一些，以便支持「我想在运行时动态扩容我的存储卷」这类需求。对那些 provider 来说这也是个很棒的故事。

我觉得这些就是 1.16 的大头条特性，但还有一大堆。Kubernetes 1.16 一共进了 31 项增强。我知道社区里一直有人问，我们怎么决定什么算 stable？其中 8 项是 stable，8 项是 beta，其余 15 项实际上还在 alpha。有相当多的东西从 alpha 进了 beta、从 beta 进了 stable，所以我觉得这对这个版本来说是很好的进展。

**ADAM GLICK：看了这么多，你自己最喜欢哪一项？**

LACHLAN EVENSON：大概有两个。一个有点偏心，但我个人和社区里的[双栈（dual-stack）](https://kubernetes.io/docs/concepts/services-networking/dual-stack/)团队一起做过。双栈就是能同时给 pod 和 service 分配 IPv4 与 IPv6 地址。我觉得这在社区里有意思的地方在于，Kubernetes 正在成为一个进入新空间的运行时。想想 IoT、想想边缘、想想云边缘。

当你把 Kubernetes 推进到这些新的运行环境时，寻址之类的事情可能会变成问题，比如你可能想跑成千上万个 pod，它们都需要 IP 地址。所以，能有一个同时给我 v4 和 v6 的交叉点、让我对 v6 熟悉起来，我觉得 Kubernetes 可能会成为 v6 采用的加速器，途径就是跑在 Kubernetes 上的 IoT 工作负载这类东西。

另一个是 [Endpoint Slices](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)。Endpoint slices 关乎扩展性。你可能知道，service 上挂着 endpoints，endpoints 就是所有匹配 service 上 label selector 的 pod IP。当你有大集群时，你可以想象挂到那个 service 上的 pod IP 数量会涨到几万个。而当你更新它时，所有实际 watch 那些 service endpoints 的东西都需要收到更新，也就是随时间累积的增量变化——随着对象不断挂上、加入、移除（这正是 Kubernetes 动态本质的体现），这个增量会变得相当大。

而 endpoint slices 提供的是，你可以把那些 endpoints 切成每片 100 个，然后只更新你真正需要关心的那些片，这意味着作为一个扩展因子，我们不需要给每个监听者都推送几万次更新，只需要更新一个子集。所以我会说这两个是我的亮点。

**CRAIG BOX：有没有什么早期阶段或 alpha 的特性，你个人很期待看它往哪走？**

LACHLAN EVENSON：从个人角度，是[临时容器（ephemeral containers）](https://kubernetes.io/docs/concepts/workloads/pods/ephemeral-containers/)。你在 pod 里运行时可用的工具，取决于构成这个 pod 的容器。而我们看到，用 scratch 构建的容器，以及 Google 的人做的 [distroless](https://github.com/GoogleContainerTools/distroless) 这类工具，让你可以构建出内部完全没有工具、只有编译好的裸二进制的容器——如果你想在运行时进去调试，往里面插入东西是极其困难的。

这就是临时容器的用武之地。我可以往一个正在运行的 pod 里插入一个容器——就叫它调试容器吧——里面带着我调试那个运行中工作负载所需的各式工具，而且我可以在运行时把它插进 pod。所以我觉得临时容器是个非常有意思的特性，它已随 1.16 以 alpha 形式发布，为 Kubernetes 社区提供了更好的调试故事。

> 💡 **译注**：这里点出了一个真实约束：distroless 与 scratch 镜像之所以安全，正是因为镜像里没有 shell、没有 curl，攻击面最小；但同一个属性也让你无法 `kubectl exec` 进去排查。ephemeral containers 的思路是把「调试工具」从「生产镜像」里彻底剥离，用时注入、用完即走，而不是为了可调试性在生产镜像里常驻一堆工具。

**ADAM GLICK：哪个被推迟的特性，你最希望它能进这个版本？**

LACHLAN EVENSON：让我有点失望、被推迟的特性是 [sidecar containers](https://github.com/kubernetes/enhancements/blob/master/keps/sig-apps/sidecarcontainers.md)。

**ADAM GLICK：好的。**

LACHLAN EVENSON：在服务网格的世界里，你可能想控制某些容器的启动顺序，这在数据平面这类服务网格场景里非常具体：我需要 Envoy sidecar 比其他所有东西先启动，这样它才能把网络接好。

反过来也一样，我需要它最后停止。sidecar containers 给了你这种有序启动的能力。我们在生态里看到很多人的做法是：每节点用一个 DaemonSet 放一个 sidecar，并且希望它比机器上所有其他 pod 先启动。或者如果它在 pod 内、在一个 pod 的上下文里，他们希望这个 sidecar 比其他容器先停止。所以给你那种顺序保证，我觉得很有意思，而且非常热门，尤其是服务网格生态正在升温。

**CRAIG BOX：这个版本[弃用了几个 beta API 组](https://kubernetes.io/blog/2019/07/18/api-deprecations-in-1-16/)，比如 ReplicaSets 和 Deployments 相关的。这会让那群「刚从网上抄了示例代码、其实并不真正理解」的人部署失败。这些 API 的 GA 版本在 1.9 就发布了，显然已经很久了。为此做了大量准备工作。但既然它们在这个版本被弃用，我们有哪些考量和担忧？**

LACHLAN EVENSON：先说一句，这是我们第一次做大规模的 API 弃用，所以一切要等实践检验。我们确实有 API 弃用策略。正如你提到的，Craig，`apps/v1` 组从 1.9 就存在了。如果你去读[API 弃用策略](https://kubernetes.io/docs/reference/using-api/deprecation-policy/)，可以看到我们有「三次发布」的公告要求。在 1.12、1.13 那段时间，我们实际上就去公告了这次弃用，并在过去几个版本里反复重申。

但我们真正想做的是把整个社区带到那些稳定 API 上，因为当我们同时支持这么多现已弃用的 API、而人们还在它们之上构建工具、试图构建可靠工具时，问题就开始出现了。所以这是推动人们迁移的第一次考验，我确定它会打破很多依赖这些东西的工具。但我认为长期来看，一旦我们落到那些稳定 API 上，人们就能真正保证他们的工具可用，长期而言会变得更容易。

所以我们在公告上投入了相当多的工作。大约六个月前，Kubernetes 社区的 Valerie Lancey 发过一篇博客说，嘿，去用 `kubectl convert`，你可以说我要把这个资源从这个 API 版本转成那个 API 版本，它确实让这件事变得很容易。但我认为生态里会出现一些问题，不过我们得往前走，剪掉旧 API，确保大家都在稳定版本上。

**ADAM GLICK：恭喜 1.16 发布。这显然是大事件，对你来说一定工作量很大。能聊聊领导这次发布都包含哪些事吗？**

LACHLAN EVENSON：release lead 的职责是全程监督发布过程，确保发布按特定日程出门。具体来说，就是协调大量不同资源和社区里大量不同的人，确保他们出现、履行他们作为 SIG chair 或社区其他角色的职责，确保增强项处于正确状态、代码在正确的时间出现、各项指标看起来是绿的。

很多工作只是确保你知道该联系谁、怎么联系他们，然后请他们真的出现。当我在 1.15 发布周期结束时被问到是否愿意领导时，你必须考虑这要花多少时间、日程怎么安排、每周有多少小时要投入到确保这个版本准时上架并达到一定质量上。所以这里面有很多环节。

**ADAM GLICK：你之前是走 shadow 计划这条路径进入发布管理的吗？**

LACHLAN EVENSON：是的。我确实加入了 shadow 计划——release team 的 shadow 计划。Kubernetes release team 的任务是为某个特定发布配备人员，我是在 1.14 发布时、在 Aaron Crickenberger 的领导下进来的。那时我是 enhancement shadow。我对 KEP 怎么运作很感兴趣，也就是 Kubernetes Enhancement Proposal 的工作。我想确保自己理解 release team 的这一部分，于是加入并在那个版本里帮了忙。

然后在 1.15，我被问到能不能做 lead shadow。lead shadow 就是站在 lead 旁边、帮 lead 履行他的职责。所以如果他不在，或者需要有人去协调社区的不同部分，我就去做。到现在我已经服务了三个版本——1.14、1.15 和 1.16。

**CRAIG BOX：感谢你的服务。**

LACHLAN EVENSON：当然，这是我的荣幸。

**ADAM GLICK：我猜下一个角色就是 release lead emeritus 了吧？**

LACHLAN EVENSON：[笑] 是的。我们在 release lead 团队里还新增了一个叫 Emeritus Advisors 的角色，实际上是回去帮忙回答这些问题：这个决定当初为什么这么做？我们怎么做得更好？上一个版本里这事是什么样的？这样我们就有了连续性，而在 1.17 里，1.15 的老 release lead Claire Lawrence 会回来担任 emeritus advisor。所以这是我们确实在做的事。

而且我认为对整个 shadow 计划来说，release team 是一个很好的例子，说明如何以开源方式在各版本之间建立连续性。我们[在 KubeCon 圣地亚哥其实有一个 session](https://www.youtube.com/watch?v=ritHCLd2xeE)讲这个 shadow 计划是怎么运作的。但它真正的目的是让人们兴奋起来，看到我们如何在开源社区里做导师制，确保项目在我们所有人轮换离开团队之后还能继续。

**ADAM GLICK：说到团队，[这次发布有 32 个人参与](https://github.com/kubernetes/sig-release/tree/master/releases/release-1.16)，包括你自己。协调这样一个群体是什么感觉？听起来像是全职工作。**

LACHLAN EVENSON：它确实是全职工作。我要说，1.16 的 release team 代表了五个不同的大洲。我们可以认为南极洲没人，但那个版本我们确实没有来自南美的人，这挺遗憾。不过我们有来自澳大利亚、中国、印度、坦桑尼亚的人。我们有很好的分布——欧洲、北美。有这样的分布和连续性很棒，让我们能在一天中持续推进事情。

**CRAIG BOX：直到你想安排一次会议。**

LACHLAN EVENSON：安排会议极其困难。通常我们在 release team 里会开一个对欧洲（西欧）和北美友好的会，然后问团队是否愿意再开一个。在 1.16 的情况里，他们不想再开一个。我们实际上做了问卷。但在之前的版本里，我们会在早上开一个欧盟时间的会，好让印度的人、甚至中国的深夜参与者也能加入。

**ADAM GLICK：除了这种惊人的地域多样性需要你去协调之外，这个团队还有什么有意思的事实？**

LACHLAN EVENSON：我很欣赏 release team 的一点是，我们来自各种不同的背景、世界不同地方、不同公司。有人用自己的时间做这件事，有人用公司的时间做，但我们带着「把这个版本发出去」这个共同目标走到一起。

这次发布我们覆盖了五大洲。1.17 很让人兴奋的一点是，lead 角色主要由女性担任。所以 1.17 要留心了——1.17 的大多数 lead 是女性，这是个很好的结果，而这正是通过那个 shadow 计划，我们才能培养不同类型的人才。我很期待看到未来的版本从 Kubernetes 社区不同的多元群体中受益。

**CRAIG BOX：你打算给 1.17 团队留下什么「信封里的东西」？**

LACHLAN EVENSON：我们一直有个情况，release team 里很多角色都很固定、很明确，对吧？我们有这些发布手册，对团队里的每个成员来说，他们被切成不同角色。团队里有七种不同的角色：lead、CI signal 角色、bug triage、comms、docs、release notes，还有 release branch managers，他们真正切代码、确保代码发出去并最终进入所有仓库。

在之前的 1.15 里，我们其实有一个叫 test-infra 的角色。多亏 Google 那边 test-infra 团队的人——[Katharine Berry](https://kubernetespodcast.com/episode/077-eng-prod-and-testing/)、[Ben Elder](https://kubernetespodcast.com/episode/069-kind/) 和其他人——的出色工作，他们把这个角色完全自动化了，以至于我们可以在 1.16 里把它去掉，同时保持同样的能力，还能把版本发出去。

我觉得很多事情都适合自动化，因此我们以后可以大幅减少人力占用。把流程里能自动化的部分自动化，并真正精炼流程，确保参与的人不会一遍又一遍地做重复性任务。在增强项的时代，我们可以把那个流程精简掉。CI signal 和 bug triage，也是我们可以进去自动化的地方。我觉得 1.16 里做得特别好的一处是 release notes。

我不知道你有没有看过 [relnotes.k8s.io](https://relnotes.k8s.io)，你可以去看发布说明，现在基本上带注释的 PR 会以可搜索、可排序的发布说明形式出现，全部通过自动化手段实现，而之前那是一些 YAML 手工腾挪，才能让它发生并对用户可消化。

**CRAIG BOX：得了吧 Lachie，Kubernetes 全都是 YAML 手工腾挪。**

[笑声]

LACHLAN EVENSON：是啊，但能有一个可以真正让它可搜索、把人从「确保我们没在从左到右复制粘贴 YAML」这种琐事里解放出来的结果，还是很棒的。

**ADAM GLICK：发布之后你们开了[回顾会](https://docs.google.com/document/d/1VQDIAB0OqiSjIHI8AWMvSdceWhnz56jNpZrLs6o7NJY/edit#heading=h.ipohe1hgr315)。那次会议的收获是什么？**

LACHLAN EVENSON：每个版本结束时我们都会做回顾，是在社区会议期间。那次回顾很好。我特别高兴看到有那么多正面反馈。这是个典型的回顾：我们说上个版本要做什么？做到了吗？什么很棒？什么可以更好？然后产出一些行动项。

看到人们给团队里其他人那么多赞美，真的很棒。非常深入、非常丰富，谢谢你做这个、谢谢你做那个。人们出现了、在 release team 里承担了该承担的，其他人也认可这一点。那很好。

我觉得我们想做的一件事是——发布流程里我们有 code freeze，就是确保代码基本停止进入 Kubernetes 的 master，只有发往本次发布的东西才能进去。但我们实际上没有停止测试基础设施的变更，所以测试基础设施有它自己的生命周期。

有人提议说，我们其实也应该对测试基础设施做 code freeze，确保在我们试图稳定代码时，不会因为 test-infra 的变更导致 job 失败。我觉得这件事我们有高层共识，但把它落到低层的细节上，在 1.17 及以后做会很好。

**ADAM GLICK：我们聊了 sidecar containers 从这次发布里滑出去。大多数特性都在发布列车上，准备好了才上车。当这种事发生时，对发布管理流程意味着什么？**

LACHLAN EVENSON：基本上我们有一个 enhancement freeze，意思是增强项——也就是支撑这些增强项的 KEP——sidecar containers 应该会有一个增强提案。拥有那部分代码的 SIG 需要签核，说它处于「可实现（implementable）」状态。当我们对高层细节达成一致后，你就可以去实现它了。

在 sidecar containers 的情况里，这确实已经发生了。挑战在于你仍然需要写代码、把代码真正实现出来，而 enhancement freeze 和 code freeze 之间有一个月的间隔。如果代码没出现，或者代码出现了但需要多审一会儿，你可能就会错过那个截止时间。

我觉得这个特定特性就是这样。它一路走到 code freeze，但那时代码还没完成，我们基本得做个决定——要不要给它一个例外？在这个情况下，他们没有要求例外。他们说，那就挪到 1.17 吧。

还有很多 SIG 会在新版本开始时出现，提出他们想交付的全部东西，显然在整个发布过程中，其中很多会被摘掉。我记得我们一开始大概有 60 项增强，最后发出去的是 31 项。它们或者在 enhancement freeze 阶段掉队，或者在 code freeze 阶段掉队，这对任何一次发布来说都完全正常。

**ADAM GLICK：对于一个可能只推迟了一两周的东西，你觉得等三个月可以接受吗？还是你希望增强项能在三个月发布之间的补丁版本里发出去？**

LACHLAN EVENSON：是的，社区里对此有来回讨论，高层的问法是我们可以怎样以不同节奏滚动东西。Tim Hockin 实际上提过，我们是不是也做稳定性周期？因为有很多新特性进来，也有很多稳定性特性进来。但如果你看的话，一半的特性是 beta 或 stable，另一半是 alpha，这意味着我们还在把更多复杂度和未经充分测试的代码引入 alpha 状态——不管我们多不愿承认，它确实影响系统的稳定性。

有关于 LTS 的讨论，也有关于稳定性发布的讨论。我觉得在 Kubernetes 有了那样的势头之后，这些都是有意思的事，你也看到很多东西走向 GA。人们会说，「我不需要那么快地对着消防水管喝水。我有 GA 的 CRD，我有所有这些其他 GA 的东西。我真的需要以那个速度消费吗？」所以我觉得——继续关注吧。如果你对这些讨论感兴趣，上游社区正在讨论。去那里发声。

**CRAIG BOX：这是第一个有自己[发布吉祥物](https://raw.githubusercontent.com/kubernetes/sig-release/master/releases/release-1.16/116_unlimited_breadsticks_for_all.png)的版本吗？**

LACHLAN EVENSON：我觉得发布吉祥物要追溯到——我愿意说是 1.11？如果你[回到 1.11](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.11/README.md)，你其实可以看到不同的吉祥物。我记得 1.11 是「The Hobbit」。就是 Bilbo Baggins 家的霍比屯前门，门上挂着 Kubernetes 的舵轮，那次叫 11ty-one——

**CRAIG BOX：嗯哼。**

LACHLAN EVENSON：一个期待已久的发布（A long-expected release）。所以它们每个版本一路下来，你可以在上游的 SIG release 仓库里去看。

**CRAIG BOX：不过我确实觉得这是它第一次成功进入一篇博客文章。**

LACHLAN EVENSON：我确实觉得是这样。我想跟 release team 玩点花样，通常你会看到 release team 有件 T 恤。我有[1.14 的 Caternetes](https://github.com/kubernetes/sig-release/blob/master/releases/release-1.14/README.md)，是 Aaron 设计的，上面有一堆猫在试图看 Kubernetes 的 logo。

**CRAIG BOX：我们跟 Aaron 聊过他爱猫这件事，很有意思。**

LACHLAN EVENSON：[笑] 它成了一种信物——嘿，还记得你付出的这些努力吗？它成了每个参与发布的人的荣誉徽章。我想把它作为发布吉祥物突出一下。我觉得很多人不知道我们过去几个版本都有这些。但它就是一点乐趣，我想把自己的风格加进去，好让团队凝聚起来。其中很多围绕着我们作为团队在这个发布周期里的欢笑——以及我对 Olive Garden 的热爱。

**CRAIG BOX：你对 Olive Garden 的热爱，感觉已经在社区里变成了一个梗，可能需要对我们的听众解释一下。对于不熟悉美国精致餐饮的人来说，我们能不能先问——Olive Garden 到底是什么？**

LACHLAN EVENSON：Olive Garden 是你在美国本土能拥有的最精致的意大利用餐体验。我看到每个人脸上的表情都在说，他确定吗？我确定。

**CRAIG BOX：这话可能需要向我们一些意大利裔美国听众稍微辩解一下。**

**ADAM GLICK：真正让你心动的是无限续的餐前面包和沙拉，还是它装在上面的那个塑料船？**

LACHLAN EVENSON：我觉得是三者的组合。你知道，那个「意大利之旅」套餐，你不能错过。免费面包棒太棒了。但 Olive Garden 代表的是大型连锁餐厅，代表着我成长过程中想到这些大型连锁餐厅的那种童年。你没法选择自己的梗。至于遗产——我本来希望能有个不一样的吉祥物。

但我就是跟 Olive Garden 这个梗撞上了。这大概是三四个月前的事。Google 的 Paris Pittman，Kubernetes 社区的另一位成员，在外面问，你最喜欢的坐下来吃的大型连锁餐厅是哪家？当然，我很早就插话说，那必须是 Olive Garden。

然后所有人都跳了进来。现在我的收件箱里全是免费的 Olive Garden 礼品卡，这事已经自己长出了生命。到这一步，我就拥抱它了——所以我们甚至可能在圣地亚哥的一家 Olive Garden 办 1.16 发布派对，如果它能容纳一万人的话。

**ADAM GLICK：[你到那儿的时候，你就是家人了吗？](https://www.youtube.com/watch?v=9ZJF5-EyjXs)**

LACHLAN EVENSON：是的，绝对，绝对。我本来很想用那句。我觉得发布的名字是「unlimited breadsticks for all」（所有人的无限面包棒）。我本来想做「When you're here, you're family」（你在这里，就是家人），但遗憾的是那已经被注册成商标了。

**ADAM GLICK：唉。你在社区里接下来要做什么？**

LACHLAN EVENSON：我最近一直在大量关注 Cluster API——也就是在声明式方法之上构建 Kubernetes 集群。我一直在看我们在 Cluster API 生态里能做什么。我也是 SIG PM 的 chair，所以也在帮助培育 KEP 流程——确保它持续发生、持续对社区有产出。

---

*[Lachlan Evenson](https://twitter.com/lachlanevenson) 是 Microsoft 的首席项目经理，一个生活在美国的澳大利亚人，最近担任 Kubernetes 1.16 release team lead。*

你可以在 Twitter 上 [@kubernetespod](https://twitter.com/KubernetesPod) 找到 [Kubernetes Podcast from Google](http://www.kubernetespodcast.com/)，也可以[订阅](https://kubernetespodcast.com/subscribe/)，这样就不会错过任何一期。

---

## 总结

- **1.16 的取舍可以量化**：60 项提案、31 项交付、8 项 stable / 8 项 beta / 15 项 alpha——发布流程真正在做的事是「在 freeze 前把没准备好的东西摘出去」，而不是把所有东西都塞进去。
- **三个头条特性面向三种人**：Custom Resources GA 面向写 operator 的人，metrics 标准化面向运维与监控，CSI 卷扩容面向存储 provider。
- **Endpoint Slices 是典型的「规模倒逼设计」**：把 endpoints 切片到 100 个一组，把一次全量更新拆成只更新受影响的子集，这是大集群里控制面噪音的关键治理手段。
- **首次大范围 API 弃用必然带来短期破坏**：`apps/v1` 自 1.9 起可用、按三次发布公告推进，`kubectl convert` 是官方给的迁移工具；长期收益是稳定 API 上可保证的工具可靠性。
- **release team 的可持续性靠机制而非个人**：shadow 计划提供人才管道，Emeritus Advisor 保留决策记忆，test-infra 角色被完全自动化后直接消失——这是「流程应该被砍掉」的正面案例。
- **一句话**：一个 Kubernetes 版本的质量，取决于它在四次 freeze 之间敢砍掉多少东西。
