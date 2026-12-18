# 走进 ObservabilityCON：「我收获了大量实用信息」

> 原文标题：Inside ObservabilityCon: ‘I picked up so much practical information’
> 原文链接：https://grafana.com/blog/inside-observabilitycon-i-picked-up-so-much-practical-information/
> 发布日期：2023-02-10

---

## 核心要点

- 作者是金融科技公司的系统管理员 / DevOps / 开发者，管理跨多个数据中心、多种数据源的交易应用；他原本对厂商活动抱有戒心。
- 他自费说服经理参加 ObservabilityCON 2022（纽约，两天：第一天 workshop，第二天正式演讲），回来后的结论是「值得再来一次」。
- 最有价值的不是演讲本身，而是能与 Grafana 工程师直接建立联系——「像获得了一对一辅导」。
- 演讲回放会后按需开放，没到场的同事也能看，这是他把门票钱「摊薄」的关键。
- 前一天的 Alerting workshop 覆盖了扩展性与告警优化（如借助 Grafana Mimir），讲师还额外讲了 Go 告警模板等教程外内容。
- 他去之前已经在用 Grafana 做统一数据源、替换自研告警；去之后明确了下一步该往哪投入。

## 导读

这是一篇用户视角的会议复盘，而不是产品介绍。作者平时的工作是给业务和技术决策者出基础设施的利用率报告与告警，长期靠脚本和 REST API 拼凑，越拼越累。他抱着「厂商活动八成是营销」的怀疑去了 ObservabilityCON 2022，结果被 workshop 的实操密度和能直接接触工程师这两点打动。文章没有技术原理，但有价值的地方在于：它说清了一场会议对一线工程师究竟能产生什么具体收益——路线判断、问题清单、以及可以长期提问的人。

---

*Jose Vicente Nunez 在一家金融科技公司担任系统管理员 / DevOps / 软件开发。他所在的团队管理着一个中等复杂度的交易应用，需要多种数据源（例如实时与历史行情数据），并横跨多个数据中心、由服务器与交换机组成的复杂网状结构中。*

> 💡 **译注**：这篇文章属于「用户证言」类内容，读的时候要留意它的立场：它出现在 Grafana Labs 官方博客上，天然带有推广属性。它的信息价值不在于结论「值得去」，而在于作者描述的具体收益路径——workshop 的动手密度、演讲回放的可复用性、以及会后还能继续提问的人脉。这三条是可以迁移到自己团队评估任何技术会议的标准。

我一直对厂商活动抱有戒心。以我的经验，它们大多是营销宣讲，几乎或完全没有能应用到自己场景的内容。尽管如此，去年我还是说服经理让我去参加 [ObservabilityCON 2022](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt)，看看能学到什么。我的期望是能拿到一些实用知识，回到工作岗位就能立刻用上。（剧透：我确实拿到了！）

## 我的可观测性历程

过去几年我一直在学习可观测性——我大概在 2020 年发现了 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt)，从那以后一直在用。工作中，我的职责之一是向业务和技术决策者提供关于基础设施的指标。如果基础设施表现不好，我们就会失去竞争优势（甚至更糟），所以我们必须在小问题变成大问题之前就发现它。

为了更高效地监控基础设施，我几乎把手头所有事情都自动化了。公司有一些开源工具，包括 Grafana，它们在采集信息、为交换机或服务器这类具体组件提供时间序列视图方面相当不错。基于这些数据，我利用各个应用提供的 REST API 写利用率报告和告警。

一切都还不错，直到我意识到：我在重复地写脚本，并且花越来越多时间为自己本来用来「自动化基础设施监控」的工具编写部署代码。拉其他团队成员参与这些工具的维护或改进也很费时间，而且我还得写越来越多的代码，把告警和报告接到邮件、聊天这类投递渠道上。

找到 Grafana 之后，我做的第一件事就是尝试接入其他数据源。我很快发现，把数据集中到一个地方有多容易——在那里我可以利用多种展示层，让团队其他人也能看到。接着我开始用[告警机制](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=inside-observabilitycon-i-picked-up-so-much-practical-information&plcmt=in-text)，然后就被它征服了。我不仅能替换掉所有自研告警，还能用其他事件去丰富它们，甚至几乎不费力气就能把它们投递到多个目的地。

在公司里，我不是唯一一个用上 Grafana 的人。我在业务侧的同事同样需要摄取和分析数据，以便制定最有竞争力的策略。那需要同一份数据的多个视图、回归测试和细致的分析，而 Grafana 帮他们把这些都做到了。

