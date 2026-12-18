# 如何用 OpenTelemetry Collector 的 Fluent Forward 与 Filelog receiver 把日志送到 Grafana Loki

> 原文标题：How to send logs to Grafana Loki with the OpenTelemetry Collector using Fluent Forward and Filelog receivers
> 原文链接：https://grafana.com/blog/how-to-send-logs-to-grafana-loki-with-the-opentelemetry-collector-using-fluent-forward-and-filelog-receivers/
> 发布日期：2022-06-24

---

## 核心要点

- 用 `otelcol-contrib` v0.49.0 起的二进制，一条 `logs` pipeline 就能同时接 `fluentforward` 和 `filelog` 两个 receiver。
- `fluentforward` 在 `127.0.0.1:24224` 起一个 TCP server，接 Fluent Forward 协议；Docker 用 `--log-driver=fluentd` 直接把容器 stdout 灌进来，不需要额外的采集 agent。
- `filelog` 用 `include: [/var/log/*.log]` 尾随文件；它产出的记录属性名是 `log.file.name`，含点号，**不能**直接当 Loki label。
- Loki 只接受匹配 `^[a-zA-Z_]*$` 的 label 名，所以必须在 exporter 的 `labels.attributes` 里做一次重命名映射，例如 `log.file.name: "filename"`。
- 属性名本身合法时（`container_name`、`container_id`）映射值留空字符串即可，不需要写同名字符串。
- 目标 endpoint 形如 `https://<User>:<API Key>@logs-prod-eu-west-0.grafana.net/loki/api/v1/push`，在 Grafana Cloud 里生成 API Key 后直接可用。

## 导读

这篇是一个可以直接照抄的配置指南：把容器日志和系统日志都收进 OpenTelemetry Collector，再推给 Grafana Cloud 上的 Loki。它真正有价值的地方不在 YAML 本身，而在两个细节——为什么 Docker 侧不用装 agent，以及为什么 filelog 的属性名必须被重命名才能变成 Loki label。弄懂这两点，你就能把同一套配置推广到其他 receiver 上。

---

本指南会搭建一个 OpenTelemetry Collector，让它收集日志并发送到运行在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 里的 [Grafana Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)。

我们会看两个通过 OpenTelemetry Collector 向 Loki 发送日志的例子。第一个用 [Fluent Forward receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/fluentforwardreceiver) 收集容器日志。第二个用 [Filelog receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/filelogreceiver) 收集系统日志。

## 前置条件

