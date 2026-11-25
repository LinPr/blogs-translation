# 用 Tempo、OpenTelemetry 和 Grafana Cloud 上手分布式追踪

> 原文标题：Intro to distributed tracing with Tempo, OpenTelemetry, and Grafana Cloud
> 原文链接：https://grafana.com/blog/intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/
> 发布日期：2021-09-24

---

## 核心要点

- 分布式追踪要解决的问题只有一个：微服务拆散之后，调用关系不再由控制流给出，必须靠随请求传递的元数据把 span 拼成一棵树。
- 一条 trace 由嵌套的 span 构成，`childOf` 指父 span；跨进程时靠 HTTP header 注入/提取 `SpanContext`（trace id + span id）保持链条不断。
- 单个 span 固定携带 7 类信息：操作名、起止时间戳、tags、events、父 span id、关联 span 的 links、`SpanContext`。
- 示例用 3 个 Node.js 微服务（kennels / inventory / dogs）+ NGINX 反代 + `otel/opentelemetry-collector:0.23.0`，Collector 以 `jaeger` receiver 收、`otlp` exporter 发到 Grafana Cloud Tempo。
- 不必一步到位：JavaScript、Go、Python、Java 都有成熟的自动插桩，先拿到每个服务的耗时就能定位性能问题，再逐步做手工埋点。

## 导读

很多人对「分布式追踪」的理解停在「能看调用链路」，但真正难的是搞明白一条 trace 是怎么被拼起来的、为什么它非得靠 header 传递。这篇教程从一个很朴素的问题出发——单体时代我们用断点和 stack trace 就够了，微服务之后为什么不行了——然后用一套能跑起来的 demo（3 个 Node.js 服务 + Collector + Grafana Cloud Tempo）把 span 的嵌套、上下文注入、导出链路完整走了一遍。读完你会知道 `childOf`、`SpanContext`、receiver/exporter 各自在链路里的位置，也会知道在存量项目里从哪儿下手最省力。

---

我职业生涯的大部分时间都在和各种形态的技术打交道，最近十年左右，我的重心主要放在构建、维护和运维健壮可靠的系统上。

这让我在自动故障检测、监控，以及更晚近的可观测性上投入了大量时间去研究、评估和落地不同的方案。

在正式开始之前，先问一句：什么是可观测性？可观测性是一种实践——面对一个不透明的系统，或系统中某个不透明的动作，通过它的输出去检视它、推理它。

举个例子，考虑一次用户交互：用户通过 orders API 下了一单。如果这次下单出了问题，我们能调试、排查到什么程度？我们能不能看到并跟随这次交互留下的 trace，能不能读日志，能不能分析指标去推断发生了什么？

在经典的单体应用里，这件事相当简单——至少在非生产环境里是这样，通常我们会把调试打开，挂上 debugger，甚至打上断点，想怎么单步就怎么单步。生产环境里就难多了，因为我们在发布供最终用户使用的软件时，很少（而且有充分理由）让调试保持开启。

虽然笨重，但对这些单体系统来说，这套方法相当管用。然而随着交付节奏加快，系统开始变得越来越分布化，以支撑这种新的工作方式——多个团队各自独立发布系统的不同部分。

## 单体 vs 分布式系统

先看一个单体系统处理请求的例子。它非常直白：控制流从一个方法流到另一个方法，穿过多个类，直到完成。我们能拿到一份连贯的 stack trace，只要加上日志，至少能相当清楚地掌握发生了什么、为什么发生。

现在看同一个系统，但用微服务实现成分布式系统。这时每个微服务——如果你真的激进一点，也可以是一个 lambda 函数——都可能由不同的团队或不同的人交付。这个架构里的组件是松耦合的，唯一的约束是它们之间消息或交互在运行时的预期。

这种架构风格也意味着不存在一个统摄全局的进程把这些服务绑在一起。相反，它们各自作为独立的小应用运行，甚至可能被复制成多份，跨多个数据中心乃至不同地理区域部署。

