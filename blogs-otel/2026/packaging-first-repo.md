# 在 Linux 主机上一条命令完成 OpenTelemetry 接入

> 原文标题：One-command OpenTelemetry setup on Linux hosts
> 原文链接：<https://opentelemetry.io/blog/2026/packaging-first-repo/>
> 发布日期：文中未注明

---

## 核心要点

- Injector 会在进程启动时自动注入对应语言的 SDK，无需修改应用代码或部署脚本
- OpenTelemetry Injector：注入 SDK 和自动埋点
- 安装后作为系统服务运行，监控新启动的进程，匹配语言类型后自动加载相应的 SDK 和埋点库，无需应用代码或启动脚本改动
- 自动埋点指无需手动编写埋点代码即可采集 Trace、Metric、Log 等遥测数据的技术

## 导读

Injector 会在进程启动时自动注入对应语言的 SDK，无需修改应用代码或部署脚本；OpenTelemetry Injector：注入 SDK 和自动埋点；安装后作为系统服务运行，监控新启动的进程，匹配语言类型后自动加载相应的 SDK 和埋点库，无需应用代码或启动脚本改动。全文分 5 个小节展开。

---

## 作为系统依赖的 OpenTelemetry

为应用和系统接入 OpenTelemetry 的方式，取决于它们运行在哪里。某些环境的自动化程度很高，尤其是 Kubernetes——得益于 OpenTelemetry Operator，以及 AWS Lambda——得益于 OpenTelemetry Lambda layers。

