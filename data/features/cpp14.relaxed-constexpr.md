---
id: cpp14.relaxed-constexpr
title: C++14 放宽 constexpr 函数体
standard: C++14
kind: language
category: [编译期计算, 控制流]
difficulty: 3
status: final
tier: A
compilers: {gcc: "5", clang: "3.4", msvc: "19.10"}
tags: [constexpr, C++14, 编译期计算, 循环, 局部变量]
alternatives: [C++11 递归 constexpr, 模板元编程, consteval, 运行时函数]
proposal: N3652
last_verified: "2026-12-05"
claims:
  - id: c1
    statement: "constexpr 解析函数用循环和局部变量扫描格式串中的花括号"
    evidence: [ev-fmt-relaxed-constexpr-parse-text-001]
  - id: c2
    statement: "constexpr 构造函数用循环把迭代器区间复制进固定长度字符数组"
    evidence: [ev-mp-units-relaxed-constexpr-fixed-string-002]
  - id: c3
    statement: "constexpr 成员函数用范围 for 循环累计位图中的置位数量"
    evidence: [ev-glaze-relaxed-constexpr-popcount-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

C++11 的 `constexpr` 函数体只能有一条 `return` 语句。想表达循环就要写成递归，想表达分支就要写成三元表达式，局部变量和 `switch` 都不允许。这让编译期计算退化成模板元编程的近亲：代码难读、错误信息长、递归深度还受编译器限制。

C++14 的 N3652 大幅放宽了函数体限制：允许局部变量、`for` / `while` / `if` / `switch`、多条语句和修改局部状态。`constexpr` 函数可以使用普通函数的写法，只要在常量求值时走的路径满足常量表达式要求，就能在编译期执行；同一函数接受运行期实参时，退化为普通函数。

这项改动把“编译期计算”从语言技巧变成日常写法。查找表、字符串解析、位运算辅助函数都可以先用自然的循环写出来，再按需在 `static_assert` 或 `constexpr` 变量里求值。

## 基础用法

在 C++14 中，`constexpr` 函数可以声明局部变量并用循环累加；同一个函数既能用于 `static_assert`，也能在运行期调用。

<!-- compile -->

```cpp
#include <iostream>

constexpr int sum_to(int n) {
  int total = 0;
  for (int i = 1; i <= n; ++i) {
    total += i;
  }
  return total;
}

constexpr int clamp_value(int value, int low, int high) {
  if (value < low) {
    return low;
  }
  if (value > high) {
    return high;
  }
  return value;
}

static_assert(sum_to(10) == 55, "loop must run at compile time");
static_assert(clamp_value(42, 0, 10) == 10, "branches must run at compile time");

int main() {
  std::cout << "[1] sum_to(10) = " << sum_to(10) << '\n';
  std::cout << "[2] clamp_value(42, 0, 10) = " << clamp_value(42, 0, 10)
            << '\n';

  constexpr int compile_time = sum_to(5);
  std::cout << "[3] compile-time sum_to(5) = " << compile_time << '\n';

  int runtime = 4;
  std::cout << "[4] runtime sum_to(4) = " << sum_to(runtime) << '\n';
}
```

输出为 `55`、`10`、`15` 和 `10`。前两行来自运行期调用；第三行的初始化强制在编译期求值；第四行传入运行期变量，函数按普通函数执行。

完整示例见 [`examples/cpp14/relaxed_constexpr.cpp`](../../examples/cpp14/relaxed_constexpr.cpp)，六个场景的输出为：

```text
[1] sum_to(10) = 55
[2] factorial(5) = 120
[3] clamp_value(42, 0, 10) = 10
[4] compile-time factorial(6) = 720
[5] fixed_array[3] = 10
[6] runtime sum_to(4) = 10
```

场景 1 与 2 展示循环和局部变量；场景 3 展示多条提前 `return`；场景 4 用 `constexpr` 变量强制编译期求值；场景 5 展示 `constexpr` 构造函数用循环填充数组；场景 6 说明同一函数仍可用于运行期参数。

## 进阶用法

**编译器不强制每次编译期求值。** `constexpr` 函数只是“允许”在常量表达式中调用；实参是运行期值时，它照常生成运行期代码。需要保证求值发生在编译期时，用 `constexpr` 变量初始化或 `static_assert`。

**构造函数也可以放宽。** `constexpr` 构造函数可以包含循环和成员赋值，这让固定长度数组、标签类型和小型容器的编译期构造成为可能。构造函数仍需满足常量表达式规则：成员必须有初始值，不能依赖未初始化存储。

**C++14 的 `constexpr` 成员函数不是隐式 `const`。** C++11 中 `constexpr` 非静态成员函数隐含 `const`，C++14 取消了这条限制，因此可以在常量求值中修改对象状态；这也是 `constexpr` 可变容器的前提。

**仍然禁止动态分配和异常。** C++14 的 `constexpr` 函数不能调用 `new` / `delete`，也不能使用 `try` / `catch`；这些限制到 C++20 才逐步放开。需要动态分配的编译期容器，要等到 C++20 的 `constexpr` 分配支持。

**未定义行为会变成编译错误。** 如果常量求值路径出现有符号整数溢出、越界访问或读取未初始化变量，编译器必须诊断，而不是悄悄生成代码。把 `constexpr` 函数用于 `static_assert` 时，这类错误会在编译期暴露。

**特性测试宏。** 放宽后的 `constexpr` 对应 `__cpp_constexpr >= 201304L`；同一宏的 `201603L` 对应 C++17 的 constexpr lambda，`201907L` 对应 C++20 的 constexpr 动态分配/虚函数/`try`；`if constexpr`、`consteval`、`constinit` 则各有独立宏（`__cpp_if_constexpr`、`__cpp_consteval`、`__cpp_constinit`）。只检查 `__cplusplus` 会漏掉旧编译器的部分实现。

## 真实项目证据

| 项目               | 固定源码                                                                                                                                                                                         | 用法                                      | 为什么典型                                         |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------- | -------------------------------------------------- |
| fmtlib/fmt         | [`include/fmt/compile.h#L262-L268`](https://github.com/fmtlib/fmt/blob/1be298e1bd68957e4cd352e1f676f00e07dcfb57/include/fmt/compile.h#L262-L268)                                                 | `constexpr` 函数用循环扫描格式串花括号    | 编译期格式串解析直接写成普通循环，不再依赖模板递归 |
| mpusz/mp-units     | [`src/core/include/mp-units/ext/fixed_string.h#L96-L102`](https://github.com/mpusz/mp-units/blob/27d2def9082ce00d7eb4f75695dbead4a748f23f/src/core/include/mp-units/ext/fixed_string.h#L96-L102) | `constexpr` 构造函数用循环复制区间        | 成员数组在编译期按元素填充，构造逻辑保持普通写法   |
| stephenberry/glaze | [`include/glaze/util/bit_array.hpp#L57-L64`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/util/bit_array.hpp#L57-L64)                       | `constexpr` 成员函数用范围 `for` 累计置位 | 循环变量与累加状态都在函数体内，可直接用于常量求值 |

三条证据来自固定 commit 的生产路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。三处都依赖局部变量或循环，这些语句在 C++11 的 `constexpr` 中不合法。

## 陷阱与边界

- **`constexpr` 不等于编译期执行。** 传入运行期参数时函数在运行期运行；需要编译期结果时，把返回值用于 `constexpr` 变量或 `static_assert`。
- **常量求值路径不能有未定义行为。** 有符号溢出、越界、未初始化读取都会让常量表达式失败；运行期路径不会因此自动报错，测试要覆盖边界值。
- **循环必须在常量求值时终止。** 递归深度或循环次数过大可能触发编译器的常量求值步数限制，错误信息通常指向 `constexpr` 调用点。
- **C++14 仍不能动态分配。** `constexpr` 函数中不能 `new`、`delete`，也不能用 `try` / `catch`；需要这些能力时要求 C++20。
- **`constexpr` 变量必须初始化。** 声明 `constexpr` 变量时就要给出常量表达式初值，不能先声明再赋值。
- **字面类型限制。** C++14 的 `constexpr` 函数参数和返回类型必须是字面类型；含有未初始化成员或非平凡析构的类型不能作为返回值。
- **与 `consteval` 的区别。** C++20 的 `consteval` 要求每次调用都在编译期求值；`constexpr` 只是允许。需要强制编译期执行时不要继续用 `constexpr` 模拟。
- **头文件里定义要保持 `inline` 语义。** 在头文件中定义的 `constexpr` 函数隐式 `inline`；普通函数若也要在头文件定义，需要显式 `inline`，否则多个翻译单元会产生重复符号。

## 库联动

- [C++11 constexpr](cpp11.constexpr.md)：对比单条 `return` 的旧限制，理解 C++14 放宽的具体范围。
- [constexpr lambda](cpp17.constexpr-lambda.md)：C++17 起 lambda 也能出现在常量表达式中，常与放宽后的 `constexpr` 函数组合。
- [consteval 与 constinit](cpp20.consteval-constinit.md)：需要强制编译期求值时改用 `consteval`；需要保证静态初始化顺序时用 `constinit`。
- [constexpr 动态分配](cpp20.constexpr-allocation.md)：C++20 放开 `new` / `delete`，编译期容器才成为可能。
- [is_constant_evaluated](cpp20.is-constant-evaluated.md)：在同一个函数里区分常量求值与运行期路径，优化编译期实现。

## 横向对比

| 方案                   | 函数体写法          | 可读性 | 编译期能力             | 主要限制                       |
| ---------------------- | ------------------- | ------ | ---------------------- | ------------------------------ |
| C++11 递归 `constexpr` | 单条 `return`，递归 | 低     | 有限，受递归深度约束   | 不能有局部变量、循环、分支语句 |
| C++14 放宽 `constexpr` | 普通函数体          | 高     | 循环、分支、局部状态   | 仍不能动态分配或抛异常         |
| 模板元编程             | 特化与递归          | 低     | 类型级计算             | 错误信息冗长，编译开销大       |
| `consteval`（C++20）   | 普通函数体          | 高     | 强制每次调用编译期求值 | 不能接受运行期参数             |
| 普通运行期函数         | 普通函数体          | 高     | 无编译期求值           | 常量表达式场景不可用           |

能用普通循环写清楚的编译期计算，优先用 C++14 的 `constexpr`；需要类型级变换时再用模板元编程；需要强制编译期执行时升级到 `consteval`。C++11 项目若必须兼容，只能退回递归写法或生成查找表。