下图对比了两种形态下「调试能力」的差异：

{{< figure src="/images/posts/grafana/752-intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/01-monolith-vs-distributed.svg"
    caption="单体应用靠控制流天然给出调用顺序；分布式系统里控制流被进程边界切断，只能靠传播的元数据重建因果关系。" >}}

曾经直截了当的调试方式不再是选项。各服务之间的调用不再有任何显而易见的相关性，而想靠时间戳或其他元数据把它们拼起来，很快就会变得无法管理。在一个每秒只有 10 个请求的系统里，手工劳动就已经让人吃不消，而且我们多半会经常搞错。

想象一下把它放大到每秒一万个请求，或者一百万。再想象一下对同一个方法的多次调用之间只隔了几纳秒——这根本没法扩展。

那该怎么补救？这就是可观测性登场的地方。

## 可观测性的三大支柱

人们谈可观测性时，通常会提到三大支柱：metrics、logs 和 traces。它们不会魔法般地让系统变得可观测，但以正确的方式搭配起来，这三者构成了一套还算完整的技术栈，用来检视系统内部正在发生什么。

## Traces

虽然这三者都是让系统更可观测的重要组成部分，但本文聚焦第三根支柱：traces。追踪——这里指分布式追踪——就是在试图解决分布式系统中「连贯性丢失」的问题。

我们的做法是给系统做插桩（instrumentation），把运行时信息作为 trace 的一部分暴露出来。局部作用域变量、stack trace、日志这类东西，都会作为带时间戳的数据被加入 trace，供外部系统分析。

这会给系统带来一定的性能开销，但对大多数团队来说，能分析系统状态所带来的便利，远远超过性能上的损失。

## 什么时候该用

我们是不是应该无条件地给应用加上分布式追踪？不一定。如果我们已经能令人满意地推理系统内部，那么把精力放到别的活动上，可能对团队或产品更有价值。

不过，如果当前我们觉得自己缺少手段去做下面任意一件事，那分布式追踪可能正是我们需要的：

- 轻松看到系统内各服务的健康状况。
- 找到生产环境中暴露出来的错误与缺陷的根因。
- 发现性能问题，并精确定位它发生在哪里、为什么发生。

## 追踪是怎么工作的

实践中它怎么运作？首先，我们需要某种办法来判定哪些微服务调用属于同一条 trace。做法是往请求的 context 里加入元数据，并让它随每一次后续调用继续传递下去，这样这些调用就能形成一条连贯的 trace，随后我们可以用 trace id 或 span id 之类的东西去搜索和分析它。

希望你还没睡着。我保证很快就到有趣的部分，但在此之前，我们还需要再聊聊一条 trace 由什么组成。

由于 trace 的格式不止一种，上下文传播的方式也不止一种，所以你选哪种格式，trace 的构成单元可能会有细微差异。

