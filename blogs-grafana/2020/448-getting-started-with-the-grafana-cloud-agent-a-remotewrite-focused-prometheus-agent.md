# Grafana Cloud Agent 上手指南：一个专注 remote_write 的 Prometheus agent

> 原文标题：Getting started with the Grafana Cloud Agent, a remote_write-focused Prometheus agent
> 原文链接：https://grafana.com/blog/getting-started-with-the-grafana-cloud-agent-a-remotewrite-focused-prometheus-agent/
> 发布日期：2020-07-03

---

## 核心要点

- v0.4.0 给 Grafana Agent 引入 integrations：内置 `node_exporter` 与 `agent` 两个 exporter，配置里 `enabled: true` 即可抓取并 remote_write，不必自己装 exporter。
- Agent 是 Prometheus 的子集：保留 service discovery、relabeling、WAL 和 remote_write 代码，砍掉查询与本地存储。
- 每个 integration 的原始指标暴露在独立路径 `/integrations/<name>/metrics`，因此可以用不同间隔分别抓取；`agent` 自身的指标在 `/metrics` 和 `/integrations/agent/metrics` 内容一致。
- 手工 scrape config（示例用 `blackbox_exporter`）可与 integrations 并存，但 v0.4.0 里 `remote_write` 必须在 `prometheus.configs` 和 `integrations` 两处各写一遍。
- 只关心指标量时可以关掉 `agent` integration，`node_exporter` 等其它 exporter 照常工作。

## 导读

这篇回答的是「Grafana Agent 到底替我省了哪一步」。结论是：在 v0.4.0 之前它能替你省掉整个 Prometheus server（没有查询、没有 TSDB），但 exporter 还得自己装；v0.4.0 的 integrations 把最常见的两个 exporter 直接编进了 Agent，配置文件写两行就能出指标。读完你会拿到一份可直接抄的 `agent.yaml`、理解 `/metrics` 与 `/integrations/.../metrics` 为什么要分开，以及在需要 `blackbox_exporter` 这类非内置 exporter 时，抓取配置该怎么和 integrations 混着写。

---

> 大家好！我是 Grafana Labs 解决方案工程团队的 Eldin。之前的文章里你可能读过 [Grafana 7 的发布](https://grafana.com/blog/2020/05/18/grafana-v7.0-released-new-plugin-architecture-visualizations-transformations-native-trace-support-and-more/) 或我们的 [Loki 介绍](https://grafana.com/blog/2020/05/12/an-only-slightly-technical-introduction-to-loki-the-prometheus-inspired-open-source-logging-system/)。本周的文章我交给 Éamon，由他来聊 Grafana Agent。—— Eldin

大家好！我是 Éamon。我是解决方案工程团队里比较新的成员，写博客也刚上手，还请多包涵。 :)

