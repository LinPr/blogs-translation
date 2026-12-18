# 学习如何用 OpenTelemetry 为 NGINX 做插桩

> 原文标题：Learn how to instrument NGINX with OpenTelemetry
> 原文链接：<https://opentelemetry.io/blog/2022/instrument-nginx/>
> 发布日期：文中未注明

---

## 核心要点

- 拉取一个预装 NGINX 1.23.1 的基础镜像
- 下载 [opentelemetry-webserver-sdk-x64-linux][] 包
- 通过 OTLP 将 span 发送到 localhost:4317
- 容器启动运行后，使用例如 curl localhost:8080 向 NGINX 发送请求
- 在启动容器之前，将 opentelemetry_module.conf 中的第 3 行更新为正确的 exporter 端点

## 导读

Apache HTTP Server 和 NGINX 是最流行的 Web 服务器。你的应用很可能正在使用其中之一。在[前一篇博文][previous blog post]中，你学习了如何使用 Apache HTTP Server 的 OpenTelemetry 模块为 Apache HTTP Server 添加可观测性。在这篇博文中，你将学习如何为 NGINX 获得可观测性！（全文分 4 个小节展开。）

---

## 为 NGINX 安装模块

在下面的步骤中，你将使用 docker 运行一个启用了 `ngx_http_opentelemetry_module.so` 并完成配置的 NGINX 服务器。当然，你也可以使用下面 `Dockerfile` 中的同一套命令在裸机服务器上配置 NGINX。

从一个空目录开始。创建一个名为 `Dockerfile` 的文件，并将以下内容复制进去：

```dockerfile
FROM nginx:1.23.1
RUN apt-get update ; apt-get install unzip
ADD https://github.com/open-telemetry/opentelemetry-cpp-contrib/releases/download/webserver%2Fv1.0.3/opentelemetry-webserver-sdk-x64-linux.tgz /opt
RUN cd /opt ; unzip opentelemetry-webserver-sdk-x64-linux.tgz.zip; tar xvfz opentelemetry-webserver-sdk-x64-linux.tgz
RUN cd /opt/opentelemetry-webserver-sdk; ./install.sh
ENV LD_LIBRARY_PATH=$LD_LIBRARY_PATH:/opt/opentelemetry-webserver-sdk/sdk_lib/lib
RUN echo "load_module /opt/opentelemetry-webserver-sdk/WebServerModule/Nginx/1.23.1/ngx_http_opentelemetry_module.so;\n$(cat /etc/nginx/nginx.conf)" > /etc/nginx/nginx.conf
COPY opentelemetry_module.conf /etc/nginx/conf.d
```

这个 `Dockerfile` 做了以下工作：

- 拉取一个预装 NGINX 1.23.1 的基础镜像
- 安装 `unzip`
- 下载 [opentelemetry-webserver-sdk-x64-linux][] 包
- 解包，放入 `/opt` 并运行 `./install.sh`
- 将 `/opt/opentelemetry-webserver-sdk/sdk_lib/lib` 下的依赖添加到库路径（`LD_LIBRARY_PATH`）
- 告诉 NGINX 加载 `ngx_http_opentelemetry_module.so`
- 将模块配置添加到 NGINX

接下来，创建另一个名为 `opentelemetry_module.conf` 的文件，并将以下内容复制进去：

```nginx
NginxModuleEnabled ON;
NginxModuleOtelSpanExporter otlp;
NginxModuleOtelExporterEndpoint localhost:4317;
NginxModuleServiceName DemoService;
NginxModuleServiceNamespace DemoServiceNamespace;
NginxModuleServiceInstanceId DemoInstanceId;
NginxModuleResolveBackends ON;
NginxModuleTraceAsError ON;
```

这将启用 OpenTelemetry 并应用以下配置：

- 通过 OTLP 将 span 发送到 localhost:4317
- 将 `service.name` 设为 `DemoService`、`service.namespace` 设为 `DemoServiceNamespace`、`service.instance_id` 设为 `DemoInstanceId`
- 将 trace 作为错误输出，这样你可以在 NGINX 日志中看到它们

要了解所有可用设置，请参阅[完整指令列表][full list of directives]。

有了 `Dockerfile` 和 NGINX 配置后，构建 docker 镜像并运行容器：

```sh
docker build -t nginx-otel --platform linux/amd64 .
docker run --platform linux/amd64 --rm -p 8080:80 nginx-otel
...
2022/08/12 09:26:42 [error] 69#69: mod_opentelemetry: ngx_http_opentelemetry_init_worker: Initializing Nginx Worker for process with PID: 69
```

容器启动运行后，使用例如 `curl localhost:8080` 向 NGINX 发送请求。

