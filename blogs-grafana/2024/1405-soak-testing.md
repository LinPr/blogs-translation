# 浸泡测试：新手指南

> 原文标题：Soak testing: A beginner's guide
> 原文链接：https://grafana.com/blog/soak-testing/
> 发布日期：2024-01-31

---


## 核心要点

- 把时长配置得显著长于任何其他测试。 一些典型取值是 3、4、8、12、24 以及 48 到 72 小时
- 1. 提升负载，直到达到平均用户数或吞吐量
- %3Aquality(90)%2F&w=3840&q=75)
- 2. 把该负载保持相当长的时间
- 3. 最后，视测试用例而定，停止或逐渐降载

## 导读

浸泡测试是[负载测试](https://grafana.com/load-testing/?pg=soak-testing&plcmt=in-text)的另一种变体，与平均负载测试类似。它聚焦于长时间段，分析以下内容：（全文分 3 个小节展开。）

---

- 系统在长时间段内性能与资源消耗的退化。
- 系统在长时间段内的可用性与稳定性。

浸泡测试与平均负载测试的差别在测试时长。在浸泡测试中，峰值负载（通常是平均水平）的持续时间会延长到数小时甚至数天。尽管时长显著更长，浸泡测试的爬坡期与降载期与平均负载测试相同。

%3Aquality(90)%2F&w=3840&q=75)

在某些测试语境中，浸泡测试也被称为 *endurance*、*constant high load* 或 *stamina* 测试。

## 什么时候做浸泡测试

大多数系统必须持续开机并连续工作数天、数周、数月而不需干预。这个测试验证系统在长时间使用下的稳定性与可靠性。

这类[负载测试](https://grafana.com/load-testing/types-of-load-testing/?pg=soak-testing&plcmt=in-text)检查那些只有长时间运行后才出现的常见性能缺陷。这些问题包括响应时间退化、内存或其他资源泄漏、数据饱和以及存储耗尽。

### 需要考虑的点

准备跑浸泡测试时，请考虑以下几个方面：

- **把时长配置得显著长于任何其他测试。** 一些典型取值是 3、4、8、12、24 以及 48 到 72 小时。
- **如有可能，复用平均负载测试脚本。** 只把峰值阶段的时长改为上述取值。
- **不要在跑过冒烟测试与平均负载测试之前跑浸泡测试。** 每种测试揭示不同的问题。先跑这个可能造成困惑与资源浪费。
- **监控后端资源与代码效率。** 既然我们要检查系统退化，强烈建议监控后端资源与代码效率。在所有测试类型中，后端监控对浸泡测试尤其重要。

## 在 Grafana k6 中做浸泡测试

浸泡测试几乎与平均负载测试相同，唯一差别是负载平台期的时间更长。

1. 提升负载，直到达到平均用户数或吞吐量。
2. **把该负载保持相当长的时间。**
3. 最后，视测试用例而定，停止或逐渐降载。

在 `options` 对象中配置负载时长：


```
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	// Key configurations for Soak test in this section
	stages: [
		{ duration: "5m", target: 100 }, // traffic ramp-up from 1 to 100 users over 5 minutes.
		{ duration: "8h", target: 100 }, // stay at 100 users for 8 hours!!!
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

要更复杂的行为，可以参阅我们 [k6 文档](https://grafana.com/docs/k6/latest/examples?pg=soak-testing&plcmt=in-text)中更多[负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=soak-testing&plcmt=in-text)。

注意，与平均负载测试一样，峰值负载平台停在 100 VU。浸泡测试的差别在时长 —— 这次浸泡的峰值负载保持八小时，而不是几分钟。

%3Aquality(90)%2F&w=3840&q=75)

下图把浸泡测试与平均负载测试的曲线对比画出来：

```
 VU
 100 │         ┌────────────────────────────────────────────┐
     │        /│                                            │\
     │       / │                                            │ \
     │      /  │                                            │  \
   0 │─────/───┴────────────────────────────────────────────┴───\──▶ 时间
     └─── 5m ────────────────────── 8h ───────────────────── 5m ──
         爬坡                     平台期                     降载

 平均负载测试：同样形状，但平台期只有 30m
 浸泡测试    ：平台期拉到 8h ~ 数天，爬坡与降载时长不变
```

形状完全一样，唯一被拉长的是中间那段平台 —— 而泄漏类问题只会在那段长得离谱的平台里显现。

## 浸泡测试结果：分析

如果我们在[冒烟测试](https://grafana.com/blog/2024/01/30/smoke-testing/?pg=soak-testing&plcmt=in-text)与[平均负载测试](https://grafana.com/docs/k6/latest/testing-guides/test-types/load-testing/?pg=soak-testing&plcmt=in-text)之后执行这个测试，那么系统应已在此前场景下表现良好。在这个测试中，随时间推移监控任何性能指标的变化。试着把任何影响与后端测量变化关联起来 —— 这些变化表明随时间发生的退化。这类变化可能是前面提到的渐进退化，也可能是响应时间与后端硬件资源的突然变化（或改善）。要检查的后端资源包括已消耗的 RAM、CPU、网络、云资源增长等。

预期结果是：后端性能与资源利用率在长时间段内保持稳定，或处于预期波动范围之内。

> 💡 **译注**：浸泡测试专门抓的是「累积型」缺陷，典型有三类：内存/句柄泄漏（RSS 单调上升不回落）、连接池或日志文件耗尽（达到上限后突然失败）、以及缓存/索引膨胀导致延迟缓慢爬升。所以它的判据不是「平均延迟达标」，而是「平台期内延迟与资源曲线有没有单调趋势」。这也是为什么必须同时看后端资源 —— 只看 k6 端的响应时间，你可能要等到系统快挂掉才发现异常。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 把时长配置得显著长于任何其他测试。 一些典型取值是 3、4、8、12、24 以及 48 到 72 小时
- 1. 提升负载，直到达到平均用户数或吞吐量
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 什么时候做浸泡测试
- 在 Grafana k6 中做浸泡测试
- 浸泡测试结果：分析

*（本段由正文结构与核心要点自动整理。）*
