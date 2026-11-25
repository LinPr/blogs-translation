# 如何动态渲染 Jenkins 构建参数？

> 原文标题：How to render Jenkins build parameters dynamically?
> 原文链接：https://www.cncf.io/blog/2022/04/06/how-to-render-jenkins-build-parameters-dynamically/
> 发布日期：2022-04-06
> 原文作者：Nirav Katarmal

---

## 核心要点

- Jenkins 原生参数在声明式流水线里必须先声明后使用，无法做到「根据上一个参数的选择再决定下一个参数的值」，这是 Active Choices 插件要解决的唯一问题。
- 插件提供三种参数：Active Choices Parameter、Active Choices Reactive Parameter、Active Choices Reactive Reference Parameter，能力依次递进，第三种能直接渲染自定义 HTML 控件。
- 依赖关系靠「脚本里引用另一个参数的变量名」建立：states 参数选中 Gujarat 时，cities 参数的 Groovy 脚本读到的 `states` 就是 `Gujarat`。
- 想让某项默认被选中，在返回值后加 `:selected` 后缀，例如 `"Ahmedabad:selected"`。
- 渲染 HTML 输入控件时 `<input>` 的 `name` 必须固定写 `value`；复选框还要成对给出 `alt` 与 `json` 属性，否则流水线里只能拿到 `true`，无法辨认是哪一项被勾选。
- 插件要求 Jenkins 版本 ≥ 2.204.1；多选类参数在流水线里以逗号分隔字符串的形式出现。

## 导读

这篇来自 InfraCloud 的客座文章解决一个很具体的 Jenkins 痛点：参数值能不能「随着上一次选择而变」。作者先讲清三种 Active Choices 参数的差别，再用两个完整例子走通——第一个按州联动城市、并演示多选和默认选中，第二个渲染 HTML 表格，让每个服务各带一个复选框加一个版本号输入框。读完你能拿到可复制的 Groovy 脚本、必须遵守的 HTML 属性约定，以及那条最容易踩的坑：`name` 属性一旦改掉，流水线里就永远读不到值。

---

