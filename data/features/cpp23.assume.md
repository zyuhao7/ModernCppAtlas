---
id: cpp23.assume
title: 便携假设属性（[[assume]]）
standard: C++23
kind: language
category: [性能, 控制流]
difficulty: 3
status: final
tier: B
compilers: {gcc: "13", clang: "19", msvc: "19.37"}
tags: [assume, 优化提示, 不变式, 未定义行为, 属性]
alternatives: [__builtin_assume, __assume, std::unreachable]
proposal: P1774R8
last_verified: "2026-12-07"
claims:
  - id: c1
    statement: "在编译期跳转表分派热路径前可用 [[assume(index < N)]]; 向优化器提供索引上界不变式"
    evidence: [ev-glaze-assume-jump-table-001]
  - id: c2
    statement: "可用 __has_cpp_attribute(assume) 守卫 [[assume(n <= sizeof(buffer))]];，在解析热路径传达缓冲区长度上界"
    evidence: [ev-glaze-assume-buffer-bound-002]
---

## 解决什么问题

编译器在生成机器码时往往无法静态证明某些业务或算法不变式（例如索引必然小于跳转表长度、写入字节数必然不超过栈缓冲区大小），因而保留多余的边界检查、除法余数处理或防御性分支。过去只能依赖非标准的 `__builtin_assume`（Clang）、`__assume`（MSVC）或 `if (!cond) __builtin_unreachable()`（GCC）来传递假设，既不可移植，又容易因不小心求值副作用而引入问题。

C++23 通过 P1774R8 引入标准属性 `[[assume(expr)]]`，以空语句形式向编译器声明“此处若求值 `expr` 必为 `true`”，且标准保证 `expr` 本身**不会被运行时求值**。

## 基础用法

`[[assume(expr)]];` 只能作用于空语句；跨编译器工程通常配合 `__has_cpp_attribute(assume) >= 202207L` 使用：

<!-- compile -->

```cpp
#include <array>
#include <cstddef>
#include <iostream>

int lookup(const std::array<int, 4>& table, std::size_t index) {
#if __has_cpp_attribute(assume) >= 202207L
  [[assume(index < table.size())]];
#endif
  return table[index];
}

int main() {
  constexpr std::array<int, 4> table{10, 20, 30, 40};
  std::cout << lookup(table, 2) << '\n';
}
```

属性中的表达式仅作为优化提示，不会生成实际判断指令；调用方必须自行保证前置条件在所有可达路径上恒成立。

## 真实项目证据

| 项目  | 位置                                                                                                                                                                         | 用法                                                                     | 为什么典型                                                |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ | --------------------------------------------------------- |
| glaze | [`include/glaze/util/for_each.hpp#L322-L325`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/util/for_each.hpp#L322-L325) | 在跳转表索引前声明 `[[assume(index < N)]];`                              | 高频编译期分派热路径消除冗余上界检查                      |
| glaze | [`include/glaze/json/read.hpp#L1123-L1128`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/json/read.hpp#L1123-L1128)     | 用 `__has_cpp_attribute(assume)` 守卫 `[[assume(n <= sizeof(buffer))]];` | JSON 字符串读取热路径向 `assign` 传达已知的缓冲区长度上界 |

两条证据均为 `manual` 级生产路径。当前以 B 级发布，因为 `[[assume]]` 的核心价值体现在目标平台汇编与基准测试，单文件输出快照难以体现优化效果。

## 陷阱与边界

**假设为假即未定义行为（UB）。** 一旦运行时某条路径违背了 `[[assume(expr)]]`，编译器可能基于错误前提删除下游安全检查或重排指令，引发难以排查的内存越界或逻辑错乱。

**表达式不会求值，不要依赖副作用。** `[[assume(++i > 0)]];` 不会递增 `i`；同时若表达式包含调用外部非内联函数等复杂逻辑，优化器通常直接忽略该假设，甚至因构造分析 IR 反而拖慢编译。

**并非写得越多越快。** 过度堆砌 `[[assume]]` 会增大编译器分析负担，偶尔还会干扰向量化或循环优化；应仅在经由性能剖析与汇编对照确认有明确收益的热路径使用。

**开发与测试构建建议配合 `assert`。** `[[assume]]` 不会在调试模式下帮你抓 bug；常见做法是在 Debug 构建用 `assert(cond)` 验证不变式，在 Release 构建再交给 `[[assume(cond)]];`。

## 横向对比

| 方案                        | 标准可移植 | 违背时行为          | 是否运行时求值 | 典型场景                       |
| --------------------------- | ---------- | ------------------- | -------------- | ------------------------------ |
| `[[assume(expr)]]`（C++23） | 是         | 未定义行为          | 否             | 热路径向优化器传达已验证不变式 |
| `std::unreachable()`        | 是         | 未定义行为          | 到达即 UB      | 标记不可达控制流分支           |
| `assert(expr)`              | 是         | 调试中止 / 发布关闭 | 调试构建求值   | 开发与测试期捕获逻辑违约       |
| `__builtin_assume` 等       | 否         | 未定义行为          | 依编译器而定   | C++23 之前的平台专用宏封装     |

跨标准演进：C++23 通过 P1774R8 将各编译器私有假设扩展统一为标准属性，并在 C++26 契约（Contracts）讨论中继续区分“可检查契约”与“纯优化假设”。