本文里我们使用 [OpenTelemetry 项目](https://opentelemetry.io/) 来做追踪、上下文传播和导出。总体而言，这些概念对大多数其他追踪实现同样成立。

那就从上往下讲。假设我们要为一家虚构公司 DogBook 搭建追踪。我们的一位用户 Floor，正通过我们的 API（这里是 `/api/v1/kennels`）拉取犬舍列表，以及住在这些犬舍里的狗。

当她的请求在 `kennels` 端点被处理时，会创建一个 root span。这个 span 会包含整个请求端到端的耗时，同时也作为该请求所创建的所有其他 span 的容器。

之后的每一次操作都会创建额外的 span，并嵌套在其父 span 之下。在我们的例子里，请求到达 `api/v1/kennels` 时创建 root span；接着我们向 kennel 微服务要一份犬舍列表，于是又创建一个 span。

当 `kennel` 微服务向 `dog` 微服务询问某个犬舍里那些狗的名字时，第三个 span 被创建，如此类推，最终形成一张因果关系模型。

下图示意 span 的嵌套关系（只画其中一条分支）：

{{< figure src="/images/posts/grafana/752-intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/02-span-nesting.svg"
    caption="root span 结束得最晚、包住整次请求；每跨一次进程边界就多一层 childOf，trace id 始终不变。" >}}

这种层层嵌套的图看起来是不是有点眼熟？你大概见过类似的东西——虽然不完全一样，但现代浏览器开发者工具里的网络瀑布图做的事情很类似，只是数据采集的方式有所不同。（原文此处有两张对照截图，抓取时丢失。）

除了可以嵌套，每个 span 还携带插桩数据和耗时——这正是分布式追踪如此强大的原因。

一个 span 通常捕获以下数据：

- 一个操作名（operation name）。
- 开始与结束时间戳。
- tags，基本上是任意数据的键值对。
- 一组 events，每个 event 是一个三元组，包含时间戳、名字和一组属性。
- 父 span 的标识符。
- 指向其他有因果关系的 span 的 links（通过那些相关 span 的 `SpanContext`）。
- `SpanContext`，用于引用一个 span，其中包含 trace id 和 span id 等。

## 演示

接下来是有意思的部分。为了保持简单，我们会用 mock 数据替掉数据库。不过数据逻辑依然放在各自的函数里（并带有自己的 span），这样才能看到更多好看的 span。

我们会用 JavaScript 实现三个微服务，各自跑在自己的 Docker 容器里。

```
$ tree

.
├── agent.yaml
├── docker-compose.yml
├── nginx
│   └── conf.d
│       └── default.conf
├── otel-config.yaml
└── services
    ├── dogs
    │   ├── Dockerfile
    │   ├── package.json
    │   └── src
    │       ├── index.js
    │       └── tracer.js
    ├── inventory
    │   ├── Dockerfile
    │   ├── package.json
    │   └── src
    │       ├── index.js
    │       └── tracer.js
    └── kennels
        ├── Dockerfile
        ├── package.json
        └── src
            ├── data.js
            ├── index.js
            └── tracer.js
```

三个服务的 `tracer.js` 和 Docker 文件完全相同。就 Docker 文件而言，这种相同很可能只是暂时的，所以我们仍然给每个项目保留一个单独的文件。

```
# ./services/*/Dockerfile

FROM node:latest
WORKDIR /app
COPY ./package.json package.json
RUN npm install

COPY ./src src

EXPOSE 8080
CMD ["npm", "start"]
```

```
// ./services/*/tracer.js

const initTracer = require("jaeger-client").initTracer;

function createTracer(serviceName, collectorEndpoint) {
	const config = {
		serviceName,
		sampler: {
			type: "const",
			param: 1,
		},
		reporter: {
			logSpans: true,
			collectorEndpoint,
		},
	};
	const options = {
		logger: {
			info(msg) {
				console.log("INFO ", msg);
			},
			error(msg) {
				console.log("ERROR", msg);
			},
		},
	};

	return initTracer(config, options);
}

module.exports = {
	createTracer,
};
```

对 `tracer.js`，我们当然可以把它放进一个独立的工具包做成共享文件，但为了简单，我直接复制了一份，免得把构建搞复杂。

这套环境里用 NGINX 作反向代理，这样我们可以通过统一入口访问各容器的 API，而不是把它们直接暴露到外面。

```
# ./nginx/conf.d/default.conf

upstream dogs {
    server dogs:3000;
}

upstream inventory {
    server inventory:8080;
}

upstream kennels {
    server kennels:8080;
}

server {
    server_name dogbook;

    location ~ ^/api/v1/dogs {
        proxy_pass http://dogs/$uri$is_args$args;
    }

    location ~ ^/api/v1/inventory {
        proxy_pass http://inventory/$uri$is_args$args;
    }

    location ~ ^/api/v1/kennels {
        proxy_pass http://kennels/$uri$is_args$args;
    }
}
```

虽然所有端点都可以独立访问，但本 demo 里我们关心的是 `/api/v1/kennels`，因为它在处理过程中会调用另外两个 API。

```
// ./services/kennels/src/index.js

const express = require("express");
const opentracing = require("opentracing");
const data = require("./data");
const { createTracer } = require("./tracer");

const tracer = createTracer(
	"kennels-service",
	"http://collector:14268/api/traces"
);

const app = express();

app.use("/", async (req, res) => {
	const parent = tracer.extract(opentracing.FORMAT_HTTP_HEADERS, req.headers);
	const span = tracer.startSpan("kennels.process-request", {
		childOf: parent,
	});

	const id = req.query.id;
	const name = await data.getKennelName(id, span, tracer);

	if (!name) {
		res.status(404);
		res.send();
		span.finish();
		return;
	}

	const inventory = await data.getInventory(id, span, tracer);

	let dogs = await Promise.all(
		inventory.map(async (x) => {
			const name = await data.getDogDetails(x, span, tracer);
			return {
				id: x,
				name,
			};
		})
	);

	res.send({ name, dogs });
	span.finish();
});

app.listen("8080", "0.0.0.0");
```

```
// ./service/kennels/src/data.js

const axios = require("axios");
const opentracing = require("opentracing");

function getKennelName(id, parent, tracer) {
	const span = tracer.startSpan("kennels.get-dog-details", {
		childOf: parent,
	});
	const name = [
		"awesome kennel",
		"not as awesome kennel",
		"some other kennel",
	][id];
	span.finish();
	return name;
}

async function getDogDetails(id, parent, tracer) {
	const span = tracer.startSpan("kennels.get-dog-name", { childOf: parent });
	let name;
	try {
		let headers = {};
		tracer.inject(span, opentracing.FORMAT_HTTP_HEADERS, headers);
		const res = await axios.get(`http://dogs:8080/?id=${id}`, { headers });
		name = res.data;
	} catch (e) {
		console.log(e);
	}

	span.finish();
	return name || "Nameless Dog";
}

