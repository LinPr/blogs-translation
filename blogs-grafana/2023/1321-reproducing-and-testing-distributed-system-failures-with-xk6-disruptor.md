# 用 xk6-disruptor 复现并测试分布式系统故障

> 原文标题：Reproducing and testing distributed system failures with xk6-disruptor
> 原文链接：https://grafana.com/blog/reproducing-and-testing-distributed-system-failures-with-xk6-disruptor/
> 发布日期：2023-10-18

---


## 核心要点

- 有件事引起 Recommendations 团队注意：超过 50% 的请求失败了
- 考虑到他们指定的延迟是 900ms ±150ms，而服务超时是 1000ms，这很令人意外
- 应该只有少数请求（约 16%）会超过 1000ms
- xk6-disruptor —— 一个为开源可靠性与负载测试工具 Grafana k6 增加故障注入能力的扩展 —— 能帮助克服这些挑战
- 并借助 xk6-disruptor 改进测试策略，从而在类似问题再次发生之前就抓住它们

## 导读

分布式系统（比如现代基于微服务的应用）具有高度可扩展性，但也高度复杂。服务之间的依赖与意料之外的交互是故障的常见成因，而这类故障素来难以测试。（全文分 6 个小节展开。）

---

[xk6-disruptor](https://k6.io/docs/javascript-api/xk6-disruptor/) —— 一个为开源可靠性与负载测试工具 [Grafana k6](https://k6.io/docs/) 增加故障注入能力的扩展 —— 能帮助克服这些挑战。

本文中，我们将看一个虚构但很有共鸣的故事：一支工程团队从一起因服务依赖行为不符合预期而引发的故障中恢复过来。我们会走过他们如何决定采取措施，并借助 xk6-disruptor 改进测试策略，从而在类似问题再次发生之前就抓住它们。

## 应用

让我们代入一支工程团队的处境，他们负责 🍕 [QuickPizza](https://github.com/grafana/quickpizza) —— 一个由同名 VC 支持创业公司运营的 Web 应用。QuickPizza 的目标是帮助终端用户应对「选哪个披萨」这件常常难以忍受的任务。按他们 CEO 的说法，他们期望「把这一选择的负担从顾客身上拿掉，让他们专注于真正重要的事：把事办成」，以此颠覆食品市场。

%3Aquality(90)%2F&w=3840&q=75)

QuickPizza 应用架构由多个运行在 Kubernetes 上、通过 HTTP 互相通信的服务组成：

%3Aquality(90)%2F&w=3840&q=75)

在我们这里的例子中，其中两个服务尤其重要：Recommendations 与 Catalog。

顾名思义，Recommendations 服务是一套精巧的推荐引擎，为用户推荐披萨组合；Catalog 服务存储制作披萨可用的各种原料，比如面团与配料。Recommendations 服务依赖 Catalog 并与其通信，以获取原料列表。

一个团队维护 Recommendations 服务，另一个独立团队维护 Catalog 服务。

## 故障

夜间，一位 QuickPizza 的满意用户在某个链接聚合站点上分享了承载该应用的 QuickPizza 网页链接。帖子获得了一些关注，一堆用户开始请求披萨推荐，这同时提高了 Recommendations 与 Catalog 服务的负载。

Catalog 服务的维护者早有准备，服务能在没有任何灾难性故障的情况下承担这一负载。然而，负载上升确实影响了 Catalog 服务的响应时间，使部分用户请求需要更长时间才能完成。

这一延迟上升并非 Recommendations 服务维护者所预料的，它导致一些发往 Catalog 的请求超时。这些失败通过返回 HTTP 500 处理，最终传到了前端。随后维护者因 Recommendations 服务的非 200 响应增多，在半夜收到了告警。

得益于日志里与超时相关的消息，Recommendations 服务的维护者弄清了问题。他们部署了一些临时对策，然后回去继续睡觉。接下来几天，团队会着手更长期的解决方案。

