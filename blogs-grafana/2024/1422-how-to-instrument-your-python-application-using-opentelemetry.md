# 如何用 OpenTelemetry 为你的 Python 应用做插桩

> 原文标题：How to instrument your Python application using OpenTelemetry
> 原文链接：https://grafana.com/blog/how-to-instrument-your-python-application-using-opentelemetry/
> 发布日期：2024-02-21

---


## 核心要点

- 现在安装 Flask（werkzeug 必须小于 3，否则什么都不会发生）
- 用下面的命令运行应用，并在浏览器中打开 <http://localhost:8080/rolldice 确认它工作正常
- 1. 登录 Grafana Cloud
- %3Aquality(90)%2F&w=3840&q=75)
- 1. 在 Password / API Token 区域点击 Generate 生成新的 API token

## 导读

如果你想看看 OpenTelemetry 是否能帮你成为更好的 Python 开发者 —— 或者你只是想知道如何给 Python 服务加上 OpenTelemetry —— 那你来对地方了。（全文分 7 个小节展开。）

---

本文中我们将展示如何用 OpenTelemetry 为你的 Python 应用做插桩，以及如何用 Grafana Cloud 中的 [Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 可视化你的 OpenTelemetry 数据。我们会带你走完以下步骤：

1. 创建一个 Python 应用
2. 安装 Python 插桩库
3. 配置 Python 应用
4. 运行 Python 应用
5. 在 Grafana Cloud 的 Application Observability 中观测服务

%3Aquality(90)%2F&w=3840&q=75)
> *注意：本指南面向本地开发或评估环境，直接把数据发送到 Grafana Cloud，不经过 OpenTelemetry Collector 或 Grafana Agent。生产环境指南见[这里](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/instrument/python/?pg=blog&plcmt=body-txt)。*
>
> *你也可以把数据发送到 Grafana Cloud 或自建的 Grafana LGTM 栈（参考这份[指南](https://github.com/grafana/docker-otel-lgtm/)），用 Grafana 构建自己的仪表盘。*
>
> *因为 OpenTelemetry 是厂商中立的，你也可以把本文步骤用于**任何接受 OpenTelemetry 数据（通过 OTLP 协议）的厂商后端** —— 只要忽略标注为 Grafana 专属的部分即可。*

## 1. 创建一个 Python 应用

如果你已经有 Python 应用（例如 Flask 或 Django），可以跳过这一步。

> ***注意：*** 你也可以在 [GitHub](https://github.com/grafana/docker-otel-lgtm/tree/main/examples/python) 上找到这个应用。
>
> 如果下面的步骤有任何一步失败，很可能是这篇博客已经过时，GitHub 仓库里的版本才是最新的。

首先，在新目录里建一个环境：


```
mkdir otel-getting-started
cd otel-getting-started
python3 -m venv venv
source ./venv/bin/activate
```

现在安装 Flask（`werkzeug` 必须小于 3，否则什么都不会发生）：


```
pip install 'flask<3' 'werkzeug<3'
```

创建文件 `app.py`，把下面的代码加进去：


```
from random import randint
from flask import Flask, request
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route("/rolldice")
def roll_dice():
    player = request.args.get('player', default = None, type = str)
    result = str(roll())
    if player:
        logger.warn("%s is rolling the dice: %s", player, result)
    else:
        logger.warn("Anonymous player is rolling the dice: %s", result)
    return result

def roll():
    return randint(1, 6)
```

用下面的命令运行应用，并在浏览器中打开 <http://localhost:8080/rolldice> 确认它工作正常。


```
flask run -p 8080
```

## 2. 安装 Python 插桩库

首先安装最新版的 [OpenTelemetry Python 包](https://opentelemetry.io/docs/languages/python/automatic/)：


```
pip install 'opentelemetry-distro[otlp]'
opentelemetry-bootstrap -a install
```

### 支持的库

许多流行的 Python 库都能被自动插桩，包括 [Flask](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/main/instrumentation/opentelemetry-instrumentation-flask) 与 [Django](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/main/instrumentation/opentelemetry-instrumentation-django)。完整列表见[这里](https://opentelemetry.io/ecosystem/registry/?language=python&component=instrumentation)。

### gunicorn

如果你使用的 web server 会启动多个进程并行处理请求，请遵循 [gunicorn 指南](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/setup/instrument/python/gunicorn/?pg=blog&plcmt=body-txt)以避免 **Global Interpreter Lock** 问题。其他 web server（如 uWSGI）需要类似的设置。

## 3. 配置 Python 应用

接下来，定制下面这个 shell 脚本，用来插桩应用并把数据发送到某个厂商或开源后端。


```
export OTEL_SERVICE_NAME=
export OTEL_PYTHON_LOGGING_AUTO_INSTRUMENTATION_ENABLED=true
opentelemetry-instrument flask run -p 8080
```

在这个示例里，我们会把数据发送到 Grafana Cloud。按以下步骤获取 shell 脚本所需的信息：

1. 登录 [Grafana Cloud](http://localhost:3002/)。（如果还没有账号，今天就创建一个免费的 Grafana Cloud 账号！）浏览器会跳转到 [Grafana Cloud Portal 页面](https://grafana.com/profile/org?pg=how-to-instrument-your-python-application-using-opentelemetry&plcmt=in-text)。

   - 如果账号可以访问*多个 Grafana Cloud 组织*，在左上角的 **organization** 下拉菜单中选择一个组织。
   - 如果组织可以访问*多个 Grafana Cloud stack*，从左侧栏或主 **Stacks** 列表进入某个 stack。
2. 选定 stack 后（若只有单个 stack 也同理），在 **OpenTelemetry** 区域点击 **Configure**：

%3Aquality(90)%2F&w=3840&q=75)

1. 在 **Password / API Token** 区域点击 **Generate** 生成新的 API token：

   - 给 API token 起个名字，例如 cart-service
   - 点击 **Create** 创建 token
   - 不要复制 token，直接点击 **Close**
   - 点击 **Copy to Clipboard** 把环境变量复制到剪贴板

%3Aquality(90)%2F&w=3840&q=75)

1. 选一个 **Service Name** 来标识这个服务，例如 `cart`
2. 把 `flask run -p 8080` 换成实际启动被插桩应用的启动命令（Flask 只是示例，也可以是 Django 等）

### 注意事项

**日志**

日志必须通过 `OTEL_PYTHON_LOGGING_AUTO_INSTRUMENTATION_ENABLED=true` 显式启用，因为该能力仍处于实验阶段。

**性能问题**

在 Python 应用中，链路追踪可能带来显著开销。如果遇到性能问题，请调整[采样率](https://opentelemetry.io/docs/concepts/sdk-configuration/general-sdk-configuration/#otel_traces_sampler_arg)。

> ### 不使用 Grafana Cloud？
>
> 如果你想用其他后端，请向你的厂商咨询 OTEL\_EXPORTER\_OTLP\_PROTOCOL、OTEL\_EXPORTER\_OTLP\_ENDPOINT 与 OTEL\_EXPORTER\_OTLP\_HEADERS 的正确取值。
>
> 在 UI 中观测应用的方式也会不同，但应用本身**不需要改变**。

## 4. 运行 Python 应用

最后，用上一步的 shell 脚本运行 Python 应用，并向服务发一些请求，把数据发送到 Grafana Cloud。

## 5. 在 Grafana Cloud 的 Application Observability 中观测服务

在 Grafana Cloud 中打开 Application Observability：

1. 进入某个 stack `https://<your-stack-name.>grafana.net`
2. 展开 Grafana logo 下方左上角的菜单
3. 点击 **Application**

## 启用指标生成

Application Observability 依赖从已发送到 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=how-to-instrument-your-python-application-using-opentelemetry&plcmt=in-text) 的链路生成的指标。

指标生成是自助式的，可在入门引导期间启用，也可在 Application Observability 的[配置](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/configure/?pg=blog&plcmt=body-txt)中禁用。

要完成设置，点击 **Activate Application Observability** 启用指标生成。

%3Aquality(90)%2F&w=3840&q=75)
> 注意：生成指标并展示图表可能需要最多五分钟。

## 进一步了解 Grafana Cloud 中的 Application Observability

Grafana Cloud Application Observability 是一个开箱即用的方案，用于监控应用并缩短 MTTR（平均解决时间）。Application Observability 是我们把最好的可观测性技术组合成一个无缝套件的尝试：

- **OpenTelemetry** —— 从应用中获取最好的数据，且不会被厂商锁定
- **Prometheus** 与 **Grafana Cloud** —— 作为久经验证的技术，用于存储与可视化遥测数据，并具备丰富的集成（例如前端与基础设施监控）

%3Aquality(90)%2F&w=3840&q=75)

在我们的文档中进一步了解 Application Observability：

- [Service Inventory](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=blog&plcmt=body-txt)：筛选、搜索服务并查看 RED 指标。
- [Service Overview](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/services/?pg=blog&plcmt=body-txt)：链路、日志、RED 指标、操作与运行时信息。
- [Service Map](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/map/?pg=blog&plcmt=body-txt)：互联服务、服务依赖与数据流图。

下图展示这条「本地应用 → Grafana Cloud」的最小链路，以及每一步缺一不可的原因：

```
 ┌────────────────────────┐
 │ Python 应用（Flask）    │
 │  /rolldice             │
 │  logger.warn(...)      │
 └───────────┬────────────┘
             │ opentelemetry-instrument 自动插桩
             │  · trace：请求 span（Flask 插桩）
             │  · log：需显式开启 OTEL_PYTHON_LOGGING_…
             ▼
 ┌────────────────────────┐
 │ OTel SDK / OTLP 导出器  │  OTEL_SERVICE_NAME / ENDPOINT / HEADERS
 └───────────┬────────────┘
             │ OTLP（本例直连，无 Collector / Agent）
             ▼
 ┌──────────────────────────────────────────────┐
 │ Grafana Cloud                                │
 │   ├── Traces：存储原始链路                    │
 │   └── Application Observability              │
 │        └── 由 trace 生成 RED 指标（需 Activate）│
 │             └── Service Inventory / Map      │
 └──────────────────────────────────────────────┘
```

注意最下面那一段：Application Observability 的图表不是直接来自 trace 存储，而是由 trace **再生成** 指标 —— 所以必须额外点一次 Activate，且生成有延迟。

> 💡 **译注**：`opentelemetry-instrument` 是 Python 的零代码（auto-instrumentation）入口，它通过包装启动命令注入 SDK 与各库的插桩插件，所以你的 `app.py` 里一行 OTel 代码都没有。这也是为什么文中强调「生产环境用 Collector/Agent」—— 直连厂商后端意味着把凭证放在应用进程里，且无法做统一的批处理、重试与采样决策。至于文中提到 gunicorn 与 **Global Interpreter Lock**：gunicorn 用 `--preload` 时会在 fork 之前初始化 SDK，导致所有 worker 共享（并竞争）同一个导出器，正确的做法是在每个 worker 内初始化，细节见链接的 gunicorn 指南。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 现在安装 Flask（werkzeug 必须小于 3，否则什么都不会发生）
- 用下面的命令运行应用，并在浏览器中打开 <http://localhost:8080/rolldice 确认它工作正常
- 1. 登录 Grafana Cloud

**行文脉络**

- 1. 创建一个 Python 应用
- 2. 安装 Python 插桩库
- 3. 配置 Python 应用
- 4. 运行 Python 应用
- 5. 在 Grafana Cloud 的 Application Observability 中观测服务
- 启用指标生成
- 进一步了解 Grafana Cloud 中的 Application Observability

*（本段由正文结构与核心要点自动整理。）*
