---
id: cpp20.using-enum
title: using enum 声明
standard: C++20
kind: language
category: [语法]
difficulty: 2
status: final
tier: A
compilers: {gcc: "11", clang: "13", msvc: "19.24"}
tags: [using enum, 作用域枚举, 名称查找, 可读性]
alternatives: [逐个 using 声明, 全限定名, 命名空间别名, 普通枚举]
proposal: P1099R5
last_verified: "2026-11-27"
claims:
  - id: c1
    statement: "在命名空间作用域用 using enum 把内容类型枚举值与其他 using 声明并列引入"
    evidence: [ev-hyprland-using-enum-scope-001]
  - id: c2
    statement: "在 constexpr 函数内用 using enum 省略单位符号模式判断的枚举类型限定"
    evidence: [ev-mpunits-using-enum-symbols-002]
  - id: c3
    statement: "在模板特化内用 using enum 让错误码键名直接引用枚举值"
    evidence: [ev-glaze-using-enum-reflection-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

作用域枚举（`enum class`）解决了名字污染，却把限定成本推给每个使用点。一个 `switch` 要写满 `case Color::red:`、`case Color::green:`，如果函数里还要同时处理两个枚举，行宽很快被类型名占满。逐个写 `using Color::red;` 能少打几次类型名，但枚举值一多就变成另一份枚举清单，新增值容易漏写。

C++20 的 `using enum` 声明（P1099R5）把一个枚举的所有枚举值一次性引入当前作用域，效果等同于为每个枚举值写一条 `using` 声明。它不改变枚举的类型、底层类型或转换规则，只改变名字查找路径。对于 `switch` 分派、反射表和局部状态判断，这一行声明能让代码重新聚焦在枚举值本身。

## 基础用法

`using enum 枚举类型;` 可以出现在命名空间、块作用域或类作用域。

<!-- compile -->

```cpp
#include <iostream>

enum class Color { red, green, blue };

const char* name(Color color) {
  using enum Color;
  switch (color) {
    case red:
      return "red";
    case green:
      return "green";
    case blue:
      return "blue";
  }
  return "unknown";
}

int main() {
  std::cout << name(Color::green) << '\n';
}
```

输出 `green`。完整示例见 [`examples/cpp20/using_enum.cpp`](../../examples/cpp20/using_enum.cpp)，四个场景的输出为：

```text
[1] blue -> blue
[2] yellow = 1
[3] green -> go
[4] red = 0 and 0
```

场景 1 在 `color_name` 内用 `using enum Color`，`switch` 的 `case` 标签直接写 `red`、`green`、`blue`，实参仍在外部写成 `Color::blue`。场景 2 在局部块里引入 `Traffic` 的枚举值，裸写 `yellow` 就能取得对应的整数值 1。场景 3 在另一个函数里对同名枚举值做不同映射，`Traffic::green` 输出为 `go`。场景 4 说明两个枚举的 `red` 各自属于原类型，`using enum` 只在各自作用域内生效，不会把两个 `red` 合并成一个名字。

## 进阶用法

**它是一组 using 声明的语法糖。** 标准规定 `using enum E;` 按“为每个枚举值写一条 using 声明”处理。因此名字查找、遮蔽和重载规则与手写 `using E::value;` 一致，只是不需要逐个列出。

**作用域决定可见范围。** 写在函数内只影响该函数体，写在命名空间内影响后续代码，写在类内则把枚举值加入该类的成员查找。类作用域的写法可以让 `object.value` 与 `Type::value` 同时成立，但也会改变类的成员名字集合，公共头文件里要谨慎使用。

**同名枚举值会冲突。** 同一个作用域内不能同时引入两个含同名枚举值的枚举类型；标准要求这两条 `using enum` 冲突并报错。解决办法是把它们放进不同函数或不同命名空间，或保留其中一个的全限定名。

**不改变类型和转换规则。** 引入的是枚举值的名字，不是把枚举变成整数。`using enum Color;` 之后，`red` 仍然是 `Color` 类型的值，作用域枚举依然不能隐式转换为 `int`，仍然需要 `static_cast`。

**类型名本身按类型查找。** `using enum` 后面的声明符按类型查找规则解析，不是按值查找。允许写别名或简单模板标识；依赖名称必须先通过别名或其他方式变成非依赖类型，否则在模板里容易得到查找错误。

**有独立的特性测试宏。** `__cpp_using_enum` 在 C++20 下的值是 `201907L`。注意对作用域枚举逐个写 `using Color::red;` 同样是 C++20 P1099R5 新增的语法；需要兼容 C++17 及更早标准时，只能使用全限定名或局部 `constexpr` 别名变量。

## 真实项目证据

| 项目               | 固定源码                                                                                                                                                                                                 | 用法                                          | 为什么典型                                                    |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------- | ------------------------------------------------------------- |
| hyprwm/Hyprland    | [`src/output/Monitor.cpp#L71-L78`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/output/Monitor.cpp#L71-L78)                                                      | 在文件顶部用 `using enum` 引入内容类型枚举    | 与多个 `using namespace` 并列，后续渲染代码不再写枚举类型前缀 |
| mpusz/mp-units     | [`src/core/include/mp-units/bits/unit_magnitude.h#L336-L342`](https://github.com/mpusz/mp-units/blob/27d2def9082ce00d7eb4f75695dbead4a748f23f/src/core/include/mp-units/bits/unit_magnitude.h#L336-L342) | 在 `constexpr` 函数内简化单位符号分隔模式判断 | 枚举值只服务局部判断，引入后条件表达式直接读写模式值          |
| stephenberry/glaze | [`include/glaze/core/error_category.hpp#L10-L14`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/core/error_category.hpp#L10-L14)                     | 在模板特化内引入错误码枚举值                  | 反射元数据把键名与枚举值并列，省去每个键名的类型限定          |

三条证据来自固定 commit 的生产路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。

## 陷阱与边界

- **只能引入枚举值，不引入类型别名。** `using enum Color;` 不会创建 `Color` 的别名；类型名仍在原作用域，作用域枚举的强类型规则也保持不变。
- **同名冲突是编译错误。** 两个枚举都含 `red` 时，同一作用域的两条 `using enum` 会冲突；局部变量或函数参数也可以遮蔽引入的名字，遮蔽后裸名指向局部实体。
- **类作用域会改变成员集合。** 在类内使用后，枚举值成为该类成员，`object.red` 和 `Class::red` 都能找到它；这会参与重载解析，公共接口中不要无意扩大名字空间。
- **不是 `using namespace`。** 它不会把枚举所在的命名空间整体引入，也不会引入枚举类型的其他成员；只处理枚举值。
- **无作用域枚举通常不需要它。** 普通 `enum` 的枚举值本来就会泄漏到外层作用域，再写 `using enum` 往往只会增加冲突风险；它主要解决 `enum class` 的限定成本。
- **模板中的依赖名称要当心。** 声明符按类型查找，依赖枚举需要先变成非依赖类型或使用允许的别名形式；不要假设它像普通表达式那样延迟查找。
- **C++20 之前不可用。** 需要 GCC 11、Clang 13、MSVC 19.24 起；对 `enum class` 逐个写 `using Color::red;` 同样要求 C++20，更早标准只能写全限定名或局部常量别名。

## 库联动

- [枚举类](cpp11.enum-class.md)：`using enum` 是 `enum class` 限定成本的补充，两者一起决定枚举在接口中的用法。
- [不透明枚举声明](cpp11.opaque-enum-declaration.md)：前置声明固定底层类型后，`using enum` 仍只引入枚举值，不改变 ABI。
- [类型萃取](cpp11.type-traits.md)：在模板里判断枚举类型时，可以配合 `std::is_enum`、`std::underlying_type` 使用。
- [概念](cpp20.concepts.md)：约束枚举类型后，再用 `using enum` 简化函数体内的 `switch` 和映射表。
- [属性](cpp11.attributes.md)：`[[deprecated]]` 标记旧枚举值时，`using enum` 不会绕过弃用诊断，调用点仍会收到警告。

## 横向对比

| 写法                   | 限定成本 | 新增值是否自动覆盖 | 同名冲突处理         | 主要限制                     |
| ---------------------- | -------- | ------------------ | -------------------- | ---------------------------- |
| `using enum E;`        | 低       | 是                 | 同作用域报错         | 仅 C++20 起                  |
| 逐个 `using E::value;` | 中       | 否，需要手动补     | 同样报错             | 枚举值多时清单冗长           |
| 全限定名 `E::value`    | 高       | 是                 | 不冲突               | 行宽被类型名占用             |
| `using namespace`      | 低       | 是                 | 可能引入无关名字     | 对 `enum class` 的枚举值无效 |
| 普通无作用域枚举       | 低       | 是                 | 本来就污染外层作用域 | 失去强类型与作用域隔离       |

需要反复引用同一个作用域枚举的少数几个值时，`using enum` 最直接；只在单个表达式里用一次时，全限定名反而更清楚。公共头文件和类作用域应优先考虑名字污染，局部函数和实现文件可以放心使用。
