# 冒烟测试：新手指南

> 原文标题：Smoke testing: A beginner's guide
> 原文链接：https://grafana.com/blog/smoke-testing/
> 发布日期：2024-01-31

---


## 核心要点

- 这类负载测试用少量 VU 运行测试 —— 超过 5 个 VU 就可以算是迷你负载测试了
- %3Aquality(90)%2F&w=3840&q=75)
- 要更全面的测试逻辑，可以在我们的 k6 文档中找到更多负载测试示例
- 每次创建或更新脚本，都跑一次冒烟测试。 因为冒烟测试验证的正是测试脚本，尽量每次创建或更新脚本时都跑一次。避免用未经验证的脚本运行其他测试类型
- 冒烟测试是闸门，不是结论 —— 它的作用是决定「能不能开始认真压」

## 导读

冒烟测试是一种[负载测试](https://grafana.com/load-testing/?pg=smoke-testing&plcmt=in-text)类型，负载极小，用于验证系统在最小负载下工作正常，并采集基线性能数值。（全文分 2 个小节展开。）

---

这类[负载测试](https://grafana.com/load-testing/types-of-load-testing/?pg=smoke-testing&plcmt=in-text)用少量 VU 运行测试 —— 超过 5 个 VU 就可以算是迷你负载测试了。

同样，测试应执行很短时间，要么迭代次数很少，要么[时长](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=smoke-testing&plcmt=in-text#duration)从几秒到最多几分钟。

%3Aquality(90)%2F&w=3840&q=75)

在某些测试语境中，冒烟测试也被称为 *shakeout test*。

## 什么时候跑冒烟测试

团队应在每次创建或更新测试脚本时跑冒烟测试。每次相关应用代码更新时也应做冒烟测试。

把冒烟测试作为第一步是个好实践，目标如下：

- 验证你的测试脚本没有错误。
- 验证系统在最小负载下不抛出任何错误（性能或系统相关）。
- 采集系统在最小负载下响应的基线性能指标。
- 借助简单逻辑，充当合成测试，用来监控生产环境的性能与可用性。

### 冒烟测试的考量

准备冒烟测试时，考虑以下几点：

- **每次创建或更新脚本，都跑一次冒烟测试。** 因为冒烟测试验证的正是测试脚本，尽量每次创建或更新脚本时都跑一次。避免用未经验证的脚本运行其他测试类型。
- **保持吞吐量小、时长短。** 把你的测试脚本配置为由少量 VU（2 到 20 个）执行，迭代次数很少或时长很短（30 秒到 3 分钟）。下面是使用开源[负载测试工具](https://grafana.com/load-testing/load-testing-tools/?pg=smoke-testing&plcmt=in-text) Grafana k6 的测试脚本：


```
import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
	vus: 3, // Key for Smoke test. Keep it at 2, 3, max 5 VUs
	duration: "1m", // This can be shorter or just a few iterations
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

以下脚本是一个冒烟测试示例。你可以复制它、改动 endpoint，然后开始测试。要更全面的测试逻辑，可以在我们的 [k6 文档](https://grafana.com/docs/k6/latest/examples/?pg=blog&plcmt=body-txt)中找到更多[负载测试示例](https://grafana.com/load-testing/load-testing-examples/?pg=smoke-testing&plcmt=in-text)。冒烟测试的 VU 曲线应大致如下：

%3Aquality(90)%2F&w=3840&q=75)

下图把冒烟测试在整体测试流程中的位置画出来：

```
  脚本创建/更新
       │
       ▼
  ┌──────────────┐   有脚本错误    ┌──────────────────┐
  │  smoke test  │──────────────▶│ 先修脚本，别再往下 │
  │  2~5 VU      │                └──────────────────┘
  │  30s~3min    │   性能异常      ┌──────────────────┐
  │              │──────────────▶│ 报问题、修环境      │
  └──────┬───────┘                └──────────────────┘
         │ 零错误 + 基线可接受
         ▼
  ┌──────────────────────────────────────────────┐
  │  average → stress / spike / breakpoint / soak │
  └──────────────────────────────────────────────┘
```

冒烟测试是闸门，不是结论 —— 它的作用是决定「能不能开始认真压」。

## 冒烟测试结果：分析

冒烟测试首先验证你的脚本能无错运行。如果出现任何脚本相关错误，先修脚本，再尝试任何更大范围的测试。

另一方面，如果你在这么少的 VU 数下就注意到性能糟糕，那就上报、修好你的环境，然后再用冒烟测试试一次，之后才做其他测试。

一旦冒烟测试显示零错误、性能结果看起来可接受，你就可以进入其他测试类型了。

> 💡 **译注**：`default` 是 k6 的约定入口函数名 —— 每个 VU 每次迭代都会调用它，所以脚本里必须有一个 `export default function`。本文示例把 `2 到 20` 个 VU 与「超过 5 个就算迷你负载测试」并置，是因为实际使用时 2~5 个 VU 足以暴露脚本错误，再多就不是冒烟测试而是负载测试了。另外冒烟测试还有第二种用途：把同一份简单脚本定时在生产环境跑，就是最朴素的合成监控。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 这类负载测试用少量 VU 运行测试 —— 超过 5 个 VU 就可以算是迷你负载测试了
- %3Aquality(90)%2F&w=3840&q=75)
- 要更全面的测试逻辑，可以在我们的 k6 文档中找到更多负载测试示例

**行文脉络**

- 什么时候跑冒烟测试
- 冒烟测试结果：分析

*（本段由正文结构与核心要点自动整理。）*
