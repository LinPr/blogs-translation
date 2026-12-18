# 用 Grafana k6 browser 与 Grafana Faro 做 Web 性能测试的好处

> 原文标题：The benefits of web performance testing with Grafana k6 browser and Grafana Faro
> 原文链接：https://grafana.com/blog/the-benefits-of-web-performance-testing-with-grafana-k6-browser-and-grafana-faro/
> 发布日期：2023-10-26

---


## 核心要点

- 探讨把 Grafana Faro 与 Grafana k6 browser 模块结合，如何带来更完整的 Web 性能测试
- 用 Grafana k6 browser 模块创建的性能测试，使用的是在预定义环境、设备与网络设置下采集的实验室数据（lab data）
- 其中一种做法，就是把 Grafana k6 browser 与 Grafana Faro 搭配使用
- 这类数据在受控环境中采集，往往借助专门的脚本或工具（比如 Grafana k6 browser）来模拟用户在网站上的交互
- k6 browser —— 以及整个 Grafana k6 可靠性测试工具 —— 支持主动式（proactive）监控，因为它能防止性能问题溜进生产环境

## 导读

用 Grafana k6 browser 模块创建的性能测试，使用的是在预定义环境、设备与网络设置下采集的实验室数据（lab data）。实验室数据让你可以重复复现性能结果，因此适合在早期发现并修复性能问题。（全文分 4 个小节展开。）

---

然而实验室数据并未涵盖一个非常重要的测试要素：真实用户体验。现场数据（field data）采集自各种条件下的真实用户，反映你的应用在真实世界中的使用情况。

