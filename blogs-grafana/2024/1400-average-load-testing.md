# 平均负载测试：新手指南

> 原文标题：Average-load testing: A beginner's guide
> 原文链接：https://grafana.com/blog/average-load-testing/
> 发布日期：2024-01-31

---


## 核心要点

- 把负载逐步提升到目标平均值。 也就是说，要有一个爬坡期（ramp-up）。这个阶段通常占总测试时长的 5% 到 15%。爬坡期有很多重要用途
- 1. 提升脚本的活动量，直到达到期望的用户数与吞吐量
- 如果你用云服务（例如 Grafana Cloud k6）运行测试，爬坡能让自动化的性能告警理解系统的预期行为
- %3Aquality(90)%2F&w=3840&q=75)
- 2. 把该负载保持一段时间

## 导读

平均负载测试是一种[负载测试](https://grafana.com/load-testing/?pg=average-load-testing&plcmt=in-text)，用于评估系统在典型负载下的表现。典型负载可能是生产环境中的一个平常日子，或一个平均时刻。（全文分 4 个小节展开。）

---

平均负载测试模拟反映生产环境平均行为的并发用户数与每秒请求数。这类测试通常会逐步提升吞吐量或 VU，并把该平均负载保持一段时间。视系统特性不同，测试可能突然结束，也可能有短暂的降载期。

%3Aquality(90)%2F&w=3840&q=75)

由于「load test」这个词常常泛指所有模拟流量的[负载测试类型](https://grafana.com/load-testing/types-of-load-testing/?pg=average-load-testing&plcmt=in-text)，本指南用 *average-load test* 这个名字以免混淆。在某些测试语境中，平均负载测试也被称为 *day-in-life test* 或 *volume test*。

## 什么时候跑平均负载测试

平均负载测试有助于了解系统在典型日子（普通负载）里是否满足性能目标。这里的*典型日子*指平均数量的用户同时访问应用、做着正常平均工作的情形。

你应当在以下情况下跑平均负载测试：

- 评估系统在典型负载下的性能。
- 在爬坡期或满负载期识别早期的退化迹象。
- 确保系统在变更（代码与基础设施）之后仍满足性能标准。

## 需要考虑的点

准备平均负载测试时，请考虑以下方面：

- **了解系统中每个进程的具体用户数与典型吞吐量。** 要找到这些数据，查看能从生产环境提供信息的 APM 或分析工具。如果你无法访问这类工具，业务方必须提供这些估算。
- **把负载逐步提升到目标平均值。** 也就是说，要有一个爬坡期（ramp-up）。这个阶段通常占总测试时长的 5% 到 15%。爬坡期有很多重要用途：

  - 给系统时间预热或自动扩容以应对流量。
  - 让你能对比低负载阶段与平均负载阶段的响应时间。
  - 如果你用云服务（例如 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)）运行测试，爬坡能让自动化的性能告警理解系统的预期行为。
- **保持平均负载的时间要长于爬坡期。** 争取让平均负载持续时长至少是爬坡期的五倍，以便在足够长的时间段上评估性能趋势。
- **考虑降载期。** 降载期是虚拟用户活动逐渐减少的阶段。降载期通常与爬坡期一样长，或略短一些。

## 平均负载测试示例

> *注：如果这是你第一次跑负载测试，我们建议从小的规模开始，或者把爬坡配置得慢一些。你的应用与基础设施可能没有你以为的那么坚固。我们见过成千上万的用户跑负载测试，很快就让他们的应用（或预发环境）崩了。*

平均负载测试的目标是模拟生产环境典型日子里的平均活动量。模式遵循这样的序列：

1. 提升脚本的活动量，直到达到期望的用户数与吞吐量。
2. 把该负载保持一段时间。
3. 视测试用例而定，停止测试或让它逐渐降载。

下面演示如何用开源[负载测试工具](https://grafana.com/load-testing/load-testing-tools/?pg=average-load-testing&plcmt=in-text) Grafana k6，在 `options` 对象中配置负载：


```
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	// Key configurations for avg load test in this section
	stages: [
		{ duration: "5m", target: 100 }, // traffic ramp-up from 1 to 100 users over 5 minutes.
		{ duration: "30m", target: 100 }, // stay at 100 users for 30 minutes
		{ duration: "5m", target: 0 }, // ramp-down to 0 users
	],
};

export default () => {
	const urlRes = http.get("https://test-api.k6.io");
	sleep(1);
	// MORE STEPS
	// Here you can have more steps or complex script
	// Step1
	// Step2
	// etc.
};
```

这个脚本逻辑只有一个请求（打开一个网页）。你的测试行为很可能有更多步骤。如果你想看使用 groups、checks、thresholds 与辅助函数的更复杂测试，可以在我们的 [Grafana k6 文档](https://grafana.com/docs/k6/latest/examples?pg=average-load-testing&plcmt=in-text)中找到更多[负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=average-load-testing&plcmt=in-text)。

平均负载测试的虚拟用户（VU）或吞吐量曲线大致如下：

%3Aquality(90)%2F&w=3840&q=75)

下图把三个阶段的时间轴画出来：

```
 VU
 100 │            ┌──────────────────────────────┐
     │           /                                \
     │          /                                  \
     │         /                                    \
   0 │────────/                                      \──────────▶ 时间
     └──────┴────────┴──────────────────────────────┴────────
        爬坡期        满负载期（≥ 5 倍爬坡时长）          降载期
        5m            30m                              5m
```

爬坡与降载不必对称，但爬坡不能省 —— 它决定了你能否分清「慢」是负载造成的还是预热造成的。

## 结果分析

平均负载测试的最初结论出现在爬坡期 —— 用来发现响应时间是否随负载上升而退化。有些系统甚至在爬坡期就会失败。

测试会验证系统在满负载期间性能与资源消耗是否保持稳定，因为有些系统会在这段期间表现出异常行为。

一旦你确认系统在典型负载下表现良好且能存活，你可能需要进一步加压，以确定它在超标条件下的行为。其中一些超标条件被称为[压力测试](https://grafana.com/blog/2024/01/30/stress-testing/?pg=average-load-testing&plcmt=in-text)。

> 💡 **译注**：平均负载测试最容易出错的地方是「平均」这个前提本身 —— 如果生产流量有明显的每日峰值，那么用平均值压测通过并不代表安全，峰值时段依然会打挂。所以实践中常把 average-load test 与 spike test 配对使用：前者证明常态可用，后者证明峰谷切换可控。另外 k6 的 `stages` 采用线性插值，`target` 是 VU 目标值而非 RPS，要按 RPS 定点请改用 arrival-rate executor。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 把负载逐步提升到目标平均值。 也就是说，要有一个爬坡期（ramp-up）。这个阶段通常占总测试时长的 5% 到 15%。爬坡期有很多重要用途
- 1. 提升脚本的活动量，直到达到期望的用户数与吞吐量
- 如果你用云服务（例如 Grafana Cloud k6）运行测试，爬坡能让自动化的性能告警理解系统的预期行为

**行文脉络**

- 什么时候跑平均负载测试
- 需要考虑的点
- 平均负载测试示例
- 结果分析

*（本段由正文结构与核心要点自动整理。）*
