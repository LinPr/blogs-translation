# 在本地编辑基于 Git 的 Grafana 仪表盘

> 原文标题：Edit your Git-based Grafana dashboards locally
> 原文链接：https://grafana.com/blog/edit-your-git-based-grafana-dashboards-locally/
> 发布日期：2024-10-30

---


## 核心要点

- 这会（默认）在 <http://localhost:8080 启动一个 Web 服务器
- （要跟随本文的步骤，你需要 Grizzly 0.4.6 或更高版本
- 然后访问 Grizzly 服务器 <http://localhost:8080，选择我们的仪表盘
- 在某些系统上，第一条命令可能需要写成 python3 -m venv .，它会在当前目录创建一个 Python 虚拟环境
- 它帮我们在仪表盘发布之前先做评审

## 导读

Grafana 已成长为最出色的仪表盘工具之一，拥有大量功能来支撑各种规模的组织。然而总有一天，你会发现仪表盘太多了。（全文分 2 个小节展开。）

---

作为软件工程师，你可能会想：「为什么我不能像对待代码那样对待仪表盘？」也就是说，你知道如何把代码放进版本控制（比如 Git），你知道如何与同事分享和评审代码（比如 pull request），你也知道如何构建自动化部署流水线来发布代码（也就是 CI/CD）。有了这些，我们获得了规模、获得了历史，所有代码在部署前都经过评审。那么为什么不能用同样的方式对待你的 Grafana 实例呢？

实际上，你可以。