由于上面的配置将 `NginxModuleTraceAsError` 设为 `ON`，你会在 NGINX 的错误日志中看到 trace 输出：

```log
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: startMonitoringRequest: Starting Request Monitoring for: / HTTP/1.1
Host, client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: startMonitoringRequest: WebServer Context: DemoServiceNamespaceDemoServiceDemoInstanceId, client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: startMonitoringRequest: Request Monitoring begins successfully , client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: otel_startInteraction: Starting a new module interaction for: ngx_http_realip_module, client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: otel_payload_decorator: Key : tracestate, client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: otel_payload_decorator: Value : , client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: otel_payload_decorator: Key : baggage, client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: otel_payload_decorator: Value : , client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: otel_payload_decorator: Key : traceparent, client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: otel_payload_decorator: Value : 00-987932d28550c0a1c0a82db380a075a8-fc0bf2248e93dc42-01, client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: otel_startInteraction: Interaction begin successful, client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
2022/08/12 09:31:12 [error] 70#70: *3 mod_opentelemetry: otel_stopInteraction: Stopping the Interaction for: ngx_http_realip_module, client: 172.17.0.1, server: localhost, request: "GET / HTTP/1.1", host: "localhost:8080"
```

> 💡 **译注**：从上面的日志可以看到 `traceparent`、`tracestate`、`baggage` 等 W3C Trace Context 标准头。`traceparent` 的值 `00-987932d2...-fc0bf224...-01` 中包含了 trace ID 和 span ID，正是分布式追踪中串联请求的关键。

## 在 Jaeger 中查看 span

此时 NGINX 生成的遥测数据还没有发送到 OpenTelemetry Collector 或任何其他可观测性后端。你可以通过创建一个 `docker-compose` 文件来轻松改变这一点，让它启动 NGINX 服务器、collector 和 Jaeger：

创建一个名为 `docker-compose.yml` 的文件并添加以下内容：

```yaml
version: '3.8'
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
    ports:
      - 8080:80
```

创建一个名为 `otel-collector-config.yaml` 的文件，内容如下：

```yaml
receivers:
  otlp:
    protocols:
      grpc:
      http:
exporters:
  jaeger:
    endpoint: jaeger:14250
    tls:
      insecure: true
service:
  pipelines:
    traces:
      receivers: [otlp]
      exporters: [jaeger]
```

在启动容器之前，将 `opentelemetry_module.conf` 中的第 3 行更新为正确的 exporter 端点：

```nginx
NginxModuleEnabled ON;
NginxModuleOtelSpanExporter otlp;
NginxModuleOtelExporterEndpoint collector:4317;
```

你不需要重新构建 docker 镜像，因为上面的 `docker-compose.yaml` 在容器启动时将 `opentelemetry_module.conf` 作为文件卷加载。

启动一切[^1]：

```sh
docker compose up
```

在另一个 shell 中，创建一些流量：

```sh
curl localhost:8080
```

在浏览器中打开 [localhost:16686][]，搜索来自 `DemoService` 的 trace 并深入查看其中一条。

