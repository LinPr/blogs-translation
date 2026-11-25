# 时间就是一切：Grafana 3.0 中 Clock Panel 插件的编辑器模式

> 原文标题：Timing is Everything. Editor Mode in Grafana 3.0 for the Clock Panel Plugin
> 原文链接：https://grafana.com/blog/timing-is-everything-editor-mode-in-grafana-3-0-for-the-clock-panel-plugin/
> 发布日期：2016-04-16

---

## 核心要点

- 面板的可配置项就是 `ctrl.panel` 上的字段，用 `_.defaults(this.panel, panelDefaults)` 声明默认值，Grafana 负责把它们序列化进 dashboard JSON。
- 自定义编辑器不需要写持久化逻辑：订阅 `init-edit-mode` 事件、调 `addEditorTab('Options', 'public/plugins/<plugin-id>/editor.html', 2)`，再写一个纯 Angular 模板即可。
- 编辑器表单靠 `ng-model` 双向绑定 `ctrl.panel.*`，`ng-change` 触发 `ctrl.render()` 让改动立刻反映到面板上，`ng-model-onblur` 把写回推迟到失焦。
- 面板默认值**只在面板首次创建时生效**：把默认字号从 60px 改成 50px 只影响新面板，已有面板仍是 60px。
- 每秒刷新用的 `$timeout` 返回的是 promise，必须订阅 `panel-teardown` 事件并调 `$timeout.cancel()`，否则面板销毁后计时器还在跑。
- 进阶功能两项：倒计时（用 `moment.duration` 算当前时间与结束时间的差值）和简单时区（`moment().utcOffset(parseInt(offset, 10))`，注意输入值是字符串）。

## 导读

这是 Clock Panel 插件系列的第二篇，第一篇只做出了一个「能显示时间」的最简面板，问题在于除了作者本人没人能配置它。这篇回答的是「Grafana 3.0 的插件怎么把配置项暴露给用户」：把可配置字段放在 `ctrl.panel` 上，用事件钩子挂一个 Angular 编辑器模板，剩下的保存、加载、重绘全由 Grafana 接管。读完你会拿到一套可复用的编辑器页写法（gf-form 下拉框、输入框、spectrum 取色器），以及两个当时最容易踩的坑——默认值不回填旧面板、`$timeout` 不清理。最后作者顺手加了倒计时和简单时区两个功能，演示了「加一个字段」要同时改哪三处。

---

在[第一部分](/blog/2016/04/08/timing-is-everything.-writing-the-clock-panel-plugin-for-grafana-3.0/)里，我写了一个简单的 Clock 插件。但它太简单了，对大多数人来说并不好用。这篇我会展示如何让这个插件可配置，同时借机讲清楚插件能怎样挂进 Grafana。要让 clock panel 更好用，我们至少应该能：

- 选择 12 小时制或 24 小时制
- 设置背景色
- 设置字号
- 设置日期/时间格式

这之后我们再加一些功能。支持时区和倒计时会是有用的补充。

## 默认值

我们在 controller 的 panel 对象上创建值，就定义了要保存进 Grafana 的字段。对任何面板，你都可以在 Grafana 的设置菜单里选 View JSON 看到这些值。下面是 clock panel JSON 的一段摘录（省略了部分字段），面板数据保存在 `panels` 数组里：

```
{
  "id": 4,
  "title": "Clock",
...
  "rows": [
    {
...
      "panels": [
        {
          "bgColor": "rgb(132, 151, 130)",
          "clockType": "24 hour",
```

在代码里，我们先用一个 JavaScript 对象定义各字段的默认值，然后把它们设置到 panel 对象上：

```
const panelDefaults = {
  clockType: '24 hour',
  fontSize: '60px',
  fontWeight: 'normal',
  bgColor: null
};

constructor($scope, $injector) {
  super($scope, $injector);
  _.defaults(this.panel, panelDefaults);

  this.updateClock();
}
```

上面这段代码调用的 Lodash 函数 `_.defaults`，只在值尚未设置时才写入默认值。

现在我们可以在 controller 或 `module.html` 模板里使用这些字段：

```
<h2 style="font-size: {{ctrl.panel.fontSize}};">{{ctrl.time}}</h2>
```

但如果想让用户能改这些面板值，我们就得在 Grafana 的编辑器里把它们暴露出来。

## 编辑器模式

点击面板上的 Edit 就会进入编辑器模式。我们就是要把选项加在这里，让用户可以自定义 clock panel。每个面板都有一个 general 标签页，用来改标题、宽度等等。我们要在 general 旁边新建一个 clock 专属的编辑器标签页。这个新标签页几乎不用写什么代码：按 Grafana 的约定，我们只需要挂上一个带输入控件的 Angular 模板，剩下的事 Grafana 全包了。它会自动把值保存进 dashboard JSON 并在加载时回填，不需要我们写任何额外代码。

## 使用事件

