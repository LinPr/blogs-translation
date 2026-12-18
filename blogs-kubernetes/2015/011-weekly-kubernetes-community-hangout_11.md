# Kubernetes 社区周会纪要 —— 2015 年 4 月 10 日

> 原文标题：Weekly Kubernetes Community Hangout Notes - April 10 2015
> 原文链接：https://kubernetes.io/blog/2015/04/weekly-kubernetes-community-hangout_11/
> 发布日期：2015-04-00

---

## 核心要点

- 当时的滚动更新只能「用一个文件描述的新 RC 替换旧 RC」，没有显式回滚；靠 RC 上的 annotation 记录期望实例数，一旦要 v2 退回 v1 就因不对称而失效。
- 缺失的关键能力是**不可变镜像 id**：镜像 tag 可被覆盖推送，同一个 tag 拉到的内容可能不同，需要在 API server 尽量靠近边缘的位置把镜像翻译成 uuid。
- 短期方案是把旧 RC 克隆成新 RC、用计数把流量从旧挪到新、最后再翻名字，与会者指出这与 Borg 的 job 更新思路接近。
- 长期方向是引入 deployment controller 持有多个模板，滚动更新与金丝雀才有据可依；但该 API 对象赶不上 1.0，所以先做客户端体验。
- Downward API 收敛到「类 JSON path 语法 + 值来源」的方案：让容器不查 API server 就能拿到自身对象的字段，保持控制面概念不外泄。
- 依赖顺序问题（Pod 先于 Service 创建导致环境变量为空）被讨论为 preconditions / pre-start hook，最终更可能落在容器自检而非 kubelet 代劳。

## 导读

这是一份 2015 年 4 月 10 日的社区周会纪要，三条主线分别是 kubectl 的滚动更新与命令式操作、Paul 提出的 Downward API 环境变量替换、以及 Pod 与服务之间的依赖顺序。会议里没有结论式的设计文档，更多是把当时「哪里疼」摊开：镜像 tag 可变导致回滚不可靠、RC 被当成宠物养、`kubectl run` 创建的对象种类不透明。读完后你能看清 `kubectl rolling-update`、`Deployment`、`imageID`、`Downward API`、`preStart` hook 这些后来的东西各自是为了解决哪一个具体伤口。

---

2015 年 4 月 11 日，星期六

社区每周都会通过 Google Hangouts 线上聚会。我们希望任何感兴趣的人都能了解这个论坛上讨论了什么。

议程：

- kubectl 工具链、滚动更新、deployments、命令式命令。
- Downward API / 环境变量替换，以及可能的 preconditions / dependencies。

**会议纪要：**

1. kubectl 改进

- 让它更易用，把滚动更新做完，抽象出更高层的 deployment 概念。
- 滚动更新

  - 当前状态

    - 可以用文件中描述的新 RC 替换掉旧的 RC。
    - 没有显式的回滚支持，只能「滚动更新回旧版本」来凑合。
    - 我们在 RC 上保留 annotation 来跟踪期望的实例数；回滚场景下这不成立，因为它不对称。
  - 需要不可变的镜像 id；目前没有与「镜像 + 版本」对应的 uuid，所以如果有人往同一个 tag 上覆盖推送，你会重新拉到那个新内容；在 API server 里应该把镜像翻译成 uuid（尽可能靠近边缘）。
  - 如果能自动生成新 RC、而不是让用户自己改就好了（例如改容器的镜像 tag 时；现在必须改 RC 名字和 label 值；可以把生成新 RC 自动化）。
  - 把 RC 当宠物（pets）还是当牲口（cattle）来对待。
  - 「把我从 v1 滚到 v2」（或 v2 到 v1）——对大多数人来说够用了，他们并不关心过去发生过什么的记录。
  - 我们提供的是模块，Ansible 可以调用它来让事情发生。
  - 怎么跟踪多个模板？今天我们用多个 RC。
  - 如果我们有 deployment controller：deployment 配置会拉起 Pod 来执行滚动更新；触发条件是镜像仓库的 level-based 更新。
  - 另一种短期提案：把旧 RC 克隆成新 RC，摆弄计数让新的变成旧的、反之亦然，把沿用旧名字的那个（宠物）降到零，再用新模板把它拉起来（这与 Borg 做 job 更新的方式非常相似）。

    - 既然我们终究想要 deployments，这值得做吗？值得，因为我们已经有一堆概念了，需要简化。
  - deployment controller 跟踪多个模板，这正是滚动更新和金丝雀所需要的。
  - 造新东西的唯一理由，是不是把流程从客户端搬到服务端？
  - 也许不必把它做成 API 对象；应该提供一种体验，让它不是 API 对象、只是客户端侧的东西。
  - 但现在就需要这种体验，所以只能在客户端做，因为对象在 1.0 之前落不了地。
  - 为那些只想和 RC 打交道的人提供简化体验。
  - 回滚怎么做：ctrl-c，然后 rollout v2 v1。回滚模式可以活在人的脑子里。回滚有两种：一种是我处于稳态、想退回去；另一种是我在跑金丝雀、按了 ctrl-c，怎么把金丝雀部署清掉（比如新的在失败）。ctrl-c 可能不管用。那就删掉金丝雀 controller 和它的 Pod。希望能有个命令把 Pod 一起删掉（有——`kubectl stop`）。支持不复用名字的论据：向前推进时你可以停掉新东西、一切正常；而如果你替换掉了旧的、又复制了一份，按 ctrl-c 时你没有任何可停的对象。但你也可以把改名推迟到最后，用命名约定让人看得懂发生了什么，等等。
  - 两种不同体验：（1）我用版本控制，有上周的版本历史，这周做滚动更新，用两个文件做滚动更新 → 创建 v2、……、v1，没有宠物——进入版本控制的世界，拥有累积的历史；（2）命令式的 `kubectl` v1 v2，系统替你处理细节，这就是我们用快照模式的地方。
