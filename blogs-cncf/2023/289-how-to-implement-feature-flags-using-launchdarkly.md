# 如何用 LaunchDarkly 实现功能开关

> 原文标题：How to implement feature flags using LaunchDarkly
> 原文链接：https://www.cncf.io/blog/2023/01/09/how-to-implement-feature-flags-using-launchdarkly/
> 发布日期：2023-01-09

---

## 核心要点

- 功能开关的核心价值是把**部署（deployment）与发布（release）解耦**：代码可以随时上生产，但保持休眠，由远程开关决定何时对谁打开。
- LaunchDarkly 是 SaaS 型功能开关平台，官方称每天处理 20 万亿次开关求值；SDK 按环境隔离，Test 与 Production 各有独立 SDK key。
- 全文给出 4 个可运行用例：暗色主题渐进发布、运行时调整日志级别、API 响应新增 `count` 字段、临时关闭注册页；全部基于 Flask + JavaScript 的电商 demo。
- 开关类型分 Boolean 与 Number 两类：`dark-theme-button` / `add-field-total` / `disable-registration` 用 Boolean，`set-logging-level` 用 Number（变体 10 与 20，对应 `DEBUG` 与 `INFO`）。
- 每条 SDK key 对应一个环境；服务端用 SDK key、浏览器端用 Client-side ID，且必须在开关设置里勾选 `SDKs using Client-side ID` 才能下发给前端。
- 反面案例明确：2012 年 8 月 1 日 Knight Capital 因部署与发布失控，单日损失 4 亿美元——这是开关与发布流程缺失的极端代价。

## 导读

功能开关是那种「人人都在用、但很少有人系统梳理」的工程实践。这篇文章从「为什么需要它」讲起，用五个真实场景说明开关能解决什么问题，再坦诚列出它带来的技术债、延迟与代码路径爆炸。后半部分是完整的动手部分：作者用一个 Flask 电商 demo 演示四类最常见用法，从渐进发布到运行时调参都能落地。读完你应该能判断：什么场景该上开关、什么场景上开关反而添乱。

---

