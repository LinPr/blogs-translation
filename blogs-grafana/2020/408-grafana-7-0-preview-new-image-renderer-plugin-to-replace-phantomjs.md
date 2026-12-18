# Grafana 7.0 预览：用新的 image renderer 插件取代 PhantomJS

> 原文标题：Grafana 7.0 preview: New image renderer plugin to replace PhantomJS
> 原文链接：https://grafana.com/blog/grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs/
> 发布日期：2020-05-08

---

## 核心要点

- Grafana 7.0 彻底移除内置的 PhantomJS 渲染器，此后 Grafana 不再自带任何图片渲染能力，必须另装 Grafana Image Renderer 插件。
- PhantomJS 项目已于 2018 年 3 月被维护者宣布终止，Grafana 仓库里累计约 200 个 issue 与它相关，多为现代 Web 技术不兼容与安全问题。
- 新插件基于 headless Chromium，可装成 Grafana 本地插件（独立进程），也可以跑成远程渲染服务（Docker 或独立应用）。
- 渲染是重资源操作，官方建议至少准备几 GB 内存；扩容方式不是加大单机，而是加实例数 + 前置负载均衡，Grafana Cloud 就是这么做的。
- 默认「每个请求起一个 headless 浏览器」容易被 DDoS 打穿，改成 `clustered` 模式后，Grafana Cloud 的平均渲染时间为 1–5 秒。
- v2.0.0 已修复「未启用 IPv6 就渲染失败」的问题；ARM 架构仍然不支持。

## 导读

这篇文章回答的是 Grafana 7.0 升级前最实际的一个问题：我一直用「分享面板图片」「告警附截图」这些功能，升级之后它们还能用吗？答案是不能直接用——PhantomJS 被整体摘掉，渲染改成由外部服务完成，需要你在升级前把 Grafana Image Renderer 装好、把 `GF_RENDERING_SERVER_URL` 和 `GF_RENDERING_CALLBACK_URL` 配好。读完你会得到一份可直接抄的 Docker Compose 配置、一张讲清「Grafana 和渲染服务为什么要互相能访问」的链路图，以及在生产环境上跑这套东西时的扩容、监控与已知坑。

---

很多 Grafana 用户会导出 dashboard panel 的图片。这个功能支撑着另一个很有价值的场景：告警触发时附上一张渲染好的 panel 图，方便你一眼看出生产环境是不是要出事了。