但大量直接运行在 Linux 主机上的 Java、.NET、Node.js 和 Python 应用一直没有这种自动化。给它们做插桩意味着手动下载 agent，再自己配置环境变量。今年 2 月在布鲁塞尔举办的 [OTel Unplugged EU](https://opentelemetry.io/blog/2025/otel-unplugged-fosdem/) 上，有一个诉求反复被提及：清晰的打包、安装与使用路径。大家想要的是：

```sh
{apt|yum} install opentelemetry
```

现在你真的可以这么做了！

## 试一试

`opentelemetry` 包会安装 [OpenTelemetry Injector](https://github.com/open-telemetry/opentelemetry-injector)，同时附带 Java、.NET、Node.js 和 Python 的 OpenTelemetry SDK 与自动插桩包。Injector 会挂入主机上进程的启动流程，为你的应用激活对应的自动插桩——无需修改应用代码或部署脚本。

要跑起来只需三步：安装包、告诉 SDK 遥测数据发往哪里、重启需要插桩的进程。

### 安装包

项目已经[定义了试用步骤](https://github.com/open-telemetry/opentelemetry-packaging#installing)，急性子可以直接看这里：

在 Debian、Ubuntu 及其衍生发行版上，添加 APT 仓库：

```sh
echo "deb [trusted=yes] https://open-telemetry.github.io/opentelemetry-packaging/debian stable main" | sudo tee /etc/apt/sources.list.d/opentelemetry.list
sudo apt update
sudo apt install opentelemetry
```

在 Fedora、RHEL 及其衍生发行版上，添加 YUM 仓库：

```sh
cat <<EOF | sudo tee /etc/yum.repos.d/opentelemetry.repo
[opentelemetry]
name=OpenTelemetry Auto-Instrumentation System Packages
baseurl=https://open-telemetry.github.io/opentelemetry-packaging/rpm/packages
enabled=1
gpgcheck=0
EOF
sudo dnf install opentelemetry
```

你也可以单独安装 `opentelemetry-injector` 包以及你想要监控的语言对应的自动插桩包，它们之间会无缝协作。

阅读[完整说明](https://github.com/open-telemetry/opentelemetry-packaging#installing)，了解更多选项以及数据应发往何处。

### 配置遥测数据发往哪里

开箱即用时，自动插桩会把 OTLP 数据发送到 `localhost`：OTLP/gRPC 用端口 `4317`，OTLP/HTTP 用端口 `4318`。在此基础上你有两种选择。

**让 SDK 直接发送遥测数据**：在 `/etc/opentelemetry/injector/default_env.conf` 中设置 endpoint 和凭据，Injector 会把它们传递给每个被插桩的进程：

```sh
OTEL_EXPORTER_OTLP_ENDPOINT=https://otlp.example.com
OTEL_EXPORTER_OTLP_HEADERS=api-key=REPLACE_ME
```

**在主机上运行一个 Collector**：保留默认的 `localhost` endpoint，在同一台主机上安装 OpenTelemetry Collector，并在 `/etc/otelcol/config.yaml` 中配置它把遥测数据转发到目的地。`opentelemetry` 元包目前并不会安装 Collector 包；请参阅 [Collector 打包](#collector-打包)一节了解这一情况将如何改变。

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OpenTelemetry 用来传输 traces、metrics、logs、profiles 等遥测信号的标准协议，默认走 gRPC（端口 4317）或 HTTP（端口 4318）。

## 由 Packaging SIG 倾力呈现

Packaging SIG 已于 2026 年 5 月正式[成立](https://github.com/open-telemetry/community/blob/898a6d5b4030a806883717dff3382c06d3dbd324/projects/packaging.md)。

> Packaging SIG 的目标是，通过 [OpenTelemetry Injector](https://github.com/open-telemetry/opentelemetry-injector) 注入 SDK 与自动插桩包、[OpenTelemetry eBPF Instrumentation (OBI)](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation) 以及 OpenTelemetry Collector 三者的结合，为运行在（虚拟）主机上的应用提供一种产品化、符合习惯的监控体验。

我们相信 OpenTelemetry 应当有产品的质感，并朝着项目 [Stable By Default 的愿景](https://opentelemetry.io/blog/2025/stability-proposal-announcement/)推进。

我们在 [opentelemetry-packaging](https://github.com/open-telemetry/opentelemetry-packaging) 仓库协作，在 CNCF Slack 的 [#otel-packaging channel](https://cloud-native.slack.com/archives/C0AD17NMBLZ) 讨论，并在 [每周三上午 10:00 PT](https://github.com/open-telemetry/community#sig-packaging) 开会。

欢迎来打个招呼！

## 未来计划（TM）

打包工作还很新。我们近期的路线图上有不少范围、可扩展性以及安全方面的增强。

### 走向生产

仓库目前托管在 GitHub Pages 上。这并非面向生产工作负载的方案，我们会寻找[生产级托管方案](https://github.com/open-telemetry/opentelemetry-packaging/issues/4)。

我们[目前尚未对包签名](https://github.com/open-telemetry/opentelemetry-packaging/issues/23)。我们会找到一种安全的方案，既允许快速发布，又不会引入手工、易错的步骤。

### Collector 打包

接下来我们会把 OpenTelemetry Collector 包加入新仓库。它们目前发布在 [opentelemetry-collector-releases](https://github.com/open-telemetry/opentelemetry-collector-releases)。关注这个 [issue](https://github.com/open-telemetry/opentelemetry-collector-releases/issues/1561) 获取更多信息。

### 更多语言与 OBI

今天，Injector 已能为 Java、.NET、Node.js 和 Python 激活基于 SDK 的自动插桩。

对于那些没有 SDK 自动插桩的语言——比如 Go、Rust、C++——我们将与 [OpenTelemetry eBPF Instrumentation (OBI)](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation) 的伙伴合作，让 OBI 通过 eBPF 对应用进行插桩。

OpenTelemetry Injector 也计划[支持 Ruby](https://github.com/open-telemetry/opentelemetry-injector/issues/367)，因此这在可预见的未来也可能实现！

> 💡 **译注**：eBPF 是 Linux 内核中的可编程虚拟机，允许在内核态以安全方式运行沙箱程序，常用于无需修改应用代码即可观测网络、系统调用等行为。

## 致谢

衷心感谢参与这项工作的所有贡献者。

同样感谢 Packaging SIG 提案和初始实现的所有评审者！

下图示意主机上的 OpenTelemetry 打包方案是如何串起来的：

```
                Linux 主机
  ┌─────────────────────────────────────────────────────────────┐
  │                                                              │
  │   opentelemetry 包安装内容                                    │
  │   ┌──────────────────┐   ┌─────────────────────────────┐    │
  │   │  OpenTelemetry   │   │ 自动插桩包                    │    │
  │   │    Injector      │   │  Java / .NET / Node / Python │    │
  │   │  (挂入进程启动)   │◀──│                              │    │
  │   └────────┬─────────┘   └─────────────────────────────┘    │
  │            │ 注入环境变量 + agent                            │
  │            ▼                                                  │
  │   ┌──────────────────┐                                       │
  │   │  被插桩的应用进程 │── OTLP(gRPC:4317 / HTTP:4318) ──┐    │
  │   └──────────────────┘                                  │    │
  └────────────────────────────────────────────────────────│────┘
                                                            ▼
                                              ┌──────────────────────┐
                                              │ OTLP 目的地           │
                                              │  本地 Collector 或     │
                                              │  远端 OTLP endpoint    │
                                              └──────────────────────┘
```

---

## 总结

**关键结论**

- Injector 会在进程启动时自动注入对应语言的 SDK，无需修改应用代码或部署脚本
- OpenTelemetry Injector：注入 SDK 和自动埋点
- 安装后作为系统服务运行，监控新启动的进程，匹配语言类型后自动加载相应的 SDK 和埋点库，无需应用代码或启动脚本改动

**行文脉络**

- 作为系统依赖的 OpenTelemetry
- 试一试
- 由 Packaging SIG 倾力呈现
- 未来计划（TM）
- 致谢

*（本段由正文结构与核心要点自动整理。）*
