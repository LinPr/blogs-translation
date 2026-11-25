# 从 DevOps 到平台工程：我们是怎么走到这一步的

> 原文标题：DevOps to platform engineering: how we got here?
> 原文链接：https://www.cncf.io/blog/2023/10/25/devops-to-platform-engineering-how-we-got-here/
> 发布日期：2023-10-25
> 原文作者：Vishal Biyani

---

## 核心要点

- 2009 年 O'Reilly Velocity 大会上 Flickr 的「10+ Deploys per Day」演讲与 DevOpsDays 一起，让 DevOps 一词正式落地；它最初的诉求只是让开发与运维同向。
- 十年之内云的体量暴涨：AWS 客户从 2010 年的 10 万涨到 2015 年的 100 万；Docker 2013 年发布，2014 年有 10 万家公司使用或评估，一年后达到 100 万家。
- 云的普及把运维的范围从「部署 + 管基础设施」扩展到可靠性、安全、成本，因为服务开始跨越组织网络边界。
- 职责左移（Shift Left）与 YBYRI（You Build It, You Run It）把安全、可靠性、成本都写成代码，开发者被要求懂 IaC 与 manifest，认知负载迅速膨胀。
- 平台工程的目的就是把这部分认知负载收回平台：让交付团队用「合理默认值」快速前进，需要时再改；平台最终会变成产品，但不必从第一天就按产品来做。

## 导读

这篇文章梳理的是一条二十年的因果链，而不是一份 DevOps 工具史。作者从丰田精益与持续集成工具讲起，指出 DevOps 的本意只是让开发与运维朝同一目标对齐；接着说明云、SaaS 与容器的规模增长如何把「运维」的范围撑到可靠性、安全与成本，再说明 Shift Left 与 YBYRI 如何把这副担子压回开发者身上。结论是边界被冲模糊之后，几乎所有人的认知负载都上升了，而平台工程正是对此的回应：把公共能力收敛成带合理默认值的平台，让交付团队专注应用本身。文中还给出了 AWS、Docker 的具体增长数字，可以把这条曲线看得更实。

---

