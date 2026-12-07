---
id: cpp23.deducing-this
title: 显式对象参数（deducing this）
standard: C++23
kind: language
category: [面向对象, 模板]
difficulty: 3
status: final
tier: B
compilers: {gcc: "14", clang: "18", msvc: "19.32"}
tags: [deducing-this, 显式对象参数, CRTP, 完美转发, 值类别]
alternatives: [CRTP 基类模板, const 与引用限定四重重载, 静态辅助函数模板]
proposal: P0847R7
last_verified: "2026-12-07"
claims:
  - id: c1
    statement: "显式对象参数 (this Self, ...) 可在接口基类中直接推导派生类型，替代 CRTP 的模板基类样板"
    evidence: [ev-mpunits-deducing-this-quantity-spec-001]
  - id: c2
    statement: "显式对象参数 (this Self&& self, ...) 可用单个成员模板统一处理左值与右值对象并保留值类别转发"
    evidence: [ev-stdexec-deducing-this-connect-002]
---

## 解决什么问题

在 C++23 之前，非静态成员函数的隐式对象参数 `this` 无法参与模板实参推导。遇到需要区分 `const` 与非 `const`、左值与右值（`&` / `const&` / `&&` / `const&&`）的访问器或转发接口时，库作者往往要写四份几乎相同的重载；为了在基类中拿到派生类静态类型，又不得不引入 CRTP（`struct Derived : Base<Derived>`）与繁琐的 `static_cast<Derived&>(*this)`。

C++23 通过 P0847R7 允许将成员函数的第一个形参声明为 `this Self&& self` 等**显式对象参数**，使对象本身的类型、cv 限定与值类别直接进入模板推导，把四重重载和 CRTP 样板收敛为单个成员模板。

## 基础用法

把显式对象参数写在参数列表首位并加上 `this` 关键字，函数体内通过形参名（而非隐式 `this`）访问成员；也支持在 lambda 中写出递归调用：

<!-- compile -->

```cpp
#include <iostream>
#include <utility>

struct Box {
  int value;

#if defined(__cpp_explicit_this_parameter) && \
    __cpp_explicit_this_parameter >= 202110L
  template <typename Self>
  auto&& get(this Self&& self) {
    return std::forward<Self>(self).value;
  }
#else
  int& get() & { return value; }
  const int& get() const& { return value; }
  int&& get() && { return std::move(value); }
#endif
};

int main() {
  Box b{42};
  const Box cb{7};
  std::cout << b.get() << ' ' << cb.get() << ' ' << Box{9}.get() << '\n';
}
```

当需要按值传递小型对象（如轻量描述符或 `mp-units` 中的空标签类型）时，可以直接写成 `this Self`，避免额外的引用间接层。

## 真实项目证据

| 项目     | 位置                                                                                                                                                                                                             | 用法                                                           | 为什么典型                                                    |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------- |
| mp-units | [`src/core/include/mp-units/framework/quantity_spec.h#L206-L219`](https://github.com/mpusz/mp-units/blob/27d2def9082ce00d7eb4f75695dbead4a748f23f/src/core/include/mp-units/framework/quantity_spec.h#L206-L219) | 用 `operator[](this Self, U)` 与 `operator()(this Self, ...)`  | 在生产单位库中直接消除 CRTP 模板基类参数与 `static_cast` 样板 |
| stdexec  | [`include/exec/static_thread_pool.hpp#L1295-L1308`](https://github.com/NVIDIA/stdexec/blob/6d7ad689f4d4831c5136e4abe1c601f9a3b64e43/include/exec/static_thread_pool.hpp#L1295-L1308)                             | 用 `connect(this Self&& self, Receiver rcvr)` 转发 sender 成员 | 单份实现同时覆盖左值与右值 sender，避免重复重载               |

两条证据均为 `manual` 级生产路径。当前以 B 级发布，待后续积累更多跨项目实践并补充独立编译示例后可按需升级为 A 级。

## 陷阱与边界

**显式对象成员函数不能同时带 `const` / `&` / `&&` / `static` / `virtual` 限定。** 这些属性改由显式对象形参本身的类型承载；虚函数不支持显式对象参数。

**函数体内不能使用隐式 `this` 或省略成员访问前缀。** 访问成员变量或其他成员函数必须显式写成 `self.member`（配合 `std::forward_like<Self>(self.member)` 或 `std::forward<Self>(self).member` 保留值类别）。

**基类访问 `private` / `protected` 派生类成员仍受访问控制约束。** 不同于传统 CRTP 友元模式，若 `Self` 推导为外部派生类，基类成员函数无法绕过派生类的访问权限。

**取显式对象成员函数的地址得到的是普通函数指针而非成员函数指针。** `&Box::get<Box&>` 的类型为普通函数指针，与依赖 `R (C::*)(Args...)` 的旧回调适配代码不兼容。

## 横向对比

| 方案                  | 消除 const/ref 重复重载 | 消除 CRTP 基类模板 | 支持虚函数 | 主要代价                                        |
| --------------------- | ----------------------- | ------------------ | ---------- | ----------------------------------------------- |
| 显式对象参数（C++23） | 是                      | 是                 | 否         | 需 GCC 14 / Clang 18 / MSVC 19.32；取址语义变化 |
| CRTP 基类模板         | 否                      | 否                 | 可配合     | 基类类型膨胀、需手工 `static_cast`              |
| 四重成员重载          | 否                      | 否                 | 是         | 重复代码多，容易遗漏 `const&&` 或不一致         |

跨标准演进：C++23 通过 P0847R7 引入显式对象参数，并与同标准新增的 `std::forward_like`（P2445R1）配合完成成员完美转发。