功能开关（常被称为 [feature toggles](https://martinfowler.com/articles/feature-toggles.html)）在软件开发流程里已经存在很久了。我们一直在以某种方式使用功能开关，只是自己没意识到。所以在深入之前，先搞清楚功能开关到底是什么。

简单地说，功能开关帮助控制代码路径与用户流程。你也许用过在代码里注释掉一行来切换到另一套逻辑（或者 if 条件分支）的做法。例如：

```
def greeter():
      greeterLanguageFrench = true  # Comment to print greeting in English
      # greeterLanguageFrench = false  # Un comment to print greeting in English 

      if ( greeterLanguageFrench )
          return "Bonjour monde!"
      else
          return "Hello World!"
```

希望你已理解我们是如何用 if/else 加注释/取消注释来改变代码路径的。不过功能开关这项技术并不要求你这么做。相反，你可以远程控制开关，在生产环境里连代码都不用改就能打开/关闭。这帮助我们[把部署与发布解耦](https://flagsmith.com/blog/decoupling-deployment-from-release-with-feature-flags/)。当团队要构建一个需要数周工作的特性时，解耦部署与发布就很有用——否则会产生长期存活的特性分支，而长期分支本身就带来合并与发布的复杂性。

要避开这些问题，你可以采用[基于主干的开发](https://trunkbaseddevelopment.com/)（简称 TBD）。

> TBD 是一种源码控制的分支模型：开发者在一个称为「trunk」的单一分支上协作，通过有据可查的技术手段抵制创建其他长期开发分支的压力。于是他们避开了合并地狱，不会弄坏构建，从此幸福地生活下去。

等整个工作完成后，你可以通过功能开关启用该特性。这让「何时向用户揭示新特性」变得容易得多，而你的代码在每一轮发布中其实早已部署。除此之外，功能开关还支持只向特定用户发布某特性——可以是你们内部的测试团队，让反馈过程更快更安全。如果该特性引发延迟或行为异常，你只需关掉它。

看下图理解功能开关驱动的开发方式。

功能开关让我们可以把代码以更小的提交送到生产，并以休眠状态部署。之后你可以决定何时打开/关闭、收集反馈并迭代。

我们来看几个场景，理解为什么需要功能开关。

## 为什么需要功能开关

### 场景 #1 圣诞主题

你有没有注意到，大多数在线购物网站在圣诞季会把外观换成节日主题？这代表它们是同一时刻才把主题推出来的吗？显然不是。新主题早就部署了，只是没有对用户发布。

他们在圣诞期间通过打开功能开关启用该主题。再者，没有团队愿意在圣诞节当天发布特性，他们会提前很多测试并部署到生产，再用功能开关控制。

### 场景 #2 Beta 测试者

特性一旦部署到生产，你可以用功能开关只对报名参加 beta 测试计划的人开放。由于特性就跑在生产上，你能拿到实时反馈，并基于指标决定是否全量铺开。万一特性出问题，你也能控制它的爆炸半径。

### 场景 #3 早期访问

顾名思义，你可以选择特定用户/用户组（即分段，segments）先获得新特性，然后再向所有人铺开。这种方式有助于 A/B 测试与实验。

### 场景 #4 渐进式交付

你可以基于延迟、CPU、使用量等指标渐进放量。只要有指标不符合要求，就可以直接关掉而不影响用户体验。可用于特性放量的策略还有 A/B 测试。想进一步了解[渐进式交付](https://www.infracloud.io/progressive-delivery-consulting/)策略，可以读我们关于 [Blue-Green 部署](https://www.infracloud.io/blogs/progressive-delivery-argo-rollouts-blue-green-deployment/)和[金丝雀部署](https://www.infracloud.io/blogs/progressive-delivery-argo-rollouts-canary-deployment/)的文章。

### 场景 #5 级联故障

一个大团队同时在做多个特性，有几个人完成了相互依赖的特性，并在一次发布里一起上线。其中任何一个特性出问题，都会引发级联故障。你本可以通过功能开关避免这种情况：把出问题的特性关掉，直到修复发布——这样能控制爆炸半径。

以上是我列的一些用例，但用例远不止这些，并不局限于所提到的。

这些是功能开关带来的好处，但使用功能开关也有陷阱。来看看它的缺点。

## 功能开关的陷阱

- **技术债**：在代码里引入功能开关也会让管理和追踪变复杂。开关需要短生命周期，或者团队内要有明确归属。
- **应用性能**：如果实现方式不当，功能开关会在关键系统里引入延迟。最好把开关用在延迟可接受的地方。
- **多条代码路径**：引入一个开关就引入一条新代码路径，而测试所有这些路径相当棘手。如果你在代码库里大量使用开关，代码路径可能出现「n 层」嵌套。

既然已经了解好处与陷阱，我们来谈实现。

## 功能开关实现的挑战

按前面的讨论，实现看起来相对容易。但它仍有细节，下面列出一些挑战：

- **维护**：跟踪现有代码库中长期存活的开关，避免新开关与旧开关冲突。
- **归属**：必须有人负责扫关从添加到移除的整个生命周期，否则日积月累开关会越堆越多。
- **开关命名**：名称应尽量用最少的词描述其作用，并在整个代码库中遵循统一命名约定。
- **审计历史**：如果有人打开或关闭了某个开关，要确保你知道是谁。

跟踪开关生命周期并在不再需要时移除它们，这一点至关重要。

下面的例子里，你可以看到如何用条件语句配合传入函数的配置参数。这种做法适合短生命周期、数量不多的开关场景。

```
def func(config):
    if(config.is_feature_on):
       # do something
    else:
       # do something else
```

功能开关可以是救命稻草，但也可能变成灾难——就像 2012 年 8 月 1 日发生的事，那天让 [Knight Capital 损失了 4 亿美元](https://www.henricodolfing.com/2019/06/project-failure-case-study-knight-capital.html)。

实施功能开关时需要考虑以下重要因素：

- 短生命周期开关 vs 长生命周期开关。
- 功能开关的命名约定。
- 功能开关的归属。
- 适当的日志记录。
- 更好的开关管理，也就是单一管理面板（single pane of glass）。

如果你想深入了解实施时的最佳实践，可以看 Edith Harbaugh 的[这篇文章](https://www.infoq.com/articles/feature-flags-gone-wrong/)。

所以更重要的是，我们需要一个更好的功能开关管理工具。与其[自己造一套开关管理](https://www.split.io/blog/top-10-challenges-when-building-a-feature-flagging-solution-from-the-ground-up/)，不如采用现有的开关管理平台，比如 **[LaunchDarkly](https://launchdarkly.com/)**——它提供 SaaS 平台来管理功能开关，并通过[可用的 SDK](https://docs.launchdarkly.com/sdk/) 帮我们简化实现。除了 LaunchDarkly，也有一些开源替代工具，下面列出其中一部分。

- [Flagsmith](https://github.com/Flagsmith/flagsmith)
- [Unleash](https://github.com/Unleash/unleash)
- [Fun with Flags](https://github.com/tompave/fun_with_flags)
- [Flipper](https://github.com/jnunemaker/flipper)
- [Togglz](https://github.com/togglz/togglz)
- [FeatureHub](https://github.com/featurehub-io/featurehub)

接下来，在本文范围内讨论 LaunchDarkly。

## LaunchDarkly 是什么

它是功能开关平台的 SaaS 服务。日常运营中，他们每天处理 [20 万亿次开关请求](https://launchdarkly.com/how-it-works/)。LaunchDarkly 覆盖你的所有需求，部分能力包括：

- 渐进式交付
- A/B 测试与洞察
- 多种发布开关的方式
- 定时发布功能开关
- 功能开关的审批门
- 代码引用（Code references）——通过定位代码库中开关的声明位置，帮你管理技术债

## 如何用 LaunchDarkly 实现功能开关

我们已经看过功能开关与管理平台的好处。现在通过一个用 Flask Web 框架和 JavaScript 开发的简单电商应用，来看这些能力在实操中的样子。

这个应用向其他企业提供 REST API 以列出可用商品，并允许用户登录/注册、把商品收藏到收藏夹。要在本地运行这个 demo，先把 [launchdarkly-demo 仓库](https://github.com/infracloudio/launchdarkly-demo)克隆到本地，然后按 [readme](https://github.com/infracloudio/launchdarkly-demo/blob/master/README.md) 完成本地环境搭建。

那我们就不再废话，开始吧。

### 如何实现 LaunchDarkly

首先，这个 demo 需要一个 LaunchDarkly 账号，你可以在[这里](https://launchdarkly.com/start-trial/)创建试用账号。登录后，你会在面板左侧看到 *Feature Flag* 列表。

LaunchDarkly 会用你账号的名字为你创建一个项目，名字显示在 Production 标签上方。它还会为你创建两个环境：

- Production
- Test

[环境帮助你把放量规则按环境区隔开](https://docs.launchdarkly.com/home/organize/environments)。每个环境都有自己的 SDK key，客户端应用据此获取该环境专属的全部开关数据。

这个 demo 需要一个 **[SDK key](https://docs.launchdarkly.com/sdk/concepts/client-side-server-side#keys)** 和一个 **[Client ID](https://docs.launchdarkly.com/sdk/concepts/client-side-server-side#client-side-id)**。两者都在 *Account Settings* > *Projects* 下。你需要点击项目名称才能看到可用环境及其关联的 key。本 demo 请复制 *Test* 环境的 key。

我们将用这些 key 在本地运行 demo 应用。「如何在本地运行」的说明在 demo 应用的 [readme](https://github.com/infracloudio/launchdarkly-demo) 里。

我们需要这些 key 来与 Python 的 [launchdarkly-server-sdk](https://www.infracloud.io/blogs/feature-flags-implementation-launchdarkly/launchdarkly-server-sdk) 以及 [LaunchDarkly SDK for Browser JavaScript](https://www.npmjs.com/package/launchdarkly-js-client-sdk) 交互。SDK 应当以单例模式实现，而不是创建多个实例。所以整个 Flask 应用只需要一个 SDK 实例。下面是我采用的基础实现。

我创建了一个 Flask 应用实例，并在这个[位置](https://github.com/infracloudio/launchdarkly-demo/blob/5903d74d4e918c901ea91bfa9d591cd31b3508c7/app/run.py#L34)给客户端对象实例赋值。这样我就能通过应用访问 LaunchDarkly 客户端。

```
def setup_ld_client(app) -> ldclient.LDClient:
    featureStore = InMemoryFeatureStore()
    LD_SDK_KEY = app.config["LD_SDK_KEY"]
    LD_FRONTEND_KEY = app.config["LD_FRONTEND_KEY"]
    ld_config = LdConfig(
        sdk_key=LD_SDK_KEY,
        http=HTTPConfig(connect_timeout=30, read_timeout=30),
        feature_store=featureStore,
        inline_users_in_events=True
    )
    client = ldclient.LDClient(config=ld_config)
    return client
```

Flask Application

### 用例 #1 暗色主题的渐进发布

背景：前端团队在按大量用户反馈构建暗色主题。团队决定先在呼声最高的地区放量。

幸运的是，你可以在 LaunchDarkly 里用 workflows 做渐进发布。不过该功能属于企业版套餐。你仍然可以借此理解它如何运作。阅读[功能工作流](https://docs.launchdarkly.com/home/feature-workflows/workflows?q=worklows)相关内容。

一个随时间渐进放量开关的工作流。

这里我们先看 LaunchDarkly 如何在 JavaScript 客户端侧获取开关变体并改变网站外观。

要把该功能开关加到 LaunchDarkly 账号，去左侧面板的 *Feature Flags*。点击 *Create Flag* 并填入这些值：

- Name – Dark Theme Button
- Key – dark-theme-button
- Flag Variation Type – Boolean
- Variation 1 – True
- Variation 2 – False

*注意：[变体（Variations）](https://docs.launchdarkly.com/home/flags/variations) 是根据[定向规则（targeting rules）](https://docs.launchdarkly.com/home/flags/targeting-rules#creating-targeting-rules)下发的开关值。*

要在客户端侧使用 LaunchDarkly，需要引入 JavaScript SDK。我们用第一步配置 Flask 应用时复制的 client-id 来初始化它。

Client ID 用于处理客户端侧的功能开关。为了让任何开关数据能到达客户端侧，我们需要为该开关启用 Client-side SDK availability。

启用方式：进入开关 dark-theme-button -> Setting 标签 -> Client-side SDK availability -> 勾选 `SDKs using Client-side ID` 并保存。

```
<script crossorigin="anonymous" src="https://unpkg.com/launchdarkly-js-client-sdk@2"></script>

<script>
        var ldclient = LDClient.initialize("{{ config['LD_FRONTEND_KEY'] }}", {{ user_context | safe }}, options = {
            bootstrap: {{ all_flags | safe }}
        });

    var renderButton = function() {
         var showFeature = ldclient.variation("dark-theme-button", false);
         var displayWidget = document.getElementById('dark-theme-button');
         if (displayWidget) {
             if (showFeature) {
                 displayWidget.style.display = "block";
             } else {
                 displayWidget.style.display = "none";
             }
         }

   ldclient.waitForInitialization().then(function() {
         renderButton();
    })
    ldclient.on('change', function() {
        renderButton();
    });
    }
</script>
```

现在测试你刚创建的开关。一旦打开，左下角就会出现一个按钮。

如果你切换那个按钮，应该会显示成这样。

### 用例 #2 日志级别功能开关

背景：开发团队在调试一个应用时遇到困难。你已经在整个应用中实现了 debug 日志，但应用运行期间无法切换 logger 级别。通过环境变量改，仍然需要重启应用。还有别的办法吗？

有。你可以加一个开关，在任何请求进来之前定义日志级别，并且可以远程操作它。Flask API 提供了 *before_request*，用来注册一个在每次请求前运行的函数。见下面例子。

```
    @app.before_request
    def setLoggingLevel():
        from flask import request
        logLevel = app.ldclient.variation(
            "set-logging-level",
             get_ld_non_human_user(request),
             logging.INFO)

        app.logger.info(f"Log level: {logLevel}")
        app.logger.setLevel(logLevel)
        logging.getLogger("werkzeug").setLevel(logLevel)
        logging.getLogger().setLevel(logLevel)
```

*注意：上面我给 `ldclient.variation()` 传了三样东西：1. 开关 key；2. 用户上下文；3. 默认值。*

要把该功能开关加到 LaunchDarkly 账号，去左侧面板的 *Feature Flags*。

点击 *Create Flag* 并填入这些值：

- Name – Logging Level
- Key – set-logging-level
- Flag Variation Type – Number
- Variation 1 – 10
- Variation 2 – 20

*注意：确保每个功能开关与你在应用里配置 LaunchDarkly Client 时使用的 key 处于同一个环境。*

现在访问 `http://localhost:5000/`，在运行中的应用终端里看日志。

```
127.0.0.1 - - [29/Sep/2022 14:49:47] "GET / HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [29/Sep/2022 14:49:47] "GET / HTTP/1.1" 200 -
[2022-09-29 14:49:47,972] INFO in run: Log level: 20
INFO:arun:Log level: 20
127.0.0.1 - - [29/Sep/2022 14:49:47] "GET /static/css/custom.css HTTP/1.1" 200 -
INFO:werkzeug:127.0.0.1 - - [29/Sep/2022 14:49:47] "GET /static/css/custom.css HTTP/1.1" 200 -
[2022-09-29 14:49:47,983] INFO in run: Log level: 20
INFO:app.run:Log level: 20
127.0.0.1 - - [29/Sep/2022 14:49:47] "GET /static/js/dark-mode.js HTTP/1.1" 304 -
INFO:werkzeug:127.0.0.1 - - [29/Sep/2022 14:49:47] "GET /static/js/dark-mode.js HTTP/1.1" 304 -
[2022-09-29 14:49:48,848] INFO in run: Log level: 20
INFO:app.run:Log level: 20
127.0.0.1 - - [29/Sep/2022 14:49:48] "GET /favicon.ico HTTP/1.1" 404 -
INFO:werkzeug:127.0.0.1 - - [29/Sep/2022 14:49:48] "GET /favicon.ico HTTP/1.1" 404 -
```

如果你看到当前级别是 20，那是因为开关尚未打开。现在回到 LaunchDarkly，用右侧的开关把它打开。

然后重新访问本地应用首页查看日志。

```
INFO:werkzeug:127.0.0.1 - - [29/Sep/2022 14:55:11] "GET / HTTP/1.1" 200 -
DEBUG:root:{'key': 'sudhanshu', 'ip': '127.0.0.1', 'email': 'local@machine.com', 'custom': {'type': 'machine'}}
[2022-09-29 14:55:12,018] INFO in run: Log level: 10
INFO:app.run:Log level: 10
127.0.0.1 - - [29/Sep/2022 14:55:12] "GET /static/js/dark-mode.js HTTP/1.1" 304 -
INFO:werkzeug:127.0.0.1 - - [29/Sep/2022 14:55:12] "GET /static/js/dark-mode.js HTTP/1.1" 304 -
DEBUG:root:{'key': 'sudhanshu', 'ip': '127.0.0.1', 'email': 'local@machine.com', 'custom': {'type': 'machine'}}
[2022-09-29 14:55:12,027] INFO in run: Log level: 10
INFO:app.run:Log level: 10
```

只要在 LaunchDarkly 平台打开开关，你就应该能看到级别 10 的 debug 日志。以后若想打开 debug 日志，也只差一次开关切换，无需重启应用。

### 用例 #3 在 API 响应中新增字段

背景：API 团队的开发者想在 API 响应里新增一个字段 `count`。该字段让终端用户知道一次 API 响应返回了多少个商品。API 团队负责人决定先验证 API 响应的延迟是否在合理范围内，然后向少数 beta 用户放量，拿到反馈后再向所有人发布。

可以看到我如何用 *ldclient* 求值一个开关，拿到某个开关的当前变体（带默认值）。为简单起见，我在 Flask 应用里就是这样实现的。

```
@api.route('/fashion', methods=['GET'])
@token_required
def list_fashion(current_user):
    # add a additional field in api response with feature flag
    try:      
        query_result = Products.query.filter_by(
                       product_type='fashion').all()
        product_schema = ProductSchema(many=True)
        data = {
            "message": "successfully retrieved all products",
            "data": product_schema.dump(query_result)
        }
        # Feature flag to add a field in api response
        if current_app.ldclient.variation(
                               'add-field-total',      
                               current_user.get_ld_user(), False):
            data.update({'count': len(data)})
        return jsonify(data)
    
    except Exception as e:
        current_app.logger.debug(
                               f'Something went wrong: {e}',
                               exc_info=True)
        return jsonify({
            "message": "failed to retrieve all products",
            "error": str(e),
            "data": None
        }), 500
```

在发起请求之前，你需要生成应用的 API token。用这条 curl 命令生成：

```
curl --location --request POST 'localhost:5000/api/login' \
--header 'Content-Type: application/json' \
--data-raw '{
 	"email" : "example@something.com",
 	"password" : "12345"
}'
```

运行后复制 token 值，后面的步骤会用到。现在用下面的 curl 命令看响应。你会看到 API 响应里没有 *count*。

```
curl --location --request GET 'localhost:5000/api/fashion' \
--header 'Authorization: token PUT_TOKEN_HERE’
```

响应：

```
{  
    "data": [...],
    "message": "successfully retrieved all products"
}
```

现在按之前的流程在 LaunchDarkly 里创建功能开关，使用这些值。

- Name – Add field ‘count’ in API response.
- Key – add-field-total
- Flag Variation Type – Boolean
- Variation 1 – True
- Variation 2 – False

创建好该开关后，应导航到面板左侧的 users 标签。这个标签帮你找到在该环境中求值过这些开关的用户。

在打开刚创建的功能开关之前，先说一下每次切换开关时看到的对话框。

Dialog Box

你会注意到变更选项：

- **Schedule**——帮你为任何开关的状态变更设置审批流与计划。该功能属于企业版套餐。在[这里](https://docs.launchdarkly.com/home/feature-workflows/scheduled-changes)了解更多。
- **Targeting**——使用不同的[定向规则](https://docs.launchdarkly.com/home/flags/targeting-users)，可以指定哪个用户应收到哪个变体。

现在我们来看定向，以及如何利用它把特性发布给特定用户。

#### 在 LaunchDarkly 中使用用户定向

要使用定向，进入 *Feature Flag* -> <*Feature Flag Name*> -> *Targeting tab*。

从该页面创建任意用户 <http://localhost:5000/register>，然后在 Feature flag -> Feature Name -> Individual targeting 区块里添加该用户。一个用户放在 `True` 变体，另一个放在 `False` 变体。

现在，在调用 <http://localhost:5000/api/fashion> 之前，你也需要为该用户创建 token。然后用与前面相同的 curl 命令获取商品列表。

用这些命令为两个不同用户发起 API 调用。你会看到 API 返回两种不同的响应结构：一个包含 `count`，另一个不包含——因为你只向其中一个用户发布了该特性，对另一个用户来说仍是原来的行为。

### 用例 #4 关闭注册页

背景：大促期间，新用户会带来巨大流量，有时这种情况难以控制。虽然这对业务是好事（我们获得了新客户），但如此大的负载可能损害那些已付费、期望更好更快服务的老注册用户的体验。

下面是 HM.com 网站进入维护模式的例子。理想情况下这不应该发生在销售高峰期，但有时你需要在促销开始前校准库存，或者只想让已预注册的客户能访问促销。Product Hunt 也类似。

在这种情况下，你只是把注册关闭几分钟，让已注册用户优先。你可能会想：有没有一种控制行为能让新用户在一段时间内无法注册？有的。看下面代码。我创建了一个开关 *disable-registration*，默认值为 false。一旦打开，它会把所有用户重定向回首页并给出提示。

```
@core.route('/register', methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("core.index"))

    if current_app.ldclient.variation('disable-registration',  
                                  current_user.get_ld_user(), False):
        flash("Not accepting new registration, try after sometime")
        return redirect(url_for("core.index"))
    if request.method == "POST":
        user = User(email=request.form["userEmail"])
        if User.query.filter_by( email=request.form["userEmail"]).first() is not None:
            flash("Email is already taken. Please choose another email")
            return redirect(url_for("core.register"))
        if request.form["inputPassword"] != request.form["confirmPassword"]:
            flash("Passwords must match")
            return redirect(url_for("core.register"))

        user.set_password(request.form["inputPassword"])
        db.session.add(user)
        db.session.commit()
        flash("Congratulations, you are now a registered user!")
        login_user(user)

        return redirect(url_for("core.dashboard"))
    return render_template('register.html')
```

按我们之前做过的相同步骤创建功能开关，使用以下值。

- Name – Disable New Registration
- Key – disable-registration
- Flag Variation Type – Boolean
- Variation 1 – True
- Variation 2 – False

一旦打开，注册页就会停止接受任何注册。试着访问 <http://localhost:5000/register>，它应该会把你重定向回首页。

*Disable New Registration 开关已打开。*

*Disable Registration 开关打开后。*

这个 Flask demo 应用里还有许多这样的功能开关可供探索。我在应用仓库的 readme 里列出了这些开关及配置，你可以在运行中看到它们的效果。虽然有几项功能属于企业版套餐，我无法在本文中演示，但你可以从 [LaunchDarkly 文档](https://docs.launchdarkly.com/home/feature-workflows/workflows?q=worklows)清楚了解更多功能。LaunchDarkly 的文档非常详尽且易读。

下图汇总了本文四个用例里，开关值从平台配置到应用进程内求值的路径：

{{< figure src="/images/posts/cncf/289-how-to-implement-feature-flags-using-launchdarkly/01-evaluation-path.svg"
    caption="LaunchDarkly 不在请求链路上做代理：平台只负责下发开关定义与定向规则，真正的求值发生在 Flask 进程内的服务端 SDK 与浏览器里的 JavaScript SDK 中，因此一次 variation() 调用是本地内存读。" >}}

> 💡 **译注**：为什么 LaunchDarkly 要在应用进程内求值，而不是让应用每次请求都去问服务端？因为开关求值处在请求的热路径上——如果每次渲染页面都要一次网络往返，开关本身就会成为延迟源与故障点（本文「应用性能」那条陷阱说的正是这件事）。所以 SDK 用长连接在后台同步一份完整的 flag 规则快照到 `InMemoryFeatureStore`，`variation()` 只在本地对这份快照做匹配，断网时也能继续按最后一次已知规则求值并走 default 值兜底。代价是「开关变更到生效」有一个秒级传播窗口，这也解释了为什么 SDK 要以单例模式常驻。

---

## 总结

- **开关解决的是「时间解耦」**：部署与发布分离后，代码可以随时上线但保持休眠，发布节奏由业务而非流水线决定，长期特性分支也就没必要存在。
- **先想清楚开关的寿命**：短生命周期开关（发布完成即删）与长生命周期开关（运维开关，如日志级别、注册开关）要分开管理，前者缺清理就会变成技术债。
- **延迟与嵌套是主要代价**：每次求值都是一次本地判断，在关键路径上大量嵌套会带来可观开销并让测试路径爆炸；这也是「单一管理面板 + 代码引用」这类治理能力存在的理由。
- **环境隔离要靠 key**：SDK key 对应服务端环境，Client-side ID 对应浏览器端，且开关必须勾选 client-side 可见性，否则前端永远拿到默认值。
- **发布是流程问题，不只是工具问题**：Knight Capital 的 4 亿美元说明，缺少发布控制与回滚手段时，一次部署就能变成不可挽回的事故；功能开关把「回滚」从重新部署降级成一次开关切换。
- **一句话**：功能开关不是免费的灵活性——它用「代码路径数量」换来「发布时间自由度」，付不付这笔账取决于你的团队能不能管住开关的生死。