要加上编辑器标签页，我们得挂进事件模型，在 *init-edit-mode* 事件触发时把标签页加进去。下面这行代码应该加在 `ClockCtrl` 类的构造函数里：

```
this.events.on('init-edit-mode', this.onInitEditMode.bind(this));
```

然后我们需要写一个叫 `onInitEditMode` 的函数。标签页是通过调用 controller 的 `addEditorTab` 函数添加的。这个函数有两个参数：标签页名字，以及新编辑器标签页对应 HTML 模板的路径。路径有时候不太好找——路径名基于 `plugin.json` 文件里指定的 id。在这个例子里，我们的插件 id 是 **grafana-clock-panel**。我们需要新建一个 Angular 模板，命名为 `editor.html`。

```
onInitEditMode() {
  this.addEditorTab('Options', 'public/plugins/grafana-clock-panel/editor.html', 2);
}
```

## 编辑器的 HTML 与 CSS

在 `editor.html` 里，我们改用 Grafana 自己的 CSS 样式，而不是自己的。这里我们并不想做任何自定义，它应该看起来和 Grafana 里其他标签页一致。

我用的是 Grafana 的 [gf-form css class](https://github.com/grafana/grafana/blob/master/public/sass/components/_gf-form.scss)。我有一个 row，里面放几列（遵循 Grafana 3.0 的新风格）。每一列包在这样一个 div 里：

```
<div class="section gf-form-group">
```

然后每一组「标签 + 字段」都包在一个带 `gf-form` class 的 div 里。

```
<div class="gf-form">
  <label class="gf-form-label width-8">Font Size</label>
  <input type="text" class="gf-form-input width-4" ng-model="ctrl.panel.fontSize" ng-change="ctrl.render()" ng-model-onblur>
</div>
```

注意这里有几个 Angular 属性。*ng-model* 会更新面板数据。*ng-change* 会在你改值时重新渲染面板。由于 *ng-model-onblur* 属性，这个改动发生在 onblur 事件上。这意味着编辑时你就能看到改动在面板上的效果。

在编辑器标签页里，12/24 小时制我们用下拉框，字号用输入框，背景色用取色器。

下拉框（select）有自己的 *gf-form-select-wrapper* css class，长这样：

```
<div class="gf-form">
  <label class="gf-form-label width-9">12 or 24 hour</label>
  <div class="gf-form-select-wrapper max-width-9">
    <select class="input-small gf-form-input" ng-model="ctrl.panel.clockType" ng-options="t for t in ['12 hour', '24 hour', 'custom']" ng-change="ctrl.render()"></select>
  </div>
</div>
```

取色器（也叫 spectrum picker）是 Grafana 里已有的组件。背景色我们这样用它：

```
<spectrum-picker class="gf-form-input" ng-model="ctrl.panel.bgColor" ng-change="ctrl.render()" ></spectrum-picker>
```

## 编辑器标签页完成

就这样！做一个自己的编辑器标签页确实非常简单。再强调一遍，这套机制配合得相当整齐：我们在 `ClockCtrl` 的构造函数里声明属性和面板默认值，之后就能在编辑器里改它们。保存改动不需要做任何特殊处理，Grafana 会负责。

有一点要留意：面板默认值只在面板**第一次创建**时用来设置属性初值。面板保存之后，用的就是已保存的值了。所以注意，如果你更新了面板默认值，它们不会自动更新已存在面板里的属性。举例来说，如果我先设默认字号 60px，然后在插件 v2 里改成 50px，已有面板仍然是 60px，只有新面板会拿到新的 50px。

> 💡 **译注**：这是 Grafana 面板模型的一个结构性后果，不是 bug。dashboard JSON 是**唯一事实来源**，面板一旦保存，`panels[].fontSize` 就是一条具体数据；插件的 `panelDefaults` 只是「新建时的初值模板」，运行时并不会和它做合并。所以插件升级想改视觉风格时，正确路径是在 `ctrl.panel` 读取处做兼容（例如「值为 60px 时按新逻辑处理」），或者发布时写一个明确的迁移说明，而不是指望改默认值。与之相对，`_.defaults` 在加载旧 JSON 时确实能补上**新增字段**——这是它唯一的用武之地。

## 清理 $timeout

现在我们知道事件系统了，可以顺手修掉一处潜在的内存泄漏。我们用了 Angular 的 `$timeout`，它是 `setTimeout` 的封装，但与核心 `setTimeout` 不同，它基于 promise。如果不取消它，就可能出问题。我们可以监听 *panel-teardown* 事件并调用 `cancel`，确保这个 timeout promise 被销毁。

在构造函数里监听事件：

```
this.events.on('panel-teardown', this.onPanelTeardown.bind(this));
```

然后在 teardown 时调用 cancel：

```
onPanelTeardown() {
  this.$timeout.cancel(this.nextTickPromise);
}
```

> 💡 **译注**：为什么非要 cancel？Angular 的 `$timeout` 不只是延迟执行，它还会注册进 digest 循环，并在 promise 上挂着作用域。面板被销毁、`$scope` 被 `$destroy` 之后，未取消的 `$timeout` 回调仍在队列里，下一轮 digest 一旦触发，回调里的 `this.panel`、`this.$scope` 虽然还活着（被闭包引用），但已脱离视图——每秒跑一次、每切一次 dashboard 多留一个，这就是典型的「切页面越多越卡」。Grafana 特意提供 `panel-teardown` 事件，就是给插件一个对称的清理点：凡是 `init-edit-mode` / 构造函数里注册的东西，都应该在这里反向注销。

{{< figure src="/images/posts/grafana/024-timing-is-everything-editor-mode-in-grafana-3-0-for-the-clock-panel-plugin/01-panel-data-flow.svg" caption="panel 数据的往返：`ctrl.panel` 是唯一来源，编辑器表单通过 `ng-model` 双向绑定它，Grafana 负责它与 dashboard JSON 之间的序列化，`module.html` 只负责读出来渲染。" >}}

## 自定义完成！

现在我们有了一个功能完整的面板：显示时间，每秒更新一次。你可以自定义它、改颜色和字号，还能在 12 小时制和 24 小时制之间切换。

但我满足了吗？没有！还要更多功能！

## 更多功能 —— 倒计时

给午饭或者新产品发布做倒计时总是很好玩。倒计时和我们的普通时钟很像：它也拿当前时间，与结束时间比较，两者的差值就是倒计时值。

```
const now = moment();
const timeLeft = moment.duration(moment(this.panel.countdownSettings.endCountdownTime).diff(now));
```

如果能定义倒计时结束时显示的文案就更好了。这很容易。我们需要在三个地方加它：先在 `ClockCtrl` 里加一个新的默认字段，然后把字段加到 `editor.html`，最后在 `module.html` 模板里使用这个值。

还有一些文本格式化的代码，如果你感兴趣，可以看 [GitHub 上 `ClockCtrl` 类里的 renderCountdown 函数](https://github.com/grafana/clock-panel/blob/47ba362d8bd3696c93c4ac65ca28b0a9eb26906e/src/clock_ctrl.js#L94-L128)。

现在我们有可用的倒计时了！

## 更多功能 —— 简单时区

接下来是时区。我在一家分布式公司工作，能知道纽约、西雅图、珀斯和夏威夷现在几点会很有用。或者知道 GMT 现在是什么时间（如果你的服务器跑在 GMT/UTC 上）。

这会是一个简单实现：允许用户选择相对 UTC 的偏移量，或者只显示本地时间。记住，输入值保存下来是字符串，必须解析成整数。

```
if (this.panel.offsetFromUtc) {
  now = moment().utcOffset(parseInt(this.panel.offsetFromUtc, 10));
} else {
  now = moment();
}
```

现在我们有了一个可自定义的数字 Clock Panel，能够显示不同时区的时间。

{{< figure src="/images/posts/grafana/024-timing-is-everything-editor-mode-in-grafana-3-0-for-the-clock-panel-plugin/02-panel-lifecycle.svg" caption="插件方法的调用时点：构造函数写默认值并订阅事件，`init-edit-mode` 挂出编辑器页，编辑时重绘，`panel-teardown` 收尾清理。" >}}

## 完成了！

我觉得 Clock panel 目前做到这里就够了，当然我欢迎 Pull Request 和功能请求。你可以在 [GitHub 上找到代码](https://github.com/grafana/clock-panel)，Clock 可以用 Grafana CLI 工具安装到 Grafana 里：

```
grafana-cli plugins install grafana-clock-panel
```

希望这对新的插件作者有帮助，遇到卡住的地方请随时提问。

---

## 总结

- **编辑器页的核心是「绑定而非交付」**：`ctrl.panel.*` + `ng-model` 就是全部约定，Grafana 负责把 panel 对象写进 dashboard JSON 再读回来；插件里不该出现任何保存逻辑。
- **两个事件钩子成对出现**：`init-edit-mode` 里挂标签页，`panel-teardown` 里清资源。忘了后半句，`$timeout` 会在面板销毁后继续每秒跑，切 dashboard 越多越卡。
- **默认值不是配置迁移机制**：`_.defaults` 只补新增字段，已保存的面板用旧值。想改存量面板的视觉，得自己写兼容或迁移。
- **`addEditorTab` 的路径从 `plugin.json` 的 id 推导**：`public/plugins/<plugin-id>/editor.html`，写错就是空白标签页，而且没有明显报错。
- **类型陷阱**：表单里所有值都是字符串，`offsetFromUtc` 要 `parseInt(x, 10)` 再用；倒计时时间点要交给 `moment` 解析。
- 一句话：Grafana 3.0 插件把「配置 UI」变成了模板活，真正需要动脑的只有生命周期和默认值语义。
