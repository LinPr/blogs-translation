# Python 库插桩

> 原文: https://opentelemetry.io/docs/languages/python/libraries/

## 使用插桩库

当您使用第三方库构建应用程序时，可以利用 OpenTelemetry 插桩来避免手动添加遥测数据。有两种方式：原生插桩库和独立插桩库。

---

## 使用原生插桩库

当某个库内置了 OpenTelemetry 支持时，只需添加并配置 OTel SDK 即可从该库获取追踪（traces）、指标（metrics）和日志（logs）。部分库可能还需要额外配置，请查阅其官方文档。

已知支持原生插桩的 Python 库：

- [Elasticsearch Python Client](https://www.elastic.co/guide/en/elasticsearch/client/python-api/current/opentelemetry.html)

> **[!IMPORTANT] 欢迎贡献** — 如果您知道某个内置 OTel 集成的 Python 库，请[提交 issue](https://github.com/open-telemetry/opentelemetry.io/issues/new/choose)。

---

## 使用插桩库

对于没有原生支持的库，可以使用独立的插桩包来自动生成遥测数据。

例如，[opentelemetry-instrumentation-httpx](https://pypi.org/project/opentelemetry-instrumentation-httpx/) 可以"根据 HTTP 请求自动创建 span"。

---

## 安装配置

### 通过 pip 单独安装

```sh
pip install opentelemetry-instrumentation-{instrumented-library}
```

### 从 opentelemetry-python-contrib 仓库安装开发版本（可编辑安装）

```sh
pip install -e ./instrumentation/opentelemetry-instrumentation-{integration}
```

安装完成后，每个库通常都有其自己的初始化方式。

---

## HTTPX 插桩示例

### 安装

```sh
pip install opentelemetry-instrumentation-httpx
```

### 对所有客户端启用自动插桩

```python
import httpx
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

url = "https://some.url/get"
HTTPXClientInstrumentor().instrument()

with httpx.Client() as client:
     response = client.get(url)

async with httpx.AsyncClient() as client:
     response = await client.get(url)
```

调用 `HTTPXClientInstrumentor().instrument()` 后，所有同步（`httpx.Client`）和异步（`httpx.AsyncClient`）客户端都将被自动插桩，并根据 HTTP 请求自动创建 span。

### 关闭插桩

可以针对特定客户端或所有客户端禁用插桩：

```python
import httpx
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

HTTPXClientInstrumentor().instrument()
client = httpx.Client()

# 对特定客户端取消插桩
HTTPXClientInstrumentor.uninstrument_client(client)

# 对所有客户端取消插桩
HTTPXClientInstrumentor().uninstrument()
```

| 方法 | 说明 |
|------|------|
| `HTTPXClientInstrumentor.uninstrument_client(client)` | 仅对指定的单个客户端禁用插桩 |
| `HTTPXClientInstrumentor().uninstrument()` | 对所有客户端禁用插桩 |

---

## 可用插桩库

完整的插桩库列表可在以下位置找到：

- **官方 contrib 仓库**：[opentelemetry-python-contrib repository](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/main/instrumentation#readme) 的 `instrumentation/` 目录下
- **社区生态注册表**：[OTel 生态系统注册表](https://opentelemetry.io/ecosystem/registry/?language=python&component=instrumentation)（按 Python + instrumentation 过滤）

---

## 后续步骤

- **添加自定义插桩**：收集应用程序特有的遥测数据 — [Python 插桩文档](https://opentelemetry.io/docs/languages/python/instrumentation)
- **配置导出器**：将遥测数据发送到可观测性后端 — [导出器指南](https://opentelemetry.io/docs/languages/python/exporters)
- **探索零代码插桩**：无需修改代码即可启用插桩 — [Python 零代码插桩](https://opentelemetry.io/docs/zero-code/python/)