在 2000 年代那十年，软件行业里发生了很多事。丰田的精益（lean）运动已经在汽车制造上证明了巨大价值。制造业之外的许多行业——软件业自然也在其中——都注意到「精益」与自己世界的相似之处。软件业的早期创新者也在琢磨「持续集成」这个想法，从 [CruiseControl（2001）](https://en.wikipedia.org/wiki/CruiseControl) 与 [Hudson（2005）](https://en.wikipedia.org/wiki/Hudson_(software)) 这类工具的诞生就能看出来——Hudson 的一个分支后来被命名为 [Jenkins（2011）](https://en.wikipedia.org/wiki/Jenkins_(software))，被开源社区采纳，成为[实施 CI/CD](https://www.infracloud.io/ci-cd-consulting) 最流行的工具之一。2009 年，DevOps 这个正式术语在 O'Reilly Velocity 大会上被提出，Flickr 的工程师在那里做了那场著名的演讲：「[10+ Deploys per Day: Dev and Ops Cooperation at Flickr](https://www.youtube.com/watch?v=LdOe18KhtT4)」，DevOpsDays 会议也随之成型。

[（出自那场广为流传的演讲「10+ Deploys per Day: Dev and Ops Cooperation at Flickr」）](https://www.youtube.com/watch?v=LdOe18KhtT4)

DevOps 的基本想法，是让「开发」与「运维」两个团队朝「以更高速度交付软件」这个共同目标对齐。而把技术、流程与人的这种对齐真正做成，花掉了 2010 年代的大部分时间。

## 云、规模与复杂度的增长：2010 年代

2010 年代见证了云、SaaS 与容器这类技术的巨大增长。光是感受一下增长幅度：AWS 从 2010 年的 10 万客户增长到 2015 年的 100 万；2013 年推出的 Docker，在 2014 年有 10 万家公司使用或评估，而一年之后的 2015 年，已经有 100 万家公司以 Docker 的形式在使用容器了！

[（来源：Datadog 的 Docker 采用研究）](https://www.datadoghq.com/docker-adoption-2017/)

云与这些技术的增长确实改变了几件事，例如：

- 一整套新工具诞生，用来构建、运维与扩展软件。比如 Terraform——一种用 [HCL](https://github.com/hashicorp/hcl) 定义基础设施的方式。又比如 Docker 成为主流之后，编排成了新的创新场，最终催生了 Kubernetes 及其周边庞大的生态，也就是 Cloud Native Technologies。

早期几年里 Mesos、Docker Swarm、Kubernetes 或 Rancher Cattle 这类编排器的增长情况。来源：[Datadog 2017 年 Docker 采用研究](https://www.datadoghq.com/docker-adoption-2017/)

- SaaS——许多新业务开始以 SaaS 形式通过互联网交付。这意味着应用需求中很大一部分可以交给 SaaS 提供商，好让你专注于业务的核心。在这个过程中，运维的关注点不再只是部署与管理基础设施。运维开始包含「为更高可靠性而构建」，或者「以安全为核心来构建」，因为你的服务已经跨越了组织的网络边界！

> 随着 SaaS 变得更主流，可靠性、安全、成本这些事都走上了主舞台。「运维」的范畴比以往扩张得多得多！

## Shift Left + 「你构建，你运行」（YBYRI）

运维范畴大幅扩张的同时，开发一侧的事情也在同步增加。围绕安全或可靠性的大量关注点被「以代码的形式」定义下来。因此开发者必须了解这些东西，哪怕只是表层的了解。左移也是被敏捷运动推动的：让修复尽可能发生在开发者自己的内环开发里，而不是等代码一路走到 stage 环境才做修改、再让整个流水线重跑一遍。

一些大型组织还试验了 YBYRI——You Build It, You Run It！意思是开发团队除了写代码，还得了解很多其它事情。开发团队最终可能拥有从业务代码变更到可靠性、安全等等的一切。

{{< figure src="/images/posts/cncf/575-devops-to-platform-engineering-how-we-got-here/01-timeline.svg"
    caption="从持续集成工具到平台工程的时间线：每一阶段交付速度的提升，都伴随着责任范围的膨胀。" >}}

## Development+++ ：定义与混乱！

所以 DevOps 运动起步时意图良好，也确实解决了很多问题。然而云、SaaS 与应用复杂度的增长很快就把边界冲模糊了——几乎所有人的认知负载都随之上升！

[（图片来源）](https://www.slideshare.net/grabnerandi/kcd-munich-cloud-native-platform-dilemma-turning-it-into-an-opportunity)

那么，一个开发者除了写代码，是不是还得知道 Terraform 如何创建一切，或者怎么写 Kubernetes 的所有 manifest 与 chart？同理，运维团队最终是不是要写代码，如果是，边界又画在哪里？这不是要不要筑墙的问题，但把这么多事压在每个人身上，认知负载确实不产生生产力。所以回到我们最初那张「Dev 与 Ops 对齐」的图，现在要对齐的是更多职能：安全、可靠性、成本，当然还有 Dev 与 Ops！

## 平台工程的兴起

所有这些都促使人们重新思考团队结构，以降低认知负载、增加心流（flow state）、缩短反馈回路。一些扩张很快、并且是 DevOps 领先采用者的组织，很快识别出这个模式，并改进了团队结构、工具与流程，构建出赋能开发者的平台。

那么平台工程是什么？组织内平台工程的目标，是让交付团队拿到他们需要的东西、快速前进，同时把注意力放在应用上。随着应用所涉及的事情在复杂度与广度上不断上升，开发者已经不可能对每一项都深入掌握。这里平台的用处，就是让他们对想快速推进的部分可以用合理默认值，之后再按需修改。假以时日，平台会变成一个完整的、支撑软件交付的产品——但这不必是一开始的目标。

就到这里！你可以在我们[关于 Platform Engineering 101 的详细博文](https://www.infracloud.io/blogs/platform-engineering-101/)里进一步了解平台工程。如果你打算开始做平台工程，不妨了解一下[开发生态里的 Backstage 与 IDP 的必要性](https://www.infracloud.io/blogs/starting-platform-engineering-journey-backstage/)，以及它如何帮助组织高效成长。想要每周一份云原生技术资讯，别忘了订阅我们的邮件列表。

> 💡 **译注**：这篇文章真正在讲的是「认知负载的守恒」。DevOps 把开发与运维对齐，本意是减少交接损耗，但云与 SaaS 把可靠性、安全、成本这些原本由运维承担的关注点也变成了代码，于是它们被顺理成章地推给了开发者。YBYRI 把这件事推到极端：谁构建谁运行，等于把线上责任也一并交出去。平台工程之所以出现，不是 DevOps 失败了，而是**没有边界的对齐必然导致人人都要懂所有事**；平台的作用是在「全懂」和「完全不懂」之间提供一条中间路径——用合理默认值先把人送上快车道，等他真的需要时再掀开盖子。

---

## 总结

- **DevOps 的原始诉求很小。** 2009 年的出发点是让 Dev 与 Ops 朝同一目标对齐，而非重造组织；真正的组织级对齐花了整个 2010 年代。
- **规模增长改写了「运维」的定义。** AWS 从 10 万到 100 万客户、Docker 一年从 10 万到 100 万家公司，这些量级变化让可靠性、安全、成本从附属项变成主舞台。
- **左移的副作用是认知负载上升。** 安全、可靠性、成本被写成代码，开发者被迫掌握 IaC、manifest、chart；「表层的了解」在生产事故面前并不够用。
- **YBYRI 把边界问题摆上台面。** 谁构建谁运行听起来很干净，但它等于要求开发团队同时拥有可靠性、安全与成本的判断力，这在多数组织里并不现实。
- **平台工程是「中间路径」，不是新口号。** 它的目标是用合理默认值降低认知负载、恢复心流与短反馈回路；平台最后会产品化，但第一天就按产品做往往过度设计。
- 一句话：平台工程不是 DevOps 的替代，而是 DevOps 边界被冲模糊之后，对「谁该懂什么」这个问题的重新划界。
