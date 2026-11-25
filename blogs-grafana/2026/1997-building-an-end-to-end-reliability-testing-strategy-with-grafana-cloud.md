# 用 Grafana Cloud 构建端到端可靠性测试策略

> 原文标题：Building an end-to-end reliability testing strategy with Grafana Cloud
> 原文链接：https://grafana.com/blog/building-an-end-to-end-reliability-testing-strategy-with-grafana-cloud/
> 发布日期：2026-07-13

---


## 核心要点

- 第一，First Contentful Paint（FCP）停在 3.58 秒，很差
- 3.58 秒意味着用户盯着空白屏幕的时间比应该的长了
- Grafana Cloud k6：文档
- k6 是一个开发者优先的性能测试工具，让你用 JavaScript 写负载测试
- 用 k6 你可以跑各种各样的测试，包括 smoke、stress 与 spike 测试，以理解你的系统在不同条件下的行为

## 导读

为了看这在实践中是什么样，我们来看 QuickPizza 的 Frontend Observability dashboard。有两件事立刻跳出来。第一，First Contentful Paint（[FCP](https://web.dev/articles/fcp)）停在 3.58 秒，很差。FCP 衡量浏览器从 DOM 中渲染出第一块内容（无论是文本、图片还是 SVG 元素）要多久。它是最能体现"用户导航到页面后响应有多快"的信号之一。3.58 秒意味着用户盯着空白屏幕的时间比应该的长了。（全文分 1 个小节展开。）

---

第二，有[六个 JavaScript 错误](https://play.grafana.org/a/grafana-kowalski-app/apps/2410/errors?var-Filters=&frameIndex=0&var-show_errors_drawer=0&var-error_session_id=reKzTJR0mV)抛出这样一条消息：["Pizza Error: Pineapple detected! This is a violation of ancient pizza law. Proceed at your own risk!"](https://play.grafana.org/a/grafana-kowalski-app/apps/2410/errors?var-Filters=&frameIndex=0&var-show_errors_drawer=1&var-error_session_id=reKzTJR0mV)（披萨错误：检测到菠萝！这违反了古老的披萨法。风险自负！）这些错误没有被我们的合成检查捕获，因为合成检查只验证你脚本里写了的东西。真实用户数据才能暴露出意料之外的问题，以及真实会话、真实条件下发生的错误。这正是 Frontend Observability 被设计来捕获的。

## 第 3 层：用 Grafana Cloud k6 验证负载下的性能

我们来到最后一层，[Grafana Cloud k6](https://grafana.com/products/cloud/performance-load-testing-k6/?src=ggl-s&mdm=cpc&camp=b-k6&cnt=141840955170&trm=k6&device=c&gad_source=1&gad_campaignid=19759846514&gbraid=0AAAAADkOfquMqTbNVYUaBtBRBpaAvRbH3&gclid=Cj0KCQjw_b_QBhCSARIsAP6hR4dMyvYErNVMS7bW1sD6rZmG-KuEIFbthweOjkjkgV0sFS49LUUy7QMaAr3HEALw_wcB&pg=building-an-end-to-end-reliability-testing-strategy-with-grafana-cloud&plcmt=in-text)。Synthetic Monitoring 验证关键工作流在全球各地环境中是否按预期运行，Frontend Observability 让你看到真实用户在生产中如何使用你的应用。Grafana Cloud k6 是让你在发布前就领先于问题、验证性能的那一层，在高流量事件打到生产之前给你信心。

k6 是一个开发者优先的性能测试工具，让你用 JavaScript 写负载测试。你可以建模真实流量模式、模拟成百上千并发用户、对性能阈值做断言，全都写在一个脚本里——它能提交进你的仓库并在 CI 里运行。用 k6 你可以跑各种各样的测试，包括 smoke、stress 与 spike 测试，以理解你的系统在不同条件下的行为。

k6 也在事故前后扮演关键角色。一旦你用 Synthetic Monitoring 与 Frontend Observability 的信号定位并修好了一个性能问题，k6 就是用来验证这个修复在负载下——而不只是在正常条件下——真的站得住的手段。它闭合了回路，防止回归被发布出去。

为看实践，[QuickPizza 仓库](https://github.com/grafana/quickpizza/tree/main/k6)里包含多种 k6 测试。看[浏览器测试](https://github.com/grafana/quickpizza/blob/main/k6/browser/01.basic.js)：它模拟真实用户访问应用，确认页面加载，点击主按钮，并验证返回了推荐结果。两个 check 调用就是通过/失败的断言：加载的是正确的页面吗？功能生效了吗？这与 Synthetic Monitoring 验证的是同一条流程，但现在是在高负载下测试，看当用户同时走这条流程时它表现如何。发布前跑它能让你确信功能在高负载情况下站得住；修好之后跑它能确认回归已经解决。

## 总结

没有单一工具能讲完整故事，但把这三层方法叠在一起，你就能捕获各种不同的问题、验证它们真实世界的影响，并确认你的修复真的站得住。在我们的 QuickPizza 例子里，我们看到了每一层如何填上关键缺口：[Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt) 主动标出了 *get pizza* 流程中的延迟回归，[Frontend Observability](https://grafana.com/products/cloud/frontend-observability/?pg=building-an-end-to-end-reliability-testing-strategy-with-grafana-cloud&plcmt=in-text) 揭示了这对用户的真实影响范围，而 [k6](https://grafana.com/products/cloud/performance-load-testing-k6/?src=ggl-s&mdm=cpc&camp=b-k6&cnt=141840955170&trm=k6%20cloud&device=c&gad_source=1&gad_campaignid=19759846514&gbraid=0AAAAADkOfquMqTbNVYUaBtBRBpaAvRbH3&gclid=Cj0KCQjw_b_QBhCSARIsAP6hR4ceCdhzzRC2OgTewIlKw8CyTn3Yt80b6F9gtc7NZrYDAK6UMiGaw_oaAsbOEALw_wcB&pg=building-an-end-to-end-reliability-testing-strategy-with-grafana-cloud&plcmt=in-text) 确认了系统在高流量条件下保持稳定。

把 [Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt)、[Frontend Observability](https://grafana.com/products/cloud/frontend-observability/?pg=building-an-end-to-end-reliability-testing-strategy-with-grafana-cloud&plcmt=in-text) 与 [k6](https://grafana.com/products/cloud/performance-load-testing-k6/?src=ggl-s&mdm=cpc&camp=b-k6&cnt=141840955170&trm=k6%20cloud&device=c&gad_source=1&gad_campaignid=19759846514&gbraid=0AAAAADkOfquMqTbNVYUaBtBRBpaAvRbH3&gclid=Cj0KCQjw_b_QBhCSARIsAP6hR4ceCdhzzRC2OgTewIlKw8CyTn3Yt80b6F9gtc7NZrYDAK6UMiGaw_oaAsbOEALw_wcB&pg=building-an-end-to-end-reliability-testing-strategy-with-grafana-cloud&plcmt=in-text) 叠起来，你就在构建一套全面的测试策略：故障必须绕过多个相互独立的层，才能到达你的用户。这就是[瑞士奶酪模型（Swiss Cheese Model）](https://en.wikipedia.org/wiki/Swiss_cheese_model)直接应用在软件可靠性上，也是现代工程团队带着信心发布的方式。

准备好开始了吗？Grafana Cloud 有慷慨的免费额度，包含全部三个工具：

- **Synthetic Monitoring**：[文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=building-an-end-to-end-reliability-testing-strategy-with-grafana-cloud&plcmt=in-text) | [视频系列](https://www.youtube.com/playlist?list=PLDGkOdUX1Ujpx1-Y8O830jtqg0mKoIWZ5) | [在线 dashboard](https://play.grafana.org/a/grafana-synthetic-monitoring-app/home)
- **Frontend Observability**：[文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=building-an-end-to-end-reliability-testing-strategy-with-grafana-cloud&plcmt=in-text) | [视频系列](https://www.youtube.com/playlist?list=PLDGkOdUX1UjrnQdz3HmDzyv08GKg6w43Z) | [在线 dashboard](https://play.grafana.org/a/grafana-kowalski-app/apps/2410?var-Filters=)
- **Grafana Cloud k6**：[文档](https://grafana.com/docs/k6/latest/?pg=building-an-end-to-end-reliability-testing-strategy-with-grafana-cloud&plcmt=in-text)

下图示意这三层如何构成"瑞士奶酪"：

```
   故障源                                用户
     │                                    ▲
     ▼                                    │
 ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
 │ ① Synthetic  │  │ ② Frontend   │  │ ③ k6         │
 │ Monitoring   │  │ Observability│  │              │
 │              │  │              │  │              │
 │ 脚本化的关键 │  │ 真实用户的   │  │ 负载下的性能 │
 │ 流程，全球探针│ │ 真实会话数据 │  │ 与回归验证   │
 │  ────────    │  │  ────────    │  │  ────────    │
 │  抓：延迟回归│  │ 抓：合成脚本 │  │ 抓：只在高压 │
 │  （按剧本）  │  │  覆盖不到的  │  │  下才暴露的  │
 │              │  │  错误/影响面 │  │  崩溃与回归  │
 └──────────────┘  └──────────────┘  └──────────────┘
   每层的"洞"位置不同 → 必须连穿三层才能伤到用户

   QuickPizza 实例：
   ① 标出 get pizza 流程延迟回归
   ② 揭示 FCP 3.58s + 6 个 JS 错误（合成检查捕获不到）
   ③ 高流量下确认系统稳定 / 修复后确认回归已解决
```

> 💡 **译注**：这篇最能说明"为什么合成监控不能替代真实用户监控"的，就是那个 `Pineapple detected!` 的例子：合成检查只验证**你脚本里写了的东西**，所以它能稳定告诉你"主流程没坏"，却永远发现不了这六个 JS 错误——因为没人会在脚本里断言"披萨法是否被违反"。真实用户数据（RUM）的价值就在这个"意料之外"。反过来说，RUM 也不能替代合成监控：它是被动的，等真实用户撞上问题才知道，而且无法主动做地理分布探测。第三种是 k6 的独特定位——**它不是发现问题的，而是验证修复的**。文中那句 "it closes the loop" 是核心：前两层告诉你哪里坏了、影响多大，但没法回答"我改完之后扛得住高并发吗"，只有负载测试能回答。所以顺序是 发现（合成主动探 + RUM 被动收）→ 定位影响面 → 用 k6 验证修复，缺一环就变成"修好了但没验证"。最后注意"瑞士奶酪模型"这个比喻的准确用法：它的要点不是"多几层更安全"，而是**每层的漏洞位置不同**，所以同一类故障很难同时穿过所有层的同一个位置——如果三层都在测同一件事（比如都只测主流程能否响应），那它们其实是同一片奶酪，叠再多也没用。
