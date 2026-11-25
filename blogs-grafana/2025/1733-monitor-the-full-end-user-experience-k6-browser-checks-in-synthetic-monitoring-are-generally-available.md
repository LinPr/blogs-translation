# 监控完整的终端用户体验：Synthetic Monitoring 中的 k6 browser check 正式可用

> 原文标题：Monitor the full end-user experience: k6 browser checks in Synthetic Monitoring are generally available
> 原文链接：https://grafana.com/blog/monitor-the-full-end-user-experience-k6-browser-checks-in-synthetic-monitoring-are-generally-available/
> 发布日期：2025-05-02

---


## 核心要点

- 5. 可视化结果：在检查的 dashboard 中查看，完整支持 Prometheus 指标与告警
- 沿着这一方向，我们很高兴地宣布 Synthetic Monitoring 中的 k6 browser check现已正式可用（GA）
- 继续往下读可以了解更多该特性及其工作方式，也可以观看下方视频中 Synthetic Monitoring 里 k6 browser check 的 demo
- 借助 Synthetic Monitoring 中的 k6 browser check，你可以用 Grafana k6 脚本完全控制一个无头 Chrome 浏览器
- 更具体地说，Synthetic Monitoring 中的 k6 browser check 带来这些能力

## 导读

我们持续演进 Grafana Cloud Synthetic Monitoring，帮你模拟即便最复杂的交易与用户旅程，并主动监控 Web 应用与 API 的性能。（全文分 4 个小节展开。）

---

沿着这一方向，我们很高兴地宣布 [Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt) 中的 [k6 browser check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6-browser/?pg=blog&plcmt=body-txt)现已正式可用（GA）。

browser check 让你采集前端 web vitals、捕获自定义性能指标，并模拟点击按钮、填写表单等用户动作，从而从终端用户的视角更深入地理解性能与可用性。

继续往下读可以了解更多该特性及其工作方式，也可以观看下方视频中 Synthetic Monitoring 里 k6 browser check 的 demo。

## 对健壮前端监控的需求

随着网站与 Web 应用日益复杂，度量前端性能与用户交互变得至关重要。真实用户监控（RUM）等传统方法虽有帮助，但往往是**被动**的——只有终端用户已经遇到问题后才会提供数据。而 HTTP check 这类协议级测试又局限于度量服务器响应，无法洞察浏览器里实际发生了什么。

这些缺口会造成性能监控的盲区。例如，你可能永远不知道用户是否经历了缓慢加载、错乱布局或表单提交问题——这些都会损害终端用户体验，也影响你应用的成功。

团队真正需要的是一种能实时主动监控用户体验的方式：从页面加载到交互全程捕获，并确保每条工作流都按预期运行。

## 认识 Synthetic Monitoring 中的 k6 browser check

