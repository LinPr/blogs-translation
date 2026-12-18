# 如何轻松配置 Grafana Loki 与 Promtail 来接收 Heroku 日志

> 原文标题：How to easily configure Grafana Loki and Promtail to receive logs from Heroku
> 原文链接：https://grafana.com/blog/how-to-easily-configure-grafana-loki-and-promtail-to-receive-logs-from-heroku/
> 发布日期：2022-09-20

---

## 核心要点

- Loki 在 commit `0e28452f1` 之后，Promtail 新增了 **`heroku_drain` target**：Promtail 自己变成一个 Heroku HTTPS drain 接收端，从此不需要再写胶水脚本去解析 Heroku 的日志格式。
- 链路是：Heroku 应用产生日志 → LogPlex（Heroku 的日志路由骨干）→ 一条 HTTP 请求打到 Promtail 的公网端点 → Promtail 转换/加工后推给 Loki。
- 最小配置只涉及三个文件：`heroku.yml`（声明用 Dockerfile 构建）、`config.yml`（含 `clients` 与 `heroku_drain` 两段）、`Dockerfile`（拷贝配置并带三个启动参数）。
- 凭据不进仓库：用 `heroku config:set` 注入 `JOB_NAME` / `LOKI_HOST` / `LOKI_TENANT_ID` / `LOKI_TOKEN`，再用 `-config.expand-env=true` 在启动时替换配置里的 `${...}` 占位符。
- 端口必须用 Heroku 注入的 `$PORT`——容器外只能通过这个端口访问；Promtail 的 `heroku_drain.server.http_listen_port` 因此不能写死。
- `JOB_NAME` 必须是 **Prometheus 兼容的命名**，因为它会作为 Loki 的 label 值；最后用 `{job="JOB_NAME"}` 在 Explore 里验证日志是否进来了。

## 导读

Heroku 的日志天生适合被 Loki 接住，但过去这件事必须绕一圈：先写脚本抓 Heroku 的 drain 格式，再想办法转成 Loki 能吃的 push 请求。Promtail 的 `heroku_drain` target 把这一整圈收进了一个可配置的接收端。这篇教程给出完整可复现的三步：在 Heroku 上用容器托管一个 Promtail、把 RealApp 的 drain 指向它、再用 LogQL 验证数据到了。读完你手上会有一个跑得通的配置，以及「哪几个值必须来自环境变量」的清晰认识。

---

Heroku 是一个以简单易用、开箱即支持多种编程语言而闻名的云服务商。当你要消费托管在 Heroku 上的应用日志时，[Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt) 是个很好的选择。但过去，把日志从 Heroku 送到*任意* Loki 实例，都需要写临时脚本（ad-hoc scripts）去对付 Heroku 的日志格式再把它们发出去。这个过程相当费时。