![A screenshot of the Jaeger trace view, showing a waterfall of spans representing the time consumed by different NGINX modules.](<https://opentelemetry.io/blog/2022/instrument-nginx/nginx-spans-in-jaeger.png)

你会在请求执行期间为每个 NGINX 模块看到一个 span。借此你可以轻松发现某些模块的问题，例如重写规则失控。

## 将 NGINX 放在两个服务之间

当然，NGINX 很少作为独立方案使用！大多数时候它作为另一个服务前面的反向代理或负载均衡器。而且，可能有某个服务通过调用 NGINX 来到达下游服务。

在运行中的示例上再添加两个服务：

- 一个名为 `frontend` 的 Node.js 服务，位于前端并调用 NGINX
- 一个名为 `backend` 的 Java 服务，位于 NGINX 之后

更新 `docker-compose` 文件以包含这两个服务，并覆盖 NGINX 中的 `default.conf`：

```yaml
version: '3.8'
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
      - OTEL_TRACES_EXPORTER=otlp
      - OTEL_METRICS_EXPORTER=none
      - OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318/
      - OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
      - OTEL_SERVICE_NAME=backend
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

创建 `default.conf`，将请求通过 NGINX 传递到后端服务：

```nginx
server {
    listen       80;
    location / {
        proxy_pass http://backend:8080;
    }
}
```

创建两个空文件夹 `backend` 和 `frontend`。

在 frontend 文件夹中，创建一个简单的 Node.js 应用：

```javascript
const opentelemetry = require('@opentelemetry/sdk-node');
const {
  getNodeAutoInstrumentations,
} = require('@opentelemetry/auto-instrumentations-node');
const {
  OTLPTraceExporter,
} = require('@opentelemetry/exporter-trace-otlp-http');

const initAndStartSDK = async () => {
  const sdk = new opentelemetry.NodeSDK({
    traceExporter: new OTLPTraceExporter(),
    instrumentations: [getNodeAutoInstrumentations()],
  });

  await sdk.start();
  return sdk;
};

const main = async () => {
  try {
    const sdk = await initAndStartSDK();
    const express = require('express');
    const http = require('http');
    const app = express();
    app.get('/', (_, response) => {
      const options = {
        hostname: 'nginx',
        port: 80,
        path: '/',
        method: 'GET',
      };
      const req = http.request(options, (res) => {
        console.log(`statusCode: ${res.statusCode}`);
        res.on('data', (d) => {
          response.send('Hello World');
        });
      });
      req.end();
    });
    app.listen(8000, () => {
      console.log('Listening for requests');
    });
  } catch (error) {
    console.error('Error occurred:', error);
  }
};

main();
```

要完成前端服务，创建一个 `Dockerfile`，内容如下：

```dockerfile
FROM node:16
WORKDIR /app
RUN npm install @opentelemetry/api @opentelemetry/auto-instrumentations-node @opentelemetry/exporter-trace-otlp-http @opentelemetry/sdk-node express
COPY app.js .
EXPOSE 8000
CMD [ "node", "app.js" ]
```

对于后端服务，你将使用安装了 OpenTelemetry Java agent 的 Tomcat。为此，在 `backend` 文件夹中创建如下 `Dockerfile`：

```dockerfile
FROM tomcat
ADD https://github.com/open-telemetry/opentelemetry-java-instrumentation/releases/latest/download/opentelemetry-javaagent.jar javaagent.jar
ENV JAVA_OPTS="-javaagent:javaagent.jar"
CMD ["catalina.sh", "run"]
```

如你所见，`Dockerfile` 会自动为你下载并添加 OpenTelemetry Java agent。

现在你的顶层目录中应该有以下文件：

- ./default.conf
- ./docker-compose.yml
- ./Dockerfile
- ./opentelemetry_module.conf
- ./otel-collector-config.yaml
- ./backend/Dockerfile
- ./frontend/Dockerfile
- ./frontend/app.js

一切就绪后，你现在可以启动演示环境[^1]：

```sh
docker compose up
```

稍等片刻，你应该有五个 docker 容器在运行：

- Jaeger
- OpenTelemetry Collector
- NGINX
- Frontend
- Backend

用 `curl localhost:8000` 向前端发送几个请求，然后在浏览器中查看 [localhost:16686][] 上的 Jaeger UI。你应该看到 trace 从 frontend 经由 NGINX 到达 backend。

前端 trace 应该显示一个错误，因为 NGINX 转发了来自 Tomcat 的 `Page Not Found`。

![A screenshot of the jaeger trace view, showing a waterfall of spans going from the frontend to NGINX down to the backend.](<https://opentelemetry.io/blog/2022/instrument-nginx/frontend-to-backend-spans-in-jaeger.png)

## 接下来呢？

你现在应该能将本博文中学到的知识应用到自己的 NGINX 安装中。我们很想听听你的体验！如果遇到任何问题，请[创建 issue][create an issue]。

[^1]: `docker-compose` 已弃用。详见 [Migrate to Compose V2](https://docs.docker.com/compose/)。


[create an issue]:
  https://github.com/open-telemetry/opentelemetry-cpp-contrib/issues
[full list of directives]:
  https://github.com/open-telemetry/opentelemetry-cpp-contrib/tree/5009fb7c0428ab7e3c18dd8eb283482ac77de932/instrumentation/otel-webserver-module?from_branch=main#configuration-1
[localhost:16686]: http://localhost:16686
[opentelemetry-webserver-sdk-x64-linux]:
  https://github.com/open-telemetry/opentelemetry-cpp-contrib/releases/download/webserver%2Fv1.0.0/opentelemetry-webserver-sdk-x64-linux.tgz.zip
[previous blog post]: /blog/2022/instrument-apache-httpd-server/

---

## 总结

**关键结论**

- 拉取一个预装 NGINX 1.23.1 的基础镜像
- 下载 [opentelemetry-webserver-sdk-x64-linux][] 包
- 通过 OTLP 将 span 发送到 localhost:4317

**行文脉络**

- 为 NGINX 安装模块
- 在 Jaeger 中查看 span
- 将 NGINX 放在两个服务之间
- 接下来呢？

*（本段由正文结构与核心要点自动整理。）*