- 其他命令式命令

  - run-container（或者就叫 run）：在命令行上给出 spec 命令，让它更像 `docker run`；但不支持多容器 Pod。
  - `--forever` 与不带的区别（用一条简单命令做一次性执行）。
  - 希望它能交互：`run -it`，在集群里跑，但你能有一个连到自己进程的交互终端。
  - 命令行参数怎么工作。可以多次指定 `--image`。cobra 会支持吗？在 OpenShift 里我们有一套把参数分组的巧妙语法，但对真正的结构化参数不管用。
  - 另一种做法：先 create pod，再 add container、add container……；用 `run pod --` 来构建，直到 `run pod` 才真正运行对象。

    - 用 `--` 分隔容器参数。
    - 创建一个 Pod，在运行它之前先改它——像 initializer 模式。
- kind 的发现

  - 如果我们有 run，而它有时创建 RC、有时不创建，那么用户想删掉自己用 run 创建的东西时，怎么知道该删什么。
  - bburns 有个提案：像 stop、delete 这类命令不指定 kind，让 kubectl 自己搞清楚。
  - 另一种做法：允许你定义从名字到一组资源类型的别名，例如 `delete all` 会跟随这个别名（all 可以表示某个 namespace 里的一切，或者不带 scope 的一切，等等）——区别在于「有人显式把东西加进集合」与「节点之类的东西意外出现」。
  - 希望能扩展成允许工具声明自己的别名（不只是用户），例如 resize 可以说我能处理 RC、delete 可以说我能处理一切，这样我们就能自动完成这些事，不需要用户指定。但机制要选对。
  - resourcebuilder 里已经有做这类展开的概念，取决于我们怎么把它嵌进目标命令。比如你想给 Pod 和 RC 都加一个 volume，就需要有东西去找到 Pod 模板并改它。这里有「搜索」的部分（`delete nginx` → 你得先搞清楚他们指的是哪个对象），然后命令可以说「我拿到了一个 Pod，我知道拿 Pod 怎么办」。
  - 另一种启发式：如果所有命令的默认目标都是 deployments 会怎样？`kubectl run` → deployment。工作量太大，改现有 CLI 更容易。留一扇门开着。宏对象（macro objects）可以，但要让它工作得多干很多活。最终会需要一个索引来让这些操作高效。可以更多依赖 swagger 来告诉我们类型。

2. Paul / Downward API：环境变量替换

- 创建临时字符串形式的环境变量，例如 `k8s_pod_name`，由系统在对象内做替换。
- 允许人们创建引用 Kubernetes 对象字段的环境变量，而不必在容器内部调用 API 查询；某些情况下这反而使得容器可以查询 API（例如把对象名、namespace 传进去）；例如 sidecar 容器需要这个能力来从 API server 拉东西。
- 另一个类似提案：与其用环境变量名，不如用类似 JSON path 的语法来引用对象字段名；例如用 `$.[metadata.name]`（原文链接指向 metadata.name）引用当前对象的名字，也许还能有语法引用关联对象，比如 Pod 所在的节点。类 JSON path 语法的优点是没那么临时拼凑；缺点是只能引用对象的字段。
- 对这两种方案而言，如果填充环境变量，就有个缺点：字段只在容器创建时被设置。但耦合度最低——开箱即用的容器，容器不需要知道怎么跟 Kubernetes API 通信，Kubernetes 的概念留在控制面里。
- 我们正在向类 JSON path 的方案收敛。但需要原型，至少要有更深入的提案来演示。
- Paul：一种变体是，环境变量的值除了 `value` 字段之外还能有不同来源，你可以在那里插入描述对象字段的语法；另一个来源是描述宿主机信息的来源。有部分原型。镜像里的东西与控制面里的东西之间有清晰的切分。来源（source）这个想法也可以用到 volume plugin 上。
- 用例：给 sidecar 容器提供联系 API server 所需的信息。
- 用例：向下传递唯一标识符，或者把 UID 当作唯一标识符之类。
- Clayton：让 rocket 或 GCE metadata service 对每个 Pod 都可用，以支持更复杂的事情；大多数容器只是想找到 service 的 endpoint。

