# 多元化奖学金系列：一次学习与成长的机会

> 原文标题：Diversity scholarship series: An opportunity to learn and grow
> 原文链接：https://www.cncf.io/blog/2019/03/04/diversity-scholarship-series-an-opportunity-to-learn-and-grow/
> 发布日期：2019-03-04
> 原文作者：Surbhi Aggarwal（Cvent 统计分析师）

---

## 核心要点

- 这是 CNCF diversity scholarship（多元化奖学金）系列的参与者自述：作者借奖学金首次参加 2018 年 12 月 11–13 日在西雅图举办的 KubeCon + CloudNativeCon North America。
- 开幕式 keynote 多数由女性主讲（Liz Rice、Michelle Noorali、Aparna Sinha 等），现场约 8000 人，作者把这一点视为社区包容度的直接证据。
- 作者本职是做机器学习相关分析，所以选听集中在 ML/AI 落地：Knative 的模型服务与流水线、Kubeflow 的「Machine Learning as Code」、BlackRock 用 Kubernetes + Jupyter Notebook API 自动化研究环境、用 Prometheus + ML 做预测式扩缩容。
- 她给出的技术判断很朴素：Kubernetes 的价值不在于抽象概念，而在于每一个具体场景（模型部署、研究环境编排、扩缩容）里都有可复用的现成组件。
- 会场的多样性午餐被单独提及：7 位不同背景的女性同桌讨论了职场挑战、薪酬谈判、入行契机，这是她认为最有价值的部分之一。
- 会后她把收获落到行动上——开始系统学习 Kubeflow，并回到印度向同事与本地社区分享。

## 导读

这是一篇「会议体验记」，不是技术文，但它回答了一个很多人关心的问题：第一次参加 KubeCon，怎么让三天不白费？作者的做法是带着一个明确的技术主题（ML 工作负载如何在 Kubernetes 上跑）去挑 session，而不是按热度走。她记住的不是 keynote 的口号，而是四个能直接搬到工作里的具体方案：Knative 做模型服务与事件触发、Kubeflow 做可移植的分布式训练与部署、BlackRock 用 Notebook API 编排研究环境、以及 Schireson 用 Prometheus 指标驱动预测式扩缩容。读完你能拿到一份「ML on Kubernetes」的入门选听清单，以及一个判断：会议的社交部分（多样性午餐、展台）对她而言和信息密度高的 session 同样重要。

---

CNCF 为开发者与学生提供 diversity scholarship（多元化奖学金），资助他们参加 KubeCon + CloudNativeCon。本文中，Surbhi Aggarwal 分享了她作为首次参会者的经历，以及她从这场活动中获得的技术上的巨大收益。

