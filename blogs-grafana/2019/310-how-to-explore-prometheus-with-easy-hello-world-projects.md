# 如何用简单的「Hello World」项目上手 Prometheus

> 原文标题：How to Explore Prometheus with Easy ‘Hello World’ Projects
> 原文链接：https://grafana.com/blog/how-to-explore-prometheus-with-easy-hello-world-projects/
> 发布日期：2019-12-05

---

## 核心要点

- 三个递进的练手项目：Node Exporter 采集本机硬件指标、express-prometheus-middleware 采集 Node 应用指标、github-exporter 采集 GitHub repo 指标。
- Prometheus 启动后默认就在采集自己的指标，`localhost:9090` 就是第一个可查的 target。
- Node Exporter 默认监听 `9100`，配置好之后 Prometheus 就能抓到 filesystem、disk、CPU、网络等指标。
- Grafana 里导入 Dashboard ID `405`（Node Exporter Server Metrics）即可直接看到本机可视化面板。
- github-exporter 走 `9171` 端口，未授权时 GitHub API 每个 IP 每小时只允许 60 次请求，所以必须自带 `GITHUB_TOKEN`。
- Prometheus 配置改动后要么重启进程，要么加 `--web.enable-lifecycle` 后用 `POST /-/reload` 热加载。

## 导读

这是一篇面向动手型学习者的 Prometheus 入门清单，回答的是「看完官方文档之后，接下来该拿什么练手」。作者给出三个由浅入深的小项目，每个都只涉及一个 exporter、一份抓取配置和一张 Grafana 面板，跑完就能把 Prometheus 的 pull 模型、exporter 的角色、PromQL 查询和 Grafana 可视化这条链路走通一遍。读完你能得到一个可复现的本地实验环境，以及一个很实际的坑：第三方 API 的限流会让 exporter 看起来"没数据"，token 是必须的。

---

