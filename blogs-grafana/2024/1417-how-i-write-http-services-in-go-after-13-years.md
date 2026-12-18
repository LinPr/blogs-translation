# 写了 13 年 Go，我现在这样写 HTTP 服务

> 原文标题：How I write HTTP services in Go after 13 years
> 原文链接：https://grafana.com/blog/how-i-write-http-services-in-go-after-13-years/
> 发布日期：2024-02-10

---


## 核心要点

- 1. 我的 handler 以前是挂在 server struct 上的方法，现在不再这样了
- 4. 我增加了更多小节，因此建议所有人都完整读一遍
- （另外，给那些发现 Go 其实还没到 13 岁的较真读者一个说明：我从 Go r59 版本就开始写 HTTP 服务了
- （比如，你来了个还停留在 1990 年代的新老板，他想要加 XML 支持
- 1. 调用函数拿到 http.Handler —— 你必须传入所有必需的依赖（这是特性）

## 导读

差不多六年前，我写过一篇博客，概述[我如何用 Go 写 HTTP 服务](https://pace.dev/blog/2018/05/09/how-I-write-http-services-after-eight-years.html)。现在我又来了，再讲一次我用 Go 写 HTTP 服务的方式。（全文分 13 个小节展开。）

---

那篇原文小小地火了一把，也引发了一些很好的讨论，并影响了我今天做事的方式。在主持了多年 [Go Time 播客](https://changelog.com/gotime)、在 [X/Twitter](https://twitter.com/matryer) 上讨论 Go、以及多年来维护这类代码积累了更多经验之后，我觉得是时候更新一版了。

（另外，给那些发现 Go 其实还没到 13 岁的较真读者一个说明：我从 Go [r59 版本](https://go.dev/doc/devel/pre_go1#r59)就开始写 HTTP 服务了。）

本文涵盖一系列与用 Go 构建服务相关的话题，包括：

- 如何组织 server 与 handler，以获得最大的可维护性
- 快速启动与优雅关闭的优化技巧
- 如何抽取适用于多种请求的公共逻辑
- 深入探讨如何正确地测试你的服务

从小项目到大项目，这些实践对我而言经受住了时间考验，我希望对你也是如此。

## 这篇文章写给谁

写给你的。写给所有打算用 Go 写某种 HTTP 服务的人。如果你正在学 Go，这篇文章也可能有用，因为很多示例都遵循良好实践。有经验的 gopher 也许还能学到一些不错的模式。

要最大化本文的用处，你需要了解 Go 的基础知识。如果你觉得自己还没到那个程度，我极力推荐 Chris James 的 [Learn Go with tests](https://quii.gitbook.io/learn-go-with-tests/)。想听 Chris 讲更多，可以看看我们和 Ben Johnson 一起做的那期 Go Time：[The files and folders of Go projects](https://changelog.com/gotime/278)。

如果你熟悉本文的旧版本，这一节简要列出现在的不同之处。如果你想从头读起，跳到下一节。

1. 我的 handler 以前是挂在 server struct 上的方法，现在不再这样了。如果某个 handler 函数想要一个依赖，它完全可以自己作为参数要过来。当你只想测试单个 handler 时，不会再有意外冒出来的依赖。
2. 我过去更偏好 `http.HandlerFunc` 而不是 `http.Handler` —— 但有足够多的第三方库首先考虑的是 `http.Handler`，所以拥抱它更合理。`http.HandlerFunc` 依然极其有用，但现在大多数东西都以接口类型来表示。两种方式差别不大。
3. 我增加了更多关于测试的内容，包括一些「个人主张」。
4. 我增加了更多小节，因此建议所有人都完整读一遍。

## `NewServer` 构造函数

先从任何 Go 服务的骨架说起：server。`NewServer` 函数负责创建主要的 `http.Handler`。通常每个服务一个，我依靠 HTTP 路由把流量分派到该服务内正确的 handler，因为：

- `NewServer` 是一个大构造函数，把所有依赖都作为参数接收
- 尽可能返回 `http.Handler`；情况更复杂时可以返回一个专用类型
- 它通常自己配置 muxer，并调用 `routes.go`

例如，你的代码可能类似这样：


```
func NewServer(
    logger *Logger
    config *Config
    commentStore *commentStore
    anotherStore *anotherStore
) http.Handler {
    mux := http.NewServeMux()
    addRoutes(
        mux,
        Logger,
        Config,
        commentStore,
        anotherStore,
    )
    var handler http.Handler = mux
    handler = someMiddleware(handler)
    handler = someMiddleware2(handler)
    handler = someMiddleware3(handler)
    return handler
}
```

在不需要全部依赖的测试用例中，我传入 `nil` 作为「这里不会用到」的信号。

`NewServer` 构造函数负责所有作用于全部端点的顶层 HTTP 事项，例如 CORS、认证中间件与日志：


```
var handler http.Handler = mux
handler = logging.NewLoggingMiddleware(logger, handler)
handler = logging.NewGoogleTraceIDMiddleware(logger, handler)
handler = checkAuthHeaders(handler)
return handler
```

搭建 server 通常就是用 Go 内置的 `http` 包把它暴露出去：


```
srv := NewServer(
    logger,
    config,
    tenantsStore,
    slackLinkStore,
    msteamsLinkStore,
    proxy,
)
httpServer := &http.Server{
    Addr:    net.JoinHostPort(config.Host, config.Port),
    Handler: srv,
}
go func() {
    log.Printf("listening on %s\n", httpServer.Addr)
    if err := httpServer.ListenAndServe(); err != nil && err != http.ErrServerClosed {
        fmt.Fprintf(os.Stderr, "error listening and serving: %s\n", err)
    }
}()
var wg sync.WaitGroup
wg.Add(1)
go func() {
    defer wg.Done()
    <-ctx.Done()
    shutdownCtx := context.Background()
    shutdownCtx, cancel := context.WithTimeout(shutdownCtx, 10 * time.Second)
    defer cancel()
    if err := httpServer.Shutdown(shutdownCtx); err != nil {
        fmt.Fprintf(os.Stderr, "error shutting down http server: %s\n", err)
    }
}()
wg.Wait()
return nil
```

### 长长的参数列表

一定存在某个临界点，超过它就不该再这么干了；但大多数时候我很乐意把依赖列表作为参数加进去。它们有时确实会变得很长，但我认为仍然值得。

是的，这样省掉了定义 struct，但真正的好处是我从参数里得到了稍多一些的类型安全。用 struct 时我可以跳过任何不喜欢的字段，但函数会逼着我把话讲清楚。用 struct 我得去查字段才知道怎么设置；而函数如果参数不对，根本调不通。

如果你把它排成竖排列表，其实也不算难看 —— 就像我在现代前端代码里看到的那样：


```
srv := NewServer(
    logger,
    config,
    tenantsStore,
    commentsStore,
    conversationService,
    chatGPTService,
)
```

## 在 `routes.go` 中映射出完整 API 表面

这个文件是服务中唯一列出所有路由的地方。

有时候你难免会把路由分散到别处，但能在一个文件里看到某个项目的整个 API 表面，是非常有用的。

由于 `NewServer` 构造函数里那串长长的依赖参数，你的 routes 函数里通常也会出现同样的列表。不过还是那句话，不算难看。而且得益于 Go 的类型检查，你很快就会知道是不是漏了什么或者顺序搞错了。


```
func addRoutes(
    mux                 *http.ServeMux,
    logger              *logging.Logger,
    config              Config,
    tenantsStore        *TenantsStore,
    commentsStore       *CommentsStore,
    conversationService *ConversationService,
    chatGPTService      *ChatGPTService,
    authProxy           *authProxy
) {
    mux.Handle("/api/v1/", handleTenantsGet(logger, tenantsStore))
    mux.Handle("/oauth2/", handleOAuth2Proxy(logger, authProxy))
    mux.HandleFunc("/healthz", handleHealthzPlease(logger))
    mux.Handle("/", http.NotFoundHandler())
}
```

在我的示例里，`addRoutes` 不返回 error。任何可能抛错的东西都被移到 `run` 函数里，并在到达这里之前处理好，从而让这个函数保持简单扁平。当然，如果你的某些 handler 出于某些原因确实要返回 error，那也没问题，这里同样可以返回 error。

## `func main()` 只调用 `run()`

`run` 函数就像 `main` 函数，区别在于它把操作系统层面的基础设施作为参数接收进来，并返回 —— 你猜到了 —— 一个 error。

我希望 `func main()` 的签名是 `func main() error`。或者像 C 那样可以返回退出码：`func main() int`。通过拥有一个极其简单的 `main` 函数，你的梦想也能成真：


```
func run(ctx context.Context, w io.Writer, args []string) error {
    ctx, cancel := signal.NotifyContext(ctx, os.Interrupt)
    defer cancel()

    // ...
}

func main() {
    ctx := context.Background()
    if err := run(ctx, os.Stdout, os.Args); err != nil {
        fmt.Fprintf(os.Stderr, "%s\n", err)
        os.Exit(1)
    }
}
```

> 编辑说明：我过去把 `signal.NotifyContext` 那部分放在 `main` 里，但 Dave Henderson（以及另外几个人）指出这样 `cancel` 不会被调用，所以我把它移进了 `run` 函数。

上面的代码直接调用 `run`，后者创建一个 context，该 context 会被 `Ctrl+C` 或等价操作取消。如果 `run` 返回 `nil`，函数正常退出。如果返回 error，我们把它写到 stderr 并以非零码退出。如果我写的是退出码有意义的命令行工具，我会同时返回一个 int，这样就可以写测试断言返回了正确的退出码。

操作系统层面的基础设施作为参数传入 run。例如，如果程序支持 flag，你可能会传入 `os.Args`，甚至传入 `os.Stdin`、`os.Stdout`、`os.Stderr` 作为依赖。这会让你的程序容易测试得多，因为测试代码可以调用 run 来执行你的程序，并通过传入不同参数来控制命令行参数以及所有流。

下表列出传给 run 函数的输入参数示例：

|  |  |  |
| --- | --- | --- |
| **值** | **类型** | **说明** |
| `os.Args` | `[]string` | 执行程序时传入的参数。也用于解析 flag。 |
| `os.Stdin` | `io.Reader` | 用于读取输入 |
| `os.Stdout` | `io.Writer` | 用于写出输出 |
| `os.Stderr` | `io.Writer` | 用于写出错误日志 |
| `os.Getenv` | `func(string) string` | 用于读取环境变量 |
| `os.Getwd` | `func() (string, error)` | 获取工作目录 |

如果你远离任何全局作用域数据，通常就能在更多地方使用 `t.Parallel()`，从而加速测试套件。一切都是自包含的，因此多次调用 `run` 不会互相干扰。

我经常写出这样的 `run` 函数签名：


```
func run(
    ctx    context.Context,
    args   []string,
    getenv func(string) string,
    stdin  io.Reader,
    stdout, stderr io.Writer,
) error
```

现在进了 `run` 函数内部，我们就可以回到写普通 Go 代码的状态，可以毫无顾忌地返回 error 了。我们 gopher 就是爱返回 error，越早承认这一点，网上那些人就能越早赢了然后走开。

### 优雅关闭

如果你在跑大量测试，程序在每个测试结束后停下来就很重要。（另一种选择是所有测试共用一个实例，但那由你决定。）

context 会一路传下去。当终止信号到达程序时它会被取消，所以在每一层都尊重它很重要。最低限度是把它传给依赖。更好的做法是，在任何长时间运行或循环的代码里检查 `Err()` 方法，如果返回 error 就停下正在做的事并把它往上返回。这有助于 server 优雅关闭。如果你还起了其他 goroutine，也可以用这个 context 来决定是否该让它们停下。

### 控制环境

`args` 与 `getenv` 参数给了我们几种通过 flag 与环境变量控制程序行为的方式。flag 通过 args 处理（只要你不使用全局作用域版本的 flag，而是在 `run` 内部使用 `flags.NewFlagSet`），这样就能用不同的值调用 run：


```
args := []string{
    "myapp",
    "--out", outFile,
    "--fmt", "markdown",
}
go run(ctx, args, etc.)
```

如果你的程序用环境变量而不是 flag（或者两者都用），`getenv` 函数让你可以接入不同的值，而无需改动真实环境。


```
getenv := func(key string) string {
    switch key {
    case "MYAPP_FORMAT":
        return "markdown"
    case "MYAPP_TIMEOUT":
        return "5s"
    default:
        return ""
}
go run(ctx, args, getenv)
```

对我来说，用这种 `getenv` 技巧比用 `t.SetEnv` 控制环境变量更好，因为你可以继续通过 `t.Parallel()` 并行跑测试，而 `t.SetEnv` 不允许。

在写命令行工具时这个技巧更有用，因为你经常想用不同设置运行程序来测试它的全部行为。

在 `main` 函数里，我们传入真实的东西：


```
func main() {
    ctx := context.Background()
    if err := run(ctx, os.Getenv, os.Stderr); err != nil {
        fmt.Fprintf(os.Stderr, "%s\n", err)
        os.Exit(1)
    }
}
```

## Maker 函数返回 handler

我的 handler 函数不直接实现 `http.Handler` 或 `http.HandlerFunc`，而是返回它们。具体来说，它们返回 `http.Handler` 类型。


```
// handleSomething handles one of those web requests
// that you hear so much about.
func handleSomething(logger *Logger) http.Handler {
    thing := prepareThing()
    return http.HandlerFunc(
        func(w http.ResponseWriter, r *http.Request) {
            // use thing to handle request
            logger.Info(r.Context(), "msg", "handleSomething")
        }
    )
}
```

这个模式让每个 handler 拥有自己的闭包环境。你可以在这个空间里做初始化工作，数据在被调用时对 handler 可用。

务必只读取共享数据。如果 handler 会修改任何东西，你就需要 mutex 之类的东西来保护它。

在这里保存程序状态通常不是你想要的做法。在大多数云环境中，你无法信任代码会长期持续运行。取决于生产环境，server 常常会为节省资源而关停，甚至因为其他原因直接崩溃。你的服务也可能有多个实例在运行，请求以不可预测的方式被负载均衡到它们之上。在这种情况下，一个实例只能访问自己的本地数据。所以在真实项目里，最好用数据库或其他存储 API 来持久化数据。

## 在一处处理解码与编码

每个服务都需要解码请求体、编码响应体。这是一个经受住时间考验的合理抽象。

我通常会有一对辅助函数，分别叫 encode 与 decode。下面这个使用泛型的示例说明你其实只是包了几行基础代码 —— 我一般不会这么做，但当你需要为所有 API 统一在这里做改动时，它就变得有用了。（比如，你来了个还停留在 1990 年代的新老板，他想要加 XML 支持。）


```
func encode[T any](w http.ResponseWriter, r *http.Request, status int, v T) error {
    w.Header().Set("Content-Type", "application/json")
    w.WriteHeader(status)
    if err := json.NewEncoder(w).Encode(v); err != nil {
        return fmt.Errorf("encode json: %w", err)
    }
    return nil
}

func decode[T any](r *http.Request) (T, error) {
    var v T
    if err := json.NewDecoder(r.Body).Decode(&v); err != nil {
        return v, fmt.Errorf("decode json: %w", err)
    }
    return v, nil
}
```

有趣的是，编译器能从参数推断类型，所以调用 encode 时不必指定类型：


```
err := encode(w, r, http.StatusOK, obj)
```

但因为在 decode 里类型是返回值，所以你需要指定期望的类型：


```
decoded, err := decode[CreateSomethingRequest](r)
```

我尽量不去过度改造这些函数，但过去我曾对一个能很好地嵌入 decode 函数的简单校验接口非常满意。

## 校验数据

我喜欢简单的接口。实际上，是热爱。单方法接口实现起来太容易了。所以在校验对象时，我喜欢这样做：


```
// Validator is an object that can be validated.
type Validator interface {
    // Valid checks the object and returns any
    // problems. If len(problems) == 0 then
    // the object is valid.
    Valid(ctx context.Context) (problems map[string]string)
}
```

`Valid` 方法接收一个 context（可选，但过去对我有用）并返回一个 map。如果某个字段有问题，就用它的名字作为 key，把人类可读的问题说明作为 value。

这个方法可以做任何校验 struct 字段所需的事。例如，它可以检查：

- 必填字段不为空
- 特定格式的字符串（如 email）正确
- 数值在可接受范围内

如果你需要做更复杂的事情，比如在数据库里检查某个字段，那应该放在别处；它可能重要到不该算作「快速校验」，你也不会期望在这类函数里看到那种东西 —— 否则很容易被藏在角落里。

然后我用类型断言判断对象是否实现了该接口。或者在泛型世界里，我可能选择更明确地表达意图 —— 修改 decode 方法，强制要求实现该接口。


```
func decodeValid[T Validator](r *http.Request) (T, map[string]string, error) {
    var v T
    if err := json.NewDecoder(r.Body).Decode(&v); err != nil {
        return v, nil, fmt.Errorf("decode json: %w", err)
    }
    if problems := v.Valid(r.Context()); len(problems) > 0 {
        return v, problems, fmt.Errorf("invalid %T: %d problems", v, len(problems))
    }
    return v, nil, nil
}
```

这段代码中，`T` 必须实现 `Validator` 接口，并且 `Valid` 方法必须返回零个问题，对象才算成功解码。

返回 `nil` 作为 problems 是安全的，因为我们会检查 `len(problems)`，对 `nil` map 它会得到 `0`，而且不会 panic。

## 中间件的适配器模式

中间件函数接收一个 `http.Handler`，返回一个新的 handler，它可以在调用原 handler 之前和/或之后运行代码 —— 也可以决定完全不调用原 handler。

一个例子是检查用户是否为管理员：


```
func adminOnly(h http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        if !currentUser(r).IsAdmin {
            http.NotFound(w, r)
            return
        }
        h(w, r)
    })
}
```

handler 内部的逻辑可以选择是否调用原 handler。上面例子中，如果 `IsAdmin` 为 false，handler 会返回 `HTTP 404 Not Found` 并 return（即中止）；注意 `h` handler 没有被调用。如果 `IsAdmin` 为 true，则允许用户访问该路由，于是执行被交给 h handler。

通常我会把中间件列在 `routes.go` 文件里：


```
package app

func addRoutes(mux *http.ServeMux) {
    mux.HandleFunc("/api/", handleAPI())
    mux.HandleFunc("/about", handleAbout())
    mux.HandleFunc("/", handleIndex())
    mux.HandleFunc("/admin", adminOnly(handleAdminIndex()))
}
```

这样只要看一眼端点地图，就能非常清楚地知道哪个中间件作用于哪些路由。如果列表开始变长，试着把它拆成多行 —— 我知道，我知道，但你会习惯的。

## 有时我返回中间件

上述做法在简单场景下很好用，但如果中间件需要大量依赖（一个 logger、一个数据库、一些 API 客户端，以及一个存着「Never Gonna Give You Up」数据的 byte 数组以备将来恶作剧），那我会倾向于用一个返回中间件函数的函数。

问题在于，你最终会写出这样的代码：


```
mux.Handle("/route1", middleware(logger, db, slackClient, rroll []byte, handleSomething(handlerSpecificDeps))
mux.Handle("/route2", middleware(logger, db, slackClient, rroll []byte, handleSomething2(handlerSpecificDeps))
mux.Handle("/route3", middleware(logger, db, slackClient, rroll []byte, handleSomething3(handlerSpecificDeps))
mux.Handle("/route4", middleware(logger, db, slackClient, rroll []byte, handleSomething4(handlerSpecificDeps))
```

这把代码撑得臃肿，而且没什么实际好处。相反，我会让中间件函数接收依赖，但返回一个只接收下一个 handler 的函数。


```
func newMiddleware(
    logger Logger,
    db *DB,
    slackClient *slack.Client,
    rroll []byte,
) func(h http.Handler) http.Handler
```

返回类型 `func(h http.Handler) http.Handler` 就是我们在设置路由时会调用的函数。


```
middleware := newMiddleware(logger, db, slackClient, rroll)
mux.Handle("/route1", middleware(handleSomething(handlerSpecificDeps))
mux.Handle("/route2", middleware(handleSomething2(handlerSpecificDeps))
mux.Handle("/route3", middleware(handleSomething3(handlerSpecificDeps))
mux.Handle("/route4", middleware(handleSomething4(handlerSpecificDeps))
```

有些人（但不是我）喜欢把这个函数类型形式化：


```
// middleware is a function that wraps http.Handlers
// proving functionality before and after execution
// of the h handler.
type middleware func(h http.Handler) http.Handler
```

这没问题。你喜欢就做。我不会跑到你工位、在外面等你，然后搂着你肩膀一起走，用吓人的语气问你：「你对自己满意吗？」

我不这么做的原因是它多了一层间接。当你看到上面 `newMiddleware` 的签名时，一切都很清楚。如果返回类型是 middleware，你还得额外做点功课。本质上，我是为「读代码」而优化，不是为「写代码」。

### 一个把请求/响应类型藏起来的机会

如果某个端点有自己的请求与响应类型，通常它们只对那个特定 handler 有用。

既然如此，你可以在函数内部定义它们。


```
func handleSomething() http.HandlerFunc {
    type request struct {
        Name string
    }
    type response struct {
        Greeting string `json:"greeting"`
    }
    return func(w http.ResponseWriter, r *http.Request) {
        ...
    }
}
```

这样既保持了全局空间干净，也防止其他 handler 依赖你认为可能并不稳定的数据。

当你的测试代码需要使用同样的类型时，这种做法的确会有摩擦。说句公道话，如果你想这么做，这就是把它们提出来放在外部的一个好理由。

## 在测试中使用内联请求/响应类型来讲故事

如果你的请求/响应类型藏在 handler 内部，你完全可以在测试代码里声明新类型。

这是一个为后人讲故事的机会 —— 那些需要理解你代码的后来者。

例如，假设代码里有个 `Person` 类型，我们在很多端点上复用它。如果我们有个 `/greet` 端点，可能只关心他们的名字，于是可以在测试代码里表达这一点：


```
func TestGreet(t *testing.T) {
    is := is.New(t)
    person := struct {
        Name string `json:"name"`
    }{
        Name: "Mat Ryer",
    }
    var buf bytes.Buffer
    err := json.NewEncoder(&buf).Encode(person)
    is.NoErr(err) // json.NewEncoder
    req, err := http.NewRequest(http.MethodPost, "/greet", &buf)
    is.NoErr(err)
    //... more test code here
```

从这个测试可以清楚看出，我们唯一关心的字段是 `Name`。

## 用 `sync.Once` 推迟初始化

如果我必须为准备 handler 做一些昂贵的事，我会推迟到该 handler 第一次被调用时。

这会改善应用启动时间。


```
func handleTemplate(files string...) http.HandlerFunc {
    var (
        init    sync.Once
        tpl     *template.Template
        tplerr  error
    )
    return func(w http.ResponseWriter, r *http.Request) {
        init.Do(func(){
            tpl, tplerr = template.ParseFiles(files...)
        })
        if tplerr != nil {
            http.Error(w, tplerr.Error(), http.StatusInternalServerError)
            return
        }
        // use tpl
    }
}
```

`sync.Once` 确保代码只执行一次，其他调用（其他人发出的同样请求）会阻塞直到它完成。

- 错误检查在 `init` 函数之外，所以万一真的出错，我们仍然会把 error 暴露出来，不会把它丢在日志里
- 如果 handler 没被调用，那件昂贵的工作就永远不会做 —— 取决于你的代码如何部署，这可能有很大好处

记住，这么做你是把初始化时间从启动期移到了运行期（端点首次被访问时）。我经常用 Google App Engine，所以这对我有意义；你的情况可能不同，值得想想在这种方式下该在何处、何时使用 `sync.Once`。

## 为可测试性而设计

这些模式之所以演进成现在这样，部分原因在于它们让代码容易测试。`run` 函数让你可以直接从测试代码运行程序。

在 Go 里测试你有很多选择，而且这不太关乎对错，更关乎：

- 只看测试，理解程序在做什么有多容易？
- 修改代码时不必担心弄坏东西，有多容易？
- 如果所有测试都通过，你能上线吗？还是说测试覆盖面需要更广？

### 单元测试时「单元」是什么？

遵循这些模式，handler 本身也是可独立测试的，但我倾向于不这么做，原因下面解释。你必须考虑自己项目的最佳做法。

要只测试 handler，你可以：

1. 调用函数拿到 `http.Handler` —— 你必须传入所有必需的依赖（这是特性）。
2. 用真实的 `http.Request` 和 `httptest` 包中的 `ResponseRecorder` 调用拿到的 `http.Handler` 的 `ServeHTTP` 方法（见 <https://pkg.go.dev/net/http/httptest#ResponseRecorder>）
3. 对响应做断言（检查状态码、解码 body 确认正确、检查重要的 header 等）

这么做你就绕过了认证之类的中间件，直接打 handler 代码。如果存在某些特定的复杂点、你想围绕它建测试支撑，这很好。然而，当你的测试代码以用户使用 API 的方式调用 API 时，是有优势的。在这个层面我倾向于端到端测试，而不是把内部每个零件都单元测试一遍。

我宁愿调用 `run` 函数，尽可能接近生产运行方式地执行整个程序。它会解析所有参数、连接所有依赖、迁移数据库，以及在野外会做的一切，最终启动 server。然后当我的测试代码打到 API 时，我就穿过了所有层，甚至与真实数据库交互。同时我也在测试 `routes.go`。

我发现这种做法能更早抓到更多问题，也能避免专门去测样板代码。它还减少了测试里的重复。如果我勤勉地测了每一层，最后可能用略有不同的方式把同一件事说上好几遍。这些都要维护，所以如果你想改点什么，改一个函数加三个测试，感觉不太高效。用端到端测试，你只需要一套描述「用户与系统之间交互」的主测试。

在这个框架内，我依然会在合适的地方用单元测试。如果我用了 TDD（我经常用），那通常已经写了不少测试，我也乐意维护它们。但如果某个测试与端到端测试重复了同样的内容，我会回头删掉它。

这个决定取决于很多因素 —— 从周围人的看法到你项目的复杂度 —— 所以就像本文所有建议一样，如果它就是不适用于你，别硬扛。

### 用 run 函数做测试

我喜欢在每个测试里调用 `run` 函数。每个测试都得到一个自包含的程序实例。对每个测试，我可以传入不同的参数、flag 值、标准输入输出管道，甚至环境变量。

因为 `run` 函数接收 `context.Context`，也因为我们的代码都尊重 context（对吧，各位？它尊重 context，对吧？），我们可以通过调用 `context.WithCancel` 得到取消函数。通过 defer 这个 `cancel` 函数，当测试函数返回（即测试执行完毕）时 context 会被取消，程序优雅关闭。Go 1.14 加入了 `t.Cleanup` 方法，用来替代你自己写 `defer`；想进一步了解其中缘由，可以看这个 issue：<https://github.com/golang/go/issues/37333>。

所有这些只需少得惊人的代码。当然，你还得在各处不停检查 `ctx.Err` 或 `ctx.Done`：


```
func Test(t *testing.T) {
    ctx := context.Background()
    ctx, cancel := context.WithCancel(ctx)
    t.Cleanup(cancel)
    go run(ctx)
    // test code goes here
```

### 等待就绪

因为 `run` 函数是在 goroutine 中执行的，我们并不确切知道它什么时候启动完成。如果我们想像真实用户那样打 API，就需要知道它何时就绪。

我们可以搞个某种就绪信号机制，比如 channel 之类 —— 但我更倾向于让 server 上跑一个 `/healthz` 或 `/readyz` 端点。正如我奶奶常说的：布丁好不好，吃了才知道（她超前于她的时代）。

这是一个例子：我们为提升可测试性所做的努力，反过来让我们看清了用户会需要什么。他们大概也想知道服务是否就绪，那为什么不提供一个官方方式来查呢？

要等待服务就绪，你只需写个循环：


```
// waitForReady calls the specified endpoint until it gets a 200 
// response or until the context is cancelled or the timeout is 
// reached.
func waitForReady(
    ctx context.Context, 
    timeout time.Duration, 
    endpoint string,
) error {
    client := http.Client{}
    startTime := time.Now()
    for {
        req, err := http.NewRequestWithContext(
            ctx, 
            http.MethodGet, 
            endpoint, 
            nil,
        )
        if err != nil {
            return fmt.Errorf("failed to create request: %w", err)
        }

        resp, err := client.Do(req)
        if err != nil {
            fmt.Printf("Error making request: %s\n", err.Error())
            continue
        }
        if resp.StatusCode == http.StatusOK {
            fmt.Println("Endpoint is ready!")
            resp.Body.Close()
            return nil
        }
        resp.Body.Close()

        select {
        case <-ctx.Done():
            return ctx.Err()
        default:
            if time.Since(startTime) >= timeout {
                return fmt.Errorf("timeout reached while waiting for endpoint")
            }
            // wait a little while between checks
            time.Sleep(250 * time.Millisecond)
        }
    }
}
```

## 把它们投入实践

用这些技巧快速搭出简单 API，依然是我最喜欢的方式。它契合我的目标：以「可维护性卓越」为标准，代码易读、易通过复制模式来扩展、新人上手容易、改动时不必担惊受怕，并且明确地不用任何魔法。即使我用代码生成框架（比如我们自己的 [Oto 包](https://github.com/pacedotdev/oto)，基于我自定义的模板来生成样板代码），这一点依然成立。

在更大的项目或更大的组织里 —— 尤其是 Grafana Labs 这样的组织 —— 你经常会遇到影响这些决策的具体技术选型。gRPC 就是个好例子。当已经有既定模式和成熟经验，或者有其他被广泛使用的工具或抽象时，你往往会做出「随大流」的务实选择 —— 不过我猜（或者说希望？）本文对你仍有些许用处。

我的本职工作是和 Grafana Labs 内一支有才华的团队一起构建新的 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=how-i-write-http-services-in-go-after-13-years&plcmt=in-text) 套件。本文讨论的这些模式帮助我们交付人们可以信赖的工具。「再多讲讲这些好工具！」—— 我听见你对着显示器尖叫。

大多数人用 Grafana 可视化系统的运行状况，而通过 Grafana Alerting，当指标超出可接受边界时他们会收到通知。借助 Grafana OnCall，你的值班表与升级规则能自动化「在出问题时找到对的人」这一过程。

Grafana Incident 让你管理那些不可避免的「全员上阵」时刻 —— 我们大多数人都太熟悉了。它会为你创建讨论问题的 Zoom 房间、一个专用 Slack channel，并在你专注于灭火时记录事件时间线。在 Slack 里，只要你在该 channel 中用机器人表情 emoji 对任何消息做回应，它就会被加入时间线。这让事情发生时顺手收集关键事件变得非常容易，也让复盘或事后回顾讨论轻松得多。

下图把这些约定沿请求生命周期串成一条链路，可当作落地时的自查清单：

```
   启动期                          每次请求                    关闭期
   ──────                          ────────                    ──────
 ┌────────────┐
 │  main()    │  只做一件事：调用 run()
 └─────┬──────┘
       ▼
 ┌────────────┐    args / getenv / stdin / stdout / stderr 全部作为参数传入
 │  run()     │    → 便于测试时替换，且可 t.Parallel()
 │            │    内部 signal.NotifyContext → Ctrl+C 触发取消
 └─────┬──────┘
       ▼
 ┌────────────┐
 │ NewServer()│  大构造函数，依赖全走参数；返回 http.Handler
 └─────┬──────┘
       ▼
 ┌────────────┐
 │ routes.go  │  唯一集中列出全部端点的地方
 └─────┬──────┘
       │                                  ┌──────────────────────────┐
       └────────────── 请求 ─────────────▶│ 顶层中间件：CORS/认证/日志 │
                                          └────────────┬─────────────┘
                                                       ▼
                                          ┌──────────────────────────┐
                                          │ maker 函数返回的 handler  │
                                          │  decode ─▶ Valid 校验     │
                                          │      ─▶ 业务逻辑          │
                                          │      ─▶ encode 写响应     │
                                          └──────────────────────────┘
       ▲
       │  ctx.Done() → httpServer.Shutdown(shutdownCtx) → wg.Wait()
```

关键点是：**每一处「不可测」都被推到了最外层** —— 操作系统设施走参数、错误走返回值、context 贯穿全链路，于是中间那段纯逻辑就能被测试直接调用。

> 💡 **译注**：为什么把 `os.Getenv` 作为函数参数传进去，比在代码里直接调 `os.Getenv` 更好？因为前者能在测试里替换成一个「假的」函数，从而让测试并行跑（`t.Parallel()`）；而如果用 `t.Setenv` 改真实环境变量，Go 会禁止该测试并行执行，因为环境变量是进程级全局状态。同理，`time.Now`、`os.Exit` 这类东西只要作为依赖注入，就能摆脱全局副作用。这正是文中反复强调「远离全局作用域数据」的实际收益——可测试性不是额外的工作，而是这种结构自然带来的结果。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 1. 我的 handler 以前是挂在 server struct 上的方法，现在不再这样了
- 4. 我增加了更多小节，因此建议所有人都完整读一遍
- （另外，给那些发现 Go 其实还没到 13 岁的较真读者一个说明：我从 Go r59 版本就开始写 HTTP 服务了

**行文脉络**

- 这篇文章写给谁
- `NewServer` 构造函数
- 在 `routes.go` 中映射出完整 API 表面
- `func main()` 只调用 `run()`
- Maker 函数返回 handler
- 在一处处理解码与编码
- 校验数据
- 中间件的适配器模式

*（本段由正文结构与核心要点自动整理。）*
