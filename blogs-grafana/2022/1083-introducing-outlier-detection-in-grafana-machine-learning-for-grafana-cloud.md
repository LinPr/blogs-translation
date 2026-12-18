# Grafana Cloud 的 Grafana Machine Learning 新增 Outlier Detection

> 原文标题：Introducing Outlier Detection in Grafana Machine Learning for Grafana Cloud
> 原文链接：https://grafana.com/blog/introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud/
> 发布日期：2022-12-23

---

## 核心要点

- Outlier Detection 作为 **Grafana Machine Learning** 工具集的一部分开放，面向 Grafana Cloud 的 **Pro 与 Advanced** 用户。
- 思路是「同类对象互为基线」：监控一组相似的东西（如水平扩缩的 Kubernetes pod），当其中部分开始与同伴行为不一致时告警。
- 提供两种算法：**DBSCAN** 适合「序列彼此贴得很近」的场景，逐时间戳比较打点找主簇；**MAD** 适合「序列处在稳定带内」的场景，用自身历史行为做对比。
- 敏感度滑杆（sensitivity slider）决定「正常带」有多宽，也就是数据点要多极端才会被判为 outlier。
- 默认告警规则在**至少一个 pod** 行为异常时通知；若想按「异常 pod 百分比」触发，需改用聚合式 outlier 告警规则。
- 接入路径很短：Machine Learning app 里 **Create an Outlier Detector** → 填一条返回多条序列的查询 → **Create** 命名 → 在 **Outlier Detectors** 标签页查看/编辑 → **Create Alert** 复用同一条查询建告警。

## 导读

水平扩缩的 Kubernetes 让「同类实例」变得极其常见，也让「哪个实例开始不对劲」变得极难发现——负载均衡、吵闹邻居、资源争抢都会让个别 pod 慢慢偏离同伴。Outlier Detection 把这点反过来用：既然同类对象够多，它们自身就构成一份稳健的基线。这篇文章讲清三件事：怎么用一条返回多序列的查询建出 outlier detector、敏感度如何影响判定、以及 DBSCAN 与 MAD 各自擅长什么形状的数据。读完你能判断自己手上的指标该选哪个算法，以及什么时候需要改成按百分比聚合的告警。

---

