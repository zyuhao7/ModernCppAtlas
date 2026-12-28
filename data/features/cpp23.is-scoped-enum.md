---
id: cpp23.is-scoped-enum
title: std::is_scoped_enum 判断作用域枚举
standard: C++23
kind: library
category: [类型系统, 类型工具]
difficulty: 2
status: final
tier: B
compilers: {gcc: "11", clang: "12", msvc: "19.30"}
tags: [is_scoped_enum, 枚举, 类型特征, 作用域枚举, 模板约束]
alternatives: [手写 is_convertible 到 int 的特化, std::is_enum 配合转换性判断, if constexpr 探测]
proposal: P1048R1
last_verified: "2026-12-28"
claims:
  - id: c1
    statement: "可用 std::is_scoped_enum_v 区分作用域与非作用域枚举，并分别在 requires 约束中启用对应重载"
    evidence: [ev-glaze-is-scoped-enum-scoped-001, ev-glaze-is-scoped-enum-unscoped-002]
---

## 解决什么问题

C++11 的 `enum class`（作用域枚举）不能隐式转换为整数，而传统 `enum`（非作用域枚举）可以。类型特征库早就有 `std::is_enum`，但它无法区分两者；泛型代码若要根据枚举是否带作用域选择不同实现，只能手写 `std::is_convertible_v<E, int>` 之类的技巧，既绕又容易在底层类型或重载场景下出错。

C++23 通过 P1048R1 增加 `std::is_scoped_enum` 与变量模板 `std::is_scoped_enum_v`：对带作用域枚举返回 `true`，对非作用域枚举与非枚举类型返回 `false`。它常与 `requires` 或 `if constexpr` 配合，为两类枚举提供不同处理路径。

## 基础用法

`std::is_scoped_enum_v` 定义在 `<type_traits>`，结果是编译期布尔常量：

<!-- compile -->

```cpp
#include <cstdio>
#include <type_traits>
#include <version>

enum class Color { red, green };
enum Legacy { legacy_a, legacy_b };

int main() {
#if defined(__cpp_lib_is_scoped_enum) && __cpp_lib_is_scoped_enum >= 202011L
  std::printf("%d %d %d\n", std::is_scoped_enum_v<Color>,
              std::is_scoped_enum_v<Legacy>, std::is_scoped_enum_v<int>);
#else
  std::puts("is_scoped_enum unavailable");
#endif
}
```

对非枚举类型（如 `int`）结果为 `false`，因此判断前通常无需再额外检查 `std::is_enum_v`；只有在需要区分“非作用域枚举”与“根本不是枚举”时，两者才要一起使用。

## 真实项目证据

| 项目               | 位置                                                                                                                                                                                     | 用法                                                                          | 为什么典型                                                         |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| stephenberry/glaze | [`include/glaze/reflection/get_name.hpp#L665-L668`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/reflection/get_name.hpp#L665-L668) | 用 `std::is_enum_v && std::is_scoped_enum_v` 约束作用域枚举的 `get_name` 重载 | 枚举名解析在两类枚举下格式不同，类型特征让重载互斥且无歧义         |
| stephenberry/glaze | [`include/glaze/reflection/get_name.hpp#L679-L682`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/reflection/get_name.hpp#L679-L682) | 用 `std::is_enum_v && not std::is_scoped_enum_v` 约束非作用域枚举重载         | 同一接口按枚举是否带作用域选择解析逻辑，约束条件与业务语义直接对应 |

两条证据均为 `manual` 级生产路径，展示同一个 `consteval` 接口如何用该特征拆分作用域与非作用域枚举重载。当前以 B 级发布。

## 陷阱与边界

- **只回答“作用域”问题。** `std::is_scoped_enum_v<int>` 为 `false`，但它不是枚举；判断“一定是枚举”仍需 `std::is_enum_v`。反过来，`is_scoped_enum_v<E>` 为 `true` 时已经隐含 `is_enum_v<E>` 为 `true`。
- **底层类型不影响结果。** `enum class Small : unsigned char` 与普通 `enum class` 都返回 `true`；非作用域枚举即使指定固定底层类型也返回 `false`。
- **无作用域但带枚举名的 C++11 枚举仍是“非作用域”。** 只有 `enum class` / `enum struct` 才是作用域枚举；`enum { a, b }` 这种匿名枚举同样返回 `false`。
- **旧工具链需回退。** 据 cppreference，GCC 11、Clang 12、MSVC 19.30 起提供；更早的标准库需用 `std::is_convertible_v<E, int>` 或自定义特化模拟，但要注意非作用域枚举在重载与转换上的边界。

## 横向对比

| 方案                                | 能区分作用域枚举 | 标准可用 | 实现复杂度 | 主要代价                                 |
| ----------------------------------- | ---------------- | -------- | ---------- | ---------------------------------------- |
| `std::is_scoped_enum_v<E>`（C++23） | 是               | 是       | 无         | 需 GCC 11 / Clang 12 / MSVC 19.30        |
| `std::is_enum_v<E>`                 | 否               | 是       | 低         | 无法区分两类枚举                         |
| `std::is_convertible_v<E, int>`     | 间接             | 是       | 低         | 受底层类型与重载影响，非枚举类型也会为真 |
| 手写 `is_scoped_enum` 特化          | 是               | 否       | 中         | 需要为所有枚举形态写偏特化，维护成本高   |

跨标准演进：C++11 引入 `enum class` 与统一类型特征框架；C++23 补齐区分两类枚举的 `std::is_scoped_enum`，让泛型代码可以直接表达“仅作用于作用域枚举”或“仅作用于旧式枚举”的约束。
