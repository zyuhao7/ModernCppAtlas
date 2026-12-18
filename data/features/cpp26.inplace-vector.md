---
id: cpp26.inplace-vector
title: std::inplace_vector
standard: C++26
kind: library
category: [容器]
difficulty: 3
status: final
tier: B
compilers: {gcc: "16", clang: "未支持", msvc: "未支持"}
tags: [容器, 固定容量, 无堆分配, 连续存储]
alternatives: [std::vector, std::array, "boost::container::static_vector", 自定义就地容器]
proposal: P0843R14
last_verified: "2026-12-18"
claims:
  - id: c1
    statement: "可在类型特征中用 __cpp_lib_inplace_vector 宏识别并特化 std::inplace_vector"
    evidence: [ev-simdjson-inplace-vector-direct-001]
  - id: c2
    statement: "可通过 size 与 max_size 判断固定容量容器是否已满，从而改走回退路径"
    evidence: [ev-simdjson-inplace-vector-capacity-002]
  - id: c3
    statement: "可用概念区分带 try_emplace_back 与固定 max_size 的容器，如 std::inplace_vector"
    evidence: [ev-simdjson-inplace-vector-fixed-capacity-003]
---

## 解决什么问题

`std::vector` 容量可动态增长，但需要堆分配，在嵌入式、实时和热路径代码里难以接受；`std::array` 没有堆分配，却是编译期固定大小，无法承载运行时才知道长度的元素集合。

`std::inplace_vector<T, N>` 把容量 `N` 固定为编译期常量，元素连续存储在对象内部的就地缓冲区中，运行时长度可动态增减，但绝不会申请堆内存。容量耗尽时插入会抛出 `std::bad_alloc`，或使用 `try_*` 接口返回失败而不抛异常。

## 基础用法

<!-- compile -->

```cpp
#include <iostream>
#include <version>

#if defined(__cpp_lib_inplace_vector)
#include <inplace_vector>
#endif

int main() {
#if defined(__cpp_lib_inplace_vector)
  std::inplace_vector<int, 4> values;
  values.push_back(1);
  values.push_back(2);
  std::cout << values.size() << ' ' << values.max_size() << ' '
            << values[1] << '\n';
#else
  std::cout << "inplace_vector unavailable\n";
#endif
}
```

`values.size()` 是当前元素数，`values.max_size()` 恒为模板参数 `N`。元素接口与 `std::vector` 基本一致（`push_back`、`emplace_back`、`begin`、`data` 等），另外提供 `try_push_back`、`try_emplace_back`、`unchecked_push_back` 等容量可控的变体。标准库实现需通过 `__cpp_lib_inplace_vector` 特性宏检测。

## 真实项目证据

| 项目              | 位置                                                                                                                                                                                                                | 用法                                                                         | 为什么典型                                                                   |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| simdjson/simdjson | [`include/simdjson/internal/direct_parse.h#L381-L388`](https://github.com/simdjson/simdjson/blob/e1aec421bdbb6c0c177ba2c7c8ebb353faa11f5b/include/simdjson/internal/direct_parse.h#L381-L388)                       | 在 `__cpp_lib_inplace_vector` 保护下用 traits 特化识别 `std::inplace_vector` | 展示解析器为固定容量连续容器提供专用路径，同时兼容无该设施的工具链           |
| simdjson/simdjson | [`include/simdjson/internal/direct_parse.h#L400-L410`](https://github.com/simdjson/simdjson/blob/e1aec421bdbb6c0c177ba2c7c8ebb353faa11f5b/include/simdjson/internal/direct_parse.h#L400-L410)                       | 用 `size() >= max_size()` 判断容器已满，满容量时回退并报告 `CAPACITY`        | 展示固定容量容器在写入前检查剩余空间，避免追加时抛异常                       |
| simdjson/simdjson | [`include/simdjson/generic/ondemand/std_deserialize.h#L142-L149`](https://github.com/simdjson/simdjson/blob/e1aec421bdbb6c0c177ba2c7c8ebb353faa11f5b/include/simdjson/generic/ondemand/std_deserialize.h#L142-L149) | 用 `fixed_capacity` 概念约束带 `try_emplace_back` 与固定 `max_size` 的容器   | 展示反序列化层把固定容量容器与可扩容容器分开处理，用不抛异常的接口应对超容量 |

三条证据均为 `manual` 级生产路径。当前 CI 编译器尚未提供 `std::inplace_vector`，页面按 B 级收录，不对该示例设置可运行输出。

## 陷阱与边界

- **容量是类型的一部分。** `N` 在编译期固定且不随运行期增长；需要超过 `N` 个元素时只能改用 `std::vector` 或更大大小的类型，不能在运行时扩容。
- **可选接口会抛异常。** `push_back`、`emplace_back` 等常规接口在满容量时抛出 `std::bad_alloc`；需要无异常路径时改用 `try_push_back`、`try_emplace_back`（失败返回空指针）或先检查 `size()` 与 `max_size()`。`reserve` 请求超过 `N` 的容量同样失败。
- **存储内嵌在对象里。** 缓冲区是对象自身的一部分，容器对象较大，直接按值传递或返回会搬移全部容量；把它放进栈帧或频繁拷贝时要评估对象尺寸，必要时传引用或指针。
- **移动与交换不便宜。** 与 `std::vector` 通常只转移指针不同，`inplace_vector` 的元素位于对象内部，移动或交换需要搬移或交换元素，并使迭代器与引用失效。
- **首部操作与分配器不可用。** 它不提供 `push_front`、`emplace_front`、`pop_front`、`prepend_range`，也不能指定分配器；需要这些能力时改用其他容器或自定义就地容器。
- **工具链覆盖有限。** 据 cppreference，目前仅 GCC 16 提供实现；Clang 与 MSVC 尚未支持。库代码应以 `__cpp_lib_inplace_vector` 门控，并为旧标准库保留回退实现。

## 横向对比

| 方案                                 | 存储位置 | 运行期长度可变 | 堆分配 | 主要代价                                 |
| ------------------------------------ | -------- | -------------- | ------ | ---------------------------------------- |
| `std::inplace_vector<T, N>`（C++26） | 对象内联 | 是，上限 `N`   | 无     | 容量编译期固定，对象较大，移动要搬移元素 |
| `std::vector<T>`                     | 堆上     | 是             | 有     | 分配与扩容开销，嵌入式与实时场景不友好   |
| `std::array<T, N>`                   | 对象内联 | 否，固定 `N`   | 无     | 长度不可变，无法表示“最多 `N` 个”        |
| `boost::container::static_vector`    | 对象内联 | 是，上限 `N`   | 无     | 第三方依赖，接口与标准库存在差异         |

跨标准演进：C++26 通过 P0843 将就地固定容量容器纳入标准库，同时补齐 `try_*` 系列接口，使“固定容量且不抛异常”成为标准接口的一部分。
