# Kubernetes 贡献者如何打造更好的沟通流程

> 原文标题：How Kubernetes contributors are building a better communication process
> 原文链接：https://kubernetes.io/blog/2020/04/21/contributor-communication/
> 发布日期：2020-04-21
> 原文作者：Paris Pittman

---

## 核心要点

- 参与 Kubernetes 社区的一种「常规」方式就是哪儿都待着：项目有 43,000 名贡献者、52 个邮件列表、40 个社区小组，单个 `#kubernetes-dev` Slack 频道就有 6,579 人，仅一周就排了 30 场上游会议。
- SIG Contributor Experience 下新成立了 upstream marketing 小组，把「社区沟通」当成工程问题处理：设角色、拆任务、明确归属，用来对抗信息过载。
- 该小组与 CNCF 的市场团队不重叠：CNCF 要为 40 多个项目做对外推广，并不负责单个项目的日常运营；新小组只聚焦 Kubernetes 社区内部贡献者的工作与故事。
- 落地动作有三件：用故事化方式给海量信息加「人的触感」、持续播报社区活动与 KEP 动态、开设面向贡献者的 `@k8scontributors` 账号。
- 系列第一篇已于 2020 年 3 月 19 日发布（主题是 SIG Scalability 社区小组），小组仍在招人，最急缺的是博客写作者与设计师。

## 导读

任何大型开源项目都会遇到同一个悖论：为了让信息触达更多人，社区建起了 Slack、邮件列表、Twitter、播客、周会；渠道越多，新加入者越难判断「我该看哪里」。Kubernetes 在 2020 年已经膨胀到 43,000 名贡献者的规模，这个问题从「体验不佳」变成了「阻碍参与」。SIG Contributor Experience 的应对方式不是砍渠道，而是新增一个 upstream marketing 小组，把散落的信息重新编排成可消费的故事，并说清它为什么不由 CNCF 代劳。读完你能看清一个成熟开源项目的「内部沟通」是如何被当成工程来拆解的。

---

