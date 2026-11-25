# 用 Grafana k6 落地 Grafana Play 隐私政策：幕后一览

> 原文标题：Implementing Grafana Play privacy policies with Grafana k6: A behind-the-scenes look
> 原文链接：https://grafana.com/blog/implementing-grafana-play-privacy-policies-with-grafana-k6-a-behind-the-scenes-look/
> 发布日期：2025-06-11

---


## 核心要点

- Grafana k6 支持的用例远不止负载测试，还包括浏览器测试
- 从工具角度看，你可能听说过 k6——我们的开源负载测试工具
- 在我们的 k6 setup 函数中，我们用 HTTP GET 请求从 Play 拉取 dashboard，按要求排除某些 folder，然后返回过滤后的 dashboard
- 然后对每个 dashboard，我们利用 k6 浏览器测试能力在 DOM 中找出所有损坏的 panel 元素
- k6 能输出自定义指标，所以我们能针对 Play 上运行的数千个 dashboard 生成真实的指标与遥测

## 导读

[Grafana Play](https://play.grafana.org/) 是一个免费、公开可访问的沙箱环境，让用户无需自建实例就能探索与学习 Grafana。Grafana Play 预装了大量现成示例 dashboard，展示如何使用不同数据源、创建可视化，以及使用 Grafana 的高级功能。（全文分 3 个小节展开。）

---

过去十年左右，托管在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 上的 Grafana Play 在社区里越来越受欢迎，积累了数千个公开 dashboard 与遍布全球的用户。随着这种增长，确保有恰当的防护措施来保护用户个人信息，也成了我们重大的责任。

作为这些安全与隐私工作的一部分，我们[今年早些时候宣布了计划](https://grafana.com/blog/2025/01/15/grafana-play-updates-recent-growth-new-privacy-policies-and-more/?pg=implementing-grafana-play-privacy-policies-with-grafana-k6-a-behind-the-scenes-look&plcmt=in-text)，要删除不活跃的 Grafana Play 账号。我们知道数据最小化是保护用户隐私的基石，也相信只应保留对维持 Play 运行有正当用途的数据。

这篇后续文章将提供这些工作的幕后视角，详述我们如何用基础 Python、JavaScript 与 [Grafana k6](https://grafana.com/oss/k6/?pg=blog&plcmt=body-txt)，在 Grafana Play 中删除了 21,000 多个不活跃用户，以及陈旧与损坏的 dashboard。本文所有代码示例都可以在这个[公开 GitHub 仓库](https://github.com/grafana/developer-advocacy/tree/main/code-examples/play-cleanup)找到。

## 清理 dashboard

Grafana Play 里有数千个公开可用的 dashboard，我们有时会听到社区成员反馈说，搜索某个主题时遇到了损坏的 dashboard。这些 dashboard 常常因为数据源过期、或者长期缺乏维护而损坏。

在大多数无法联系到 dashboard 所有者、或无法在内部找到明确归属的情况下，我们判断修复这些 dashboard 不是可行方案。于是我们将它们弃用，并从公开视图中隐藏。

**注意**：如果你发现自己的 dashboard 在 Play 中已不再公开、希望恢复、并且能协助修复，我们很乐意与你合作。请在我们的[社区 Slack](https://slack.grafana.com/?pg=implementing-grafana-play-privacy-policies-with-grafana-k6-a-behind-the-scenes-look&plcmt=in-text) 的 #grafana-play 频道联系我们，提供你的 dashboard 链接，我们会帮忙修好它。

### Grafana k6 的角色

从工具角度看，你可能听说过 k6——我们的开源负载测试工具。Grafana k6 支持的用例远不止负载测试，还包括浏览器测试。虽然 Grafana API 能给我们 Play 上所有 dashboard 的列表，但在协议层面无法知道哪些 dashboard 含有损坏的 panel。由于损坏 panel 的元素是在前端渲染的，我们需要用 [k6 浏览器模块](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=blog&plcmt=body-txt)访问浏览器级 API，与浏览器交互并模拟用户动作，如导航、点击、获取各种 DOM（Document Object Model）元素。

下面是我们使用的 k6 脚本。

```javascript
import { check, sleep } from "k6";
import { browser } from "k6/browser";
import { Gauge } from "k6/metrics";
import exec from "k6/execution";
import http from "k6/http";
```

首先，我们导入了多个 [k6 模块](https://grafana.com/docs/k6/latest/using-k6/modules/?pg=implementing-grafana-play-privacy-policies-with-grafana-k6-a-behind-the-scenes-look&plcmt=in-text)，例如 browser 模块、[Gauge](https://grafana.com/docs/k6/latest/javascript-api/k6-metrics/gauge/?pg=implementing-grafana-play-privacy-policies-with-grafana-k6-a-behind-the-scenes-look&plcmt=in-text)（可自建、用于跟踪数值的自定义指标）、[exec 模块](https://grafana.com/docs/k6/latest/javascript-api/k6-execution/?pg=implementing-grafana-play-privacy-policies-with-grafana-k6-a-behind-the-scenes-look&plcmt=in-text)（在测试脚本内获取当前测试执行状态的信息），以及 [http 模块](https://grafana.com/docs/k6/latest/javascript-api/k6-http/?pg=implementing-grafana-play-privacy-policies-with-grafana-k6-a-behind-the-scenes-look&plcmt=in-text)（在协议层面从 Play 拉取 dashboard）。

在我们的 k6 setup 函数中，我们用 `HTTP GET` 请求从 Play 拉取 dashboard，按要求排除某些 folder，然后返回过滤后的 dashboard。

```javascript
export async function setup() {
	const dashboards = await http.get(
		"https://play.grafana.org/api/search?type=dash-db&limit=5000"
	);
	const urls = dashboards
		.json()
		.filter((d) => {
			// Exclude dashboards in folders that are used to replicate GitHub issues
			// These tend to naturally break after the issue is fixed, but teams have requirements
			// to keep them around to prevent them from littering GitHub issues with broken links.
			return (
				!(d.folderTitle === "Bug reports reproduction") &&
				!(d.folderTitle === "Replicating issues") &&
				!(d.folderTitle === "dev-dashboards")
			);
		})
		.map((dashboard) => ({
			url: `https://play.grafana.org/d/${dashboard.uid}`,
			title: dashboard.title,
			folderTitle: dashboard.folderTitle,
			uid: dashboard.uid,
		}));

	console.log("A total of", urls.length, "dashboards will be checked");
	return { dashboards: urls };
}
```

在 setup 函数之外，我们创建了一个自定义指标，用来记录每个 dashboard 的损坏 panel 数量。

```javascript
const brokenPanelsGauge = new Gauge("broken_panels");
```

然后对每个 dashboard，我们利用 k6 浏览器测试能力在 DOM 中找出所有损坏的 panel 元素。

```javascript
export async function checkForBrokenPanels({ dashboards }) {
	const page = await browser.newPage();

	// See https://grafana.com/docs/k6/latest/javascript-api/k6-execution/#scenario
	if (exec.scenario.iterationInTest >= dashboards.length) {
		console.log("No more dashboards to check");
		return;
	}

	// Pick the dashboard for this iteration
	const dashboard = dashboards[exec.scenario.iterationInTest];
	const url = dashboard.url;

	try {
		await page.goto(url);

		// Wait for the time picker to confirm page load
		await page.waitForSelector('[aria-controls="TimePickerContent"]');

		sleep(2);

		// Look for broken panel elements in the DOM
		const brokenPanels = await page.evaluate(() => {
			const brokenPanels = document.querySelectorAll(
				'button[data-testid="data-testid Panel status error"]'
			);
			return brokenPanels.length;
		});

		// Log result and record custom metric
		console.log(
			`ResultMeasurement,${dashboard.title},${dashboard.folderTitle},${dashboard.uid},${url},${brokenPanels}`
		);
		brokenPanelsGauge.add(brokenPanels, { url: url });

		check(brokenPanels, {
			"Dashboard contains no broken panels": (count) => count === 0,
		});
	} catch (error) {
		console.error("Error:", error.message);
		console.error(error.stack);
	} finally {
		await page.close();
	}
}
```

真正的妙处在于，在浏览器拿到 dashboard 后返回的 DOM 里查找 `button[data-testid="data-testid Panel status error"]`。在前面给出的损坏 dashboard 例子中，这个按钮状态表示用户会看到一个红色图标，提示该 panel 已损坏。

k6 能输出自定义指标，所以我们能针对 Play 上运行的数千个 dashboard 生成真实的指标与遥测。

不过就最初的清理工作而言，我们把结果导出为 CSV 文件，并对日志排序，以弃用损坏 panel 数量最多的 dashboard。类似的测试也可以很容易地在 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt)——由 k6 开源版驱动的全托管性能测试平台——中搭起来，持续监控你的 dashboard。

## 删除不活跃用户

我们的下一步是删除 Grafana Play 上的不活跃用户。如上所述，也[在此前的博客中](https://grafana.com/blog/2025/01/15/grafana-play-updates-recent-growth-new-privacy-policies-and-more/?pg=implementing-grafana-play-privacy-policies-with-grafana-k6-a-behind-the-scenes-look&plcmt=in-text)提到，我们这样做是为了不存储不必要的个人可识别信息。我们把不活跃用户定义为同时满足两个条件的人：一年及以上没有登录 **并且** 从未在 Play 上创建过 dashboard 或 app。

手工做这件事工作量很大，所以我们写了多个脚本。为了建立"活跃用户列表"——也就是我们不想删除的用户列表——我们写了脚本枚举 Play 上每个 dashboard，检查其编辑历史，并记录所有曾经做过修改的用户 ID。

下面来拆解一下。

### 识别活跃用户

为了建立活跃用户列表，我们用 [Jupyter Notebook](https://jupyter.org/) 与 [Google Colab](https://colab.google/) 来快速运行代码。Jupyter Notebook 是一个交互式、基于 Web 的环境，主要用于编写与运行代码，尤其是 Python。Google Colab 是 Google 提供的云托管版 Jupyter Notebook。

我们首先写了一个脚本，查询 Grafana 的 `/api/search` 端点获取 dashboard 的唯一标识符，并存入名为 `uids` 的变量。token 来自创建一个[服务账号（service account）](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=blog&plcmt=body-txt)，用于对 Grafana API 做认证。

```python
from google.colab import userdata

import requests
import json

tok = userdata.get('token')

def grafana_search():
 url = "https://play.grafana.org/api/search/"
 params = {
     "type": "dash-db",
     "limit": 5000
 }
 try:
   response = requests.get(url, params=params, headers={"Authorization": "Bearer %s" % tok})
   response.raise_for_status() # Raise an exception for bad status codes
   return response.json()
 except requests.exceptions.RequestException as e:
   print(f"An error occurred: {e}")
   return None

results = grafana_search()
uids = [r['uid'] for r in results]
```

拿到所有 dashboard 的唯一标识符后，下一步是检查哪些用户编辑过 dashboard、编辑了多少次、最后一次编辑是什么时候，从而让我们了解谁是最活跃的用户。这由下面的代码完成。

```python
from google.colab import userdata
tok = userdata.get('token')

import pandas as pd

frame = {
    "author": [],
    "versions": [],
    "latest": []
}

headers = {
    "Authorization": "Bearer " + tok
}

cache = {}
limit = 2000
x=0

for uid in uids:
  x = x + 1
  if x >= limit: break

  if x % 10 == 0:
    print("Request %d" % x)
  response = requests.get(f"https://play.grafana.org/api/dashboards/uid/{uid}/versions", headers=headers)

  try:
    j = response.json()
    versions = j['versions']
  except KeyError:
    print("Failed versions on %s" % json.dumps(j))
    versions = []

  for version in versions:
    createdBy = version['createdBy']
    created = version['created']
    if not createdBy in cache:
      cache[createdBy] = { "latest": created, "versions": 1 }
    else:
      cache[createdBy]['versions'] = cache[createdBy]['versions'] + 1
      if cache[createdBy]['latest'] < created:
        cache[createdBy]['latest'] = created

for author in cache:
  frame["author"].append(author)
  frame["versions"].append(cache[author]['versions'])
  frame["latest"].append(cache[author]['latest'])

df = pd.DataFrame(frame)
df.to_csv(path + "/dashboard-authors-summarized-stats.csv", index=False)
```

本质上，我们遍历 dashboard 标识符并拉取版本历史。对每个已保存的 dashboard 版本，我们提取 `createdBy`（保存该 dashboard 的用户）与 `created`（保存时间）字段。然后把新用户信息加入缓存。如果该用户已在缓存中，就递增版本计数。最后把结果保存为 CSV 文件。

### 识别不活跃用户

下一步，我们通过把上一份列表与 Play 全部用户对比，建立不活跃用户列表。同样，"不活跃用户"指一年及以上没有登录 **并且** 从未在 Play 上创建过 dashboard 或 app 的人。

我们想确保不删除任何创建过 dashboard 的账号，因为那会破坏 dashboard 上的归属（attribution）元数据。

- **活跃列表**：所有曾贡献或修改过 dashboard 的用户 ID。这些我们不想删！
- **完整列表**：Grafana Play 全部用户，就是全部。
- **不活跃列表**：（完整列表）-（活跃列表）

拿到不活跃用户列表后，下一步就是删除他们。下面是一个示例代码片段：从 Excel 表中逐个读取用户 ID，调用对应的 Grafana API 端点，并触发删除操作。

```javascript
const baseUrl = "https://play.grafana.org/api/org/users/";
const token = process.env.TOKEN;

for (const row of data) {
	const userId = row.userId;
	if (userId) {
		const url = `${baseUrl}${encodeURIComponent(userId)}`;
		console.log(url);

		try {
			const response = await axios.delete(baseUrl, {
				headers: {
					Authorization: `Bearer ${token}`,
				},
			});
			console.log(`Deleted user ${userId}: ${response.status}`);
		} catch (error) {
			console.error(`Error deleting user ${userId}: ${error.message}`);
		}
	}
}
```

在做批量删除之前，我们与多个团队沟通，确保已采取所有必要预防措施。例如，我们做了彻底检查，确认被移除的用户日后若愿意仍能重新登录 Play，并确认他们能访问其它 Grafana 实例。

今天，我们已成功从 Play 删除 21,000 多个不活跃用户。这不应当影响查看权限或损害任何人对任何内容的访问，因为 Play 仍然是一个了解 Grafana 的公开游乐场，无需登录。

## 收尾——以及如何贡献

上面的代码示例都是基础脚本，你可以转换成任何编程语言（k6 脚本除外）。在 Grafana Labs，这些脚本帮我们清理了 Grafana Play 实例、清除了不必要的数据，让它更安全。如果你想在自己的 Grafana 实例上尝试，可以先熟悉 [Grafana API](https://grafana.com/docs/grafana/latest/developers/http_api/?pg=blog&plcmt=body-txt)、[Grafana k6 浏览器模块](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=blog&plcmt=body-txt)与[服务账号](https://grafana.com/docs/grafana/latest/administration/service-accounts/?pg=blog&plcmt=body-txt)。

此外，如果你想成为 Grafana Play 的活跃贡献者，我们希望听到你的消息。我们很喜欢托管那些展示有趣、独特 Grafana 用法的社区 dashboard，无论是[玩电子游戏](https://play.grafana.org/d/ePolu9Lnk/doom-half-resolution?orgId=1&from=now-5m&to=now&timezone=utc)还是[监控美国电网](https://play.grafana.org/d/f62a0410-5abb-4dd8-9dfc-caddfc3e2ffd/eccb2445-b0a2-5e83-8e0f-6d5ea53ad575?orgId=1&from=now-15d&to=now&timezone=browser&var-fueltype=$__all&var-type=Demand&var-region=$__all)。我们鼓励你分享 dashboard 想法，也很乐意讨论把它们展示在 Play 上。

最后，我们在[社区 Slack](https://slack.grafana.com/?pg=implementing-grafana-play-privacy-policies-with-grafana-k6-a-behind-the-scenes-look&plcmt=in-text) 中创建了专门讨论 Play 的频道 #grafana-play。欢迎加入对话，分享反馈、提问，或澄清与新政策相关的任何事。

感谢你成为 Grafana Play 社区的一员，帮我们维护这份用于学习与分享 dashboard 专长的宝贵资源！

---

下图示意这次清理工作的两条并行路径：

```
                    Grafana Play（play.grafana.org）
                    ├── 数千个公开 dashboard
                    └── 数万个注册用户
                              │
        ┌─────────────────────┴──────────────────────┐
        │                                            │
        ▼                                            ▼
 【路径 A：清理 dashboard】                  【路径 B：删除不活跃用户】
        │                                            │
 /api/search?type=dash-db                    /api/search → 取全部 uid
 → 排除 3 类 folder                          → /api/dashboards/uid/{uid}/versions
 （bug 复现 / 复现 issue / dev）              → 提取 createdBy + created
        │                                            │
        ▼                                            ▼
 k6 browser 打开每个 dashboard               活跃列表 = 曾编辑过 dashboard 的用户
 等待 TimePicker 出现（页面加载完成）                  │
        │                                    完整列表 = 全部 Play 用户
        ▼                                            │
 DOM 查询：                                  不活跃 = 完整 - 活跃
 button[data-testid=                          （且 ≥1 年未登录）
   "data-testid Panel status error"]                 │
        │                                            ▼
        ▼                                    逐个调用 /api/org/users/{id} 删除
 导出 CSV，按损坏 panel 数排序                        │
 → 弃用 + 隐藏                                       ▼
                                             删除 21,000+ 用户
                                             （保留 dashboard 归属元数据）
```

> 💡 **译注**：注意路径 A 为什么**必须用浏览器**而不能只用 API：损坏的 panel 是"前端渲染时才出现的错误状态"，协议层（HTTP 响应）看起来是完全正常的 200。这类"只在渲染后可见"的问题，是浏览器测试相对 API 测试不可替代的典型场景。同理，如果你的产品在前端用 JS 拼装错误提示，纯 API 巡检就抓不到。

> 💡 **译注**：`data-testid` 这个选择有代价也有效益。效益是稳定、语义明确；代价是它属于**测试专用属性**，Grafana 前端一旦重命名这个 testid，脚本就会静默失效（`querySelectorAll` 返回 0，被误判为"没有损坏 panel"）。生产环境里这类脚本应加一条断言：至少应匹配到 N 个 panel，否则视为脚本失效而非"全部健康"。

> 💡 **译注**："不活跃"的定义是**两个条件的交集**：≥1 年未登录 **且** 从未创建过 dashboard 或 app。这个 AND 很关键——如果只用"未登录时长"，会误删那些只读但持续访问的用户，或者删掉 dashboard 的作者，从而破坏归属元数据。设计数据保留策略时，"多久没用"和"有没有贡献"是两件必须分开判断的事。

> 💡 **译注**：删除前与多团队沟通、并验证"被删用户仍能重新登录"，这两步是批量删除的必备前置。技术脚本写好容易，但**不可逆操作**的风险在于定义错误或数据不一致——一次错误的全量删除无法回滚。这类脚本应该先 dry-run 输出待删清单、人工抽查，再执行。

---

## 总结

**关键结论**

- Grafana k6 支持的用例远不止负载测试，还包括浏览器测试
- 从工具角度看，你可能听说过 k6——我们的开源负载测试工具
- 在我们的 k6 setup 函数中，我们用 HTTP GET 请求从 Play 拉取 dashboard，按要求排除某些 folder，然后返回过滤后的 dashboard

**行文脉络**

- 清理 dashboard
- 删除不活跃用户
- 收尾——以及如何贡献

*（本段由正文结构与核心要点自动整理。）*
