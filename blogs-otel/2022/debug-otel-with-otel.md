# 我们如何用 OpenTelemetry 修复 OpenTelemetry 中的一个 bug

> 原文标题：How we used OpenTelemetry to fix a bug in OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2022/debug-otel-with-otel/>
> 发布日期：文中未注明

---

## 核心要点

- 最终修复了 NGINX 模块的 bug
- traceparent：包含 trace ID、span ID、采样标志
- tracestate：供应商特定的键值对
- baggage：用户自定义的键值对
- Java 和 Python SDK 提供的调试功能，通过环境变量配置可以将 HTTP 请求/响应头作为 span 属性捕获

## 导读

OpenTelemetry 的使命是帮助我们快速找到软件问题的根因。最近我们遇到一个问题，并借助 OpenTelemetry 的一个功能定位了另一个功能的 bug 根因，从而完成了修复。（全文分 2 个小节展开。）

---

在这篇博文中，我们想与大家分享这段有趣的经历。通过它，你将了解到不同语言实现之间的小差异可能带来有趣的影响，并且 Java 和 Python 中有一个功能可以帮助你调试上下文传播（context propagation）问题。

> 💡 **译注**：**Context Propagation（上下文传播）** 是分布式追踪的关键机制——通过在服务间传递 trace context（如 W3C `traceparent` 头），让不同服务产生的 span 能串联成一条完整的 trace。若传播失败，trace 就会断成多段。

## 问题

### 描述 bug

在博文 [Learn how to instrument NGINX with OpenTelemetry][] 中，我们创建了一个小型示例应用：前端用 Node.js，调用一个 NGINX，NGINX 作为反向代理，将请求转发给用 Python 编写的后端应用。

我们的目标是创建一个可复用的 `docker-compose`，不仅向人们展示如何用 OpenTelemetry 为 NGINX 做插桩，还展示一条穿越 Web 服务器的分布式 trace 会是什么样子。

虽然 Jaeger 显示了一条从前端应用流向 NGINX 的 trace，但 NGINX 与 Python 应用之间的连接却看不到：我们看到了两条断开的 trace。

这令人意外，因为之前用 Java 应用作为后端进行测试时，我们能看到从 NGINX 到下游应用的 trace。

### 复现步骤

按照如何[把 NGINX 放在两个服务之间][put nginx between two services] 的说明操作。把基于 Java 的应用替换为 Python 应用，例如把以下三个文件放入 `backend` 文件夹：

- `app.py`：

  ```python
  import time

  import redis
  from flask import Flask

  app = Flask(__name__)
  cache = redis.Redis(host='redis', port=6379)

  def get_hit_count():
    retries = 5
    while True:
        try:
            return cache.incr('hits')
        except redis.exceptions.ConnectionError as exc:
            if retries == 0:
                raise exc
            retries -= 1
            time.sleep(0.5)

  @app.route('/')
  def hello():
    count = get_hit_count()
    return 'Hello World! I have been seen {} times.\n'.format(count)
  ```

- `Dockerfile`：

  ```dockerfile
  FROM python:3.10-alpine
  WORKDIR /code
  ENV FLASK_APP=app.py
  ENV FLASK_RUN_HOST=0.0.0.0
  RUN apk add --no-cache gcc musl-dev linux-headers
  COPY requirements.txt requirements.txt
  RUN pip install -r requirements.txt
  RUN opentelemetry-bootstrap -a install
  EXPOSE 5000
  COPY . .
  CMD ["opentelemetry-instrument", "--traces_exporter", "otlp_proto_http", "--metrics_exporter", "console", "flask", "run"]
  ```

- `requirements.txt`：

  ```txt
  flask
  redis
  opentelemetry-distro
  opentelemetry-exporter-otlp-proto-http
  ```

用以下内容更新 `docker-compose.yml`：

```yaml
version: '2'
services:
  jaeger:
    image: jaegertracing/all-in-one:latest
    ports:
      - '16686:16686'
  collector:
    image: otel/opentelemetry-collector:latest
    command: ['--config=/etc/otel-collector-config.yaml']
    volumes:
      - ./otel-collector-config.yaml:/etc/otel-collector-config.yaml
  nginx:
    image: nginx-otel
    volumes:
      - ./opentelemetry_module.conf:/etc/nginx/conf.d/opentelemetry_module.conf
      - ./default.conf:/etc/nginx/conf.d/default.conf
  backend:
    build: ./backend
    image: backend-with-otel
    environment:
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318/v1/traces
      - OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
      - OTEL_SERVICE_NAME=python-app
  redis:
    image: 'redis:alpine'
  frontend:
    build: ./frontend
    image: frontend-with-otel
    ports:
      - '8000:8000'
    environment:
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318/
      - OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
      - OTEL_SERVICE_NAME=frontend
```

运行 `docker compose up`[^1] 启动环境，并用 `curl localhost:8000` 向前端发送一些请求。

### 你期望看到什么？

在 [localhost:16686][] 的 Jaeger UI 中，你期望看到 trace 从 `frontend` 经由 NGINX 流向 `python-app`。

### 你实际看到了什么？

在 [localhost:16686][] 的 Jaeger UI 中你会看到两条 trace，一条从 `frontend` 经由 NGINX，另一条只属于 `python-app`。

## 解决方案

### 线索

由于该设置在 Java 应用后端下工作正常，我们知道问题出在 Python 应用，或 NGINX 插桩与 Python 应用的组合上。

我们很快排除了 Python 应用本身的问题：换用一个简单的 Node.js 应用作为后端，得到了同样的结果——两条 trace，一条从 frontend 到 NGINX，另一条只属于 Node.js 应用。

据此，我们知道这是一个传播问题：trace context 没有成功从 NGINX 传递到 Python 和 Node.js 应用。

