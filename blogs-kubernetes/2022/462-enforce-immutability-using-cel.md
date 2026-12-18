# 用 CEL 转换规则强制 CRD 不可变性

> 原文标题：Enforce CRD Immutability with CEL Transition Rules
> 原文链接：https://kubernetes.io/blog/2022/09/29/enforce-immutability-using-cel/
> 发布日期：2022-09-29
> 原文作者：Alexander Zielenski (Google)

---

## 核心要点

- Kubernetes 1.25 起 CEL 校验规则为 Beta，CRD 作者可以在不写任何代码的前提下，直接在 manifest 里表达字段不可变、列表只增、map 键不可删等常见模式。
- 最常用的 `self == oldSelf` 一行即可让字段"设置后不可变"；配合 `!has(oldSelf.field) || has(self.field)` 还能禁止事后删除字段。
- 规则的作用位置（type-scoped 与 field-scoped）决定语义：类型级规则管"字段还在不在"，字段级规则管"值变没变"，两者需要配合使用。
- append-only 列表用 `oldSelf.all(x, x in self)`；append-only 键的 map 用 `oldSelf.all(key, key in self && self[key] == oldSelf[key])`。
- 为了通过 CEL 成本预算，含 string 或数组/映射的规则必须显式声明 `MaxLength`、`MaxItems`、`MaxProperties`，否则规则会被拒绝。

## 导读

内置类型里那些"字段一旦设置就不能改"的约束，过去在 CRD 上只能靠写一个 validating admission webhook 来实现——为了一个字段不可变而去运维一整个服务。1.25 把 CEL 校验规则推到 Beta 后，这些模式可以几行 kubebuilder 注释解决。这篇文章的定位是教程：从搭一个 Go 项目开始，逐步实现「首次写入后不可变」「创建时固定」「append-only 列表」「键不可增删的 map」四种模式，每种都给 kubebuilder 注释、生成后的 OpenAPI schema、以及真实的 `kubectl apply` 输出。

---

不可变字段在 Kubernetes 的内置类型里有几处。例如，你无法更改对象的 `.metadata.name`。某些对象还有这样的字段：对既有对象的修改受到约束，例如 Deployment 的 `.spec.selector`。

除了简单的不可变性，还有其他常见的设计模式，比如只追加（append-only）的列表，或者值可变但键不可变的 map。

