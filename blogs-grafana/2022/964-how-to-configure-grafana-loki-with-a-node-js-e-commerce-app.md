# 如何把 Grafana Loki 接进一个 Node.js 电商应用

> 原文标题：How to configure Grafana Loki with a Node.js e-commerce app
> 原文链接：https://grafana.com/blog/how-to-configure-grafana-loki-with-a-node-js-e-commerce-app/
> 发布日期：2022-07-08

---

## 核心要点

- 一篇完整的「家庭小生意」实战：用 `winston-loki` 把 Firebase 上的 Node.js Express 应用日志推到 Grafana Cloud Logs，全程不需要接触文件系统。
- 关键技巧只有两个中间件：`responseTime` 记每个请求的 `method`、`url`、`status`、`duration`，错误中间件记未捕获异常的 `err.stack`，两者都打上 `labels: { origin: "api" }` 以便用 `{origin="api"}` 精确检索。
- `winston-loki` 对本地 Loki 可用，但对 Grafana Cloud 的 basic auth 处理有 bug；作者的解法不是 fork，而是用 `patch-package` 打一个补丁并在 `package.json` 里挂 `postinstall`。
- 日志一落地就能用 LogQL 做两级检索：`{origin="api"}` 拿全量，`{origin="api"} |= "error"` 只留错误行；同一份日志还能聚合成指标喂给 dashboard。
- 这套看起来「只是加了个日志」的改造，直接找出了一个导致加购失败的数组越界 bug——此前两年里平均每月因此丢 7 到 15 个订单。

## 导读

这篇文章回答的是一个很具体的问题：一个跑在 PaaS 上、没有文件系统权限的小型 Node.js 电商站，怎么在不动架构的前提下把日志集中起来并真正用上。作者的路径是 `winston-loki` + 两个 Express 中间件 + Grafana Cloud Logs，然后一路走到 LogQL 查询和业务面板。真正有价值的部分不是「装个日志库」，而是那几处坑：客户端对云端的鉴权、patch 补丁的最小化改法、以及标签怎么设计才让查询和面板都舒服。读完你可以把这套做法原样搬到自己任何一台 Express 服务上。

---

