# 用 Grafana k6 在系统可观测性与性能测试中实现更好的异常检测

> 原文标题：Better anomaly detection in system observability and performance testing with Grafana k6
> 原文链接：https://grafana.com/blog/better-anomaly-detection-in-system-observability-and-performance-testing-with-grafana-k6/
> 发布日期：2023-09-26

---


## 核心要点

- 由于 LOF（Local Outlier Factor，局部离群因子）算法不基于正确数据检测异常，我们要等测试场景中至少有 40 个结果
- xk6 允许用 Go 写代码，然后与 k6 核心版本集成
- 事务错误：错误数上升，例如 500（服务端错误）或 404（未找到），而此前测试中并未出现
- 我理解了问题与解决思路，也知道会用 xk6 来实现这个工具
- 自动化性能测试结果分析流程的第一个关键步骤，是把 CI/CD 与质量门禁（quality gates）集成起来（最初用 Keptn，后来在 Grafana k6 层面做）

## 导读

*Grzegorz Piechnik 是一名性能工程师，运营自己的[博客](https://medium.com/@gpiechnik)，制作 YouTube 视频，并开发[开源](http://github.com/gpiechnik2/)工具。他也是 [k6 Champion](https://k6.io/champions-program/)。可以在[这里](https://gpiechnik.com)关注他。*（全文分 5 个小节展开。）

---

从进入 IT 行业开始，我就被教导要把工作中每件可重复的事自动化。说到性能测试与系统可观测性，总有一件事让我不爽：自动化不足。进入项目时，我遇到的要么是技术障碍，要么是预算限制。这让我萌生了一个想法：找到一种办法，以较低的人力成本自动化掉相当一部分测试结果分析工作。

自动化性能测试结果分析流程的第一个关键步骤，是把 CI/CD 与质量门禁（quality gates）集成起来（最初用 [Keptn](https://keptn.sh/)，后来在 [Grafana k6](https://k6.io/) 层面做）。这显著自动化了测试结果分析过程。但仍有一个看似无法逾越的问题：异常（anomalies）。它指的是数据或系统行为中不遵循预期模式或标准的偏离与不规则。它们可以基于标准差、相对平均值的最大最小值等标准来识别。

在自动化结果分析方面，我发现 [Grafana k6 的 threshold](https://k6.io/docs/using-k6/thresholds/) 很有帮助 —— 借助质量门禁，我在分析上省下大量时间。但尽管 k6 这类工具有诸多优势，我在大量性能测试中注意到，缺少自动异常检测功能仍是个问题。

为应对这一挑战，我开发了一个名为 [xk6-anomaly](https://github.com/gpiechnik2/xk6-anomaly/tree/main) 的扩展，让测试结果分析更快、更精确。它不仅提升了我发现问题时的效率，还让我能把精力放在工作中其他重要方面。

本文中，我会介绍异常的基础知识，以及使用 xk6-anomaly 扩展如何帮你找到它们。

## 实践中的异常

在上面的 k6 汇总结果中，你可以看到服务器响应时间存在很大偏差。不过，潜在异常可以从几个维度检测。最常见的例子包括：

- **响应延迟：**相比此前测量值或预期，服务器响应时间突然增加。
- **资源使用峰值：**测试期间 CPU、内存、磁盘或网络使用量意外飙升。
- **事务错误：**错误数上升，例如 500（服务端错误）或 404（未找到），而此前测试中并未出现。
- **连接数上限：**系统突然达到最大并发连接数，导致新请求被拒绝。
- **数据库复制错误：**集群或服务器之间数据复制的延迟或错误。
- **吞吐量骤降：**系统每秒处理的请求变少，尽管尚未达到理论最大值。

总之，异常几乎可能在*任何地方*发生。

按类型可以把它们分为：

- **离群点（Outliers）：**数据采集期间零星出现的短时/轻微不规则。
- **事件漂移（Event shifts）：**相对此前规律行为的系统性或突发变化。
- **缓慢漂移（Drifts）：**数据中长期、无方向性的缓慢变化。

2022 年我参与的一个项目特殊到即便生产上出现单个错误都不可接受。因此必须确定哪些测试指标指示了潜在异常。长时间反复分析往往相同的数据，让我的工作变得机械，也导致了疏漏。我那个异常检测工具的想法就是那时诞生的。

## 寻找异常

我已经知道异常可能出现在应用的所有层面 —— 从内存使用，到响应时间，再到连接数上限 —— 但要覆盖所有层面，就需要一个能分析来自多种[数据源](https://grafana.com/docs/grafana/latest/datasources/?pg=better-anomaly-detection-in-system-observability-and-performance-testing-with-grafana-k6&plcmt=in-text#built-in-core-data-sources/?pg=blog&plcmt=body-txt)的异常的工具，要么已有、要么自建。由于我每天用 k6，而我主要关心的是该工具采集的指标，自然的选择就是聚焦于从 k6 中提取的指标。

用于扩展 k6 能力的工具是 [xk6](https://github.com/grafana/xk6)。它是因为 k6 日益流行、性能测试人员需求越来越复杂而开发的。xk6 允许用 Go 写代码，然后与 k6 核心版本集成。这使得引入自定义方案成为可能，例如操作 Apache Kafka。

在深入工具实现之前，我们再聊聊异常本身。

## 异常检测实战

异常检测会使用统计技术、机器学习算法或深度学习来分析数据，识别给定数据集中显著偏离预期行为或常态的模式。

有两种具体的异常检测方式：

**1. 在给定数据集内寻找偏离 ——**例如有一个数组：


```
const data = [1, 2, 3, 3, 2, 3, 1, 3, 11];
```

这里的离群点是 11（它相对于取值为 1、2、3 的其他元素显得突兀）。

**2. 基于预定义的正常（训练）数据寻找不匹配的数据。**


```
const trainingData = [1, 3, 2, 3, 3, 1, 1, 2, 1, 1, 3];
```


```
const data = [1, 3, 5, 3, 2, 1, 6, 3, 1];
```

基于正常 `trainingData`，`data` 集中的离群点是 5 和 6。

识别潜在异常有各种算法，它们在复杂度和实现方式上各不相同。下图简化展示其工作原理（正常点标为紫色，异常标为红色）：

我理解了问题与解决思路，也知道会用 xk6 来实现这个工具。

我们来看解决方案。

## xk6-anomaly 扩展

为应对自动异常检测的种种挑战，我决定在 xk6 中创建一个扩展 —— [xk6-anomaly](https://github.com/gpiechnik2/xk6-anomaly/tree/main) —— 可以在测试场景内使用。它负责在测试完成后自动进行异常检测。

通过作用于场景层而非应用层，xk6-anomaly 解决了在多种环境中运行测试的问题。此外，它在每次独立搜索中只检测真正重要的异常，提供了灵活性。由于该扩展被 k6 使用，它可以整合该工具提供的能力，从而解决了异常检测器通用性的问题。

我们来看 `xk6-anomaly` 的实际运行。

在仓库中，你可以找到这个真实[示例](https://github.com/gpiechnik2/xk6-anomaly/blob/main/examples/usageExample.js)。它同时使用两种已实现的算法对测试结果做实时分析，且只考虑响应时间。异常会被打上对应算法名与 HTTP 请求的标签。由于 LOF（Local Outlier Factor，局部离群因子）算法不基于正确数据检测异常，我们要等测试场景中至少有 40 个结果。


```javascript
import http from "k6/http";
import { group, sleep } from "k6";
import { Counter } from "k6/metrics";
import anomaly from "k6/x/anomaly";

const anomaliesMetric = new Counter("anomalies");
const trainData = [
	0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0,
	14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0,
	26.0, 27.0, 28.0, 29.0, 30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0,
	38.0, 39.0, 40.0, 41.0, 42.0, 43.0, 44.0, 45.0, 46.0, 47.0, 48.0, 49.0,
	50.0, 51.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0, 60.0, 61.0,
	62.0, 63.0, 64.0, 65.0, 66.0, 67.0, 68.0, 69.0, 70.0, 71.0, 72.0, 73.0,
	74.0, 75.0, 76.0, 77.0, 78.0, 79.0, 80.0, 81.0, 82.0, 83.0, 84.0, 85.0,
	86.0, 87.0, 88.0, 89.0, 90.0, 91.0, 92.0, 93.0, 94.0, 95.0, 96.0, 97.0,
	98.0, 99.0, 100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0,
	109.0, 110.0, 111.0, 112.0, 113.0, 114.0, 115.0, 116.0, 117.0, 118.0, 119.0,
	120.0, 121.0, 122.0, 123.0, 124.0, 125.0, 126.0, 127.0, 128.0, 129.0, 130.0,
	131.0, 132.0, 133.0, 134.0, 135.0, 136.0, 137.0, 138.0, 139.0, 140.0, 141.0,
	142.0, 143.0, 144.0, 145.0, 146.0, 147.0, 148.0, 149.0, 150.0, 151.0, 152.0,
	153.0, 154.0, 155.0, 156.0, 157.0, 158.0, 159.0, 160.0, 161.0, 162.0, 163.0,
	164.0, 165.0, 166.0, 167.0, 168.0, 169.0, 170.0, 171.0, 172.0, 173.0, 174.0,
	175.0, 176.0, 177.0, 178.0, 179.0, 180.0, 181.0, 182.0, 183.0, 184.0, 185.0,
	186.0, 187.0, 188.0, 189.0, 190.0, 191.0, 192.0, 193.0, 194.0, 195.0, 196.0,
	197.0, 198.0, 199.0, 200.0, 201.0, 202.0, 203.0, 204.0, 205.0, 206.0, 207.0,
	208.0, 209.0, 210.0, 211.0, 212.0, 213.0, 214.0, 215.0, 216.0, 217.0, 218.0,
	219.0,
];
const testData = [];

function pushAndFindAnomaly(responseTime, name) {
	testData.push(responseTime);

	// need minimum of 40 training data for lof usage
	if (testData.length >= 40) {
		const lofAnomalies = anomaly.lof(testData, 4.5);
		const lastLofAnomaly = lofAnomalies[lofAnomalies.length - 1];

		//current response time is qualified as an anomaly
		if (lastLofAnomaly && lastLofAnomaly.value == responseTime) {
			console.log("Anomaly: " + responseTime + "lof");
			anomaliesMetric.add(responseTime, {
				name: name,
				alghoritm: "lof",
			});
		}
	}

	const oneClassSvmAnomalies = anomaly.oneClassSvm(trainData, testData, 1);
	const lastOneClassSvmAnomalies =
		oneClassSvmAnomalies[oneClassSvmAnomalies.length - 1];

	// current response time is qualified as an anomaly
	if (
		lastOneClassSvmAnomalies &&
		lastOneClassSvmAnomalies.value == responseTime
	) {
		console.log("Anomaly: " + responseTime + "oneclassvm");
		anomaliesMetric.add(responseTime, {
			name: name,
			alghoritm: "oneClassSvm",
		});
	}
}

export const options = {
	iterations: 100,
};

export default function () {
	let response;
	let name;

	group("First API call", function () {
		name = "GET /";
		response = http.get("http://test.k6.io");
		pushAndFindAnomaly(response.timings.duration, name);
	});

	group("Second API call", function () {
		name = "GET / 2";
		response = http.get("http://test.k6.io");
		pushAndFindAnomaly(response.timings.duration, name);
	});

	group("Third API call", function () {
		name = "GET / 3";
		response = http.get("http://test.k6.io");
		pushAndFindAnomaly(response.timings.duration, name);
	});

	sleep(1);
}
```

执行完并把数据发到 InfluxDB 之后，指标可以在 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 中可视化。（该示例中看板链接见[这里](https://github.com/gpiechnik2/xk6-anomaly/blob/main/dashboards/k6%20Load%20Testing%20Results.json)。）你可以看到其中某次测试运行中的异常已被检测出来。

观察到问题之后，你可以采取的下一步包括接入自动报告，并通过 Slack、Microsoft Teams 或邮件发送通知。务必记住：取决于具体应用，每个异常检测函数都应单独设定错误检测的阈值。

## 异常检测带来的巨大回报

创建 xk6-anomaly 扩展之前，在性能测试领域的工作对我来说是个挑战。持续分析测试结果既耗时又常常单调。在测试数据中寻找异常要花大量时间，且需要高度专注。曾有数小时被浪费在人工检查结果上。

然而自从引入 xk6-anomaly 扩展之后，我的工作变得明显更轻松、更高效。这个工具帮我自动检测异常，省下大量时间，我现在能把精力放在性能工程师工作中更高级的方面。测试结果分析的自动化让我的工作更有满足感、更有产出。

如果你希望在性能测试中自动检测异常，我强烈建议你试试 [xk6-anomaly](https://github.com/gpiechnik2/xk6-anomaly)。

下图示意异常检测在测试流程中的位置：

```
   k6 测试执行
   ┌───────────────────────────────────────────────────────┐
   │ VU 发起请求 ──▶ 采集 timings.duration                 │
   │                      │                                │
   │                      ▼                                │
   │        pushAndFindAnomaly(responseTime)               │
   │          ├─ LOF（需 ≥40 个样本，无监督）              │
   │          └─ OneClassSVM（需 trainData 作为基线）      │
   │                      │                                │
   │                      ▼                                │
   │          anomalies 计数器（带 name / algorithm 标签） │
   └──────────────────────┬────────────────────────────────┘
                          ▼
               InfluxDB ──▶ Grafana 看板
                          │
                          ▼
               告警 / 自动报告（Slack、Teams、邮件）
```

检测发生在测试进程内，因此结果会作为普通 k6 指标流出，无需额外的后处理管道。

> 💡 **译注**：LOF 与 OneClassSVM 的适用条件不同：LOF 是**无监督**的局部密度比较，只要有足够样本即可运行（文中要求 ≥40）；OneClassSVM 需要一份「正常数据」训练集来学习边界，因此更适合已有历史基线、想检测「相对偏离」的场景。选型时先问清楚手头有没有可信的训练数据。

*准备好成为 Grafana k6 champion、向更大社区分享你的性能测试心得了吗？在我们的[近期博客](https://grafana.com/blog/2022/12/23/introducing-the-grafana-k6-champions-program/?pg=better-anomaly-detection-in-system-observability-and-performance-testing-with-grafana-k6&plcmt=in-text#what-is-the-k6-champions-program)中了解 champion 计划。或者，如果你想向社区分享你的 Grafana 故事，给我们发邮件：[stories@grafana.com](mailto:stories@grafana.com)。*

---

## 总结

**关键结论**

- 由于 LOF（Local Outlier Factor，局部离群因子）算法不基于正确数据检测异常，我们要等测试场景中至少有 40 个结果
- xk6 允许用 Go 写代码，然后与 k6 核心版本集成
- 事务错误：错误数上升，例如 500（服务端错误）或 404（未找到），而此前测试中并未出现

**行文脉络**

- 实践中的异常
- 寻找异常
- 异常检测实战
- xk6-anomaly 扩展
- 异常检测带来的巨大回报

*（本段由正文结构与核心要点自动整理。）*
