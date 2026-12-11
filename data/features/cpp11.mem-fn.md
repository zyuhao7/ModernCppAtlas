---
id: cpp11.mem-fn
title: std::mem_fn 统一调用成员指针
standard: C++11
kind: library
category: [泛型编程, 函数式]
difficulty: 2
status: final
tier: B
compilers: {gcc: "4.4", clang: "3.1", msvc: "16.0"}
tags: [mem_fn, 成员函数指针, INVOKE, 反射]
alternatives: [lambda 包装, std::bind, std::invoke, 直接调用成员函数]
proposal: N1432
last_verified: "2026-12-11"
---

## 解决什么问题

成员函数指针不能像普通函数指针那样直接调用：必须写 `(obj.*pmf)(args...)`，对象是指针时写 `(ptr->*pmf)(args...)`，对象是 `std::reference_wrapper` 时还要先取出引用。泛型代码如果保存“某个成员”并在之后用不同类型或值类别的对象调用，就得为每种形态写重载。

C++11 之前的 `std::mem_fun` / `std::mem_fun_ref` 只处理无参成员函数，`std::bind1st` 也只能绑定一个固定实参。`std::mem_fn` 把这些情况统一成一个可调用对象：调用时按 `INVOKE` 规则接受对象引用、对象指针或 `std::reference_wrapper`，成员函数与数据成员都支持，实参数量与类型由成员指针自动推导。标准提案为 N1432。

## 基础用法

`std::mem_fn` 定义在 `<functional>`，接收成员指针并返回可调用包装器。

<!-- compile -->

```cpp
#include <functional>
#include <iostream>
#include <memory>
#include <string>

struct Widget {
  std::string name;
  int size() const { return static_cast<int>(name.size()); }
  void rename(const std::string& next) { name = next; }
};

int main() {
  Widget widget{"atlas"};
  auto size_of = std::mem_fn(&Widget::size);
  auto rename = std::mem_fn(&Widget::rename);
  auto data = std::mem_fn(&Widget::name);

  std::cout << size_of(widget) << ' ' << size_of(&widget) << ' '
            << size_of(std::ref(widget)) << '\n';

  rename(widget, "modern");
  std::cout << widget.name << ' ' << size_of(widget) << '\n';
  std::cout << data(widget) << '\n';
}
```

输出：

```text
5 5 5
modern 6
modern
```

同一个 `size_of` 可以接受对象、对象指针与 `std::reference_wrapper`；`data` 包装数据成员，调用后得到成员的引用，可以读取也可以赋值。

## 真实项目证据

| 项目  | 位置                                                                                                                                                                               | 用法                                                                       | 为什么典型                                                 |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Glaze | [`include/glaze/api/impl.hpp#L124-L130`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/api/impl.hpp#L124-L130)                 | 运行时反射按返回值类别分支，统一用 `std::mem_fn(val)` 调用成员             | 成员指针来自运行时表，调用点无法写死成员名或对象形态       |
| Glaze | [`include/glaze/util/type_traits.hpp#L254-L262`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/util/type_traits.hpp#L254-L262) | 用 `std::invoke_result_t<decltype(std::mem_fn(MemPtr)), ...>` 推导返回类型 | 编译期元编程复用同一套 `INVOKE` 规则，避免手写成员指针特化 |

两条证据均为 `manual` 级生产路径，覆盖运行时反射调用与编译期返回类型推导。当前以 B 级发布。

## 陷阱与边界

**成员指针为空时调用是未定义行为。** `mem_fn` 只保存指针，不做空检查；`nullptr` 成员函数指针的调用结果由实现决定，通常直接崩溃。

**重载成员函数需要显式选择。** `&Widget::size` 在有重载时无法推导目标类型，必须先 `static_cast<int (Widget::*)() const>(&Widget::size)` 再交给 `mem_fn`。

**智能指针不会自动解引用。** `INVOKE` 规则接受对象引用、对象指针与 `std::reference_wrapper`；`std::unique_ptr<Widget>` / `std::shared_ptr<Widget>` 不能直接作为对象实参，需要先 `*ptr` 或 `ptr.get()`。

**返回类型由成员决定。** 包装数据成员返回引用，包装成员函数返回其声明返回类型；不要在 `auto` 后面假设一定得到值类型。

**生命周期仍由调用方负责。** 包装器只持有成员指针，不延长对象生命周期；对象销毁后调用包装器与直接调用悬垂指针等价。

**可调用对象的精确类型未指定。** 不要把 `std::mem_fn` 的返回类型写进接口签名；需要固定类型时用 `std::function` 或 lambda 包一层。

## 横向对比

| 方案                           | 支持数据成员 | 支持多种对象形态 | 编译期开销 | 主要代价                               |
| ------------------------------ | ------------ | ---------------- | ---------- | -------------------------------------- |
| `std::mem_fn(&T::member)`      | 是           | 是               | 低         | 调用点无法内联时可能有间接调用开销     |
| lambda `[&](T& t, ...)`        | 手动实现     | 手动实现         | 低         | 需要为每种形态重复写代码               |
| `std::bind(&T::member, ...)`   | 是           | 是               | 中         | 绑定语法复杂，占位符与求值时机容易出错 |
| `std::invoke(&T::member, obj)` | 是           | 是               | 低         | 必须当场给出对象，不能先保存可调用对象 |
| 直接 `(obj.*pmf)(...)`         | 是           | 否               | 最低       | 泛型代码需为引用、指针、包装器分别分支 |

跨标准演进：C++11 引入变参 `std::mem_fn` 与统一 `INVOKE` 规则；C++17 增加 `std::invoke` 与 `std::invoke_result`，把同一套规则暴露为独立工具；C++20 的 `std::invocable` 概念让约束写法更直接。`mem_fn` 仍然适合“先保存成员、稍后调用”的场景。