### 分析

既然知道问题不会在 Java 上出现、而且很可能是传播失败，我们就明白该做什么了：我们需要查看 trace 头。

幸运的是，[Java][] 和 [Python][] 的插桩有一个功能，可以轻松地把 [HTTP 请求与响应头][http request & response headers] 捕获为 span 属性。

通过环境变量 `OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_REQUEST` 和 `OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_RESPONSE` 提供一个以逗号分隔的 HTTP 头名称列表，我们就能定义要捕获哪些 HTTP 头。本例中我们列出了所有潜在的传播头：

```console
OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_REQUEST=tracestate,traceparent,baggage,X-B3-TraceId
```

在基于 `docker-compose` 的示例中，我们只需把它加到后端服务的定义里：

```yaml
backend:
  build: ./backend
  image: backend-with-otel
  environment:
    - OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318/v1/traces
    - OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
    - OTEL_SERVICE_NAME=python-app
    - OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_REQUEST=tracestate,traceparent,baggage,X-B3-TraceId
```

我们再次运行 `docker compose up`[^1] 启动示例应用，并用 `curl localhost:8080` 向前端应用发送请求。

在 Jaeger 中我们仍然看到 trace 是断开的。然而，当我们查看其中一条 trace 时，能看到从 NGINX 到后端收集到的请求头：

![Jaeger UI 截图，显示 http.request.header.traceparent 有多个条目。](<https://opentelemetry.io/blog/2022/debug-otel-with-otel/jaeger-with-request-headers.png)

找到了！trace 头（`baggage`、`traceparent`、`tracestate`）被作为多个头字段发送：NGINX 模块一次又一次地重复添加了每个头的值，由于多值头由 [RFC7230][] 覆盖，所以并没有立刻导致问题。

我们曾用一个 Java 应用测试从 NGINX 到下游服务的关联能力。而且，在不阅读 OTel Java SDK 源码的情况下，看起来 Java 对带有多个值的 `traceparent` 的读取比较宽松，即便根据 W3C Trace Context 规范这种格式是无效的。因此从 NGINX 到 Java 服务的传播是成功的，而 Python（以及其他语言）不提供这种灵活性，从 NGINX 到下游服务的传播会静默失败。

注意，我们并非建议其他语言应像 Java 那样对读取 `traceparent` 宽容，反之亦然：bug 存在于 NGINX 模块中，需要我们去修复。

### 修复

为解决此问题，我们[为 NGINX 模块添加了一些检查][added some checks to the module for nginx]，确保 trace 头只被设置一次。

此修复包含在 [otel-webserver-module 的 v1.0.1 版本][v1.0.1 release of the otel-webserver-module] 中。这意味着你可以按以下方式更新 `Dockerfile` 来安装 NGINX 模块：

```dockerfile
FROM nginx:1.18
ADD https://github.com/open-telemetry/opentelemetry-cpp-contrib/releases/download/webserver%2Fv1.0.1/opentelemetry-webserver-sdk-x64-linux.tgz /opt
RUN cd /opt ; tar xvfz opentelemetry-webserver-sdk-x64-linux.tgz
RUN cd /opt/opentelemetry-webserver-sdk; ./install.sh
ENV LD_LIBRARY_PATH=$LD_LIBRARY_PATH:/opt/opentelemetry-webserver-sdk/sdk_lib/lib
RUN echo "load_module /opt/opentelemetry-webserver-sdk/WebServerModule/Nginx/ngx_http_opentelemetry_module.so;\n$(cat /etc/nginx/nginx.conf)" > /etc/nginx/nginx.conf
COPY default.conf /etc/nginx/conf.d
COPY opentelemetry_module.conf /etc/nginx/conf.d
```

下图示意修复前后的 trace 头传播差异：

```
   修复前 (重复 traceparent 头)                  修复后 (单一 traceparent 头)
   ┌─────────────┐                                ┌─────────────┐
   │   NGINX     │                                │   NGINX     │
   └──────┬──────┘                                └──────┬──────┘
          │ traceparent: v1                       │ traceparent: v1
          │ traceparent: v2  (重复!)              │ baggage: ...
          │ traceparent: v3  (重复!)              └──────┬──────┘
          └──────┬──────┘                                 ▼
                 ▼                                 ┌─────────────┐
          ┌─────────────┐                           │   后端       │
          │   后端       │                           │  正常解析    │
          │ Python: 失败│                           │  traceparent│
          │ Java  : 容忍│                           └─────────────┘
          └─────────────┘
```

[^1]: `docker-compose` 已弃用。详见 [Migrate to Compose V2](https://docs.docker.com/compose/)。


[learn how to instrument nginx with opentelemetry]: /blog/2022/instrument-nginx/
[put nginx between two services]:
  /blog/2022/instrument-nginx/#put-nginx-between-two-services
[localhost:16686]: http://localhost:16686/
[http request & response headers]: /docs/specs/semconv/http/http-spans/
[rfc7230]: https://httpwg.org/specs/rfc7230.html#field.order
[added some checks to the module for nginx]:
  https://github.com/open-telemetry/opentelemetry-cpp-contrib/pull/204
[v1.0.1 release of the otel-webserver-module]:
  https://github.com/open-telemetry/opentelemetry-cpp-contrib/releases/tag/webserver%2Fv1.0.1
[java]:
  /docs/zero-code/java/agent/instrumentation/http/#capturing-http-request-and-response-headers
[python]: /docs/zero-code/python/

---

## 总结

**关键结论**

- 最终修复了 NGINX 模块的 bug
- traceparent：包含 trace ID、span ID、采样标志
- tracestate：供应商特定的键值对

**行文脉络**

- 问题
- 解决方案

*（本段由正文结构与核心要点自动整理。）*
