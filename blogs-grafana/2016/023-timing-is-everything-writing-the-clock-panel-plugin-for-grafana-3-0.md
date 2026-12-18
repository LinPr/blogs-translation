# 时间就是一切：为 Grafana 3.0 编写 Clock Panel 插件

> 原文标题：Timing is Everything. Writing the Clock Panel Plugin for Grafana 3.0
> 原文链接：https://grafana.com/blog/timing-is-everything-writing-the-clock-panel-plugin-for-grafana-3-0/
> 发布日期：2016-04-09

---

## 核心要点

- Grafana 3.0 引入新插件体系，插件分 Datasource、App、Panel、Dashboard 四类；本文做的是 Panel，且 v1 不做任何配置项，只显示当前时间。
- 一个插件只需要两个文件：`plugin.json`（清单）与 `module.js`（入口），`id` 按 `[github 用户名/组织]-[插件名]-[插件类型]` 命名且必须唯一。
- 改 JavaScript 无需重启 `grafana-server`，只有改 `plugin.json` 才需要；启动扫描时插件会被自动发现并注册。
- SDK 只提供 `PanelCtrl`、`MetricsPanelCtrl`、`QueryCtrl` 三个基类，时钟面板没有指标查询，因此只继承 `PanelCtrl`。
- 构建用 Grunt + Babel 把 ES6 转 ES5，模块还要转成 SystemJS 格式；产物进 `dist/`，Grafana 一旦发现 `dist/` 就忽略 `src/`。
- 发布到 Grafana.net 后即可用 `grafana-cli plugins install grafana-clock-panel` 安装。

## 导读

这篇是 Clock Panel 插件的第一篇连载，表面在造一个钟，实际在回答「2016 年要怎么给 Grafana 3.0 写一个能上架 Grafana.net 的插件」。结论是：插件本质就是磁盘上一个目录，里面放一份 `plugin.json` 清单和一个导出 SDK 基类的 `module.js`，剩下全是打包和样式工作。读完你会拿到一条完整可复现的路径——建目录、写清单、配 Grunt+Babel、继承 `PanelCtrl`、挂模板、导 CSS、发布——也能理解 `dist/` 与 `src/` 的优先级约定为什么会影响你调试时的行为。

---

