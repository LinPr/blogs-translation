# 优化终端用户体验：如何在 Grafana Cloud Synthetic Monitoring 中执行 browser check

> 原文标题：Optimizing the end-user experience: How to perform a browser check in Grafana Cloud Synthetic Monitoring
> 原文链接：https://grafana.com/blog/optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring/
> 发布日期：2025-06-04

---


## 核心要点

- 编写 k6 browser check 脚本
- 所有检查都由 Grafana k6 browser testing API 驱动，让你能与应用交互并获得有意义的性能洞察
- 准备一次大发布，想确保用户体验万无一失
- 它借助全球分布的公有与私有探针，提供关于可用性与性能的外部视角
- ck，该网站允许用户浏览并购买各种商品

## 导读

合成监控（synthetic monitoring）是主动跟踪 web 应用健康与性能的重要实践。与其等用户报告问题，合成监控帮助开发者在问题影响真实用户之前就抓到它。（全文分 3 个小节展开。）

---

其中一类强大的合成监控是 [browser check](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/checks/k6-browser/?pg=optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)。这类检查超越了基础的 [ping check](https://grafana.com/blog/2025/02/27/how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring/?pg=optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)，模拟用户实际如何与你的网站界面交互。它们帮助确保登录、结账、导航等关键用户流程在不同设备与屏幕尺寸下都能按预期工作。

你可能会在这些场景下使用 browser check：

- 准备一次大发布，想确保用户体验万无一失。
- 验证核心应用工作流按预期运行。
- 排查性能或前端问题。
- 测试站点在不同设备类型、屏幕分辨率或不同全球位置下的行为。

本文我们会走一遍 browser check 的工作机制，并演示如何用 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt) 创建一个。你也可以通过下面的 YouTube 视频直观地看整个配置过程。

## 什么是 browser check？

