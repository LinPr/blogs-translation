# 如何用 Grafana Faro Web SDK 搭配 Grafana Cloud Frontend Observability 获得更多应用洞察

> 原文标题：How to use the Grafana Faro Web SDK with Grafana Cloud Frontend Observability to gain additional app insights
> 原文链接：https://grafana.com/blog/how-to-use-the-grafana-faro-web-sdk-with-grafana-cloud-frontend-observability-to-gain-additional-app-insights/
> 发布日期：2023-09-08

---


## 核心要点

- 测试应用默认运行在 localhost:3001，所以把它加为 Allowed Origin
- 仓库还提供了用 Docker 运行应用的选项，以及一个 k6 测试脚本，可在下一步选择使用
- Grafana k6（可选）
- %3Aquality(90)%2F&w=3840&q=75)
- 从 <https://github.com/mcove11/FaroCustomMetrics 克隆仓库

## 导读

前端可观测性（或者说真实用户监控，real user monitoring）是系统监控中至关重要却常被忽视的一环。网站与移动应用的前端，其复杂度并不亚于 —— 有时甚至超过 —— 可观测性团队通常优先关注的后端系统。前端也是用户与我们应用打的第一个照面，因此对这一体验有完整可见性非常重要。（全文分 6 个小节展开。）

---

此外，拥有这种可见性、能够把前端的页面耗时与错误关联起来，在排查后端问题时也能省下大量时间。不过，如果你部署的应用用的是托管服务，这种关联往往无从做起。

举例来说，假设你是一家线上零售商，店铺应用的前端用的是第三方电商平台，那你就无法访问后端基础设施与应用，也就抓不到指标。所幸，你可以安装开源前端 JavaScript agent [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt)，采集页面加载耗时、错误以及其他丰富的类型数据，确保站点性能处于最佳状态。

## 为什么要用 Grafana Faro 与 Grafana Cloud Frontend Observability 采集自定义指标？

使用 Faro 与我们的托管真实用户监控服务 [Grafana Cloud Frontend Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=blog&plcmt=body-txt) 最大的好处之一，不只是上手快，还在于采集自定义指标、事件与日志时的灵活性。借助 Faro 把[自定义事件](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/faro-web-sdk/custom-signals/send-custom-events/?pg=blog&plcmt=body-txt)与指标接入 Frontend Observability，你可以：

- 像对待其他任何指标一样，以任意方式查询这些数据
- 直接从「源头」采集业务数据，无需等 BI 工具跑批
- 在使用托管服务的前提下也能采集额外指标
- 把用户浏览器会话数据与业务指标关联起来

下面我们来看看这些能力如何应用到一个电商应用上，在 [Grafana Faro Web SDK](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/faro-web-sdk/?pg=blog&plcmt=body-txt) 自动采集的指标之外，获得更多关于用户活动的洞察。

在本教程中，你将：

- 部署一个基础 Web 应用
- 安装 Faro Web SDK
- 在 Grafana Cloud Frontend Observability 中观察自动采集的指标
- 用 Grafana Cloud Logs 查看自定义实现的会话数据与事件