一直有人[在要求 Grafana 提供 Clock Panel](https://github.com/grafana/grafana/issues/1693)，所以我想不如自己试一把，顺便演示一下怎么为 Grafana 写插件。

Grafana 3.0 引入了新的插件系统架构，这些插件可以通过 [Grafana.net](https://www.grafana.net) 分享给所有人。

#### TL;DR

- 如果你只是想要一个能用的时钟面板，[成品 Clock Panel 插件在这里](https://grafana.net/plugins/grafana-clock-panel)。
- [GitHub 上的当前版本代码在这里](https://github.com/grafana/clock-panel)。

## 引言

Grafana 有四种插件类型：

- Datasource
- App
- Panel
- Dashboard

所有 datasource 和 panel 都是插件，Grafana 自带大量内置插件，也有一些外部插件。想了解它们的更多信息，请看 [Grafana 文档](https://grafana.com/docs/plugins/?pg=timing-is-everything-writing-the-clock-panel-plugin-for-grafana-3-0&plcmt=in-text)。

我这次只聚焦 panel 插件。Grafana 里的 panel 就是数据在 dashboard 上的呈现方式，最主要的 panel 是 graph panel。panel 可以有一个像 Graphite 这样的 datasource 为它提供数据，但也可以没有。时钟面板唯一的输入就是当前时间，这不需要 datasource——用 JavaScript 取日期和时间就够了。

我们从最简单的做起。时钟插件的第一个版本不做任何可配置项，它只显示当前时间。

## 准备 Grafana

你可以用官方优化过的 Grafana 发布包来开发插件，也可以跑一个本地自行构建的 Grafana 开发服务器。这两种方式差别不大，除非你的插件需要引用 Grafana 的样式变量，或者你希望排查插件问题时有更好的异常调用栈。[按这里的说明](https://grafana.com/docs/project/building_from_source/?pg=timing-is-everything-writing-the-clock-panel-plugin-for-grafana-3-0&plcmt=in-text)可以学会怎么构建 Grafana。插件开发的通用说明[在这里](https://github.com/grafana/grafana/blob/master/docs/sources/plugins/development.md)。

## 上手

这话听起来可能有点怪：开发新插件最省事的方式，就是直接在 Grafana 的插件目录里创建它。如果你跑的是本地开发构建的 Grafana，默认插件目录是 `<grafana_repo_dir>/data/plugins`；如果你是用 **.deb** 或 **.rpm** 包安装的 Grafana，默认插件目录则是 `/var/lib/grafana/plugins`。

创建好插件目录和 `plugin.json`（它是什么下面会讲）之后，你需要重启 `grafana-server`，新插件就会被自动发现并注册。但改动 JavaScript 文件时**不需要**重启 `grafana-server`，只有改动插件定义文件（`plugin.json`）时才需要。

你可以克隆一个示例插件作为起点，也可以从零开始写。如果你习惯了 JavaScript 开发、手里有自己的一套工具链，那自己搭是值得的；否则我建议直接克隆一个和你目标插件相似的现成插件。

### 技术选型

Grafana 是用 Angular 构建的，插件也和 Angular 打交道，所以这个选择已经替你做好了。我会用最新的 ES6 语法来写，因此需要 Babel 把它转译成 ES5 的 JavaScript。构建脚本我选 Grunt。

### 五个简单步骤

创建一个简单插件的步骤是：

1. 搭好脚手架文件（大部分和任何 JavaScript 项目一样）
2. 让一个简单的构建脚本跑起来
3. 写一些插件 JavaScript
4. 给插件写样式
5. 发布插件

## 1. 插件脚手架

Grafana 插件有两个必需文件：`plugin.json` 和 `module.js`。

`plugin.json` 的概念和 npm 包的 `package.json` 一样。Grafana 扫描插件目录时找的就是 `plugin.json`。

最重要的字段是前三个，尤其是 `id`。`id` 的约定是 **[github 用户名/组织]-[插件名]-[插件类型]**，并且必须唯一。

最小化的 `plugin.json`：

```
{
  "type": "panel",
  "name": "Clock",
  "id": "grafana-clock-panel",

  "info": {
    "description": "Clock panel for grafana",
    "author": {
      "name": "Raintank Inc.",
      "url": "http://raintank.io"
    },
    "keywords": ["clock", "panel"],
    "version": "1.0.0",
    "updated": "2015-03-24"
  },

  "dependencies": {
    "grafanaVersion": "3.x.x",
    "plugins": [ ]
  }
}
```

`module.js` 是你插件的起点，也是与 Grafana 对接的接口。Grafana SDK 目前还很小，可以在这里找到：

- [Grafana 中的 SDK 文件](https://github.com/grafana/grafana/blob/master/public/app/plugins/sdk.ts)
- [SDK Readme](https://github.com/grafana/grafana/blob/master/public/app/plugins/plugin_api.md)

SDK 里有三个插件类可供使用：`PanelCtrl`、`MetricsPanelCtrl` 和 `QueryCtrl`。在我们的场景里，`module.js` 应该导出其中之一。时钟插件没有任何指标查询，所以只需要继承 `PanelCtrl`。

> 💡 **译注**：`MetricsPanelCtrl` 不是 `PanelCtrl` 的加强版，而是为「有数据序列」的面板准备的：它替你订阅 dashboard 的时间范围与刷新事件，管理 `series` 数据、处理多次查询的合并。时钟面板没有 datapoint，继承它反而会白挂一套「时间范围变了就去查数据」的逻辑，所以这里必须选最轻的 `PanelCtrl`。这也是判断该用哪个基类的实用标准——看面板有没有 datasource。

## 2. 让一个简单的构建脚本跑起来

我先为后面上 Grunt 做准备，所以 `module.js` 放在 `src` 子目录里，稍后还会有一个 `dist` 目录。Grafana 有个约定：如果 `dist` 目录存在，它就加载 `dist` 里的代码，然后忽略 `src` 目录。

### 用 Babel 配置 Grunt

1. 用 `git init` 创建仓库，并创建一个 `.gitignore` 文件。
2. 加一份许可证，我用的是 MIT。
3. 创建一个 [README.md](http://README.md) 文件。
4. 用 `npm init` 创建 `package.json`，这样才能安装 npm 包。
5. 用下面这组 dev 依赖（或差不多的）执行 `npm install`：

   我用到了 Lodash 和 Moment JS。这两个库 Grafana 里已经内置，所以本地构建只需要 `npm install` 一下就行。如果我想用一个 Grafana 没有内置的外部库，那就必须把它加进源码里。我是这样安装的：

   Lodash 是很好用的工具库，Moment js 在格式化日期时间上非常出色——正好是我们需要的！
6. 配置 grunt。我用的是下面这份 Gruntfile。

```
module.exports = function(grunt) {

  require('load-grunt-tasks')(grunt);

  grunt.loadNpmTasks('grunt-execute');
  grunt.loadNpmTasks('grunt-contrib-clean');

  grunt.initConfig({

    clean: ["dist"],

    copy: {
      src_to_dist: {
        cwd: 'src',
        expand: true,
        src: ['**/*', '!**/*.js', '!**/*.scss'],
        dest: 'dist'
      },
      pluginDef: {
        expand: true,
        src: [ 'plugin.json', 'README.md' ],
        dest: 'dist',
      }
    },

    watch: {
      rebuild_all: {
        files: ['src/**/*', 'plugin.json'],
        tasks: ['default'],
        options: {spawn: false}
      },
    },

    babel: {
      options: {
        sourceMap: true,
        presets:  ["es2015"],
        plugins: ['transform-es2015-modules-systemjs', "transform-es2015-for-of"],
      },
      dist: {
        files: [{
          cwd: 'src',
          expand: true,
          src: ['*.js'],
          dest: 'dist',
          ext:'.js'
        }]
      },
    },

  });

  grunt.registerTask('default', ['clean', 'copy:src_to_dist', 'copy:pluginDef', 'babel']);
};
```

如果你不了解 Grunt，可以[在它的官网上](http://gruntjs.com)把它学明白。也欢迎你写自己的 Gulp（或者任何当下流行的）构建脚本。

> 💡 **译注**：`presets: ["es2015"]` 只负责语法降级（箭头函数、`class`、`let/const`），而 `transform-es2015-modules-systemjs` 负责把 `import`/`export` 改写成 SystemJS 的模块格式——这一步不能省。Grafana 3.0 的插件加载器基于 SystemJS，浏览器在那个年代并不支持原生 ES Module，所以插件入口必须是 SystemJS 能识别的 `System.register(...)` 包装，否则面板加载时会报模块解析失败。

下图是这套构建的产物走向：

![Grunt 的默认任务链：清空 dist，拷贝非 JS 资源与 plugin.json，再由 Babel 把 src 下的 ES6 编译进 dist；Grafana 只要看到 dist 就只用 dist。](/images/posts/grafana/023-timing-is-everything-writing-the-clock-panel-plugin-for-grafana-3-0/01-build-pipeline.svg)

## 3. 写一些插件 JavaScript

创建一个 `clock_ctrl.js` 文件，用来放插件的主要代码。这个 ctrl 文件会被 `module.js` 导入，并作为 `PanelCtrl` 导出。`module.js` 非常简单，长这样：

```
import {ClockCtrl} from './clock_ctrl';

export {
  ClockCtrl as PanelCtrl
};
```

在 Clock 控制器里写一点点代码来显示当前时间（日期我们后面再加）。我用 Moment.js 来正确格式化日期。`$timeout` 是 Angular 版的 `setTimeout`，它每秒更新一次视图。

```
import {PanelCtrl} from 'app/plugins/sdk';
import moment from 'moment';

export class ClockCtrl extends PanelCtrl {
  constructor($scope, $injector) {
    super($scope, $injector);
    this.updateClock();
  }

  updateClock() {
    this.time = moment().format('hh:mm:ss');
    this.$timeout(() => { this.updateClock(); }, 1000);
  }
}

ClockCtrl.templateUrl = 'module.html';
```

我使用了一个名为 `module.html` 的模板文件，它是标准的 Angular 模板。在这个阶段它非常简单：

```
<h2>{{ctrl.time}}</h2>
```

这就是[第一次提交](https://github.com/grafana/clock-panel/commit/6a9d0d625e3757582ce30f0b5c7e784a2b0e978b)！一个能用的、虽然非常简陋的 Grafana panel 插件。

跑一下 grunt，把所有东西编译并拷贝到 `dist` 目录，然后刷新 Grafana 并尝试添加一个新 panel。新的 Clock Panel 应该会出现在列表里。

但还没完。它现在看起来很朴素，而且位置偏了。我们得给它写样式。

> 💡 **译注**：这里用 `$timeout` 而不是原生 `setTimeout`，原因不在计时精度，而在 Angular 的 digest 循环。`this.time` 的重新赋值只有在 Angular 感知到「有东西变了」时才会触发视图重绘，而 `$timeout` 会把回调包进 `$apply`，`setTimeout` 不会——换成原生定时器，变量确实每秒在变，`<h2>` 上的时间却会停住不动。这是 AngularJS 时代最常见的「数据变了但界面不刷新」类问题的根源。

## 4. 给插件写样式

给插件写样式有两种方式：

1. 使用 Grafana 自带的 CSS。
2. 引入你自己的 CSS。

我们会引入自己的 CSS。具体怎么做取决于你的野心。如果你不改任何颜色，那普通地 import 一下就行；但如果你想加自己的配色，最好做两个版本，一个给深色主题，一个给浅色主题。可以参考 [worldPing app](https://github.com/raintank/worldping-app/tree/master/src/sass)，它用 Sass 生成了这两套主题。

```
import './css/clock-panel.css!';
```

你可以从 ctrl 对象上拿到面板高度，并在模板里用它设置时钟面板外层 div 的高度：

```
style="height: {{ctrl.height}}px;"
```

到这里，时钟面板插件的第一个版本就完成了，也为后续扩展做好了准备。如果你想贡献代码或做自己的插件，[去 GitHub 看代码](https://github.com/grafana/clock-panel)。

## 5. 发布插件

如果你想把自己的插件分享给别人，可以在 [Grafana.net](http://Grafana.net) 上发布。发布之后，它就可以用 Grafana CLI 工具这样安装：

```
grafana-cli plugins install grafana-clock-panel
```

要发布插件，先在 [Grafana.net](http://Grafana.net) 上注册账号，然后去 Slack 找 Grafana 的开发者，他们会帮你完成最后一步。[发布说明可以在 Grafana.net 上找到](https://grafana.net/getting-started)。

在[下一篇文章](https://grafana.com/blog/2016/04/15/timing-is-everything.-editor-mode-in-grafana-3.0-for-the-clock-panel-plugin/?pg=timing-is-everything-writing-the-clock-panel-plugin-for-grafana-3-0&plcmt=in-text)里，我们会看看怎么让时钟变得可配置。我希望能够选择日期与时间的格式、12/24 小时制、自定义颜色、字号等等。让它做倒计时也应该很容易。

下图把「磁盘上的两个文件」到「dashboard 上的一个 panel」之间的关系串起来：

![Grafana 3.0 的插件发现与加载：plugin.json 负责注册与版本约束，module.js 导出 SDK 基类，最终由 dashboard 把 panel 渲染出来。](/images/posts/grafana/023-timing-is-everything-writing-the-clock-panel-plugin-for-grafana-3-0/02-plugin-architecture.svg)

### 参考资料

我从下面这些插件里找的灵感：

- [Example App](https://github.com/grafana/example-app)
- [Piechart Panel](https://github.com/grafana/piechart-panel)
- [worldPing App](https://github.com/raintank/worldping-app)

---

## 总结

- **插件的最小单位是「目录 + 两个文件」**：`plugin.json` 决定 Grafana 能不能发现你，`module.js` 决定 Grafana 能不能渲染你。除此之外没有 SDK 初始化、没有注册回调，也不需要编译期链接。
- **`dist/` 优先于 `src/`，这是最容易踩的坑**：一旦跑过一次 grunt 生成了 `dist/`，你之后改 `src/` 里的文件而忘了重新构建，Grafana 会一直加载旧的 `dist/`，现象是「代码明明改了却没生效」。调试时先确认 `dist/` 的内容。
- **只有 `plugin.json` 需要重启**：`grafana-server` 在启动时扫描插件目录并注册清单，JS 文件则是运行时按需加载，所以改代码只要刷新浏览器。
- **基类选错会带来无谓复杂度**：没有 datasource 的面板用 `PanelCtrl`，有序列的面板才用 `MetricsPanelCtrl`。判断标准是面板有没有查询。
- **前端完全由 Angular 驱动**：定时刷新、高度、模板都走 Angular 的机制（`$timeout`、`templateUrl`、`{{ctrl.height}}`），用原生 DOM 或 `setTimeout` 的思路会和框架打架。
- 一句话：Grafana 3.0 把「写一个面板」的成本压到了两个文件加一份 Gruntfile，剩下的门槛只有打包和主题适配。
