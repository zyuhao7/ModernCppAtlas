---
id: cpp20.smart-ptr-for-overwrite
title: std::make_unique_for_overwrite 与 make_shared_for_overwrite
standard: C++20
kind: library
category: [内存管理, RAII]
difficulty: 2
status: final
tier: A
compilers: {gcc: "11", clang: "16", msvc: "19.28"}
tags: [make_unique_for_overwrite, make_shared_for_overwrite, 默认初始化, 数组, 缓冲区]
alternatives: ["make_unique 加 fill", "new T[n]", "std::vector", "std::make_shared"]
proposal: P1020R1
last_verified: "2026-12-05"
claims:
  - id: c1
    statement: "按 QUIC 对端写出的字节数分配 close 帧缓冲区，随后用 copy_n 填满"
    evidence: [ev-nghttp2-unique-for-overwrite-http3-001]
  - id: c2
    statement: "生成 Retry 包时按实际令牌长度分配未初始化字节缓冲"
    evidence: [ev-nghttp2-unique-for-overwrite-retry-002]
  - id: c3
    statement: "序列化 TLS 会话前按长度分配未初始化数组，交由 wolfSSL 完整写入"
    evidence: [ev-nghttp2-unique-for-overwrite-session-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

`std::make_unique<T[]>(n)` 和 `std::make_shared<T[]>(n)` 会对每个元素做值初始化。对 `int`、`unsigned char` 这类标量数组，值初始化意味着整块内存先被清零。缓冲区往往紧接着就被 I/O、加密库或协议编码完整覆盖，这次清零是纯开销；缓冲区越大，浪费越明显。

直接写 `new T[n]` 可以跳过清零，但调用方要自己配对 `delete[]`，异常路径和提前返回都容易漏掉。C++14 的 `make_unique` 解决了所有权问题，却没有提供“只分配、不初始化”的版本。

P1020R1 在 C++20 补上 `std::make_unique_for_overwrite`、`std::make_shared_for_overwrite` 和 `std::allocate_shared_for_overwrite`。它们执行默认初始化：标量保持未指定值，类类型调用默认构造函数。所有权仍由智能指针管理，只是去掉了不必要的清零。

## 基础用法

`make_unique_for_overwrite<T[]>(n)` 分配 `n` 个默认初始化的元素。数组内容在被写入前不可读取。

<!-- compile -->

```cpp
#include <algorithm>
#include <cstddef>
#include <iostream>
#include <memory>
#include <string>

int main() {
  auto zeroed = std::make_unique<int[]>(4);
  std::cout << "[1] make_unique: " << zeroed[0] << zeroed[1] << zeroed[2]
            << zeroed[3] << '\n';

  auto raw = std::make_unique_for_overwrite<int[]>(4);
  std::fill_n(raw.get(), 4, 7);
  std::cout << "[2] for_overwrite after fill: " << raw[0] << raw[3] << '\n';

  auto shared_text = std::make_shared_for_overwrite<std::string>();
  std::cout << "[3] shared string empty: " << shared_text->empty()
            << ", use_count: " << shared_text.use_count() << '\n';
}
```

输出为 `0000`、`77` 和 `1, use_count: 1`。第一行来自 `make_unique` 的值初始化，四个元素都是 0；第二行先写入再读取；第三行说明类类型仍会调用默认构造函数，`std::string` 因此为空。

完整示例见 [`examples/cpp20/smart_ptr_for_overwrite.cpp`](../../examples/cpp20/smart_ptr_for_overwrite.cpp)，六个场景的输出为：

```text
[1] zero-initialized: 0 0 0 0
[2] overwrite then fill: 7 7
[3] single value: 42
[4] shared string empty: 1, use_count: 1
[5] make_shared string empty: 1
[6] bytes: ABC
```

场景 1 与 2 对比值初始化与默认初始化；场景 3 展示非数组版本；场景 4 与 5 说明类类型下两个 API 都调用默认构造函数；场景 6 把字节缓冲区写成 `ABC`，全程不需要预先清零。

## 进阶用法

**默认初始化不等于不构造。** 对 `int`、指针这类平凡类型，对象已经存在，但值未指定，读取是未定义行为；对 `std::string` 这类类类型，默认构造函数仍会执行。`for_overwrite` 省掉的是值初始化，不是对象生命周期。

**数组版本逐元素默认初始化。** `make_unique_for_overwrite<int[]>(n)` 等价于 `new int[n]` 的初始化语义，而 `make_unique<int[]>(n)` 等价于 `new int[n]()`。两者都返回 `std::unique_ptr<int[]>`，析构时都调用 `delete[]`。

**`shared` 版本只分配一次。** `make_shared_for_overwrite<T[]>(n)` 把对象数组和控制块放在同一次分配里，和 `make_shared` 一样减少分配次数。`allocate_shared_for_overwrite` 接受显式分配器，适合 `std::pmr` 或自定义内存资源。

**缓冲区模式。** 加密栈、压缩库和网络协议常常要求“给我一块可写内存，我来填”。分配后立即传给写接口，是 `for_overwrite` 最合适的使用场景；nghttp2 在发送 QUIC 帧和序列化 TLS 会话时都采用这一模式。

**特性测试宏。** `__cpp_lib_smart_ptr_for_overwrite` 在 C++20 下的值是 `202002L`。需要兼容 C++17 时，用宏选择 `for_overwrite` 版本或回退到 `make_unique<T[]>` 加手动填充；不要只检查 `__cplusplus`。

**与 `std::vector` 的分工。** 需要动态长度、后续还要增删元素时用 `vector`；只需要一块固定大小、生命周期跟随智能指针的存储时，`for_overwrite` 更直接，也不会把容量与大小两套状态带进来。

## 真实项目证据

| 项目            | 固定源码                                                                                                                                                                            | 用法                              | 为什么典型                                      |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------- | ----------------------------------------------- |
| nghttp2/nghttp2 | [`src/shrpx_http3_upstream.cc#L1980-L1984`](https://github.com/nghttp2/nghttp2/blob/85e300c79fb6dbcfa9c1013215c8710c1c2cd3d2/src/shrpx_http3_upstream.cc#L1980-L1984)               | 按 `nwrite` 分配 close 帧字节缓冲 | 长度即实际字节数，分配后立刻被 `copy_n` 覆盖    |
| nghttp2/nghttp2 | [`src/shrpx_quic_connection_handler.cc#L537-L541`](https://github.com/nghttp2/nghttp2/blob/85e300c79fb6dbcfa9c1013215c8710c1c2cd3d2/src/shrpx_quic_connection_handler.cc#L537-L541) | 按 Retry 令牌长度分配字节缓冲     | 缓冲区只服务于一次加密栈写入，清零没有语义      |
| nghttp2/nghttp2 | [`src/h2load.cc#L1848-L1850`](https://github.com/nghttp2/nghttp2/blob/85e300c79fb6dbcfa9c1013215c8710c1c2cd3d2/src/h2load.cc#L1848-L1850)                                           | 按 TLS 会话长度分配未初始化数组   | 内容由 `i2d_SSL_SESSION` 完整写入，分配只需容量 |

三条证据来自固定 commit 的生产路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。三处都在分配后立即写入，没有读取未初始化值。

## 陷阱与边界

- **不能读取未初始化的标量。** `make_unique_for_overwrite<int[]>(n)` 的元素值未指定，读它会触发未定义行为；先写入再读取。
- **类类型仍会构造。** 对非平凡类型，`for_overwrite` 与普通 `make_unique` 都会调用默认构造函数，性能差异可能为零；不要为了“更快”盲目替换。
- **需要零值时用另一个 API。** 如果下游假设缓冲区全为 0，继续用 `make_unique<T[]>(n)` 或 `std::vector<T>(n)`，不要用 `for_overwrite` 再加 `fill`。
- **数组长度要自己核对。** 这两个函数不会校验后续写入是否越界；长度来自协议或外部输入时，先确认不会溢出，再传给分配函数。
- **`shared` 版本的生命周期由 `weak_ptr` 延长。** 对象析构了，控制块仍可能因 `weak_ptr` 存在而保留；观察者多时注意这一点。
- **不是 `realloc`。** 扩容仍需重新分配并复制；需要动态增长时用 `vector` 或 `pmr` 容器。
- **C++20 才有。** GCC 11、Clang 16、MSVC 19.28 起提供；只升级编译器而不启用 C++20 模式仍然找不到这些函数。
- **异常安全仍由智能指针保证。** 分配失败抛 `std::bad_alloc`，不会泄漏；但把裸指针从 `release()` 取出后，责任重新回到调用方。

## 库联动

- [std::unique_ptr](cpp11.unique-ptr.md)：`make_unique_for_overwrite` 返回同样的独占所有权，区别只在初始化策略。
- [std::shared_ptr](cpp11.shared-ptr.md)：`make_shared_for_overwrite` 保持单次分配与引用计数语义。
- [std::span](cpp20.span.md)：把 `for_overwrite` 缓冲区交给只读或只写视图时，用 `span` 传递长度，避免再次计算。
- [多态内存资源](cpp17.pmr.md)：`allocate_shared_for_overwrite` 可以配合自定义分配器，把缓冲区纳入内存资源管理。
- [std::construct_at](cpp20.construct-at.md)：需要在已分配存储上显式构造对象时，`construct_at` 与 `for_overwrite` 的“先存储、后构造”思路互补。

## 横向对比

| 方案                                     | 初始化策略 | 所有权       | 适合场景                       |
| ---------------------------------------- | ---------- | ------------ | ------------------------------ |
| `std::make_unique<T[]>(n)`               | 值初始化   | `unique_ptr` | 需要零值或类类型默认构造       |
| `std::make_unique_for_overwrite<T[]>(n)` | 默认初始化 | `unique_ptr` | 缓冲区马上被完整写入           |
| `std::make_shared_for_overwrite<T[]>(n)` | 默认初始化 | `shared_ptr` | 共享缓冲区，且需要单次分配     |
| `new T[n]`                               | 默认初始化 | 手动         | 需要自定义释放逻辑或特殊分配器 |
| `std::vector<T>(n)`                      | 值初始化   | 容器         | 需要动态大小、迭代器与容量管理 |

缓冲区只需一次填充时选 `for_overwrite`；需要零值、动态增长或容器接口时，`vector` 与普通 `make_unique` 更合适。C++20 之前可以用 `make_unique<T[]>` 加 `fill` 模拟，但会多一次遍历。