在这篇博客里，我想分享几个我用过的项目，它们帮我更好地理解了 [Prometheus](https://grafana.com/oss/prometheus/?pg=how-to-explore-prometheus-with-easy-hello-world-projects&plcmt=in-text) 能做什么。我属于非常偏动手的学习类型，通常想探索一门新技术时，会从 "hello world" 应用和小玩具项目开始。所以这篇博客的主要目标，是让你看到搭起 Prometheus 有多容易、创建能被 Prometheus 监控并在 Grafana 里可视化的简单项目有多快。🧡 我在[这份精选清单](https://github.com/roaldnefs/awesome-prometheus)上找到了大量好材料和灵感。🚀

## 搭起 Prometheus

第一步，我建议建一个专门的 Prometheus 文件夹，把所有和 Prometheus 相关的东西以及你的玩具项目都放进去。在这个 Prometheus 文件夹里，我建了一个 server 文件夹，用来下载和搭好 Prometheus 监控系统。

### mkdir Prometheus/server

Prometheus 的入门指南写得非常好、非常直白。我觉得把里面的内容重复一遍没什么意义（因为我基本上只会原样复制粘贴），所以我就[直接把链接放这里](https://prometheus.io/docs/introduction/first_steps/)。跟着步骤把 Prometheus 搭起来（*下载* → *解压* → *配置* → *启动* → *探索与试玩*）。Prometheus 会对外暴露关于它自己的指标，你可以立刻开始探索这些指标。

只采集 Prometheus 自身的指标，并不算 Prometheus 能力最有意思的展示。所以你应该看看下面这几个我用过的项目，它们能帮你更清楚地感受到 Prometheus 实际能做到什么：

- 用 Node Exporter 监控你自己的计算机系统
- 用 Prometheus Middleware 监控 express 应用
- 用 Github Exporter 监控 GitHub repo

## 1. 用 Node Exporter 监控你自己的计算机系统

### 搭起 Node Exporter

对于知名应用、服务器或数据库，Prometheus 及其出色的社区已经构建好了可以直接用来监控 target 的 exporter。exporter 基本上就是任何从你的系统里抓取特定指标、再以 Prometheus 格式给出数据的脚本或服务。这是用 Prometheus 监控 target 的主要方式。

Node Exporter 是一个 Prometheus exporter，对外暴露大量硬件和内核相关的指标。这意味着我们可以用 Node Exporter 监控自己计算机系统的文件系统、磁盘、CPU、网络统计等等。针对 Node Exporter，我另外建了一个文件夹来搭它。

### mkdir Prometheus/node\_exporter

你可以跟着 Prometheus 的[（另一份）出色指南](https://prometheus.io/docs/guides/node-exporter/)来搭 Node Exporter（同样还是 *下载* → *解压* → *配置* → *启动* → *探索与试玩*）。这份指南的最终结果是：Node Exporter 跑起来并在 [http://localhost:9100/](http://localhost:9090/) 上暴露指标，而 Prometheus 在 <http://localhost:9090/> 上抓取该 Node Exporter 的指标。

### 用 Grafana 可视化你系统的指标

如果你刚接触 Grafana，第一步请跟着 Grafana 的[安装指南](https://grafana.com/docs/installation/mac/?pg=how-to-explore-prometheus-with-easy-hello-world-projects&plcmt=in-text#installing-on-macos)做。Grafana 一跑起来，就把你的 Prometheus 数据源连上（我把它命名为 Datasource Prometheus - Node Exporter），它服务于 <http://localhost:9090/>。

连好数据源之后，你可以导入 [Node Exporter Server Metrics Dashboard](https://grafana.com/grafana/dashboards/405?pg=how-to-explore-prometheus-with-easy-hello-world-projects&plcmt=in-text)，里面是预置好的、用来可视化你计算机指标的面板。导入方式很简单：复制它的 Dashboard ID（405），然后使用 Import。

现在你就能看到自己计算机系统的可视化指标了。

![三个练手项目共用的拓扑：Prometheus 主动 pull 各 exporter 的 /metrics，Grafana 只查 Prometheus、不直接碰 exporter。](/images/posts/grafana/310-how-to-explore-prometheus-with-easy-hello-world-projects/01-scrape-topology.svg)

## 2. 用 Prometheus Middleware 监控 Express 应用

作为第二个项目，我决定给 express 应用加上 [Prometheus Middleware](https://www.npmjs.com/package/express-prometheus-middleware) 来监控它的性能。如果你手头没有现成应用，可以用下面的样板代码创建这个玩具应用。这个项目我同样新建了一个文件夹。

```
mkdir Prometheus/prom_middleware
cd Prometheus/prom_middleware
code .
```

在 prom\_middleware 里我创建了一个 index.js 文件并执行了 yarn init。之后我运行 `yarn add express express-prometheus-middleware` 来添加要用的包。你可以用下面的样板代码创建你的玩具应用。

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
 console.log(`App listening at <http://localhost>:${PORT}`);
});
```

不要忘记把 prom\_middleware 这个 job 加进 prometheus 配置文件，并通过重新运行 `./prometheus -- config.file=prometheus.yml` 重启 prometheus server。或者你可以带 `--web.enable-lifecycle` 参数启动 Prometheus，然后使用 `http://localhost:9090/-/reload` 端点，它会在 Prometheus 配置变化时自动重载。之后用 `node index.js` 运行这个应用，多打开几次它的路由（/hi 和 /hello），就能看到应用指标了。

```
- job_name: 'prom_middleware'
scrape_interval: 5s
    static_configs:
        - targets: ['localhost:9091']
```

> 💡 **译注**：这里的 `prom_middleware` job 之所以要显式加进 `prometheus.yml`，是因为 Prometheus 采用 pull 模型——它不会「发现」你新起的进程，只有出现在 `scrape_configs` 里的 target 才会被抓取。而 `--web.enable-lifecycle` 打开的是 HTTP 配置热加载，省掉每次改配置都重启进程；注意它默认关闭，且意味着 `/-/reload` 端点可被任何能访问 9090 的人调用。

### 用 Grafana 可视化应用指标

如果你在上一步已经把 Prometheus 连到了 Grafana，现在就可以为 prom\_middleware 应用的指标创建 dashboard 和 panel 了。示例见下：

## 3. 用 Github Exporter 监控 GitHub Repo

作为最后一个项目，我决定试用 Prometheus，通过 [github-exporter](https://github.com/infinityworks/github-exporter) 来监控 GitHub repo。要做这件事，你需要 Docker Compose。你可以通过[官网](https://docs.docker.com/docker-for-mac/install/)安装 Docker Hub（其中包含 Docker Compose）。

Docker 跑起来之后，就可以继续下一步——运行下面的 docker 镜像。你可以把 prometheus/prometheus 这个 repo 换成任何你想要的 repo。

```
docker run -d --restart=always -p 9171:9171 -e REPOS="prometheus/prometheus" infinityworks/github-exporter
```

运行这个 docker 镜像之后，你需要把 `github_exporter` 加进 prometheus 配置文件，并通过重新运行 `./prometheus --config.file=prometheus.yml` 重启 prometheus server。

```
- job_name: 'github_exporter'
    scrape_interval: 5s
    static_configs:
        - targets: ['localhost:9171']
```

现在你就可以用 Prometheus 跑查询了。

不幸的是，GitHub 会限制每个 IP 地址的查询次数：未授权用户每小时只能发起 60 次查询。所以我建议你构建自己的 docker 镜像，并提供你的 [github token](https://github.com/settings/tokens/new)。

```
mkdir Prometheus/github_exporter
cd Prometheus/github_exporter
touch docker-compose.yml
code .
```

创建 docker-compose 文件。（更多信息请访问 [github-exporter](https://github.com/infinityworks/github-exporter) 的 README。）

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

运行 docker-compose up，然后访问 <http://localhost:9171/metric> 查看可用指标。

### 用 Grafana 可视化应用指标

再一次：如果你在前面的某个步骤里已经把 Prometheus 作为数据源加到了 Grafana，现在就可以为 github\_exporter 的指标创建 dashboard 和 panel 了。示例见下。

就这样！

如果你有关于如何使用 Prometheus 的其他技巧或窍门，请告诉我们！🙂

## 总结

- **三个项目的价值在「链路」而不是「内容」**：每个项目都完整走一遍 exporter → scrape config → PromQL → Grafana，跑完三次之后 pull 模型就成了肌肉记忆。
- **Prometheus 的默认 target 就是自己**：`localhost:9090` 无需任何配置即可查询，调 PromQL 时可以拿它练手，不必先搭环境。
- **exporter 只有被写进 `scrape_configs` 才会被采集**：新起的进程不会自动出现，必须改配置并重启或 `POST /-/reload`。
- **第三方的速率限制是最常见的「假故障」**：GitHub 未授权每小时 60 次请求，token 不是可选项；类似问题在各类云 API exporter 上都存在。
- **Node Exporter 的端口是 9100 而不是 9090**：原文这里给 9100 配了 9090 的链接，实际访问时以 `9100` 为准。
- 一句话：想理解 Prometheus，就找一个小到半天能跑完的项目，把它从 exporter 一路做到 Grafana 面板。