我最近在 Grafana 内部换了团队，现在有机会和 [Grafana Loki](https://grafana.com/oss/loki/?pg=how-to-configure-grafana-loki-with-a-node-js-e-commerce-app&plcmt=in-text) 打交道——这是我们那个高效的日志聚合系统，用来存储和查询来自基础设施或应用的日志。在 Grafana，我们一贯「吃自己的狗粮」，所以还有什么比拿一个我自己真能用上的简单场景来熟悉 Loki 更好的办法呢。

## 指标与蜂蜜之地

养蜂是我爸从小的爱好。成年之后，他把兴趣变成了投资，现在在罗马尼亚经营一家卖蜂蜜的家庭小生意，叫 [Gradina cu Stupi](https://www.mierealbine.ro/)（意即「蜂蜜花园」）。

![我爸的蜂箱，他靠这些箱子的蜂蜜做线上生意](https://a-us.storyblok.com/f/1022730/ed0a403711/grafana-loki-nodejs-hives.jpg)

*上图：我爸的蜂箱，他靠这些箱子的蜂蜜做线上生意。*

讽刺的是，我怕蜜蜂。但为了支持我爸这份很「甜」的生意——如果你愿意这么说的话——我得以做回我最爱的童年爱好：接网站。绝配！

为了帮我爸打理线上运营和销售，我维护着他的商业网站，后端是一个用 TypeScript 写的 [Node.js Express](https://github.com/expressjs/express) 服务。

时不时地，我们会发现顾客在线上碰到了问题：搜不到商品、登录不了、下不了单。但目前我唯一能知道这些问题的方式，是顾客打电话过来。这可不理想！因为这些毛病，我爸到底丢了多少订单？我说不清。

我想弄清楚到底是什么让顾客卡住，并且对生意有*更多*可见性。所以我从加日志能力开始，以便更好地支持网站访客——下面我把整个过程都讲给你。这篇博客要做的事是：

1. 创建一个免费的 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 账号。
2. 把 [Node.js](https://github.com/nodejs/node) 应用的日志发送到 Grafana Cloud Logs（它由 [Grafana Loki](https://github.com/grafana/loki) 驱动）。
3. 查询这些日志。
4. 在 [Grafana](https://grafana.com/oss/grafana?pg=blog&plcmt=body-txt) 里搭几个漂亮的面板。

## 环境准备

通常人们是从文件里读日志的。我的网站跑在 Google 的 PaaS 产品 [Firebase](https://firebase.google.com/) 上，所以我拿不到文件系统，我需要一个地方把日志送出去。

我第一个查的是怎么把日志发给 Grafana Loki。官方有一份[受支持的客户端列表](https://grafana.com/docs/loki/latest/clients/?pg=blog&plcmt=body-txt)，但那些更适合体量大、可配置性要求高的部署。我跑的是个小网站，需要简单的东西。我没法碰基础设施，所以决定用 JS 的社区客户端之一：[winston-loki](https://github.com/JaniAnttonen/winston-loki)。这个库会把我的日志消息攒成批，再通过 API 发给 Loki。不过你也可以挑任何最适合自己的客户端库。

## 创建 Grafana Cloud 账号

先从最前面的做起：注册一个免费的 [Grafana Cloud](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt) 账号。我是用 Google 账号登录注册的。然后在 Grafana Cloud 门户里点击 **Send logs**。

拿到你这个唯一的 URL，之后就用它通过 API 发日志。它长这样：`https://197263:<Your Grafana.com API Key>@logs-prod-eu-west-0.grafana.net/loki/api/v1/push`

![Grafana Cloud 门户里的 Send logs 入口](https://a-us.storyblok.com/f/1022730/38b4a20571/grafana-loki-nodejs-grafana-cloud-setup.png/m/filters:format(webp):quality(90)/)

我们先验证一下它能用。我用 Postman 对这个 API 发一个 POST 请求，payload 如下：

```
{
  "streams": [
    {
      "stream": {
        "level": "info",
        "app": "bees"
      },
      "values": [
        [
          "1653489469000000000",
          "{\"level\":\"info\",\"message\":\"Hello world!\"}"
        ]
      ]
    }
  ]
}
```

> 💡 **译注**：注意这段 payload 的形状——真正决定 Loki 索引的只有 `stream` 里那几个键值对（这里是 `level` 和 `app`），它们成为 Loki 的标签（label）；而 `values` 里那一大坨 JSON 字符串只是被存起来的日志内容，不参与索引。这就是为什么标签要少而稳、日志内容可以随便长：标签基数涨上去，Loki 的索引会跟着膨胀，而内容再大也只是压缩后落进对象存储。后面作者给中间件统一打 `origin: "api"` 而不是把 `url`、`status` 塞进标签，正是这个道理。

接着回到 Grafana Cloud 门户，启动 Grafana，进入 Explore。

![在 Grafana Cloud 门户里启动 Grafana](https://a-us.storyblok.com/f/1022730/8500029fe6/grafana-loki-nodejs-launch-grafana-in-grafana-cloud.png/m/filters:format(webp):quality(90)/)

随手查一下，就能看到我们的日志消息了！

![在 Explore 里查到刚发的日志](https://a-us.storyblok.com/f/1022730/eab8f5aba7/grafana-loki-nodejs-logs-in-explore.png/m/filters:format(webp):quality(90)/)

## 把日志发送到 Grafana Cloud Logs

我的目标是：每个进入 Express HTTP 服务的请求，连同它的响应耗时一起记下来，另外还要记下所有未处理的错误。

上代码！

### 安装所需库

我用 *npm* 把 *winston-loki* 装进了项目。

我喜欢把 logger 初始化收在一个地方，所以用了单例。这是我的 logger 初始化代码：

```
import { createLogger, transports, format, Logger } from "winston"
import LokiTransport from "winston-loki"

let logger: Logger

const initializeLogger = () => {
  if (logger) {
    return
  }

  logger = createLogger({
    transports: [new LokiTransport({
        host: "<YOUR API URL GOES HERE (FROM PREVIOUS STEP)>",
        labels: { app: 'honeyshop'},
        json: true,
        format: format.json(),
        replaceTimestamp: true,
        onConnectionError: (err) => console.error(err)
      }),
      new transports.Console({
        format: format.combine(format.simple(), format.colorize())
      })]
  })
}

export const getLogger = () => {
  initializeLogger()
  return logger
}
```

把占位符替换成你的 Logs URL：`https://<API_KEY>@logs-prod<datacenter>.grafana.net`。注意不要带资源路径，*winston-loki* 自己会补。

现在我们试一下！

```
const logger = getLogger();
logger.info("Starting app...");
```

糟糕，不工作。调试了整整一小时之后我发现，*winston-loki* 对本地跑的 Grafana Loki 没问题，但它没法正确地做鉴权，把请求发到 [Grafana Cloud Logs](https://grafana.com/docs/grafana-cloud/logs/?pg=blog&plcmt=body-txt)。

我不想为了修这个问题去 fork 代码、把东西搞复杂。重新找了个简单方案，我发现了一个很利落的包，用 npm 装上了：[patch-package](https://www.npmjs.com/package/patch-package)。建议你先扫一遍它的文档，弄清它是怎么工作的、是否适合你。

我的补丁文件，做个快速修复，长这样：

![patch-package 生成的补丁文件内容](https://a-us.storyblok.com/f/1022730/afc87f0c2e/grafana-loki-nodejs-patch-file.png/m/filters:format(webp):quality(90)/)

我在 packages.json 里加了一个 postinstall 脚本，让它在应用构建之后跑 *patch-package*：

```
  "postinstall": "patch-package"
```

现在一切都顺畅了，回到正轨。

### 加两个 Express 中间件做日志

我用了两个 Express 中间件：一个记录进来的请求与响应耗时，第二个记录未处理的错误。

它们长这样：

**responseTimeLogger.ts**

```
import { getLogger } from "./logsInitializer";

export const logResponseTime = (req, res, time) => {
	const logger = getLogger();
	let method = req.method;
	let url = req.url;
	let status = res.statusCode;

	logger.info({
		message: `method=${method} url=${url} status=${status} duration=${time}ms`,
		labels: { origin: "api" },
	});
};
```

**errorLogger.ts**

```
import { getLogger } from "./logsInitializer";

export const logError = (err, req, res, next) => {
	let method = req.method;
	let url = req.url;
	let status = res.statusCode;

	const logger = getLogger();
	logger.error({
		message: `method=${method} url=${url} status=${status} error=${err.stack}`,
		labels: { origin: "api" },
	});
	next();
};
```

我用 *npm* 装了 [response-time](https://www.npmjs.com/package/response-time)，好和我的函数配合使用。

现在把这两个中间件挂到 Express 应用上，就完工了：

```
const PORT = Number(process.env.PORT) || 8080;

export const bootstrap = () => {
    const logger = getLogger()

    logger.info("Starting app...")

    const app = express()
    app.use(express.json())

    app.use(responseTime(logResponseTime))
    app.use('/', router)
    app.use(logError)

    const server: object = app.listen(PORT, () => {
        logger.info(`App listening on port ${PORT}`)
    })
    return server
}

bootstrap()
```

就这样！现在你可以部署并运行应用了。

下图是这条链路上日志从产生到被查询的完整走向：

![请求进入 Express 后由两个中间件补上耗时与错误信息，winston-loki 攒批推送，落到 Grafana Cloud Logs 后再由 Explore 与面板消费。](/images/posts/grafana/964-how-to-configure-grafana-loki-with-a-node-js-e-commerce-app/01-logging-pipeline.svg)

回到 Grafana Explore，我们可以开始用 LogQL 翻日志了。

![用 LogQL 在 Explore 里搜索日志](https://a-us.storyblok.com/f/1022730/5edfb9991e/grafana-loki-logs-search.png/m/filters:format(webp):quality(90)/)

## 在 Grafana Cloud 里查询日志

在 Grafana Explore 里，你可以用 [LogQL](https://grafana.com/docs/loki/latest/logql/?pg=how-to-configure-grafana-loki-with-a-node-js-e-commerce-app&plcmt=in-text)——Grafana Loki 那套受 PromQL 启发的查询语言——轻松地在日志里穿行。我们试几个例子：

- 取出选定时间范围内的全部日志。

  `{origin="api"}`
- 只看所有错误

  `{origin="api"} |= "error"`
- 你也可以从日志里榨出指标！我们来看看按 API 名称统计的请求数

> 💡 **译注**：这里是 Loki 最容易被人低估的一步——LogQL 不只是「grep 日志」，它有一整套 metrics query：用 `count_over_time({origin="api"} [5m])` 这类区间函数把日志行按时间窗口计数，再套 `sum by (url)` 之类的聚合，就得到和 Prometheus 一模一样的时间序列。这正是下一步那个 dashboard 能画出「Orders placed」「New user registrations」的原因：没有额外埋点，指标是从日志里算出来的。

[LogQL](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=how-to-configure-grafana-loki-with-a-node-js-e-commerce-app&plcmt=in-text) 非常强大，一旦你理解了它的语法和能力，想怎么过滤日志都行。另外还有一个新的 [Grafana Loki 查询构建器](https://grafana.com/blog/2022/07/05/new-in-grafana-9-the-grafana-loki-query-builder-makes-writing-logql-queries-easier/?pg=how-to-configure-grafana-loki-with-a-node-js-e-commerce-app&plcmt=in-text)，是我们在 [Grafana 9](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=how-to-configure-grafana-loki-with-a-node-js-e-commerce-app&plcmt=in-text) 里推出的，它帮用户编写、编辑并理解简单和复杂的查询——不需要任何 LogQL 经验。

## 搭几个漂亮的 Grafana dashboard

说到从日志里榨指标，我们这就用日志做几个时间序列可视化。

我的长这样：

![作者的 Grafana dashboard：Business 与 Performance 两块](https://a-us.storyblok.com/f/1022730/4a305b60c0/grafana-loki-nodejs-dashboard.png/m/filters:format(webp):quality(90)/)

我有一个 Business 区块，用 [stat panels](https://grafana.com/docs/grafana/latest/visualizations/stat-panel/?pg=blog&plcmt=body-txt) 展示所选时间范围内的「已下订单数」和「新用户注册数」。

我的 Performance 区块展示请求数与延迟，我还打算后续[创建告警](https://grafana.com/blog/2022/06/14/grafana-alerting-explore-our-latest-updates-in-grafana-9/?pg=blog&plcmt=body-txt)，一旦出问题就收到通知。

我还开启了 [Synthetic Monitoring](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=blog&plcmt=body-txt)，于是白得了一个开箱即用的 dashboard，展示网站的健康状况。

![Synthetic Monitoring 自带的应用健康看板](https://a-us.storyblok.com/f/1022730/c0941a3c32/grafana-loki-nodejs-app-synthetic-monitoring.png/m/filters:format(webp):quality(90)/)

## 生意又「嗡嗡」起来了

这些改动已经帮我挖出了一个很蠢的 bug，它会让顾客下单失败：把某些商品加入购物车，用户就会碰到一个越界错误。结果是，过去两年里我爸每月大约丢掉 7 到 15 个订单。幸运的是，现在配好了 Grafana Loki，这不再是会蜇到我们营收的问题了。

希望这篇文章能帮你快速从自己的 Node.js 应用里拿到有用的洞察——并因此享受到甜美的回报。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、追踪和 dashboard 最省事的方式。我们有一个慷慨的永久免费额度，以及适配各种场景的付费方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)**！*

## 总结

- **「没有文件系统」不等于不能集中日志。** Firebase 这类 PaaS 拿不到磁盘，但只要有一个能发 HTTP 的客户端库，日志照样能进 Loki；选客户端时优先看它是否支持批量与自定义标签，而不是功能多少。
- **标签是设计决策，不是随手加的字段。** `origin="api"` 这种低基数标签让 `{origin="api"}` 成为稳定入口，把 `url`、`status`、`duration` 留在日志内容里，既保住查询能力，又不让索引膨胀。
- **中间件是最小侵入的埋点位置。** 一个 `responseTime` 加一个错误中间件，就能覆盖「谁在什么时候以多少耗时拿了什么响应」，不需要改业务代码。
- **遇到第三方库的鉴权 bug，先想补丁而不是 fork。** `patch-package` + `postinstall` 把改动限制在几行，升级上游时冲突也看得见；fork 之后你就得自己跟版本。
- **日志的价值在「被查询」那一刻才兑现。** 从 `{origin="api"} |= "error"` 到把日志聚合成订单数、注册数面板，同一份数据支撑了排障和业务两种用途——这也是当初那 7 到 15 个订单/月的损失能被定位到具体代码行的原因。