Outlier Detection 现已成为 [Grafana Machine Learning](https://grafana.com/docs/grafana-cloud/machine-learning/?pg=introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud&plcmt=in-text) 工具集的一部分，在 Grafana Cloud 中面向 Pro 和 Advanced 用户开放。有了这个功能，你可以监控一组相似的对象，比如 Kubernetes 里经负载均衡的 pod，并在其中一部分开始表现得与同伴不同时收到告警。

## Outlier Detection 是做什么的

在现代应用中，在 Kubernetes 里水平部署并扩缩容，是跟上业务增长的好办法。但监控大量 pod 会变得很有挑战：你要同时应付负载均衡、吵闹邻居（noisy neighbors）、资源争抢，以及系统涌现出的其他意外特性。规模越大，复杂度只增不减。

不过，拥有一组相似的 pod 也带来一个优势：它可以提供一份稳健的行为基线，用来做数据对比。在这个具体用例里，Outlier Detection 正是利用这一点，从 pod 这片「草堆」里挑出那根「针」，在问题扩散之前把它识别出来解决掉。

举例来说，Outlier Detection 能识别出某个 pod 的错误率相对同一服务中的其他 pod 偏高，让你去排查根因并采取措施。措施可能包括扩副本、调整资源分配，或者把 pod 迁到集群里的其他节点。

## 如何在 Grafana Machine Learning 中使用 Outlier Detection

打开 Grafana Cloud 里的 Grafana Machine Learning 应用，点击 **Create an Outlier Detector**。输入一条能返回多条序列的查询，比如某个工作负载的 Kubernetes CPU 指标。例如：

```
(namespace, pod, container) (rate(container_cpu_usage_seconds_total{namespace="machine-learning"}[5m]))
```

用一条合适的查询，你会看到数据被可视化出来：outlier 标为黄色，正常带（band of normality）标为蓝色。接着可以用敏感度滑杆调整这个带的厚度，从而配置数据点要多极端才会被标记为 outlier。

对结果满意后，点击 **Create**，给这个 outlier detector 起个名字、写个描述，再点 **Create Outlier**。之后你就能在 Machine Learning 应用的 **Outlier Detectors** 标签页里查看和编辑它。

下图是从建检测器到出告警的路径：检测器建好之后，告警直接复用它的查询，不必重新写一遍 PromQL。

![从建检测器到出告警：一条返回多序列的查询 → 敏感度调节 → Create Outlier 保存 → Create Alert 复用同一条查询。](/images/posts/grafana/1083-introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud/01-detector-to-alert.svg)

## Grafana Alerting 与 Outlier Detection

想在数据中检测到 outlier 时收到告警，就把 [Grafana Alerting](https://grafana.com/products/alerting/?pg=introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud&plcmt=in-text) 和 outlier detector 一起用。查看你已创建的 outlier detector，点击 **Create Alert** 按钮。这会把你带到熟悉的告警创建页面，查询已经预配好。选一个告警文件夹，点 **Save**。

默认告警会在**至少一个 pod** 行为异常时通知你。如果要按「一定百分比的 pod 异常」来告警，请使用基于聚合的 outlier 告警规则。更多信息请参考 [Grafana Machine Learning 文档](https://grafana.com/docs/grafana-cloud/machine-learning/outlier-detection/?pg=introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud&plcmt=in-text#creating-an-aggregated-outlier-based-alert)。

> 💡 **译注**：这里默认规则与聚合规则的区别不在触发阈值高低，而在**求值维度**。默认规则对每条序列单独求值，任何一条越界就进入 firing，适合「绝对不能有漏网之鱼」；聚合规则先把「异常序列数 / 总序列数」算成一个比例再比较阈值，等于给告警加了「影响面」这个过滤条件，代价是少量异常会被统计稀释——所以它更适合副本数多、单个 pod 抖动频繁的场景。

## 认识 Outlier Detection 的两种算法

我们上线 Outlier Detection 时提供了两种可选的检测算法：DBSCAN 和 MAD。它们都是识别序列中异常数据的方法，但各有特征、能发现不同类型的 outlier，所以值得在这里把差异讲清楚。

- **DBSCAN** 把每个时间戳上的数据拿来比较，识别出主要簇（primary clusters），再据此找出 outlier。DBSCAN 最适合那些**走势紧密贴合**的序列。
- **MAD** 把序列的当前行为与自身历史行为对比，找出显著偏离。MAD 最适合那些**处在稳定带内**的序列。

举例来说，如果你有一个指标，其各条序列走势稳定、彼此靠得很近，那你可以用 MAD 来识别某条或某几条序列何时偏离了这个稳定带（下图中蓝色为稳定带，黄色为 outlier）。

DBSCAN 则不会把这种情况判为 outlier，因为所有序列仍然彼此靠得很近。

反过来，如果某个指标的序列只落在一个很宽的带内（比如它带有向上的趋势），MAD 可能难以可靠地识别出仍在带内的异常。注意下图里只发现了少数几个点。

但在这个场景中，DBSCAN 对偏离常态的识别要好得多，你也可以调高敏感度，让它的结论更可信。

注意在 DBSCAN 下，正常带（上图蓝色区域）会跟随数据的趋势一起移动。

下图把两种算法的适用边界并排摆出来：

![DBSCAN 按同一时间戳上序列间的相对位置找离群点，正常带随趋势移动；MAD 按每条序列自身的历史分布找偏离，适合稳定带内的数据。](/images/posts/grafana/1083-introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud/02-dbscan-vs-mad.svg)

我们建议你用两种算法都试一遍你的数据，并调整敏感度，看看哪种最合适。

## 现在就在 Grafana Machine Learning 中试用 Outlier Detection

Grafana Machine Learning 里的 Outlier Detection 是识别一组相似 pod 中异常数据的有力工具。它今天已作为 Grafana Cloud 中 Grafana ML 的一部分，面向 Pro 和 Advanced 用户提供。（如果你还没有在用 Grafana Cloud，[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。）

如果有任何问题，或者想分享你的使用经验，欢迎来 [Grafana Labs 社区 Slack 工作区](https://slack.grafana.com/?pg=introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud&plcmt=in-text)的 #machine-learning 频道找我们。

更多信息请参考 [Grafana Machine Learning 文档](https://grafana.com/docs/grafana-cloud/machine-learning/outlier-detection/?pg=introducing-outlier-detection-in-grafana-machine-learning-for-grafana-cloud&plcmt=in-text)。祝你在数据里玩得开心、挖到洞察！

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 和仪表盘最省事的方式。我们有慷慨的永久免费额度，也有适配各种使用场景的付费方案。[现在免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)！*

---

## 总结

- **Outlier Detection 解决的是「同类群体里的个体偏差」**，而不是单条序列的绝对阈值告警。它的前提是同类对象数量足够多、行为可比，否则没有基线可谈。
- **算法选择取决于数据形状**：序列彼此贴合、有明显趋势 → DBSCAN，正常带会跟着趋势走；序列处在稳定带内、带状上下小幅漂移 → MAD。选错算法时，DBSCAN 会漏掉「整体移动」的异常，MAD 会漏掉「始终在宽带内」的异常。
- **敏感度是唯一的调参旋钮**，它控制正常带的厚度。调高的效果是判定更保守，代价是漏报——文章建议两种算法都试、都调，而不是只调一个参数。
- **告警粒度是一个业务决策**：默认规则「至少一个 pod 异常」适合强约束场景；聚合规则按异常比例触发，适合副本多、抖动频繁、需要压制噪音的团队。
- **接入成本低的原因**：detector 只要一条返回多序列的查询，建告警时查询自动预填，检测与告警共用同一个求值对象，不必再维护两套配置。
