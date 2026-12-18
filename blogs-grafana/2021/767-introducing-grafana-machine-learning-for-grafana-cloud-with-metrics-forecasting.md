# Grafana Cloud 推出 Grafana Machine Learning：从指标预测开始

> 原文标题：Introducing Grafana Machine Learning for Grafana Cloud, with metrics forecasting
> 原文链接：https://grafana.com/blog/introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting/
> 发布日期：2021-10-14

---

## 核心要点

- Grafana Machine Learning 于 2021 年 10 月正式发布，首个能力是**指标预测（metrics forecasting）**，Pro 与 Advanced 套餐用户即刻可用，免费版需先升级到 Pro 才能试用。
- 解决的痛点是静态阈值会失效：业务有忙闲周期时，同一个阈值既会漏报也会狂响，改用「从历史数据学出的预测区间」来判断异常。
- 模型在**滑动窗口**上周期性重训，能跟着系统演进，而不是被锁死在训练那一刻的数据分布里。
- 训练、预测、基础设施全部由 Grafana Cloud 托管，用户只需提供已有的 metrics，不额外收费（在免费配额内）。
- MediaKind 的实测场景：用预测模型识别网络丢包这一下游视频错误的根因，各频道单独学特征，把人工逐日扫图的负担降下来。

## 导读

这篇是 Grafana Labs 在 2021 年 10 月发布的 Grafana Machine Learning 产品公告。它没有讲算法细节，而是把「为什么要在可观测平台里内置 ML」讲清楚：静态阈值跟不上业务的忙闲节奏，容量规划总是被动响应，异常往往要等人盯出来。文章给出一张真实截图说明预测曲线与置信区间怎么读，再借 MediaKind 的案例说明预测模型在视频质量排障中的落地方式，最后用 FAQ 交代价格、套餐与上手路径。读完你能判断这套能力是否值得在自己的 Grafana Cloud 实例上试一次。

---