你可以用 IDE 把仪表盘当作 JSON 来编辑，或者用 [Grafonnet](https://grafana.github.io/grafonnet/index.html)（Jsonnet）以及 [Grafana Foundation SDK](https://github.com/grafana/grafana-foundation-sdk)（Go、TypeScript、Python、Java、PHP）这类工具来生成它们。然后你可以用 Grafana Terraform provider、Grizzly，以及面向 Kubernetes 的 Grafana Operator 这类工具，把它们发布到你的 Grafana 实例。

但当你做好（或更新了）仪表盘，怎么确认它按预期工作？你的同事又要怎么确认它能按预期工作，从而完成评审？本文聚焦于一个工具，它帮我们在仪表盘发布之前先做评审。这能帮你节省时间，更早、更省力地闭合评审反馈回路，获得更好的整体体验。

## 如何在发布前评审仪表盘

[Grizzly](https://grafana.github.io/grizzly/) 是一个面向 Grafana 的命令行工具，它新增了 `serve` 功能，可用于在 Grafana Cloud 实例（或其他任何 Grafana 实例）中验证（甚至编辑！）我们的仪表盘。

### 配置 Grizzly

首先，我们通过指向某个 Grafana 实例来配置 Grizzly。（要跟随本文的步骤，你需要 Grizzly 0.4.6 或更高版本。）

出于这个目的，我建议用开发用的 Grafana 实例——里面有有意义的数据，但不用于生产。要让这套流程工作，数据源的 UID 必须与生产实例上的一致。

```
grr config create-context dev
grr config set grafana.url https://mystack.grafana.net  ← or my dev instance URL
grr config set grafana.token  ← get this from my Grafana instance
```

现在我的实例已经可以干活了。

> #### Grafana 数据源的要求
>
> 如果你想用与最终部署目标不同的 Grafana 实例来编辑，就需要处理好数据源 UID——它在两个 Grafana 实例上必须一致。
>
> 要做到这点，你需要通过 API 创建数据源——例如用 Grizzly 或 Terraform。你不必替换已有的数据源。你也可以额外添加指向同一后端的数据源，所以对已有仪表盘来说这并不构成问题。

### 用 Grafana 和 Grizzly 编辑「离线」仪表盘

接下来看看如何在本地编辑仪表盘，或者按我喜欢的说法——「离线」编辑。假设我们有一个仪表盘文件，以 JSON 形式存放在 Git 仓库里。我们在本地有一份 checkout，想对它做点改动，但某些改动靠编辑 JSON 文件真的很难（甚至不可能）完成。

这时我们可以借助 Grizzly。我们来创建一个仪表盘文件，名为 `my-dashboard.json`：

```
{
	"graphTooltip": 1,
	"panels": [
		{
			"datasource": {
				"type": "datasource",
				"uid": "-- Mixed --"
			},
			"fieldConfig": {
				"defaults": {
					"unit": "reqps"
				}
			},
			"gridPos": {
				"h": 8,
				"w": 24
			},
			"id": 1,
			"pluginVersion": "v11.0.0",
			"targets": [
				{
					"datasource": {
						"type": "datasource",
						"uid": "grafana"
					},
					"queryType": "randomWalk"
				}
			],
			"title": "Requests / sec",
			"type": "timeseries"
		}
	],
	"schemaVersion": 39,
	"title": "Example dashboard",
	"uid": "example-dashboard"
}
```

然后我们可以这样评审并编辑这个仪表盘：

```
grr serve my-dashboard.json
```

这会（默认）在 <http://localhost:8080> 启动一个 Web 服务器。在浏览器里访问该 URL，Grizzly serve UI 中会显示我们仪表盘的名字。点击仪表盘链接，我们就能在配置好的 Grafana 实例中看到这个仪表盘。

> **注意：** 这个仪表盘**并不**存在于我们的 Grafana 实例中。Grizzly 在客户端运行，拦截发往 Grafana 的请求，并从磁盘读取你的仪表盘 JSON。

接下来，对仪表盘做一处改动，然后点 **Save**。同样，仪表盘不会存在于 Grafana 中；保存操作会更新磁盘上的文件。

### 用 Grafana 和 Grizzly 评审「生成的」仪表盘

到目前为止，我们看到的是把 Grizzly 与 Grafana 结合使用，来编辑仪表盘并保存到本地磁盘。那如果我们想评审生成的仪表盘呢？

> #### 什么是「生成的」仪表盘？
>
> 如果仪表盘被表示为 JSON，那就意味着我们可以用代码来生成这份 JSON。不过这份 JSON 的结构很复杂，让这件事更困难。好在各类语言都有相应库可以大幅简化这件事，包括在你惯用的 IDE 里获得代码补全。

好在 Grizzly 支持「生成的」仪表盘。当我们打算直接修改文件——而不是在 UI 中改仪表盘——我们希望告诉 Grizzly 监视文件系统的变化，用 `-w` 开关。有时我们想告诉 Grizzly 监视某个目录下的文件，Grizzly 也能做到。之后，只要在浏览器里重新加载仪表盘，就能看到改动。

Grizzly 直接支持 Jsonnet。对其他语言，我们的代码需要把仪表盘输出到 `stdout`——可以是单个仪表盘 JSON，也可以是仪表盘 JSON 的数组。然后我们可以在调用 Grizzly 时引用执行代码的命令。（下面我们会为每种语言给出示例。）

接下来看看如何用受支持的语言编写仪表盘代码并预览仪表盘。

**依赖：**[go-jsonnet](https://github.com/google/go-jsonnet)/[jsonnet-bundler](https://github.com/jsonnet-bundler/jsonnet-bundler)

首先我们要安装 Grafonnet：

```
jb init
jb install github.com/grafana/grafonnet/gen/grafonnet-latest@main
```

然后创建包含这段代码的 `main.jsonnet`：

```
local g = import 'github.com/grafana/grafonnet/gen/grafonnet-latest/main.libsonnet';
g.dashboard.new('Example dashboard')
+ g.dashboard.withUid('example-dashboard')
+ g.dashboard.withDescription('Example Dashboard for Grizzly')
+ g.dashboard.graphTooltip.withSharedCrosshair()
+ g.dashboard.withPanels([
g.panel.timeSeries.new('Requests / sec')
+ g.panel.timeSeries.queryOptions.withTargets([
    g.query.testData.withQueryType('randomWalk')
    + g.query.testData.withDatasource()
])
+ g.panel.timeSeries.standardOptions.withUnit('reqps')
+ g.panel.timeSeries.gridPos.withW(24)
+ g.panel.timeSeries.gridPos.withH(8),
])
```

要用 Grizzly 预览这个仪表盘，我们可以运行：

```
grr serve -w main.jsonnet
```

然后访问 Grizzly 服务器 <http://localhost:8080>，选择我们的仪表盘。现在当你修改 `main.jsonnet`（例如改仪表盘标题）并保存后，重新加载仪表盘，就能在 Grafana 实例里看到改动。

试试看：编辑 `main.jsonnet`（例如改 `new()` 调用里的标题），保存后重新加载仪表盘，就能在 Grafana 实例里看到改动。

**依赖：** Yarn/NodeJS/NPX

首先，我们必须安装 TypeScript 与 Grafana Foundation SDK：

```
yarn add --dev typescript ts-node @types/node
yarn add '@grafana/grafana-foundation-sdk@~11.2.0-cogv0.0.x.1728036865'
```

然后创建一个简单的 `tsconfig.json`：

```
{
	"compilerOptions": {
		"moduleResolution": "Node16",
		"module": "node16",
		"lib": ["ES2022"]
	}
}
```

接着我们编写 TypeScript 仪表盘代码，存为 `main.ts`：

```
import * as dashboard from "@grafana/grafana-foundation-sdk/dashboard";
import * as testdata from "@grafana/grafana-foundation-sdk/testdata";
import { PanelBuilder as TimeseriesBuilder } from "@grafana/grafana-foundation-sdk/timeseries";

function makeDashboard() {
	let builder = new dashboard.DashboardBuilder("Example dashboard")
		.uid("example-dashboard")
		.description("Example Dashboard for Grizzly")
		.tooltip(dashboard.DashboardCursorSync.Crosshair)
		.withPanel(
			new TimeseriesBuilder()
				.title("Requests / sec")
				.unit("reqps")
				.withTarget(
					new testdata.DataqueryBuilder()
						.queryType("randomWalk")
						.datasource({ uid: "grafana", type: "grafana" })
				)
				.span(24)
				.height(8)
		);
	const dash = JSON.stringify(builder.build(), null, 2);
	return dash;
}

console.log(makeDashboard());
```

现在假设我们用 `npx ts-node main.ts` 运行代码。然后我们可以告诉 Grizzly 监视 `main.ts` 文件的改动，并执行我们的 `npx` 命令来重新生成仪表盘：

```
grr serve -w -S 'npx ts-node main.ts' main.ts
```

然后访问 Grizzly 服务器 <http://localhost:8080>，选择我们的仪表盘。现在当你修改 `main.ts`（例如改仪表盘标题）并保存后，重新加载仪表盘，就能在 Grafana 实例里看到改动。

**依赖：** Golang

首先，我们必须安装 Grafana Foundation SDK：

```
go mod init example
go get github.com/grafana/grafana-foundation-sdk/go@v11.2.x+cog-v0.0.x
```

接着我们编写 Golang 仪表盘代码，存为 `main.go`：

```
package main

import (
  "encoding/json"
  "fmt"

  "github.com/grafana/grafana-foundation-sdk/go/cog"
  "github.com/grafana/grafana-foundation-sdk/go/dashboard"
  "github.com/grafana/grafana-foundation-sdk/go/testdata"
  "github.com/grafana/grafana-foundation-sdk/go/timeseries"
)

func grafanaDatasourceRef() dashboard.DataSourceRef {
  return dashboard.DataSourceRef{
    Uid:  cog.ToPtr("grafana"),
    Type: cog.ToPtr("grafana"),
  }
}

func makeDashboard() string {
  builder := dashboard.NewDashboardBuilder("Example dashboard").
    Uid("example-dashboard").
    Description("Example Dashboard for Grizzly").
    Tooltip(dashboard.DashboardCursorSyncCrosshair).
    WithPanel(
      timeseries.NewPanelBuilder().
        Title("Requests / sec").
        Unit("reqps").
        WithTarget(
          testdata.NewDataqueryBuilder().
            QueryType("randomWalk").
            Datasource(grafanaDatasourceRef()),
        ).
        Span(24).
        Height(8),
    )

  dashboard, err := builder.Build()
  if err != nil {
    panic(err)
  }

  dashboardJson, err := json.MarshalIndent(dashboard, "", "  ")
  if err != nil {
    panic(err)
  }

  return string(dashboardJson)
}

func main() {
  fmt.Println(makeDashboard())
}
```

现在我们可以告诉 Grizzly 监视 `main.go` 文件的改动，并执行我们的代码来重新生成仪表盘：

```
grr serve -w -S 'go run main.go' main.go
```

然后访问 Grizzly 服务器 <http://localhost:8080>，选择我们的仪表盘。现在当你修改 `main.go`（例如改仪表盘标题）并保存后，重新加载仪表盘，就能在 Grafana 实例里看到改动。

**依赖：** Python 3.11+、Python venv

首先，我们必须安装 Grafana Foundation SDK：

```
python -m venv .
bin/pip install 'grafana_foundation_sdk==1728036865!11.2.0'
```

在某些系统上，第一条命令可能需要写成 `python3 -m venv .`，它会在当前目录创建一个 Python 虚拟环境。

接着我们编写 Python 仪表盘代码，存为 `main.py`：

```
from grafana_foundation_sdk.builders import dashboard, testdata, timeseries
from grafana_foundation_sdk.models.dashboard import DataSourceRef, DashboardCursorSync, DashboardLinkType
from grafana_foundation_sdk.cog.encoder import JSONEncoder

def make_dashboard():
  builder = (
    dashboard.Dashboard('Example dashboard')
    .uid('example-dashboard')
    .description('Example Dashboard for Grizzly')
    .tooltip(DashboardCursorSync.CROSSHAIR)
    .with_panel(
      timeseries.Panel()
      .title('Requests / sec')
      .unit("reqps")
      .with_target(
        testdata.Dataquery().query_type('randomWalk')
        .datasource(DataSourceRef(uid="grafana", type_val="grafana"))
    )
    .span(24)
    .height(8)
    )
  )

  dash = JSONEncoder(sort_keys=True, indent=2).encode(builder.build())
  return dash

print(make_dashboard())
```

现在我们可以告诉 Grizzly 监视 `main.py` 文件的改动，并执行我们的代码来重新生成仪表盘：

```
grr serve -w -S 'bin/python main.py' main.py
```

然后访问 Grizzly 服务器 `http://localhost:8080`，选择我们的仪表盘。现在当你修改 `main.py`（例如改仪表盘标题）并保存后，重新加载仪表盘，就能在 Grafana 实例里看到改动。

**依赖：** Java 17+、Maven

首先，我们需要为 Maven 创建一个 `pom.xml`：

```
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>

    <groupId>example</groupId>
    <artifactId>java</artifactId>
    <version>1.0-SNAPSHOT</version>

    <properties>
        <maven.compiler.source>17</maven.compiler.source>
        <maven.compiler.target>17</maven.compiler.target>
    </properties>

    <dependencies>
        <dependency>
            <groupId>com.grafana</groupId>
            <artifactId>grafana-foundation-sdk</artifactId>
            <version>11.2.0-1728036865</version>
        </dependency>
    </dependencies>

</project>
```

然后我们可以安装 Grafana Foundation SDK：

```
 mvn install
```

依赖下载完成后，我们编写 Java 仪表盘代码，存为 `src/main/java/example/App.java`：

```
package example;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.grafana.foundation.dashboard.Dashboard;
import com.grafana.foundation.dashboard.DashboardCursorSync;
import com.grafana.foundation.dashboard.DataSourceRef;
import com.grafana.foundation.testdata.Dataquery;
import com.grafana.foundation.timeseries.PanelBuilder;

public class App {

  public static void main(String[] args) {
    DataSourceRef ref = new DataSourceRef();
    ref.type = "grafana";
    ref.uid = "grafana";

    Dashboard dashboard = new Dashboard.Builder("Example Dashboard").
        uid("example-dashboard").
        description("Example Dashboard for Grizzly").
        tooltip(DashboardCursorSync.CROSSHAIR).
        withPanel(
            new PanelBuilder().
                title("Requests / sec").
                unit("reqps").
                span(24).
                height(8).
                withTarget(
                    new Dataquery.Builder().
                        datasource(ref).
                        queryType("randomWalk")
                )
         ).build();

    try {
        System.out.println(dashboard.toJSON());
    } catch (JsonProcessingException e) {
        e.printStackTrace();
    }
  }
}
```

现在我们可以告诉 Grizzly 监视 `src` 目录的改动，并执行我们的代码来重新生成仪表盘：

```
grr serve -w -S 'mvn exec:java -q -Dexec.mainClass="example.App"' src
```

然后访问 Grizzly 服务器 <http://localhost:8080>，选择我们的仪表盘。现在当你修改 `App.java`（例如改仪表盘标题）并保存后，重新加载仪表盘，就能在 Grafana 实例里看到改动。

**依赖：** PHP CLI、Composer

首先，我们必须安装 Grafana Foundation SDK：

```
 composer require grafana/foundation-sdk:dev-v11.2.x+cog-v0.0.x
```

接着我们编写 PHP 仪表盘代码，存为 `main.php`：

```
<?php

require_once(__DIR__ . "/vendor/autoload.php");

use Grafana\Foundation\Dashboard\DataSourceRef;
use Grafana\Foundation\Dashboard\DashboardBuilder;
use Grafana\Foundation\Dashboard\DashboardCursorSync;
use Grafana\Foundation\Testdata;
use Grafana\Foundation\Timeseries;

function makeDashboard(): string {
  $builder = (new DashboardBuilder(title: 'Example Dashboard'))
      ->uid('example-dashboard')
      ->description('Example Dashboard for Grizzly')
      ->tooltip(DashboardCursorSync::crosshair())
      ->withPanel(
          (new Timeseries\PanelBuilder())
          ->title('Requests / sec')
          ->unit('reqps')
          ->withTarget(
              (new Testdata\DataqueryBuilder())
              ->queryType('randomWalk')
              ->datasource((new DataSourceRef('grafana', 'grafana')))
          )
          ->span(24)
          ->height(8)
    );

    $json = $builder->build();
    return json_encode($json, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES).PHP_EOL;
}

echo makeDashboard();
```

现在我们可以告诉 Grizzly 监视 `main.php` 文件的改动，并执行我们的代码来重新生成仪表盘：

```
grr serve -w -S 'php main.php' main.php
```

然后访问 Grizzly 服务器 <http://localhost:8080>，选择我们的仪表盘。现在当你修改 `main.php`（例如改仪表盘标题）并保存后，重新加载仪表盘，就能在 Grafana 实例里看到改动。

下图示意 Grizzly `serve` 的请求拦截机制：

```
   ┌──────────────────────────────┐
   │ 浏览器（开发者）              │
   └──────────────┬───────────────┘
                  │ GET /d/example-dashboard
                  ▼
   ┌──────────────────────────────────────────────┐
   │ grr serve 本地代理（localhost:8080）          │
   │  1. 拦截对 Grafana 的请求                     │
   │  2. 从磁盘读 my-dashboard.json                │
   │     （或执行 -S 命令、由 SDK 生成 JSON）      │
   └──────────────┬───────────────────────────────┘
                  │ 把这份 JSON「注入」响应
                  ▼
   ┌──────────────────────────────┐
   │ Grafana 实例（dev）           │
   │  只负责渲染 + 提供数据源       │
   │  磁盘上的仪表盘并不存在其中    │
   └──────────────┬───────────────┘
                  │ 点 Save 时反向写回
                  ▼
   ┌──────────────────────────────┐
   │ Git 仓库里的 dashboard 文件    │
   └──────────────────────────────┘
```

## 看看 Grizzly serve 实际运行

想更仔细地看上面这些步骤，请看下面的视频。视频里我用静态文件和 Grafonnet 演示了 Grizzly serve 功能，但同样的基本原理适用于我们上面讨论的任何语言。

如果你有任何问题或想进一步讨论，请联系 [Grafana 社区 Slack](https://slack.grafana.com/?pg=edit-your-git-based-grafana-dashboards-locally&plcmt=in-text) 里的 `#dashboards-as-code` 频道。

*高级软件工程师 Selene Pinillos 对本文有贡献。*

> 💡 **译注**：这套流程解决的是一个很具体的痛点——「仪表盘即代码」在评审环节的断点。JSON diff 几乎无法评审（一个面板挪个位置就产生几十行变更），而 Grizzly `serve` 让评审者看到的是「渲染后的真实仪表盘」，改完点保存又回到文件。真正让它在生产可用的前提是文中的那条要求：dev 与 prod 的数据源 UID 必须一致，否则同一份 JSON 在两个实例里会指向不存在的数据源。这也是为什么实践里通常用 Terraform 或 Grizzly 本身来创建数据源——只有代码创建的东西，UID 才可复现。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等的最简单方式，也与 Grizzly 的 serve 功能配合得很好。我们有一个慷慨的永久免费层，以及适配各种用例的套餐。* *[现在免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 这会（默认）在 <http://localhost:8080 启动一个 Web 服务器
- （要跟随本文的步骤，你需要 Grizzly 0.4.6 或更高版本
- 然后访问 Grizzly 服务器 <http://localhost:8080，选择我们的仪表盘

**行文脉络**

- 如何在发布前评审仪表盘
- 看看 Grizzly serve 实际运行

*（本段由正文结构与核心要点自动整理。）*
