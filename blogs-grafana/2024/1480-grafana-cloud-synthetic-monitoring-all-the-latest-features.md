# Grafana Cloud Synthetic Monitoring：如何模拟用户旅程，确保最佳终端用户体验

> 原文标题：Grafana Cloud Synthetic Monitoring: How to simulate user journeys to ensure the best possible end-user experience
> 原文链接：https://grafana.com/blog/grafana-cloud-synthetic-monitoring-all-the-latest-features/
> 发布日期：2024-05-02

---


## 核心要点

- MultiHTTP check（正式可用）： 提供基于表单的方式来定义多步测试。底层上，表单会生成 k6 脚本，因此你无需编写代码
- 早在 2015 年，我们发布了 worldPing，这是我们的第一款帮助度量用户体验、改进网站性能的产品
- 让我们用 test-api.k6.io 构建一个示例，它提供了一组公开 endpoint 来模拟上述工作流步骤
- test-api.k6.io 提供了一个简单的 REST API 来管理鳄鱼（crocodile）列表
- k6 Scripted check（公开预览）： 让你拥有用 JavaScript 定义工作流测试的能力与灵活性，使用 k6 API 高效地编写测试

## 导读

在 Grafana Labs，我们长期致力于帮助用户从外部视角理解其应用与服务的行为。这项关键实践——也就是合成监控（synthetic monitoring）——近十年来一直是我们的重点方向。（全文分 5 个小节展开。）

---

