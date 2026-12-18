# 揭秘自动插桩：魔法实际上是如何工作的

> 原文标题：Demystifying Automatic Instrumentation: How the Magic Actually Works
> 原文链接：https://opentelemetry.io/blog/2025/demystifying-auto-instrumentation/
> 发布日期：2025

---

## 核心要点

- 自动插桩是指无需修改应用源代码即可收集遥测数据的技术，不同编程语言和运行时环境采用不同的实现方式
- 每种技术都有其适用场景和权衡
- 插桩库：使用这些技术针对特定框架（如 Spring、Express.js）的实现
- 与纯观察性技术不同，上下文传播会主动修改应用行为（改变传输的数据），引入额外复杂性
- 自动插桩技术（本文重点）：底层技术机制
- 完整零代码解决方案：捆绑多个插桩库并配置导出器、采样器等的产品（如 OpenTelemetry Java agent）

## 导读

尽管 OpenTelemetry 和 [eBPF](https://ebpf.io/) 兴起，大多数开发者并不了解自动插桩（automatic instrumentation）在底层实际做了什么。本文将逐一拆解——并非建议你自己构建，而是帮助你理解当工具神奇地“开箱即用”时到底发生了什么。（全文分 5 个小节展开。）

---

我们将探讨驱动自动插桩的五种关键技术：猴子补丁（monkey patching）、字节码插桩、编译时插桩、eBPF 和语言运行时 API。每种技术都利用不同编程语言和运行时环境的独特特性，无需修改代码即可添加可观测性。

## 什么是自动插桩？

根据[术语表](https://opentelemetry.io/docs/concepts/glossary)，自动插桩指“_不需要最终用户修改应用源代码的遥测采集方法。方法因编程语言而异，示例包括字节码注入或猴子补丁。_”

值得注意的是，“自动插桩”常被用于描述两个相关但不同的概念。在上述定义和本文中，它指可用于在无代码改动下实现可观测性的具体技术（如字节码注入或猴子补丁）。然而，在日常交流中，人们说“自动插桩”往往指的是完整的零代码解决方案，如 [OpenTelemetry Java agent](https://opentelemetry.io/docs/zero-code/java/agent/)。

这一区分很重要：这里实际存在三层层次结构。最底层是我们将在本文探讨的**自动插桩技术**（字节码注入、猴子补丁等）。这些技术被针对特定框架的[插桩库](https://opentelemetry.io/docs/concepts/glossary/#instrumentation-library)所使用，例如为 [Spring 和 Spring Boot](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/f7cba3b86167946b3783fb8e575f1c169aec6972/instrumentation/spring?from_branch=main)、[Express.js](https://www.npmjs.com/package/@opentelemetry/instrumentation-express)、[Laravel](https://packagist.org/packages/open-telemetry/opentelemetry-auto-laravel) 等流行框架提供插桩的库。最后，像 OpenTelemetry Java agent 这样的完整解决方案将这些插桩库打包在一起，并为 exporter、sampler 等构件添加所有样板配置。

可观测性社区对正确术语一直存在争论，本文不试图解决这些讨论。

还要注意，对某人看来是“自动”的，对另一个人可能是“手动”：如果库开发者将 OpenTelemetry API 集成到其代码中，那么当用户在其应用中添加 OpenTelemetry SDK 时，该库的用户将“自动”从该库获得 traces、日志和指标。

## 想自己尝试这些技术？

本文包含小段代码片段来阐释概念。你可以在[实验仓库](https://github.com/causely-oss/automatic-instrumentation-lab)中尝试完整可运行的示例。

在探索这些技术之前，需要注意你不应从零开始构建自己的自动插桩，尤其不应将本文作为蓝图。这里的示例为教育目的而简化，略去了真实实现中会遇到的许多复杂细节。已有成熟的工具和机制可以处理从零构建插桩时遇到的复杂性和边界情况。如果你有兴趣深入这一领域，最佳方式是[为 OpenTelemetry 等现有项目做贡献](https://opentelemetry.io/community/#develop-and-contribute)，在那里你可以向经验丰富的维护者学习，并与生产级代码一起工作。

## 自动插桩技术

现在让我们探索这些技术在底层如何工作。

### 猴子补丁：运行时函数替换

猴子补丁可能是最直接的自动插桩技术，常用于 JavaScript、Python 和 Ruby 等动态语言。概念很简单：在运行时，我们用插桩后的版本替换现有函数，在调用原函数前后注入遥测。

以下是在 Node.js 中的工作方式：

```javascript
const originalFunction = exports.functionName;

function instrumentedFunction(...args) {
  const startTime = process.hrtime.bigint();
  const result = originalFunction.apply(this, args);
  const duration = process.hrtime.bigint() - startTime;
  console.log(`functionName(${args[0]}) took ${duration} nanoseconds`);
  return result;
}

exports.functionName = instrumentedFunction;
```

require-in-the-middle 库允许我们在模块加载时执行此替换，拦截模块加载过程，在应用使用导出函数之前修改它们：

```javascript
const hook = require("require-in-the-middle");
hook(["moduleName"], (exports, name, basedir) => {
  const functionName = exports.fibonacci;
  ...
  exports.functionName = instrumentedFunction;
  return exports;
});
```

不过，猴子补丁有其局限性。它无法插桩已编译为机器码的代码，也可能无法处理在插桩加载之前被调用的函数。此外，对于性能敏感的应用，函数包装的开销可能显著。当被插桩代码的实现发生显著变化时，猴子补丁也很脆弱，因为插桩代码需要更新以匹配新接口。

要自己尝试，请查看实验中的 [Node.js 示例](https://github.com/causely-oss/automatic-instrumentation-lab#monkey-patching-nodejs)。

如果你想查看猴子补丁的活跃实现，可以看看 OpenTelemetry 为 [JavaScript](https://github.com/open-telemetry/opentelemetry-js-contrib/tree/87876b5451052f336bad2f5b9df65d77c75dbd76/packages?from_branch=main) 或 [Python](https://github.com/open-telemetry/opentelemetry-python-contrib/tree/413c98e542b747b14bc35d79c18c7d020662f745/instrumentation?from_branch=main) 提供的插桩库。

### 字节码插桩：修改虚拟机

对于运行在虚拟机上的语言，字节码插桩提供了一种强大的方法。该技术通过在虚拟机加载编译后的字节码时进行修改，允许我们在指令级别注入代码。

Java 的 Instrumentation API 为此方法提供了基础。当使用 `-javaagent` 标志指定 Java agent 时，JVM 会在主应用启动前调用 agent 的 `premain()` 方法。这让我们有机会注册一个类转换器，可在任何类被加载时进行修改。

```java
public static void premain(String args, Instrumentation inst) {
    new AgentBuilder.Default()
        .type(ElementMatchers.nameStartsWith("com.example.TargetApp"))
        .transform((builder, typeDescription, classLoader, module, protectionDomain) ->
            builder.method(ElementMatchers.named("targetMethod"))
                   .intercept(MethodDelegation.to(MethodInterceptor.class))
        ).installOn(inst);
}
```

拦截器随后用计时逻辑包装原方法调用：

```java
@RuntimeType
public static Object intercept(@Origin String methodName,
                            @AllArguments Object[] args,
                            @SuperCall Callable<?> callable) throws Exception {
    long startTime = System.nanoTime();
    Object result = callable.call();
    long duration = System.nanoTime() - startTime;

    System.out.printf("targetMethod(%s) took %d ns%n", args[0], duration);
    return result;
}
```

字节码插桩之所以特别强大，是因为它在 JVM 层面工作，因而在 JVM 生态内与语言无关。它无需修改即可插桩 Java、Kotlin、Scala 等 JVM 语言。

字节码插桩的主要优势在于其全面覆盖——它可以插桩任何运行在 JVM 上的代码，包括动态加载或来自外部源的代码。但由于字节码转换过程，它会带来一些开销。

在实际实现中，[ByteBuddy](https://bytebuddy.net/) 是 Java 字节码插桩的首选库，提供了强大而灵活的 API 用于创建 Java agent。它抽象了大量字节码操作的复杂性，提供了一种干净、类型安全的方式来定义插桩规则。

要自己尝试，请查看实验中的 [Java 示例](https://github.com/causely-oss/automatic-instrumentation-lab#byte-code-instrumentation-java)。

如果你想查看字节码插桩的活跃实现，可以看看 OpenTelemetry 为 [Java](https://github.com/open-telemetry/opentelemetry-java-instrumentation/tree/bc533f6df8545f79fcce2b138b14a6aca748e7fc/instrumentation?from_branch=main) 或 [.NET](https://github.com/open-telemetry/opentelemetry-dotnet-contrib/tree/4a4fab74f466cdbae23876e88e17b797b7674319/src?from_branch=main) 提供的插桩库。

### 编译时插桩：把可观测性烘焙进二进制

对于 Go 等静态编译语言，编译时插桩提供了另一种方法。我们不是在运行时修改代码，而是在构建过程中使用[抽象语法树](https://en.wikipedia.org/wiki/Abstract_syntax_tree)（AST）操作来转换源代码。

该过程包括将源代码解析为 AST、修改树以添加插桩代码，然后在编译前生成修改后的源代码。这种方式确保插桩被烘焙进最终二进制，插桩机制本身零运行时开销。

```go
func instrumentFunction() {
    fset := token.NewFileSet()
    file, err := parser.ParseFile(fset, "app/target.go", nil, parser.ParseComments)

    // 查找目标函数并添加计时逻辑
    ast.Inspect(file, func(n ast.Node) bool {
        if fn, ok := n.(*ast.FuncDecl); ok && fn.Name.Name == "targetFunction" {
            // 添加用于计时的 defer 语句
            deferStmt := &ast.DeferStmt{
                Call: &ast.CallExpr{
                    Fun: &ast.CallExpr{
                        Fun: &ast.Ident{Name: "trace_targetFunction"},
                    },
                },
            }
            fn.Body.List = append([]ast.Stmt{deferStmt}, fn.Body.List...)
        }
        return true
    })

    // 将修改后的文件写回
    printer.Fprint(f, fset, file)
}
```

编译时插桩有几个优点。它为插桩机制本身提供零运行时开销，且生成的二进制包含其所需的所有代码。这种方式适用于编译型语言，并可集成到现有构建流程中。

不过，它也有权衡。它需要访问源代码和构建系统，这使得为第三方应用或库做插桩不切实际。它还需要更复杂的工具来正确、一致地操作抽象语法树（AST），增加了构建管道的复杂性，并可能需要更改你的 CI/CD 工作流。

要自己尝试，请查看实验中的 [Go 编译时示例](https://github.com/causely-oss/automatic-instrumentation-lab#compile-time-instrumentation-go)。

如果你想查看编译时插桩的活跃实现，可以看看 [OpenTelemetry Go Compile Instrumentation](https://github.com/open-telemetry/opentelemetry-go-compile-instrumentation) 项目。

### eBPF 插桩：内核级可观测性

[eBPF](https://ebpf.io/)（Extended Berkeley Packet Filter）代表了一种根本不同的自动插桩方法。eBPF 不是修改应用代码或字节码，而是在内核层面工作，将探针附加到运行应用中函数的入口和出口点。

eBPF 程序是运行在内核中的小型、安全程序，可以观测系统调用、函数调用和其他事件。对于自动插桩，我们使用 uprobes（用户空间探针）来附加到应用中的特定函数。

```bash
#!/usr/bin/env bpftrace

uprobe:/app/fibonacci:main.fibonacci
{
    @start[tid] = nsecs;
}

uretprobe:/app/fibonacci:main.fibonacci /@start[tid]/
{
    $delta = nsecs - @start[tid];
    printf("fibonacci() duration: %d ns\n", $delta);
    delete(@start[tid]);
}
```

这个 [bpftrace](https://github.com/bpftrace/bpftrace) 脚本将探针附加到我们应用中的函数。当函数被调用时，它记录开始时间。当函数返回时，它计算持续时间并打印结果。

eBPF 插桩与语言无关，适用于在 Linux 上运行的任何语言。它提供深入的系统级可观测性，无需对应用代码或构建过程做任何修改。由于插桩运行在内核中，开销极低。

不过，eBPF 插桩也有一些局限。它需要 Linux 和 root 权限运行，因此不太适合容器化环境或无法以提升权限运行的应用。

对于真实用例，bpftrace 只是众多 eBPF 工具之一。虽然它非常适合学习和原型设计，但生产环境通常使用更复杂的框架，如 [BCC](https://github.com/iovisor/bcc)（BPF Compiler Collection）或 [libbpf](https://github.com/libbpf/libbpf)，它们提供更好的性能、更多功能和更强的安全保证。

要自己尝试，请查看实验中的 [Go eBPF 示例](https://github.com/causely-oss/automatic-instrumentation-lab#ebpf-based-instrumentation-go)。

如果你想查看 eBPF 插桩的活跃实现，可以看看 [OpenTelemetry eBPF Instrumentation](https://github.com/open-telemetry/opentelemetry-ebpf-instrumentation) 项目（“OBI”），它是 [Grafana Labs 将 Beyla 捐赠](https://github.com/open-telemetry/community/issues/2406)后的成果。

### 语言运行时 API：原生插桩支持

某些语言提供内置的插桩 API，提供更集成的方式。在 PHP 8.0 中引入的 [PHP Observer API](https://github.com/php/php-src/blob/PHP-8.0/Zend/zend_observer.h) 是这种方法的典型示例。

Observer API 允许 C 扩展在 Zend 引擎层面挂钩到 PHP 引擎的执行流。这提供了对 PHP 应用行为的深度可见性，无需修改代码。

```cpp
static void observer_begin(zend_execute_data *execute_data) {
    if (execute_data->func && execute_data->func->common.function_name) {
        const char *function_name = ZSTR_VAL(execute_data->func->common.function_name);
        if (strcmp(function_name, "fib") == 0) {
            start_time = clock();
        }
    }
}

static void observer_end(zend_execute_data *execute_data, zval *retval) {
    if (execute_data->func && execute_data->func->common.function_name) {
        const char *function_name = ZSTR_VAL(execute_data->func->common.function_name);
        if (strcmp(function_name, "fib") == 0) {
            clock_t end_time = clock();
            double duration = (double)(end_time - start_time) / CLOCKS_PER_SEC * 1000;
            php_printf("Function %s() took %.2f ms\n", function_name, duration);
        }
    }
}
```

Observer API 提供了一种干净、受支持的方式来为 PHP 应用添加插桩。它在语言运行时层面工作，类似于其他语言实现其插桩 API 的方式。这种方式高效且与语言生态良好集成。

不过，它需要编写 C 扩展，这增加了复杂性，对不熟悉 C 或 PHP 内部 API 的开发者不太友好。它还特定于 PHP，因此知识无法迁移到其他语言。

要自己尝试，请查看实验中的 [PHP Observer API 示例](https://github.com/causely-oss/automatic-instrumentation-lab#php-observer-api-php)。

如果你想查看 API 插桩的活跃实现，可以看看 OpenTelemetry 为 [PHP](https://github.com/open-telemetry/opentelemetry-php-contrib/tree/2b6a02f67d85f7f94ebc285d2c08c3523d26e093/src/Instrumentation?from_branch=main) 提供的插桩库。

## 关于上下文传播的说明

我们已经介绍了自动插桩的核心技术，但还有一个重要方面尚未讨论：[上下文传播](https://opentelemetry.io/docs/concepts/context-propagation/)。这涉及将追踪上下文信息（trace ID、span ID）注入 HTTP 头、消息元数据和其他通信通道，以实现跨服务边界的分布式追踪。

与我们探讨的纯粹观测技术不同，上下文传播会主动修改应用行为，改变跨服务边界传输的数据。这引入了额外的复杂性，值得单独一篇博文来讨论。

> 💡 **译注**：Context Propagation（上下文传播）是分布式追踪的关键机制，通过在 HTTP 头等载体中传递 trace ID 和 span ID，让跨服务的请求能被关联到同一条 trace。与上述被动观测不同，它需要主动注入数据。

## 结论

我们探索了自动插桩背后的核心技术，从猴子补丁到字节码插桩再到 eBPF 探针。每种方法都利用不同编程语言和运行时环境的独特特性。

这些技术驱动着 OpenTelemetry 等生产级可观测性工具，使开发者能快速添加遥测而无需修改源代码。最成功的可观测性策略结合自动和手动插桩：自动插桩为常见模式提供广泛覆盖，而手动插桩捕获业务特定的指标。

如果你想自己尝试这些技术，可以使用 [Automatic Instrumentation Lab](https://github.com/causely-oss/automatic-instrumentation-lab)。

如果你有兴趣为这些技术做贡献，可以考虑参与 [OpenTelemetry 的各特别兴趣小组](https://github.com/open-telemetry/community/#special-interest-groups)（SIG）。

下图示意五种自动插桩技术在不同层级工作的关系：

```
   应用代码层           运行时/VM 层          操作系统内核层        构建阶段
   ┌────────────┐       ┌──────────────┐     ┌──────────────┐    ┌──────────────┐
   │ 猴子补丁   │       │ 字节码插桩    │     │ eBPF 插桩    │    │ 编译时插桩   │
   │ (JS/Py/Rb)│       │ (Java agent) │     │ (uprobes)    │    │ (Go AST)     │
   └─────┬──────┘       └──────┬───────┘     └──────┬───────┘    └──────┬───────┘
         │ 运行时替换函数        │ 加载时改字节码       │ 内核探针             │ 构建时改源码
         ▼                       ▼                       ▼                       ▼
   ┌──────────────────────────────────────────────────────────────────────────────┐
   │              语言运行时 API（如 PHP Observer API）——运行时原生钩子            │
   └──────────────────────────────────────────────────────────────────────────────┘
```

---

## 总结

**关键结论**

- 自动插桩是指无需修改应用源代码即可收集遥测数据的技术，不同编程语言和运行时环境采用不同的实现方式
- 每种技术都有其适用场景和权衡
- 插桩库：使用这些技术针对特定框架（如 Spring、Express.js）的实现

**行文脉络**

- 什么是自动插桩？
- 想自己尝试这些技术？
- 自动插桩技术
- 关于上下文传播的说明
- 结论

*（本段由正文结构与核心要点自动整理。）*