最近，我得到一个机会参加 KubeCon + CloudNativeCon North America 2018。活动于 2018 年 12 月 11 日至 13 日在华盛顿州西雅图市的 Washington State Convention Center 举办。这场活动由 [@CNCF](https://twitter.com/CloudNativeFdn) 组织，这是一个致力于推动云原生技术发展的非营利组织。我非常感谢 [The Linux Foundation](https://twitter.com/linuxfoundation) 的 Wendi West 给我参与这次活动的机会，也感谢 [@PranavJain](https://twitter.com/pranavj09) 把 KubeCon 介绍给我——这段经历极大地促进了我的知识、成长与视野。它让我有机会向专家学习，并亲身体验 Kubernetes 的广阔用例。

KubeCon 是我参加的第一个云原生大会，而且还是在异国他乡，具体说是在 7021 英里之外。话虽如此，我当时满心渴望与热情，想尽可能多地从中学到东西。经过 25 个多小时的旅行后我抵达西雅图，而在西雅图机场第一眼看到 KubeCon 海报之后，这些旅途劳顿仿佛都不算什么了。不知怎地，它让我脑中围绕着「KubeCon 的体量」打转的念头更多了。

> 💡 **译注**：diversity scholarship（多元化奖学金）不只是「免门票」。KubeCon 这类大会的实际成本里，机票、住宿与签证往往远高于门票，而奖学金通常打包覆盖差旅，并配套 Diversity Lunch 这类同侪网络活动。对第一次参会的人来说，这解决的是两个不同问题：钱，以及「一个人站在 8000 人会场里不知道找谁说话」。所以作者反复提到午餐桌，而不是只感谢门票——网络入口本身就是奖学金产品的一部分。

第一天，我听了 Liz Rice、Michelle Noorali、Aparna Sinha 以及云原生领域其他几位知名人士的 keynote。看到大多数 keynote 由女性主讲，我既惊讶又受到鼓舞。大厅里坐满了大约 8000 人，那一刻感觉 Washington State Convention Centre 就是全世界最聪明的游乐场。

在此之前，我完全不知道云原生社区如此强大，也不知道 Kubernetes 正以如此快的速度成长。当 Liz Rice 分享数据、指出 KubeCon 在互联网上的热度甚至超过 Seahawk 和 Manchester United 时，能成为这一切的一部分让我欣喜若狂。从这么多讲者口中意识到 Kubernetes 的力量后，我充满了动力，想更多、更多地了解它，并开始在日常工作中使用它。

keynote 之后，我参加了几场关于机器学习主题的有趣且信息量很大的 session。我更感兴趣的是理解 Kubernetes 在 ML 驱动的应用中的用法，以及它在入门级别部署 ML 模型时能提供什么帮助。这也是为什么我听的多数演讲都围绕 ML 与 AI 主题、且属于入门/中级水平。我参加的每一场演讲都向我介绍了一项新技术，它使用 Kubernetes 的方式能与我在 ML 方面的工作对应起来。

我听了 IBM 的 [@AnimeshSingh](https://twitter.com/AnimeshSingh) 与 Tommy Li 的演讲[《使用 Knative 做机器学习模型服务与流水线》](https://kccna18.sched.com/event/GrVt/machine-learning-model-serving-and-pipeline-using-knative-animesh-singh-tommy-li-ibm)，他们介绍了 Knative——一个由 Google、Pivotal 等公司发起的开源项目。他们解释了 Knative 如何帮助构建自动化、事件驱动的 AI 流水线，使得流程的每个阶段都能被触发。

随着更多 session、演示、社交以及不断被引入的新主题，这一天越来越紧张。Google 的 [@aronchick](https://twitter.com/aronchick) 那场[《Machine Learning as Code：Kubernetes 与 Kubeflow》](https://kccna18.sched.com/event/GrVh/machine-learning-as-code-and-kubernetes-with-kubeflow-jason-jay-smith-google-david-aronchick)是我最喜欢的之一。我过去用过 TensorFlow，但并不了解 [KubeFlow](https://twitter.com/kubeflow) 本身；这场 session 帮我理解了 Kubeflow 的可用性，以及它如何让每个人都能轻松地在 Kubernetes 上开发、部署和管理可移植的分布式 ML。这场 session 之后，我对 Kubeflow 真的产生了兴趣，已经开始在 Katacoda 上学习它。

在此之前我基本已经被 Kubernetes 的采用说服了，但在 Red Hat 的 [@SophieWatson](https://twitter.com/sophwats) 那场[《为什么数据科学家喜欢 Kubernetes》](https://kccna18.sched.com/event/GrVw)里，我更详细地理解了它的用例。

第一天我以 keynote 和 [@mesosphere](https://twitter.com/mesosphere) 的 [#IceCubeCon](https://www.youtube.com/watch?v=Bt1Hdz0pOcY) 演唱会收尾，那是有史以来最棒的会议派对。我能那么近地看到 [IceCube](https://twitter.com/icecube)，拿到了一些很酷的周边，还有一句不能忘的话——「没有哪个派对像 KubeCon 派对，因为 KubeCon 派对不会停」。

第二天，我听了 [Liz Rice](https://twitter.com/lizrice)、[Jason McGee](https://twitter.com/jrmcgee) 的 keynote。

keynote 之后我又听了几场演讲，其中了解到 [BlackRock 如何自动化研究环境并扩展数据科学工作流](https://kccna18.sched.com/event/GrS4/automating-research-workflows-at-blackrock-matthew-magaldi-vaibhav-page-blackrock)。

Mathew Magaldi 与 [@VaibhavPage](https://twitter.com/VaibhavPage) 讲了他们如何在 BlackRock 用 Kubernetes 配合 Jupyter Notebook API 来自动化研究环境、扩展数据科学工作流。

另一场我听得非常投入的演讲是 Schireson 的 [@ChrisDutra](https://twitter.com/ChrisDutra) 讲的[《用 Prometheus 与 ML 做预测式应用扩缩容》](https://kccna18.sched.com/event/GrVz/predictive-application-scaling-with-prometheus-and-ml-chris-dutra-schireson)，他是这家数据科学咨询与工程公司的站点可靠性工程总监。他的演讲让我理解了他是如何设计出一套方法，把数据科学流程推进到生产环境的。

在 Diversity Lunch 上我遇到了不少了不起的人，我很喜欢来自 Heptio 的 [@KrisNova](https://twitter.com/krisnova) 的那种能量，她的想法非常凝练，她的一切对我都很有启发；我喜欢她表达想法时的细致与清晰。

午餐桌上我们 7 位女性有着不同背景。我们讨论了不少热门话题，从职场上的挑战，到与薪酬相关的最佳谈判实践。我们还聊了各自最初接触技术的经历、做 Kubernetes 的动机，以及我们从这次大会上的关键收获。看到每个人都愿意以任何可能的方式互相帮助，这对我来说非常有吸引力。我在那张桌子上交到了很棒的朋友：[@RiaBhatia](https://twitter.com/rbitia)、[@CatherineShen](https://www.linkedin.com/in/chuqiao-catherine-shen/)、[@MaryumStyles](https://www.linkedin.com/in/maryumstyles/)。

最后我参加了在 Space Needle 与 Chihuly Gardens 举办的全体参会者派对，那是当天的亮点。谢谢 KubeCon 举办这场盛大的派对，对我来说这是一次超现实的体验，就像我在扮演《硅谷》电视剧里的某个角色——我只是在那部剧里见过这种规模、并且在城市最好的景点办派对的活动。我有机会登上太空针塔的顶部，那令人屏息的景色至今还留在我眼里。我可以告诉你，KubeCon 不只是每年在变大，会议的每一天都在变大。

大会最后一天，keynote 之后我把大部分时间花在赞助商展台上。我没见过这个级别、有将近 200 家赞助商的活动。那些展位对我就好比糖果店对小孩。我见到了很多来自不同公司的人，了解到他们如何利用 Kubernetes。从 [Datadog](https://twitter.com/datadoghq)、[Influxdata](https://twitter.com/InfluxDB)、[New Relic](https://twitter.com/newrelic)、[Iguazio](https://twitter.com/iguazio) 等团队那里了解他们涉及 Kubernetes 与 CNCF 其他项目的项目，非常有意思。同样令我惊讶的是 [Nordstrom](https://twitter.com/Nordstrom)、[WeWork](https://twitter.com/WeWork) 这类公司也出现在赞助商中。这些公司我熟悉的是完全不同的业务线，在我看来与科技无关。与他们聊过之后我才意识到，论技术这些公司有多庞大，以及它们同样在使用 Kubernetes。这清楚地说明了 Kubernetes 的体量之大。

了解不同公司很有收获，同时我也非常享受收集一些很酷的周边。感谢所有赞助商，连周边都这么有创意。我还在抽奖嘉年华上试了试运气——几乎每个赞助商展位都有吸睛的奖品——不过那天运气似乎背对着我。当大会来到最后一场 keynote 时，我有些失落，但我经历的每一件事都在很大程度上让我充满希望与积极。最后，我在 AWS 于 Pike's Brewery 举办的派对上举杯，向 KubeCon North America 2018 道别。

总的来说，KubeCon 对我来说是一次极其丰富的体验。在这次大会之前，我没法自信地谈论 Kubernetes 或其他云原生项目。在这里，我发现了几个很可能在工作中帮到我的新软件项目。回到印度后，在跟朋友、工作圈子和不同社区成员分享经历时，我能看到大家对了解云原生项目真的很感兴趣。KubeCon 给了我接触无限机会的窗口，促成了我个人的以及职业上的成长。整体体验是极大的鼓舞，我很期待把这些想法付诸实践。因此，我也期待着 KubeCon Barcelona'19。

## 总结

- 会议选听要有主题锚点：作者带着「ML 工作负载怎么跑在 Kubernetes 上」这条线挑 session，三天下来拿到的是四个可落地的方案，而不是一堆零散概念。
- 四个方案的分工值得记住：Knative 管模型服务与事件触发，Kubeflow 管可移植的分布式训练与部署，Notebook API 管研究环境编排，Prometheus 指标 + ML 管预测式扩缩容。
- 入门者的正确目标是「能对上自己的工作」，而不是听懂最前沿的议题；作者全程只听 Beginner/Intermediate 场次，收获反而更实。
- 会议的隐性价值在人和场外：多样性午餐、展台交流提供的是「别人怎么用」的一手信息，这部分很难从录像里获得。
- 别把体验记当技术结论：文中对 Kubeflow、Knative 的描述停留在「能做什么」，没有性能或规模数据，真正的取舍要回到各自文档与实测。