直到最近，为 CustomResourceDefinition 限制字段可变性的最佳做法一直是创建一个校验用的 [admission webhook](https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/#what-are-admission-webhooks)：这意味着为了"让一个字段不可变"这个常见需求，要付出相当多的复杂度。

自 Kubernetes 1.25 起进入 Beta 的 CEL 校验规则，让 CRD 作者可以用一门表达力丰富的语言 [CEL](https://github.com/google/cel-spec) 在其字段上表达校验约束。本文探讨如何用校验规则，把几种常见的不可变模式直接实现在 CRD 的 manifest 里。

## 校验规则基础

Kubernetes 对 CEL 校验规则的新支持，让 CRD 作者无需编写任何代码，就能为其资源添加复杂的准入逻辑！

例如，一条把 CRD 的 `maximumSize` 字段约束为大于 `minimumSize` 的 CEL 规则，可能长这样：

```
rule: |
    self.maximumSize > self.minimumSize
message: 'Maximum size must be greater than minimum size.'
```

`rule` 字段包含一个用 CEL 编写的表达式。`self` 是 CEL 中的特殊关键字，指代"类型中包含该规则的那个对象"。

`message` 字段是一条错误消息，每当这条特定规则不被满足时，它会被发送给 Kubernetes 客户端。

本文后半部分的"不可变"模式都依赖一个对应关键字 `oldSelf`——它指代同一个对象在本次写入之前的已存状态。下图示意这类规则在准入流程中的求值位置：

![转换规则在 oldSelf 与 self 同时存在时才求值：写前状态与提交对象一起进入 CEL 求值，不满足时把规则里定义的 message 返回给客户端。](/images/posts/kubernetes/462-enforce-immutability-using-cel/01-transition-rule.svg)

> 💡 **译注**：为什么"新旧对象同时存在"这个前提值得单独拎出来？因为 CRD 的创建请求里没有 `oldSelf`——此时任何引用 `oldSelf` 的规则都不会求值。这带来一个反直觉的后果：把字段设为"创建后不可变"必须用必填 + `self == oldSelf` 的组合（创建时靠 `required` 拦），而不是只写一条引用 `oldSelf` 的规则，否则第一次创建就能绕过校验。同理，可选字段的"首次写入后不可变"要靠两条规则叠起来：类型级规则防删除，字段级规则防改值。

关于使用 CEL 的校验规则的能力与限制，更多细节请参阅[校验规则](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-rules)。[CEL 规范](https://github.com/google/cel-spec)也是了解该语言本身的好参考。

## 用 CEL 校验规则实现不可变模式

本节用 [kubebuilder marker 注释](https://book.kubebuilder.io/reference/markers/crd.html)形式的校验规则，实现 Kubernetes CustomResourceDefinition 中几种常见的不可变用例。文中也会给出这些 marker 注释生成的 OpenAPI，这样即使你是手写 CRD manifest，也能跟上。

## 项目配置

要用 kubebuilder 注释来写 CEL 规则，你首先需要搭好一个 Golang 项目结构，在其中用 Go 定义 CRD。

如果你不使用 kubebuilder，或者只关心最终生成的 OpenAPI 扩展，可以跳过这一步。

先从一个如下所示的 Go module 文件夹结构开始。如果你已经搭好了自己的项目，可以按自己的喜好调整本教程：

```
graph LR
    . --> generate.go
    . --> pkg --> apis --> stable.example.com --> v1
    v1 --> doc.go
    v1 --> types.go
    . --> tools.go
```

这是 Kubernetes 项目定义新 API 资源时使用的典型文件夹结构。

`doc.go` 包含包级元数据，例如 group 与 version：

```
// +groupName=stable.example.com
// +versionName=v1
package v1
```

`types.go` 包含 stable.example.com/v1 中的所有类型定义：

```
package v1

import (
   metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
)

// An empty CRD as an example of defining a type using controller tools
// +kubebuilder:storageversion
// +kubebuilder:subresource:status
type TestCRD struct {
   metav1.TypeMeta   `json:",inline"`
   metav1.ObjectMeta `json:"metadata,omitempty"`

   Spec   TestCRDSpec   `json:"spec,omitempty"`
   Status TestCRDStatus `json:"status,omitempty"`
}

type TestCRDStatus struct {}
type TestCRDSpec struct {
   // You will fill this in as you go along
}
```

`tools.go` 包含对 [controller-gen](https://book.kubebuilder.io/reference/generating-crd.html#generating-crds) 的依赖，它将被用来生成 CRD 定义：

```
//go:build tools

package celimmutabilitytutorial

// Force direct dependency on code-generator so that it may be executed with go run
import (
   _ "sigs.k8s.io/controller-tools/cmd/controller-gen"
)
```

最后，`generate.go` 包含一个 `go:generate` 指令，用来调用 `controller-gen`。`controller-gen` 会解析我们的 `types.go`，并把生成的 CRD yaml 文件输出到 `crd` 文件夹：

```
package celimmutabilitytutorial

//go:generate go run sigs.k8s.io/controller-tools/cmd/controller-gen crd paths=./pkg/apis/... output:dir=./crds
```

现在你或许想为我们的定义添加依赖，并测试代码生成：

```
cd cel-immutability-tutorial
go mod init <your-org>/<your-module-name>
go mod tidy
go generate ./...
```

执行完这些命令，你就完成了基本的项目结构。你的文件夹树应当如下所示：

```
graph LR
    . --> crds --> stable.example.com_testcrds.yaml
    . --> generate.go
    . --> go.mod
    . --> go.sum
    . --> pkg --> apis --> stable.example.com --> v1
    v1 --> doc.go
    v1 --> types.go
    . --> tools.go
```

示例 CRD 的 manifest 现在位于 `crds/stable.example.com_testcrds.yaml`。

## 首次写入后不可变

一种常见的不可变设计模式是：字段一旦第一次被设置，就变为不可变。下面这个例子会在字段首次初始化之后再发生变化时抛出校验错误。

```
// +kubebuilder:validation:XValidation:rule="!has(oldSelf.value) || has(self.value)", message="Value is required once set"
type ImmutableSinceFirstWrite struct {
   metav1.TypeMeta   `json:",inline"`
   metav1.ObjectMeta `json:"metadata,omitempty"`

   // +kubebuilder:validation:Optional
   // +kubebuilder:validation:XValidation:rule="self == oldSelf",message="Value is immutable"
   // +kubebuilder:validation:MaxLength=512
   Value string `json:"value"`
}
```

注释里的 `+kubebuilder` 指令告诉 controller-gen 如何标注生成的 OpenAPI。`XValidation` 规则会让这条规则出现在 `x-kubernetes-validations` OpenAPI 扩展中。Kubernetes 随后会遵循 OpenAPI 规范来强制执行我们的约束。

要强制一个字段在首次写入后不可变，你需要应用以下约束：

1. 字段必须允许初始时不设置：`+kubebuilder:validation:Optional`
2. 一旦设置，字段必须不允许被删除：`!has(oldSelf.value) | has(self.value)`（类型级规则）
3. 一旦设置，字段必须不允许改变值：`self == oldSelf`（字段级规则）

同时注意额外的指令 `+kubebuilder:validation:MaxLength`。CEL 要求所有字符串都附带最大长度，以便它估算规则的计算开销。开销过高的规则会被拒绝。关于 CEL 成本预算的更多信息，请参阅另一篇教程。

### 使用示例

生成并安装该 CRD 应当成功：

```
# Ensure the CRD yaml is generated by controller-gen
go generate ./...
kubectl apply -f crds/stable.example.com_immutablesincefirstwrites.yaml
```

```
customresourcedefinition.apiextensions.k8s.io/immutablesincefirstwrites.stable.example.com created
```

创建一个不带 `value` 的初始空对象是允许的，因为 `value` 是 `optional`：

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: ImmutableSinceFirstWrite
metadata:
  name: test1
EOF
```

```
immutablesincefirstwrite.stable.example.com/test1 created
```

对 `value` 的首次修改会成功：

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: ImmutableSinceFirstWrite
metadata:
  name: test1
value: Hello, world!
EOF
```

```
immutablesincefirstwrite.stable.example.com/test1 configured
```

尝试修改 `value` 会被字段级校验规则阻止。注意展示给用户的错误消息来自校验规则。

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: ImmutableSinceFirstWrite
metadata:
  name: test1
value: Hello, new world!
EOF
```

```
The ImmutableSinceFirstWrite "test1" is invalid: value: Invalid value: "string": Value is immutable
```

尝试彻底删除 `value` 字段会被类型上的另一条校验规则阻止。错误消息同样来自规则本身。

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: ImmutableSinceFirstWrite
metadata:
  name: test1
EOF
```

```
The ImmutableSinceFirstWrite "test1" is invalid: <nil>: Invalid value: "object": Value is required once set
```

### 生成的 schema

注意在生成的 schema 中有两处独立的规则位置。一处直接挂在属性 `immutable_since_first_write` 上，另一处规则则关联到 CRD 类型本身。

```
openAPIV3Schema:
  properties:
    value:
      maxLength: 512
      type: string
      x-kubernetes-validations:
      - message: Value is immutable
        rule: self == oldSelf
  type: object
  x-kubernetes-validations:
  - message: Value is required once set
    rule: '!has(oldSelf.value) || has(self.value)'
```

## 对象创建时即不可变

"创建时即不可变"的字段实现方式与上一个例子类似。区别在于该字段被标记为必填，因此类型级规则不再需要。

```
type ImmutableSinceCreation struct {
   metav1.TypeMeta   `json:",inline"`
   metav1.ObjectMeta `json:"metadata,omitempty"`

   // +kubebuilder:validation:Required
   // +kubebuilder:validation:XValidation:rule="self == oldSelf",message="Value is immutable"
   // +kubebuilder:validation:MaxLength=512
   Value string `json:"value"`
}
```

该字段在对象创建时是必填的，此后不允许被修改。我们的 CEL 校验规则就是 `self == oldSelf`。

### 使用示例

生成并安装该 CRD 应当成功：

```
# Ensure the CRD yaml is generated by controller-gen
go generate ./...
kubectl apply -f crds/stable.example.com_immutablesincecreations.yaml
```

```
customresourcedefinition.apiextensions.k8s.io/immutablesincecreations.stable.example.com created
```

提交一个缺少必填字段的对象应当失败：

```
kubectl apply -f - <<EOF
apiVersion: stable.example.com/v1
kind: ImmutableSinceCreation
metadata:
  name: test1
EOF
```

```
The ImmutableSinceCreation "test1" is invalid:
* value: Required value
* <nil>: Invalid value: "null": some validation rules were not checked because the object was invalid; correct the existing errors to complete validation
```

现在字段已加上，操作被允许：

```
kubectl apply -f - <<EOF
apiVersion: stable.example.com/v1
kind: ImmutableSinceCreation
metadata:
  name: test1
value: Hello, world!
EOF
```

```
immutablesincecreation.stable.example.com/test1 created
```

如果你尝试修改 `value`，操作会因 CRD 中的校验规则被阻止。注意错误消息与校验规则中定义的完全一致。

```
kubectl apply -f - <<EOF
apiVersion: stable.example.com/v1
kind: ImmutableSinceCreation
metadata:
  name: test1
value: Hello, new world!
EOF
```

```
The ImmutableSinceCreation "test1" is invalid: value: Invalid value: "string": Value is immutable
```

另外，如果你在添加 `value` 之后尝试彻底删除它，也会如预期地看到错误：

```
kubectl apply -f - <<EOF
apiVersion: stable.example.com/v1
kind: ImmutableSinceCreation
metadata:
  name: test1
EOF
```

```
The ImmutableSinceCreation "test1" is invalid:
* value: Required value
* <nil>: Invalid value: "null": some validation rules were not checked because the object was invalid; correct the existing errors to complete validation
```

### 生成的 schema

```
openAPIV3Schema:
  properties:
    value:
      maxLength: 512
      type: string
      x-kubernetes-validations:
      - message: Value is immutable
        rule: self == oldSelf
  required:
  - value
  type: object
```

## 只追加、不可删除的容器列表

以 Pod 上的 ephemeral containers 为例，Kubernetes 强制要求列表中的元素不可变、且不能被移除。下面的例子展示了如何用 CEL 达到同样的行为。

```
// +kubebuilder:validation:XValidation:rule="!has(oldSelf.value) || has(self.value)", message="Value is required once set"
type AppendOnlyList struct {
   metav1.TypeMeta   `json:",inline"`
   metav1.ObjectMeta `json:"metadata,omitempty"`

   // +kubebuilder:validation:Optional
   // +kubebuilder:validation:MaxItems=100
   // +kubebuilder:validation:XValidation:rule="oldSelf.all(x, x in self)",message="Values may only be added"
   Values []v1.EphemeralContainer `json:"value"`
}
```

1. 一旦设置，字段必须不能被删除：`!has(oldSelf.value) || has(self.value)`（类型级）
2. 一旦添加了某个值，它就不会被移除：`oldSelf.all(x, x in self)`（字段级）
3. 值可以初始未设置：`+kubebuilder:validation:Optional`

注意，出于成本预算的考虑，`MaxItems` 也是必须指定的。

### 使用示例

生成并安装该 CRD 应当成功：

```
# Ensure the CRD yaml is generated by controller-gen
go generate ./...
kubectl apply -f crds/stable.example.com_appendonlylists.yaml
```

```
customresourcedefinition.apiextensions.k8s.io/appendonlylists.stable.example.com created
```

创建一个内含单个元素的初始列表应当顺利成功：

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: AppendOnlyList
metadata:
  name: testlist
value:
  - name: container1
    image: nginx/nginx
EOF
```

```
appendonlylist.stable.example.com/testlist created
```

向列表中添加元素也应当如预期般顺利：

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: AppendOnlyList
metadata:
  name: testlist
value:
  - name: container1
    image: nginx/nginx
  - name: container2
    image: mongodb/mongodb
EOF
```

```
appendonlylist.stable.example.com/testlist configured
```

但如果你现在尝试移除一个元素，就会触发来自校验规则的错误：

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: AppendOnlyList
metadata:
  name: testlist
value:
  - name: container1
    image: nginx/nginx
EOF
```

```
The AppendOnlyList "testlist" is invalid: value: Invalid value: "array": Values may only be added
```

此外，一旦该字段被设置，尝试删除它也会被类型级校验规则拒绝：

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: AppendOnlyList
metadata:
  name: testlist
EOF
```

```
The AppendOnlyList "testlist" is invalid: <nil>: Invalid value: "object": Value is required once set
```

### 生成的 schema

```
openAPIV3Schema:
  properties:
    value:
      items: ...
      maxItems: 100
      type: array
      x-kubernetes-validations:
      - message: Values may only be added
        rule: oldSelf.all(x, x in self)
  type: object
  x-kubernetes-validations:
  - message: Value is required once set
    rule: '!has(oldSelf.value) || has(self.value)'
```

## 键只增、值不可变的 map

```
// A map which does not allow keys to be removed or their values changed once set. New keys may be added, however.
// +kubebuilder:validation:XValidation:rule="!has(oldSelf.values) || has(self.values)", message="Value is required once set"
type MapAppendOnlyKeys struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`

	// +kubebuilder:validation:Optional
	// +kubebuilder:validation:MaxProperties=10
	// +kubebuilder:validation:XValidation:rule="oldSelf.all(key, key in self && self[key] == oldSelf[key])",message="Keys may not be removed and their values must stay the same"
	Values map[string]string `json:"values,omitempty"`
}
```

1. 一旦设置，字段必须不能被删除：`!has(oldSelf.values) || has(self.values)`（类型级）
2. 一旦添加了某个键，它不会被移除，其值也不会被修改：`oldSelf.all(key, key in self && self[key] == oldSelf[key])`（字段级）
3. 值可以初始未设置：`+kubebuilder:validation:Optional`

### 使用示例

生成并安装该 CRD 应当成功：

```
# Ensure the CRD yaml is generated by controller-gen
go generate ./...
kubectl apply -f crds/stable.example.com_mapappendonlykeys.yaml
```

```
customresourcedefinition.apiextensions.k8s.io/mapappendonlykeys.stable.example.com created
```

创建一个 `values` 里含单个键的初始对象应当被允许：

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: MapAppendOnlyKeys
metadata:
  name: testmap
values:
    key1: value1
EOF
```

```
mapappendonlykeys.stable.example.com/testmap created
```

向 map 中添加新键也应当被允许：

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: MapAppendOnlyKeys
metadata:
  name: testmap
values:
    key1: value1
    key2: value2
EOF
```

```
mapappendonlykeys.stable.example.com/testmap configured
```

但如果某个键被移除，就应当返回来自校验规则的错误消息：

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: MapAppendOnlyKeys
metadata:
  name: testmap
values:
    key1: value1
EOF
```

```
The MapAppendOnlyKeys "testmap" is invalid: values: Invalid value: "object": Keys may not be removed and their values must stay the same
```

如果整个字段被移除，另一条校验规则会被触发，操作被阻止。注意展示给用户的是校验规则里的错误消息。

```
kubectl apply -f - <<EOF
---
apiVersion: stable.example.com/v1
kind: MapAppendOnlyKeys
metadata:
  name: testmap
EOF
```

```
The MapAppendOnlyKeys "testmap" is invalid: <nil>: Invalid value: "object": Value is required once set
```

### 生成的 schema

```
openAPIV3Schema:
  description: A map which does not allow keys to be removed or their values
    changed once set. New keys may be added, however.
  properties:
    values:
      additionalProperties:
        type: string
      maxProperties: 10
      type: object
      x-kubernetes-validations:
      - message: Keys may not be removed and their values must stay the same
        rule: oldSelf.all(key, key in self && self[key] == oldSelf[key])
  type: object
  x-kubernetes-validations:
  - message: Value is required once set
    rule: '!has(oldSelf.values) || has(self.values)'
```

## 更进一步

上面的例子展示了如何把 CEL 规则加到 kubebuilder 类型上。如果你手写 CRD manifest，同样的规则也可以直接加到 OpenAPI 里。

对原生类型来说，用 kube-openapi 的 [`+validations`](https://github.com/kubernetes/kube-openapi/blob/923526ac052c59656d41710b45bbcb03748aa9d6/pkg/generators/extension.go#L69) marker 可以达到同样的行为。

CEL 在 Kubernetes 校验规则中的用法远比本文展示的更为强大。更多信息请参阅 Kubernetes 文档中的[校验规则](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/#validation-rules)，以及 [CRD Validation Rules Beta](https://kubernetes.io/blog/2022/09/23/crd-validation-rules-beta/) 这篇博客。

---

## 总结

- **收益**：四类不可变模式——首次写入后不可变、创建时固定、只增列表、键不可删的 map——都能用几行 kubebuilder 注释或 OpenAPI 扩展表达，不必写 webhook。
- **两条规则配合**：类型级规则（挂在 CRD 类型上）管"字段能不能被整体删掉"，字段级规则（挂在属性上）管"值能不能变"；漏掉任一条都会留下绕过路径。
- **必填与可选的差异**：必填字段只需 `self == oldSelf`（创建时由 `required` 兜底）；可选字段要额外用 `!has(oldSelf.x) || has(self.x)` 防止事后删除。
- **成本预算的硬要求**：字符串必须写 `MaxLength`，数组必须写 `MaxItems`，map 必须写 `MaxProperties`，否则规则可能因估算成本过高被拒。
- **适用边界**：这些规则作用于写入路径上的准入校验，不提供迁移；给已有 CRD 加不可变规则时，存量对象不会被回溯校验，但下一次写入就会开始比较。
