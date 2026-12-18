# OpenTelemetry PHP 自动插桩

> 原文标题：OpenTelemetry PHP Auto-Instrumentation
> 原文链接：https://opentelemetry.io/blog/2023/php-auto-instrumentation/
> 发布日期：2023-02-23

---

## 核心要点

- 自动仪器化是一种无需修改源代码即可为应用添加追踪能力的技术
- PHP 的实现利用了 PHP 8.0 引入的 Observability API，该 API 允许在函数执行前后注册和执行额外代码，且不会引入性能损耗
- PHP 8.0 之前使用 zend_execute_ex 函数修改（monkey patching）
- 旧方法导致性能问题、运行时栈溢出、应用开销
- 提供创建 traces 和其他组件的能力
- 每个包使用 hook() 函数注册和提供追踪功能

## 导读

自动插桩（Automatic Instrumentation）是在不修改用户应用源代码的情况下，为其添加追踪能力的过程。实现自动插桩的技术有多种，但它们大体上都是通过在编译期、链接期、运行期注入额外代码，或通过扩展操作系统（如 [eBPF](https://ebpf.io/)）来实现的。本文介绍 OpenTelemetry PHP 自动插桩所采用的方法。（全文分 3 个小节展开。）

---

## 前置条件

要使用 [PHP 自动插桩](https://github.com/open-telemetry/opentelemetry-php-instrumentation)，你需要三样东西：

- PHP 8.0 或更高版本。PHP 自动插桩使用 PHP 8.0 引入的 Observability API。
- [Composer](https://getcomposer.org/download/)
- 机器上必须安装 C 编译器。

### PHP 8.0 Observability API 背景

[Observability API](https://www.datadoghq.com/blog/engineering/php-8-observability-baked-right-in/) 允许你注册并在原始函数前后执行额外代码（函数），且不会给其他方面带来额外性能开销。在 PHP 8.0 之前，添加追踪能力最常用的技术是修改 `zend_execute_ex` 函数（一种 monkey patching 式技术）。然而这可能导致性能问题、运行时栈溢出，以及并不理想的应用整体开销。过去曾考虑过的另一种方案是在编译期介入并修改 AST，但目前没有已知的、生产就绪的追踪实现采用这种技术。

> 💡 **译注**：eBPF（extended Berkeley Packet Filter）是 Linux 内核中的可编程虚拟机技术，允许在内核态安全地运行沙箱程序，被广泛用于网络、安全和可观测性领域，可在不修改应用代码的情况下捕获系统调用、网络事件等遥测数据。

### 从自动插桩视角看 Observability API

在撰写本文时，[observability API](https://github.com/php/php-src/blob/PHP-8.0/Zend/zend_observer.h) 由 [C 扩展](https://github.com/open-telemetry/opentelemetry-php-instrumentation)使用，并暴露一个具有如下接口的函数：

```php
function hook(
    ?string $class,
    string $function,
    ?\Closure $pre = null,
    ?\Closure $post = null,
): bool {}
```

该函数可从用户应用中调用，以便在被观察函数前后执行额外功能。下面的代码片段展示了如何对 `helloWorld` 函数做插桩：

```php
function helloWorld() {
  echo 'helloWorld';
}

\OpenTelemetry\Instrumentation\hook(null, 'helloWorld',
    static function (?string $class, array $params, ?string $classname, string $functionname, ?string $filename, ?int $lineno)
    {
      echo 'before';
    },
    static function (mixed $object, array $params, mixed $return, ?Throwable $exception)
    {
      echo 'after';
    }
);
```

同样地，我们为 [Contrib](https://github.com/open-telemetry/opentelemetry-php-contrib/tree/2b6a02f67d85f7f94ebc285d2c08c3523d26e093/src/Instrumentation?from_branch=main) 仓库中一些最重要的 `接口/库/框架` 实现了追踪支持。每个 `auto-instrumentation` 包都使用上面的 `hook` 函数来注册并提供追踪功能。一个尚未提及的关键部分是用于创建 traces 和其他必要组件的 `API` 和 `SDK`。这是 opentelemetry-php [主仓库](https://github.com/open-telemetry/opentelemetry-php)的职责，也是一切的基础。

![php-rel](https://opentelemetry.io/blog/2023/php-auto-instrumentation/php-rel.png)

## 如何使用

自动插桩所需的所有组件都可以手动安装，但我们也投入时间降低入门门槛，并提供了一个安装器帮你完成这些工作。本节将展示如何自动插桩一个从零创建的简单 PHP `laravel` 应用。

第一步是创建一个演示应用。这里我们使用流行的 [Laravel](https://laravel.com/docs/10.x/installation) 框架：

```sh
composer create-project laravel/laravel example-app
```

接下来，安装 [opentelemetry-instrumentation-installer](https://packagist.org/packages/open-telemetry/opentelemetry-instrumentation-installer)。

```sh
cd example-app
composer require open-telemetry/opentelemetry-instrumentation-installer
```

OpenTelemetry instrumentation installer 有两种工作模式：

- basic（以最新版本安装所有组件）
- advanced（把控制权交给用户）

安装完成后，使用 `basic` 或 `advanced` 参数运行 `install-otel-instrumentation`：

```sh
./vendor/bin/install-otel-instrumentation basic
```

最后一步是用 `run-with-otel-instrumentation` 运行你的应用：

```sh
./vendor/bin/run-with-otel-instrumentation php -S localhost:8080 -t public public/index.php
```

run-with-otel-instrumentation 并没有什么魔法：它所做的一切都可以通过手动设置环境变量并正常启动应用来完成。它只是一个便捷工具，帮助你用一份可用的默认配置快速针对应用测试 OpenTelemetry。

```sh
./vendor/bin/run-with-otel-instrumentation php -S localhost:8080 -t public public/index.php
```

现在，当你向 <http://localhost:8080> 发起请求时，你应该能在 [Jaeger](https://www.jaegertracing.io/docs/1.42/getting-started/) 中看到如下结果。

![laravel-auto](https://opentelemetry.io/blog/2023/php-auto-instrumentation/laravel-auto.png)

## 当前状态与后续步骤

我们已具备所有必要组件：

- API 和 SDK，作为 OpenTelemetry 规范的基础和实现。
- C 扩展，作为自动插桩的基础。
- 针对最重要和最流行的库与框架的自动插桩支持（进行中，WIP）。
- 帮助降低入门门槛的开发工具，面向希望对任意代码进行插桩的用户和开发者。
- [文档](https://opentelemetry.io/docs/zero-code/php/)

我们的目标之一是提升这项工作的知名度，吸引更多人来帮助改进、扩展覆盖范围和修复 bug。

请试用并给我们反馈。如果遇到任何问题，可以[提交 issue](https://github.com/open-telemetry/opentelemetry-php/issues/new/choose)。有疑问？欢迎在 CNCF Slack 的 [#otel-php](https://cloud-native.slack.com/archives/C01NFPCV44V) 频道联系我们，或来参加我们的 SIG 会议，会议信息见 [OTel 公共日历](https://calendar.google.com/calendar/embed?src=google.com_b79e3e90j7bbsa2n2p5an5lf60%40group.calendar.google.com)。

---

## 总结

**关键结论**

- 自动仪器化是一种无需修改源代码即可为应用添加追踪能力的技术
- PHP 的实现利用了 PHP 8.0 引入的 Observability API，该 API 允许在函数执行前后注册和执行额外代码，且不会引入性能损耗
- PHP 8.0 之前使用 zend_execute_ex 函数修改（monkey patching）

**行文脉络**

- 前置条件
- 如何使用
- 当前状态与后续步骤

*（本段由正文结构与核心要点自动整理。）*
