---
id: cpp23.size-t-literal
title: 大小字面量后缀 uz / z
standard: C++23
kind: language
category: [语法, 类型安全]
difficulty: 1
status: final
tier: B
compilers: {gcc: "11", clang: "13", msvc: "19.43"}
tags: [size_t, 字面量后缀, 窄化转换, 无符号算术]
alternatives: [显式 static_cast<std::size_t>, "列表初始化 std::size_t{...}", 复用 0ULL 常量]
proposal: P0330R8
last_verified: "2026-12-07"
claims:
  - id: c1
    statement: "在循环初值位置写 0UZ 可让计数器直接具有 size_t 类型，避免与容器 size() 比较时从 int 隐式转换"
    evidence: [ev-nghttp2-size-t-literal-loop-001]
  - id: c2
    statement: "把 0UZ 用作折叠表达式初值可让多个 range 长度累加的结果类型确定为 size_t，无需再写 static_cast"
    evidence: [ev-nghttp2-size-t-literal-fold-002]
  - id: c3
    statement: "在容量计算表达式中使用 2uz 可让 std::vector 构造实参保持 size_t，消除以 int 推导再隐式转换的隐患"
    evidence: [ev-hyprland-size-t-literal-vector-003]
---

## 解决什么问题

标准库容器与范围算法的尺寸、下标、容量普遍使用 `std::size_t`。在 C++23 之前，代码里写 `2`、`0`、`1000` 这类整数字面量时，它们的类型是 `int`，与 `std::size_t` 参与运算会触发有符号到无符号的隐式转换。开启 `-Wsign-conversion` 的项目会收到大量警告；在更大的表达式里，`int` 还可能先溢出再转换。

C++23 通过 P0330R8 为整数字面量增加 `z` / `uz` 后缀：`z` 或 `Z` 产生 `std::make_signed_t<std::size_t>`，`uz` 或 `UZ` 产生 `std::size_t`。后缀直接锁定字面量类型，让尺寸相关的算术从头到尾保持无符号宽度。

## 基础用法

把后缀紧贴字面量书写，大小写均可：

<!-- compile -->

```cpp
#include <cstddef>
#include <iostream>
#include <vector>

int main() {
#if defined(__cpp_size_t_suffix) && __cpp_size_t_suffix >= 202011L
  auto width = 2uz;  // std::size_t
  auto loop = 0UZ;   // std::size_t，大写后缀等价

  std::vector<float> buffer(width * 4uz, 0.f);

  std::size_t total = 0uz;
  for (auto i = loop; i < buffer.size(); ++i) {
    total += i;
  }

  std::cout << buffer.size() << ' ' << total << '\n';
#else
  std::cout << "字面量后缀不可用\n";
#endif
}
```

`signed` 版本 `z` 适合需要与指针差值、`std::ssize` 结果直接比较的场景；与尺寸打交道时统一用 `uz` 更安全。

## 真实项目证据

| 项目     | 位置                                                                                                                                                      | 用法                                              | 为什么典型                                                       |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- | ---------------------------------------------------------------- |
| nghttp2  | [`src/shrpx_log.cc#L313-L321`](https://github.com/nghttp2/nghttp2/blob/85e300c79fb6dbcfa9c1013215c8710c1c2cd3d2/src/shrpx_log.cc#L313-L321)               | `for (auto i = 0UZ; i < 256; ++i)` 初始化查表循环 | 常量建表场景下直接得到 `size_t` 下标，省去类型转换               |
| nghttp2  | [`src/allocator.h#L242-L245`](https://github.com/nghttp2/nghttp2/blob/85e300c79fb6dbcfa9c1013215c8710c1c2cd3d2/src/allocator.h#L242-L245)                 | `(0UZ + ... + std::ranges::size(args))` 折叠初值  | 折叠结果类型由初值决定，`0UZ` 让总长度稳定为 `size_t`            |
| Hyprland | [`src/render/OpenGL.cpp#L1402-L1406`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/render/OpenGL.cpp#L1402-L1406) | `POINTER_PRESSED_HISTORY_LENGTH * 2uz` 作为容量   | 容量表达式乘上 `2uz`，构造 `std::vector` 时保持 `size_type` 匹配 |

三条证据均为 `manual` 级生产路径，覆盖循环下标、折叠初值和容器容量三种典型写法。当前以 B 级发布。

## 陷阱与边界

**后缀只支持整数，浮点与字符字面量不接受。** `2.0uz`、`'a'uz` 都是编译错误；十六进制、八进制与二进制整数字面量可以使用，如 `0xFFuz`。

**后缀不改变字面量实际值，只改变类型。** 数值超出 `size_t` 表示范围时仍会触发诊断；在 32 位目标上 `0x1'0000'0000uz` 无法表示。

**`z` 与 `uz` 类型不同。** `z` 是 `size_t` 的有符号对应类型，`uz` 才等于 `size_t`。混用两者参与比较仍可能出现有符号/无符号转换警告。

**用户定义字面量与内置后缀并存时要留意拼写。** 后缀以 `_` 开头的才是用户定义字面量；`uz` 是内置后缀，自定义库不应占用。

## 横向对比

| 方案                          | 写法简洁 | 类型明确 | 需要运行时检查 | 主要代价                          |
| ----------------------------- | -------- | -------- | -------------- | --------------------------------- |
| `2uz` / `0UZ`（C++23）        | 高       | 是       | 否             | 需 GCC 11 / Clang 13 / MSVC 19.43 |
| `static_cast<std::size_t>(2)` | 低       | 是       | 否             | 冗长，表达式内可读性差            |
| `std::size_t{2}`              | 中       | 是       | 否             | 列表初始化在模板语境下受限        |
| 裸写 `2`                      | 高       | 否       | 否             | 隐式转换警告、潜在溢出            |

跨标准演进：C++23 引入 `z` / `uz` 整数字面量后缀；同批的 `std::ssize`（C++20）返回有符号尺寸，与 `z` 后缀搭配可减少混合符号比较。
