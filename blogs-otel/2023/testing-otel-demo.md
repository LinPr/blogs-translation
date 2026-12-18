# 对 OpenTelemetry Demo 进行基于 Trace 的测试

> 原文标题：Trace-based Testing the OpenTelemetry Demo
> 原文链接：https://opentelemetry.io/blog/2023/testing-otel-demo/
> 发布日期：2023-08

---

## 核心要点

- Demo 中实现了 26 个基于 trace 的测试，覆盖 10 个服务，包括集成测试和端到端测试
- 这种测试方法通过触发操作并验证生成的 traces 来确保系统行为符合预期
- 在真实条件下测试系统行为（如外部服务故障、慢响应）
- 聚焦主要工作流：浏览商店 → 选择产品 → 购买 → 完成结账
- 通过触发系统操作并验证生成的 traces 来验证系统行为的测试方法

## 导读

感谢 [Adnan Rahić](https://github.com/adnanrahic) 和 [Ken Hamric](https://github.com/kdhamric) 的贡献。（全文分 4 个小节展开。）

---

[OpenTelemetry Demo](https://opentelemetry.io/ecosystem/demo/) 是一个模拟望远镜商店的系统，由多种语言编写的微服务组成，每个服务处理该分布式系统的一项特定功能。其目的是展示如何在一个应用中使用 [OpenTelemetry](/) 工具和 SDK 来获取遥测数据以监控结果，甚至[跨多个服务追踪问题](https://opentelemetry.io/docs/demo/#scenarios)。

维护 demo 的一个挑战是，在向生态系统添加新功能的同时，确保现有功能和遥测按预期工作。几个月前，OpenTelemetry Demo 团队围绕这个问题[发起了一场讨论](https://github.com/open-telemetry/opentelemetry-demo/issues/873)，以防止未来的系统变更对微服务结果及其遥测产生不良影响。这最终促成了[向 demo 添加基于 trace 的测试](https://github.com/open-telemetry/opentelemetry-demo/pull/877)。

本文描述了如何将基于 trace 的测试添加到 OpenTelemetry Demo 中。讨论了我们在构建过程中面临的挑战、取得的成果，以及它如何帮助 OpenTelemetry 社区测试 demo 并更有信心地添加功能。

## 什么是基于 trace 的测试？

> 💡 **译注**：基于 trace 的测试与传统断言的区别在于「观察点」的位置：传统集成测试断言 HTTP 响应码和响应体，而这里断言的是应用内部发出的 span——同样的外部行为，内部可能走了完全不同（甚至错误）的依赖路径。之所以能这么做，前提是 OTel Demo 里每个下游调用都被自动或手动插桩，否则测试脚本看不到那些内部节点。


基于 trace 的测试（trace-based testing）是一种通过触发对系统的操作、然后通过检查系统在调用过程中产生的 [traces](https://opentelemetry.io/docs/concepts/signals/traces/) 来验证结果、从而验证系统行为的测试方式。

这个术语由 Ted Young 在 2018 年 KubeCon North America 的演讲 [Trace Driven Development: Unifying Testing and Observability](https://www.youtube.com/watch?v=NU-fTr-udZg) 中推广。

执行基于 trace 的测试时，我们执行一个对系统的操作，该操作会生成一个 trace，步骤如下：

1. 触发对系统的操作，并收集其输出和操作生成的 trace ID。
2. 等待系统将整个 trace 报告到遥测数据存储。
3. 收集系统在操作期间生成的 trace 数据。该数据应包括时序信息以及遇到的任何错误或异常。
4. 通过与预期结果对比来验证操作输出和 trace 数据。这涉及分析 trace 数据以确保系统按预期运行且输出正确。
5. 如果 trace 数据与预期结果不匹配，测试应失败。有了 trace 数据，开发者可以调查问题并对系统或测试做出必要的修改。

![基于 trace 的测试在分布式系统上运行的示例](https://opentelemetry.io/blog/2023/testing-otel-demo/trace-based-testing-diagram.png)

这类测试允许同时测试分布式系统中多个组件，确保它们正确地协同工作。它还提供了一种测试系统在真实条件下行为的方式，例如外部服务的故障或慢响应。

## 为 OpenTelemetry Demo 创建基于 trace 的测试

在 OpenTelemetry Demo 中，我们加入基于 trace 的测试来验证系统变更不会对结果和遥测产生不良影响。我们的测试主要关注系统主流程涉及的服务，包括：

1. 用户进入商店
2. 选择产品
3. 决定购买
4. 完成结账流程

我们基于[demo 中已有的测试](https://opentelemetry.io/docs/demo/tests/)构建了两类测试：

- 集成测试
- 端到端测试

这些测试组织为[针对 10 个服务的 26 个基于 trace 的测试](https://github.com/open-telemetry/opentelemetry-demo/tree/5f83ad187000e861c6bfd6ee392d2de6be7c8702/test/tracetesting?from_branch=main)。`tracetesting` 目录中的这些基于 trace 的测试从 AVA 和 Cypress 移植而来，同时测试操作结果和 traces。

### 集成测试

集成测试基于 [AVA](https://avajs.dev/) 测试。在这些测试中，我们触发系统中每个微服务的端点，验证其响应，并确保生成的可观测性 trace 符合预期行为。

一个例子是对 [currency service](https://github.com/open-telemetry/opentelemetry-demo/tree/e3548c621744514f48e71d7ada96632edd345545/src/currencyservice?from_branch=main) 进行的[集成测试](https://github.com/open-telemetry/opentelemetry-demo/blob/62d1d9be11e63e824605d349cfeda37f0a0479b7/test/tracetesting/currency-service/convert.yaml?from_branch=main)，检查货币转换操作是否正确返回。以下是该基于 trace 的测试的简化 YAML 定义：

```yaml
type: Test
spec:
  name: 'Currency: Convert'
  description: Convert a currency
  trigger:
    type: grpc
    grpc:
      protobufFile: { { protobuf file with CurrencyService definition } }
      address: { { currency service address } }
      method: oteldemo.CurrencyService.Convert
      request: |-
        {
          "from": {
            "currencyCode": "USD",
            "units": 330,
            "nanos": 750000000
          },
          "toCode": "CAD"
        }
  specs:
    - name: It converts from USD to CAD
      selector:
        span[name="CurrencyService/Convert" rpc.system="grpc"
        rpc.method="Convert" rpc.service="CurrencyService"]
      assertions:
        - attr:app.currency.conversion.from = "USD"
        - attr:app.currency.conversion.to = "CAD"
    - name: It has more nanos than expected
      selector: span[name="Test trigger"]
      assertions:
        - attr:response.body | json_path '$.nanos' >= 599380800
```

在 `trigger` 部分，我们定义要触发哪个操作。本例中是调用 gRPC 服务的 `oteldemo.CurrencyService.Convert` 方法并附带给定 payload。

之后，在 `specs` 部分，我们定义对 trace 和操作结果的断言。

我们可以看到两种类型的断言：

- 第一个断言针对 `CurrencyService` 发出的 trace [span](https://opentelemetry.io/docs/concepts/signals/traces/#spans)。它通过检查 [span 属性](https://opentelemetry.io/docs/concepts/signals/traces/#attributes) `app.currency.conversion.from` 和 `app.currency.conversion.to` 是否有正确值，来验证服务收到了一次从 USD 到 CAD 的转换操作。
- 第二个断言针对代表操作输出的 trace span，检查响应体是否具有 `nanos` 属性且值小于等于 `599380800`。

### 端到端测试

端到端测试基于使用 [Cypress](https://www.cypress.io/) 的前端测试。我们通过前端使用的 API 调用服务，检查服务间的交互是否正确。我们还验证 trace 是否在服务间正确[传播](https://opentelemetry.io/docs/concepts/signals/traces/#context-propagation)。

对于这些测试，我们考虑了一个基于 demo 主要用例的场景："_用户购买产品_"，对 [Front-end service](https://github.com/open-telemetry/opentelemetry-demo/tree/79227c47898b0d4e1b96d0fff205d48faba11551/src/frontend?from_branch=main) API 执行以下操作：

- 进入商店时，用户看到：
  - 商店产品的广告。
  - 适合他们的产品推荐。
- 用户选择浏览某个产品。
- 将其加入购物车。
- 查看购物车确认一切正确。
- 最后通过购物车的结账功能完成订单，这将下单、扣费、发货并清空购物车。

由于此测试是一系列更小测试的序列，我们创建了一个[transaction](https://github.com/open-telemetry/opentelemetry-demo/blob/62d1d9be11e63e824605d349cfeda37f0a0479b7/test/tracetesting/frontend-service/all.yaml?from_branch=main)，定义了将要运行的测试：

```yaml
type: Transaction
spec:
  name: 'Frontend Service'
  description:
    Run all Frontend tests enabled in sequence, simulating a process of a user
    purchasing products on the Astronomy store
  steps:
    - ./01-see-ads.yaml
    - ./02-get-product-recommendation.yaml
    - ./03-browse-product.yaml
    - ./04-add-product-to-cart.yaml
    - ./05-view-cart.yaml
    - ./06-checking-out-cart.yaml
```

在这组测试序列中，最后一步——用户结账——由于操作复杂性而最为有趣。它协调并触发了几乎所有系统服务的调用，我们可以从该操作的 Jaeger trace 截图中看到：

![checkout service formatted](https://opentelemetry.io/blog/2023/testing-otel-demo/checkout-formatted.png)

在此操作中，我们可以看到对多个服务的内部调用，如 [Frontend](https://github.com/open-telemetry/opentelemetry-demo/tree/79227c47898b0d4e1b96d0fff205d48faba11551/src/frontend?from_branch=main)、[CheckoutService](https://github.com/open-telemetry/opentelemetry-demo/tree/0a39d4446596318ede4248c9442c690244e6501c/src/checkoutservice?from_branch=main)、[CartService](https://github.com/open-telemetry/opentelemetry-demo/tree/193eaa36824403f24e3fdb744a9a746e17a0b3c2/src/cart?from_branch=main)、[ProductCatalogService](https://github.com/open-telemetry/opentelemetry-demo/tree/8cb101d461f737beff7d3b804e97c78a7f47f6fa/src/productcatalogservice?from_branch=main)、[CurrencyService](https://github.com/open-telemetry/opentelemetry-demo/tree/e3548c621744514f48e71d7ada96632edd345545/src/currencyservice?from_branch=main) 等。

这是一个很好的基于 trace 的测试场景，我们可以检查输出是否正确以及此过程中调用的服务是否正确协同工作。我们开发了五组断言，检查结账过程中触发的主要功能：

- _"前端被成功调用"_，检查测试触发器的输出；
- _"订单已下单"_，检查 [CheckoutService](https://github.com/open-telemetry/opentelemetry-demo/tree/0a39d4446596318ede4248c9442c690244e6501c/src/checkoutservice?from_branch=main) 是否被调用并正确发出 spans；
- _"用户被扣费"_，检查 [PaymentService](https://github.com/open-telemetry/opentelemetry-demo/tree/4c8e43f219ae8d2c302fb9d6c78164017c3314bc/src/paymentservice?from_branch=main) 是否被调用并正确发出 spans；
- _"产品已发货"_，检查 [ShippingService](https://github.com/open-telemetry/opentelemetry-demo/tree/fca8fd1374081a3df2699f08cf5784dab16919a3/src/shippingservice?from_branch=main) 是否被调用并正确发出 spans；
- _"购物车已清空"_，检查 [CartService](https://github.com/open-telemetry/opentelemetry-demo/tree/193eaa36824403f24e3fdb744a9a746e17a0b3c2/src/cart?from_branch=main) 是否被调用并正确发出 spans。

最终结果是以下测试 YAML，它触发 Checkout 操作并验证这五组断言：

```yaml
type: Test
spec:
  name: 'Frontend: Checking out shopping cart'
  description: Simulate user checking out shopping cart
  trigger:
    type: http
    httpRequest:
      url: http://{{frontend address}}/api/checkout
      method: POST
      headers:
        - key: Content-Type
          value: application/json
      body: |
        {
          "userId": "2491f868-88f1-4345-8836-d5d8511a9f83",
          "email": "someone@example.com",
          "address": {
            "streetAddress": "1600 Amphitheatre Parkway",
            "state": "CA",
            "country": "United States",
            "city": "Mountain View",
            "zipCode": "94043"
          },
          "userCurrency": "USD",
          "creditCard": {
            "creditCardCvv": 672,
            "creditCardExpirationMonth": 1,
            "creditCardExpirationYear": 2030,
            "creditCardNumber": "4432-8015-6152-0454"
          }
        }
  specs:
    - name: 'The frontend has been called with success'
      selector: span[name="Test trigger"]
      assertions:
        - attr:response.status = 200
    - selector:
        span[name="oteldemo.CheckoutService/PlaceOrder" rpc.system="grpc"
        rpc.method="PlaceOrder" rpc.service="oteldemo.CheckoutService"]
      name: 'The order was placed'
      assertions:
        - attr:app.user.id = "2491f868-88f1-4345-8836-d5d8511a9f83"
        - attr:app.order.items.count = 1
    - selector:
        span[name="oteldemo.PaymentService/Charge" rpc.system="grpc"
        rpc.method="Charge" rpc.service="oteldemo.PaymentService"]
      name: 'The user was charged'
      assertions:
        - attr:rpc.grpc.status_code  =  0
        - attr:selected_spans.count >= 1
    - selector:
        span[name="oteldemo.ShippingService/ShipOrder" rpc.system="grpc"
        rpc.method="ShipOrder" rpc.service="oteldemo.ShippingService"]
      name: 'The product was shipped'
      assertions:
        - attr:rpc.grpc.status_code = 0
        - attr:selected_spans.count >= 1
    - selector:
        span[name="oteldemo.CartService/EmptyCart" rpc.system="grpc"
        rpc.method="EmptyCart" rpc.service="oteldemo.CartService"]
      name: 'The cart was emptied'
      assertions:
        - attr:rpc.grpc.status_code = 0
        - attr:selected_spans.count >= 1
```

最后，运行这些测试时我们会得到以下报告，显示 transaction 中运行的每个测试文件以及上述描述的 "Checkout" 步骤：

```text
✔  Frontend Service (http://tracetest-server:11633/transaction/frontend-all/run/1)
  ✔  Frontend: See Ads (http://tracetest-server: 11633/test/frontend-see-adds/run/1/test)
    ✔  It called the frontend with success and got a valid redirectUrl for each ads
    ✔  It returns two ads
  ✔  Frontend: Get recommendations (http://tracetest-server: 11633/test/frontend-get-recommendation/run/1/test)
    ✔  It called the frontend with success
    ✔  It called ListRecommendations correctly and got 5 products
  ✔  Frontend: Browse products (http://tracetest-server:11633/test/frontend-browse-product/run/1/test)
    ✔  It called the frontend with success and got a product with valid attributes
    ✔  It queried the product catalog correctly for a specific product
  ✔  Frontend: Add product to the cart (http://tracetest-server:11633/test/frontend-add-product/run/1/test)
    ✔  It called the frontend with success
    ✔  It added an item correctly into the shopping cart
    ✔  It set the cart item correctly on the database
  ✔  Frontend: View cart (http://tracetest-server:11633/test/frontend-view-cart/run/1/test)
    ✔  It called the frontend with success
    ✔  It retrieved the cart items correctly
  ✔  Frontend: Checking out shopping cart (http://tracetest-server: 11633/test/frontend-checkout-shopping-cart/run/1/test)
    ✔  It called the frontend with success
    ✔  The order was placed
    ✔  The user was charged
    ✔  The product was shipped
    ✔  The cart was emptied
```

## 运行测试并评估 OpenTelemetry Demo

完成测试套件后，在 demo 中执行 `make run-tracetesting` 即可运行。这将评估 OpenTelemetry Demo 中的所有服务。

在开发测试的过程中，我们注意到测试结果存在一些差异。例如，对 Cypress 测试做了一些小修复，后端 API 中也观察到一些可以稍后测试和调查的行为。详情可在[这个 pull request](https://github.com/open-telemetry/opentelemetry-demo/pull/950)和[这场讨论](https://github.com/open-telemetry/opentelemetry-demo/pull/905#discussion_r1207101535)中找到。

一个有趣的案例是 [EmailService](https://github.com/open-telemetry/opentelemetry-demo/tree/969fe3bb0165a6f9e4684a0c69abb7d156fef230/src/emailservice?from_branch=main) 的行为。首次构建测试时，直接使用 AVA 测试提供的 payload 调用它，traces 显示服务成功但伴随 HTTP `500` 错误，如 Jaeger 所示。

![single-email-formatted.png](https://opentelemetry.io/blog/2023/testing-otel-demo/single-email-formatted.png)

然而，作为 checkout 流程的一部分运行时，它按预期执行，如这张 Jaeger 截图所示：

![email-under-checkout-formatted.png](https://opentelemetry.io/blog/2023/testing-otel-demo/email-under-checkout-formatted.png)

发生了什么？通过深入查看遥测数据和代码，我们发现由于 Email 服务使用 Ruby 编写并采用 `snake_case` 标准，不应以 `JSON` 的 `pascalCase` 发送订单详情：

```json
{
  "email": "google@example.com",
  "order": {
    "orderId": "505",
    "shippingCost": {
      "currencyCode": "USD"
    }
    // ...
  }
}
```

而应以 `snake_case` 传递，Checkout 服务正是这样做的：

```json
{
  "email": "google@example.com",
  "order": {
    "order_id": "505",
    "shipping_cost": {
      "currency_code": "USD"
    }
    // ...
  }
}
```

这样做之后，我们成功调用了该服务，评估结果如下所示：

![email-success-formatted.png](https://opentelemetry.io/blog/2023/testing-otel-demo/email-success-formatted-2.png)

这类案例很有趣，因为它可能发生在其他真实场景中，借助测试和遥测数据的帮助，我们能够定位并解决问题。在[这个测试](https://github.com/open-telemetry/opentelemetry-demo/blob/62d1d9be11e63e824605d349cfeda37f0a0479b7/test/tracetesting/email-service/confirmation.yaml?from_branch=main)中，我们选择不使用与 Checkout 服务相同的模式。

## 结论

本文讨论了如何将基于 trace 的测试添加到 OpenTelemetry Demo 中，以帮助确保系统变更不会对微服务结果及其遥测产生不良影响。

借助这些测试，OpenTelemetry 社区可以向 demo 添加新功能，并有一种简便的方式来验证其他组件没有受到不良副作用的影响，同时仍能正确报告遥测数据。

作为构建开源可观测性工具的团队，我们珍惜为整个 OpenTelemetry 社区做贡献的机会。这就是为什么两个月前该 issue 一经开，我们就立即采取了行动。

---

## 总结

**关键结论**

- Demo 中实现了 26 个基于 trace 的测试，覆盖 10 个服务，包括集成测试和端到端测试
- 这种测试方法通过触发操作并验证生成的 traces 来确保系统行为符合预期
- 在真实条件下测试系统行为（如外部服务故障、慢响应）

**行文脉络**

- 什么是基于 trace 的测试？
- 为 OpenTelemetry Demo 创建基于 trace 的测试
- 运行测试并评估 OpenTelemetry Demo
- 结论

*（本段由正文结构与核心要点自动整理。）*