3. Preconditions / dependencies

- 当你创建要跟 service 通信的 Pod 时，service 的环境变量只有在你按正确顺序创建对象时才会被填充。如果用 DNS，问题会小一些，但有些应用很脆弱。它们依赖的 service 不在时可能崩溃，重启可能耗时很久。提案是引入 preconditions，在依赖对象存在之前阻止 Pod 启动。
- 要么要求人们声明他们想要哪些环境变量，然后自动推断；要么在 Pod、RC 或对象级别上有依赖机制，声明这个对象在某件事存在之前不生效。
- 可以用 event hook 吗？只有应用所有者知道自己的依赖，或者知道 service 什么时候准备好服务。
- 一个提案是用 pre-start hook。另一个是 precondition probe——pre-start hook 可以做探测：当我访问这个 service 地址或 IP 时有任何响应吗？有就……没有则探测失败。可以在 pre-start hook 里实现。比 post-start 更有用。它是 rkt spec 的一部分，有 stage 0、1、2。今天在 Docker 里很难做，在 rocket 里很容易。
- 容器里的 pre-start hook：这会怎样影响 readiness probe？如果你用 prestart hook 实现，容器可能一直持锁，直到某个任意条件满足。如果你有 hook，kubelet 跑 readiness/liveness 探测的时机就必须有某种补偿。systemd 对进程生命周期的各个阶段有超时。
- 如果我们走容器的黑盒模型，pre-start 是合理的；如果容器 spec 变得更描述进程模型（像 systemd 那样），那么 kubelet 是不是需要更多了解进程模型才能做对。
- 理想情况是从容器内部发消息说「我的 pre-start 动作都做完了」。systemd 的 sdnotify 就是干这个的：你告诉 systemd 你完成了，它会通知其他依赖方你活着。
- 但是……有人完全可以在自己的容器里实现 preconditions。这样不用改镜像就能适配一个应用，更容易。另一种选择是只提供一种「他们自己怎么做」的模式，而不是我们替他们做。

> 💡 **译注**：这里的核心痛点是镜像 tag 的可变性。`image: nginx:1.9` 只是一个字符串，registry 允许同一个 tag 被反复覆盖推送，于是「v1」和「一小时后的 v1」可能是两份不同的字节。滚动更新和回滚都要求「同一个标识 → 同一份内容」，所以讨论里反复提到要在 API server 里把镜像翻译成不可变的 uuid。这个诉求后来由 registry 的 digest（`nginx@sha256:…`）和 kubelet 上报的 `containerStatus.imageID` 满足：调度与回滚判断依据 digest，而不是人们随手敲的 tag。

下图示意会上提出的短期滚动更新方案，以及它与长期 deployment controller 的差别：

![短期方案靠「克隆新 RC + 翻转 replica 计数 + 最后改名」实现滚动更新；它无法对称回滚，这也是后来引入 deployment controller 的直接原因。](/images/posts/kubernetes/011-weekly-kubernetes-community-hangout_11/01-rolling-update.svg)

- [←上一篇](https://kubernetes.io/blog/2015/04/faster-than-speeding-latte/)
- [下一篇→](https://kubernetes.io/blog/2015/04/kubernetes-release-0150/)

最后修改于 2026 年 1 月 3 日下午 2:37（PST）：[重新整理 2015 年博客内容（147a2ceb45）](https://github.com/kubernetes/website/commit/147a2ceb45a632c08658a21ed2c88bd077cf099c)

---

## 总结

- **滚动更新的难点不在「换 Pod」，而在「可回退」**。会上明确承认当前实现只记录了期望实例数，v1→v2 再 v2→v1 无法对称还原；回滚只能靠人记住「滚回旧版本」这个动作。
- **不可变镜像标识是所有发布语义的地基**。只要 tag 能被覆盖推送，「回滚到 v1」在字节层面就是不确定的；把镜像翻译成 uuid/digest 这件事必须发生在尽可能靠近写入路径的地方（API server），而不是各个客户端各做一套。
- **先做客户端体验、再补 API 对象**是当时被迫的取舍：deployment controller 的模型（持有多个模板、level-based 触发、支持金丝雀）在会上已经讲清楚，但对象赶不上 1.0，于是先用克隆 RC + 翻转计数顶上。
- **Downward API 的设计取向是「少耦合」**：宁可让字段只在容器创建时注入、能力受限，也不要让每个容器都学会跟 API server 对话。类 JSON path 语法 + 值来源的组合胜出，是因为它把「宿主机信息」「对象字段」统一成可插拔的 source。
- **依赖顺序问题最终没有交给 kubelet 硬扛**。pre-start hook 与 readiness probe 的时序冲突（容器持锁、探测时机、阶段超时）说明在黑盒容器模型下很难做对，会议倾向于让应用自己在容器内解决，平台只提供模式。

一句话概括：这一小时的讨论，把「发布」从一次性的客户端脚本，推向了需要 controller、不可变标识与稳定对象模型的系统工程。
