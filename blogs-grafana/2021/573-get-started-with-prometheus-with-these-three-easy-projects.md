# 用三个简单小项目上手 Prometheus

> 原文标题：Get started with Prometheus with these three easy projects
> 原文链接：https://grafana.com/blog/get-started-with-prometheus-with-these-three-easy-projects/
> 发布日期：2021-01-09

---

## 核心要点

- 三个递进的小项目覆盖三类最常见的数据源：本机指标走 Node Exporter（:9100）、应用指标走 `express-prometheus-middleware`（:9091）、第三方 API 指标走 github-exporter（:9171）。
- Prometheus 的采集模型是 pull：所有 target 都只要暴露一个 `/metrics` 端点，由 Prometheus 按 `scrape_interval: 5s` 定时抓取，不需要装 agent。
- 加 target 只改 `prometheus.yml` 再重启；想省掉重启就带 `--web.enable-lifecycle` 启动，然后 POST 到 `/-/reload` 热加载。
- github-exporter 未认证时每小时只能发 60 次请求，很快就会把配额打满，必须换成自建镜像并注入 GitHub token。
- 可视化不用自己拼面板：Grafana 导入 dashboard ID `405` 就能看到本机的 CPU、磁盘、网络等预置图表。

## 导读

这篇是写给「想动手但不知道从哪下手」的人的 Prometheus 入门：不讲原理，直接给三个从易到难的玩具项目。作者自己的路径是先把 Prometheus 跑起来，再分别接上 Node Exporter（看本机）、express middleware（看自己的应用）、github-exporter（看别人的 API），每一步都只做「装、配、看」三件事。读完你会拿到一条可复现的上手路线——每个项目用哪个端口、配置怎么写、在 Grafana 里导入哪个 dashboard——也会提前知道 github-exporter 那个每小时 60 次的坑。

---