我是在读 Grafana 的[教程](https://grafana.com/tutorials/?pg=blog&plcmt=body-txt)和[文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)、并参与一个关于该产品的线上论坛时，偶然看到 ObservabilityCON 的信息的。能与为 Grafana 生态做贡献的开发者、以及其他同样在使用它的业内人士当面交流，了解他们基础设施的运行特性，这个可能性让我很兴奋。

## 我的 ObservabilityCON 2022 之行

2022 年，ObservabilityCON 在纽约举办，为期两天。第一天是可选参加的 workshop，第二天是正式的会议演讲。两天我都参加了。要把这次经历中所有收获都总结出来很难，因为很多交流是非线性的，但下面是我的一些亮点：

### 会前 workshop

第一天我参加了「Alerting 入门」workshop。它非常实用，用定义清晰的任务把我们带进 [Grafana Alerting](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt) 框架。它还涵盖了扩展性和告警优化技巧（比如借助 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)）这类主题。讲师是 Grafana Labs 的 Edwin Gonzalez，他对所有内容都非常精通，还能就教程未直接覆盖的主题提供额外信息（例如用 Go 写告警模板）。我觉得这个 workshop 非常令人满意，而且我惊讶于我们在这么短的时间里覆盖了这么多内容——通常实验课的时间永远都不够！

### 客户演讲

ObservabilityCON 第二天的议程非常有用。我喜欢看其他公司怎么用 Grafana，尤其是在和我相同的工作领域。我发现他们的历程与我相似，也给了我一些关于未来投入方向的想法。演讲质量相当不错，而且 Grafana 事后[把演讲放到网上按需提供](https://grafana.com/about/events/observabilitycon/2022/?pg=blog&plcmt=body-txt)，这是一个加分项——它让没参会的同事也能看到。

### Grafana Labs 主导的 demo 与现场演示

一整天有多个场次，我去了自己感兴趣的那些。它们涵盖了监控多个服务、扩容、以及让 dashboard 对最终用户更有用、更聚焦等主题。我不只是在 demo 期间能提问，在演讲之外、实验课期间也可以。我收获了大量关于如何解决某类具体问题的实用信息。最棒的部分是能建立人脉、认识 Grafana 的工程师。我们一直保持联系，现在我有具体技术问题时可以直接给他们发消息。在我看来，这是整场会议最有价值的部分——感觉像拥有了一对一辅导。

### 一位特别来宾

整场会议的「锦上添花」，是见到了 Grafana Labs 解决方案工程经理 Ronald McCollam——《[*Getting Started with Grafana*](https://www.amazon.com/Getting-Started-Grafana-Dashboards-Operations/dp/1484283082)》的作者。他在现场签赠这本书，也回答关于书中内容的问题。这是个不错的惊喜，我希望 Grafana 在未来的活动里带来更多教学材料。

## 我的结论

参加 ObservabilityCON 最终被证明是个明智的决定。我非常享受这场会议，而且内容对我这样的 Grafana 用户确实相关。你能看出 Grafana Labs 的人努力把它做成一种体验：既能提升你的实操能力，也让你更清楚下一步该改进什么。如果可以，我强烈推荐参加一场 ObservabilityCON。至于我，肯定会再去的。因为现在我知道它提供什么了，在未来的活动上我能把时间利用得更充分。

*我们正把 ObservabilityCON 带到你附近的城市！了解更多关于 [ObservabilityCON on the Road](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt) 的信息——这是 Grafana Labs 将在世界各地举办的一系列线下活动，把开源可观测性社区聚在一起。*

---

## 总结

- **会前 workshop 的投入产出比最高**：有明确任务的动手环节比纯演讲更能带回到工作中，作者特别提到扩展性、告警优化与 Go 告警模板这类「教程外」的内容。
- **回放机制决定了一场会议的实际覆盖人数**：演讲按需开放，等于没到场的同事也能受益，这让「派一个人去」这件事的性价比大幅提升。
- **人脉是可复利的资产**：作者认为最有价值的部分不是知识，而是能直接给 Grafana 工程师发消息——技术会议真正的长期价值在这里。
- **作者的问题清单很典型**：脚本重复、部署代码膨胀、告警投递手工拼接。这些是「用多个单点工具拼可观测性」的必然结果，而不只是他个人效率问题。
- **带着戒心去，不影响结论**：作者一开始就怀疑厂商活动，最终结论仍是值得参加，但注意这是发布在厂商博客上的用户证言，结论需要打折、方法可以借鉴。
