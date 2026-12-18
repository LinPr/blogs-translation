# 对 RESTful API 做负载测试

> 原文标题：Load testing RESTful APIs
> 原文链接：https://grafana.com/blog/load-testing-restful-apis/
> 发布日期：2018-12-19

---

## 核心要点

- REST API 占当时在用 API 的约 83%，而每个 endpoint 的性能特征必须单独测：在一个 endpoint 上得到的假设不能平移到另一个 endpoint。
- 第一个被测的 `GET /v3/users` 用 30 VU、30 秒跑出来只有 14% 请求成功，原因是 k6 默认 60 秒超时被大面积触发，全部报 `Client.Timeout exceeded while awaiting headers`。
- 加入 `sleep(0.5)` 之后成功率升到 62%，把 think time 提到 `sleep(1)` 才让所有请求按时完成；不加 sleep 时每个 VU 以最快速度死循环，等于人为制造过载。
- 最终基线是「20 VU + sleep(1) + 30 秒」：全部返回 200，p(95) 为 283.43ms，30 秒内服务 539 次响应，约 18 RPS。
- 写路径确实更慢：`POST /v3/organizations` 在同样的 20 VU / 30 秒下全部成功返回 201，但响应时延上升、可处理请求总量下降。
- 用 `http.batch()` 把两个 endpoint 合到同一脚本并各设阈值（`List Users` p(95)<500ms、`Create Organization` p(95)<800ms），降到 15 VU 后 POST 达标而 GET 超出 500ms 阈值，测试本身成功地把瓶颈暴露出来。

## 导读

这是一篇 k6 入门到初阶实战的完整记录：作者不讲大道理，而是从「30 个 VU 轰一个接口、只成功 14%」的真实翻车开始，一步步定位到超时与 think time 这两个最朴素的原因。它的价值在于展示了一套可复用的方法论——先小负载摸基线、再逐个 endpoint 单测、最后合并成带阈值的脚本。文中所有数字都来自一台配置很低的本地机器，作者也明确说了这点，所以不要把 18 RPS 当成任何真实系统的参考值，要学的是那套判断过程。

---