你大概听说过 [Prometheus](https://grafana.com/oss/prometheus/?pg=get-started-with-prometheus-with-these-three-easy-projects&plcmt=in-text) 这个名字——这个专注指标与告警的顶级开源项目，改变了全世界做监控和可观测性的方式。但如果你刚接触这门技术，该怎么先伸一只脚进去？

我自己不久前也处在同样的位置。我是那种必须动手才能学会的人，通常探索新技术时都从「hello world」级别的应用和小玩具项目开始。所以这篇博客的主要目的，是和你分享搭起 Prometheus 有多容易，以及你能多快地做出几个可以用 Prometheus 监控、用 Grafana 可视化的简单项目。我在[这份精选清单](https://github.com/roaldnefs/awesome-prometheus)里找到了很多好材料和灵感。

如果你想更多地了解 Prometheus，可以点播我们与社区负责人、Prometheus maintainer Richard "RichiH" Hartmann 一起录的[《Prometheus 与可观测性入门》](https://grafana.com/go/webinar/intro-to-observability-with-prometheus/?pg=blog&plcmt=body-txt)网络研讨会。

## 搭好 Prometheus

第一步，我建议建一个专门的 Prometheus 文件夹，把所有和 Prometheus 相关的东西以及你的玩具项目都放进去。在这个 Prometheus 文件夹里，我又建了一个 server 文件夹，用来下载和安装 Prometheus 监控系统本身。

### mkdir Prometheus/server

Prometheus 的入门指南写得非常好，也非常直白。我觉得把里面的内容再复述一遍没什么意义（那基本就是复制粘贴），所以我[直接把链接放在这里](https://prometheus.io/docs/introduction/first_steps/)。照着步骤把 Prometheus 装起来就行（*下载* → *解压* → *配置* → *启动* → *探索与把玩*）。Prometheus 本身就会暴露自己的指标，你可以立刻开始探索这些指标。

另一个选择是跳过这套安装，直接用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=get-started-with-prometheus-with-these-three-easy-projects&plcmt=in-text) 把 Prometheus 跑起来。我们刚刚发布了新的 Grafana Cloud 免费版与付费版，覆盖各种使用场景——[现在就可以免费注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)。

只采集 Prometheus 自己的指标，并不算 Prometheus 能力最有趣、最有代表性的展示。所以我建议你试试下面这些项目，我正是用它们来体会 Prometheus 究竟能做什么：

- 用 Node Exporter 监控你自己的计算机系统
- 用 Prometheus Middleware 监控 express 应用
- 用 GitHub Exporter 监控 GitHub 仓库

![三个项目共用一个采集模型：Prometheus 按 scrape_interval 主动 pull 每个 target 的 /metrics，三者只是端口和 exporter 不同。](/images/posts/grafana/573-get-started-with-prometheus-with-these-three-easy-projects/01-scrape-fanout.svg)

## 项目一：用 Node Exporter 监控你自己的计算机系统

### 安装 Node Exporter

对于常见的应用、服务器和数据库，Prometheus 及其出色的社区已经写好了可以直接使用的 exporter。exporter 本质上就是一些脚本或服务，从你的系统里取出特定指标，再以 Prometheus 格式输出数据。这是 Prometheus 监控 target 的主要方式。

Node Exporter 是一个 Prometheus exporter，暴露大量与硬件和内核相关的指标。也就是说，我们可以用 Node Exporter 监控自己机器的文件系统、磁盘、CPU、网络统计等。为了装它，我新建了一个文件夹。

### mkdir Prometheus/node_exporter

你可以照着 Prometheus 官方的[（又一份）出色指南](https://prometheus.io/docs/guides/node-exporter/)来安装 Node Exporter（同样还是*下载* → *解压* → *配置* → *启动* → *探索与把玩*）。这份指南的最终结果是：Node Exporter 跑起来并在 <http://localhost:9100/> 暴露指标，同时 Prometheus 从 <http://localhost:9090/> 抓取这个 Node Exporter 的指标。

### 用 Grafana 可视化你系统的指标

如果你刚接触 Grafana，第一步请先照 Grafana 的[安装指南](https://grafana.com/docs/installation/mac/?pg=get-started-with-prometheus-with-these-three-easy-projects&plcmt=in-text#installing-on-macos)把 Grafana 装好。Grafana 一跑起来，就把它连到跑在 <http://localhost:9090/> 的那个 Prometheus 数据源上（我把这个数据源命名为 Datasource Prometheus - Node Exporter）。

配好数据源之后，就可以导入 [Node Exporter Server Metrics 面板](https://grafana.com/grafana/dashboards/405?pg=get-started-with-prometheus-with-these-three-easy-projects&plcmt=in-text)，里面全是现成的、用来可视化本机指标的面板。导入的方式很简单：复制它的 Dashboard ID（405），用 Import 功能导入即可。

现在你就能看到自己计算机系统的可视化指标了。

## 项目二：用 Prometheus Middleware 监控 express 应用

第二个项目，我决定给 express 应用加上 [Prometheus Middleware](https://www.npmjs.com/package/express-prometheus-middleware)，然后监控它的性能。如果你手上没有现成的应用，可以用下面的模板搭一个玩具应用。这个项目我也新建了文件夹。

```
mkdir Prometheus/prom_middleware
cd Prometheus/prom_middleware
code .
```

在 `prom_middleware` 里我建了 `index.js`，并跑了 `yarn init`。然后执行 `yarn add express express-prometheus-middleware`，把要用的包装上。你可以用下面的模板来创建你的玩具应用。

```
const express = require('express');
const promMid = require('express-prometheus-middleware');
const app = express();
const PORT = 9091;
app.use(promMid({
 metricsPath: '/metrics',
 collectDefaultMetrics: true,
 requestDurationBuckets: [0.1, 0.5, 1, 1.5],
}));

app.get('/', (req, res) => {
 console.log('GET /');
});
app.get('/hello', (req, res) => {
 const { name = 'you' } = req.query;
 res.json({ message: `Hello, ${name}!` });
 console.log('GET /hello');
});
app.get('/hi', (req, res) => {
 const { name = 'you' } = req.query;
 res.json({ message: `Hi, ${name}!` });
 console.log('GET /hi');
});
app.listen(PORT, () => {
 console.log(`App listening at http://localhost:${PORT}`);
});
```

千万别忘了往 Prometheus 配置文件里加上 `prom_middleware` 这个 job，然后重跑 `./prometheus --config.file=prometheus.yml` 重启 Prometheus 服务。或者你也可以带 `--web.enable-lifecycle` 参数启动 Prometheus，之后用 `http://localhost:9090/-/reload` 这个端点，配置一改就自动重载。接着用 `node index.js` 把应用跑起来，多打开几次它的路由（`/hi` 和 `/hello`），就能看到应用的指标了。

```
- job_name: 'prom_middleware'
  scrape_interval: 5s
  static_configs:
    - targets: ['localhost:9091']
```

### 用 Grafana 可视化应用的指标

如果你在上一步已经把 Prometheus 接到 Grafana 上了，现在就能为 `prom_middleware` 应用的指标创建 dashboard 和 panel 了。示例见下。

## 项目三：用 Github Exporter 监控 GitHub 仓库

最后一个项目，我决定试试用 Prometheus 配合 [github-exporter](https://github.com/infinityworks/github-exporter) 监控 GitHub 仓库。做这个项目你需要 Docker Compose。可以从[官网](https://docs.docker.com/docker-for-mac/install/)安装 Docker（自带 Docker Compose）。

Docker 一跑起来，就可以继续下面的步骤了——运行下面这个镜像。你可以把 `prometheus/prometheus` 换成任何你想监控的仓库。

```
docker run -d --restart=always -p 9171:9171 -e REPOS="prometheus/prometheus" infinityworks/github-exporter
```

跑起这个 docker 镜像之后，需要把 `github_exporter` 加进 Prometheus 配置文件，然后重跑 `./prometheus --config.file=prometheus.yml` 重启 Prometheus 服务。

```
- job_name: 'github_exporter'
  scrape_interval: 5s
  static_configs:
    - targets: ['localhost:9171']
```

现在你就可以用 Prometheus 来跑查询了。

遗憾的是，GitHub 对每个 IP 的请求数有限制，未认证用户每小时只能发 60 次请求。所以我建议你自建一个 docker 镜像，并把自己的 [github token](https://github.com/settings/tokens/new) 传进去。

```
mkdir Prometheus/github_exporter
cd Prometheus/github_exporter
touch docker-compose.yml
code .
```

创建 docker-compose 文件。（更多信息见 [github-exporter](https://github.com/infinityworks/github-exporter) 的 README。）

```
github-exporter:
   tty: true
   stdin_open: true
   expose:
     - 9171
   ports:
     - 9171:9171
   image: infinityworks/github-exporter:latest
   environment:
     - REPOS=prometheus/prometheus
     - GITHUB_TOKEN=yourGITHUBtoken
```

跑 `docker-compose up`，然后访问 <http://localhost:9171/metric> 就能看到可用的指标。

### 用 Grafana 可视化应用的指标

还是那句话：如果你在前面某一步已经把 Prometheus 作为数据源加进 Grafana，现在就能为 `github_exporter` 的指标创建 dashboard 和 panel 了。示例见下。

就这些！希望这些例子能帮你探索 Prometheus，并启发你去创建自己的项目、更深入地钻研下去。

---

> 💡 **译注**：这三个项目其实在反复演示同一件事——Prometheus 只认一种契约：HTTP 上的文本格式 `/metrics`。Node Exporter 是把 `/proc`、`/sys` 翻译成这种格式的转码器，`express-prometheus-middleware` 是在请求处理链里埋点的中间件，github-exporter 则是把 GitHub API 的返回值转成这种格式的适配器。理解了这一点，你就能自己接任何数据源：只要能让某个进程在某个端口吐出 Prometheus 文本格式，它就是合法的 target，跟语言、框架、是不是官方实现都没关系。也正因为是 pull 模型，target 挂掉时 Prometheus 会记下 `up == 0`，这本身就是一条最好用的可用性指标。

---

## 总结

- **先跑通，再理解**：作者的顺序是「装 Prometheus → 接三个 target → 在 Grafana 里看图」，原理留到后面补，这个顺序对上手最有效。
- **exporter 是接入任何系统的通用手段**：主机、应用、第三方 API 各有各的 exporter，但它们对 Prometheus 暴露的都是同一个 `/metrics` 契约。
- **配置改动要配热加载**：反复重启 Prometheus 很烦，带 `--web.enable-lifecycle` 后用 `/-/reload` 是更顺的工作方式。
- **注意免费的额度上限**：github-exporter 不带 token 时 60 次/小时的配额会立刻见底，玩具项目也会因此看起来「不工作」。
- **可视化不要从零开始**：dashboard ID `405` 这类现成面板能让你在几分钟内看到有意义的图，先看到结果再学怎么自己搭。
- 一句话：Prometheus 的上手成本主要不在安装，而在想清楚「这个系统的指标该由谁来暴露」。
