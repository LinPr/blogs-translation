# BasisAI 如何用 Grafana 和 Prometheus 监控机器学习负载中的模型漂移

> 原文标题：How BasisAI uses Grafana and Prometheus to monitor model drift in machine learning workloads
> 原文链接：https://grafana.com/blog/how-basisai-uses-grafana-and-prometheus-to-monitor-model-drift-in-machine-learning-workloads/
> 发布日期：2021-08-03
> 原文作者：Qiao Han、Linh Nguyen

---

## 核心要点

- 模型漂移的本质是输入特征与推理结果之间的相关性随数据变化而改变，光靠软件层的性能指标监控抓不到。
- BasisAI 开源了 Boxkite：一个 Python 库，把训练数据和线上推理时的特征分布都算成 Prometheus histogram，与模型一起发布。
- 复用 Prometheus + Grafana 生态是核心取舍——ML 监控和软件监控跑在同一套栈上，不引入新的存储与告警体系。
- 漂移量化用两个指标：类别型数据用 KL divergence，连续型数据用 K-S 检验，两者都能写成 PromQL 并配告警阈值。
- 生产分布直接取自线上推理流量，训练分布取自离线训练数据；对比窗口在 dashboard 上用模板变量切换（如 last 30m / last 12h），变量会自动传进查询语句。
- 如果团队已经在用 Grafana，导入官方 JSON dashboard 即可上手；否则可用仓库里的 Docker compose 在本地跑通整条链路。

## 导读

机器学习模型的性能衰减往往不是代码 bug，而是数据分布变了——新事件、新用户行为会悄悄改变输入特征和推理结果之间的对应关系，这就是模型漂移。困难之处在于，传统 APM 只告诉你服务是否健康，不告诉你模型的「世界观」是否已经过期。BasisAI 的做法是把特征分布本身变成指标：用 Boxkite 在训练和推理两侧各生成一份 histogram，交给 Prometheus 存、Grafana 画，再在 PromQL 里算分布差异。读完这篇你能拿到：一条可落地的漂移监控链路、两个量化指标（KL divergence / K-S 检验）的选型依据，以及在既有 Grafana 栈上接入的最小成本路径。

---

*[Qiao Han](mailto:qiao@basis-ai.com) 是 BasisAI 的软件工程师、Boxkite 的合著者。他对可观测性相关的一切都感兴趣，曾为 libcurl、aiohttp 等流行开源项目贡献代码。本文与他的同事、BasisAI Tech Lead [Linh Nguyen](mailto:nglinh@basis-ai.com) 合写。*

## 动机

机器学习的发展速度快得惊人。每天都有新技术发表，把 state-of-the-art 的性能往前推。但把研究里的突破用到生产环境是个难题：数据会变，新的事件会发生，输入特征和推理结果之间的相关性也随之改变。

这就是所谓的「模型漂移」。