本次练习需要一个 [Grafana Cloud 账号](https://grafana.com/docs/grafana-cloud/quickstart/?pg=how-to-use-the-grafana-faro-web-sdk-with-grafana-cloud-frontend-observability-to-gain-additional-app-insights&plcmt=in-text)。此外还要对以下内容有基本了解：

- Web 开发（特别是 HTML 与 JavaScript）
- Git
- Node 与[包管理器 NPM](https://www.npmjs.com/)
- Docker
- [Grafana k6](https://k6.io/)（可选）

*（注：想更深入了解 Grafana Cloud Frontend Observability，请[阅读这篇博客](https://grafana.com/blog/2023/07/19/real-user-monitoring-in-grafana-cloud-get-frontend-error-tracking-faster-root-cause-analysis-and-more/?pg=how-to-use-the-grafana-faro-web-sdk-with-grafana-cloud-frontend-observability-to-gain-additional-app-insights&plcmt=in-text)。）*

## 第 1 步：在 Grafana Cloud 中创建前端应用

首先，在 Grafana Cloud UI 中进入 **Home → Observability → Frontend**，然后选择 **Create New App**。

按下图填写 **App Name** 与 **CORS Allowed Origins** 字段。测试应用默认运行在 localhost:3001，所以把它加为 Allowed Origin。

你也可以填写 **Extra Log Labels** 字段，便于之后在 Grafana Cloud Logs 中解析日志时识别应用，但这不是必填项。默认情况下，应用会带上你指定的应用名作为标签，足以识别。

%3Aquality(90)%2F&w=3840&q=75)

## 第 2 步：运行应用！

从 <https://github.com/mcove11/FaroCustomMetrics> 克隆仓库。

按 GitHub 上的说明运行应用；你会发现它非常简单，只有几个文件。仓库还提供了用 Docker 运行应用的选项，以及一个 k6 测试脚本，可在下一步选择使用。

## 第 3 步：加入 Faro Web SDK 并测试

在 Grafana Cloud 中进入 **Web SDK Configuration** 页面，如下图所示。选择 **CDN without Tracing** 标签页并复制其内容。

在编辑器中打开 farowebapp/public/views/index.html，把配置粘贴进对应元素中。保存文件并重启 node 应用。

用浏览器访问 [http://localhost:3001](http://localhost:30001)，就会看到这个简单的测试应用：

%3Aquality(90)%2F&w=3840&q=75)

登录，然后点几次 **Add to Cart** 按钮。也刷新几次页面，制造更多页面访问。另一个选择是运行 [GitHub 仓库](https://github.com/mcove11/FaroCustomMetrics)中的 k6 脚本，自动完成这部分操作。

回到 Grafana Cloud，可以看到数据陆续上报。进入 **Overview** 标签页，开始观察指标：

%3Aquality(90)%2F&w=3840&q=75)

挺酷吧？这些信息可用于排查页面加载缓慢与错误，但这只是 Faro 能力的起点。

如果我们想记录其他业务专属的指标与事件呢？

## 第 4 步：查询并查看自定义指标与事件

像第 3 步那样把 [Faro Web SDK 加入](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/faro-web-sdk/custom-signals/?pg=blog&plcmt=body-txt)示例应用后，我们现在可以查看一些自定义度量与事件了。

用 [GitHub 仓库](https://github.com/mcove11/FaroCustomMetrics)中包含的 dashboard.json 文件，把预置看板导入 Grafana Cloud。在看板之前，先看看底层发生了什么。

我们加了两个自定义事件：`SignIn` 会在用户登录时捕获用户专属信息，`CartAdd` 会捕获用户购物车金额。对于第一个自定义事件，我们在 main.js 中设置了一些用户信息：

%3Aquality(90)%2F&w=3840&q=75)

这里我们调用 Faro Web SDK 的 `setUser()`，它会在 SDK 会话中设置用户专属信息。本示例中的数据是页面加载时随机生成的，但你可以在网页上点击 **View Profile** 覆盖它。在真实场景中，你大概会从网页上取变量来用。很多情况下，如果你用了 Google Analytics，数据层已经现成。

`setUser()` 中的任何数据都会附加到之后的事件上。

然后我们发送一个 `SignIn` 事件。这是一个基础事件，不附带其他信息。

我们发送的另一个自定义事件，是在商品加入购物车时：

%3Aquality(90)%2F&w=3840&q=75)

与 `SignIn` 类似，这里用的是 `pushEvent()`，但这次带上了一个购物车金额。

Faro Web SDK 会把所有事件发到我们的 Grafana Cloud Logs 实例，然后我们就可以用 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=blog&plcmt=body-txt) 与 [Metric query](https://grafana.com/docs/loki/latest/logql/metric_queries/?pg=blog&plcmt=body-txt)，把业务层数据加到看板上：

%3Aquality(90)%2F&w=3840&q=75)

仅凭发送的这两个自定义事件，我们就能用 LogQL 直接从 Grafana Cloud Logs 的事件里解析数据，构造出上面这一整套指标。

下图示意 Faro 的数据链路：

```
  浏览器                           Grafana Cloud
  ┌────────────────────┐          ┌──────────────────────────┐
  │  Web App           │          │  Frontend Observability  │
  │  ┌──────────────┐  │  HTTPS   │  （RUM 页面/错误指标）    │
  │  │ Faro Web SDK │──┼─────────▶│                          │
  │  │ setUser()    │  │          │  Cloud Logs (Loki)       │
  │  │ pushEvent()  │  │─────────▶│  （事件原始日志）         │
  │  └──────────────┘  │          │         │                │
  └────────────────────┘          │         ▼ LogQL 指标查询  │
                                  │   自定义业务指标/看板     │
                                  └──────────────────────────┘
```

自动采集的页面指标走 Frontend Observability，自定义事件落到 Grafana Cloud Logs，再用 LogQL 的 metric query 把日志转成指标。

## 小结

在上面的教程里，我们看到 Faro 的自定义指标与事件 —— 借助 Grafana Cloud Logs 的 Metric query 能力 —— 是一种快速获得更多应用洞察的强有力方式。

除了像这里展示的那样可视化和跟踪业务指标，它还能帮助发现问题。举例来说，在我们的示例应用中，如果某个 bug 只让高级会员的「Add to Cart」功能失效，我们的指标会立刻反映出来，因为我们用自定义事件跟踪了这件事。甚至可以做到：当高级会员的平均购物车金额掉到零时触发告警，然后快速回滚。

想了解更多，可以在 GitHub 上找到 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt)，或阅读 [Grafana Cloud Frontend Observability 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：Grafana Faro 是开源的前端（浏览器）可观测性 SDK，采集 Web Vitals、JS 异常、console 日志与自定义事件，通过 Collector 或直连方式送往 Grafana Cloud。Frontend Observability 则是 Grafana Cloud 上的托管服务，提供开箱即用的 RUM 看板；自建场景需自己搭 collector 与存储。

*上手 Grafana Cloud Frontend Observability 最省事的方式是用 Grafana Cloud 的永久免费套餐，包含 10k metrics、50GB logs、50GB traces、50GB profiles 等额度。* *[立即注册免费账号](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 测试应用默认运行在 localhost:3001，所以把它加为 Allowed Origin
- 仓库还提供了用 Docker 运行应用的选项，以及一个 k6 测试脚本，可在下一步选择使用
- Grafana k6（可选）

**行文脉络**

- 为什么要用 Grafana Faro 与 Grafana Cloud Frontend Observability 采集自定义指标？
- 第 1 步：在 Grafana Cloud 中创建前端应用
- 第 2 步：运行应用！
- 第 3 步：加入 Faro Web SDK 并测试
- 第 4 步：查询并查看自定义指标与事件
- 小结

*（本段由正文结构与核心要点自动整理。）*
