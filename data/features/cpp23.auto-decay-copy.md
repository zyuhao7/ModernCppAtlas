---
id: cpp23.auto-decay-copy
title: auto(x) 与 auto{x} 衰变拷贝
standard: C++23
kind: language
category: [类型推导, 值语义]
difficulty: 3
status: final
tier: B
compilers: {gcc: "12", clang: "15", msvc: "19.50"}
tags: [auto(x), 衰变拷贝, decay-copy, 值类别, 去引用]
alternatives: [std::decay_t 配合 static_cast, std::remove_cvref_t 显式转换, 临时对象绑定再拷贝]
proposal: P0849R8
last_verified: "2026-12-07"
claims:
  - id: c1
    statement: "auto(x) 在表达式中产生按值衰变拷贝，把 const 引用实参转换为去引用去 const 的独立对象"
    evidence: [ev-stdexec-auto-decay-copy-004]
  - id: c2
    statement: "在需要去 const 类型计算的宏中可用 decltype(auto(expr)) 取代手写 remove_const_t<decltype(expr)>，旧编译器保留回退分支"
    evidence: [ev-mpunits-auto-decay-copy-005]
---

## 解决什么问题

泛型代码在需要“按值拷贝一份实参、丢掉引用和 cv 限定”时，通常要写 `std::decay_t<T>(expr)`，或用 `auto tmp = expr;` 引入一个额外变量。前者在模板里要区分类型与表达式形式，后者无法直接出现在表达式位置。

C++23 的 P0849R8 引入 `auto(x)` 与 `auto{x}`：它们接受任意表达式，按 `auto` 的推导规则产生一个 prvalue 副本，等价于一次按值衰变拷贝。这使得转发包装、`decay-copy` 工具宏和无求值上下文的类型计算都能用同一语法表达。

## 基础用法

`auto(x)` 与 `auto{x}` 都返回衰变后的 prvalue；区别在于后者禁止窄化转换：

<!-- compile -->

```cpp
#include <iostream>
#include <type_traits>
#include <utility>

int main() {
#if defined(__cpp_auto_cast) && __cpp_auto_cast >= 202110L
  int value = 42;
  const int& cref = value;

  auto copy = auto(cref);              // int，去引用去 const
  auto moved = auto(std::move(value)); // int，仍是副本

  static_assert(std::is_same_v<decltype(copy), int>);
  static_assert(std::is_same_v<decltype(moved), int>);

  std::cout << copy << ' ' << moved << '\n';
#else
  std::cout << "auto(x) 不可用\n";
#endif
}
```

它常出现在需要先复制、再转移所有权的转发接口里，例如 `auto(self)` 把 sender 或可调用对象拷贝进闭包。

## 真实项目证据

| 项目     | 位置                                                                                                                                                                                   | 用法                                                         | 为什么典型                                                     |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------ | -------------------------------------------------------------- |
| stdexec  | [`include/stdexec/__detail/__utility.hpp#L250-L256`](https://github.com/NVIDIA/stdexec/blob/6d7ad689f4d4831c5136e4abe1c601f9a3b64e43/include/stdexec/__detail/__utility.hpp#L250-L256) | `STDEXEC_DECAY_COPY(...)` 在支持时展开为 `auto(__VA_ARGS__)` | 转发路径需要在表达式中产生按值副本，特性宏同时保留旧标准回退   |
| mp-units | [`src/core/include/mp-units/bits/hacks.h#L81-L88`](https://github.com/mpusz/mp-units/blob/27d2def9082ce00d7eb4f75695dbead4a748f23f/src/core/include/mp-units/bits/hacks.h#L81-L88)     | `MP_UNITS_NONCONST_TYPE(expr)` 展开为 `decltype(auto(expr))` | 无求值上下文中直接得到去 const 类型，避免手写 `remove_const_t` |

两条证据均为 `manual` 级生产头文件，展示了表达式位置与无求值上下文两种用法。当前以 B 级发布。

## 陷阱与边界

**`auto(x)` 是拷贝，不是引用。** 对大型对象可能在热路径产生预期外的复制；需要引用语义时仍应显式写 `decltype(auto)` 或引用类型。

**`auto{x}` 采用列表初始化语义。** 发生窄化时会编译失败，例如 `auto{1.5}` 或把 `long long` 收窄到 `int`；需要宽松转换时用 `auto(x)`。

**CWG 2387 修正影响旧编译器。** `auto(x)` 的衰变规则在标准定稿前后有缺陷修正，GCC 13 及更早版本对某些引用类型的推导可能不同，库代码常以 `__cpp_auto_cast` 分支保留回退实现。

**不是 `std::move` 的替代。** `auto(std::move(x))` 得到的是副本，原对象不会被移动；若要转移资源，应对目标容器或构造参数使用 `std::move`。

## 横向对比

| 方案                                 | 可出现在表达式位置 | 自动去引用/去 cv | 旧标准可用 | 主要代价                          |
| ------------------------------------ | ------------------ | ---------------- | ---------- | --------------------------------- |
| `auto(x)`（C++23）                   | 是                 | 是               | 否         | 需 GCC 12 / Clang 15 / MSVC 19.50 |
| `std::decay_t<T>(expr)`              | 是                 | 是               | 是         | 需显式写出类型，模板中较繁琐      |
| `static_cast<std::decay_t<T>>(expr)` | 是                 | 是               | 是         | 更冗长                            |
| `auto tmp = expr;`                   | 否                 | 是               | 是         | 额外语句，作用域与名称管理负担    |

跨标准演进：C++23 引入 `auto(x)` / `auto{x}` 衰变拷贝；它与 C++11 的 `std::decay`、C++20 的 `std::remove_cvref_t` 目标一致，但把“拷贝一份衰变值”直接放进表达式中。
