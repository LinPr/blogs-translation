# 通过负载测试脚本学 JavaScript

> 原文标题：Learning JavaScript through load test scripts
> 原文链接：https://grafana.com/blog/learning-javascript-through-load-test-scripts/
> 发布日期：2022-08-18

---

## 核心要点

- k6 的负载测试脚本是**纯 JavaScript**，但只用到了语言的一小片：模块导入、`export default`、`options` 对象、数组遍历和字符串模板，完全没有类、异步等复杂特性。
- k6 选项有**四层来源且后覆盖前**：内置默认值 → 脚本 `options` → 环境变量（`K6_VUS` 等）→ CLI flag（`--vus` 等）。
- `stages` 里两行「看起来重复」的配置并不重复：第一行把 VU 拉**升到**目标值，第二行把 VU **保持**在该值，这是 ramp 与 plateau 的区别。
- 自定义指标用 `Gauge`/`Trend` 等构造器，再用 `k6/metrics` 里的 `add()` 写值；作者用「接收时间减发送时间」做了一个 `rec_send_differential` trend，并对它的 p99 设阈值。
- 最容易踩的坑是**模块化时忘了返回或忘了导入**：`handleSummary(data)` 里调用辅助函数必须写 `return`，辅助文件里必须自己 `import http`。
- 结论偏「学习法」：单一指标数据集里的 p 值毫无意义、重构容易变成拖延、文档示例太通则帮不到初学者——这三点是作者做完全部 8 个练习后最想留下的。

## 导读

Grafana 的技术写作者 Matt Dodson 用一周时间、8 个递进练习，从「没写过一行 JavaScript」做到能写 k6 负载测试脚本，然后把这 8 个练习和自己的解法原样公开，包括那些让他卡住的错误。它的价值有两层：想上手 k6 的人可以直接拿这 8 个练习当阶梯（每个都附了官方文档链接和可运行的代码）；而写技术文档的人会看到另一种视角——一个熟悉文档但不熟悉代码的人，究竟会在哪些地方卡住。文中的实操细节值得单独拎出来：`stages` 那两行看起来重复的配置其实是「爬坡 + 保持」、动态 URL 必须显式设置 `name` tag 否则维度会爆、以及 `handleSummary` 里漏写 `return` 导致汇总文件不生成的坑。

---

