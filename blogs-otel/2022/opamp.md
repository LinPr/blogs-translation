# 用 OpenTelemetry OpAMP 动态修改服务遥测

> 原文标题：Using OpenTelemetry OpAMP to modify service telemetry on the go
> 原文链接：<https://opentelemetry.io/blog/2022/opamp/>
> 发布日期：文中未注明

---

## 核心要点

- OpAMP 允许在运行时动态修改服务的遥测配置（如采样率、插桩级别），无需重新部署代码
- 远程配置管理：动态推送配置到 agents
- 包下载：自动更新 agent 二进制或插件
- 状态报告：agents 向服务器报告健康状态
- 灵活的架构：不假设特定的 client-agent 关系

## 导读

你的服务遥测应该有多详尽？一个服务是否应该 100% 的时间都输出所有 trace、metric 和 log？应该对多少服务流量采样？我想建议答案是 "视情况而定"。在服务的生命周期中——从开发到持续部署——所需遥测数据各有不同。当客户端遇到错误或服务遭遇大规模扩展时，它也会变化。

---

更改服务遥测配置或采样率是可能的。通常只需最少的代码变更和一个部署流程。这看起来不多，但在整个系统中面对这样的变更时，我们往往倾向回避。相反，常见做法是尽可能多地采集数据，这本身就会带来问题。能否在无这些障碍的情况下动态修改服务遥测？多亏了 [OpAMP](https://github.com/open-telemetry/opamp-go) 协议及其背后的人，我相信答案即将改变。

> 💡 **译注**：**OpAMP（Open Agent Management Protocol，开放 Agent 管理协议）** 用于远程管理大量数据采集 agent——可下发配置、推送升级包、收集 agent 状态。它使 OTel Collector/agent 从 "部署后配置固定" 变为 "运行时可被中心化远程操控"。下图示意 OpAMP 的位置：
>
> ```
>   OpAMP Server (中心管控面)
>        ▲ │  ① 下发 effective config
>        │ ▼  ② 上报 agent 状态/健康
>   OpAMP Client (内嵌于 agent / supervisor)
>        │
>        ▼  ③ 应用新配置（如开启/关闭插桩、调整采样率）
>   OTel Agent / 被管服务  ──遥测──▶  后端
> ```

OpAMP 全称 [Open Agent Management Protocol](https://github.com/open-telemetry/opamp-spec/blob/49860fd67177e4f80d9778831472ab106e4ae951/specification.md?from_branch=main)。它旨在管理大规模 agent 集群，其 Go 语言[实现](https://github.com/open-telemetry/opamp-go/)处于 Beta 阶段。它支持配置变更和包下载。它定义 OpAMP server 与 OpAMP client 之间的通信，但不预设任何特定的 client-agent 关系，赋予其很大的灵活性。

在下面的示例中，我们将创建一个简单的 Go 语言 server，为它插桩，然后用 OpAMP server 和 supervisor 控制它。我们不会深入 OpAMP 实现本身，而是通过这些示例聚焦其影响。

首先，看这个基本的 go server：

```go
package main

import (
	"fmt"
	"log"
	"net/http"
)

func httpHandler(w http.ResponseWriter, r *http.Request) {
	fmt.Fprintf(w, "Hi! This action could create a trace!")
}

func main() {
	handler := http.HandlerFunc(httpHandler)
	http.Handle("/", handler)
	fmt.Println("Starting server on port 8080")
	log.Fatal(http.ListenAndServe(":8080", nil))
}
```

接下来，添加一个名为 `effective.yaml` 的基础配置文件，与 main.go 放在同一文件夹：

```yaml
instrument: false
```

为 server 添加一个基础配置处理器：

```go
package main

import (
   "fmt"
   "gopkg.in/yaml.v3"
   "io/ioutil"
   "log"
   "net/http"
   "path/filepath"
)

type configurations struct {
   Instrument bool
}

func httpHandler(w http.ResponseWriter, r *http.Request) {
   fmt.Fprintf(w, "Hi! This action could create a trace!")
}

func main() {
   filename, _ := filepath.Abs("./effective.yaml")
   yamlFile, _ := ioutil.ReadFile(filename)

   var config configurations
   yaml.Unmarshal(yamlFile, &config)

   handler := http.HandlerFunc(httpHandler)
   http.Handle("/", handler)
   fmt.Println("Starting server on port 8080")
   log.Fatal(http.ListenAndServe(":8080", nil))
}
```

接下来，用插桩包裹 handler，并用配置文件作为条件。类似这样：

```go
package main

import (
   "context"
   "fmt"
   "go.opentelemetry.io/contrib/instrumentation/net/http/otelhttp"
   "go.opentelemetry.io/otel"
   "go.opentelemetry.io/otel/exporters/stdout/stdouttrace"
   sdktrace "go.opentelemetry.io/otel/sdk/trace"
   "go.opentelemetry.io/otel/trace"
   "gopkg.in/yaml.v3"
   "io/ioutil"
   "log"
   "net/http"
   "os"
   "path/filepath"
)

type configurations struct {
   Instrument bool
}

var tracer trace.Tracer

func newConsoleExporter() (sdktrace.SpanExporter, error) {
   return stdouttrace.New(
      stdouttrace.WithWriter(os.Stdout),
      stdouttrace.WithPrettyPrint(),
   )
}

func httpHandler(w http.ResponseWriter, r *http.Request) {
   fmt.Fprintf(w, "Hi! This action could create a trace!")
}

func setHandler(handler http.Handler, config configurations) http.Handler {
   if config.Instrument {
      return otelhttp.NewHandler(handler, "instrumentation activated by OpAMP")
   }
   return http.HandlerFunc(httpHandler)
}

func main() {
   filename, _ := filepath.Abs("./effective.yaml")
   yamlFile, _ := ioutil.ReadFile(filename)

   var config configurations
   yaml.Unmarshal(yamlFile, &config)

   exp, _ := newConsoleExporter()
   tp := sdktrace.NewTracerProvider(sdktrace.WithBatcher(exp))
   defer func() { _ = tp.Shutdown(context.Background()) }()

   otel.SetTracerProvider(tp)

   tracer = tp.Tracer("ControlledOpAMPAgentDemo")
   handler := http.HandlerFunc(httpHandler)
   http.Handle("/", setHandler(handler, config))
   fmt.Println("Starting server on port 8080")
   log.Fatal(http.ListenAndServe(":8080", nil))
}
```

构建并运行此应用：

```shell
go build .
go run .
```

打开浏览器访问 <http://localhost:8080>。不会有特别现象。是时候加点 OpAMP 了。Git clone [opamp-go](https://github.com/open-telemetry/opamp-go) 并运行 server：

```shell
cd internal/examples/server
go run .
```

访问 <http://localhost:4321> 验证 server 正在运行。注意没有 agent 显示：

![No agents display on opamp server demo UI](<https://opentelemetry.io/blog/2022/opamp/opamp-server-no-agents.png)

接下来，编辑 internal/examples/supervisor/bin/supervisor.yaml 指向我们的 agent。应类似这样：

```yaml
server:
  endpoint: ws://127.0.0.1:4320/v1/opamp
agent:
  executable: <absolute|relative path to previous build>
```

然后开一个新终端运行：

```shell
cd internal/examples/supervisor/bin
go build -o ./supervisor ../main.go
./supervisor
```

我们现在有了一个由 OpAMP server、supervisor 和我们的 server 组成的系统。

![OpAMP server, supervisor and agent relations](<https://opentelemetry.io/blog/2022/opamp/opamp-server-supervisor-agent-relations.png)

通过 supervisor，我们现在可在 <http://localhost:4321> 看到运行中的 agent。选中它并将 `instrument: true` 传到其配置。

![Our service configurations over opamp server](<https://opentelemetry.io/blog/2022/opamp/opamp-server-agent-config.png)

你可在 supervisor 控制台日志中看到变化：

```console
Received remote config from server, hash=0008886301f3ccb3520216823cfa09a.
Effective config changed.
Config is changed. Signal to restart the agent.
Restarting the agent with the new config.
Stopping agent process, PID=19206
Agent process PID=19206 successfully stopped.
Starting agent <agent path>
Agent process started, PID=19506
```

最后访问 <http://localhost:8080>。trace 现在应出现在 `internal/examples/supervisor/bin/agent.log`。

```text
Starting server on port 8080
{
   "Name": "instrumentation activated by OpAMP server",
   "SpanContext": {
      "TraceID": "d2f76958023624d4c1def3f44899b6d4",
      "SpanID": "085510f551dc31a1",
      "TraceFlags": "01",
      "TraceState": "",
      "Remote":false
   ...
```

这些行就是 trace 本身！

总结一下，我们这里有一个 server，它控制我们的服务是否生成 trace。试试用 `instrument: false` 配置关闭它。

这是一个非常基础的实现。在 OpAMP 之上构建一个系统可作为插桩编排器。其起点是能从外部为系统添加并匹配量身定制的动态遥测。想象一下 AI 在这类系统能实现什么——它可采集整个系统的指标，自动并动态地向任何检测到的瓶颈添加 trace/log 采集。使用此协议开启了诸多新可能，我相信它有潜力改变我们对遥测的思考方式。

---

## 总结

**关键结论**

- OpAMP 允许在运行时动态修改服务的遥测配置（如采样率、插桩级别），无需重新部署代码
- 远程配置管理：动态推送配置到 agents
- 包下载：自动更新 agent 二进制或插件

*（本段由正文结构与核心要点自动整理。）*