> "也许我们只是需要换一个词。在开源世界里，我们可能需要用社区发展或项目宣传这样的说法，而不是 marketing，也许那时人们才会意识到他们需要做这件事。"
> ～ [*Nithya Ruff*](https://todogroup.org/www.linkedin.com/in/nithyaruff/)（出自 [*TODO Group*](https://todogroup.org/guides/marketing-open-source-projects/)）

参与 Kubernetes 贡献者社区的一种常见方式，就是哪儿都待着。

我们有活跃的 [Slack](https://slack.k8s.io)、许多邮件列表、一个（或好几个）Twitter 账号，以及几十个由社区驱动的播客和新闻简报，覆盖终端用户、贡献者和整个生态的话题。除此之外，我们还有[满是优质文档的仓库](http://github.com/kubernetes/community)、大量推动项目前进的[会议](https://calendar.google.com/calendar/embed?src=cgnt364vd8s86hr2phapfjc6uk%40group.calendar.google.com&ctz=America%2FLos_Angeles)，以及[录制下来的代码深入解析](https://www.youtube.com/watch?v=yqB_le-N6EE)。所有这些信息都极其有价值，但也可以多到让人受不了。

对任何人来说，跟上成千上万名贡献者的节奏都是挑战；而直接从这根「消防水管」里喝水，对新社区成员来说尤其困难。项目对贡献者和用户而言都非常庞大，这不是什么秘密。

用数字来描述一下这幅图景：

- 43,000 名贡献者
- `#kubernetes-dev` Slack 频道有 6,579 名成员
- 52 个邮件列表（`kubernetes-dev@` 有数千名订阅者；仅 `sig-networking@` 就有 1000 人）
- 40 个[社区小组](https://github.com/kubernetes/community/blob/master/governance.md#community-groups)
- *仅*这一周就有 30 场[上游会议](https://calendar.google.com/calendar/embed?src=cgnt364vd8s86hr2phapfjc6uk%40group.calendar.google.com&ctz=America%2FLos_Angeles)

这些数字的规模只会继续增长，随之而来的需求是：简化贡献者获取信息的方式，把正确的信息推到最前面。

## 我们是如何走到这一步的

Kubernetes（简称 K8s）的沟通方式，源自一个不断壮大的社区里人们彼此连接的需求。出于最好的意图，社区开了各种渠道让人建立联系。这股能量正是 Kubernetes 能长得这么快的原因之一，也同时让我们摊子铺得又散又广。随着采用规模增长，[贡献者们意识到需要标准化](https://github.com/kubernetes/community/issues/2466)。

这种对「社区该如何沟通」的新关注，揭露出了一张复杂的选项网：选项太多，任何人都很难确定自己是不是待在能收到正确信息的正确地方。我们开始立即行动，合并沟通渠道，并思考怎样才能最好地触达和服务社区。我们还通过[**年度调查**](https://github.com/kubernetes/community/tree/master/sig-contributor-experience/surveys)直接向所有贡献者征求反馈，看看大家实际在哪里读到那些影响他们社区体验的消息。

拥有超过 43,000 名贡献者，我们的贡献者基数比许多企业公司还大。你可以想象，要把重要消息传达出去、确认它们真的落地、并且大家真的采取了行动，是什么感觉。

## 为更好的沟通做贡献

想想你所在的公司/雇主如何解决这类沟通难题。很多公司的做法是在市场部门里建立内部营销与传播的专职方向。所以我们也在这么做。这种做法也曾被[ Fedora 采用](https://fedoraproject.org/wiki/Marketing)，并在更小的范围内以角色形式出现在我们[自己的发布团队](https://github.com/kubernetes/sig-release/tree/master/release-team)和[贡献者峰会](https://github.com/kubernetes/community/blob/d0fd6c16f7ee754b08082cc15658eb8db7afeaf8/events/events-team/marketing/README.md)筹备团队里。

我们在 SIG Contributor Experience 下为 **upstream marketing 小组**踩下了油门，想正面处理这个挑战。我们在其他贡献者领域学到：为贡献者创建设计好的角色非常有帮助——新人上手、工作拆解、责任归属都会因此变清晰。[这里是我们的团队与航线](https://github.com/kubernetes/community/tree/master/communication/marketing-team)。

如果你对我们的使命和范围感兴趣，可以继续读我们的其他文档，比如[章程](https://github.com/kubernetes/community/blob/master/communication/marketing-team/CHARTER.md)。

很多熟悉生态的人可能会挠头：这不就是 CNCF 在做的事吗？

是，也不是。CNCF 还有 40 多个其他项目，需要用各不相同的方式推给无数不同类型的社区成员，而且 CNCF 并不负责这些项目的日常运营。他们当然会与我们合作，在需要的时候突出我们需要的内容，而且做得非常出色（一个例子是 [*@kubernetesio Twitter 账号*](https://twitter.com/kubernetesio)及其 20 万关注者）。

这个小组的不同之处在于范围：我们完全专注于把 Kubernetes 社区里贡献者所做的艰苦工作呈现出来。

> 💡 **译注**：为什么要把「市场」职能塞进贡献者体验（Contributor Experience）这个 SIG，而不是留给 CNCF？因为两者服务的是不同人群。CNCF 的市场团队面向的是外部的采用者与生态伙伴，产出是项目级的品牌与案例；而一个贡献者决定是否留下，取决于他能不能看懂「现在发生了什么、我的工作被谁看见」。后者是留存问题，属于社区治理的范畴，必须贴着贡献者工作流来做——所以它才落在 SIG Contributor Experience 下，而不是 CNCF 的营销预算里。

## 可以从我们这里期待什么

你会在 Kubernetes 的[沟通渠道](https://github.com/kubernetes/community/tree/master/communication)上看到我们，通过以下方式支持你：

- 用讲故事等方法，为可能让人不堪重负的信息量加上「人的触感」——我们想突出你正在做的工作，并提供有用的信息！
- 让你及时了解贡献者社区的活动、事件、导师计划、KEP 等的来来往往。
- 通过 `@k8scontributors` 在 Twitter 上建立专门面向贡献者的存在，聊的就是「作为贡献者」这件事的各种形态。

这在真实世界里长什么样？我们关于 36 个社区小组的系列[第一篇文章](https://kubernetes.io/blog/2020/03/19/join-sig-scalability/)最近上线了。你看到了吗？更多类似的文章和更多主题的故事，会经由[我们的 story teller](https://github.com/kubernetes/community/tree/master/communication/marketing-team#purpose) 流出。

我们会在与整个 Kubernetes 项目一致的[精神气质](https://github.com/kubernetes/community/blob/master/communication/marketing-team/CHARTER.md#ethosvision)之下来交付这些内容，并且坚持使用与其他所有 SIG 相同的工具。可以查看我们的[项目看板](https://github.com/orgs/kubernetes/projects/39)了解接下来的路线图。

## 加入我们，成为故事的一部分

这个计划还处在早期阶段，要让这件事成功，我们仍有重要的角色需要填补。

如果你对「把市场职能开源化」感兴趣——这趟旅程挺好玩——来加入我们！眼下具体缺的角色包括通过博客讲故事的人，以及设计师。我们的项目看板上也有大量进行中的工作。在任何 open issue 下留个评论，告诉我们你有兴趣参与。

另外，如果你正在读这篇文章，你正是我们在这里要支持的那类人。我们很想听听如何改进、你的反馈，或者我们可以怎样协作。

可以通过[我们的 README](https://github.com/kubernetes/community/tree/master/communication/marketing-team#contact-us) 中列出的任意联系方式找到我们。期待你的消息。

---

## 总结

- **问题的本质是渠道熵增，而不是渠道不足。** 43,000 名贡献者、52 个邮件列表、40 个社区小组、一周 30 场会议——信息本身没错，错在没有任何一层负责「编排」。新人的真实成本不是学 Kubernetes，而是找到入口。
- **解法是把沟通拆成角色。** upstream marketing 小组照搬的是企业市场部的内部传播职能，也借鉴了 Fedora、SIG Release 与贡献者峰会的既有实践；先有角色，才有上手路径、工作拆解和责任归属。
- **边界必须说清：它不是 CNCF 市场团队的替代品。** CNCF 负责 40 多个项目的对外推广，不碰单个项目的日常运营；这个小组只做 Kubernetes 社区内部的贡献者叙事。范围一旦模糊，就会变成重复劳动。
- **它给出的承诺是可检验的：** 故事化的信息、社区活动与 KEP 的持续播报、面向贡献者的 `@k8scontributors` 账号。第一篇（SIG Scalability）已于 2020 年 3 月 19 日发出。
- **这件事仍是 early phase。** 缺写作者和设计师，需要贡献者自己走进来——这也侧面说明：社区沟通不是「项目组对外发通知」，而是又一个需要贡献者运营的子系统。