## 后续 —— 以及 xk6-disruptor 的价值

作为第二天事后复盘的产出，团队认为在测试套件里覆盖这类故障是个好主意。他们决定的具体行动与目标是：

1. 为调用其他服务的请求实现重试与退避（retry and backoff）机制
2. 在部署前后测试已实现的方案
3. 把该实现的测试保留为回归测试，避免问题被意外带回
4. 对其他依赖探查类似情形

行动 #1 执行起来并不特别困难。不少库内置了启用重试与退避的功能，另一些库可以通过包装来添加该能力。

经过一番调研，Recommendations 团队选择用 [xk6-disruptor](https://k6.io/fault-injection-testing/) 执行行动 #2 与 #3。xk6-disruptor 让团队能为某个服务编写测试，同时向其依赖的其他服务注入故障。这些故障是高度受控的，可以模拟延迟上升与错误码，使工程师能可靠复现导致故障的条件。使用 xk6-disruptor 的测试直接运行在开发或预发 Kubernetes 集群上；这意味着它能捕获集成测试抓不到的场景，例如针对多个依赖的故障传播。

团队相信，他们用 xk6-disruptor 编写的测试后续可被其他开发者与平台工程师迭代，用于更复杂的场景，比如：

- 测试当某个服务的依赖的依赖行为不符合预期时，该服务如何表现 —— 用集成测试较难做到这一点
- 使用[混合测试（hybrid testing）](https://k6.io/hybrid-performance-testing/)方法，理解当调用栈深处多个服务行为异常时 UI 如何表现
- 把新编写的测试扩展到其他服务，而无需改动代码
- 编写验证 SLO 的测试，并看出为达成自家 SLO 需要对依赖提出哪些 SLO

## 复现该故障

*注意：本节命令使用真实的 QuickPizza 演示应用，因此你可以自己运行！详情见 [QuickPizza GitHub 仓库](https://github.com/grafana/quickpizza)。*

Recommendations 团队先把 QuickPizza 应用部署到开发集群，从而复现了导致故障的失败：


```bash
k apply -k quickpizza/kubernetes/
```

然后编写一个测试，它：

- 复现 Catalog 服务所经历的延迟
- 同时向 Recommendations 服务发出一些请求，并确认它们成功运行

该测试完全自包含，约 50 行 JavaScript，含行内注释：


```javascript
import http from "k6/http";
import { check, sleep } from "k6";
import { ServiceDisruptor } from "k6/x/disruptor";

export const options = {
	thresholds: {
		// SLA for the Recommendations service: 99% of the requests should succeed.
		http_req_failed: ["rate<0.01"],
	},
	scenarios: {
		load: {
			// Load scenario, where we make some requests to the recommendations service.
			executor: "constant-vus",
			vus: 5,
			duration: "30s",
			startTime: "5s",
		},
		disrupt: {
			// Disruption scenario, runs in parallel with load scenario.
			executor: "shared-iterations",
			iterations: 1,
			exec: "disrupt",
		},
	},
};

// Disrupt function.
export function disrupt() {
	// Create a disruptor for the quickpizza-catalog, a dependency of the quickpizza-recommendations service.
	const disruptor = new ServiceDisruptor("quickpizza-catalog", "default");
	// Inject a 900ms ±150ms delay on this service for 40s.
	// This will cause some requests to take over 1s, which will time out with the default settings.
	disruptor.injectHTTPFaults(
		{ averageDelay: "900ms", delayVariation: "150ms" },
		"40s"
	);
}

export default function () {
	// Pizza recommendation payload.
	const restrictions = {
		maxCaloriesPerSlice: 700,
		mustBeVegetarian: false,
		excludedIngredients: ["pepperoni"],
		excludedTools: ["knife"],
		maxNumberOfToppings: 6,
		minNumberOfToppings: 2,
	};

	// Perform the request to the quickpizza-recommendations service.
	let res = http.post(
		`http://localhost:3333/api/pizza`,
		JSON.stringify(restrictions),
		{
			headers: {
				"Content-Type": "application/json",
				"X-User-ID": 23423,
			},
		}
	);
}
```

运行该测试后，团队确认他们的服务确实在超时并返回错误码：


```
$> xk6-disruptor run timeout-incident.js

          /\      |‾‾| /‾‾/   /‾‾/
     /\  /  \     |  |/  /   /  /
    /  \/    \    |     (   /   ‾‾\
   /          \   |  |\  \ |  (‾)  |
  / __________ \  |__| \__\ \_____/ .io

  execution: local
     script: timeout-incident.js
     output: -

  scenarios: (100.00%) 2 scenarios, 6 max VUs, 10m30s max duration (incl. graceful stop):
           * disrupt: 1 iterations shared among 1 VUs (maxDuration: 10m0s, exec: disrupt, gracefulStop: 30s)
           * load: 5 looping VUs for 30s (startTime: 5s, gracefulStop: 30s)

   ✗ http_req_failed................: 56.75% ✓ 21       ✗ 16
   [... Part of the output has been elided for readability]

running (00m40.8s), 0/6 VUs, 38 complete and 0 interrupted iterations
disrupt ✓ [======================================] 1 VUs  00m40.7s/10m0s  1/1 shared iters
load    ✓ [======================================] 5 VUs  30s
ERRO[0041] thresholds on metrics 'http_req_failed' have been crossed
```

有件事引起 Recommendations 团队注意：超过 50% 的请求失败了。考虑到他们指定的延迟是 900ms ±150ms，而服务超时是 1000ms，这很令人意外。应该只有少数请求（约 16%）会超过 1000ms。

为更好理解发生了什么，团队进入 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)，查看一个返回 200 的请求与一个失败并返回 500 的请求所生成的 trace：

%3Aquality(90)%2F&w=3840&q=75)

可视化发往 Recommendations 服务的请求 trace 后，端到端失败率为何高于单请求预期就清楚了：Recommendations 服务实际上会向 Catalog 服务发出多个请求，每个都有自己的超时。其中任何一个失败，都会导致 Recommendations 服务中止并返回 500 错误。

这种故障放大（failure amplification）在分布式系统中非常常见。

## 修复问题

结果发现，重试与退避功能早就内建在 QuickPizza 用来发 HTTP 请求的库里，但不幸默认关闭。要修复问题，Recommendations 团队只需启用对失败请求的重试：


```diff
diff --git a/kubernetes/kustomization.yaml b/kubernetes/kustomization.yaml
index 886cffc..02ae06b 100644
--- a/kubernetes/kustomization.yaml
+++ b/kubernetes/kustomization.yaml
@@ -24,4 +24,4 @@ configMapGenerator:
       # Trust all incoming TraceIDs for demo purposes.
       - QUICKPIZZA_TRUST_CLIENT_TRACEID=true
       # You can change other settings by adding entries to this list:
-      #- CUSTOM_ENV=CUSTOM_VALUE
+      - QUICKPIZZA_RETRIES=3
```

通过把 `QUICKPIZZA_RETRIES` 设为 `3`，QuickPizza 所用的 HTTP 库会用默认退避设置执行 3 次重试。

在修复部署后运行同样的测试，确认它有效：


```
18:56:49 ~/Staging/k6-blog/posts/2023-09-04--iterating-distributed-systems-failures-xk6-disruptor $> ~/Devel/xk6-disruptor/build/k6 run timeout-incident.js

          /\      |‾‾| /‾‾/   /‾‾/
     /\  /  \     |  |/  /   /  /
    /  \/    \    |     (   /   ‾‾\
   /          \   |  |\  \ |  (‾)  |
  / __________ \  |__| \__\ \_____/ .io

  execution: local
     script: timeout-incident.js
     output: -

  scenarios: (100.00%) 2 scenarios, 6 max VUs, 10m30s max duration (incl. graceful stop):
           * disrupt: 1 iterations shared among 1 VUs (maxDuration: 10m0s, exec: disrupt, gracefulStop: 30s)
           * load: 5 looping VUs for 30s (startTime: 5s, gracefulStop: 30s)

   ✓ http_req_failed................: 0.00%  ✓ 0        ✗ 19
   [... Part of the output has been elided for readability]

running (00m40.7s), 0/6 VUs, 20 complete and 0 interrupted iterations
disrupt ✓ [======================================] 1 VUs  00m40.7s/10m0s  1/1 shared iters
load    ✓ [======================================] 5 VUs  30s
```

Recommendations 团队很高兴看到：尽管发往 Catalog 服务的部分请求被延迟到超过超时阈值，Recommendations 服务按预期处理了这一失败并重试。

再次借助 trace，团队得以检查服务在故障下的行为。下面的 Trace 视图显示了发往 `/api/ingredients/topping` 的请求如何连续超时两次，以及服务如何重试到第三次。在时间轴视图中，团队还看到请求与第一次重试之间间隔一秒，第一次与第二次重试之间间隔两秒，说明退避机制按预期工作。

%3Aquality(90)%2F&w=3840&q=75)

下图示意故障注入与重试生效的时序：

```
   时间轴 →

   xk6-disruptor               Catalog 服务          Recommendations
        │                          │                       │
        │  injectHTTPFaults        │                       │
        │  900ms ±150ms / 40s      │                       │
        │─────────────────────────▶│                       │
        │                          │◀── 请求 #1 ───────────│
        │                          │    延迟 >1000ms       │
        │                          │──── 超时 ────────────▶│ ① 失败
        │                          │                       │   （无重试时直接 500）
        │                          │◀── 重试 #1（等待 1s）─│
        │                          │    延迟仍偏高          │
        │                          │──── 超时 ────────────▶│ ② 失败
        │                          │◀── 重试 #2（等待 2s）─│
        │                          │──── 成功 ────────────▶│ ③ 返回 200
        │                          │                       │
```

关键点：注入的是**延迟**而非错误，所以只要重试次数和退避窗口足够跨过扰动区间，请求就能自愈。

> 💡 **译注**：`http_req_failed` 是 k6 内置指标，表示失败请求的比例；`thresholds` 里的 `rate<0.01` 就是断言「失败率低于 1%」，一旦越界 k6 会以非零退出码结束并打印 `thresholds on metrics ... have been crossed`。这也正是把这类测试放进 CI 做回归的方式。

## 结语与后续

正如上面 🍕 QuickPizza 示例所示，我们认为 xk6-disruptor 是软件与平台工程师通过测试提升应用可靠性的有用工具。

你可以通过我们的[项目页](https://k6.io/fault-injection-testing/)、[GitHub 仓库](https://github.com/grafana/xk6-disruptor)与[技术文档](https://k6.io/docs/javascript-api/xk6-disruptor/)进一步了解 xk6-disruptor，也可以看 YouTube 上的 k6 Office Hours [#74](https://www.youtube.com/watch?v=rZUHOxFCZv4) 与 [#92](https://www.youtube.com/watch?v=N2x94S_3mNE)。你还可以在 [Grafana 社区论坛](https://community.grafana.com/c/grafana-k6/70?pg=reproducing-and-testing-distributed-system-failures-with-xk6-disruptor&plcmt=in-text)联系我们，获取更多信息与指导。测试愉快！

---

## 总结

**关键结论**

- 有件事引起 Recommendations 团队注意：超过 50% 的请求失败了
- 考虑到他们指定的延迟是 900ms ±150ms，而服务超时是 1000ms，这很令人意外
- 应该只有少数请求（约 16%）会超过 1000ms

**行文脉络**

- 应用
- 故障
- 后续 —— 以及 xk6-disruptor 的价值
- 复现该故障
- 修复问题
- 结语与后续

*（本段由正文结构与核心要点自动整理。）*
