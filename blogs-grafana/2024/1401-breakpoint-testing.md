# 断裂点测试：新手指南

> 原文标题：Breakpoint testing: A beginner's guide
> 原文链接：https://grafana.com/blog/breakpoint-testing/
> 发布日期：2024-01-31

---


## 核心要点

- k6 提供两种提升活动量的方式：增加 VU 或提升吞吐量（开放模型与封闭模型）
- 要在 CLI 中手动停止 k6，在 Linux 或 Windows 上按 Ctrl+C，在 Mac 上按 Command+.
- %3Aquality(90)%2F&w=3840&q=75)
- 逐步提升负载。 突然的抬升会让你难以定位系统开始失败的原因与时刻
- 要用 threshold 停止测试，必须把 abortOnFail 定义为 true。详情请参考 Thresholds

## 导读

断裂点测试是一种旨在找出系统极限的[负载测试](https://grafana.com/load-testing/?pg=breakpoint-testing&plcmt=in-text)。你可能想了解这些极限，原因包括：（全文分 4 个小节展开。）

---

- 调整或照看系统的薄弱点，把更高的极限推到更高水平。
- 帮助规划这些情形下的补救步骤，并为系统接近这些极限做好准备。

换句话说，知道系统在哪里、以何种方式开始失败，有助于为这类极限做好准备。

断裂点测试会把负载抬升到不切实际的高数值。随着 thresholds 开始失败，这类测试通常必须手动或自动停止。当这些问题出现时，系统就已到达极限。

%3Aquality(90)%2F&w=3840&q=75)