开始之前，需要先有 Grafana Loki 和 Grafana 在跑。你可以自己下载并运行 [Loki](https://github.com/grafana/loki) 和 [Grafana](https://github.com/grafana/grafana)，也可以用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)——它有慷慨的永久免费套餐，也有适配各种场景的方案，今天就可以[注册](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。本指南走 Grafana Cloud 这条路。

### 设置 Grafana Cloud 账号

如果你已经有 Grafana Cloud 账号，直接登录；否则[注册一个免费账号](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)。

打开 [https://grafana.com/](https://grafana.com/?pg=how-to-send-logs-to-grafana-loki-with-the-opentelemetry-collector-using-fluent-forward-and-filelog-receivers&plcmt=in-text)，点击 **My Account**。向下滚动到 **Manage your Grafana Cloud Stack** 区域。找到 **Loki** 区块，点击 **Send Logs** 按钮。

向下滚动到 **Sending logs from a standalone host** 区域。点击 **Generate now** 链接生成 API Key。

你会看到一个带 **Create an API Key** 表单的弹窗。输入 key 名称，并在下拉框里选择 **Metrics Publisher** 角色。API Key 生成后，配置示例里的 client URL 会被改写，正确的 API Key 会替换掉原来的占位字符串。复制这个 URL：`https://<User>:<API Key>@logs-prod-eu-west-0.grafana.net/loki/api/v1/push`。稍后我们会把它写进 OpenTelemetry Collector 的配置文件。

### 下载最新版 OpenTelemetry Collector

你可以在 [GitHub](https://github.com/open-telemetry/opentelemetry-collector-releases/releases/tag/v0.49.0) 上下载 v0.49.0 或更新版本（如果有的话）对应大多数架构/操作系统的二进制。

本指南以 Mac OS 为例：

```
$ wget https://github.com/open-telemetry/opentelemetry-collector-releases/releases/download/v0.49.0/otelcol-contrib_0.49.0_darwin_amd64.tar.gz
$ gunzip -c otelcol-contrib_0.49.0_darwin_amd64.tar.gz | tar xopf -
```

## Fluent Forward receiver

这个 receiver 会起一个 TCP server，通过 [Fluent Forward 协议](https://github.com/fluent/fluentd/wiki/Forward-Protocol-Specification-v1)接收事件。在这个例子里，我们会从 Docker 容器收集日志并发送到 Grafana Loki。

### 准备 OpenTelemetry Collector 配置文件

创建文件 config.yaml：

```
receivers:
    fluentforward:
        endpoint: 127.0.0.1:24224

processors:
    batch:

exporters:
    logging:
        logLevel: debug

    loki:
        endpoint: "https://<User>:<Your Grafana.com API Key>@logs-prod-eu-west-0.grafana.net/loki/api/v1/push"
        tenant_id: "example1"
        labels:
            attributes:
                container_name: ""
                container_id: ""
service:
    pipelines:
        logs:
            receivers: [fluentforward]
            processors: [batch]
            exporters: [logging, loki]
```

属性 `container_name` 和 `container_id` 本身就是合法的 Loki label，所以不需要映射，留空字符串即可。然后运行：

```
$ ./otelcol-contrib --config ./config.yaml
```

现在 OpenTelemetry Collector 就跑起来了。

### 让 Docker 容器把日志发给 Grafana Loki

我们来跑一个 Ubuntu 镜像的 Docker 容器，它会每秒向 stdout 打一行日志。

Mac OS 和 Windows：

```
$ docker run --rm --log-driver=fluentd --log-opt fluentd-address=host.docker.internal:24224 ubuntu sh -c "while true; do echo Hi Loki \$(date); sleep 1; done"
```

> 💡 **译注**：这里没有装任何采集 agent，关键在于 Docker 的 `fluentd` log driver 会在 dockerd 内部把容器 stdout **直接按 Fluent Forward 协议**转发到配置的地址，所以 Collector 只是坐在那个地址上收包。这也是这篇指南最值得记住的一点：`fluentforward` receiver 解决的是「日志已经在网络上了，怎么接住」，而 `filelog` 解决的是「日志还在磁盘上，怎么读出来」——两者不是替代关系，而是对应两种不同的日志产生位置。

现在你可以在 Grafana Cloud 里打开 Grafana，进入 Explore，选择 Loki，就能看到日志了。

## Filelog receiver

Filelog receiver 会尾随并解析文件里的日志。在这个例子里，我们会尾随系统日志并发送到 Grafana Loki。

### 准备 OpenTelemetry Collector 配置文件

创建文件 config.yaml：

```
receivers:
    filelog:
        include: [/var/log/*.log]

processors:
    batch:

exporters:
    logging:
        logLevel: debug

    loki:
        endpoint: "https://<User>:<Your Grafana.com API Key>@logs-prod-eu-west-0.grafana.net/loki/api/v1/push"
        tenant_id: "example2"
        labels:
            attributes:
                log.file.name: "filename"
service:
    pipelines:
        logs:
            receivers: [filelog]
            processors: [batch]
            exporters: [logging, loki]
```

这里我们指定了属性映射 `log.file.name: "filename"`。因为 Loki 只接受匹配 `^[a-zA-Z_]*$` 的 label，所以我们需要提供从记录属性名到 Loki label 的映射。映射结果可以是任何匹配该正则的字符串，我选了 `"filename"`。

然后运行：

```
$ ./otelcol-contrib --config ./config.yaml
```

现在你可以在 Grafana Cloud 里打开 Grafana，进入 Explore，选择 Loki，就能看到日志了。

## 同时使用 Fluent Forward 和 Filelog receiver

OpenTelemetry Collector 可以同时使用多个 receiver。两个 receiver 都配上的配置长这样：

```
receivers:
  filelog:
    include: [/var/log/*.log]
  fluentforward:
    endpoint: 127.0.0.1:24224

processors:
  batch:

exporters:
  logging:
    logLevel: debug

  loki:
    endpoint: "https://<User>:<Your Grafana.com API Key>@logs-prod-eu-west-0.grafana.net/loki/api/v1/push"
    tenant_id: "example2"
    labels:
      attributes:
        log.file.name: "filename"
      container_id: "",
      container_name: ""
service:
  pipelines:
    logs:
      receivers: [filelog, fluentforward]
      processors: [batch]
      exporters: [logging, loki]
```

然后运行：

```
$ ./otelcol-contrib --config ./config.yaml
```

（译注：上面这段混合配置在原文里就写歪了——`container_id`、`container_name` 被放在了 `labels` 下，而不是 `labels.attributes` 下，并且值写成了带尾逗号的 `"",`。要照抄的话，请把这两行缩进到 `attributes` 层，并去掉逗号。）

现在你可以在 Cloud 里打开 Grafana，进入 Explore，选择 Loki，就能看到同时来自 Fluent Forward 和 Filelog receiver 的日志。

下图把两条链路放在一起，注意它们在 Collector 内部汇入同一条 `logs` pipeline：

![fluentforward 走网络（Docker fluentd driver 推过来），filelog 走本地文件（尾随 /var/log/*.log），两者在 Collector 的 logs pipeline 里会合，经 batch processor 后由 loki exporter 推到 Grafana Cloud。](/images/posts/grafana/955-how-to-send-logs-to-grafana-loki-with-the-opentelemetry-collector-using-fluent-forward-and-filelog-receivers/01-two-receivers.svg)

## 小结

本指南给出了配置 OpenTelemetry Collector 所需的全部步骤：用 Fluent Forward 和 Filelog receiver 收集容器日志与系统日志，并把它们发送到 Grafana Cloud 里的 Grafana Loki。

这应该是采用 OpenTelemetry Collector 收集日志的一个不错的起点。OpenTelemetry Collector 还可以用于配合 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 做[分布式追踪](https://grafana.com/blog/2021/09/23/intro-to-distributed-tracing-with-tempo-opentelemetry-and-grafana-cloud/?pg=how-to-send-logs-to-grafana-loki-with-the-opentelemetry-collector-using-fluent-forward-and-filelog-receivers&plcmt=in-text)，以及[收集指标](https://grafana.com/blog/2022/05/10/how-to-collect-prometheus-metrics-with-the-opentelemetry-collector-and-grafana/?pg=how-to-send-logs-to-grafana-loki-with-the-opentelemetry-collector-using-fluent-forward-and-filelog-receivers&plcmt=in-text)，把你的可观测性故事补齐。

*如果你还没用上 Grafana Cloud——上手可观测性最省事的方式——* *[现在注册即可获得 Grafana Cloud Pro 的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)，包含不限量的 metrics、logs、traces 和用户、长期保留，以及一个企业版插件的使用权限。*

---

## 总结

- **两个 receiver 对应日志的两种位置**：`fluentforward` 接的是「已经被推到网络上」的日志（Docker 的 fluentd log driver 在 dockerd 内部完成转发），`filelog` 接的是「还躺在磁盘上」的日志（尾随 `/var/log/*.log`）。选哪个取决于日志从哪里产生，不是性能取舍。
- **最容易踩的坑是 label 命名**。Loki 的 label 名必须匹配 `^[a-zA-Z_]*$`，而 filelog 的记录属性叫 `log.file.name`，带点号，直接当 label 会被拒。必须写 `log.file.name: "filename"` 这样的显式映射。
- **映射值留空是合法的简写**。属性名本身合法时（`container_name`、`container_id`），`attributes` 里写空字符串即可，不必重复写一遍名字。
- **一条 pipeline 可以挂多个 receiver**。`receivers: [filelog, fluentforward]` 让两类日志汇入同一个 `logs` pipeline，共用同一个 batch processor 和 loki exporter——这样 tag、tenant、label 策略只需要维护一份。
- **`tenant_id` 别照抄**。示例里的 `tenant_id: "example1"` / `"example2"` 在 Grafana Cloud 多租户场景下会决定数据落在哪个租户，混合配置时把两个示例的 `example2` 抄过去，会让两条链路的日志落到同一个租户里——这未必是你想要的。