async function getInventory(id, parent, tracer) {
	const span = tracer.startSpan("kennels.get-inventory", { childOf: parent });
	let result;

	try {
		let headers = {};
		tracer.inject(span, opentracing.FORMAT_HTTP_HEADERS, headers);
		const response = await axios.get(
			`http://inventory:8080/?kennelId=${id}`,
			{
				headers,
			}
		);
		result = response.data;
	} catch (e) {
		console.log(e);
		result = [];
	}

	span.finish();
	return result;
}

module.exports = {
	getKennelName,
	getDogDetails,
	getInventory,
};
```

我们来拆解一下这里发生了什么。我们用 Express 建了一个简单的 HTTP API，目前只有一个端点：根路径。然后我们检查请求里有没有追踪相关的 header，判断它是否属于一条已存在的 trace，并创建一个新 span——如果有父 span，就带上父 span 的 ID。

接着执行真正的「业务逻辑」：从 ID 解析出犬舍名，取该犬舍的 inventory，遍历它，逐个获取每只狗的名字。

值得注意的一点是，在 `data.js` 里每一次对下游服务的调用中，我们都注入了追踪 header，确保即使穿越多个各自独立运行的进程，整条 trace 依然保持连贯。

```
// ./services/inventory/index.js

const express = require("express");
const axios = require("axios");
const opentracing = require("opentracing");

const { createTracer } = require("./tracer.js");

const tracer = createTracer(
	"inventory-service",
	"http://collector:14268/api/traces"
);

const app = express();

app.use("/", async (req, res) => {
	const parent = tracer.extract(opentracing.FORMAT_HTTP_HEADERS, req.headers);
	const span = tracer.startSpan("inventory.process", { childOf: parent });
	const id = req.query.kennelId;
	span.setTag("inventory.kennel-id", id);

	const ids = await getInventoryByKennelId(id, span);
	res.send(ids);
	span.finish();
});

app.listen("8080", "0.0.0.0");