从 Grafana v2.0 引入「服务端把 dashboard panel 渲染成图片」的支持开始，[PhantomJS](https://phantomjs.org/) 就一直作为内置的 image renderer 承担这项工作。在即将发布的 7.0 版本里，我们会移除 PhantomJS，换成一个新的 image renderer 插件。这篇博客会讲清楚：为什么要做这个改动、这个改动对你意味着什么、升级到 7.0 之前要怎么准备，以及一些新特性的亮点和推荐的最佳实践。

## 一点背景

到目前为止，Grafana 的 GitHub 仓库里累计有[约 200 个 issue](https://github.com/grafana/grafana/issues?q=is%3Aissue+phantomjs+)提到 PhantomJS。其中很多是 bug 和安全相关的问题，主要原因是 PhantomJS 在支持现代 Web 技术方面已经力不从心。这些年来，在 Grafana 里维护 PhantomJS 支持简直是一场噩梦。移除 PhantomJS 支持一直是 Grafana 项目的高优先级事项，而到了 2018 年 3 月、PhantomJS 维护者[宣布](https://github.com/ariya/phantomjs/issues/15344)项目终止之后，这件事就更加紧迫了。

从那之后，我们一直在往「移除 PhantomJS」的方向推进。2019 年 10 月 Grafana v6.4 发布时，我们[宣布](https://grafana.com/blog/2019/10/02/grafana-v6.4-released/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text#phantomjs-deprecation)废弃 PhantomJS。本月即将发布的 Grafana v7.0 会移除所有 PhantomJS 支持，也就是说 Grafana 将不再内置任何 image renderer。

## 认识 Grafana Image Renderer 插件

作为 PhantomJS 的替代品，我们开发了 [Grafana Image Renderer 插件](https://grafana.com/grafana/plugins/grafana-image-renderer?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)。它运行在后端，用 headless 浏览器（Chromium/Chrome）把 panel 和 dashboard 渲染成 PNG 图片。

这个插件从 2018 年 6 月 Grafana v5.2.0 发布时就得到了支持；不过当时要用它，你必须自己从源码构建。2019 年 8 月，插件正式发布并上架 [grafana.com](https://grafana.com/grafana/plugins?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)，你可以用 [Grafana CLI](https://grafana.com/docs/grafana/latest/administration/cli/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text#grafana-cli) 工具安装。一个月后，[Grafana Image Renderer Docker 镜像](https://hub.docker.com/r/grafana/grafana-image-renderer)的第一个官方版本发布。

插件有两种装法：作为 Grafana 插件装在本机，与 Grafana 并排跑在它自己的进程里；或者作为远程渲染服务运行，用 Docker 托管，也可以当独立应用跑。

> 💡 **译注**：为什么非要拆成两个进程？PhantomJS 当年是嵌在 Grafana 二进制里的一个库，渲染时的内存泄漏、崩溃、CPU 飙高都会直接拖垮整个 Grafana 进程——图没渲染出来，连 dashboard 都打不开了。换成外部服务之后，渲染器崩溃只影响图片导出，Grafana 本体不受牵连；更重要的是它可以独立扩容、独立滚动升级，还能让多个 Grafana 实例共享同一个渲染池。代价是网络变成必须打通的依赖：`server_url` 让 Grafana 找到渲染器，`callback_url` 让渲染器反过来找到 Grafana，两个方向少一个都渲染不出图。

## 用 Docker 安装并配置服务

这个例子里我们用 [Docker Compose](https://docs.docker.com/compose/)，因为它能把「各个部分怎么拼在一起」讲得最清楚。

我们把下面这个 `docker-compose.yaml` 放在名为 `example` 的目录里。这份 Docker Compose 文件包含两个 service：Grafana 和 Grafana Image Renderer。

```
version: "2"

services:
    grafana:
        image: grafana/grafana:7.0.0-beta1
        ports:
            - 3000
        environment:
            GF_RENDERING_SERVER_URL: http://renderer:8081/render
            GF_RENDERING_CALLBACK_URL: http://grafana:3000/
            GF_LOG_FILTERS: rendering:debug
    renderer:
        image: grafana/grafana-image-renderer:2.0.0-beta1
        ports:
            - 8081
        environment:
            ENABLE_METRICS: "true"
```

用下面的命令启动容器：

```
> cd example
> docker-compose up -d
Creating network "example_default" with the default driver
Creating example_renderer_1 ... done
Creating example_grafana_1  ... done
```

这同时会创建一个内部网络，Grafana 和渲染服务可以在其中用 DNS 名互相访问。DNS 名就是 Docker Compose 文件里的 service 名：`grafana` 和 `renderer`。因此我们通过环境变量 [GF\_RENDERING\_SERVER\_URL](https://grafana.com/docs/grafana/latest/installation/configuration/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text#server-url) 把渲染服务的地址配成 <http://renderer:8081/render>。Grafana 调用渲染服务时，会把「要拿去渲染的 URL」一并传过去。这个 URL 默认是 <http://localhost:3000>（由 Grafana 配置决定）。所以我们又通过环境变量 [GF\_RENDERING\_CALLBACK\_URL](https://grafana.com/docs/grafana/latest/installation/configuration/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text#callback-url) 把它改成回调地址 <http://grafana:3000/render>。

下图是这套配置下渲染请求的往返链路：

![渲染请求的往返：Grafana 把请求发给渲染服务，渲染服务用 headless Chromium 打开 callback_url 指向的面板页面，截图后把 PNG 返回给 Grafana。](/images/posts/grafana/408-grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs/01-render-flow.svg)

为了能从外部访问内部网络里的 Grafana 和渲染服务，你需要查一下它们的 IP 地址。可以用下面的命令检查 Docker 网络、找到 IP：

```
> docker network inspect example_default
...
"Containers": {
            "471e6dbc3583ed3ace167ff1f3c1a8e9a46ed2ef2aaf9b31a52d761a580ff246": {
                "Name": "example_grafana_1",
                "EndpointID": "99a1c053642b1a3a6b05530650ce7c75c047938a630f1c63ac5996ede87d7951",
                "MacAddress": "02:42:ac:14:00:02",
                "IPv4Address": "172.20.0.2/16",
            },
            "a2317fbf74fb2e5b9589ba50931fab6f3353e40270dba4c533dd355ef0cb4bac": {
                "Name": "example_renderer_1",
                "EndpointID": "a07198def4d5607a953be55ee52594c0b250679b9de6b3efdd0081fd60a1fd03",
                "MacAddress": "02:42:ac:14:00:03",
                "IPv4Address": "172.20.0.3/16",
            }
        },
```

基于上面的输出，我们现在可以在浏览器里分别打开 <http://172.20.0.2:3000> 和 <http://172.20.0.3:8081> 来访问 Grafana 和渲染服务。在 Grafana 里新建一个 dashboard、加一个 panel、保存，然后打开 panel 的上下文菜单选择 `Share`，在 `Link` 标签页里点 `Direct link rendered image` 链接，一个渲染好的 png 图片应该在新的窗口里打开。

出问题时第一件要查的事，是 Grafana 和渲染服务之间的网络连通性。Grafana 必须能访问渲染服务，而渲染服务也必须能访问「发起渲染请求的那个 Grafana 实例」。验证方法之一是用 `curl` 或 `wget` 这类网络工具，从 Grafana 向渲染服务、以及反向各发一个 HTTP 请求。

## 安装插件

插件打包成单个可执行文件，内含 [Node.js](https://nodejs.org/) 运行时和 [Chromium 浏览器](https://www.chromium.org/Home)。这意味着你不需要在系统上预装 Node.js 和 Chromium 才能让它工作。

不过，Chromium 浏览器依赖一些系统库，如果你系统上没装全这些库，渲染时就会报错。更多细节和排障方法，请参考 [Grafana Image Rendering 文档](https://grafana.com/docs/administration/image_rendering/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)。

插件安装步骤见[插件安装文档](https://grafana.com/grafana/plugins/grafana-image-renderer/installation?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)。我们计划在 Grafana v7.0 稳定版本月发布时，补充更多关于配置与监控的说明。

## 建议与最佳实践

如果你用 Docker 跑 Grafana，我们强烈建议你也用 Docker 跑远程渲染服务。在 Grafana 官方 Docker 镜像里安装该插件是不被支持的；不过如果你执意要走这条不推荐的路，这里有[构建自定义 Docker 镜像的说明](https://grafana.com/docs/grafana/latest/administration/image_rendering/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text#run-in-custom-grafana-docker-image)。

由于底层用的是真正的浏览器，它对 CPU 和内存的消耗相当可观。我们建议至少从几 GB 内存起步。

### 横向扩容服务

为了承受更多的渲染请求和更高的负载，我们建议用「增加运行实例数 + 前面挂负载均衡」的方式来横向扩容。

[Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text) 就是这么做的。我们把渲染服务托管在 Kubernetes 上：集群里有一个 deployment，包含多个渲染服务 pod，由前置的 ingress 提供负载均衡。这样一套部署可以为多个 Grafana 实例提供渲染能力。

默认情况下，每个渲染请求都会启动一个新的 headless 浏览器。这让服务容易遭受拒绝服务（DDoS）攻击。在准备把这套东西部署到 Grafana Cloud 时，我们做了一些调研，研究如何防御 DDoS 攻击并优化渲染图片的吞吐量。你可以看这个 [GitHub pull request](https://github.com/grafana/grafana-image-renderer/pull/84)，里面也包含压测结果的细节。

基于这些调研，现在可以通过配置渲染模式（rendering mode）来指定 headless 浏览器实例如何创建。使用 `clustered` 模式时，你可以定义能并发执行的浏览器实例数或 incognito page 数。此外，浏览器实例会在服务启动时预先启动，从而在第一个请求到来时响应更快。在 Grafana Cloud 里我们使用 clustered 模式，并在每个请求上新建一个 incognito page，事实证明吞吐表现不错，平均渲染时间在 1 到 5 秒之间。

在上面那个 Docker Compose 例子的基础上，我们可以加几个环境变量：服务启动时预先打开一个 headless 浏览器实例，然后为每个渲染请求打开一个 incognito page（最多同时 5 个 incognito page）：

```
version: "2"

services:
    grafana:
        image: grafana/grafana:7.0.0-beta1
        ports:
            - 3000
        environment:
            GF_RENDERING_SERVER_URL: http://renderer:8081/render
            GF_RENDERING_CALLBACK_URL: http://grafana:3000/
            GF_LOG_FILTERS: rendering:debug
    renderer:
        image: grafana/grafana-image-renderer:2.0.0-beta1
        ports:
            - 8081
        environment:
            ENABLE_METRICS: "true"
            RENDERING_MODE: clustered
            RENDERING_CLUSTERING_MODE: context
            RENDERING_CLUSTERING_MAX_CONCURRENCY: 5
```

渲染模式的更多说明见[这里](https://github.com/grafana/grafana-image-renderer/blob/master/docs/remote_rendering_using_docker.md#environment-variables)。

### 监控服务

该服务可以配置暴露一个 [Prometheus](https://grafana.com/oss/prometheus/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text) 指标端点。我们发布了一个 [dashboard](https://grafana.com/grafana/dashboards/12203?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)，详细说明了如何用 Prometheus 作为数据源来配置和监控渲染服务。

## 已知问题与限制

从我们收到的 bug 报告来看，在多种架构和平台上支持 headless 浏览器确实很有挑战。但在社区和客户的帮助下，我们已经解决了其中大部分问题。遇到问题时，我们建议先看[排障指南](https://grafana.com/docs/grafana/latest/administration/image_rendering/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text#troubleshoot-image-rendering)。如果没解决，请查看[未关闭的 GitHub issue](https://github.com/grafana/grafana-image-renderer/issues)，或者在你遇到的问题还没被提过的情况下[新开一个 issue](https://github.com/grafana/grafana-image-renderer/issues/new/choose)。有其他疑问可以在 [Grafana Community](https://community.grafana.com/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text) 提问。

- ~~如果没有启用 IPv6，Grafana Image Renderer 插件就无法工作。我们正在研究可能的解决方案。目前的临时方案是改用远程渲染服务。详情请参考这个~~ ~~[GitHub issue](https://github.com/grafana/grafana-image-renderer/issues/48)~~ ~~。~~ 截至本文撰写时的最新版本 v2.0.0 已解决 IPv6 问题。
- Grafana Image Renderer 插件和 Docker 镜像目前不支持 ARM 架构。有一个[开放的 GitHub issue](https://github.com/grafana/grafana-image-renderer/issues/7)在请求 ARM 支持，里面包含一些社区给出的变通建议。我们希望使用 ARM 设备且有此需求的用户去给该 issue 点赞，并分享对你场景有价值的信息。关注度足够的话我们会优先处理。当然，如果有人愿意贡献代码，我们非常欢迎。
- 使用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text) 时，你不需要操心配置和搭建 Grafana Image Renderer——我们替你托管。

## 写在最后

即将发布的 Grafana v7.0 会移除内置的 image renderer（PhantomJS），并以 Grafana Image Renderer 插件替代。我们会继续完善图片渲染相关文档。

7.0 beta 现在已经可用！[点此下载](https://grafana.com/grafana/download/7.0.0-beta1?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)。

看看我们其他 7.0 预览文章：

- [自动网格布局](https://grafana.com/blog/2020/04/23/grafana-v7.0-is-coming-soon-check-out-this-sneak-peek-of-the-auto-grid-layout/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)
- [新的 table panel](https://grafana.com/blog/2020/04/28/grafana-7.0-sneak-peek-new-table-panel-for-dashboards/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)
- [Explore 中的 query history](https://grafana.com/blog/2020/04/30/grafana-7.0-sneak-peek-query-history-in-explore/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)
- [panel inspector](https://grafana.com/blog/2020/05/11/grafana-7.0-sneak-peek-panel-inspector-lets-you-get-raw-data-and-download-as-csv/?pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)

随着 7.0 在 GrafanaCONline 期间正式发布，我们会公布更多消息。想收到更新以及如何收看 GrafanaCONline 直播演讲的信息，请[在此报名](https://grafana.com/about/events/grafanacon/2020/?isource=blog&pg=grafana-7-0-preview-new-image-renderer-plugin-to-replace-phantomjs&plcmt=in-text)。

---

## 总结

- **升级前必须先装渲染器**：7.0 之后 Grafana 本体不再包含图片渲染，`Direct link rendered image`、告警附图和 dashboard 报告都会直接失败，这不是配置问题而是能力被移除。
- **双向网络连通性是第一排查点**：Grafana 要能访问 `GF_RENDERING_SERVER_URL`，渲染器要能访问 `GF_RENDERING_CALLBACK_URL`。两者不通时表现为渲染超时而非报错，很容易被误判成插件没装上。
- **不要用「加大单机」的方式扩容**：headless Chromium 吃 CPU 和内存，正确的做法是加实例 + 前置负载均衡，让多个 Grafana 共享一个渲染池。
- **务必从默认模式切到 `clustered`**：默认每个请求新起一个浏览器，既是吞吐瓶颈也是 DDoS 面；`clustered` 模式预热实例并限制并发，Grafana Cloud 的平均渲染时间因此落在 1–5 秒。
- **仍然存在的限制**：ARM 架构不支持；Docker 官方镜像里装插件不被支持，必须走「独立渲染服务容器」这条路。