这一切随着 commit [0e28452f1](https://github.com/grafana/loki/commit/0e28452f1f1a9173167640d66abc992c31f23f7b) 改变了：Loki 事实上的客户端 [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/?pg=blog&plcmt=body-txt) 现在包含一个新的 target，可以直接把日志从 Heroku Cloud 送出来。这篇博客会介绍如何配置 Promtail 来接收 Heroku 的日志，并把它们发送到任意 Loki 实例。

## Heroku 日志机制概览

Heroku 允许任何用户通过所谓的 [HTTPS drains](https://devcenter.heroku.com/articles/log-drains#https-drains) 来发送日志。这些 drain 是能理解 Heroku 日志格式、并对外暴露一个 HTTP 端点来接收日志的应用。配置好这样一个应用之后，你只需告诉 Heroku 接收方监听的 URL，日志就会开始往里流。

Promtail 现在引入了一个充当这类 drain 的 target。这意味着只要在 Promtail 的 YAML 配置里启用这个 target，并让它能被公网访问，它就已经准备好接收日志了。

为了更好地理解这个流程：一切都始于某个 Heroku 应用打了条日志。Heroku 云上应用产生的日志条目会被送到一个叫 [LogPlex](https://devcenter.heroku.com/articles/logplex) 的日志骨干。LogPlex 本质上是一个在日志源（producer，比如前面提到的应用）和日志汇聚点（sink，比如我们的 Promtail target）之间的路由器。这行日志最终经由这套投递系统被路由，并被翻译成一次 Heroku 对我们面向互联网的端点发起的 HTTP 请求。收到这个请求后，Promtail 会做转换、按需做一些后处理，然后把它送到配置好的 Loki 实例。

![Heroku 日志进入 Loki 的完整路径：LogPlex 把日志行转成 HTTPS drain 请求打到 Promtail 的公网端点，Promtail 转换并补齐 label 后再 push 给 Loki。](/images/posts/grafana/1012-how-to-easily-configure-grafana-loki-and-promtail-to-receive-logs-from-heroku/01-heroku-drain-flow.svg)

## 搭建前提

在开始讲怎么搭这套方案之前，你需要：

- [Heroku CLI](https://devcenter.heroku.com/articles/heroku-cli#install-the-heroku-cli)，且已登录认证
- Git
- 一个 Heroku 应用；后文称之为 **RealApp**
- 一个已经配好 Loki 数据源的 Grafana 实例

本教程中，每次说到 **RealApp**，指的都是一个正在运行、且我们打算把它的日志送到 Loki 的 Heroku 应用。另外，我们在 Grafana 和 Grafana Loki 实例上用的是 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。同时，我们需要 Grafana Cloud 组织里的管理员权限，以便查看 Loki 实例详情并创建用于发送日志的 API Key。

要找到 Loki 实例的详情，打开 [grafana.com](/)，登录你的组织，在左侧面板里选择你希望接收 Heroku 应用日志的那个 stack。在那里，你会在 **Manage your Grafana Cloud Stack** 这个小标题下看到几张卡片。点击 Loki 卡片下的 **Details** 按钮。

你会看到下面这些信息：

![Grafana Cloud 中 Loki 实例的详情页](https://a-us.storyblok.com/f/1022730/dd4ac22bd8/grafana-cloud-ui-heroku-logs.png)

按这个例子把下面两项抄下来：

- Loki URL Host：`logs-prod3.grafana.net`
- Loki User：`123456`

接着，我们需要一个属于该组织的 Grafana API Key，权限要足够发送指标。如果你已经有了，直接用就行。如果没有，点击上方显示的 **Generate now** 按钮。

会出现类似下面这样的弹窗：

![创建 Grafana Cloud API Key 的弹窗](https://a-us.storyblok.com/f/1022730/9da2af17d5/add-api-key-grafana-cloud-heroku-logs.png)

随便取一个你喜欢的 API Key 名字，并确保 **Role** 是 **MetricsPublisher**。填完之后点 **Create API Key**。

![确认创建 API Key](https://a-us.storyblok.com/f/1022730/1a376cee52/create-api-key-grafana-cloud-heroku-logs.png)

现在把刚创建出来的 API Key 复制下来；后文称之为 **Logs API Key**。

## 如何为 Heroku 日志配置 Grafana Loki 与 Promtail

在进入具体步骤之前，先高层看一下我们要做的事：

1. 新建一个 Heroku 应用来托管我们的 Promtail 实例
2. 配置一个 Heroku drain，把 **RealApp** 的日志导向 Grafana Loki
3. 验证日志确实被接收到了

### 在 Heroku 上托管 Promtail

既然我们的应用就跑在 Heroku 上，那 Promtail 实例也照做。首先，新建一个 Heroku 应用和对应的 git 仓库来托管它。

```
mkdir promtail
cd promtail
git init
heroku apps:create promtail
```

然后，为了简化运行 Promtail 所需的全部配置与环境准备，我们用 Heroku 的容器支持。

`heroku stack:set container`

现在仓库和应用都有了，进入关键部分——配置 Promtail。为此，我们把下面这些文件加进仓库（你也可以直接从 [Loki examples](https://github.com/grafana/loki/tree/main/examples/promtail-heroku) 仓库拷贝）。

**heroku.yml**

```
# Heroku 应用配置，告诉 heroku 要部署什么
build:
  docker:
    web: Dockerfile
```

**config.yml**

```
server:
    http_listen_port: 9080
    grpc_listen_port: 0
    log_level: "info"

positions:
  filename: /tmp/positions.yaml

# 这一段指明日志要写到哪个 Loki 实例。我们会通过环境变量注入
# 具体地址和凭据
clients:
- url: https://${LOKI_TENANT_ID}:${LOKI_TOKEN}@${LOKI_HOST}/loki/api/v1/push

scrape_configs:
# Job 名称，会被注入到每一行日志里
 - job_name: ${JOB_NAME}

# 应用 relabel 以保留 Heroku 内部 label
relabel_configs:
- source_labels: ['__heroku_drain_host']
      target_label: 'host'
- source_labels: ['__heroku_drain_app']
      target_label: 'app'
- source_labels: ['__heroku_drain_proc']
      target_label: 'proc'

# Heroku target 的主配置
  heroku_drain:
    server:
      http_listen_address: 0.0.0.0
      # $PORT 是 Heroku 会自动填充的特殊环境变量，代表从容器外部
      # 可以访问的端口。我们让 promtail 在这个端口上监听 Heroku 日志。
      http_listen_port: ${PORT}
      log_level: info
  # 给每条日志打上我们的 job 名称
    labels: 
      job: ${JOB_NAME}
```

**Docker file**

```
from grafana/promtail:main-c9ef062

# 把上一步创建的 config.yml 拷进容器内部。这样可以简化
# Promtail 实例的配置。
COPY config.yml /etc/promtail/config.yml

# 这三个参数分别告诉 promtail：配置文件在哪；用环境变量对配置文件做插值
# （这是为了避免把 API Key 之类的值硬编码）；最后，在容器启动时把整份
# 配置打印到 STDERR（这对调试很有帮助）。
CMD ["-config.file=/etc/promtail/config.yml", "-config.expand-env=true", "-print-config-stderr"]
```

既然必需的配置文件都加进仓库了，把改动持久化一下：

```
git add .
git commit -m "Adding necessary promtail configuration files"
```

最后，在 Heroku 应用上配好必需的环境变量。有一点很重要：`JOB_NAME` 必须是 [Prometheus 兼容的名字](https://prometheus.io/docs/concepts/data_model/#metric-names-and-labels)。

```
heroku config:set JOB_NAME=
heroku config:set LOKI_HOST=
heroku config:set LOKI_TENANT_ID=
heroku config:set LOKI_TOKEN=
```

现在我们的 Promtail Heroku 应用可以部署了。因为这个应用是用 Heroku 的 Git 模型创建的，直接运行下面这条就能部署：

`git push heroku main`

往 Heroku 的 Git 仓库推送时，你会看到 Docker 构建日志。构建完成后，运行下面这条来跟踪 Promtail 的日志：

```
heroku logs --app promtail
…
2022-08-30T20:22:00.998373+00:00 app[web.1]: level=info ts=2022-08-30T20:22:00.998331535Z caller=target.go:67 component=heroku_drain msg="starting heroku drain target" job=<JOB_NAME>
…
```

如果输出和上面类似，说明 Promtail 已经跑起来了。我们来发点日志。

### 把应用日志发给 Promtail

Promtail 部署好之后，我们只需要告诉 Heroku 把应用日志发到 Promtail。

首先得找到 Heroku 托管我们 Promtail 实例的 URL。运行 `heroku apps:info --app promtail`，找 **Web URL** 字段。后文称之为 **Promtail URL**。这条命令的一个示例输出如下：

```
=== promtail
Auto Cert Mgmt: false
Dynos:          web: 1
Git URL:        https://git.heroku.com/promtail.git
Owner:          pablo.balbi@grafana.com
Region:         us
Repo Size:      0 B
Slug Size:      0 B
Stack:          container
Web URL:        https://promtail.herokuapp.com/
```

现在可以设置 Heroku Drain 了：

`heroku drains:add <Promtail URL>/heroku/api/v1/drain --app <RealApp name>`

> 💡 **译注**：这个 URL 后缀 `/heroku/api/v1/drain` 不是随便定的，它是 Promtail `heroku_drain` target 固定暴露的接收路径；`heroku drains:add` 只是把「往哪里 POST 日志」这件事登记到 Heroku 侧。另外注意 drain 是单向的：Heroku 只会 push，不会重试补偿很久，所以 Promtail 侧一旦挂了，那段时间的日志就是真的丢了——这也是生产上要给 Promtail 配高可用或前置一层接收缓冲的原因。

下图把配置的三层来源摊开，说明每个值最终是从哪来的：

![配置注入的三层：Heroku 环境变量提供值，config.yml 用 ${...} 占位，容器启动参数 -config.expand-env=true 在运行时完成替换。](/images/posts/grafana/1012-how-to-easily-configure-grafana-loki-and-promtail-to-receive-logs-from-heroku/02-config-injection.svg)

### 验证整条链路

先和 **RealApp** 交互一下，让它产生一些日志。然后登录你的 Grafana 实例，在 Explore 里：

1. 选择你的 Grafana Loki 数据源
2. 跑一条简单查询，只看你选的那个 `JOB_NAME`：

`{job="JOB_NAME"}`

你应该能看到来自 RealApp 的日志：

![在 Grafana Loki 里查看到来自 Heroku 的日志](https://a-us.storyblok.com/f/1022730/e38b333093/heroku-logs-ship-to-grafana-loki-with-promtail.png)

## 进一步了解 Heroku Drain、Grafana Loki 与 Promtail

就这样！现在 RealApp 产生的每一行日志都会被送到 Grafana Loki。

需要注意，本教程全程使用的是 Grafana Cloud 托管的 Grafana 和 Grafana Loki 版本，但这套方案在任何部署形态下都能实现。另外，Promtail 并不一定要托管在 Heroku 应用里。只要托管环境能给 Heroku 提供一个可访问的 Promtail 公网 URL，就没问题。

想进一步了解 Heroku Drain，可以看我们的 [Promtail Heroku 抓取文档](https://grafana.com/docs/loki/next/clients/promtail/scraping/#heroku-drain)和 [Promtail Heroku target 配置文档](https://grafana.com/docs/loki/next/clients/promtail/configuration/#heroku_drain)。

---

## 总结

- **关键变化在 Promtail 侧**：`heroku_drain` target 让 Promtail 直接扮演 HTTPS drain，取代了「写脚本抓格式再转发」的老路，这是本文所有配置成立的前提。
- **三个文件缺一不可**：`heroku.yml` 决定构建方式（container stack），`config.yml` 同时描述「往哪写」（`clients`）和「从哪收」（`heroku_drain`），`Dockerfile` 负责把配置带进镜像并开启动时插值。
- **端口和凭据都必须外部化**：`$PORT` 由 Heroku 注入且不可写死，Loki 凭据通过 `heroku config:set` 注入并由 `-config.expand-env=true` 替换，两者都是为了让同一份配置能安全地待在 git 里。
- **`JOB_NAME` 不是随便起的名字**：它会成为 Loki 的 label 值，必须符合 Prometheus 命名规范，否则 relabel 与查询都会出问题。
- **不绑定 Heroku 托管 Promtail**：只要 Promtail 有个 Heroku 能访问到的公网 URL，放在哪儿都行；反过来说，Promtail 不可用期间的日志 Heroku 不会替你补，重要业务要考虑冗余。