*本文最初发表在 [k6.io](https://k6.io/) 上，作者是 George Spanos。Grafana Labs 于 2021 年收购了 k6。*

REST API 大约占当前所有在用 API 的 83%。API 的性能测试对于保障整体系统性能正变得越来越关键。我们来看看如何用 [Grafana k6](https://grafana.com/oss/k6/?pg=load-testing-restful-apis&plcmt=in-text) 这个开源负载测试工具对 REST API 的 endpoint 做性能测试。

![对 RESTful API 做负载测试](https://a-us.storyblok.com/f/1022730/7a4637dc51/restful-apis-diagram.png)

但首先，我们考虑一下为什么想做这件事：

1. 为了评估我们 API 的极限与能力，并由此推及整个基础设施。
2. 为了支撑持续集成与自动化流程，进而提升我们 API 的基线质量。
3. 为了走向持续交付与[金丝雀部署](https://martinfowler.com/bliki/CanaryRelease.html)流程。

## 假设与第一步

在本指南中，我们跑 API 的目标系统运行在本地一个非常朴素、受限的环境里。因此，各项参数和结果数值都会显著低于人们在真实生产环境中预期的水平。不过对本指南而言这完全够用，因为无论面对什么样的基础设施，评估步骤都是一样的。

一个 RESTful API 服务通常有很多 endpoint。不要通过测试一个 endpoint 去推断另一个 endpoint 的性能特征。这个简单的事实意味着：每个 endpoint 都应该用不同的假设、指标和阈值来测。从单个 endpoint 开始，是启动 API 性能测试的明智做法。

为了对我们的 REST API endpoint 跑小规模负载测试，我们会使用命令行界面（CLI）的 **k6 本地执行模式**。关于如何在本地安装 k6，请看我们的[技术文档](https://grafana.com/docs/k6/latest/set-up/install-k6/?pg=load-testing-restful-apis&plcmt=in-text)。

当你开始测试类生产环境时，你很可能需要用到 [Cloud Insights](https://k6.io/docs/cloud/analyzing-results/performance-insights) 提供的自动化负载测试结果分析。

在把各个 endpoint 单独测过之后，你可能会开始转向模拟用户行为、或者按逻辑顺序请求 endpint 的测试。更大的性能测试还可能需要 [云端执行](https://k6.io/docs/cloud/creating-and-running-a-test/cloud-tests-from-the-cli)，跑在 Grafana Cloud k6 的基础设施上。

我们的技术栈主要是 [Django](https://www.djangoproject.com/) 和 [Django Rest Framework](https://www.django-rest-framework.org/)，跑在 [PostgreSQL](https://www.postgresql.org/) 9.6 数据库之上。中间没有缓存，以免结果被扭曲。

我们的系统要求 Token 认证，所以我们事先已经准备好了一个有效 token。

## 对我们的 API 做负载测试

有了上面的认识，我们开始对 API 的 `v3/users` endpoint 做负载测试。这个 endpoint 返回一个 JSON 列表，内容是我们称为 User 的实体的表示。作为第一步，我们打算做一些临时性的负载测试，先对「这个 endpoint 感觉如何」有个认识，以便确定一些现实的基线性能阈值。

## 执行 GET 请求

我们首先需要创建一个名为 `script.js` 的文件，内容如下：

```
import http from "k6/http";
import { check } from "k6";
import { Rate } from "k6/metrics";

export const errorRate = new Rate("errors");

export default function () {
	const url = "http://api.dev.loadimpact.com/v3/users";
	const params = {
		headers: {
			Authorization: "Token ffc62b27db68502eebc6e90b7c1476d29c581f4d",
			"Content-Type": "application/json",
		},
	};
	check(http.get(url, params), {
		"status is 200": (r) => r.status == 200,
	}) || errorRate.add(1);
}
```

上面的脚本检查该 API endpoint 的每次响应是否都返回 200 状态码。此外，我们记录任何失败的请求，这样最终输出里就能拿到成功操作的百分比。

通常，我们应该从相对温和的负载开始（比如 2–5 个虚拟用户），先摸清系统的基线表现，再往上加。但假设我们是新手又有点乐观，于是觉得应该用 30 个虚拟用户（VU）跑 30 秒。

我们用上述参数执行 k6 测试：

```
k6 run -d 30s -u 30 ./script.js
```

下面的负载测试部分输出表明出了问题。

![成功率只有 14% 的部分输出](https://a-us.storyblok.com/f/1022730/da4c4cd2d8/restful-apis-error-output2.png)

可以看到只有 14% 的请求成功了。这低得离谱！

好，那发生了什么？如果我们把负载测试的完整输出打出来，会注意到大量这类告警：

```
WARN[0067] Request Failed error="Get http://api.dev.loadimpact.com/v3/users" : net/http: request canceled
// Client.Timeout exceeded while awaiting headers
```

我们立刻明白大部分请求超时了。这是因为默认超时值设为 60 秒，而响应时间超过了这个上限。我们可以在 [http.get](https://grafana.com/docs/k6/latest/javascript-api/k6-http/get/?pg=load-testing-restful-apis&plcmt=in-text) 调用里提供自己的 [Params.timeout](https://grafana.com/docs/k6/latest/javascript-api/k6-http/params/?pg=load-testing-restful-apis&plcmt=in-text) 来加大超时。

但我们现在还不想这么做。假设我们认为 60 秒对于这个 GET 请求返回完整响应来说已经很充裕了。我们想弄清楚的是：在什么条件下我们的 API 才能为这个 endpoint 返回正常、无错的响应。

但首先我们得搞清楚负载测试脚本的一件事。就我们现在的写法，每个虚拟用户（VU）都在*不停地*循环、以最快速度执行 GET 请求。这给系统造成了难以承受的负担，所以我们需要改动测试。于是我们决定往代码里加一句 sleep（也就是 think time）。必要的改动如下：

```
// ... omitted for brevity
// add "sleep" in the import statement
import { check, sleep } from "k6";
import http from "http";

// ... omitted for brevity

check(http.get(url, params), {
	"status is 200": (r) => r.status == 200,
}) || errorRate.add(1);

// We add it after each check(); sleep for a half second
sleep(0.5);
```

结果变成：

![加入 sleep(0.5) 之后的结果](https://a-us.storyblok.com/f/1022730/ae5dbd6c5e/rest-apis-error-output3.png)

好，情况改善了很多，但仍有 38% 的请求超时。我们把每个 VU 的 sleep 值提高到 1 秒：

```
// ... omitted for brevity
sleep(1);
```

然后保持 VU 数量不变重跑测试：

```
k6 run -d 30s -u 20 ./script.js
```

这产生了对我们系统而言更理想的结果：

![20 VU + sleep(1) 的测试结果](https://a-us.storyblok.com/f/1022730/e612a086cf/restful-apis-test-results.png)

从上面的输出中我们注意到几点：

- 所有请求都及时完成，并返回了正确的状态码
- 95% 的用户在 283.43ms 内拿到了响应
- 在 30 秒的测试时长里我们服务了 539 次响应，约合每秒 18 个请求（RPS）

现在我们对这个 endpoint 在这个特定环境下响应 GET 请求的能力有了更好的认识。

下图是 k6 虚拟用户的执行闭环，`sleep` 正是让这个循环产生间隙的地方：

![k6 的每个 VU 是一个闭环：发请求 → 等响应 → 执行 sleep → 立刻进入下一轮迭代；去掉 sleep 就等于让循环没有间隙。](/images/posts/grafana/138-load-testing-restful-apis/01-vu-loop.svg)

> 💡 **译注**：`sleep` 在这里不是「让测试更慢」的妥协，而是对真实用户行为的建模——真实用户拿到响应后会阅读、点击、思考，不会零间隔地连发请求。没有 think time 的压测测出来的不是系统的服务能力，而是「把所有 VU 变成无限并发的攻击器」时的崩溃点。这也是为什么加了 `sleep(1)` 之后成功率反而飙升：不是系统变快了，而是负载回到了它本来能承受的量级。

## 执行 POST 请求

我们的系统还有另一个 endpoint `v3/organizations`，它允许 POST 请求，用于创建新的 Organization 实体。我们想对这个 endpoint 跑性能测试。

```
import http from "k6/http";
import { check, sleep } from "k6";
import { Rate } from "k6/metrics";

export const errorRate = new Rate("errors");

export default function () {
	const url = "http://api.dev.loadimpact.com/v3/organizations";
	const params = {
		headers: {
			Authorization: "Token ffc62b27db68502eebc6e90b7c1476d29c581f4d",
			"Content-Type": "application/json",
		},
	};

	const data = JSON.stringify({
		name: `Organization Name ${__VU}: ${__ITER}`,
	});
	check(http.post(url, data, params), {
		"status is 201": (r) => r.status == 201,
	}) || errorRate.add(1);

	sleep(1);
}
```

这里要注意几点：

1. 我们把 `http.get` 换成了 `http.post`。k6 支持一整组 HTTP 方法，可以看[这里](https://grafana.com/docs/k6/latest/javascript-api/k6-http/?pg=load-testing-restful-apis&plcmt=in-text)。
2. 我们现在期望 201 状态码，这在创建资源的 endpoint 上很常见。
3. 我们引入了两个魔法变量 **VU 和 ITER**。我们用它们为 POST 数据生成唯一的动态数据。关于它们的更多内容看[这里](https://grafana.com/docs/k6/latest/using-k6/execution-context-variables/?pg=load-testing-restful-apis&plcmt=in-text)。

有了前几次测试的经验，我们决定跑脚本时保持相同的 VU 和 sleep 值：

```
k6 run -d 30s -u 20 ./script.js
```

这产生了如下结果：

![POST endpoint 的测试结果](https://a-us.storyblok.com/f/1022730/fb4ef26ed9/load-test-results-post.png)

从上面的结果可以看到，我们成功服务了所有 POST 请求。我们也注意到响应时延上升了，而 30 秒测试时长内能处理的总请求数下降了。不过这是意料之中的，因为写数据库总是比读数据库慢。

## 把一切合到一起

现在我们可以创建一个同时测试两个 endpoint 的脚本，同时为它们各自提供独立的基线性能[阈值](https://grafana.com/docs/k6/latest/using-k6/thresholds/?pg=load-testing-restful-apis&plcmt=in-text)。

```
import http from "k6/http";
import { check, sleep } from "k6";
import { Trend, Rate } from "k6/metrics";

const listErrorRate = new Rate("List Users errors");
const createErrorRate = new Rate("Create Organization errors");
const ListTrend = new Trend("List Users");
const CreateTrend = new Trend("Create Organization");

export const options = {
	thresholds: {
		"List Users": ["p(95)<500"],
		"Create Organization": ["p(95)<800"],
	},
};

export default function () {
	const urlUsers = "http://api.dev.loadimpact.com/v3/users";
	const urlOrgs = "http://api.dev.loadimpact.com/v3/organizations";
	const params = {
		headers: {
			Authorization: "Token ffc62b27db68502eebc6e90b7c1476d29c581f4d",
			"Content-Type": "application/json",
		},
	};

	// Data for the POST request
	const createOrgData = JSON.stringify({
		name: `Organization Name ${__VU}: ${__ITER}`,
	});
	const requests = {
		"List Users": {
			method: "GET",
			url: urlUsers,
			params: params,
		},
		"Create Organization": {
			method: "POST",
			url: urlOrgs,
			params: params,
			body: createOrgData,
		},
	};

	const responses = http.batch(requests);
	const listResp = responses["List Users"];
	const createResp = responses["Create Organization"];

	check(listResp, {
		"status is 200": (r) => r.status === 200,
	}) || listErrorRate.add(1);

	ListTrend.add(listResp.timings.duration);

	check(createResp, {
		"status is 201": (r) => r.status === 201,
	}) || createErrorRate.add(1);

	CreateTrend.add(createResp.timings.duration);

	sleep(1);
}
```

在上面的例子里我们注意到：

1. 我们为每个 endpoint 创建了独立的 rate 和 trend。
2. 我们通过 `options` 变量定义了自定义阈值。我们把阈值放宽了一些，因为不想太贴近系统的极限——GET（Users）的第 95 百分位小于 500ms，POST（Organizations）小于 800ms。
3. 我们引入了 [batch()](https://grafana.com/docs/k6/latest/javascript-api/k6-http/batch/?pg=load-testing-restful-apis&plcmt=in-text) 调用，它让我们能并行执行多种类型的请求。

因为我们对系统施加了更多并发负载，我们也决定把 VU 数量降到 15：

```
k6 run -d 30s -u 15 ./script.js
```

结果如下：

![两个 endpoint 的合并测试结果](https://a-us.storyblok.com/f/1022730/b13b5ac444/load-test-results-both-endpoints.png)

我们看到所有请求都被成功处理。此外我们现在多了 2 个 rate（“Create Organization” 和 “List Users”），并带有关于其阈值状态的直观标识。具体来说，Create Organization 通过了，但 List Users 失败，因为 500ms 的 p(95) 阈值被突破了。

下一步合乎逻辑的动作是针对那个失败的阈值采取行动。我们是应该提高阈值，还是应该让 API 代码更高效？无论如何，现在我们至少拥有了把负载测试集成进工作流所需的全部工具和知识。你可以继续阅读我们的一些 CI/CD [集成](https://grafana.com/docs/k6/latest/misc/integrations/?pg=load-testing-restful-apis&plcmt=in-text#continuous-integration-and-continuous-delivery)指南来延伸这条路。

## 总结

- 每个 endpoint 必须独立测、独立设阈值：GET 与 POST 在同一台机器上、同样 VU 下表现完全不同，合并压测时各自的 p(95) 阈值不可互换。
- 「成功率低」先别急着调超时：本例中根因是没有 think time 导致 VU 空转，`sleep` 才是解药；先放大超时只会掩盖真实瓶颈。
- 阈值应当留出余量而不是贴着实测值：作者把基线 283.43ms 的 GET 阈值设为 500ms、POST 设为 800ms，这样阈值告警意味着「明显退化」而不是「正常抖动」。
- `http.batch()` 的并行语义会改变被测系统承受的压力形态，同样的 VU 数下合并测试比单测更重，必须相应下调 VU。
- 阈值的两种应对（放宽阈值 vs 优化代码）没有标准答案，但如果阈值宽松到永远不触发，它就不再是质量门禁，只是装饰。
