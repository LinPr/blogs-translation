# 向 Discuss Kubernetes 打个招呼

> 原文标题：Say Hello to Discuss Kubernetes
> 原文链接：https://kubernetes.io/blog/2018/05/30/say-hello-to-discuss-kubernetes/
> 发布日期：2018-05-30

---

## 核心要点

- Kubernetes 社区规模已超过 35,000 人，此前的 Slack、邮件列表、Stack Overflow、GitHub 各自只覆盖一段场景，缺的是「邮件与实时聊天之间」那一层。
- 新论坛 `discuss.kubernetes.io` 基于开源讨论平台 Discourse 搭建，提供开放 API、可搜索的历史内容与按分类/标签的细粒度订阅。
- 论坛让生态系统伙伴在无需担心「在官方邮件列表里算不算跑题」的前提下发布项目公告，讨论范围从核心 Kubernetes 扩展到社区构建的数百个工具。
- 通知可以细到只订阅某个分类或标签，并支持通过邮件回复主题。
- 移动端有 Android 与 iOS 应用；新用户建议先在「introduce yourself」主题下发帖自我介绍。

## 导读

一个三万五千人的分布式社区，最难的不是聊天，而是让讨论「事后还能被找到」。Slack 消息会沉底，邮件列表对具体问题有效但一呼百应时分不清谁在说话，Stack Overflow 与 GitHub 则适合代码类问答、不适合「你最喜欢哪个 CI/CD 工具」这类话题。这篇文章宣布 Kubernetes 社区上线 Discourse 论坛 `discuss.kubernetes.io`，用分类、标签、可搜索归档和邮件回复把这些散落的讨论收进一个现代、带开放 API 的地方。读完你会知道社区为什么选了 Discourse，以及公告类和闲聊类内容从此该发在哪里。

---

在全球化、远程协作的环境里，要凝聚一个超过 35,000 人的社区，沟通是关键。要在 Kubernetes 社区里把所有事情都跟上，可能是一件让人不堪重负的活。一方面我们有官方资源，比如 Stack Overflow、GitHub 和邮件列表；另一方面我们有更「易逝」的资源，比如 Slack——你可以进去跟人聊两句，然后愉快地离开。

Slack 很适合随性、及时的对话，也适合跟上其他社区成员的近况，但对话内容很难在将来被检索引用。而且在一个坐满 35,000 人的房间里举手发言、让自己的声音被听见，是件挺难的事。邮件列表在你想触达特定人群、提出特定诉求并跟踪该主题下的回复时很有用，但面对大量参与者会让人望而生畏。Stack Overflow 和 GitHub 非常适合就项目或涉及代码、且将来需要被搜索到的问题展开协作，但像「你最喜欢哪个 CI/CD 工具」或「[Kubectl 技巧集锦](https://discuss.kubernetes.io/t/kubectl-tips-and-tricks/192)」这类话题在那里就属于跑题了。

虽然我们现有这一堆沟通渠道各有各的价值，但我们发现邮件与实时聊天之间仍然存在一个空档。在互联网其他地方，许多开源项目——比如 Docker、Mozilla、Swift、Ghost 和 Chef——已经在开源讨论平台 [Discourse](https://www.discourse.org/features) 之上成功构建了社区。那么，如果我们能用这个工具把讨论聚到同一个现代化的屋檐下、带上一套开放 API，也许就不会让那么多信息消散在虚空里？只有一个办法能知道答案：欢迎来到 [discuss.kubernetes.io](https://discuss.kubernetes.io)。

一上手，我们就有用户可以浏览的分类。在这些分类里查看和发帖，让用户能参与到他们感兴趣的事情中，而不必承诺订阅某个邮件列表。细粒度的通知控制让用户可以只订阅想要的分类或标签，并支持通过邮件回复主题。

生态系统伙伴和开发者现在有了一个地方，可以向用户[发布他们正在做的项目](https://discuss.kubernetes.io/c/announcements)，而不必担心这在官方邮件列表里是否算跑题。我们可以让这个地方不只关乎核心 Kubernetes，还关乎社区正在构建的数百个好用的工具。

这个新的社区论坛给人们提供了一个讨论 Kubernetes 的去处，也给开发者提供了一个发布 Kubernetes 周边动态的传声板——同时这些内容都是可搜索的，并且更容易触达更广泛的受众。

进来看看吧。我们才刚开始，所以你可能想先从[自我介绍](https://discuss.kubernetes.io/t/introduce-yourself-here/56)开始，然后四处浏览一下。移动端也有 [Android](https://play.google.com/store/apps/details?id=com.discourse&hl=en_US&rdid=com.discourse&pli=1) 和 [iOS](https://itunes.apple.com/us/app/discourse-app/id1173672076?mt=8) 应用。

> 💡 **译注**：为什么非要一个论坛，而不是在 Slack 里多开几个频道？差别在于**内容的持久性**与**可寻址性**。Slack 的免费版还有历史消息限制，检索能力也弱，一个新人在 35,000 人的 workspace 里几乎不可能找到半年前某次关于 `kubectl` 调试技巧的讨论；而 Discourse 的每个主题都有稳定 URL，能被搜索引擎索引，也能被别的 issue 直接引用。邮件列表的问题则是信噪比：几千人同时收到同一封邮件，想只跟进某个分类就做不到。Discourse 用「分类 + 标签 + 逐级订阅」把这两端折中，再加上官方 API，站点内容才能被外部工具消费。

---

## 总结

- 这篇文章是一次社区基础设施的公告，没有涉及 Kubernetes 自身的功能或 API 变更。
- 渠道分工被讲得很清楚：Slack 管实时闲聊、邮件列表管定向触达、Stack Overflow/GitHub 管代码问答，Discourse 补上「可检索的长文讨论」这个空档。
- Discourse 的关键能力是分类、标签与细粒度通知，用户不必为了参与某个话题而订阅全部内容。
- 公告类内容有了正式去处（`announcements` 分类），生态伙伴发布项目不再受「是否跑题」的困扰。
- 对今天仍有参考价值的一点：社区沟通工具的选择标准不是「热闹」，而是四点——可搜索、可引用、可订阅、有开放 API。