今年 3 月我们[介绍了 Grafana Agent](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/)，一个以 remote_write 为核心的 [Prometheus](https://grafana.com/oss/prometheus/) agent。Grafana Agent 是 Prometheus 的一个子集，没有任何查询能力和本地存储，但用的是 Prometheus 里同一套 service discovery、relabeling、WAL 和 remote_write 代码。

在最近的大版本 [v0.4.0](https://github.com/grafana/agent/releases/tag/v0.4.0) 中，Grafana Agent 开始支持 "integrations"！integration 是内嵌的 exporter，可以替你抓取指标并 remote_write，于是你既不用配 Prometheus，也不用自己装 exporter。大体上可以把它们理解成「简单模式」的 exporter。

这个版本支持两个 integration：

- node_exporter：让 Agent 从一台基于 UNIX 的主机上抓取指标
- agent：让 Agent 抓取自身的指标

除此之外，你仍然可以手工配置 exporter，然后在同一份 Agent 配置里按常规方式抓取它们。

今天我演示两个 Agent 的基础配置示例，更进阶的用法留到后续文章。

## 示例 1：配置 node_exporter 与 agent

第一个示例涉及上面提到的两个新 integration。我用本地机器作为 Agent 的运行目标，这套做法对任何 UNIX / Linux 机器都适用。我也会把指标发到 [Grafana Cloud](https://grafana.com/products/cloud/) 的 Prometheus 端点，但正像 Robert Fratto 在[上一篇博客](https://grafana.com/blog/2020/03/18/introducing-grafana-cloud-agent-a-remote_write-focused-prometheus-agent-that-can-save-40-on-memory-usage/)里提到的，你的目标可以是任何兼容 `remote_write` 的端点。

首先，把 agent 下载到机器上。作为参照，我这台机器的主机名是 `grafana-labs-eamon`。

我取的是[最新 release](https://github.com/grafana/agent/releases)：

```
wget https://github.com/grafana/agent/releases/download/v0.4.0/agent-linux-amd64.zip
unzip agent-linux-amd64.zip
```

接下来只需要给 agent 写一份基础配置文件。

下面这份示例基本完整，只有两处要你自己填：如果你用的不是 Grafana Cloud，需要换成自己的 `prometheus_remote_write` URL；以及你自己的用户名/密码（API key）。

```
server:
  log_level: info
prometheus:
  wal_directory: /tmp/wal
  global:
    scrape_interval: 15s
integrations:
  agent:
    enabled: true
  node_exporter:
    enabled: true

  prometheus_remote_write:
   - url: https://prometheus-us-central1.grafana.net/api/prom/push
     basic_auth:
       username:
       password:
```

我把它存成 `agent.yaml`，文件名其实随意。

然后执行 agent，把配置文件传进去：

```
./agent-linux-amd64 -config.file agent.yaml
```

如果一切正常，屏幕上会滚过一大堆与 `agent`、`node_exporter` 两个 integration 相关的消息，每个 integration 的消息最后都以 `Done replaying WAL` 收尾。看到这行，就说明指标在本地和 Prometheus 端点上都已经可用。

不过我还是想验证一下，先看本地的指标端点。服务器默认端口是 12345，所以访问 <http://localhost:12345/metrics>：

你会看到现在有一批以 `agent_` 为前缀的指标。这很好，说明 agent 正在产出指标。

用惯了 `node_exporter` 的人可能会凑近看一眼然后问：「行，那 node exporter 的指标在哪？」

问得好。使用 Agent 的 integrations 时，每个 integration 的指标其实都在各自略有不同的路径下，这样它们才能被分别抓取。举例来说，`node_exporter` 的指标可以配成每 5 分钟抓一次，而 `agent` 的指标每 1 分钟抓一次。

所以要找 `node_exporter` 的原始指标，我去 <http://localhost:12345/integrations/node_exporter/metrics>。

这时你可能会说：「Éamon，你不是说 agent 指标本身也是一个 integration 吗？它为什么不在类似的路径下？」

答案是它其实**两个**路径都有：根路径 `/metrics` 和 `/integrations/agent/metrics`，内容完全一致。

那么，既然确认了指标在本地已被暴露，我想看看能不能在 Grafana Cloud 上看到它们。

对于 Agent 自身的指标，我用的是 Robert 那份示例 dashboard 的改版，[在这里](https://github.com/grafana/agent/blob/master/example/docker-compose/grafana/dashboards/agent.json)。我只把 `instance` 改成了 `agent_hostname`，这样显示的是真实主机名而不是 localhost 地址。等我们再打磨一下，会把最终版放到 [https://grafana.com/grafana/dashboards](https://grafana.com/grafana/dashboards) 站点上；在那之前，你想试的话可以直接用这份。

我的效果是这样的：

从这里我能判断 Agent 在正常工作，我也在收到它的指标。

接下来看 node_exporter。

我拿了一份现成的 "Node Exporter for Prometheus" dashboard，把面板和 dashboard 变量改成用 `agent_hostname`。理想情况下，把 Agent 和非 Agent 的 node_exporter 指标放进同一个视图会更省事。我们内部会去找方案，但目前这样做已经够用。

来看一眼！

很好！一份极简的配置文件，我就让 Grafana Agent 既发送自身的指标、也发送整台机器的指标，而 `node_exporter` integration 是它自动帮我装好的。

如果你想拿我的 dashboard 作参考，可以在[这里下载](https://grafana.com/grafana/dashboards/12558)。

**注意：** 如果你在意发送的指标量，随时可以关掉 `agent` integration，只在排障时启用。其它 exporter 不受影响。

## 示例 2：添加手工抓取配置

今天第二个示例是给配置加上一段手工 scrape config，针对的东西现在还不是自动 integration（将来可能是）。

我选了 [`blackbox_exporter`](https://github.com/prometheus/blackbox_exporter)。这个 exporter 的用途是通过 HTTP、HTTPS、DNS、TCP 和 ICMP 探测端点。

所以我要做的是：

- 下载并配置 blackbox_exporter。
- 启动这个 exporter。
- 在 agent 配置里加上针对它的 scrape config。
- 重启 agent，确认指标在 Grafana Cloud 里可见。

先下载并解压[最新 release](https://github.com/prometheus/blackbox_exporter/releases)：

```
wget https://github.com/prometheus/blackbox_exporter/releases/download/v0.17.0/blackbox_exporter-0.17.0.linux-amd64.tar.gz
tar xvf blackbox_exporter-0.17.0.linux-amd64.tar.gz
cd blackbox_exporter-0.17.0.linux-amd64
```

接着写一份很简单的配置文件（只做 http），存为 `blackbox-grafana.yaml`：

```
modules:
  http_2xx:
    prober: http
    timeout: 5s
    http:
      valid_http_versions: ["HTTP/1.1", "HTTP/2.0"]
      valid_status_codes: []  # Defaults to 2xx
      method: GET
      headers:
        Host: grafana.com
        Accept-Language: en-US
        Origin: grafana.com
      no_follow_redirects: false
      fail_if_ssl: false
      fail_if_not_ssl: false
      fail_if_body_matches_regexp:
        - "Could not connect to database"
      fail_if_header_matches: # Verifies that no cookies are set
        - header: Set-Cookie
          allow_missing: true
          regexp: '.*'
      fail_if_header_not_matches:
        - header: Access-Control-Allow-Origin
          regexp: '(\*|grafana\.com)'
      tls_config:
        insecure_skip_verify: false
      preferred_ip_protocol: "ip4" # defaults to "ip6"
      ip_protocol_fallback: false  # no fallback to "ip6"
```

现在用这份配置启动 `blackbox_exporter`：

```
/blackbox_exporter --config.file blackbox-grafana.yaml
```

如果一切正常，输出的最后一行类似这样：

```
level=info ts=2020-07-01T19:46:15.018Z caller=main.go:369 msg="Listening on address" address=:9115
```

接着访问 <http://localhost:9115>，确认 exporter 在本地可达。

可以看到目前还没有任何 probe，于是我手工触发一次：访问 <http://localhost:9115/probe?target=grafana.com&module=http_2xx>。

结果如下：

注意最下面的 `probe_success 1`，说明探测成功了！

主页上也反映了这一点。

下一步，把 scratch config 加到 Agent 里，让这次探测被定期执行。

```
server:
  log_level: info
prometheus:
  wal_directory: /tmp/wal
  global:
    scrape_interval: 15s
  configs:
    - name: agent
      host_filter: false
      scrape_configs:
        - job_name: 'blackbox'
          metrics_path: /probe
          params:
            module: [http_2xx]  # Look for a HTTP 200 response.
          static_configs:
            - targets:
              - grafana.com    # Target to probe with http.
          relabel_configs:
            - source_labels: [__address__]
              target_label: __param_target
            - source_labels: [__param_target]
              target_label: instance
            - target_label: __address__
              replacement: 127.0.0.1:9115  # The blackbox exporter's real hostname:port.
      remote_write:
        - url: https://prometheus-us-central1.grafana.net/api/prom/push
          basic_auth:
            username:
            password:
integrations:
  agent:
    enabled: true
  node_exporter:
    enabled: true

  prometheus_remote_write:
   - url: https://prometheus-us-central1.grafana.net/api/prom/push
     basic_auth:
       username:
       password:
```

注意：目前必须在两处都写 `remote_write` 段，后续版本会改掉这一点。

重启 agent 进程后，可以看到探测在被反复执行。

最后导入 [Blackbox Exporter Quick Overview](https://grafana.com/grafana/dashboards/11529) dashboard，就成这样了。

> 💡 **译注**：这段 relabel 是 `blackbox_exporter` 的固定套路，值得拆开看。scrape 目标写在 `targets` 里的是**被探测的地址**（`grafana.com`），但真正要抓的 HTTP 端点其实是 exporter 自己的 `/probe?target=...&module=...`。第 1、2 条 relabel 把 `__address__` 的值搬进 URL 参数 `__param_target`、再存成 `instance` 标签，这样面板上显示的是被探测的站点而不是 exporter 地址；第 3 条才把 `__address__` 改写成 `127.0.0.1:9115`——即 exporter 的真实位置。三条合起来的效果是：Prometheus 以为在抓 `grafana.com`，实际请求打到了出口的 exporter 上。手写这份配置容易漏掉任何一条，漏了第 3 条全家都抓不到，漏了第 2 条所有 probe 会挤在同一个 `instance` 值下。

这里我想指出 Agent integration 与手工配置的差别。可以看到配 `node_exporter` 比配 `blackbox_exporter` 省了多少事。这就是 integrations 的目的：把常见的配置打包进 Agent 本身，让它们实现起来简单得多。

正如前面所说，未来 Agent 会加入更多 integration，可以留意这些改进！

下图是这两条路径在数据流上的位置：

![Grafana Agent 的抓取与发送链路：integrations 内的 exporter 和手工 scrape config 共用同一个 WAL，再由 remote_write 统一推到 Prometheus 兼容端点。](/images/posts/grafana/448-getting-started-with-the-grafana-cloud-agent-a-remotewrite-focused-prometheus-agent/01-flow.svg)

## 结语

回顾一下：

- Grafana Agent 让你不必跑完整的 Prometheus server，就能用接近 Prometheus 的配置来获取/抓取/发送指标。
- 它内置两个 integration，自动完成 `agent` 指标与 `node_exporter` 指标的配置。
- 你熟悉的 Prometheus 手工 scrape config 仍然可以与 integrations 一起使用；本篇用了 `blackbox_exporter` 作例子。
- 更多 integration 正在路上！

一些 Agent 相关资源：

- [Grafana Agent 文档](https://github.com/grafana/agent/blob/master/docs/README.md)
- [为 Agent 创建配置文件](https://grafana.com/docs/agent/latest/configuration/create-config-file/)
- [Agent 配置参考](https://grafana.com/docs/agent/latest/configuration)

今天就到这里！后续还会有更多关于 Grafana Agent 的文章，我们会试一些更进阶的配置！

Cheers.

感谢 Robert 和 Eldin 帮忙审阅这篇文章，并不断纠正我。 :)

---

## 总结

- **v0.4.0 的增量是「少装一个进程」，不是「多一个功能」**：integrations 把 `node_exporter` 编进了 Agent 二进制，省掉独立 exporter 的部署与版本管理，抓取逻辑本身还是 Prometheus 那套。
- **理解 Agent 的边界**：它没有查询引擎也没有本地 TSDB（只有 WAL 缓冲），所以 Grafana 里的查询全部落在 remote_write 的目标端点上；一旦网络断连，能保住的是 WAL 目录里的未发送数据，而不是可查询的历史。
- **`/metrics` 与 `/integrations/<name>/metrics` 要分清**：前者是 agent 自身指标（同时也在 `/integrations/agent/metrics`），后者的每个路径对应一个 integration 的原始指标，拆分路径正是为了给不同 integration 配不同 `scrape_interval`。
- **v0.4.0 的配置坑**：`remote_write` 要在 `prometheus.configs[].remote_write` 和 `integrations.prometheus_remote_write` 两处各写一遍，漏一处就有一半指标发不出去；作者已注明后续版本会合并。
- **手工 exporter 仍是常态**：只有两个 integration 时，`blackbox_exporter` 这类目标仍要先起进程、再写 scrape config，relabel 三件套（`__param_target` / `instance` / `__address__`）不能省。