async function getInventoryByKennelId(id, parent) {
	const inventory = [[0], [1, 2], [3, 4, 5]];

	const span = tracer.startSpan("inventory.get-inventory-by-kennel-id", {
		childOf: parent,
	});

	await new Promise((resolve) => setTimeout(resolve, 100));
	span.finish();
	return inventory[id];
}
```

而 `inventory` 和 `dogs` 服务基本上复刻了同样的行为。为了让 trace 稍微更有意思一点，我们还会用 `Promise` 加 `setTimeout` 给 inventory 服务加一段 sleep。

```
// ./services/dogs/index.js

const express = require("express");
const axios = require("axios");
const opentracing = require("opentracing");

const { createTracer } = require("./tracer.js");

const tracer = createTracer(
	"dogs-service",
	"http://collector:14268/api/traces"
);

const app = express();

app.use("/", async (req, res) => {
	const parent = tracer.extract(opentracing.FORMAT_HTTP_HEADERS, req.headers);
	const span = tracer.startSpan("dogs.process-request", { childOf: parent });
	const id = req.query.id;
	span.setTag("dogs.id", id);

	const name = await getDogName(id, span);
	res.send(name);
	span.finish();
});

app.listen("8080", "0.0.0.0");

async function getDogName(id, parent) {
	const names = ["Rufus", "Rex", "Dobby", "Möhre", "Jack", "Charlie"];

	const span = tracer.startSpan("inventory.get-dog-name", {
		childOf: parent,
	});
	await new Promise((resolve) => setTimeout(resolve, 100));
	span.finish();
	return names[id];
}
```

现在来试跑一下。不过在跑之前，我们还需要写一个 compose 文件，把启动所有容器所需的配置写进去。

```
version: '3.1'

services:
  nginx:
    image: nginx:latest
    ports:
      - '80:80'
      - '443:443'
    volumes:
      - ./nginx/conf.d:/etc/nginx/conf.d
    depends_on:
      - kennels
  collector:
    image: otel/opentelemetry-collector:0.23.0
    command: '--config /etc/otel-config.yaml'
    volumes:
      - ./otel-config.yaml:/etc/otel-config.yaml
    ports:
      - 6831:6831
  dogs:
    build: ./services/dogs
  inventory:
    build: ./services/inventory
  kennels:
    build: ./services/kennels
```

我们不会给这些 JavaScript 服务做端口映射，因为我们不直接访问它们，而是通过 NGINX 反向代理访问。同时我们还会起一个 opentelemetry-collector，用它收集追踪数据并转发到我们的追踪后端。

```
receivers:
 jaeger:
   protocols:
     thrift_compact:
     thrift_http:

processors:
 batch:

exporters:
 logging:
    loglevel: debug
 otlp:
   endpoint: tempo-us-central1.grafana.net:443
   headers:
     authorization: Basic <Base64 version of your username:api-key>

service:
 pipelines:
   traces:
     receivers: [jaeger]
     processors: [batch]
     exporters: [otlp]
```

下图是这套导出链路：

{{< figure src="/images/posts/grafana/752-intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/03-export-path.svg"
    caption="三个服务把 span 送到 Collector 的 jaeger receiver，经 batch 处理后由 otlp exporter 以 Basic Auth 发往 Grafana Cloud 的 Tempo。" >}}

当然，你可以用任何你想要的追踪后端（和 UI），但本文里我们用的是开源项目 [Tempo](/oss/tempo/?pg=intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud&plcmt=in-text) 的托管版本，搭配 [Grafana Cloud](/products/cloud/?pg=intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud&plcmt=in-text)。这样我们可以快速、轻松地把 trace 可视化、分析和探索。

配置齐了，我们把整套 stack 部署起来。

```
$ docker-compose up -d
```

然后发一个请求，并在日志里找一个 trace id：

```
$ curl localhost "localhost/api/v1/kennels?id=2" && docker logs distributed-tracing-demo_kennels_1

[...]