借助 Synthetic Monitoring 中的 k6 browser check，你可以用 [Grafana k6 脚本](https://grafana.com/docs/k6/latest/?pg=blog&plcmt=body-txt)完全控制一个无头 Chrome 浏览器。这让你能模拟真实用户动作——点击按钮、填写表单、在页面间跳转——同时捕获 [web vitals](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/instrument/web-vitals/?pg=blog&plcmt=body-txt) 等关键指标。

这一强大特性让你超越传统监控：测试并验证真实的用户流程，获得 HTTP 级检查无法提供的性能洞察。有了 browser check，你不只是在协议层监控性能，而是在模拟用户交互，从而对应用在生产环境中的行为有丰富得多的认识。

browser check 帮团队有信心地回答这类问题：

- 我们的登录流程在所有区域都正常吗？
- 上一次部署影响了页面加载时间吗？
- 用户是否遇到布局错乱或交互缓慢？

更具体地说，Synthetic Monitoring 中的 k6 browser check 带来这些能力：

- **以用户为中心的可见性**：browser check 从用户视角提供 Web 应用性能的端到端视图。跟踪 [LCP](https://web.dev/articles/lcp)、[INP](https://web.dev/articles/inp)、[CLS](https://web.dev/articles/cls) 等关键 web vitals，让你全面了解用户体验。例如，如果你的应用加载缓慢或按钮点击等交互迟滞，这些检查能帮你在问题真正影响用户之前定位它们。
- **自定义工作流模拟**：登录、点按钮、填表单、滚动、校验内容——完全按用户的方式操作。这有助于发现那些原本难以检测的性能瓶颈，例如复杂用户流程的问题，或第三方脚本对性能的影响。
- **脚本可复用**：在 Synthetic Monitoring 中用于 browser check 的 k6 脚本，可以轻松复用到 Grafana k6 或 Grafana Cloud k6 的性能测试中，简化你的工作流。这种可移植性让你在不同用例间使用同一批测试脚本，更容易扩展测试策略。

## k6 browser check 如何工作

要在 Synthetic Monitoring 中创建 k6 browser check，可以按以下步骤操作：

1. **编写脚本**，使用 [k6 browser 模块](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=blog&plcmt=body-txt)。或者，你也可以使用 [k6 Studio](https://grafana.com/docs/k6/latest/k6-studio/?pg=monitor-the-full-end-user-experience-k6-browser-checks-in-synthetic-monitoring-are-generally-available&plcmt=in-text) 中的[浏览器录制功能](https://grafana.com/docs/k6-studio/components/recorder/?pg=monitor-the-full-end-user-experience-k6-browser-checks-in-synthetic-monitoring-are-generally-available&plcmt=in-text)——k6 Studio 是一个开源桌面应用，通过可视化界面帮你快速轻松地创建 k6 测试脚本。浏览器的录制功能现已进入 public preview，你可以直接在浏览器中录制用户旅程并转换成可复用的 k6 脚本，用最少的配置构建强大的检查。
2. **定义场景**：模拟用户登录、走完一条工作流，或与 UI 交互。
3. **设置断言**，校验元素或性能预期。
4. **安排检查调度**，覆盖不同的 [probe 位置](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=blog&plcmt=body-txt)。
5. **可视化结果**：在检查的 dashboard 中查看，完整支持 Prometheus 指标与告警。

![](https://grafana.com/media/blog/2025/05/k6-browser-checks/k6-browser-checks-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

## 小结

回顾一下，Synthetic Monitoring 中的 k6 browser check 是前端可观测性的游戏规则改变者，让你与团队可以：

- 从全球各地模拟关键用户旅程
- 用 web vitals 度量真实世界的前端性能
- 在回归进入生产之前抓住它
- 在负载测试与监控之间复用同一批脚本

请参阅技术文档，了解如何[创建你的第一个 browser check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/get-started/create-a-k6-browser-check/?pg=blog&plcmt=body-txt)，以及[配置与生成的指标](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6-browser/?pg=monitor-the-full-end-user-experience-k6-browser-checks-in-synthetic-monitoring-are-generally-available&plcmt=in-text#supported-k6-options)。

你也可以参加我们[即将举办的 webinar](https://grafana.com/go/webinar/digital-experience-monitoring-with-grafana-cloud/?pg=monitor-the-full-end-user-experience-k6-browser-checks-in-synthetic-monitoring-are-generally-available&plcmt=in-text)，了解 Grafana Cloud k6、Synthetic Monitoring 与 Frontend Observability 如何为最关键的用户体验提供完整可见性。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手合成监控最简单的方式。我们提供慷慨的永久免费额度，包含每月 10 万次测试执行等。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)*！*

---

下图示意三类前端监控手段各自覆盖的观测范围，以及 browser check 补上的那段空白：

```
   观测范围
     ▲
     │                        ┌──────────────────────────────┐
     │  真实浏览器执行        │ k6 browser check（本次 GA）  │
     │  含渲染 / JS / 布局    │ headless Chrome + 断言       │
     │                        │ web vitals / 表单 / 点击     │
     │                        └──────────────────────────────┘
     │  ┌──────────────────────────────────────────┐
     │  │ RUM（Faro）                              │
     │  │ 真实用户、真实设备，但**被动**（事后）   │
     │  └──────────────────────────────────────────┘
     │  ┌───────────────────┐
     │  │ HTTP check        │
     │  │ 只看协议层响应    │
     │  └───────────────────┘
     └──────────────────────────────────────────▶ 时间
        部署前                部署后 / 持续
        ↑ 主动（可提前发现回归）
```

> 💡 **译注**：RUM 与 browser check 的关系不是替代而是互补：RUM 数据"真实但事后"，browser check "合成但主动且可复现"。实践中常见组合是——用 browser check 在每次部署后跑关键流程（登录、下单）作为回归门禁，用 RUM 观察长尾真实分布（比如某个特定安卓机型上的 CLS 飙升），两者对比才能判断"是代码问题还是特定环境影响"。

> 💡 **译注**：文中"脚本可复用"这一条常被低估。k6 脚本在 load test 中关注**吞吐与并发**（数千 VU 施加压力），在 Synthetic Monitoring 中关注**单次旅程的正确性与 web vitals**，但脚本本身几乎不变。这让团队不必维护两套测试资产，也让负载测试里的关键路径天然成了监控覆盖范围。

> 💡 **译注**：`probe locations`（探针位置）是合成监控的核心变量之一。同一份脚本在多个区域运行，才能回答"是我们的服务慢，还是只有从法兰克福访问才慢"——即区分**应用缺陷**与**网络/CDN 区域问题**。这也是文中把它设为独立步骤的原因。

---

## 总结

**关键结论**

- 5. 可视化结果：在检查的 dashboard 中查看，完整支持 Prometheus 指标与告警
- 沿着这一方向，我们很高兴地宣布 Synthetic Monitoring 中的 k6 browser check现已正式可用（GA）
- 继续往下读可以了解更多该特性及其工作方式，也可以观看下方视频中 Synthetic Monitoring 里 k6 browser check 的 demo

**行文脉络**

- 对健壮前端监控的需求
- 认识 Synthetic Monitoring 中的 k6 browser check
- k6 browser check 如何工作
- 小结

*（本段由正文结构与核心要点自动整理。）*