早在 2015 年，我们发布了 worldPing，这是我们的第一款帮助度量用户体验、改进网站性能的产品。随后在 2020 年，我们[在 Grafana Cloud 中引入了 Synthetic Monitoring](https://grafana.com/blog/2020/10/05/intro-to-synthetic-monitoring-and-grafana-labs-new-iteration-on-worldping/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text)，它是 worldPing 的继任者，带来了更强的新能力，用于主动监控并提升终端用户体验。

今天，我们很高兴地宣布这一演进仍在继续：我们推出了全新改版的 [Grafana Cloud Synthetic Monitoring](https://grafana.com/products/cloud/synthetic-monitoring/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text)。它由 [Grafana k6](https://grafana.com/oss/k6/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text) 驱动，并带来两种新的 check 类型——MultiHTTP 与 Scripted——让你能够模拟哪怕是最复杂的事务与用户旅程。

## 超越协议测试

到目前为止，Synthetic Monitoring 使用 [Prometheus blackbox exporter](https://github.com/prometheus/blackbox_exporter) 在协议层进行测试：HTTP、DNS、TCP、gRPC 与 ICMP（用于 ping 与 traceroute）。这种方式对健康检查与可用性监控很有效，但它并没有覆盖合成监控的全部用例。

要确保当今系统的可靠性，开发者、平台工程师与 SRE 需要监控日益复杂的事务和关键用户旅程。这些通常涉及多个步骤，每一步都需要被验证。blackbox exporter 做不到这一点，但 Grafana Labs 确实有一款专为此类测试打造的产品：[k6](https://grafana.com/oss/k6/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text)。

## 用 k6 做合成监控

k6 是为负载测试设计的，但它有些能力非常适合合成监控，包括：

- 用 Go 编写的高性能 JavaScript 引擎
- 一套为模拟与测试真实应用流量而设计的脚本 API
- 对 HTTP、WebSockets 与 gRPC 的协议支持
- 内置指标，并支持添加自定义指标与日志以辅助排障

很明显 k6 会很好地补充 blackbox exporter，因此过去一年里，我们逐步把它集成进 Synthetic Monitoring 的架构。第一批 k6 check 类型现在已经可以使用。

下图示意改版后的 Synthetic Monitoring 如何把两类 check 汇聚到同一套告警与仪表盘体系：

```
                        ┌───────────────────────────────────────────┐
                        │      Grafana Cloud Synthetic Monitoring   │
                        └───────────────────┬───────────────────────┘
                                            │
              ┌─────────────────────────────┼─────────────────────────────┐
              ▼                             ▼                             ▼
   ┌────────────────────┐      ┌────────────────────┐      ┌────────────────────┐
   │ blackbox exporter  │      │ k6 MultiHTTP       │      │ k6 Scripted        │
   │ (协议层 check)     │      │ (表单配置多步)     │      │ (JS 编写多步)      │
   │ HTTP/DNS/TCP/gRPC  │      │ 表单 → k6 脚本     │      │ 直接用 k6 API      │
   │ ICMP               │      │                    │      │                    │
   └─────────┬──────────┘      └─────────┬──────────┘      └─────────┬──────────┘
             │                           │                           │
             └───────────────────────────┼───────────────────────────┘
                                         ▼
                          ┌──────────────────────────────┐
                          │ metrics / logs / traces      │
                          │ → 预置告警 · 内置仪表盘      │
                          └──────────────────────────────┘
```

blackbox exporter 负责轻量的协议可达性检查，k6 驱动的 MultiHTTP 与 Scripted check 负责需要多步串联、数据在步骤间传递的业务级旅程检查。

## 认识 MultiHTTP 与 Scripted check

今天我们正式推出两个新特性——由 k6 驱动——用于创建模拟复杂事务与用户旅程的多步合成监控：

- **MultiHTTP check（正式可用）：** 提供基于表单的方式来定义多步测试。底层上，表单会生成 k6 脚本，因此你无需编写代码。
- **k6 Scripted check（公开预览）：** 让你拥有用 JavaScript 定义工作流测试的能力与灵活性，使用 [k6 API](https://grafana.com/docs/k6/latest/javascript-api/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text) 高效地编写测试。

两种类型都支持把步骤串联起来模拟一个工作流，并在步骤之间传递数据。你可以通过定义断言（assertion）来校验工作流中的每一步——断言是布尔条件，用于确认你得到了预期结果。与 Synthetic Monitoring 中其他所有 check 类型一样，你依然可以：

- 通过我们的 **API** 与 **Terraform provider** 自动创建/部署并维护 check。
- 启用**预置的 Prometheus 风格告警**——或自定义告警——主动跟踪 SLO，并在出现问题时通知值班团队。
- 使用**内置仪表盘**可视化结果、分析结果，并快速访问有助于解决问题的相关日志、trace 与指标。

## 示例：测试一个工作流

用户工作流通常长这样：

1. 登录某个站点或服务
2. 执行某个操作（例如创建一个对象），然后执行反向操作（删除该对象）
3. 登出

借助合成监控，我们可以通过持续校验这一序列能正常工作且足够快，来确保终端用户拥有良好体验。让我们用 [test-api.k6.io](http://test-api.k6.io) 构建一个示例，它提供了一组公开 endpoint 来模拟上述工作流步骤。我们会分别用 MultiHTTP 与 Scripted check 模拟同一流程，以便并排比较。

### MultiHTTP

[test-api.k6.io](http://test-api.k6.io) 提供了一个简单的 REST API 来管理鳄鱼（crocodile）列表。这些「鳄鱼」是简单的测试对象，包含名字、性别与出生日期。（你可能会问，为什么是鳄鱼？因为 k6 的吉祥物就是一只鳄鱼！）

我们将用这个 API 做以下事情：

1. 使用预定义的 `"synthetics_test_user"` 登录
2. 向用户列表中添加一个鳄鱼对象，然后删除它
3. 登出

让我们仔细看看每一步。

#### 登录

设置作业名称、选择探测点（probe location）等之后，你会指定一串 HTTP 请求。第一个是调用 <https://test-api.k6.io/auth/cookie/login/>，传入包含用户名与密码的 JSON 请求体。

```json
{
    "username":  "synthetics_test_user",
    "password":  "synthetics_test_user"
}
```

然后我们用断言校验结果，检查：

1. HTTP 响应码为 200
2. 响应体中的用户名是预期的 `synthetics_test_user`
3. 响应体中的邮箱地址是预期的 [`synthetics_test_user@test.com`](mailto:synthetics_test_user@test.com)

注意，这次登录调用会创建一个 session cookie，后续调用需要用它来认证。k6 会像浏览器一样替你处理 session cookie：它透明地管理 cookie 的接收、存储与发送。

#### 创建与删除

接下来，我们调用 `POST my/crocodiles/` endpoint 创建一个新的鳄鱼对象，传入包含名字、性别与出生日期的 payload。

```json
{
   "name": "synthetics test object",
   "sex": "F",
   "date_of_birth": "2024-04-14"
}
```

我们断言：

1. 调用成功，HTTP 响应码为 201
2. JSON 响应中包含预期的名字 `synthetics test object`

下一步我们需要这个鳄鱼对象的 ID。创建一个名为 `objectId` 的变量，把 JSON 响应中 `id` 字段的值保存进去。

现在我们把创建反过来，用 `DELETE my/crocodiles/` endpoint 删除该对象。使用已保存的 `objectId` 变量，我们可以拼出请求路径：`https://test-api.k6.io/my/crocodiles/${objectId}/`。然后断言响应码为 HTTP 204。

#### 登出

最后，我们调用 `POST auth/cookie/logout/` endpoint，并断言响应码为 HTTP 200，完成整个工作流。

### k6 Scripted

我们的 MultiHTTP check 能完成任务，但随着工作流变得复杂，没有代码的灵活性就很难准确模拟。以下是我们可以做的一些增强：

- **创建新用户：** 目前我们在所有 check 中使用同一个用户。这意味着测试用户必须事先存在于每个环境中，使测试的可移植性变差。
- **测试隔离：** 从多个探测点用同一个用户运行监控，会出现并发编辑，一旦我们把测试扩展到覆盖 `GET /my/crocodiles/` 这类列出用户鳄鱼对象的 API，结果就会不可预测。为每次监控执行创建一个新用户即可避免此问题。
- **动态字段值：** 为了测试一系列输入，我们可以动态生成名字、性别与出生日期等字段值，而它们目前是静态的。

让我们为同一工作流创建一个覆盖上述几点的脚本化版本。打开一个新的 Scripted check 后，设置作业名称、选择探测点等，你会看到一个脚本编辑器，里面有一个默认示例：

```javascript
import { check } from "k6";
import http from "k6/http";

export default function main() {
	const res = http.get("http://test.k6.io/");
	// console.log will be represented as logs in Loki
	console.log("got a response");
	check(res, {
		"is status 200": (r) => r.status === 200,
	});
}
```

`default` 函数里包含我们的测试代码。让我们开始修改这个函数，逐步构建工作流。

#### 用户注册

我们不再使用预定义的测试用户，而是用 Scripted check 通过 JavaScript 生成用户信息，在每次监控执行时创建一个新用户。我们使用 [`k6-utils`](https://k6.io/docs/javascript-api/jslib/utils/) 中的 k6 `randomString` 函数来生成随机名字、姓氏、邮箱地址与密码。

```javascript
import { check } from 'k6'
import http from 'k6/http'
import { randomString } from 'https://jslib.k6.io/k6-utils/1.2.0/index.js';

export default function() {

    // Generate user info
    const first_name = randomString(10);
    const last_name = randomString(10);
    const email = `${first_name}.${last_name}@test.com`;
    const password = randomString(10);
```

接着，我们把这些数据传给 `user/register/` API，然后用 `check()` 函数断言预期的 HTTP 状态码为 201。

```javascript
// Generate user info
const first_name = randomString(10);
const last_name = randomString(10);
const email = `${first_name}.${last_name}@test.com`;
const password = randomString(10);

// STEP 1: Register a new user
let response = http.post("https://test-api.k6.io/user/register/", {
	first_name,
	last_name,
	username: email,
	email,
	password,
});

check(response, {
	"1. User registration": (r) => r.status === 201,
}) || fail(`User registration failed with ${response.status}`);
```

#### 登录

然后，像 MultiHTTP 示例中那样调用 `auth/cookie/login` endpoint，并用 check 函数定义一组完全相同的断言。把这一步的 Scripted 版本与 MultiHTTP 版本并排比较，可以看出二者非常相似：

```javascript
// STEP 2: Autheticate
    response = http.post("https://test-api.k6.io/auth/cookie/login/",
      { username:email, password });

    check(response, {
        "2a. login successful": (r) => r.status === 200,
        "2b. user name is correct": (r) => r.json('first_name') === first_name
        "2c. user email is correct": (r) => r.json('email') === email
    })
```

与等价的 MultiHTTP 部分对比即可看出差异所在——表单里的每一步校验，在脚本里就是一条 `check()` 断言。

#### 创建与删除

接下来，我们创建鳄鱼对象，动态生成名字、性别与出生日期。与 MultiHTTP 示例一样，我们把 `id` 保存为变量，供调用删除 API 时使用。

```javascript
import { check } from "k6";
import http from "k6/http";
import { randomString, randomIntBetween } from 'https://jslib.k6.io/k6-utils/1.2.0/index.js';

...

    // STEP 3: Create a "crocodile" object
    const name = randomString(10);
    const sex = ['M','F'][randomIntBetween(0,1)];
    const date_of_birth = new Date().toISOString().split('T')[0];

    response = http.post("https://test-api.k6.io/my/crocodiles/",{name, sex, date_of_birth});

    const id = parseInt(response.json('id'));
    check( response, {
        "3a. Crocodile created and has and id": (r) => r.status === 201 && id && id > 0,
        "3b. Crocodile name is correct": (r) => r.json('name') === name
    });

    // STEP 4: Delete the "crocodile"
    // (The http.url helper will group distinct URLs together in the metrics)
    response = http.del(http.url`https://test-api.k6.io/my/crocodiles/${id}/`);
    check( response, {
        "4a. Crocodile was deleted": (r) => r.status === 204
    })
```

#### 登出

我们通过登出来完成整个工作流。

```javascript
// STEP 5: Logout
response = http.post(`https://test-api.k6.io/auth/cookie/logout/`);
check(response, {
	"5a. Logout successful": (r) => r.status === 200,
});
```

以下是完整脚本：

```javascript
import { check, fail } from "k6";
import http from "k6/http";
import {
	randomString,
	randomIntBetween,
} from "https://jslib.k6.io/k6-utils/1.2.0/index.js";

export default function () {
	// User info
	const first_name = randomString(10);
	const last_name = randomString(10);
	const email = `${first_name}.${last_name}@test.com`;
	const password = randomString(10);

	// STEP 1: Register a new user
	let response = http.post("https://test-api.k6.io/user/register/", {
		first_name,
		last_name,
		username: email,
		email,
		password,
	});

	check(response, {
		"1. User registration": (r) => r.status === 201,
	}) || fail(`User registration failed with ${response.status}`);

	// STEP 2: Autheticate
	response = http.post("https://test-api.k6.io/auth/cookie/login/", {
		username: email,
		password,
	});

	check(response, {
		"2a. login successful": (r) => r.status === 200,
		"2b. user name is correct": (r) => r.json("first_name") === first_name,
		"2c. user email is correct": (r) => r.json("email") === email,
	});

	// STEP 3: Create a "crocodile" object
	const name = randomString(10);
	const sex = ["M", "F"][randomIntBetween(0, 1)];
	const date_of_birth = new Date().toISOString().split("T")[0];

	response = http.post("https://test-api.k6.io/my/crocodiles/", {
		name,
		sex,
		date_of_birth,
	});

	const id = parseInt(response.json("id"));
	check(response, {
		"3a. Crocodile created and has and id": (r) =>
			r.status === 201 && id && id > 0,
		"3b. Crocodile name is correct": (r) => r.json("name") === name,
	}) || fail(`Crocodile creation failed with status ${response.status}`);

	// STEP 4: Delete the "crocodile"
	// (The http.url helper will group distinct URLs together in the metrics)
	response = http.del(http.url`https://test-api.k6.io/my/crocodiles/${id}/`);
	check(response, {
		"4a. Crocodile was deleted": (r) => r.status === 204,
	});

	// STEP 5: Logout
	response = http.post(`https://test-api.k6.io/auth/cookie/logout/`);

	check(response, {
		"5a. Logout successful": (r) => r.status === 200,
	});
}
```

### 彩蛋：让我们跑一个负载测试

现在我们已经为这个工作流写好了 k6 脚本，可以在开发生命周期的其他环节复用它。可复用的脚本消除了团队维护相似却彼此独立的测试场景的需求，从而提升协作与效率。例如，用于 Synthetic Monitoring 的同一个脚本，开发者可以在 CI pipeline 中使用，测试卓越中心（testing center of excellence）也可以用它运行自动化功能测试，或在代码上线前做负载测试。

让我们进入 Grafana Cloud k6，用同一个脚本跑一个小规模负载测试（这里我们使用 [Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text)，这是我们完全托管的性能测试方案；不过如果你要跨环境共享工作流，你的代码大概率在某个仓库里，那么你可能会用 [Terraform provider](https://registry.terraform.io/providers/grafana/grafana/latest/docs) 管理合成监控、用 [k6 CLI](https://grafana.com/docs/k6/latest/get-started/running-k6/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text) 跑负载测试）。

使用与 Synthetic Monitoring 相同的脚本，我们可以配置额外的 [options](https://grafana.com/docs/k6/latest/using-k6/k6-options/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text) 来控制测试时长、并发等（记住，现在这是性能测试了！），然后运行负载测试以得到下方输出。（*注意：*[*test-api.k6.io*](http://test-api.k6.io)*是一个共享的公开测试环境，请不要对它发起高负载测试。*）

这样我们就能按工作流步骤拿到结果，以及性能洞察。我们可以把它作为 CI pipeline 的一部分来跑，或在开发/预发布环境中作为定时负载测试来跑。

下图示意「同一份脚本」如何流入两条不同的使用路径：

```
   ┌──────────────────────────────┐
   │      同一个 k6 脚本          │
   └──────────────┬───────────────┘
                  │
     ┌────────────┴─────────────┐
     ▼                          ▼
┌──────────────────┐    ┌────────────────────┐
│ Synthetic        │    │ Grafana Cloud k6   │
│ Monitoring       │    │ / k6 CLI           │
│ (定时多探针执行) │    │ (CI 或定时压测)    │
└────────┬─────────┘    └─────────┬──────────┘
         │                        │
         ▼                        ▼
  可用性 / 事务结果        按步骤的耗时与吞吐
         └────────────┬───────────┘
                      ▼
             同一套指标与告警
```

这正是「可复用脚本」的价值：维护一份代码，同时满足合成监控与负载测试两种需求。

## 下一步

k6 Scripted 与 MultiHTTP check 让你能够监控复杂事务、工作流与关键用户旅程。用 Scripted check，你拥有 JavaScript 的强大与灵活；用 MultiHTTP，你无需写代码即可获得熟悉的表单式方式。这些新 check 只是 k6 在 Synthetic Monitoring 中能力的冰山一角。在不久的将来，我们希望把更多 k6 能力加入 Synthetic Monitoring，例如支持使用 [k6-browser 模块](https://grafana.com/docs/k6/latest/using-k6-browser/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text)进行测试！

想了解更多信息并开始使用 Synthetic Monitoring，请查阅我们的[技术文档](https://grafana.com/docs/grafana-cloud/testing/synthetic-monitoring/?pg=grafana-cloud-synthetic-monitoring-all-the-latest-features&plcmt=in-text)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手合成监控最简单的方式。我们提供慷慨的永久免费额度，包含每月 10 万次测试执行等。**[立即免费注册](https://grafana.com/auth/sign-up/create-user?pg=plugins&plcmt=grafana-synthetic-monitoring-app)**！*

> 💡 **译注**：合成监控（synthetic monitoring）与真实用户监控（RUM）互补：合成监控由探针按固定频率、从固定地理位置主动「模拟」访问，可控可复现，适合可用性与 SLO 校验；RUM 反映真实用户的实际体验，覆盖真实网络与地域分布。本文提到的 MultiHTTP / Scripted check 让合成监控从「单请求探活」升级为「多步业务旅程校验」。

---

## 总结

**关键结论**

- MultiHTTP check（正式可用）： 提供基于表单的方式来定义多步测试。底层上，表单会生成 k6 脚本，因此你无需编写代码
- 早在 2015 年，我们发布了 worldPing，这是我们的第一款帮助度量用户体验、改进网站性能的产品
- 让我们用 test-api.k6.io 构建一个示例，它提供了一组公开 endpoint 来模拟上述工作流步骤

**行文脉络**

- 超越协议测试
- 用 k6 做合成监控
- 认识 MultiHTTP 与 Scripted check
- 示例：测试一个工作流
- 下一步

*（本段由正文结构与核心要点自动整理。）*
