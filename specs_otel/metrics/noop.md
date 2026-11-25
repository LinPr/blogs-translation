# Metrics No-Op 实现规范

> 原文: https://opentelemetry.io/docs/specs/otel/metrics/noop/

**状态**: [稳定](../document-status.md)

<details>
<summary> 目录 </summary>

- [MeterProvider](#meterprovider)
  * [Meter 创建](#meter-创建)
- [Meter](#meter)
  * [Counter 创建](#counter-创建)
  * [UpDownCounter 创建](#updowncounter-创建)
  * [Histogram 创建](#histogram-创建)
  * [Asynchronous Counter 创建](#asynchronous-counter-创建)
  * [Asynchronous UpDownCounter 创建](#asynchronous-updowncounter-创建)
  * [Asynchronous Gauge 创建](#asynchronous-gauge-创建)
- [Instruments](#instruments)
  * [Counter](#counter)
    + [Counter Add](#counter-add)
  * [UpDownCounter](#updowncounter)
    + [UpDownCounter Add](#updowncounter-add)
  * [Histogram](#histogram)
    + [Histogram Record](#histogram-record)
  * [Asynchronous Counter](#asynchronous-counter)
  * [Asynchronous Counter Observations](#asynchronous-counter-observations)
  * [Asynchronous UpDownCounter](#asynchronous-updowncounter)
  * [Asynchronous UpDownCounter Observations](#asynchronous-updowncounter-observations)
  * [Asynchronous Gauge](#asynchronous-gauge)
  * [Asynchronous Gauge Observations](#asynchronous-gauge-observations)
- [参考资料](#参考资料)

</details>

## 概述

OpenTelemetry 的用户需要一种方法来禁用 API 实际执行任何操作。No-Op OpenTelemetry API 实现(以下简称为 No-Op)为用户提供了这一功能。它实现了 OpenTelemetry API,从而不会生成任何遥测数据,并且将计算资源消耗降到最低。

所有语言的 OpenTelemetry 实现都 **MUST** 提供 No-Op 实现。

## MeterProvider

No-Op **MUST** 允许创建多个 MeterProvider。

No-Op 创建的 MeterProvider 需要尽可能保持最小的内存占用。因此,所有创建的 MeterProvider **MUST NOT** 持有配置或操作状态。

由于所有 MeterProvider 都持有相同的空状态,No-Op **MAY** 对所有创建请求提供相同的 MeterProvider 实例。

OpenTelemetry 用户使用 No-Op 来禁用 OpenTelemetry 的计算开销并消除 OpenTelemetry 相关的输出。因此,MeterProvider 对于其执行的任何操作 **MUST NOT** 返回非空错误或记录任何消息。

MeterProvider 提供的所有操作 **MUST** 是并发安全的。

### Meter 创建

[新的 Meter 实例总是通过 MeterProvider 创建](./api.md#meterprovider)。因此,MeterProvider **MUST** 允许创建 Meter。所有创建的 Meter **MUST** 是 [No-Op Meter](#meter) 的实例。

由于所有 Meter 将持有相同的空状态,MeterProvider **MAY** 对所有创建请求返回相同的 Meter 实例。

[API 规范指定了多个参数](./api.md#meterprovider),创建操作需要接受这些参数。MeterProvider **MUST** 接受这些参数。但是,MeterProvider **MUST NOT** 验证它接收到的任何参数。

## Meter

No-Op 创建的 Meter 需要尽可能保持最小的内存占用。因此,所有创建的 Meter **MUST NOT** 持有配置或操作状态。

Meter 对于其执行的任何操作 **MUST NOT** 返回非空错误或记录任何消息。

Meter 提供的所有操作 **MUST** 是并发安全的。

### Counter 创建

No-Op Meter **MUST** 允许创建 [Counter instrument](#counter)。

由于所有 Counter 持有相同的空状态,Meter **MAY** 对所有创建请求返回相同的 Counter 实例。

[API 规范指定了多个参数](./api.md#synchronous-instrument-api),创建操作需要接受这些参数。Meter **MUST** 接受这些参数。但是,Meter **MUST NOT** 验证它接收到的任何参数。

### UpDownCounter 创建

No-Op Meter **MUST** 允许创建 [UpDownCounter instrument](#updowncounter)。

由于所有 UpDownCounter 持有相同的空状态,Meter **MAY** 对所有创建请求返回相同的 UpDownCounter 实例。

[API 规范指定了多个参数](./api.md#synchronous-instrument-api),创建操作需要接受这些参数。Meter **MUST** 接受这些参数。但是,Meter **MUST NOT** 验证它接收到的任何参数。

### Histogram 创建

No-Op Meter **MUST** 允许创建 [Histogram instrument](#histogram)。

由于所有 Histogram 持有相同的空状态,Meter **MAY** 对所有创建请求返回相同的 Histogram 实例。

[API 规范指定了多个参数](./api.md#synchronous-instrument-api),创建操作需要接受这些参数。Meter **MUST** 接受这些参数。但是,Meter **MUST NOT** 验证它接收到的任何参数。

### Asynchronous Counter 创建

No-Op Meter **MUST** 允许创建 [Asynchronous Counter instrument](#asynchronous-counter)。

由于所有 Asynchronous Counter 持有相同的空状态,Meter **MAY** 对所有创建请求返回相同的 Asynchronous Counter 实例。

[API 规范指定了多个参数](./api.md#asynchronous-instrument-api),创建操作需要接受这些参数。Meter **MUST** 接受这些参数。但是,Meter **MUST NOT** 验证它接收到的任何参数,并且 **MUST NOT** 持有对传入回调的任何引用。

### Asynchronous UpDownCounter 创建

No-Op Meter **MUST** 允许创建 [Asynchronous UpDownCounter instrument](#asynchronous-updowncounter)。

由于所有 Asynchronous UpDownCounter 持有相同的空状态,Meter **MAY** 对所有创建请求返回相同的 Asynchronous UpDownCounter 实例。

[API 规范指定了多个参数](./api.md#asynchronous-instrument-api),创建操作需要接受这些参数。Meter **MUST** 接受这些参数。但是,Meter **MUST NOT** 验证它接收到的任何参数,并且 **MUST NOT** 持有对传入回调的任何引用。

### Asynchronous Gauge 创建

No-Op Meter **MUST** 允许创建 [Asynchronous Gauge instrument](#asynchronous-gauge)。

由于所有 Asynchronous Gauge 持有相同的空状态,Meter **MAY** 对所有创建请求返回相同的 Asynchronous UpDownCounter 实例。

[API 规范指定了多个参数](./api.md#asynchronous-instrument-api),创建操作需要接受这些参数。Meter **MUST** 接受这些参数。但是,Meter **MUST NOT** 验证它接收到的任何参数,并且 **MUST NOT** 持有对传入回调的任何引用。

## Instruments

Instrument 用于进行测量并报告系统的遥测数据。然而,No-Op 用于禁用遥测数据的生成。因此,No-Op 提供的所有 instrument **MUST NOT** 持有任何配置或操作状态,包括遥测数据的聚合。

### Counter

Counter 对于其执行的任何操作 **MUST NOT** 返回非空错误或记录任何消息。

Counter 提供的所有操作 **MUST** 是并发安全的。

#### Counter Add

No-Op Counter **MUST** 为用户提供 Add 接口,该接口实现了 [API](./api.md#add)。它 **MUST NOT** 验证或保留关于其接收到的参数的任何状态。

### UpDownCounter

UpDownCounter 对于其执行的任何操作 **MUST NOT** 返回非空错误或记录任何消息。

UpDownCounter 提供的所有操作 **MUST** 是并发安全的。

#### UpDownCounter Add

No-Op UpDownCounter **MUST** 为用户提供 Add 接口,该接口实现了 [API](./api.md#add-1)。它 **MUST NOT** 验证或保留关于其接收到的参数的任何状态。

### Histogram

Histogram 对于其执行的任何操作 **MUST NOT** 返回非空错误或记录任何消息。

Histogram 提供的所有操作 **MUST** 是并发安全的。

#### Histogram Record

No-Op Histogram **MUST** 为用户提供 Record 接口,该接口实现了 [API](./api.md#record)。它 **MUST NOT** 验证或保留关于其接收到的参数的任何状态。

### Asynchronous Counter

Asynchronous Counter 对于其执行的任何操作 **MUST NOT** 返回非空错误或记录任何消息。

Asynchronous Counter 提供的所有操作 **MUST** 是并发安全的。

### Asynchronous Counter Observations

No-Op Asynchronous Counter **MUST NOT** 验证或保留关于为该 instrument 进行的观测的任何状态。

### Asynchronous UpDownCounter

Asynchronous UpDownCounter 对于其执行的任何操作 **MUST NOT** 返回非空错误或记录任何消息。

Asynchronous UpDownCounter 提供的所有操作 **MUST** 是并发安全的。

### Asynchronous UpDownCounter Observations

No-Op Asynchronous UpDownCounter **MUST NOT** 验证或保留关于为该 instrument 进行的观测的任何状态。

### Asynchronous Gauge

Asynchronous Gauge 对于其执行的任何操作 **MUST NOT** 返回非空错误或记录任何消息。

Asynchronous Gauge 提供的所有操作 **MUST** 是并发安全的。

### Asynchronous Gauge Observations

No-Op Asynchronous Gauge **MUST NOT** 验证或保留关于为该 instrument 进行的观测的任何状态。

## 参考资料

- [OTEP0146 Scenarios for Metrics API/SDK Prototyping](../../oteps/metrics/0146-metrics-prototype-scenarios.md)