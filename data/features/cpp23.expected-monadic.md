---
id: cpp23.expected-monadic
title: std::expected 的 monadic 操作
standard: C++23
kind: library
category: [错误处理, 函数式]
difficulty: 2
status: final
tier: A
compilers: {gcc: "13", clang: "17", msvc: "19.36"}
tags: [expected, and_then, transform, transform_error, or_else, 错误处理]
alternatives: ["if 加提前 return", "tl::expected", "异常", "std::optional"]
proposal: P2505R5
last_verified: "2026-12-05"
claims:
  - id: c1
    statement: "配置项解析后用 and_then 校验范围，失败返回 std::unexpected"
    evidence: [ev-nghttp2-expected-monadic-and-then-001]
  - id: c2
    statement: "解析结果用 transform 仅在成功路径写入配置字段"
    evidence: [ev-nghttp2-expected-monadic-transform-002]
  - id: c3
    statement: "日志级别解析链用 transform_error 统一补充错误日志"
    evidence: [ev-nghttp2-expected-monadic-transform-error-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

`std::expected<T, E>` 把“成功值或错误”放进一个返回类型，但调用方仍要为每一步写检查。解析一个配置项通常要串联多个步骤：解析数字、校验范围、写入字段；每一步都可能失败，传统写法在每步之后插入 `if (!result) return result;`，真正的业务逻辑被错误处理切碎。

P2505R5 为 `std::expected` 增加 monadic 操作：`and_then`、`transform`、`or_else`、`transform_error`。它们把“有值时做什么、出错时做什么”编码进链式调用，错误自动短路，不需要在调用点重复解包。返回值仍是 `expected`，调用方保留完整错误信息。

## 基础用法

`transform` 只在成功路径调用回调，并把结果重新包进 `expected`；`and_then` 的回调本身返回 `expected`，用于继续可能失败的操作。

<!-- compile -->

```cpp
#include <charconv>
#include <expected>
#include <iostream>
#include <string>
#include <string_view>
#include <system_error>

std::expected<int, std::string> parse_positive(std::string_view text) {
  int value = 0;
  auto [ptr, ec] =
      std::from_chars(text.data(), text.data() + text.size(), value);
  if (ec != std::errc{} || ptr != text.data() + text.size()) {
    return std::unexpected{std::string{"not an integer: "} +
                           std::string{text}};
  }
  if (value <= 0) {
    return std::unexpected{std::string{"not positive: "} + std::string{text}};
  }
  return value;
}

int main() {
  auto doubled = parse_positive("21").transform([](int v) { return v * 2; });
  std::cout << doubled.value_or(-1) << '\n';

  auto failed = parse_positive("0").transform([](int v) { return v * 2; });
  std::cout << failed.error() << '\n';
}
```

输出为 `42` 和 `not positive: 0`。第二个 `transform` 没有执行：上游已经是错误值，链式调用直接带着原错误返回。

完整示例见 [`examples/cpp23/expected_monadic.cpp`](../../examples/cpp23/expected_monadic.cpp)，六个场景的输出为：

```text
[1] doubled: 42
[2] halved: 6
[3] parse error: not an integer: abc
[4] range error: not positive: 0
[5] recovered: 7
[6] mapped error: invalid input: not positive: 0
```

场景 1 用 `transform` 变换成功值；场景 2 用 `and_then` 串联一个可能失败的除法；场景 3 与 4 分别得到解析错误和范围错误；场景 5 用 `or_else` 从错误中恢复；场景 6 用 `transform_error` 改写错误文本。

## 进阶用法

**`and_then` 负责扁平化。** 回调必须返回 `std::expected<U, E>`，链的结果是 `expected<U, E>`，不会出现嵌套的 `expected<expected<...>>`。如果下一步不会失败，用 `transform` 更直接；它的回调返回普通值，库负责包装。

**`transform` 的回调可以返回 `void`。** 此时结果是 `expected<void, E>`，适合“成功时写配置、失败时传错误”的副作用场景。nghttp2 的配置解析就大量使用这种形式。

**错误通道单独处理。** `transform_error` 只在上游出错时调用，返回值可以换一种错误类型；`or_else` 则从错误中恢复，回调返回新的 `expected`。两者都不会触碰成功值。

**短路是逐次发生的。** 链上的每个操作只处理自己那一侧：成功值不触发 `transform_error`，错误值不触发 `transform` 或 `and_then`。副作用因此天然只在对应分支执行。

**`expected<void, E>` 也能参与链式调用。** 对 void 特化，`and_then` 和 `transform` 的回调不接受参数；这让“校验后继续”的流程保持同一种写法。

**操作是立即求值的。** 每次调用都会构造一个新的 `expected`，不像 ranges 视图那样延迟。链很长时中间对象会被移动，但不会保留整条调用链。

**错误类型不匹配时先转换。** `and_then` 要求回调返回相同错误类型的 `expected`；需要换错误类型时，用 `transform_error` 或 `or_else` 显式转换，而不是让编译器猜测。

**特性测试宏。** `std::expected` 对应 `__cpp_lib_expected >= 202202L`；monadic 操作要求 `202211L`。只检查 `__cplusplus` 无法区分实现了基础类型但没有 monadic 操作的旧标准库。

## 真实项目证据

| 项目            | 固定源码                                                                                                                                              | 用法                                           | 为什么典型                         |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- | ---------------------------------- |
| nghttp2/nghttp2 | [`src/shrpx_config.cc#L3172-L3183`](https://github.com/nghttp2/nghttp2/blob/85e300c79fb6dbcfa9c1013215c8710c1c2cd3d2/src/shrpx_config.cc#L3172-L3183) | 解析 worker 数量后用 `and_then` 校验上限       | 解析与校验串成一条链，失败自动短路 |
| nghttp2/nghttp2 | [`src/shrpx_config.cc#L3190-L3194`](https://github.com/nghttp2/nghttp2/blob/85e300c79fb6dbcfa9c1013215c8710c1c2cd3d2/src/shrpx_config.cc#L3190-L3194) | 成功解析后 `transform` 写入配置字段            | 回调返回 void，错误原样传播        |
| nghttp2/nghttp2 | [`src/shrpx_config.cc#L3196-L3202`](https://github.com/nghttp2/nghttp2/blob/85e300c79fb6dbcfa9c1013215c8710c1c2cd3d2/src/shrpx_config.cc#L3196-L3202) | 值通道 `transform`，错误通道 `transform_error` | 两个通道分别处理，错误类型保持不变 |

三条证据来自固定 commit 的生产配置解析路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。三处都依赖 monadic 操作短路，而不是在调用点逐层检查。

## 陷阱与边界

- **`and_then` 不能返回裸值。** 回调必须返回 `expected`；只做值变换时用 `transform`，否则会得到编译错误或意外的嵌套类型。
- **`transform` 不会自动展平。** 回调返回 `expected` 时，结果是 `expected<expected<...>>`；需要继续失败传播时改用 `and_then`。
- **错误类型要对齐。** `and_then`、`or_else` 对错误类型有要求；混用不同错误类型时先显式映射，避免隐式转换掩盖问题。
- **短路会跳过副作用。** 把日志或资源释放放在 `transform` 里时，要意识到错误路径不会执行；需要两条路径都执行时写在链外。
- **`.value()` 会抛异常。** 没有值时抛 `std::bad_expected_access`；不打算处理异常时先用 `has_value()`、`value_or()` 或 `operator bool` 判断。
- **`operator*` 不检查状态。** 对没有值的 `expected` 解引用是未定义行为；`operator->` 同理。
- **回调按值捕获要谨慎。** 链上的回调通常按值捕获配置指针等轻量对象；捕获大对象或引用时要确认生命周期覆盖整条链。
- **编译器支持不等于标准库可用。** Clang 17/18 搭配旧版 libstdc++ 时可能没有定义 `__cpp_lib_expected`，monadic 操作随之缺失；示例用特性测试宏回退到显式分支，移植时先检查宏。
- **C++23 才有。** GCC 13、Clang 17、MSVC 19.36 起提供 monadic 操作；C++17 项目只能用 `tl::expected` 等兼容库。

## 库联动

- [std::expected](cpp23.expected.md)：基础类型与构造函数；monadic 操作建立在其上。
- [std::optional](cpp17.optional.md)：C++23 也为 `optional` 提供 `and_then`、`transform`、`or_else`，但没有错误信息。
- [std::variant](cpp17.variant.md)：需要在多个成功类型之间切换时用 `variant`；`expected` 只表达成功或一种错误。
- [std::error_code](cpp11.error-code.md)：`expected<T, std::error_code>` 把系统错误码和值放进同一个返回类型。
- [std::from_chars](cpp17.charconv.md)：无异常解析，失败时返回 `errc`，很适合作为 `expected` 链的起点。

## 横向对比

| 方案               | 错误如何传播     | 调用点形态             | 适合场景                 |
| ------------------ | ---------------- | ---------------------- | ------------------------ |
| `if` 加提前返回    | 每步手动检查     | 错误处理与业务逻辑交错 | 步骤少、需要精细控制     |
| `expected` monadic | 链式短路         | 一条表达式完成多步     | 多步解析、校验、转换     |
| `tl::expected`     | 与标准 API 类似  | 同上                   | 需要兼容 C++17           |
| 异常               | 栈展开           | 只写成功路径           | 错误罕见、允许异常       |
| `std::optional`    | 没有错误信息     | 只表达“有/无”          | 失败原因不重要           |
| `std::error_code`  | 返回值携带错误码 | 需要额外的值返回通道   | C 风格 API、底层系统调用 |

需要携带错误信息并在多步之间自动短路时，优先用 `expected` 的 monadic 操作；错误原因不重要时用 `optional`；异常可接受且错误罕见时，`expected` 的显式错误通道反而不是负担。