不管是声明式还是自由风格（freestyle）的 Jenkins Job，我们经常需要在触发构建时把一些参数传给被执行的代码。Jenkins 通过「参数」支持这个用法：你可以声明参数，并在 Job 里像 Groovy 变量一样使用。但实际情况往往是：一开始你并不知道所有参数长什么样，或者你希望某个参数的取值根据另一个参数的选择结果动态生成。受限于 Jenkins Job 的声明式特性，原生参数做不到这一点。这时 [Active Choices 参数插件](https://plugins.jenkins.io/uno-choice/)就是救星——它能帮我们动态渲染参数，或者动态渲染参数的取值。

Active Choices 插件提供三种参数：

1. Active Choices Parameter
2. Active Choices Reactive Parameter
3. Active Choices Reactive Reference Parameter

下面逐一说明它们各自的作用。

### Active Choices Parameter

- 它用 Groovy 脚本（或来自 Scriptler 目录的脚本）为构建参数动态生成一组候选值。
- 可以渲染成标准下拉列表、复选框组和单选按钮组。
- 可选地显示一个文本框过滤器，帮助用户在候选值中筛选。

### Active Choices Reactive Parameter

- 它能生成的候选值集合与 Active Choices Parameter 相同；在此之上，它还能根据「被它引用的其他构建参数」的选择结果动态更新自己的取值。
- 同样可以渲染成标准下拉列表、复选框组和单选按钮组。
- 同样可选显示文本框过滤器。

### Active Choices Reactive Reference Parameter

- 它具备 Active Choices Reactive Parameter 的全部能力。
- 在此之上，它还能用自定义 HTML 控件（列表、图片、文本框等）增强 Job 的 UI 表单。Groovy 脚本动态生成的 HTML 会被原样渲染到 UI 页面上，我们甚至能给这些 HTML 控件加上 JavaScript 与 CSS 样式。

## Active Choices 的适用场景

### Active Choices Parameter

当候选值需要由某个 API 的返回值动态生成时使用。例如调用一个 API 拿到所有国家的州/省列表，作为 Groovy List 返回，它们就会被渲染成下拉列表。

### Active Choices Reactive Parameter

当候选值既要来自 API 调用，又要叠加其他依赖参数的当前选择时使用。沿用上面的例子：如果想只为已选中的州渲染城市，就用 Active Choices Reactive Parameter，并在脚本里引用 states 参数，这样 cities 参数的 Groovy 脚本里就能拿到 states 的值。

### Active Choices Reactive Reference Parameter

设想一个三层应用的部署流水线，每一层都要部署多个服务。如果希望用户勾选要部署哪些服务、同时为每个服务填写发布版本号，就需要一个额外的控件来询问「你选的这个服务用哪个 tag」。Active Choices Reactive Reference Parameter 可以做到：它允许用 Groovy 脚本动态渲染 HTML 组件，于是可以做出复选框与文本框并排的布局，这在前面两种参数里是做不到的。该用例的详细说明见[原文这一节](https://www.infracloud.io/blogs/render-jenkins-build-parameters-dynamically/#render-html-inputs-control-using-active-choices-reactive-reference-parameter)。

## 前置条件

- 该插件要求 Jenkins 版本 ≥ 2.204.1。
- Jenkins 上已安装 Active Choices Parameter 插件。

### 根据其他构建参数的选择动态渲染取值

这个用例演示如何用 Active Choices Reactive Parameter 渲染一个取值动态变化的下拉框，同时配置 Active Choices Parameter 与 Active Choices Reactive Parameter。

- 先创建一个示例流水线项目。登录 Jenkins，点击 New Item，在下一页给你的流水线起个名字，选择 Pipeline，点击 Ok。
- 在 Job 配置页的 general 标签下，勾选 **This project is parameterized**。

- 点击 Add Parameters 下拉框，从列表中选择 Active Choices Parameter。
- 参数配置面板的字段就这些（原文此处配有截图）。
- 在 Name 字段填写参数名，在 Script 单选按钮中选择 Groovy script，再为参数补一段合适的描述。
- 接下来是 Choice Type 下拉框，有 4 个选项：
  - Single Select：渲染成下拉列表，用户只能选一个值，流水线代码可通过变量名访问该值。
  - Multi Select：渲染成下拉列表，用户可以选多个值。多选时流水线拿到的是逗号分隔的字符串，仍按参数名访问。
  - Radio Buttons：把 Groovy 脚本返回的列表渲染成单选按钮组，只支持单选。
  - Checkboxes：把 Groovy 脚本返回的列表渲染成复选框组，多选时取值为逗号分隔。
- 现在给这个参数添加候选值并观察效果。在 Groovy script 框里写入：`return ["Gujarat", "Maharashtra", "Punjab"]`
- 这会把上述值渲染成一个下拉列表。Fallback script 用于脚本执行出现异常时的兜底。保存 Job，打开 Build with parameters 页面。
- 保存后在 Build With Parameters 页面上就能看到这个下拉框。

接着添加一个 Active Choices Reactive Parameter，让它根据 states 参数的选择更新取值——我们为已经渲染出来的州渲染对应的城市。

- 点击 configure，向下滚动到刚才添加的 states 参数。
- 再次点击 add parameter 下拉框，选择 Active Choices Reactive Parameter。

- 在 Groovy script 框里填入：`if ( states == "Gujarat") { return ["Rajkot", "Ahmedabad", "Jamnagar"] } else if ( states == "Maharashtra") { return ["Mumbai", "Pune", "Nagpur"] } else if (states == "Punjab") { return ["Ludhiana", "Amritsar", "Jalandhar"] }`
- 这里我们引用了 states 参数，并在 Groovy 脚本中使用它的值来渲染该州对应的城市。点击保存，然后点击 Build with parameters。

下图是这三个参数之间的引用关系：

{{< figure src="/images/posts/cncf/204-how-to-render-jenkins-build-parameters-dynamically/01-param-chain.svg"
    caption="Groovy 脚本是唯一的求值入口：states 求值后作为变量暴露给 cities 的脚本，第三个参数再把两个值拼成 HTML 交给页面渲染。" >}}

在 Build with parameters 页面上它大致是这样的：随着 states 下拉框的选择变化，单选按钮组会同步刷新。

默认情况下没有任何单选按钮被选中。如果希望某项默认选中，可以在列表里的值后面加 `:selected`。例如希望 Ahmedabad 默认选中，就写成：

```
if ( states == "Gujarat") {
  return ["Rajkot", "Ahmedabad:selected", "Jamnagar"]
} …
```

### 在流水线中访问参数值

接下来加一段流水线代码，看看这些参数的值是什么。点击 configure，向下滚动到 Pipeline 区域，填入下面的脚本。

```
pipeline {
  agent any

  stages {
	stage('Demo Active Choices Parameter') {
	  steps {
		echo "States Selected ${states}"
		echo "Cities Selected ${cities}"
	  }
	}
  }
}
```

保存配置，点击 Build with parameters，选择州和城市，点击 Build，控制台输出如下：

```
[Pipeline] {
[Pipeline] stage
[Pipeline] { (Demo Active Choices Parameter)
[Pipeline] echo
States Selected Gujarat
[Pipeline] echo
Cities Selected Ahmedabad
[Pipeline] }
[Pipeline] // stage
[Pipeline] }
[Pipeline] // node
[Pipeline] End of Pipeline
Finished: SUCCESS
```

上面的用例里城市用的是单选按钮，现在把它改成复选框，看看多选值如何以逗号分隔的形式传递。进入 configure，向下滚动到 cities 参数，把 Choice Type 改成 Check Boxes，保存后勾选多个城市构建一次，再查看控制台输出。

观察 cities 的 echo，多个城市名以逗号分隔：

```
[Pipeline] Start of Pipeline
[Pipeline] node
Running on Jenkins in /var/lib/jenkins/workspace/tp
[Pipeline] {
[Pipeline] stage
[Pipeline] { (Demo Active Choices Parameter)
[Pipeline] echo
States Selected Gujarat
[Pipeline] echo
Cities Selected Rajkot,Ahmedabad,Jamnagar
[Pipeline] }
[Pipeline] // stage
[Pipeline] }
[Pipeline] // node
[Pipeline] End of Pipeline
Finished: SUCCESS
```

## 用 Active Choices Reactive Reference Parameter 渲染 HTML 输入控件

这次我们写一个示例流水线：为多层应用部署选中的服务，并同时指定每个服务的发布版本号。做法是用 Active Choices Parameter 渲染一个列出各层的下拉框；再根据选中的层渲染服务列表，每个服务旁边有一个复选框和一个文本框（供用户填写该服务的 release tag）。这里的复选框与文本框都用 HTML input 控件渲染。

- 先新建一个 Job。回到 Jenkins 首页，选择 New Item，填写 Job 名称，项目类型选择 Pipeline，点击 Ok。
- 在 Job 配置页的 general 标签下勾选 **This project is parameterized**。

- 添加一个 Active Choices Parameter，用它把应用层渲染成下拉框。在 parameters 区域点击 Add Parameter 下拉框，选择 Active Choices Parameter，按上面提到的字段逐项填好。
- 这个参数负责渲染「层」。接下来需要一个 Active Choices Reactive Reference Parameter，它对 tier 参数的选择作出反应，并渲染出可勾选的服务。
- 点击 Add Parameter 下拉框，选择 Active Choices Reactive Reference Parameter，按同样的字段填好，只把 Choice Type 换成 Formatted HTML。配置方式与上一节的 Active Choices Reactive Parameter 相同，只是 Choice Type 要选 Formatted HTML。

用于动态渲染 HTML 输入控件的 Groovy 脚本：

```
service_tier_map = [
  "web": [
    ["service_name": "user_frontend", "release_tag": "1.0.0" ],
    ["service_name": "admin_frontend", "release_tag": "1.0.2" ],
  ],
  "backend": [
    ["service_name": "admin_service", "release_tag": "2.1.0" ],
    ["service_name": "finance_service", "release_tag": "2.2.0" ],
    ["service_name": "payment_service", "release_tag": "3.2.0" ],
  ],
  "database": [
    ["service_name": "dynamo_db", "release_tag": "5.4.1"],
    ["service_name": "mysql", "release_tag": "3.2.1"],
    ["service_name": "postgresql", "release_tag": "1.2.3"],
  ],
]

html_to_be_rendered = "<table><tr>"
service_list = service_tier_map[tier]
service_list.each { service ->
  html_to_be_rendered = """
    ${html_to_be_rendered}
    <tr>
    <td>
    <input name=\"value\" alt=\"${service.service_name}\" json=\"${service.service_name}\" type=\"checkbox\" class=\" \">
    <label title=\"${service.service_name}\" class=\" \">${service.service_name}</label>
    </td>
    <td>
    <input type=\"text\" class=\" \" name=\"value\" value=\"${service.release_tag}\"> </br>
    </td>
    </tr>
"""
}

html_to_be_rendered = "${html_to_be_rendered}</tr></table>"

return html_to_be_rendered
```

看看这些 HTML 输入是怎么渲染的。必须非常小心 HTML 控件的写法与语法：一旦改动它周边的某些配置，流水线代码就再也拿不到该控件的值。

### 文本框 HTML 输入怎么渲染

文本框控件可以用下面的写法，部分取值按你的用例替换：

```
<input type="text" class=" " name="value" value="any-value">
```

注意这个标签的 name 属性：不能改，必须与这里写的完全一致。改了之后，流水线代码里就取不到这个文本框的值。

### 复选框 HTML 输入怎么渲染

复选框控件可以用下面的写法，部分取值按你的用例替换：

```
<input name="value" alt="checkbox-name" json="checkbox-name" type="checkbox" class=" ">
```

和文本框一样，name 必须是 `value`。`alt` 与 `json` 属性是可选的，但由于我们的用例里有多个复选框，必须靠它们区分到底是哪一个被勾选。如果不传 `alt` 与 `json`，流水线里复选框的值只会是 `true`；传了之后，值就是你写进 `alt` 与 `json` 的那个字符串。

注意：流水线代码里只能看到被勾选的复选框，未勾选的会被 Jenkins 忽略。另外，同一个复选框的 `alt` 与 `json` 取值必须相同。

保存配置，打开 Build with Parameter 页面，就能看到每个服务一行的复选框加文本框。

### 读取参数值的流水线代码

加一段流水线代码，看看取值实际长什么样。打开 configure Job 页面，滚动到底部，把下面的脚本填入 pipeline 代码框。

```
pipeline {
  agent any

  stages {
    stage('Demo Active Choices Parameter') {
      steps {
        echo "Tier Selected ${tier}"
        echo "Services Selected ${services}"
      }
    }
  }
}
```

保存 Job，点击 Build with parameters 运行，选择要部署的层与服务，点击 Build。下面是我用一组参数运行后的输出。

Console Output：

```
[Pipeline] {
[Pipeline] stage
[Pipeline] { (Demo Active Choices Parameter)
[Pipeline] echo
Tier Selected backend
[Pipeline] echo
Services Selected admin_service,2.1.0,2.2.0,payment_service,2.3.0,
[Pipeline] }
[Pipeline] // stage
[Pipeline] }
[Pipeline] // node
[Pipeline] End of Pipeline
Finished: SUCCESS
```

来解读一下输出：tier 的 echo 很直接，就是你在 Build with parameters 页面上选的那个层。

第二个 echo 打印的 services 参数，是我们渲染出的 HTML 控件以逗号分隔的取值。因为我们在复选框的 `alt` 与 `json` 字段里填了 `service_name`，所以勾选了哪些复选框，输出里就会出现对应的名字。如果在渲染复选框 HTML 时不给 `alt` 与 `json`，看到的就是文本 `selected`，永远无法判断勾的是哪一项。

文本框则打印输入框里的值。这些值的输出顺序，与 Groovy 脚本渲染控件的顺序一致。按逗号切分这个字符串，就能逐个部署服务了。

> 💡 **译注**：这里的顺序敏感性是「用字符串传结构」的必然代价——插件并不传回结构化的键值对，而是把所有 input 的 `name=value` 收集成一个扁平列表，由 Jenkins 按出现顺序拼接成逗号分隔字符串。所以 `alt`/`json` 填服务名、文本框填版本号，本质上是在人为给扁平列表打标签，解析时必须严格按「名字、版本、名字、版本……」的节奏切分；一旦某个服务的文本框为空，序列就会错位，这也是为什么示例输出末尾会留下一个多余的逗号。

## 结语

Jenkins 声明式流水线让为各类系统搭建 CI/CD 变得轻松，但当我们想动态渲染参数时，这种声明式特性又变成了头疼的事：所有参数都得在运行流水线前先声明好，而上文的用例里我们恰恰不知道到底需要哪些参数。

Active Choices 插件用 Groovy 与 HTML 代码动态渲染参数值、甚至动态生成参数本身，正好解决这个问题。它的使用非常简单，只需要 Groovy 与 HTML 的基础知识就够。

就聊到这里 🙂 希望这篇文章对你有帮助。欢迎在 [LinkedIn](https://www.linkedin.com/in/nirav-katarmal/) 上交流你的想法与经验。

## 总结

- **问题的本质是求值时机**：Jenkins 原生参数在渲染表单前就已经定型，而 Active Choices 把「算值」推迟到页面加载时由 Groovy 执行，才有了联动；理解这一点比记住三个参数类型更重要。
- **三个类型按「依赖」和「渲染形态」两维选型**：只需要脚本产出候选值 → Active Choices Parameter；候选值还要看别的参数 → Reactive；要自定义控件布局 → Reactive Reference。
- **`name="value"` 是不能碰的契约**，`alt`/`json` 决定复选框回传的是名字还是 `true`，两者必须同值。这是全文最容易出错、也最难从现象反查的地方。
- **多选结果是逗号分隔字符串**，不是数组；解析时依赖渲染顺序，空值会让序列错位，实际落地时应在 Groovy 侧保证每项都有值，或在流水线侧改用固定长度分组来切分。
- **适用边界**：适合内部工具链的参数联动与轻量表单；如果参数组合复杂到需要校验、级联校验和多步表单，就应当把交互前移到独立的自助平台，而不是继续在 Jenkins 表单里堆 HTML。
