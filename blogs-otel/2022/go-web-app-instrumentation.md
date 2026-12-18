# Go Web 应用插桩

> 原文标题：Go Web-app Instrumentation
> 原文链接：<https://opentelemetry.io/blog/2022/go-web-app-instrumentation/>
> 发布日期：文中未注明

---

## 核心要点

- 1. 安装 Gin 和 Mongo-driver
- 2. 设置 gin 和 mongo 以监听 "/todo"
- 3. 创建一些待办事项来初始化 Mongo
- 1. 安装 OTel SDK，运行
- 2. 为 Gin 和 Mongo 库做插桩以生成 trace

## 导读

在这篇博文中，你将手把手学习如何在无需任何前置知识的情况下，使用 OpenTelemetry Go 创建和可视化 trace。（全文分 2 个小节展开。）

---

我们将从创建一个使用 Mongo 和 Gin 框架的简单待办（to-do）应用开始。然后，我们将 tracing 数据发送到 Jaeger Tracing 进行可视化。你可以在[这个 GitHub 仓库](https://github.com/aspecto-io/opentelemetry-examples/tree/d522230db13780dfd0352ccb7ac63cf021d62108/go?from_branch=master)中找到所有相关文件。

![OpenTelemetry Go - The Mandalorian](<https://opentelemetry.io/blog/2022/go-web-app-instrumentation/OpenTelemetry-Go-The-Mandalorian-2048x1406.png)

## Hello world：OpenTelemetry Go 示例

我们将从创建待办服务开始，安装两个库（Gin 和 Mongo）来理解插桩的工作方式。

### 第 1 步：为待办应用创建 main.go 文件

1. 安装 Gin 和 Mongo-driver

   ```shell
   go get -u github.com/gin-gonic/gin
   go get go.mongodb.org/mongo-driver/mongo
   ```

2. 设置 gin 和 mongo 以监听 "/todo"

3. 创建一些待办事项来初始化 Mongo

   ```go
   package main
   import (
       "context"
       "net/http"
       "github.com/gin-gonic/gin"
       "go.mongodb.org/mongo-driver/bson"
       "go.mongodb.org/mongo-driver/mongo"
       "go.mongodb.org/mongo-driver/mongo/options"
   )

   var client * mongo.Client

   func main() {
       connectMongo()
       setupWebServer()
   }

   func connectMongo() {
       opts: = options.Client()
       opts.ApplyURI("mongodb://localhost:27017")
       client, _ = mongo.Connect(context.Background(), opts)
       //Seed the database with todo's
       docs: = [] interface {} {
           bson.D {
                   {
                       "id", "1"
                   }, {
                       "title", "Buy groceries"
                   }
               },
               bson.D {
                   {
                       "id", "2"
                   }, {
                       "title", "install Aspecto.io"
                   }
               },
               bson.D {
                   {
                       "id", "3"
                   }, {
                       "title", "Buy dogz.io domain"
                   }
               },
       }
       client.Database("todo").Collection("todos").InsertMany(context.Background(), docs)
   }

   func setupWebServer() {
       r: = gin.Default()
       r.GET("/todo", func(c * gin.Context) {
           collection: = client.Database("todo").Collection("todos")
           //Important: Make sure to pass c.Request.Context() as the context and not c itself - TBD
           cur, findErr: = collection.Find(c.Request.Context(), bson.D {})
           if findErr != nil {
               c.AbortWithError(500, findErr)
               return
           }
           results: = make([] interface {}, 0)
           curErr: = cur.All(c, & results)
           if curErr != nil {
               c.AbortWithError(500, curErr)
               return
           }
           c.JSON(http.StatusOK, results)
       })
       _ = r.Run(":8080")
   }
   ```

现在我们的小待办应用已经就绪，让我们引入 OpenTelemetry。

### 第 2 步：安装 OpenTelemetry Go

我们将配置 OpenTelemetry 来为 Go 应用做插桩。

1. 安装 OTel SDK，运行：

   ```shell
   go get go.opentelemetry.io/otel /
   go.opentelemetry.io/otel/sdk /
   ```

2. 为 Gin 和 Mongo 库做插桩以生成 trace。

3. Gin 和 Mongo 插桩：安装 otelgin 和 otelmongo

   ```shell
   go get go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin /
   go get go.opentelemetry.io/contrib/instrumentation/go.mongodb.org/mongo-driver/mongo/otelmongo
   ```

### Gin 插桩：gin.Context

我们之前讨论过上下文传播（context propagation）的概念——在分布式服务之间传递元数据以关联系统中的事件。

Gin 框架有自己的类型 gin.Context，它作为参数传递给 HTTP handler。然而，应该传递给 Mongo 操作的 context 是标准库的 Context 对象，可通过 gin.Context.Request.Context 获取。

> 💡 **译注**：**context propagation（上下文传播）**：在分布式追踪中，trace context（包含 trace ID、span ID 等）需要随请求在服务间传递，使各服务产生的 span 能串联成一条完整 trace。在 Go 中通过 `context.Context` 对象传递。

```go
//Make sure to pass c.Request.Context() as the context and not c itself
cur, findErr := collection.Find(c.Request.Context(), bson.D{})
```

所以请确保将 Context 传递给 MongoDB 操作。更多信息请参阅此 issue。

现在我们的待办应用已经准备就绪并完成了插桩。是时候充分发挥 OpenTelemetry 的威力了。可视化 trace 的能力正是这项技术真正强大的排查能力所在。

对于可视化，我们将使用开源的 Jaeger Tracing。

## 使用 Jaeger 进行可视化

### OpenTelemetry Go 与 Jaeger Tracing：将 trace 导出到 Jaeger

[Jaeger Tracing](https://www.aspecto.io/blog/jaeger-tracing-the-ultimate-guide/) 是一组管理整个分布式追踪"栈"的开源项目套件：客户端、collector 和 UI。Jaeger UI 是最常用的开源 trace 可视化工具。

设置如下：

1. 安装 Jaeger exporter

   ```shell
   go get go.opentelemetry.io/otel/exporters/jaeger
   ```

2. 创建一个 tracing 文件夹和一个 jaeger.go 文件

3. 在文件中添加以下代码

   ```go
   package tracing
   import (
       "go.opentelemetry.io/otel/exporters/jaeger"
       "go.opentelemetry.io/otel/sdk/resource"
       sdktrace "go.opentelemetry.io/otel/sdk/trace"
       semconv "go.opentelemetry.io/otel/semconv/v1.4.0"
   )

   func JaegerTracerProvider()(*sdktrace.TracerProvider, error) {
       exp, err: = jaeger.New(jaeger.WithCollectorEndpoint(jaeger.WithEndpoint("http://localhost:14268/api/traces")))
       if err != nil {
           return nil, err
       }
       tp: = sdktrace.NewTracerProvider(
           sdktrace.WithBatcher(exp),
           sdktrace.WithResource(resource.NewWithAttributes(
               semconv.SchemaURL,
               semconv.ServiceNameKey.String("todo-service"),
               semconv.DeploymentEnvironmentKey.String("production"),
           )),
       )
       return tp, nil
   }
   ```

4. 回到 main.go 文件，修改代码以使用我们刚创建的 JaegerTracerProvider 函数

   ```go
   func main() {
       tp, tpErr: = tracing.JaegerTracerProvider()
       if tpErr != nil {
           log.Fatal(tpErr)
       }
       otel.SetTracerProvider(tp)
       otel.SetTextMapPropagator(propagation.NewCompositeTextMapPropagator(propagation.TraceContext {}, propagation.Baggage {}))
       connectMongo()
       setupWebServer()
   }
   ```

   接下来，我们将把安装好的插桩接入。

5. 添加 Mongo 插桩。在我们的 connectMongo 函数中添加这一行

   ```go
   opts.Monitor = otelmongo.NewMonitor()
   ```

   函数应如下所示：

   ```go
   func connectMongo() {
       opts: = options.Client()
       //Mongo OpenTelemetry instrumentation
       opts.Monitor = otelmongo.NewMonitor()
       opts.ApplyURI("mongodb://localhost:27017")
       client, _ = mongo.Connect(context.Background(), opts)
       //Seed the database with some todo's
       docs: = [] interface {} {
           bson.D {
                   {
                       "id", "1"
                   }, {
                       "title", "Buy groceries"
                   }
               },
               bson.D {
                   {
                       "id", "2"
                   }, {
                       "title", "install Aspecto.io"
                   }
               },
               bson.D {
                   {
                       "id", "3"
                   }, {
                       "title", "Buy dogz.io domain"
                   }
               },
       }
       client.Database("todo").Collection("todos").InsertMany(context.Background(), docs)
   }
   ```

   现在添加 Gin 插桩。

6. 转到 startWebServer 函数，在创建 gin 实例后紧接添加这一行

   ```go
   r.Use(otelgin.Middleware("todo-service"))
   ```

   函数应如下所示

   ```go
   func startWebServer() {
       r: = gin.Default()
       //Gin OpenTelemetry instrumentation
       r.Use(otelgin.Middleware("todo-service"))
       r.GET("/todo", func(c * gin.Context) {
           collection: = client.Database("todo").Collection("todos")
           //make sure to pass c.Request.Context() as the context and not c itself
           cur, findErr: = collection.Find(c.Request.Context(), bson.D {})
           if findErr != nil {
               c.AbortWithError(500, findErr)
               return
           }
           results: = make([] interface {}, 0)
           curErr: = cur.All(c, & results)
           if curErr != nil {
               c.AbortWithError(500, curErr)
               return
           }
           c.JSON(http.StatusOK, results)
       })
       _ = r.Run(":8080")
   }
   ```

完整的 `main.go` 文件如下。现在我们终于可以导出到 Jaeger 了。

   ```go
   package main
   import (
       "context"
       "log"
       "net/http"
       "github.com/aspecto-io/opentelemetry-examples/tracing"
       "github.com/gin-gonic/gin"
       "go.mongodb.org/mongo-driver/bson"
       "go.mongodb.org/mongo-driver/mongo"
       "go.mongodb.org/mongo-driver/mongo/options"
       "go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin"
       "go.opentelemetry.io/contrib/instrumentation/go.mongodb.org/mongo-driver/mongo/otelmongo"
       "go.opentelemetry.io/otel"
       "go.opentelemetry.io/otel/propagation"
   )

   var client * mongo.Client

   func main() {
       //Export traces to Jaeger
       tp, tpErr: = tracing.JaegerTracerProvider()
       if tpErr != nil {
           log.Fatal(tpErr)
       }
       otel.SetTracerProvider(tp)
       otel.SetTextMapPropagator(propagation.NewCompositeTextMapPropagator(propagation.TraceContext {}, propagation.Baggage {}))
       connectMongo()
       startWebServer()
   }

   func connectMongo() {
       opts: = options.Client()
       //Mongo OpenTelemetry instrumentation
       opts.Monitor = otelmongo.NewMonitor()
       opts.ApplyURI("mongodb://localhost:27017")
       client, _ = mongo.Connect(context.Background(), opts)
       //Seed the database with some todo's
       docs: = [] interface {} {
           bson.D {
                   {
                       "id", "1"
                   }, {
                       "title", "Buy groceries"
                   }
               },
               bson.D {
                   {
                       "id", "2"
                   }, {
                       "title", "install Aspecto.io"
                   }
               },
               bson.D {
                   {
                       "id", "3"
                   }, {
                       "title", "Buy dogz.io domain"
                   }
               },
       }
       client.Database("todo").Collection("todos").InsertMany(context.Background(), docs)
   }

   func startWebServer() {
       r: = gin.Default()
       //gin OpenTelemetry instrumentation
       r.Use(otelgin.Middleware("todo-service"))
       r.GET("/todo", func(c * gin.Context) {
           collection: = client.Database("todo").Collection("todos")
           //Make sure to pass c.Request.Context() as the context and not c itself
           cur, findErr: = collection.Find(c.Request.Context(), bson.D {})
           if findErr != nil {
               c.AbortWithError(500, findErr)
               return
           }
           results: = make([] interface {}, 0)
           curErr: = cur.All(c, & results)
           if curErr != nil {
               c.AbortWithError(500, curErr)
               return
           }
           c.JSON(http.StatusOK, results)
       })
       _ = r.Run(":8080")
   }
   ```

### 将 trace 导出到 Jaeger

1. 用 `go run main.go` 运行 todo-service。
2. 要生成一些 trace，向 <http://localhost:8080/todo> 发一个 HTTP GET 请求。
3. 要查看 trace，在 <http://localhost:16686/search> 打开 Jaeger。

你现在可以看到 Jaeger UI 了。选择 todo-service 并点击 Find traces。你应该在右侧看到你的 trace：

![Jaeger UI displays opentelemetry traces in go for our todo-service](<https://opentelemetry.io/blog/2022/go-web-app-instrumentation/jaeger-otel-todo.png)

Jaeger UI 显示了待办服务的 OpenTelemetry Go trace。点击 trace，你可以深入查看更多细节，以便进一步自行调查：

![Jaeger UI. To-do service drill down](<https://opentelemetry.io/blog/2022/go-web-app-instrumentation/jaeger-otel-todo-drill-down.png)

## 总结

就这些了！我们希望这篇指南信息丰富且易于跟随。你可以在我们的 GitHub [仓库](https://github.com/aspecto-io/opentelemetry-examples/tree/d522230db13780dfd0352ccb7ac63cf021d62108/go?from_branch=master)中找到所有可直接使用的文件。

_本文的一个版本最初发布于 Aspecto 博客（[原文链接](https://www.aspecto.io/blog/opentelemetry-go-getting-started/)）。_