断裂点测试是另一种[负载测试类型](https://grafana.com/load-testing/types-of-load-testing/?pg=breakpoint-testing&plcmt=in-text)，并没有明确的命名共识。在某些测试语境中，它也被称为 *capacity*、*point load* 与 *limit testing*。

## 什么时候跑断裂点测试

团队在必须了解系统各种极限时执行断裂点测试。可能值得跑断裂点测试的情形包括：

- 需要知道系统的负载是否会持续增长
- 当前资源消耗被认为偏高
- 在代码库或基础设施发生重大变更之后

这个测试类型多久跑一次，取决于触达系统极限的风险，以及预置基础设施组件的变更次数。

断裂点测试跑完、系统极限被识别之后，你可以在调优之后再重复该测试，以验证调优对极限的影响。重复「测试—调优」循环，直到团队满意为止。

## 需要考虑的点

- **在弹性云环境中避免断裂点测试。** 弹性云环境会随组织的需求变化而调整 CPU、内存与存储消耗等资源。弹性环境可能在断裂点测试期间扩容，结果你只找到了云账号账单的极限。如果你在云环境上跑断裂点测试，*强烈建议在所有受影响的组件上关掉弹性*。
- **逐步提升负载。** 突然的抬升会让你难以定位系统开始失败的原因与时刻。
- **系统失败对不同团队可能意味着不同事情。** 你可能想分别识别以下失败点：

  - 性能退化：响应时间上升，用户体验下降。
  - 性能糟糕：响应时间到了用户体验严重恶化的地步。
  - 超时：进程因响应时间极高而失败。
  - 错误：系统开始返回 HTTP 错误码。
  - 系统崩溃：系统彻底垮掉。
- **这个测试可以重复多次。** 在断裂点测试之后对系统做了调优或调整后，重复该测试可能让你把系统推得更远。
- **只在系统已知在其他所有测试类型下表现良好时才跑断裂点测试。** 如果系统在其他负载测试类型下表现糟糕，断裂点测试可能走得太远。

## 在 k6 中做断裂点测试

断裂点测试很直接。负载缓慢爬升到相当高的水平，没有平台期、降载期或其他阶段，而且通常在到达指示点之前就已经失败。

k6 提供两种提升活动量的方式：增加 VU 或提升吞吐量（[开放模型与封闭模型](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/open-vs-closed/?pg=blog&plcmt=body-txt)）。与其他负载测试类型不同 —— 那些类型应在系统退化到某一点时停下 —— 断裂点测试的负载即使在系统开始退化时也会继续上升。因此建议对断裂点测试使用 [ramping-arrival-rate](https://grafana.com/docs/k6/latest/using-k6/scenarios/executors/ramping-arrival-rate/?pg=blog&plcmt=body-txt)。

测试持续提升负载或 VU，直到抵达定义的断裂点或系统极限，此时测试停止或被中止。

下面是开源[负载测试工具](https://grafana.com/load-testing/load-testing-tools/?pg=breakpoint-testing&plcmt=in-text) Grafana k6 的测试脚本：


```
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	// Key configurations for breakpoint in this section
	executor: "ramping-arrival-rate", //Assure load increase if the system slows
	stages: [
		{ duration: "2h", target: 20000 }, // just slowly ramp-up to a HUGE load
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

%3Aquality(90)%2F&w=3840&q=75)

测试必须在完成计划执行之前被停止。你可以手动停止，也可以用 threshold 停止：

- 要在 CLI 中手动停止 k6，在 Linux 或 Windows 上按 `Ctrl`+`C`，在 Mac 上按 `Command`+`.`。
- 要用 threshold 停止测试，必须把 abortOnFail 定义为 true。详情请参考 [Thresholds](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=blog&plcmt=body-txt)。

下图把断裂点测试的负载曲线与「停止条件」画在一起：

```
 吞吐量/ VU
   ▲
   │                                              ╱ ✗ 达到系统极限
   │                                            ╱     （手动 Ctrl+C 或
   │                                          ╱       abortOnFail=true）
   │                                        ╱
   │                                      ╱  ← 响应时间开始变差，
   │                                    ╱     但负载继续上升
   │                                  ╱
   │                                ╱
   │                              ╱
   │                            ╱
   │                          ╱
   └────────────────────────╱────────────────────────────▶ 时间（2h 缓慢爬坡）
      无平台期 / 无降载期，只有一路向上的斜坡
```

与其他测试类型的关键差别是：明明看到退化也不收手 —— 目的就是把退化推到彻底断裂那一点。

## 断裂点测试：结果分析

断裂点测试必须造成系统失败。负载测试帮我们识别系统的失败点，以及系统到达极限后的行为。

一旦系统极限被识别，团队有两个选择：接受它，或调优系统。

如果决定接受极限，测试结果能帮团队在系统接近这些极限时做好准备并采取行动。这些行动可能包括：

- 阻止触达这些极限
- 扩充系统资源
- 针对系统在极限处的行为实施纠正措施
- 调优系统以延展极限

如果采取的行动是调优系统，那么调优后重复断裂点测试，看看系统极限移动到了哪里、有没有移动。

总的来说，团队必须确定断裂点测试的重复次数、系统能被调优多少，以及每次演练后极限能被推到多远。

> 💡 **译注**：断裂点测试在弹性云上极易失效，因为云会自动扩容，你压出来的不是应用极限而是配额上限 —— 更糟的是账单会先撞到极限。所以文中强调要关掉 elasticity。另外这里用 `ramping-arrival-rate` 而不是 VU 模式的原因在于 open model：即便被测系统已经慢到无法响应，arrival rate 仍会按计划发请求，压力不会「自我衰减」，因此能真正压到断裂点。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 Grafana k6 与性能测试最省事的方式。我们提供慷慨的永久免费套餐以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- k6 提供两种提升活动量的方式：增加 VU 或提升吞吐量（开放模型与封闭模型）
- 要在 CLI 中手动停止 k6，在 Linux 或 Windows 上按 Ctrl+C，在 Mac 上按 Command+
- %3Aquality(90)%2F&w=3840&q=75)

**行文脉络**

- 什么时候跑断裂点测试
- 需要考虑的点
- 在 k6 中做断裂点测试
- 断裂点测试：结果分析

*（本段由正文结构与核心要点自动整理。）*