在 6 月的 GrafanaCONline 上，我们聊过 [Grafana Labs 的机器学习未来](https://grafana.com/go/grafanaconline/2021/machine-learning/?pg=introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting&plcmt=in-text)。四个月后，我们很高兴地推出面向 [Grafana Cloud](https://grafana.com/products/cloud/?pg=introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting&plcmt=in-text) 的 Grafana Machine Learning，首个能力是指标预测。Pro 或 Advanced 套餐的所有客户现在就可以使用。如果你还没在用 Grafana Cloud，可以[在这里注册 14 天的 Grafana Cloud Pro 免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

这篇文章里，我们会过一遍 Grafana Machine Learning 的几个用例和真实案例。

## 用机器学习解决真实世界的问题

### 自适应告警

**要做出经得起时间考验的告警是很难的。** 过去合理的静态阈值，现在不一定合理。它们无法像业务那样理解上下文——该忙的时候忙、该闲的时候闲。

举个例子：一个外卖 App 在午餐和晚餐时段用量很大，凌晨却相当冷清。同一个阈值在这两种场景下都不好用，结果就是**漏掉故障 和/或 告警噪声。**

如果我们能从历史指标里学习，让告警随时间适应数据和上下文呢？

Grafana Machine Learning 让你训练一个模型去**学习系统内部的模式**，再用它做出有把握的未来预测。

### 容量规划

大多数容量规划都是被动响应式的：需求上来了才去扩资源。而掌握对未来的预测，就能提前规划。当准备资源本身很贵、或者耗时很长时，这一点尤其有价值。

### 发现意料之外的事

当你知道「大概率会发生什么」，也就能推断出「什么时候事情偏离了预期」。尽早发现异常能让你**赶在潜在问题爆发之前**动手，而不是被打个措手不及。

原文配了一张 Grafana Machine Learning 在实际使用中的截图：绿线是实际数据，蓝线是对未来的预测值；蓝色阴影区域表示模型的置信水平。可以看到，在这个例子里，随着时间往后推，模型的把握越来越小。

> 💡 **译注**：这正是「预测型告警」和「阈值型告警」的根本差别。阈值只看当下一个点，预测则给出一段带置信区间的范围：预测越远区间越宽，说明不确定性越大。工程上必须把区间宽度纳入判定——区间很宽时任何偏离都不该报警，否则预测模型会把自身的不可靠变成告警噪声。

## MediaKind 如何用上 Grafana Machine Learning

MediaKind 用 Grafana Cloud 提供维持系统持续在线所需的那层可观测性。其运营规模意味着海量指标散布在众多 dashboard 上。随着业务增长，数据也在增长，管理难度因此越来越大。用首席系统架构师 Richard Chin 的话说，问题是「图太多了，需要有经验的人每天去扫」。为了正面应对这个挑战、兑现 MediaKind 对服务质量的承诺，Chin 和他的团队一直在寻找提升客户服务水平的新办法。在作为 beta 测试计划成员拿到 Grafana Machine Learning 的早期访问权限后，MediaKind 团队用它训练 ML 模型，快速把**网络丢包**识别为下游视频错误的根因。这些模型学会了每个频道各自的特征，从而能把异常活动提示给用户。

Chin 告诉我们，模型发现的异常，人工去注意会非常耗时；这帮助团队减少了现有 dashboard 上的噪声，并以过去做不到的方式把问题凸显出来。

「Grafana Machine Learning 非常容易理解和上手，」他说。「机器学习可能是个复杂的领域，有很多参数要调，但从概念到实践，我们所有参与其中的工程师都能轻松理解 Grafana Machine Learning，包括那些此前毫无机器学习经验的人。另外，由于它是 Grafana Cloud 提供的，我们完全不用操心部署或扩容。我们认为这是一个非常有用的智能异常检测工具，它一定会成为我们 SRE 用来提升效率、减少日常重复劳动的工具之一。」

### 关于 MediaKind

MediaKind 是全球媒体技术与服务的变革引领者。它的使命是与客户和合作伙伴一起，构建一个不断变好的媒体宇宙，从而带来变革。凭借开创性的行业传承与创新驱动，MediaKind 在全球拥抱并倡导新标准、新方法和新一代沉浸式直播与点播媒体体验。其端到端媒体解决方案组合包括获得艾美奖的、用于回传与直接面向消费者分发的视频压缩技术，广告与内容个性化，高效云 DVR，以及电视与视频分发平台。更多信息请访问：[www.mediakind.com](https://www.mediakind.com)。

## 持续学习的算法，完全托管在 Grafana Cloud

我们知道事情不会一成不变，尤其是在增长的时候。ML 模型会周期性地在**滑动窗口**的数据上重新训练。这让它们保持「开放的心态」，跟着你的系统一起演进，而不是被困在过去。

用 Grafana Machine Learning，你带来已有的数据、继续用你已经在用的工具，剩下的交给我们。这样你可以轻松地给指标加上预测，而由我们负责背后的基础设施去算数、生成预测并保持一切最新。

> 💡 **译注**：滑动窗口重训是这套方案能长期可用的关键。如果用固定历史区间一次训练到底，模型会把「去年的业务节奏」当成常态；系统扩容、流量迁移、季节性变化之后，预测就会系统性偏移。周期重训用「最近一段」替换「全部历史」，等于让模型自动遗忘过时模式，代价是每次重训都需要足够的窗口长度来覆盖完整周期（比如一周必须有 7 天数据）。

## 常见问题

### 要花多少钱？

如果你保持在（相当宽裕的）免费配额之内，不需要额外付费。对确实想大规模上量的客户，我们乐意坐下来谈。请[联系我们](https://grafana.com/contact?about=grafana-cloud&topic=volume-pricing&value=volume%2Bbased%2Bpricing%2Binquiry&pg=introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting&plcmt=in-text)，或联系你的客户经理、支持工程师、技术客户经理。

### 如果我在用 Grafana Cloud 免费套餐呢？

要试用 ML 能力，需要把套餐升级到 Pro。（可以在 Cloud Portal 的 Subscription 页面操作。）之后想降回来随时可以。

### 怎么开始？

看指标预测最好的方式，就是真的去预测几个指标！

打开你的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting&plcmt=in-text) 实例，在左侧导航里找 Machine Learning 图标即可开始。

- 你也可以跟着[「入门」教程](https://grafana.com/docs/grafana-cloud/machine-learning/tutorial/?pg=introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting&plcmt=in-text)看 Machine Learning 实际跑起来。
- 欢迎[阅读 Machine Learning 文档](https://grafana.com/docs/grafana-cloud/machine-learning/?pg=introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting&plcmt=in-text)了解更多。

## 来聊聊

如果你卡住了，或者对团队有任何问题，请联系我们。我们也很想听听你的用例，以及 ML 在哪些地方帮到了你。

ML 团队通常待在 Grafana Labs 社区 Slack 的 `#machine-learning` 频道。邀请链接：[https://slack.grafana.com/](https://slack.grafana.com/?pg=introducing-grafana-machine-learning-for-grafana-cloud-with-metrics-forecasting&plcmt=in-text)。

---

## 总结

- **这是产品公告，不是教程**：文章给出的是能力边界（指标预测）、可用套餐（Pro / Advanced）、计费方式（免费配额内不额外收费），算法细节一概没讲。
- **预测的价值在于「上下文」**：静态阈值最大的问题是不知道业务此时该忙还是该闲；预测区间把这一点编码进去了，代价是要接受区间宽度随时间变化。
- **三个用例同源**：自适应告警、容量规划、异常检测，本质都是「先学到预期，再判断偏离」，区别只在于把偏离拿去做什么。
- **托管降低了门槛**：MediaKind 的证言里最有价值的不是效果，而是「工程师无 ML 经验也能用」——模型训练、重训、扩缩容都不在用户侧。
- **置信区间要当一等公民对待**：预测越远越不确定，把区间宽度纳入告警判定，是这套方案能否真正降噪的分水岭。