正因如此，要获得 Web 性能测试的整体性方法，最好的做法是用真实用户监控（RUM）方案采集的现场数据来补充实验室数据。其中一种做法，就是把 [Grafana k6 browser](https://github.com/grafana/xk6-browser) 与 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt) 搭配使用。

本文中我们将：

- 区分实验室数据与现场数据
- 说明何时该用实验室数据、何时该用现场数据
- 探讨把 Grafana Faro 与 Grafana k6 browser 模块结合，如何带来更完整的 Web 性能测试

## 实验室数据与现场数据的区别

理解实验室数据与现场数据的区别很重要，这能帮你明白为什么两者对 Web 性能测试都不可或缺。我们用一个类比来说明这种差别。

想象你在一个受控环境里测试一辆新车的速度。你有一块秒表，测量车子加速、刹车与过弯有多快。你在没有车流、完美路况、驾驶座上是一位熟练驾驶员的条件下，一致地记录这些测量值。

用实验室数据做性能测试也是类似的 —— 实验室数据也叫合成数据（synthetic data）。这类数据在受控环境中采集，往往借助专门的脚本或工具（比如 [Grafana k6 browser](https://k6.io/docs/using-k6-browser/overview/)）来模拟用户在网站上的交互。你在理想化条件下测量诸如[最大内容绘制（LCP）](https://web.dev/lcp/)或[累积布局偏移（CLS）](https://web.dev/cls/)这样的 Web 性能指标。

现场数据与 RUM 相关，采集自各种真实世界条件下的真实用户。回到我们的类比，现场数据就像在真实道路上测试车辆性能，比如繁忙的城市街道或高速公路。路况与车流模式必然各不相同，不同的驾驶员处理车辆的方式也不同。

现场数据反映用户如何从不同设备与位置、在不同网络条件下访问站点。这些用户可能使用各种浏览器与连接速度，正如真实道路上的真实驾驶员技能与行为各不相同。现场数据通过在应用中注入一段脚本或一个库来采集。[Grafana Faro](https://grafana.com/oss/faro/?pg=the-benefits-of-web-performance-testing-with-grafana-k6-browser-and-grafana-faro&plcmt=in-text) 是一个 Web SDK，你可以配置它自动采集应用所有相关的日志、错误与性能指标。

当你使用基于实验室数据的工具时，Web 性能指标可能与基于现场数据或 RUM 的工具生成的结果不同。用实验室数据你的 Web 性能分数可能很棒，但换成现场数据就不一定 —— 反之亦然。这是因为测试环境与用户行为存在差异，而且如果你完全依赖实验室数据，就没有考虑真实世界条件。

例如，在实验室环境跑 Web 性能测试时，你通常只包含被测 Web 应用的 base URL。但不同用户访问网站时会带上不同的查询参数或文本片段，这会影响性能指标。

%3Aquality(90)%2F&w=3840&q=75)

我们进一步看看 Web 性能测试中实验室数据与现场数据的差异。

### 用户行为

如前所述，真实用户与网站交互的方式多种多样。他们可能访问不同页面、使用不同特性、有独特的导航路径。这种用户行为的可变性会影响网站性能，因为某些操作或内容可能需要更长时间加载或渲染。

在实验室环境，例如脚本化或自动化测试中，测试按预定义指令与网站交互。

例如，下面这段代码片段用于 Grafana k6 browser，自动化完成一个简单的应用登录流程：


```
export default async function () {
	const page = browser.newPage();

	try {
		/// 1. Go to the application
		await page.goto("https://test.k6.io/my_messages.php");

		/// 2. Type login credentials and click the submit button
		page.locator('input[name="login"]').type("admin");
		page.locator('input[name="password"]').type("123");

		const submitButton = page.locator('input[type="submit"]');

		await Promise.all([page.waitForNavigation(), submitButton.click()]);

		/// 3. Verify that the login was successful
		check(page, {
			header: (p) => p.locator("h2").textContent() == "Welcome, admin!",
		});
	} finally {
		page.close();
	}
}
```

虽然这是一个有效场景，但在真实世界中用户可能走完全不同的流程，尤其是当他们忘记密码，或已有保存的会话时。真实用户还可能加载带缓存与不带缓存的资源。缓存资源会让回访用户加载更快。现场数据会考虑这些差异，而实验室数据默认使用不带缓存的资源。

### 网络条件与设备

在实验室环境，测试往往跑在标准化的硬件配置上，这可能无法代表真实用户设备光谱的全部。

例如，我们可以扩展上面的测试脚本，让它在特定设备 iPhone X 上运行：


```
export default async function () {
 /// 1. Setup device capabilities
 const iPhoneX = devices['iPhone X'];
 const context = browser.newContext(iPhoneX);
 const page = context.newPage();

 ...
}
```

然而，真实用户会用各种设备访问网站，从台式机到智能手机。网站性能会随设备的处理能力、内存与屏幕尺寸而变化。

此外，网络延迟与带宽的波动也会显著影响 Web 性能。而在实验室环境中，网络条件通常为一致性与速度做过优化。

## 何时用现场数据、何时用实验室数据

两类数据在不同目的下都有价值。实验室数据在开发与测试的早期阶段表现出色。因为环境受控，性能问题能被更早发现并修复。例如，假设你想了解在特定设置（比如某个特定屏幕尺寸）下的性能指标，那么你可以在受控方式下搭好这类环境，无需担心外部因素。

另一方面，现场数据提供了网站在真实世界中表现的全局图景。当你的网站对外公开后，你需要持续监控，才能在线上环境中发现性能问题。

## Grafana Faro 与 k6 browser 如何互补

k6 browser —— 以及整个 [Grafana k6 可靠性测试工具](https://k6.io/) —— 支持主动式（proactive）监控，因为它能防止性能问题溜进生产环境。这种做法也更具成本效益，因为缺陷被发现得越晚，修复成本呈指数级上升。

与此同时，Grafana Faro 通过采集用户侧的现场数据（包括与前端应用相关的错误与性能指标）补齐了整幅图景。这提供了用户体验的实时健康状态。

%3Aquality(90)%2F&w=3840&q=75)

出于这些理由，我们认为 Grafana Faro 与 k6 browser 是天作之合。

下图对比两条互补的数据通路：

```
  实验室数据（lab / synthetic）            现场数据（field / RUM）
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ 固定环境 · 固定设备 · 固定网络│        │ 真实设备 · 真实网络 · 真实用户 │
  │                              │        │                              │
  │  k6 脚本（browser 模块）      │        │  Grafana Faro Web SDK        │
  │   └─ 可重复、可回归           │        │   └─ 日志 / 错误 / Web 指标    │
  └──────────────┬───────────────┘        └──────────────┬───────────────┘
                 │                                       │
                 │  ① 上线前拦住问题                       │  ② 上线后发现真问题
                 ▼                                       ▼
        ┌───────────────────────────────────────────────────────┐
        │        Grafana Cloud（指标 / 日志 / trace / dashboard） │
        └───────────────────────────────────────────────────────┘
                 ▲                                       │
                 │        ③ 用现场数据反哺测试脚本          │
                 └───────────────────────────────────────┘
```

关键在于第 ③ 步：生产环境发现的真实错误和慢路径，应被写成 k6 browser 的回归用例，形成「现场发现 → 实验室固化」的闭环。

> 💡 **译注**：lab data 与 field data 的分野，对应业界常说的「合成监测（synthetic monitoring）」与「真实用户监测（RUM）」。前者可控、可重复、能卡在 CI 里，但会系统性漏掉长尾设备和真实流量形态；后者样本真实，却缺乏可重复性、也难在问题发生前拦截。两者不是替代关系，而是互为补充。

我们用一个例子来说明，用的是 [QuickPizza](https://github.com/grafana/quickpizza) —— 一个生成新奇披萨组合的演示 Web 应用。通过 Web SDK 集成 Grafana Faro 后，你注意到当生成披萨所需的某个输入不正确时会抛出 JavaScript 错误，如下图所示。然而前端应用并没有正确处理这个错误。

%3Aquality(90)%2F&w=3840&q=75)

由于这个错误发生在生产环境，你需要能够在预生产环境中一致地复现它，以验证修复有效，并防止问题再次发生。

借助[持续性能测试方法](https://dzone.com/articles/a-continuous-testing-approach-to-performance)，实验室测试可以通过吸收现场测试的反馈而持续改进。（*注意：下图基于软件测试工程师 Dan Ashby [创建的「DevOps 中的持续测试」图](https://danashby.co.uk/2016/10/19/continuous-testing-in-devops/)*）。

%3Aquality(90)%2F&w=3840&q=75)

理想情况下，前端应用必须在任何字段输入不正确时向用户抛出错误消息。使用 k6 browser，你可以模拟该场景下的浏览器操作，提供非法输入，并验证错误消息在页面上可见，示例代码片段如下：


```
const page = browser.newPage()
await page.goto('http://localhost:3333');

page.locator('.ml-3.text-xs').check() page.locator('(//*[@id="floating_filled"])[1]').type('-1234567890')

check(page, {
    "error element visible": page => page.isVisible('#errorBox') === true
})

page.close()
```

一旦修复生效，你就可以持续监控应用，看当用户向应用提供非法输入时 JavaScript 错误是否已经减少。

## 下一步

想进一步了解如何用实验室数据与现场数据度量应用的 Web 性能，请查看我们的 [Grafana k6 browser 模块文档](https://k6.io/docs/using-k6-browser/overview/)与 [Grafana Faro 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/faro-web-sdk/?pg=blog&plcmt=body-txt)。你也可以在 YouTube 上观看 [k6 Office Hours #75](https://www.youtube.com/watch?v=NDqmW9kmIy8&list=PLJdv3RhAQXNE1TFXn2pp9h_Ul1q_kJrEZ&index=26)，了解关于把 Faro 与 k6 browser 搭配使用的更多信息。

*上手 k6 最省事的方式是 Grafana Cloud k6。永久免费套餐包含每月 500 虚拟用户小时的 k6 测试等额度。你也可以用我们的免费套餐开始使用 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability-for-real-user-monitoring/?pg=blog&plcmt=body-txt) —— 这是我们由 Grafana Faro 驱动的托管式真实用户监控服务。[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- 探讨把 Grafana Faro 与 Grafana k6 browser 模块结合，如何带来更完整的 Web 性能测试
- 用 Grafana k6 browser 模块创建的性能测试，使用的是在预定义环境、设备与网络设置下采集的实验室数据（lab data）
- 其中一种做法，就是把 Grafana k6 browser 与 Grafana Faro 搭配使用

**行文脉络**

- 实验室数据与现场数据的区别
- 何时用现场数据、何时用实验室数据
- Grafana Faro 与 k6 browser 如何互补
- 下一步

*（本段由正文结构与核心要点自动整理。）*
