# 支持 Lambda 的函数进入 OTTL

> 原文标题：Lambda-powered functions land in OTTL
> 原文链接：<https://opentelemetry.io/blog/2026/lambda-powered-function-land-in-ottl/>
> 发布日期：文中未注明

---

## 核心要点

- 新增 8 个支持 Lambda 的函数：Filter、MapEach、MapKeys、Any、All、Find、Reduce、When，覆盖过滤、转换、聚合、条件查询等常见场景
- 在此之前，OTTL 对集合的操作依赖硬编码的专用函数，每增加一种用例就需要新增一个函数
- Lambda 表达式让用户可以用通用函数 + 内联逻辑的方式处理复杂转换，代码更简洁、可复用性更强

## 导读

随着遥测管道变得越来越复杂，它们需要执行的转换也越来越多样：脱敏敏感数据、规整不一致的 schema、强制约束属性契约。虽然 OTTL 提供了一组丰富的转换函数，但要表达对集合的操作，过去只能为每种新场景写一个专用函数、把行为硬编码进去。（全文分 7 个小节展开。）

---

OpenTelemetry Collector Contrib `v0.157.0` 改变了这一点：它为 OTTL 引入了 lambda 表达式。lambda 让用户把内联逻辑直接传给通用的高阶函数，使复杂的集合转换既能复用又能写得简洁。本次发布包含 8 个借助这一能力的新函数：`Filter`、`MapEach`、`MapKeys`、`Any`、`All`、`Find`、`Reduce` 和 `When`。

> 💡 **译注**：OTTL（OpenTelemetry Transformation Language）是 Collector 中用于对 traces/metrics/logs 等遥测信号做转换、过滤、加工的领域语言，常用于 Collector pipeline 中的 processor 组件。

lambda 表达式是一种就地定义的小型匿名函数，直接在使用它的位置书写。它接收一组参数和一个函数体，函数体可以是任意合法的 OTTL 表达式：

<!-- prettier-ignore-start -->
```yaml
(key, value) => HasPrefix(key, "http.")
(key, value) => value * 2
```
<!-- prettier-ignore-end -->

下面的例子展示了这些函数带来的能力。

## 过滤与转换集合

在这些函数出现之前，要遍历 slice 或 map 中的每个元素，只能依赖行为硬编码的专用函数。现在可以：

<!-- prettier-ignore-start -->
```yaml
# 只保留 key 以 "http." 开头的属性
set(span.attributes, Filter(span.attributes, (k, _) => HasPrefix(k, "http.")))

# 把所有属性值字符串化
set(span.attributes, MapEach(span.attributes, (_, v) => String(v)))

# 把所有属性 key 规整为 snake_case
set(span.attributes, MapKeys(span.attributes, (k, _) => ToSnakeCase(k)))

# 给所有 resource 属性 key 加前缀
set(resource.attributes, MapKeys(resource.attributes, (k, _) => Format("app.%s", [k])))
```
<!-- prettier-ignore-end -->

## 对集合提问

`Any` 和 `All` 让你把 slice 或 map 的内容作为条件使用，从而开启之前无法实现的过滤规则和 `where` 子句：

<!-- prettier-ignore-start -->
```yaml
# 丢弃来自内部网络的 span
filter:
  trace_conditions:
    - Any(span.attributes["http.request.header.x-forwarded-for"],
      (_, v) => IsInCIDR(v, ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]))

# 只处理所有 db.* 值都非空的 span
transform:
  trace_statements:
    - set(span.attributes["db.complete"], true)
      where All(span.attributes, (k, v) => not HasPrefix(k, "db.") or not IsEmpty(v))
```
<!-- prettier-ignore-end -->

## 提取单个值

`Find` 返回第一个匹配谓词的元素。可选的第二个 lambda 会在返回前对结果做一次转换：

<!-- prettier-ignore-start -->
```yaml
# 找出第一个 x- 头的值
set(span.attributes["custom_header"], Find(span.attributes, (k, _) => HasPrefix(k, "x-")))

# 找出第一个值为 "error" 的属性 key，忽略其值
set(log.attributes["error_key"], Find(log.attributes, (_, v) => v == "error", (k, _) => k))
```
<!-- prettier-ignore-end -->

## 聚合集合

`Reduce` 把一个 slice 或 map 折叠成单个值：

<!-- prettier-ignore-start -->
```yaml
# 对一组响应大小求和
- set(span.attributes["total_bytes"],
  Reduce(span.attributes["response.sizes"], 0, (acc, _,  v) => acc + v))

# 把所有错误信息拼接成一个字符串
- set(log.attributes["errors"],
  Reduce(log.attributes["error.messages"], "", (acc, _, v) => Format("%s; %s", acc, v)))
```
<!-- prettier-ignore-end -->

## 内联条件

`When` 不基于集合，但遵循同样的设计思路。

```yaml
# 用一条 set 替代两条
- set(span.attributes["speed_class"], When(() => (span.end_time_unix_nano -
  span.start_time_unix_nano) > 1000000000, "slow", "fast"))
```

## 组合使用

这些函数是可组合的，因此你可以把一个函数的输出直接作为另一个的输入。下面这条语句里，`Filter` 先把 map 缩小到看起来像 PII（个人身份信息）的属性，再由 `MapEach` 把它们的值哈希后合并回去：

<!-- prettier-ignore-start -->
```yaml
transform:
  trace_statements:
    - merge_maps(span.attributes,
      MapEach(
       Filter(span.attributes, (k, v) => IsMatch(k, "(?i)(email|phone|ssn|credit_card)")),
       (_, v) => Format("%s (redacted)", [SHA1(String(v))])
      ), "upsert")
```
<!-- prettier-ignore-end -->

组合起来，这些函数覆盖了广泛的转换场景。

## 试用

这 8 个函数都是**实验性**的，已在 OpenTelemetry Collector Contrib `v0.157.0` 中通过 feature gate 提供：

```yaml
--feature-gates=ottl.functions.enableLambda
```

最后，鼓励大家去探索这项新能力，并在自己的遥测管道中享受它带来的收益！

如果有任何问题或建议，欢迎告诉我们！请到 [CNCF Slack workspace](https://slack.cncf.io/) 的 `#otel-collector` channel 加入讨论。

---

## 总结

**关键结论**

- 新增 8 个支持 Lambda 的函数：Filter、MapEach、MapKeys、Any、All、Find、Reduce、When，覆盖过滤、转换、聚合、条件查询等常见场景
- 在此之前，OTTL 对集合的操作依赖硬编码的专用函数，每增加一种用例就需要新增一个函数
- Lambda 表达式让用户可以用通用函数 + 内联逻辑的方式处理复杂转换，代码更简洁、可复用性更强

**行文脉络**

- 过滤与转换集合
- 对集合提问
- 提取单个值
- 聚合集合
- 内联条件
- 组合使用
- 试用

*（本段由正文结构与核心要点自动整理。）*
