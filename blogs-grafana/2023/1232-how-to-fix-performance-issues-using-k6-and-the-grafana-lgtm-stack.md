# 如何用 k6 与 Grafana LGTM 栈修复性能问题

> 原文标题：How to fix performance issues using k6 and the Grafana LGTM Stack
> 原文链接：https://grafana.com/blog/how-to-fix-performance-issues-using-k6-and-the-grafana-lgtm-stack/
> 发布日期：2023-07-06

---


## 核心要点

- 因为我想拿代码去对标某些预期，先假定我的目标是支撑 80 个 VU，并把响应时间的 95 分位保持在 200ms 以下
- 我还希望错误率低于 1%
- 它在请求开始后 28.13ms 就成功发出了消息，但 currencyservice 直到惊人的 4.9s 之后才开始处理这个请求！
- xk6-disruptor，给你的测试引入一些混沌
- 为了轻松调度分布式负载测试，Grafana Cloud k6 提供了不同的负载区（load zone）

## 导读

Grafana Labs 的生态建立在一系列不同项目之上，它们把[日志](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)、[指标](https://grafana.com/products/cloud/metrics/?pg=blog&plcmt=body-txt)、[trace](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)贯穿到[负载测试](https://grafana.com/go/webinar/intro-to-load-testing-with-grafana-and-k6/?pg=blog&plcmt=body-txt)与 [Kubernetes](https://grafana.com/solutions/kubernetes/?pg=blog&plcmt=body-txt) 监控之中。我就假定你知道所有这些数据（以及更多）都能在 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 中可视化。不过，真正让我的可观测性梦想成真的，是这些系统能协同起来，帮你有效调试性能问题，并更有信心地运维你的系统。（全文分 5 个小节展开。）

---

这篇文章中，我会讲解如何把 Grafana LGTM 栈（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 负责日志、[Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 负责可视化、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 负责 trace、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt) 负责指标）与 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 结合起来，跑一次负载测试来帮你找到——并修掉——瓶颈。

（想更深入了解 LGTM 栈？[看看这场网络研讨会](https://grafana.com/go/webinar/getting-started-with-grafana-lgtm-stack/?pg=blog&plcmt=body-txt)。）

## 开始之前

*注：本文不会细讲任何配置项，如果你需要一个好的起点，请查看 [Grafana Cloud 快速开始指南](https://grafana.com/docs/grafana-cloud/quickstart/?pg=blog&plcmt=body-txt)。*

本文的演示用的是 [OpenTelemetry Demo Application](https://github.com/open-telemetry/opentelemetry-demo)。这个应用提供一个天文装备的网店，但在这里更重要的是：它的插桩非常完善，开箱即会输出结构化日志、有意义的指标与分布式 trace。

对 [Kubernetes 部署](https://opentelemetry.io/docs/demo/kubernetes-deployment/)稍作修改后，指标与 trace 就会被发到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 存储。如果你想跟着做，可以用我们关于 [OpenTelemetry Collector 的文档](https://grafana.com/docs/grafana-cloud/send-data/otlp/send-data-otlp/?pg=blog&plcmt=body-txt)把遥测数据发到 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。

## 编写负载测试

要弄清瓶颈在哪，我先得找到一种能复现它们的方法。通过编写一个描述典型用户流程的负载测试，我可以模拟大量虚拟用户（VU）同时访问站点。对我这个网店例子来说，典型用户流程大概是这样的：

- 打开落地页
- 查看一个商品
- 查看另一个商品
- 把商品加入购物车
- 查看购物车
- 提交订单

把这个流程写成 k6 脚本，结果如下：

```javascript
import http from "k6/http";
import { sleep, check } from "k6";
import { uuidv4 } from "https://jslib.k6.io/k6-utils/1.4.0/index.js";

export default function () {
        const userId = uuidv4();
        const url = "http://webshop.example";
        http.get(url);
        sleep(1);
        http.get(`${url}/product/OLJCESPC7Z`);
        sleep(1);
        http.get(`${url}/product/2ZYFJ3GM2N`);
        sleep(1);
        http.post(
                `${url}/api/cart?currencyCode=USD`,
                JSON.stringify({
                        item: {
                                productId: "2ZYFJ3GM2N",
                                quantity: Math.floor(Math.random() * 10),
                        },
                        userId: userId,
                }),
                { headers: { "Content-Type": "application/json" } }
        );
        sleep(1);
        http.get(`${url}/api/cart?sessionId=${userId}&currencyCode=USD`, {
                tags: { name: `${url}/api/cart` },
        });
        sleep(1);
        http.post(
                `${url}/api/checkout?currencyCode=USD`,
                JSON.stringify({
                        userId: userId,
                        email: "someone@example.com",
                        address: {
                                streetAddress: "1600 Amphitheatre Parkway",
                                state: "CA",
                                country: "United States",
                                city: "Mountain View",
                                zipCode: "94043",
                        },
                        userCurrency: "USD",
                        creditCard: {
                                creditCardCvv: 672,
                                creditCardExpirationMonth: 1,
                                creditCardExpirationYear: 2030,
                                creditCardNumber: "4432-8015-6152-0454",
                        },
                }),
                { headers: { "Content-Type": "application/json" } }
        );
}
```

因为我想拿代码去对标某些预期，先假定我的目标是支撑 80 个 VU，并把响应时间的 95 分位保持在 200ms 以下。我还希望错误率低于 1%。在 k6 脚本里，这些在 `options` 变量中指定。这里也是我定义虚拟用户数量与行为的地方。

```javascript
export const options = {
        stages: [
                { duration: "5m", target: 80 },
                { duration: "20m", target: 80 },
                { duration: "5m", target: 20 },
        ],
        thresholds: {
                http_req_failed: ["rate<0.01"], // http errors should be less than 1%
                http_req_duration: ["p(95)<200"], // 95% of requests should be below 200ms
        },
        ext: {
                loadimpact: {
                        projectID: 3642186,
                        name: "Basic user flow",
                        distribution: {
                                "amazon:de:frankfurt": {
                                        loadZone: "amazon:de:frankfurt",
                                        percent: 100,
                                },
                        },
                },
        },
};
```

虽然也可以从我本机跑这个测试，但工作站的当前负载与相应的网络连接可能会让结果产生偏差。

为了轻松调度分布式负载测试，[Grafana Cloud k6](https://grafana.com/docs/grafana-cloud/k6/?pg=blog&plcmt=body-txt) 提供了不同的[负载区（load zone）](https://grafana.com/docs/grafana-cloud/k6/author-run/cloud-scripting-extras/load-zones/https://grafana.com/docs/grafana-cloud/k6/author-run/cloud-scripting-extras/load-zones/?pg=blog&plcmt=body-txt)。选择与真实用户地理位置匹配的负载区是个好主意，这样才能准确反映终端用户实际感受到的延迟。

然后我可以用脚本编辑器把这个脚本上传到 Grafana Cloud k6，也可以用 k6 CLI 上传并运行测试。

```bash
k6 cloud loadtest.js
```

这是我在 Grafana k6 Cloud 中看到的测试运行结果：

按我的 k6 脚本定义，测试运行会在前五分钟内线性增加用户数。

当负载爬升到 80 VU 的过程中，我观察到请求速率（黄色）与失败率（红色）突然下跌，同时响应时间（蓝色）也不稳定。

让我们更仔细看看可能发生了什么……

> 💡 **译注**：这里的 `thresholds` 是 k6 最核心的机制之一，值得说清它和「告警」的区别：
>
> - **thresholds 是测试的「通过/失败」判据**，不是监控告警。`p(95)<200` 意味着「95% 的请求耗时低于 200ms」，若最终统计不满足，k6 会以**非零退出码**结束，从而在 CI 中自动让流水线失败。这就是「性能回归门禁」的实现方式。
> - 注意 `http_req_failed: ["rate<0.01"]` 用的是 `rate` 而不是 `rate()`——在 k6 的阈值表达式里，内置指标本身即已聚合，不需要 PromQL 的 `rate()` 函数，这是从 PromQL 迁移过来的人最常踩的语法坑。
> - `stages` 描述的是 VU 数量的**时间曲线**：5 分钟线性升到 80、维持 20 分钟、再 5 分钟降到 20。中间那段长平台期很关键——只有在稳定负载下，延迟指标才有可比性；爬坡阶段的数据混了「还在扩容」的噪声。
> - `ext.loadimpact.distribution` 指定从法兰克福的负载区发起。若被测服务在美西，你测到的 p95 里就**混进了跨大西洋的 RTT**，于是「服务变慢了」可能只是「测试点放错了」。

## 寻找线索

这个示例应用插桩完整，但要记住查询语句还是相当费劲。做一个 Grafana 仪表盘的好处就在于，你可以把所有来源的数据拉到一处。结果就是这样一张漂亮的、覆盖全部遥测数据的总览：

仔细看这张仪表盘，我能看出两个问题：

- 发往 ***checkoutservice*** 的 **Place Order RPC** 调用错误率很高
- 与错误率和延迟的上升相关联，Kubernetes 发出了容器重启事件

进一步细看 Kubernetes 中的 ***checkoutservice*** pod，就揭示了问题原因：这个 pod 内存耗尽了！要解决它，我可以提高内存上限、给服务扩容，或两者都做。

让我们再跑一次测试，看看这些改动有没有达到预期效果。

上图中可见的头两次服务中断（蓝线与黄线）是因为 product catalog service 与 email service 重启。要解决它们，我可以套用同样的修法：提高上限并扩容。

遗憾的是，即使做了这些改进，我的 P95 响应时间还是太慢——1.019s。要弄清请求的哪一部分耗时这么久，我需要再挖深一点。

## 放大并增强

把测试运行的上升与我仪表盘上的变化关联起来，我能看出变慢源自 ***checkoutservice***。不过这一次服务没崩——只是响应慢。要看它到底在等什么，我可以用 trace。

仪表盘右侧的 trace 面板筛出了一些近期最慢的请求。我可以随便挑一条细看。

点击一条 trace 的 TraceID，我会被带到 trace 视图，它给出整个请求生命周期的详细时间线。一条 trace 由多个 span 组成，每个 span 都有相对 trace context 起点的明确开始与结束时间。

因为我关心的是这个请求为什么这么久，我得找出异常长的 span。

trace 可视化显示 ***checkoutservice*** 调用了 ***currencyservice*** 的 convert 端点。它在请求开始后 28.13ms 就成功发出了消息，但 ***currencyservice*** 直到惊人的 4.9s 之后才开始处理这个请求！

这种失败模式最常见的原因是数据包积压。如果当前正在处理的请求量太大，新请求就会等待资源重新可用。

要快速解决这个问题，我会给服务扩容，把请求分散到更多实例上。（其他更可持续的修法包括改进应用处理并发请求的方式，或引入缓存。）

同样的模式也出现在 shipping、payment 与 frontend 服务上，所以我也给它们扩容。

现在重新跑测试，一切看起来都很好！

如你所见，负载曲线对延迟没有明显影响，我们定义的所有阈值都成立。为避免再次撞上同样的问题，把[这个测试按计划运行](https://grafana.com/docs/grafana-cloud/k6/author-run/schedule-a-test/?pg=blog&plcmt=body-txt)，或[把自动化负载测试集成进 CI/CD 流水线](https://k6.io/blog/load-testing-using-github-actions/)，都是好主意。

> 💡 **译注**：上面那次「发出消息 28.13ms，对端 4.9s 后才开始处理」的 gap，是 trace 才能暴露的典型「**等待型延迟**」，值得记住它的诊断含义：
>
> | 表现 | 含义 | 常见原因 |
> |------|------|---------|
> | 客户端 span 很长，子 span 也长 | 对端**处理慢** | 慢查询、缺索引、GC |
> | 客户端 span 很长，子 span 很短但开始得很晚 | 请求**排队**了 | 对端并发打满、线程/连接池耗尽 |
> | 客户端 span 很长，但**没有**子 span | 连不上对端 | DNS、TCP 握手、网络丢包 |
>
> 本文属于第二类。注意作者用了 `sleep(1)` 在各步骤之间——这既是模拟真实用户思考时间，也避免了「步骤之间互相挤压」；如果没有这些 sleep，测出来的延迟会严重偏高。
>
> 还要注意作者对「扩副本」这个修法的措辞：它「快」，但**不是根本解**。扩副本本质是把排队摊薄到更多实例上，只要单请求的处理能力不变、且流量继续增长，同样的排队还会回来。真正的解法是提升单实例并发处理效率（异步 I/O、连接池调优）或加缓存降低后端压力——这正是作者在括号里补的那句。

## 下一步

希望你能体会到 k6 加上 LGTM 栈的组合有多容易发现问题并修正它——不过本文所做的测试与诊断只是可能性的起点。

既然你已经知道如何跑一次负载测试来度量平均负载，负载测试之旅的下一步可以是探索[不同类型的负载测试](https://k6.io/docs/test-types/load-test-types/)。或者，如果你想改进自己的可观测性系统，一定看看这些：

- [Exemplars](https://grafana.com/docs/grafana/latest/fundamentals/exemplars/?pg=blog&plcmt=body-txt)，加快指标与 trace 的关联
- [xk6-disruptor](https://k6.io/docs/javascript-api/xk6-disruptor/)，给你的测试引入一些混沌
- [Pyroscope](https://github.com/grafana/pyroscope)，弄清 CPU/内存花在了哪里

---

## 总结

**关键结论**

- 因为我想拿代码去对标某些预期，先假定我的目标是支撑 80 个 VU，并把响应时间的 95 分位保持在 200ms 以下
- 我还希望错误率低于 1%
- 它在请求开始后 28.13ms 就成功发出了消息，但 currencyservice 直到惊人的 4.9s 之后才开始处理这个请求！

**行文脉络**

- 开始之前
- 编写负载测试
- 寻找线索
- 放大并增强
- 下一步

*（本段由正文结构与核心要点自动整理。）*
