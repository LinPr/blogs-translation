# 用 OpenTelemetry Injector 轻松为你的应用添加自动插桩

> 原文标题：Adding Automatic Instrumentation to Your App, Made Easy with the OpenTelemetry Injector
> 原文链接：<https://opentelemetry.io/blog/2025/otel-injector/>
> 发布日期：文中未注明

---

## 核心要点

- Splunk 向 OpenTelemetry 社区捐赠了一个已达生产级稳定性的主机级自动插桩注入组件，命名为 OpenTelemetry Injector
- 该组件通过拦截 Linux 主机上的进程调用，自动为应用添加环境变量以启用 OpenTelemetry 自动插桩，支持 Java、Node.js、.NET、Python 等多种语言
- Splunk 捐赠该组件的目的是与社区共享维护责任、与 OTel 长期方向保持一致，并鼓励生态系统的广泛协作

## 导读

随着 OpenTelemetry 在基础设施和应用层的采用不断增长，减轻插桩的运维负担始终是共同优先事项。今天，我们很高兴地介绍 Splunk 向 OpenTelemetry 社区的一项近期捐赠：一种基于主机的机制，可在任意 Linux 主机上自动向你的应用注入 OpenTelemetry 自动插桩（Automatic Instrumentation）。（全文分 5 个小节展开。）

---

该组件已达到生产稳定性，现以 **OpenTelemetry Injector** 之名捐赠给社区。它有助于跨语言和系统简化 OpenTelemetry 部署。

## 它做什么

OpenTelemetry Injector 会拦截主机上的进程调用，并添加环境变量，从而为程序所使用的语言（如 Java、Node.js、.NET 或 Python）设置 OpenTelemetry 自动插桩。

它支持两种注入方式：

- **systemd** 环境变量配置
- **`/etc/preload.so`** 钩子，扫描进程调用、拦截它们，并添加环境变量

> 💡 **译注**：`/etc/preload.so` 走的是 Linux 动态链接器的预加载机制：这个库会在每个被启动的进程里先于主程序加载，因而能在 `execve`/`posix_spawn` 阶段截获子进程的创建并改写其环境变量（如 `JAVA_TOOL_OPTIONS`、`NODE_OPTIONS`、`OTEL_DOTNET_AUTO_*`）。注入点落在「进程创建」这一层，应用的镜像、启动脚本和代码都不用改，这正是它比逐语言改 Dockerfile 省事的原因。

## Splunk 为何捐赠它

该组件已达到生产级稳定性，Splunk 捐赠它是为了：

- 与社区共享维护职责
- 更紧密地与 OpenTelemetry 的长期方向对齐
- 鼓励来自生态更广泛的协作和投入

## 在哪里找到它

你可以在
[`opentelemetry-injector`](https://github.com/open-telemetry/opentelemetry-injector)
仓库中查看代码。它包含 Linux 注入机制的完整实现，并为持续贡献奠定了基础。

## 下一步

来自 **dash0** 和 **Omlet Stack** 的贡献者将与团队一起在近期继续支持和维护代码。更重要的是，我们正在积极从 OpenTelemetry 社区寻找更多合作者和维护者，共同规划路线图。

如果你有兴趣改进 Linux 上的自动插桩工作流，这是一个参与的好机会。

## 参与其中

想了解更多或参与贡献？

- 在
  [OpenTelemetry Slack](https://slack.cncf.io/) 的 `#otel-injector` 频道加入交流。
- 查看
  [opentelemetry-injector 仓库](https://github.com/open-telemetry/opentelemetry-injector)。

---

## 总结

**关键结论**

- Splunk 向 OpenTelemetry 社区捐赠了一个已达生产级稳定性的主机级自动插桩注入组件，命名为 OpenTelemetry Injector
- 该组件通过拦截 Linux 主机上的进程调用，自动为应用添加环境变量以启用 OpenTelemetry 自动插桩，支持 Java、Node.js、.NET、Python 等多种语言
- Splunk 捐赠该组件的目的是与社区共享维护责任、与 OTel 长期方向保持一致，并鼓励生态系统的广泛协作

**行文脉络**

- 它做什么
- Splunk 为何捐赠它
- 在哪里找到它
- 下一步
- 参与其中

*（本段由正文结构与核心要点自动整理。）*
