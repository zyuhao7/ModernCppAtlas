---
id: cpp23.ranges-starts-ends-with
title: ranges::starts_with 与 ranges::ends_with
standard: C++23
kind: library
category: [范围, 算法]
difficulty: 2
status: final
tier: C
compilers: {gcc: "16", clang: "18", msvc: "19.31"}
tags: [ranges, starts_with, ends_with, 前缀匹配, 惰性视图]
alternatives: [std::string::starts_with, 手写 ranges::equal 子区间比较, views::take 配合 ranges::equal]
proposal: P1659R3
last_verified: "2026-12-07"
claims:
  - id: c1
    statement: "ranges::starts_with 直接接受任意 range，可与惰性 transform 视图组合完成多前缀匹配而无需物化字符串"
    evidence: [ev-hyprland-ranges-starts-ends-with-006]
---

## 概览

C++20 为 `std::string` / `std::string_view` 增加了 `starts_with` / `ends_with` 成员函数，但它们只覆盖字符串类型。C++23 通过 P1659R3 提供 `std::ranges::starts_with` 与 `std::ranges::ends_with`：任意输入 range 都能与另一 range 做前缀或后缀比较，长度不同时按 `min(size, prefix.size())` 比较，不必先构造 `string_view` 或子区间。

这两个算法接受 views 作为实参，因此可以和 `views::transform`、`views::take` 等惰性适配器直接组合；比较过程不要求物化出新容器。

## 用法示例

```cpp
#include <cctype>
#include <ranges>
#include <string_view>

bool is_truthy(std::string_view input) {
  auto lowered = input | std::views::transform([](unsigned char ch) -> char {
    return static_cast<char>(std::tolower(ch));
  });

  return std::ranges::starts_with(lowered, "true") ||
         std::ranges::starts_with(lowered, "yes") ||
         std::ranges::starts_with(lowered, "on");
}
```

`ends_with` 的用法对称，把前缀换成后缀即可。两个算法都提供接受比较器与投影的重载，可按自定义等价关系比较元素。

## 生产证据

Hyprland 在布尔字符串解析路径中使用 `std::ranges::starts_with` 匹配多个前缀。代码先把输入经 `std::views::transform` 转小写，结果仍是惰性 view，然后通过折叠表达式把多个 `"true"sv`、`"yes"sv`、`"on"sv` 前缀依次传给 `starts_with`，全程没有把转换结果复制成 `std::string`。

- 位置：[`src/helpers/MiscFunctions.cpp#L471-L479`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/helpers/MiscFunctions.cpp#L471-L479)
- 证据记录：`ev-hyprland-ranges-starts-ends-with-006`（`manual` 级，BSD-3-Clause）

这是目前唯一一条生产路径证据，因此条目按 C 级发布；后续找到足够多的独立项目用法后再补页升级。

## 移植注意

- **编译器支持面窄。** cppreference 记录 GCC 16 起提供 `ranges::starts_with` / `ends_with`，Clang 需要 18 及以上，MSVC 19.31 起可用。在此之前只能依赖 `string::starts_with` 或手写 `ranges::equal`。
- **惰性视图不保证随机访问。** 算法只要求 input range，但某些 view 组合每次迭代都有转换开销；热路径中若反复匹配，可考虑先物化。
- **长度语义是“前缀长度”而非“整体相等”。** `starts_with(range, prefix)` 在 `range` 比 `prefix` 短时直接返回 `false`，不会读取越界元素。
- **元素类型必须可比较。** 传入 view 的元素类型与 prefix 的元素类型需满足 `indirectly_comparable` 约束，字符视图与 `char` 字面量比较通常没问题，但宽字符与窄字符混用会失败。