Grafana Cloud Synthetic Monitoring 让你能从全球各地主动监控关键用户流程、网站与 API 的性能。它借助全球分布的[公有与私有探针](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/create-checks/public-probes/?pg=blog&plcmt=body-txt)，提供关于可用性与性能的外部视角。用这个方案，你可以建立多种检查，包括 [ping check](https://grafana.com/blog/2025/02/27/how-to-perform-a-ping-check-with-grafana-cloud-synthetic-monitoring/?pg=optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)、DNS 检查与脚本化检查。

Browser check——现已在 [Grafana Cloud Synthetic Monitoring 中正式 GA](https://grafana.com/blog/2025/05/01/monitor-the-full-end-user-experience-k6-browser-checks-in-synthetic-monitoring-are-generally-available/?pg=optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)——是脚本化检查的一种，它在你的应用 UI 中模拟真实用户行为。

借助 browser check，开发者可以：

- 在网页上模拟用户交互，例如滚动、点击、导航与表单提交。
- 在协议层与浏览器内执行请求，以模拟真实、交互式的用户场景。
- 配置窗口尺寸，以测试移动端、平板与桌面等多种设备视图。

所有检查都由 [Grafana k6 browser testing](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text) API 驱动，让你能与应用交互并获得有意义的性能洞察。

## 执行一次 browser check

我们来为一个示例电商网站配置 browser check，该网站允许用户浏览并购买各种商品。这个过程包含三个关键步骤：

- 编写 k6 browser check 脚本
- 在 Grafana Cloud 中执行脚本
- 可视化检查结果

### 编写 k6 browser check 脚本

#### 1. 创建 Grafana Cloud 账号

如果你还没有账号，注册一个[免费的 Grafana Cloud 账号](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)。browser check 既可以在本地执行，也可以通过 Grafana Cloud 执行。本文我们专注于云端执行。

#### 2. 进入 Synthetic Monitoring

在 Grafana Cloud UI 中，前往 **Testing & synthetics**，访问性能测试与优化工具，包括 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 与 Synthetic Monitoring 功能。

#### 3. 选择 Synthetic Monitoring 并创建检查

接下来，点击 **Synthetic Monitoring** 并选择 **Create check**。把检查类型选为 **Browser**。

#### 4. 添加浏览器脚本

接着填写 **Job name**，我们用 **Store:BrowserCheck**。**Instance** 我们填 **test**。

### 在 Grafana Cloud 中执行脚本

#### 1. 把脚本粘贴到内置编辑器

Grafana Cloud Synthetic Monitoring 提供一个内置脚本编辑器用于快速原型验证。用户会看到一个示例脚本。

在脚本编辑器中，我们可以粘贴完整的浏览器测试脚本，它模拟一次完整的用户旅程：浏览商品、把一件商品加入购物车、完成购买。

#### 2. 设置超时

脚本已经加好，我们可以继续执行 browser check。指定检查的超时值。如果脚本运行时间超过这个时长，检查将被标记为失败。本例我们保留默认的一分钟。

#### 3. 添加 label

Label 帮你组织与过滤检查。加一个 label 便于将来按环境或用例切分结果。本例我们使用 label `env:test`。

#### 4. 选择探针位置

Grafana Cloud 提供 20 多个全球分布的探针位置。本例我们选择 **Calgary, Canada**。选择离你的用户或基础设施最近的位置，才能最好地反映他们的体验。

#### 5. 设置测试频率

决定你希望 browser check 运行的频率。我们选择了五分钟间隔，以持续监控性能与可用性。

#### 6. 保存并运行检查

点击 **Save** 启动 browser check。Grafana Cloud 会按你的配置开始执行。你也可以在保存前点击 **Test** 按钮验证检查。

### 可视化检查结果

让 browser check 跑一周后，该看结果了。Grafana Cloud Synthetic Monitoring 为每个检查提供一个预配置 dashboard，让你立即获得关键洞察。你会看到 uptime、可达性与[核心 web vitals](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/instrument/web-vitals/?pg=optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)等关键指标，包括：

- First Contentful Paint (FCP)
- Largest Contentful Paint (LCP)
- Time to First Byte (TTFB)
- Cumulative Layout Shift (CLS)

继续滚动 dashboard，你会看到更细的图表：测试过的断言（含通过/失败计数）、响应时间、数据传输大小，以及带时间戳的详细请求日志。所有信息都实时更新，让你轻松追踪趋势、及早发现回退，并维持高性能的用户体验。

## 收尾

Browser check 是合成监控的重要组成部分，为你的前端性能提供深入可见性。借助 Grafana Cloud Synthetic Monitoring，你可以轻松实现并管理 browser check，确保最关键服务的可靠性。

想了解更多 Grafana Cloud 中的 Synthetic Monitoring，请参阅我们的[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=blog&plcmt=body-txt)。你也可以探索 [Grafana Play 上的这个 dashboard](https://play.grafana.org/a/grafana-synthetic-monitoring-app/home?var-region=$__all&var-probe=$__all&var-check_type=$__all)，其中包含示例检查。

如果想超越 browser check、理解真实用户的实际体验，可以探索 [Grafana Cloud Frontend Observability](https://grafana.com/products/cloud/frontend-observability/?pg=optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)——一个真实用户监控（RUM）服务，提供关于性能、错误与用户旅程的实时、可行动洞察。了解更多请参阅[技术文档](https://grafana.com/docs/grafana-cloud/monitor-applications/frontend-observability/?pg=optimizing-the-end-user-experience-how-to-perform-a-browser-check-in-grafana-cloud-synthetic-monitoring&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手合成监控最简单的方式。我们提供慷慨的免费额度，包含每月 10 万次测试执行等。[立即免费注册！](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)*

---

下图对比了 ping check 与 browser check 的探测深度，以及结果如何回流成 dashboard：

```
 ┌──────────────────────────────┬────────────────────────────────────────┐
 │ ping check（协议层）          │ browser check（浏览器层）              │
 ├──────────────────────────────┼────────────────────────────────────────┤
 │ 探针 ──HTTP 请求──▶ 目标      │ 探针 ──启动无头浏览器──▶ 目标          │
 │                              │        │                               │
 │ 关注：                       │        ▼                               │
 │  · 状态码 / 可达性           │ 加载真实页面                           │
 │  · 响应时间                  │   ├ 执行 k6 脚本动作（点击/输入/滚动） │
 │  · DNS 解析、TLS             │   ├ 等待选择器出现                     │
 │                              │   ├ 断言检查（通过/失败）              │
 │ 不覆盖：前端渲染、JS 错误、   │   └ 采集 web vitals                    │
 │  用户交互路径                 │        │                               │
 └──────────────────────────────┴────────┼───────────────────────────────┘
                                         ▼
                          ┌─────────────────────────────────────┐
                          │ 探针（Calgary / 全球 20+ 位置）      │
                          └──────────────────┬──────────────────┘
                                             │ 结果回传
                                             ▼
                          ┌─────────────────────────────────────┐
                          │ Grafana Cloud                       │
                          │  · 预配置 dashboard                 │
                          │  · uptime / reachability            │
                          │  · FCP / LCP / TTFB / CLS           │
                          │  · 断言通过率 / 响应时间 / 传输大小 │
                          └─────────────────────────────────────┘
```

> 💡 **译注**：browser check 与 ping check 的核心差别不在"发请求"，而在**是否运行真实浏览器**。只有真正渲染页面、执行 JS 之后，才会产生 FCP/LCP/CLS 这类 web vitals，也才能发现"接口 200 但页面白屏"这类问题。选哪种检查取决于你要回答的问题：可用性用 ping，用户体验用 browser。

> 💡 **译注**：Cumulative Layout Shift (CLS) 是这几个指标里唯一**不是时间**的指标——它衡量页面元素的视觉稳定性（布局跳动程度，无量纲）。理解这一点有助于设置阈值：其它三项用毫秒，CLS 通常在 0.1 以下算良好。混用单位设阈值是最常见的配置错误。

> 💡 **译注**：探针位置与频率这对参数直接决定成本与信号质量。位置越多、频率越高，告警越快，但**测试执行次数**是计费单位（文中提到免费额度含每月 10 万次执行）。文中选"离用户最近的位置"是对的——但真实用户分布在多地时，更合理的做法是选几个代表性区域而不是所有区域。

> 💡 **译注**：最后一段提到的 Frontend Observability 与 browser check 是互补关系：browser check 是**合成流量**（可预测、可重复、能主动发现问题），Frontend Observability 是**真实流量**（能反映真实用户分布与长尾体验）。合成监控会漏掉真实用户才遇到的路径与设备组合，两者一起用才能既"主动"又"真实"。

---

## 总结

**关键结论**

- 编写 k6 browser check 脚本
- 所有检查都由 Grafana k6 browser testing API 驱动，让你能与应用交互并获得有意义的性能洞察
- 准备一次大发布，想确保用户体验万无一失

**行文脉络**

- 什么是 browser check？
- 执行一次 browser check
- 收尾

*（本段由正文结构与核心要点自动整理。）*