*本文最初发表于 [k6.io](https://k6.io/)，作者 Matt Dodson。Grafana Labs 于 2021 年收购了 k6。*

如果你在看这个网站，大概已经知道 Grafana k6 是什么了。但还是重申一下要点：

- k6 是一个负载测试应用。
- k6 的负载测试脚本是用纯 JavaScript 写的。

五个月前我开始做这份工作时，就知道自己有不少功课要补：我当时几乎不懂负载测试是什么意思，也从没写过一行 JavaScript。

说真的，我所谓的「职业编程经验」，顶峰不过是几行 shell 命令。

幸运的是，k6 团队给了我一系列练习来快速上手。这篇文章里，我把他们给我的 8 个练习过一遍，并展示我的解法（我不保证优雅）。

除了帮我学 k6 和 JavaScript（JS），这组练习还让我有机会以开发者的眼睛去体验 k6 文档。最后一节，我会花点时间聊聊我在「学习这件事」上学到了什么。

## 学 k6 和 JavaScript

从文档、社区讨论和与工程师的交流里，我对 k6 的能力已经有了不错的了解。但我写不出任何测试逻辑，因为我不会写 JavaScript。你可能处在相反的位置——也许你会写 JavaScript，但不知道怎么用 k6 的 API。

如果你想自己做一遍 k6 练习，我把我的解法放在了可折叠的段落里。

### 必要的准备

你应该可以直接复制粘贴这些解法，并在自己的机器上跑起来。所有请求都发往 k6 的测试服务器，你想压多重都行。要复现这些解法，你需要：

- [安装好 k6](https://k6.io/docs/getting-started/installation/)
- 一个会用命令行、会写文件的人类
- （可选）一个 k6 Cloud 账号，用来可视化结果
- （可选）安装 `jq`，用来过滤一些 JSON 文件

我用的 k6 版本是 v0.39.0，也是写作时的最新版本。

### 我是怎么训练的

如我所说，我没有任何真正的编程经验。下面是我用来上手的方式：

- 看 [Jonas Schmedtmann 的 Udemy 课程](https://www.udemy.com/course/the-complete-javascript-course/)
- 反复读 *[Eloquent JavaScript](https://eloquentjavascript.net/)* 的头几章（有些东西开始进脑子了）
- 读非常棒的 [javascript.info](https://javascript.info/) 和非常棒的 [MDN JS 文档](https://developer.mozilla.org/en-US/docs/Web/javascript)
- 大量阅读并编辑 k6 文档（也写了一点点）

我确实有和程序员交流、面向程序员受众写作的经验。也就是说我多少有些理论知识，只是实践经验约等于~~零~~`null`。

## 练习与解法

这些练习大体上是层层递进的。我尽量做到最小化但不至于太琐碎。直接照抄文档里的示例跑一遍没什么意思。我想写的脚本，是那种我*自认为*接近真实世界用法的东西。

我也会尽量为某些关键特性补一点背景。

### 基础脚本

基础脚本我用的是 [Running k6](https://grafana.com/docs/k6/next/get-started/running-k6/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text) 文档里的示例。它没什么好说的：

1. 它导入运行脚本逻辑所需的模块——在这个例子里，需要发 HTTP 请求、以及模拟用户停顿。
2. `default` 函数是脚本主体——在这个例子里，一个虚拟用户发一个 GET 请求，然后睡一秒。

```javascript
import http from "k6/http";
import { sleep } from "k6";

export default function () {
	http.get("https://test.k6.io");
	sleep(1);
}
```

虽然我之后改了几次逻辑和目标 URI，但这个最小脚本是地基。

### 练习 1：覆盖选项

**目标**：搞懂配置 k6 选项的不同方式

**文档**：[k6 Options](https://k6.io/docs/using-k6/k6-options/)

这是个很好的热身。我本来就了解 k6 选项的查找顺序，因为我一直在改那张图。（我始终决定不了该怎么表示优先级：用等号运算符？用箭头？还是用某种横竖排布？）

下图把四层来源排成一条线索——越往右，优先级越高：

![k6 选项的覆盖链：脚本里的 options 覆盖内置默认值，环境变量覆盖脚本，命令行 flag 又覆盖环境变量。](/images/posts/grafana/990-learning-javascript-through-load-test-scripts/01-option-precedence.svg)

#### 用基础脚本看看默认的 VU、duration 和 iterations

基础脚本是一个虚拟用户（VU）把 `default` 函数跑一次迭代：

```bash
k6 run script.js
```

#### 在脚本导出的 options 里覆盖默认值

现在可以在脚本里用 `options` 对象加选项了。

*解法：脚本内的 options*

```javascript
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	vus: 2,
	iterations: 2,
	duration: "10s",
};

export default function () {
	http.get("https://test.k6.io");
	sleep(1);
}
```

```bash
k6 run options/script.js
```

#### 用环境变量覆盖它们

这个脚本仍然导出 options，但环境变量会覆盖它们。

*解法：用环境变量设置选项*

```bash
K6_ITERATIONS=3 K6_DURATION="20s" K6_VUS=3 k6 run options/options.js
```

#### 用命令行 flag 覆盖它们

我特意保留环境变量，以强调这个练习里「覆盖」的部分。

*解法：用 CLI flag 设置选项*

```bash
K6_ITERATIONS=3 K6_DURATION="20s" K6_VUS=3 \ # flag 会覆盖这些
k6 run --vus 4 --duration "30s" --iterations "4" options/options.js
```

### 练习 2：用 stages 跑测试

**目标**：理解 stages 这个快捷方式。

**文档**：[The stages option](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text#stages)

*Stages* 是 k6 的一个选项，可以把 VU 吞吐量逐步拉高再拉低。

我依然追求最小可用示例：

*解法：带 stages 的测试*

```javascript
import http from "k6/http";
import { sleep } from "k6";

export const options = {
	stages: [
		{ duration: "10s", target: 10 },
		{ duration: "10s", target: 10 },
		{ duration: "10s", target: 20 },
		{ duration: "20s", target: 20 },
		{ duration: "10s", target: 0 },
	],
};

export default function () {
	http.get("https://test.k6.io");
	sleep(1);
}
```

一开始，看到相邻两行是完全一样的对象，我觉得很奇怪：

```javascript
{ duration: "10s", target: 10 },
{ duration: "10s", target: 10 },
```

但这种重复其实不是重复：第一行是在 10 秒内把 VU 拉**升到**目标值 `10`；第二行是在接下来 10 秒里把 VU **保持**在这个水平。

> 💡 **译注**：为什么 k6 非要把「爬坡」和「保持」拆成两个 stage，而不是给每个 stage 一个「是否 ramp」的开关？因为 `stages` 本质是一串**线性分段**：每个元素描述「从当前的 VU 数出发，在 duration 内线性变到 target」。于是 `target` 与上一段相同的阶段自然就退化成保持（斜率 0），不需要额外语义。这个设计的好处是 VU 曲线永远是分段线性的、可精确推算，负载模型也就能被复现和审查；代价是像「阶跃到 100 VU」这种形状得用很短的 duration 来近似。理解了这点，`{duration:"10s", target:10}` 写两遍就不再奇怪了。

我想它是跑通了，但我不确定该怎么验证。可视化应该能确认这个爬坡结构……

#### 在云上跑同一个测试，并把爬坡画出来

总体而言，我预期这种取值的 stages：

```javascript
stages: [
    { duration: "10s", target: 10 },
    { duration: "10s", target: 10 },
    { duration: "10s", target: 20 },
    { duration: "20s", target: 20 },
    { duration: "10s", target: 0 },
]
```

……对应的每秒请求数吞吐应该长这样：

```
               xxxxxxxxxxxxxxxxxxxxxxx
             xxx                     xx
           xxx                        xx
     xxxxxxx                           xx
   xx                                   xx
  xx                                     xx
xx                                        xx
```

那我们来看看：

```bash
k6 cloud stages.js
```

这个测试在云上的样子如下：

> 原文此处为 k6 Cloud 的结果截图，展示了 stages 的吞吐爬坡曲线。

### 练习 3：把时间序列指标输出为 JSON

**目标**：搞懂时间序列数据与测试结束报告的区别。

**文档**：[Results output](https://grafana.com/docs/k6/next/results-output/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text)

这个基本也是热身。测试结果可以是汇总统计，也可以是所有已生成指标的完整时间序列。要拿到细粒度的时间序列，用 `--out` 选项。

> 原文此处为 k6 文档里 **JSON metrics** 标签页的截图，用来展示指标长什么样（样本很小）。

我在下面加了一些迭代，因为单个数据点实在算不上时间*序列*。

```bash
k6 run --out json=metrics.json --vus 15 --iterations 15 script.js
```

```json
{
  "type": "Metric",
  "data": {
    "name": "checks",
    "type": "rate",
    "contains": "default",
    "tainted": null,
    "thresholds": [],
    "submetrics": null
  },
  "metric": "checks"
}
{
  "type": "Point",
  "data": {
    "time": "2022-08-02T15:45:01.815689212-03:00",
    "value": 1,
    "tags": {
      "group": "",
      "scenario": "default",
      "check": "is status 201"
    }
  },
  "metric": "checks"
}
```

测试会产生大量指标！在 JSON 数据里，每个请求都会为每个指标生成一个 `point` 对象，其中带着时间戳和耗时数值。

### 练习 4：使用 HTTP API

目标：更熟悉 HTTP API。

文档：[HTTP requests](https://grafana.com/docs/k6/latest/using-k6/http-requests/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text)、[HTTP API](https://grafana.com/docs/k6/latest/javascript-api/k6-http/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text)、[Tags and groups](https://grafana.com/docs/k6/latest/using-k6/tags-and-groups/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text)

从这个练习和后面大部分练习开始，我把目标 URL 换成了 `https://test-api.k6.io`——一个演示用的 REST API，可以查看、创建和删除 JSON 表示的鳄鱼。

首先我需要发多个请求。我知道我完全可以只加两个 URL，但我觉得遍历所有返回的鳄鱼更有意思。试错了一阵之后，我写成了这样：

```javascript
import http from "k6/http";

export default function () {
	const response = http.get("https://test-api.k6.io/public/crocodiles/");
	const crocs = JSON.parse(response.body);
	crocs.forEach((croc) => {
		http.get(`https://test-api.k6.io/public/crocodiles/${croc["id"]}/`);
	});
}
```

> **注意**：结尾的斜杠能省掉一次重定向，这让测试时间稍微短一点。这不是我自己发现的。我把以为找到的「bug」得意地展示给一位开发者之后，他告诉了我原因。

#### 给特定请求打标签，并在 k6 Cloud 上过滤

奇偶标签看起来像个噱头。

*解法：按奇偶给鳄鱼打标签*

```javascript
import http from "k6/http";

export default function () {
	const response = http.get("https://test-api.k6.io/public/crocodiles");
	const crocs = JSON.parse(response.body);
	crocs.forEach((croc) => {
		if (croc.id % 2 === 0) {
			http.get(`https://test-api.k6.io/public/crocodiles/${croc["id"]}`, {
				tags: { my_tag: "even" },
			});
		} else {
			http.get(`https://test-api.k6.io/public/crocodiles/${croc["id"]}`, {
				tags: {
					my_tag: "odd",
				},
			});
		}
	});
}
```

但没关系，它确实跑通了。借助 tags，用户可以把结果过滤到自定义的子集。这里我用 `jq` 只取打了 even 标签的鳄鱼结果。

```bash
k6 run --out json=tagged_crocs.json api/tags.js
jq 'select(.data.tags.my_tag=="even")' < tagged_crocs.json
```

```json
{
  "type": "Point",
  "data": {
    "time": "2022-08-03T17:44:58.38891592-03:00",
    "value": 1,
    "tags": {
      "tls_version": "tls1.3",
      "group": "",
      "my_tag": "even",
      "name": "https://test-api.k6.io/public/crocodiles/2",
      "status": "301",
      "proto": "HTTP/1.1",
      "expected_response": "true",
      "scenario": "default",
      "url": "https://test-api.k6.io/public/crocodiles/2",
      "method": "GET"
    }
  },
  "metric": "http_reqs"
}
{
  "type": "Point",
  "data": {
    "time": "2022-08-03T17:44:58.38891592-03:00",
    "value": 204.004645,
    "tags": {
      "method": "GET",
      "status": "301",
      "proto": "HTTP/1.1",
      "expected_response": "true",
      "scenario": "default",
      "url": "https://test-api.k6.io/public/crocodiles/2",
      "name": "https://test-api.k6.io/public/crocodiles/2",
      "tls_version": "tls1.3",
      "group": "",
      "my_tag": "even"
    }
  }
}
```

#### **给动态 URL 分组，并在 k6 Cloud 上可视化测试结果**

默认情况下，每个被请求的 URL 都会有自己的 tag。遇到动态 URL 时，这会变成一团乱麻。

在鳄鱼对象里，只有 `sex` 属性是有重复值的。它看起来很适合拿来当 name。

*解法：把动态 URL 分组*

```javascript
import http from "k6/http";
import { sleep } from "k6";

export default function () {
	const response = http.get("https://test-api.k6.io/public/crocodiles", {
		tags: { name: "All crocs" },
	});
	const crocs = JSON.parse(response.body);
	crocs.forEach((croc) => {
		http.get(`https://test-api.k6.io/public/crocodiles/${croc["id"]}`, {
			tags: { name: `${croc["sex"]}` },
		});
	});
}
```

```bash
k6 run --out json=grouped_crocs.json api/grouped.js
```

现在，在云上跑一遍：

```bash
k6 cloud api/grouped.js
```

> 原文此处为 k6 Cloud 的截图，展示按 `sex` 分组后各 URL 组的表现。

### 练习 5：设置自定义指标

**目标**：更熟悉自定义指标。

**文档**：[k6 metrics](https://grafana.com/docs/k6/latest/using-k6/metrics/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text)

这一次我得扎进文档里。我想不出什么是指标的好选择，也不知道该从哪里找数据来造指标。

我看示例时注意到一个 `timings` 对象，就以为这些 `timings` 是 JavaScript 内置的，像 `forEach` 一样（现在隔着几周回头看，我能笑自己当时有多天真）。

然后我发现 k6 有一个 [`Response`](https://k6.io/docs/javascript-api/k6-http/response/) 模块，k6 用它的数据来生成指标。我当时还想，为什么指标那一页不提这件事？接着我注意到，就在我盯着的那一页的表格里，有一段被截断的 Response 对象引用。这张表我至少滚过去十次，而那页并不长。

我本该为此不好意思，但我更想问：我能不能把文档写得更清楚？像大多数人一样，我在页面上上下下地扫，找自己要的东西。一份好的文档应该尊重这一点——*人们很少整页读*。

#### **创建一两种自定义指标（Counter、Gauge、Trend、Rate）**

我决定做两个指标：

- 一个 gauge，用来保存最大值
- 一个 trend，用来算 p99 值

gauge 不难，但让我花很久的是做出一个不那么琐碎的 trend 指标。最后我想到的主意是取「接收时间」与「发送时间」的差值。也许这仍然很幼稚，但我认为它能用（意思是：不报错，也不会输出明显是垃圾的数据）。

*解法：自定义 gauge 和 trend 指标*

```javascript
import http from "k6/http";
import { sleep } from "k6";
import { Gauge, Trend } from "k6/metrics";

const bodySize = new Gauge("body_size");
const recMinusSend = new Trend("rec_send_differential");

export const options = {
	thresholds: {
		rec_send_differential: ["p(99.9)<1500"],
	},
};

export default function () {
	let response = http.get("https://test-api.k6.io/public/crocodiles", {
		tags: { name: "All crocs" },
	});
	const crocs = JSON.parse(response.body);
	gaugeSize(crocs.length);
	timingsDuration(response);

	crocs.forEach((croc) => {
		response = http.get(
			`https://test-api.k6.io/public/crocodiles/${croc["id"]}`,
			{
				tags: { name: `${croc["sex"]}` },
			}
		);

		const crocLength = JSON.parse(response.body.length);
		gaugeSize(crocLength);
		timingsDuration(response);
	});
}

export function gaugeSize(len) {
	bodySize.add(len);
}

export function timingsDuration(res) {
	recMinusSend.add(res.timings.receiving - res.timings.sending);
}
```

> 注意：从这里开始，我对自己的代码开始感到不好意思。改 `response` 对象让我不太舒服，而且我应该把 URL 设成变量；我给「耗时」起了三个不同的名字，没有一个是合适的。

#### **在控制台和 Cloud 上看结果**

**控制台上的结果：**

找 `rec_send_differential`：

```bash
k6 run --iterations 20 metrics/trend.js
```

```
running (01m15.5s), 0/1 VUs, 20 complete and 0 interrupted iterations
default ✓ [======================================] 1 VUs  01m15.5s/10m0s  20/20 shared iters

     body_size......................: 80     min=8      max=84
     data_received..................: 129 kB 1.7 kB/s
     data_sent......................: 55 kB  723 B/s
     http_req_blocked...............: avg=4.68ms   min=1.95µs    med=8.29µs   max=501.54ms p(90)=13.34µs  p(95)=16.16µs
     http_req_connecting............: avg=2.22ms   min=0s        med=0s       max=237.32ms p(90)=0s       p(95)=0s
     http_req_duration..............: avg=204.83ms min=169.09ms  med=204.31ms max=308.28ms p(90)=222.6ms  p(95)=249.09ms
       { expected_response:true }...: avg=204.83ms min=169.09ms  med=204.31ms max=308.28ms p(90)=222.6ms  p(95)=249.09ms
     http_req_failed................: 0.00%  ✓ 0        ✗ 360
     http_req_receiving.............: avg=132.43µs min=42.22µs   med=137.35µs max=458.75µs p(90)=188.43µs p(95)=216.65µs
     http_req_sending...............: avg=39.48µs  min=10.59µs   med=42.3µs   max=146.95µs p(90)=56.4µs   p(95)=64.13µs
     http_req_tls_handshaking.......: avg=2.42ms   min=0s        med=0s       max=261.71ms p(90)=0s       p(95)=0s
     http_req_waiting...............: avg=204.66ms min=169ms     med=204.15ms max=308.05ms p(90)=222.48ms p(95)=248.94ms
     http_reqs......................: 360    4.767042/s
     iteration_duration.............: avg=3.77s    min=3.56s     med=3.68s    max=4.34s    p(90)=4.09s    p(95)=4.1s
     iterations.....................: 20     0.264836/s
     rec_send_differential..........: avg=0.099752 min=-0.002987 med=0.102304 max=0.258276 p(90)=0.162797 p(95)=0.18427
```

**云上的结果：**

这里我把迭代数调大了，让图上出现更明显的数据点。

```bash
k6 cloud --iterations 200 metrics/trend.js
```

聚合数据的方式有很多种，这张图比较的是该指标的 p99 值。

> 原文此处为 k6 Cloud 的折线图，对比 `rec_send_differential` 的 p99 随时间变化。

#### **给自定义指标的 p99 定义阈值**

验证一次通过与一次失败。

阈值基于指标为测试设定通过/失败条件。我看到两种让阈值失败的方式：

- 一直压系统，直到它垮掉
- 拿一个不切实际的高标准去要求系统

*解法：99.9% 的请求必须只有极微小的差值*

```javascript
import { Trend } from "k6/metrics";

const recMinusSend = new Trend("rec_send_differential");

export const options = {
	thresholds: {
		rec_send_differential: ["p(99.9)<2"],
	},
};
```

### 练习 6：改造 k6 报告

**目标**：熟悉 k6 里的统计与报告。

**文档**：[End-of-test-summary](https://grafana.com/docs/k6/next/results-output/end-of-test/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text)、[Summary-trend stats option](https://grafana.com/docs/k6/latest/using-k6/k6-options/reference/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text#summary-trend-stats)

#### 用 `SummaryTimeUnit` 和 `SummaryTrendStats` 改变汇总输出

我之前不知道有这两个选项，但它们确实能方便地调整测试结果的精度。同样，我要加迭代数和 VU，因为单值数据集里的 p 值几乎可以说是「没有意义」的。

*解法：单位改成秒，p 值更精确*

```bash
k6 run --summary-time-unit "s" script.js
k6 run --iterations --vus 10 --summary-trend-stats="p(99),p(99.9)" script.js
```

#### **使用 handleSummary，并把汇总写到本地 JSON 文件**

`handleSummary()` 函数用于生成自定义的测试结束统计报告。这个我一直很怕，因为我第一次在文档里读到 `handleSummary()` 时就被绕晕了（我还为此提了一个 issue）。

我理论上知道 `handleSummary()` 处理的是结果输出，但我搞不清该从哪里下手。

不过，在我试过文档里的示例之后，我意识到这并不难。这个函数「自带」一个变量 `data`，它代表 JSON 形式的汇总报告。但如果不做实验，读者不可能做出自定义汇总。文档在这里确实有缺口。

我的 `handleSummary()` 报告写过头了。作为一个技术写作者，自动结构化文档这个想法对我很有吸引力。我不知道这是否是生成 HTML 模板的合适方式。但它能跑。

*解法：自定义 HTML 报告*

如果你想试，先在跑测试的目录里打开生成的 `summary.html` 文件夹。

```javascript
import http from "k6/http";

const threshRate = "rate<0.01";
const threshDuration = "p(99.9)<2000";
export const options = {
	thresholds: {
		http_req_failed: [threshRate],
		http_req_duration: [threshDuration],
	},
	summaryTrendStats: ["count", "p(95)", "p(99)", "p(99.9)"],
};

export default function () {
	const response = http.get("https://test-api.k6.io/public/crocodiles", {
		tags: { name: "All crocs" },
	});
	const crocs = JSON.parse(response.body);
	crocs.forEach((croc) => {
		http.get(`https://test-api.k6.io/public/crocodiles/${croc["id"]}`, {
			tags: { name: `${croc["sex"]}` },
		});
	});
}

//
export function handleSummary(data) {
	// Style HTML
	const css =
		"https://cdn.jsdelivr.net/gh/kimeiga/bahunya/dist/bahunya.min.css";
	const failPic = `<figure>
<img src=\"https://upload.wikimedia.org/wikipedia/commons/thumb/5/53/Obst%C3%A1culos.png/640px-Obst%C3%A1culos.png\"
  alt=\"Failed test\" style=\"width:25%\">
  <figcaption>Thresholds failed!</figcaption>
  </figure>`;

	const successPic = `<figure>
  <img src=\"https://upload.wikimedia.org/wikipedia/commons/thumb/7/79/Success_%281923%2C_by_Ralph_Ince%29.jpg/640px-Success_%281923%2C_by_Ralph_Ince%29.jpg\"
  alt=\"Passed test\" style=\"width:50%\">
  <figcaption>Thresholds succeeded!</figcaption>
  </figure>`;

	// Define metrics

	const requests = data.metrics.http_reqs.values.count;
	const trendOptions = data.options.summaryTrendStats;
	const passes = data.metrics.http_req_failed.values.fails;
	const duration = data.metrics.http_req_duration.values;

	// Build table of duration values

	let metricsTable = "<table>";
	trendOptions.forEach((trend) => {
		metricsTable += `<tr><td>${trend}</td><td>${duration[trend]}</td></tr>`;
	});
	metricsTable += "</table>";
	const passThreshold = data.metrics.http_req_failed.thresholds[threshRate];
	const durationThreshold =
		data.metrics.http_req_duration.thresholds[threshDuration];

	// Build HTML
	const html = `<!DOCTYPE html> <html lang="en"> <head> <meta charset="utf-8">
<title>Test results</title><link rel="stylesheet" href="${css}"></head>
<body><h1>Test results</h1>
<p>${(passThreshold.ok === true) & (durationThreshold.ok === true) ? successPic : failPic}</p>
<h2>Thresholds</h2>
<table>
<tr><th>Threshold</th><th>Status</th></tr>
<tr><td>${threshRate}</td><td>${passThreshold.ok}</td></tr>
<tr><td>${threshDuration}</td><td>${durationThreshold.ok}</td></tr>
</table>
<h2>Request summary</h2>
<p>This test had ${requests} requests</p>
<p>${passes} out of ${requests}</p>
<p><b>${(passes / requests) * 100} percent</b> of requests passed!
<h2>Duration</h2>
${metricsTable}
</body>`;

	console.log("Preparing summary at summary.html");
	return {
		"summary.html": html,
	};
}
```

> **我觉得这段代码很差。**
>
> 我很确定应该用 `this` 来让引用对象的方式更通用。但我已经在这个模板上花了不合理的时间，所以就先这样。

### 练习 7：模块化脚本

**目标**：把你的测试模块化。

**文档**：[Modules](https://grafana.com/docs/k6/latest/using-k6/modules/?pg=learning-javascript-through-load-test-scripts&plcmt=in-text)

#### 把部分逻辑搬到测试脚本内的 JS 函数里

我在做指标时就已经这么做了。

*解法：调用一个负责写入指标值的函数*

```javascript
import { Gauge } from "k6/metrics";

const bodySize = new Gauge("body_size");
export default function () {
	const res = "";
	gaugeSize(res.length);
}

export function gaugeSize(len) {
	bodySize.add(len);
}
```

#### 把函数搬到单独文件里的本地模块

我马上就看出这种做法的好处：把每块逻辑抽成独立函数，然后自由组合脚本。

*解法：模块——先列出所有鳄鱼，再逐个获取*

```javascript
import http from "k6/http";
import { allEach } from "./all-each.js";

export default function () {
	allEach();
}
```

这段代码一开始跑不起来，因为我没有在辅助函数里导入 `http` 模块。回头看很合理：调用模块的是辅助逻辑。

```javascript
import http from "k6/http";

export function allEach() {
	const response = http.get("https://test-api.k6.io/public/crocodiles", {
		tags: { name: "All crocs" },
	});
	const crocs = JSON.parse(response.body);
	crocs.forEach((croc) => {
		http.get(`https://test-api.k6.io/public/crocodiles/${croc["id"]}`, {
			tags: { name: `${croc["sex"]}` },
		});
	});
}
```

#### 用更多函数扩展你的模块

我觉得 `handleSummary` 这么长，最适合拿来导入。我新建了一个叫 `htmlSummary()` 的函数，然后在主脚本的 `handleSummary()` 里调用它。

我不明白为什么跑不通。最后一位热心的开发者帮了我：要返回数据，就得写 `return`。

*Diff：迟到的 return*

```diff
- export function handleSummary(data) {
-  htmlSummary(data);
+ export function handleSummary(data) {
+    return htmlSummary(data);
```

#### 从 JSLIB 导入远程模块并在脚本里使用

Jslib 是一组给 k6 用的工具函数。

我决定写一段新逻辑来创建一个随机用户。

我成功生成了随机数据，但在 `http` 模块的 POST 方法上折腾掉了大量时间。最后我改用 `httpx` 模块，就跑通了。

*解法：用 POST 请求创建一个随机用户*

```javascript
import { Httpx } from "https://jslib.k6.io/httpx/0.0.4/index.js";
import { check } from "k6";
import {
	randomIntBetween,
	randomString,
} from "https://jslib.k6.io/k6-utils/1.2.0/index.js";

export default function () {
	const session = new Httpx({
		baseURL: "https://test-api.k6.io",
		timeout: 20000, // 20s timeout.
	});
	const res = session.post(`/user/register/`, {
		username: randomString(8),
		first_name: "J",
		last_name: "Doe",
		email: `J${randomIntBetween(1, 10)}@example.com`,
		password: "1234",
	});
	console.log(res);
	check(res, {
		"is status 201": (r) => r.status === 201,
	});
}
```

这绝对是文档需要改进的地方：「实验性」的 `httpx` 模块被用于文档里到处出现的 POST 示例，而「原味」的 `http` 模块反而用得少。要么给 `http` 模块补更多示例文档，要么就把 `httpx` 的方法认定为稳定并推荐使用。

### 练习 8：打印执行上下文变量

**目标**：理解执行上下文变量。

**文档**：[Execution context variables](https://k6.io/docs/using-k6/execution-context-variables/)、[Cloud tests from the CLI](https://k6.io/docs/cloud/creating-and-running-a-test/cloud-tests-from-the-cli/)

- 把变量打印到控制台
- 在分布到多地的云测试中把它们全部打印出来
- 打印所有 Cloud Environment 变量

最后这一项，分别展示不同的日志太啰嗦了。不如写一个函数一次全打出来？

*解法：一个打印所有执行变量的测试脚本*

因为这个测试用到了云执行变量，所以本地跑的话有些变量会是 `undefined`。

```javascript
import http from "k6/http";
import { sleep } from "k6";
import { Gauge, Trend } from "k6/metrics";
import { execReport } from "./execution-report.js";
const duration = new Trend("timings_duration");
import exec from "k6/execution";

export const options = {
	vus: 1,
	duration: "30s",
	ext: {
		loadimpact: {
			distribution: {
				ashburnDistribution: {
					loadZone: "amazon:us:ashburn",
					percent: 50,
				},
				dublinDistribution: {
					loadZone: "amazon:ie:dublin",
					percent: 50,
				},
			},
		},
	},
};

export default function () {
	const res = http.get("https://test-api.k6.io/");
	sleep(1);
	console.log(`

All info except abort.

// Cloud Environment variables

${__ENV.LI_LOAD_ZONE}
${__ENV.LI_INSTANCE_ID}
${__ENV.LI_DISTRIBUTION}

// Other variables

Instance info
-------------
Vus active: ${exec.instance.vusActive}
Iterations completed: ${exec.instance.iterationsCompleted}
Iterations interrupted:  ${exec.instance.iterationsInterrupted}
Iterations completed:  ${exec.instance.iterationsCompleted}
Iterations active:  ${exec.instance.vusActive}
Initialized vus:  ${exec.instance.vusInitialized}
Time passed from start of run(ms):  ${exec.instance.currentTestRunDuration}

Scenario info
-------------
Name of the running scenario: ${exec.scenario.name}
Executor type: ${exec.scenario.executor}
Scenario start timestamp: ${exec.scenario.startTime}
Percenatage complete: ${exec.scenario.progress}
Iteration in instance: ${exec.scenario.iterationInInstance}
Iteration in test: ${exec.scenario.iterationInTest}

Test info
---------
All test options: ${exec.test.options}

vu info
-------
Iteration id: ${exec.vu.iterationInInstance}
Iteration in scenario: ${exec.vu.iterationInScenario}
VU ID in instance: ${exec.vu.idInInstance}
VU ID in test: ${exec.vu.idInTest}
VU tags: ${exec.vu.tags}

`);
}
```

> **注意**：把这个 logger 抽成独立函数会让脚本更干净。但还是一样，我把它当模块导入后就打印不出数据。我怀疑问题又出在没有返回数据上。

## 我学到了什么（除了 JS）

练习是了解一个应用的好办法。在入职和培训里应该多用它。这个过程不仅让我对 k6 学到了不少，也让我体验了「学会使用 k6」这件事本身。

我比较特别的一点是：我读的文档远多于我写的代码。做这组练习时，我尽量留意自己是怎么在 k6 的信息环境里导航的，也尽量去想一个开发者在时间紧张的职业环境里会怎么体验这些文档。

下面是我希望自己能记住的几条。

### 关于写脚本的过程

假装当了一周性能工程师之后，我学到这些：

- 组合函数既容易又有趣。
- 调试一开始有趣，然后就变得非常枯燥。
- 写出像样的脚本需要大量摆弄和试错。
- 重构可能是拖延症。
- 在互联网上做事充满不确定性。

有几点我想展开：

#### 重构可能是拖延症

我开始发现自己在许多地方重复使用同样的函数和变量。起初我的冲动是把一切 DRY 掉。过了一阵我意识到，我花了大量时间在一件最终只是为了写一篇博客文章的事情上。

#### 在互联网上做事充满不确定性

关于互联网上各类工作的信息属于一个开放的群体。要深入搞懂一件事，你就得学会和另一件事打交道，而那件事又可能需要理解第三件事的行为，这个循环永远合不上。

如果去看 [HTML 活标准](https://html.spec.whatwg.org/multipage/)，我理论上可以把所有内容背下来。我大概可以拿到一份 HTML 文档的规范，光读文档就把它做出来。

但一旦我想把这份 HTML 通过互联网发出去，一大堆新问题就会冒出来：协议、API、网络的特殊之处等等。你不可能学到全都知道。唯一实用的途径，是通过经验和直接遭遇来认识那几十（几百？几百万？）个特殊之处。

举个例子，我遇到过尾斜杠导致重定向的问题。我确信这信息就在某处，我确信它广为人知，我甚至确信它被教过，但如果一个人在现实中没撞上它，怎么可能知道？谁会靠一套第一原理用演绎法推出来？互联网真的有第一原理吗？

有些人大概天生就适合网络编程。我不是。所以我需要去探索这个空间，把所有边界都摸一遍。

### 关于使用文档

我也发现了许多文档给我造成不必要摩擦的地方。

- *过于通用的示例帮不到初学者。*
- *步骤不应该有隐含步骤（除非受众确实应该已经知道）*。学习是非线性的。虽然我读过的 JavaScript 材料都还没讲到发 HTTP 请求，但我自以为挺清楚该怎么做，因为我花时间写过 REST API 的文档。然而 JS 里其他更基础的东西——比如返回值——却让我困惑了好几次。
- *好的文档能极大减少乏味*。不管你多资深都没用：当你接触一项新技术，你就是个新手。穿着开发者的鞋子走一英里（在开发者的椅子上坐一英里？），让我看清了补充一点背景和可用示例有多重要。示例具体时，解法来得容易；示例是碎片化或过于通用时，就要进入一段试错期。

### 关于学习的过程

虽然我在 JS 和 k6 上学到不少，但我也许学到了更多关于「学习体验」本身的东西。我希望这些认识能帮我写出更好的技术内容。

- *技能需要时间才能习得*。这组练习花了我很长时间。如果没有那门一步步带练的 Udemy 课程的全部练习，会花更久。
- *高层理解会低估必要的底层功夫*。我读网络、编程和操作系统的书已经很久（虽然大多很浅）。最近我还在大量阅读和观看 JavaScript 及其理论的材料，也把 k6 文档读得非常细——有些部分我大概比任何人都熟。看到练习题目时，我在屏幕前得意地想：这很简单。
  我知道在哪里找到所有信息。我对所需的编程逻辑有大致概念。如果你问我，我大概能给你一段听起来挺像样的文字概述，讲清每个解法。但一开始动手我就发现，实现需要大量我并不清楚的细节。而搞清这些细节，用掉了做解法的大部分时间。
- *技能的运用大量是直觉和隐性的*。好的设计原则只能带你走这么远。比如我知道 Unix 设计的好习惯是「只做一件事并做好」，但我要做的那一件事到底是什么？我怎么让它做好？
  类似地，我知道好的技术文档设计要从最重要的信息开始。我做没做到是一回事，但我在努力。然而我从没对自己把「我怎么设计一份文档」说出口。我只依赖直觉。我有原则，我相信它们，我用它们编辑文本，我有时事后拿它们给自己找理由，但在创作的那一刻，我忙着写，根本来不及想。
- *实践加深理解，更深的理解让实践更有意义*。每次练完之后再回去读 Eloquent JavaScript，我都发现自己懂得更多了。开始写脚本后，我开始记得去应用那些我在概念上已经理解的知识，比如封装和作用域。遗憾的是，文档传统上并不促进实践。运气好的话，有一份教程，然后就没了。
  文档应该做得更多，既促进实践也促进理解；而产品方应该花更多时间用课程和工作坊之类的材料来补充。（附注：这里有一个 [k6 工作坊](https://github.com/grafana/k6-learn)。）

### 还有一件小事……

最后，还有一条关于编程的重要人生经验：如果你去问那些帮助构建 JS 引擎的人，调试 JS 脚本会更容易。

确实，k6 的核心开发者并不是 Goja 的维护者。但其中有些人提交了大量 commit。我尽量不滥用他们的时间，不过我确实问了三个问题。这是很大的优势。

感谢所有帮过我的人！

---

## 总结

- **8 个练习的难度曲线是对的**：从覆盖选项、`stages`、JSON 输出，到 tags/groups、自定义指标、`handleSummary`、模块化、执行上下文变量，每一层只引入一个新概念，而且都能在本地用 `test-api.k6.io` 复现。
- **`stages` 的双行写法要理解成「爬坡 + 保持」**：`{duration:"10s", target:10}` 出现两次是 ramp 和 plateau，不是笔误；想验证形状就用 `k6 cloud` 看 RPS 曲线，或至少把 `--out json` 拉出来自己画。
- **动态 URL 一定要显式设置 `name` tag**：否则每个不同 URL 都会各成一个 tag，指标维度瞬间爆掉；作者用 `sex` 属性当 name 是随手之举，实际项目里应按路由模板聚合。
- **自定义指标的价值在于能挂阈值**：`Gauge` 存最大值、`Trend` 算分位，再配合 `thresholds: { metric: ["p(99.9)<1500"] }`，测试才有通过/失败语义——单值数据集上的 p 值仍然是没意义的。
- **模块化的两个高频坑**：辅助文件里要自己 `import` 它用到的模块；在 `handleSummary` 里调用辅助函数必须 `return` 它的返回值，否则汇总文件不会生成。
- **文档层面的三点建议**：示例要具体到可以直接跑、步骤不要含隐含前提、以及承认读者是扫读而非整页精读——这三点同样适用于写 Runbook 和内部 Wiki。
