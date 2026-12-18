# 如何用 Grafana 执行多步 API 调用

> 原文标题：How to perform multi-step API calls with Grafana
> 原文链接：https://grafana.com/blog/how-to-perform-multi-step-api-calls-with-grafana/
> 发布日期：2024-03-05

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 虽然 Grafana 目前原生并不支持创建一串彼此传递数据的请求，但你可以用仪表盘变量来模拟这一能力
- 具体做法是：创建一个变量，用首个请求解析后的响应作为它的值 —— 在我们的例子里，就是随机得到一个猫品种
- 用这个变量发起另一个请求 —— 在我们的例子里，就是获取首个请求所得到猫品种的图片
- 下图对比这两条实现多步调用的路径

## 导读

凭借丰富的[插件](https://grafana.com/grafana/plugins/data-source-plugins/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text)与[内置集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text)，无论数据存放在哪里，Grafana 都能让你把它可视化。即使你需要直接请求某个自定义 API，也可以用 [Infinity 数据源插件](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text)做到 —— 它现在由 Grafana Labs [正式维护与管理](https://grafana.com/blog/2024/02/05/infinity-plugin-for-grafana-grafana-labs-will-now-maintain-the-versatile-data-source-plugin/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text)。（全文分 4 个小节展开。）

---

不过，有一个非常具体的用例经常在社区里引发提问：多步 API 调用。

本文中，我将演示如何用 Infinity 数据源插件执行多步 API 调用。我会使用 [The Cat API](https://thecatapi.com/) —— 一个完全受保护、需要认证的 API，能为你的网站或应用瞬间填满……猫。毕竟每天都是 Caturday，对吧？

多步 API 请求最常见的用例是：先从 API 取一个认证 token，然后用这个新拿到的 token 向同一个 API 发请求。我会模仿这个场景 —— 先向 API 请求一个随机猫品种，然后再发一个请求去拿该品种的图片。

我还会简要介绍如何在 [Grafana Synthetic Monitoring](https://grafana.com/grafana/plugins/grafana-synthetic-monitoring-app/?pg=blog&plcmt=body-txt) 中执行多步数据请求。

## 开始：安装 Infinity 插件

登录你的 [Grafana Cloud](https://grafana.com/docs/grafana-cloud/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text) 账号，导航到 Connections 面板。搜索 Infinity 插件并点击对应的卡片。

%3Aquality(90)%2F&w=3840&q=75)

*提示：没有 Grafana Cloud 账号？今天就注册一个[永久免费](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)账号！*

安装完成后，创建一个数据源。与许多其他 Grafana 插件不同，Infinity 数据源插件在这一步不需要任何配置。你可以在之后开始使用数据源时（在 Explore 模式或编辑仪表盘时）轻松完成这些配置。

## 在请求之间传递数据

虽然 Grafana 目前原生并不支持创建一串彼此传递数据的请求，但你可以用[仪表盘变量](https://grafana.com/docs/grafana/latest/dashboards/variables/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text)来模拟这一能力。具体做法是：创建一个变量，用首个请求解析后的响应作为它的值 —— 在我们的例子里，就是随机得到一个猫品种。

> *注意 1：在 Explore 或仪表盘中编写请求时可用的所有 Infinity 插件特性，在创建变量时同样可用。*
>
> *注意 2：在下面的示例中，API key 以纯文本请求头的方式传递。对我们这个使用公开数据集的示例来说，这种方式是可以接受的。但对于真实世界的应用，出于安全考虑我们不推荐这种做法。请参考 Infinity 插件的[认证章节](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/setup/authentication/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text)了解安全的认证实践。*

%3Aquality(90)%2F&w=3840&q=75)

接下来，用这个变量发起另一个请求 —— 在我们的例子里，就是获取首个请求所得到猫品种的图片。这一步你可以在同一个仪表盘上创建一个 panel。

%3Aquality(90)%2F&w=3840&q=75)

上面这个办法很通用，可用于任何多步数据请求，而不只是 API 调用。

## 用 Grafana Synthetic Monitoring 做多步请求

在 Grafana 中执行多步 API 调用或数据请求的另一种方式，是 [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/monitor-public-endpoints/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text) 里的 [MultiHTTP 检查](https://grafana.com/docs/grafana-cloud/monitor-public-endpoints/checks/multihttp/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text)。MultiHTTP 检查让你在单次检查中向不同 URL 发送多个 HTTP 请求。你还可以在后续请求中使用某个请求的结果，并为每个请求做多项断言。在 Synthetic Monitoring 中，你可以在一个界面里无缝完成我们在前面几节所做的同样操作。

首先，配置查询参数以便使用 [The Cat API](https://thecatapi.com/)。

%3Aquality(90)%2F&w=3840&q=75)

然后，像我们之前那样，用正则表达式从响应中提取所需信息（品种）并保存为变量。

%3Aquality(90)%2F&w=3840&q=75)

现在，我们可以用第一个请求的变量执行第二个请求了。

%3Aquality(90)%2F&w=3840&q=75)

搞定！

## 下一步

如前所述，Grafana Labs 现在正式维护 [Infinity 数据源插件](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text)，这意味着令人期待的新进展正在路上。敬请关注！

下图对比这两条实现多步调用的路径：

```
 目标：第一步拿到 token/品种，第二步用它去请求

 路径 A：仪表盘变量（Infinity 插件）
 ┌─────────────────────────────┐
 │ 变量 breed = query        │   ① 请求 The Cat API
 │  （Infinity，解析响应取字段）│      解析 JSON，取值
 └──────────────┬──────────────┘
                │ 变量值
                ▼
 ┌─────────────────────────────┐
 │ panel 查询引用 $breed      │   ② 用它拼第二个请求
 │  （Infinity，同一仪表盘）   │
 └─────────────────────────────┘
 特点：查询是「懒」的，靠变量依赖串起来；
       刷新面板会重跑，不做长期存储。

 路径 B：Synthetic Monitoring 的 MultiHTTP 检查
 ┌─────────────────────────────┐
 │ 单个 check 内                 │
 │  request 1 → 提取变量（regex）│
 │      │                       │
 │      ▼                       │
 │  request 2（用 req1 的变量）  │
 │      │                       │
 │      ▼                       │
 │  断言（每步都可断言）          │
 └─────────────────────────────┘
 特点：在一个界面里定义完整事务；
       按计划周期性执行，结果入时序库可告警。
```

两者功能上有重叠，但定位不同：前者是「做给仪表盘看」，后者是「长期探测某个业务事务是否可用」。

> 💡 **译注**：Grafana 里「多步调用」本质上都是**用变量把两次独立查询串起来**，而不是真的有一个能保存中间状态的编排引擎 —— 这也是文中说「Grafana 目前原生并不支持」的原因。仪表盘变量的刷新顺序由依赖关系决定，所以变量里写的查询必须先完成，引用它的 panel 才会执行。另外文中的 API key 提示值得重视：把密钥写在数据源的 header 里，意味着任何能查看数据源配置的人都能读到它，生产环境应改用 Grafana 的 secure JSON data 或代理方式。

*想更多了解 Infinity 数据源插件，可以看插件的[文档](https://grafana.com/docs/plugins/yesoreyeram-infinity-datasource/latest/?pg=blog&plcmt=body-txt)与 [GitHub 仓库](https://github.com/grafana/grafana-infinity-datasource)。此外，这些[技术文档](https://grafana.com/docs/grafana-cloud/monitor-public-endpoints/?pg=how-to-perform-multi-step-api-calls-with-grafana&plcmt=in-text)有助于进一步了解 Synthetic Monitoring。*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 虽然 Grafana 目前原生并不支持创建一串彼此传递数据的请求，但你可以用仪表盘变量来模拟这一能力
- 具体做法是：创建一个变量，用首个请求解析后的响应作为它的值 —— 在我们的例子里，就是随机得到一个猫品种

**行文脉络**

- 开始：安装 Infinity 插件
- 在请求之间传递数据
- 用 Grafana Synthetic Monitoring 做多步请求
- 下一步

*（本段由正文结构与核心要点自动整理。）*