围绕模型漂移做监控与告警，在数据科学领域是个新热点；而在监控软件性能这件事上，最佳实践和成熟工具都已经很完备了。在 [BasisAI](https://basis-ai.com/)，我们希望借用这套根植于 Prometheus 和 Grafana 的生态来解决 [ML 模型监控](https://blog.basis-ai.com/ai-monitoring-with-bedrock)问题。为此我们推出了 [Boxkite](https://github.com/boxkite-ml/boxkite)——一个简单的开源 Python 库，它采集训练数据和生产数据的分布，从而能检测出两个环境之间的数据分布偏移。

## 架构

*图 1：Boxkite 是一个简单的* *[插桩库](https://blog.basis-ai.com/introducing-boxkite-open-source-model-observability-for-mlops-teams)* *，帮你生成随模型一起交付的 Prometheus histogram 文件。你的 serving 代码可以进一步把这些指标导出，供 Prometheus 抓取。*

下图示意整条链路的位置关系：

![Boxkite 的模型漂移监控链路：训练与生产两侧都按特征生成 histogram，经 /metrics 暴露给 Prometheus，最后在 Grafana 的 histogram 面板里叠在一起对比。](/images/posts/grafana/714-how-basisai-uses-grafana-and-prometheus-to-monitor-model-drift-in-machine-learning-workloads/01-drift-pipeline.svg)

在底层，Boxkite 借助 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-basisai-uses-grafana-and-prometheus-to-monitor-model-drift-in-machine-learning-workloads&plcmt=in-text)——一个久经考验、广为人知的指标采集工具——从你的训练特征和生产特征里自动创建 histogram。算出来的 histogram 通过一个 metrics 端点暴露出来，让 Prometheus 周期性抓取。

> 💡 **译注**：这里的关键是把「分布」而不是「单个数值」编码进时序。Prometheus histogram 会按 `le`（小于等于某个上界的桶）把观测值分桶计数，因此一条 histogram 在时间轴上其实是一组累计计数器；只要桶边界一致，训练侧和线上侧的分布就可以逐桶对齐比较，这正是后面算 KL divergence 和 K-S 统计量的前提。

由于实现简单，这个库可以很容易地接入 Kubeflow、MLflow 这类开源编排工具。你可以用 [Test Drive](https://boxkite.ml/en/latest/tutorials/kubeflow-mlflow/) 直接跑完整代码示例。

## Dashboard

把 Prometheus 配成 Grafana 的数据源之后，你就能很方便地把采集到的 histogram 数据可视化，从而检测并告警模型漂移。下面的 dashboard 展示了最近 30 分钟内采样的生产分布，并把它与训练分布放在一起对比。想比较更长时段内的分布，只要把时间窗口改成 `last 12h`（举例），模板变量就会自动传进查询语句。

*图 2：展示一个回归模型输入与输出分布的 dashboard。Feature 1 是类别型数据，Feature 0 是连续型数据。训练与生产的 histogram 都由 Boxkite 生成。*

Grafana 的 [histogram 可视化](https://grafana.com/docs/grafana/latest/basics/intro-histograms/?pg=how-basisai-uses-grafana-and-prometheus-to-monitor-model-drift-in-machine-learning-workloads&plcmt=in-text#introduction-to-histograms-and-heatmaps)帮我们清楚地看出 Feature 1 在训练与生产之间存在分布漂移；而 Feature 0 看不出可见的差异。

我们用两个指标来量化模型漂移：类别型数据用 KL divergence，连续型数据用 K-S 检验。两个指标都可以[用 PromQL 实现](https://github.com/boxkite-ml/boxkite/blob/master/examples/grafana-prometheus/metrics/dashboards/model.json#L119)，并配上相应的告警阈值。查询构造的细节在[我们的演示视频](https://www.youtube.com/watch?v=07WQL8SJQwg&t=2042s&ab_channel=BasisAI)里有进一步讲解。

> 💡 **译注**：之所以分两种检验，是因为两类数据的「距离」不可通用——类别型特征的取值是离散类别，逐个桶比较概率质量用 KL divergence 更自然；连续型特征关心的是整体分布形状而非某个桶，K-S 检验基于经验累积分布的最大差距，对桶划分不敏感。用错检验会让告警要么过于迟钝、要么持续误报。

有时候，跟踪模型的推理结果也能给你的业务带来有价值的洞察。对回归模型和分类模型来说，这些 histogram 的可视化方式是类似的。

## 结论

BasisAI 在内部用 Boxkite 监控生产模型的特征分布与推理结果分布漂移。通过充分利用 Prometheus-Grafana 生态，Boxkite 把 ML 监控和软件监控统一到同一套栈里。如果你的团队已经在用 Grafana，直接导入我们的 [JSON dashboard](https://github.com/boxkite-ml/boxkite/blob/master/examples/grafana-prometheus/metrics/dashboards/model.json) 就能开始；否则可以用这份 [Docker compose 文件](https://github.com/boxkite-ml/boxkite/tree/master/examples/grafana-prometheus)在本地试起来。

---

## 总结

- **漂移是数据问题，不是代码问题**：模型上线后性能衰减，多数情况是输入分布变了，而非服务出错；因此监控对象要从「服务健康度」扩展到「特征与输出的分布形态」。
- **复用心智模型比自建体系更划算**：Boxkite 不自造存储和告警，而是把分布编码成标准 Prometheus histogram，让现成的抓取、存储、可视化、告警链路直接复用。
- **训练侧与线上侧必须同构**：两边的 histogram 桶边界要一致、特征口径要一致，否则算出来的 divergence 没有可比性——这是最容易踩的坑。
- **按数据类型选检验方法**：类别型用 KL divergence、连续型用 K-S，混用会失真。
- **适用边界**：这套方案擅长发现「分布已经偏了」，但不会解释「为什么偏」；它也不替代模型质量指标（如准确率、AUC），二者应并列而非互相取代。
- 一句话概括：把分布当成指标，漂移就从一门玄学变成了可以画在 dashboard 上、可以配阈值的时序问题。