INFO  Reporting span c3d3fa296e838a66:c3d3fa296e838a66:0:1
```

把 span ID 的第一段 `c3d3fa296e838a66` 复制出来——这就是 trace id——然后在 Grafana 里搜索它。

好了，这已经很酷了！我们能看到前面提到的因果关系模型，以及每个 span 占用了执行时间的百分之多少。（原文此处为 Grafana 中的 trace 视图截图，抓取时丢失。）

如果继续往下翻，还能看到同一条 trace 的瀑布图（waterfall view），并且可以进一步下钻到细节，查看 tags、logs 等内容。（原文此处为瀑布图截图，抓取时丢失。）

🤯

> 💡 **译注**：日志里那串 `c3d3fa296e838a66:c3d3fa296e838a66:0:1` 是 Jaeger 客户端的 span 打印格式——`trace-id:span-id:parent-span-id:flags`。root span 的 parent 是 0，所以这里第三段是 `0`；flags 为 `1` 表示采样（sampled）。这也解释了为什么「复制第一段」就能在 Grafana 里检索整条 trace：trace id 在同一请求的所有服务、所有 span 之间是恒定不变的，变的只有 span id。有了这个不变量，跨进程的调用才可能被重新组装成一棵树，而不是靠时间戳去猜。

## 该怎么落地

那我们在现有项目里到底该怎么实施？我**完全**理解，在你当前的项目里落地分布式追踪，可能有多到数不清的理由说明它并不实际，甚至很不实际。除了要求开发者主动给服务插桩，要把它做对本身就要花不少功夫。

别灰心！现在就把事情做对，很可能超出了能力范围，但做到**某个程度**远没有那么耗时。对 JavaScript、Go、Python 和 Java 这类流行语言，许多标准库的自动插桩已经可用了！

所以，与其什么都不做，不如先去试试它们！也许它们恰好就是你要找的、能揪出那个折磨了你几个月的性能问题？光是拿到每个服务的耗时，就足以帮你锁定低效代码了！

你会很快积累起一批「追踪救了我一命」的案例；有了这些案例，你在推动组织给予支持时就有了强得多的论据，从而持续迭代、完善插桩，慢慢走向「把这件事做对」！

*上手 Tempo 和追踪最简单的方式是 [Grafana Cloud](/products/cloud/?pg=intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud&plcmt=in-text)。我们为各种使用场景都准备了免费和付费套餐，[现在就注册一个免费账号](/auth/sign-up/create-user?pg=blog&plcmt=in-text)吧！*

---

## 总结

- **追踪的本质是给调用关系建索引，不是画图。** 之所以能画出瀑布图，前提是每个请求有一条恒定不变的 trace id，加上每段工作有独立的 span id，并且这两者被注入到跨进程的 HTTP header 里。少了注入这一步，日志再全也拼不出链路。
- **`childOf` 是因果关系的唯一表达。** 父 span 由 `extract` 从入站请求里拿到，子 span 由 `startSpan(..., {childOf: parent})` 挂上去；跨进程时用 `inject` 把当前 span 的上下文写回出站 header。这套 extract / inject 的对称结构，就是 OpenTracing 时代最核心的 API 约定。
- **Collector 是解耦点。** 服务只认 `http://collector:14268/api/traces`（Jaeger thrift），Collector 那头换成 `otlp` exporter 发给 Tempo；要换后端、加采样、加批处理，改 Collector 配置就行，不用重新部署业务。这也是后来 OTel Collector 成为标准组件的原因。
- **成本要提前算。** 追踪会给系统加开销，全量采样的 `const` 采样器只适合 demo。生产里应该用比例采样或尾部采样，把「保留哪些 trace」变成一个有意识的决策而不是默认行为。
- **存量项目的正确起点是自动插桩。** 不必先追求「端到端完整链路」，先让每个服务报出自己的耗时，就能解决大量「到底慢在哪」的问题；等到有了具体案例，再推动组织级投入去做手工埋点。
