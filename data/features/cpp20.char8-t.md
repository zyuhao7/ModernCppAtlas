---
id: cpp20.char8-t
title: char8_t 与 UTF-8 字符串
standard: C++20
kind: both
category: [类型系统, 字符串]
difficulty: 2
status: final
tier: A
compilers: {gcc: "9", clang: "16", msvc: "19.22"}
tags: [char8_t, UTF-8, u8string, 字符串字面量, Unicode]
alternatives: [const char*, std::string, char16_t, char32_t, wchar_t]
proposal: P0482R6
last_verified: "2026-12-03"
claims:
  - id: c1
    statement: "用 __cpp_char8_t 守卫，为格式化库的代码单元判定增加 char8_t 特化"
    evidence: [ev-fmt-char8-unit-001]
  - id: c2
    statement: "C++20 分支用 std::u8string_view 重新解释内部 UTF-8 字节并构造文件路径"
    evidence: [ev-nlohmann-char8-path-002]
  - id: c3
    statement: "编译期单位符号用 consteval 构造函数接收 char8_t 数组保存 UTF-8 文本"
    evidence: [ev-mpunits-char8-symbol-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

C++11 引入 `u8"..."` 字面量，但它的类型是 `const char[]`，与普通窄字符串完全相同。编译器无法区分“这是 UTF-8 字节”和“这是本地编码字节”，重载决议、模板约束和接口设计都只能靠约定。把 UTF-8 与 `std::string` 混用时，任何接受 `const char*` 的函数都能悄悄接收它，编码错误要等到运行时才发现。

C++20 的 P0482R6 引入独立类型 `char8_t`：它与 `unsigned char` 同宽、同对齐，但对指针和字符串不提供隐式转换。`u8"..."` 的类型随之变为 `const char8_t[N]`，标准库补充 `std::u8string` 与 `std::u8string_view`。源码里“这是一串 UTF-8 代码单元”从此由类型系统表达，接口可以显式选择接收或拒绝它。

## 基础用法

`char8_t` 是独立的整数类型，`u8` 前缀的字面量产生 `const char8_t[]`。

<!-- compile -->

```cpp
#include <iostream>
#include <string>
#include <string_view>
#include <type_traits>

int main() {
  const char8_t* literal = u8"λ";
  std::u8string word = literal;

  std::cout << std::boolalpha;
  std::cout << "[1] code units = " << word.size() << '\n';
  std::cout << "[2] first byte = " << static_cast<unsigned>(word[0]) << '\n';
  std::cout << "[3] literal is char8_t = "
            << std::is_same_v<
                   std::remove_cv_t<std::remove_pointer_t<decltype(literal)>>,
                   char8_t> << '\n';

  std::u8string_view view = word;
  std::cout << "[4] view size = " << view.size() << '\n';
  std::cout << "[5] u8 pointer to char pointer = "
            << std::is_convertible_v<const char8_t*, const char*> << '\n';
}
```

输出 `2 206 true 2 false` 对应的五行结果。完整示例见 [`examples/cpp20/char8_t.cpp`](../../examples/cpp20/char8_t.cpp)，五个场景的输出为：

```text
[1] code units = 2
[2] first byte = 206
[3] literal is char8_t = true
[4] view size = 2
[5] u8 pointer to char pointer = false
```

`λ` 的 UTF-8 编码是两个字节，所以 `size()` 为 2，首字节是 `0xCE`（十进制 206）。场景 3 说明 `u8` 字面量元素的类型确实是 `char8_t`，场景 4 把这个 `u8string` 绑定为视图，场景 5 说明 `const char8_t*` 不能隐式转换成 `const char*`。

## 进阶用法

**代码单元不等于字符。** `char8_t` 保存的是 UTF-8 编码单元，一个用户可见字符可能占 1 到 4 个字节。`size()` 返回字节数，按字符切分、统计字形或做大小写转换都需要 Unicode 算法，不能按 `char8_t` 逐个处理。

**字符串层面不隐式转换。** `std::u8string` 不能直接赋给 `std::string`，`const char8_t*` 也不能隐式转换为 `const char*`。需要与旧接口交互时，用 `std::string(reinterpret_cast<const char*>(u8s.data()), u8s.size())` 明确复制字节，或在边界处统一使用 `std::span<const std::byte>` 表达“原始字节”。

**文件路径有专门路径。** C++20 弃用了 `std::filesystem::u8path`，改为直接用 `std::u8string` 或 `std::u8string_view` 构造 `std::filesystem::path`。这样源码里的 UTF-8 字面量不需要先降级到窄字符串，路径转换的编码责任落在文件系统实现上。

**标量仍参与整型运算。** `char8_t` 本身是整数类型，可以做算术、比较和整型提升。类型系统限制的是指针与字符串的隐式转换，不是禁止把它当数字使用。检查字节值时通常先 `static_cast<unsigned>`，避免按字符打印产生不可读输出。

**两个特性测试宏。** `__cpp_char8_t`（`201811L`）表示语言类型可用，`__cpp_lib_char8_t`（`201907L`）表示标准库的 `u8string`、`u8string_view` 及容器支持完整。只检查前者可能在旧标准库上遇到缺少别名的编译错误，条件编译应同时确认两者。

**Clang 的启用历史。** Clang 7 起支持 `char8_t`，但 C++20 模式默认开启要到 Clang 8；更早版本需要 `-fchar8_t`。标准库侧的完整支持更晚，Clang 16 才把 `__cpp_lib_char8_t` 补齐，所以 `compilers` 字段取的是库支持版本。

## 真实项目证据

| 项目           | 固定源码                                                                                                                                                                                                     | 用法                                      | 为什么典型                                                |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------- | --------------------------------------------------------- |
| fmtlib/fmt     | [`include/fmt/base.h#L923-L931`](https://github.com/fmtlib/fmt/blob/1be298e1bd68957e4cd352e1f676f00e07dcfb57/include/fmt/base.h#L923-L931)                                                                   | 特性宏守卫下为 `char8_t` 增加代码单元特化 | 同一份头文件要同时服务 C++17 与 C++20，宏决定特化是否存在 |
| nlohmann/json  | [`include/nlohmann/detail/conversions/from_json.hpp#L543-L547`](https://github.com/nlohmann/json/blob/55f93686c01528224f448c19128836e7df245f72/include/nlohmann/detail/conversions/from_json.hpp#L543-L547)  | C++20 下用 `u8string_view` 构造文件路径   | 旧接口 `u8path` 被弃用后，库需要显式的 UTF-8 路径迁移路径 |
| mpusz/mp-units | [`src/core/include/mp-units/framework/symbol_text.h#L124-L130`](https://github.com/mpusz/mp-units/blob/27d2def9082ce00d7eb4f75695dbead4a748f23f/src/core/include/mp-units/framework/symbol_text.h#L124-L130) | `consteval` 构造函数接收 `char8_t` 数组   | 单位符号在编译期解析，UTF-8 文本与可移植文本各保留一份    |

三条证据来自固定 commit 的生产路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。

## 陷阱与边界

- **C++17 源码会直接断裂。** 同一个 `u8"text"` 在 C++17 下是 `const char[]`，在 C++20 下是 `const char8_t[]`。把结果赋给 `const char*`、传给 `std::string` 或用于旧式字符串重载的代码，升级标准后都需要显式转换。
- **不要用 `reinterpret_cast` 绕过类型系统。** `char8_t*` 转 `char*` 可以编译，但会让后续代码重新失去编码信息；只在复制字节的边界处做一次，并立即交给有明确编码约定的接口。
- **`size()` 不是字符数。** UTF-8 是变长编码，截断、反转或按索引取“第 n 个字符”都会破坏多字节序列。这些操作需要 Unicode 库或专门的视图。
- **标量转换仍然存在。** `char8_t` 可以隐式提升为 `int`，也可以显式转成 `char`；类型安全只覆盖字符串与指针层面，不代表任意整数运算都有编码含义。
- **字符串拼接不跨类型。** `std::u8string` 与 `std::string` 没有共同的拼接重载，`u8"a" "b"` 之外的混合写法通常无法编译；转换要在拼接前完成。
- **标准库支持可能滞后。** 只定义 `__cpp_char8_t` 不代表 `std::u8string` 可用；同时检查 `__cpp_lib_char8_t`，并把 `compilers` 下限理解为库支持下限。
- **输出流不直接支持。** `std::cout << u8"text"` 没有匹配的重载；打印调试信息时应转换字节或逐个输出无符号值，不要把 `char8_t*` 当成 `const char*`。
- **源文件编码影响字面量。** `u8"λ"` 的代码单元由源文件实际编码决定，构建系统必须保证源文件按 UTF-8 读取，否则编译结果与预期字节不同。
- **`u8path` 已弃用。** C++20 起应直接用 `u8string` 构造 `path`；继续调用 `u8path` 会收到弃用诊断，并在未来标准中消失。

## 库联动

- [字符串视图](cpp17.string-view.md)：`std::u8string_view` 与 `std::string_view` 形状相同，但元素类型为 `char8_t`，不能互相赋值。
- [文件系统](cpp17.filesystem.md)：C++20 起 `std::filesystem::path` 可直接接收 `u8string`，替代被弃用的 `u8path`。
- [原始字符串字面量](cpp11.raw-string-literals.md)：`u8R"(...)"` 同时获得原始文本与 `char8_t` 元素类型，适合嵌入多行 UTF-8 内容。
- [std::byte](cpp17.byte.md)：需要把 UTF-8 文本当原始字节处理时，`std::byte` 比 `char` 更能表达“不解释编码”。
- [std::format](cpp20.format.md)：格式化接口的字符类型参数与 `char8_t` 交互有限，跨编码输出通常要先转换成 `std::string`。

## 横向对比

| 类型       | 编码含义           | `u8` 字面量元素  | 典型宽度 | 主要限制                               |
| ---------- | ------------------ | ---------------- | -------- | -------------------------------------- |
| `char`     | 本地编码或原始字节 | 否（C++20 前是） | 1 字节   | 无法区分数值与文本，编码靠约定         |
| `char8_t`  | UTF-8 代码单元     | 是               | 1 字节   | 仅 C++20 起，旧接口需要显式转换        |
| `char16_t` | UTF-16 代码单元    | 否               | 2 字节   | 代理对使字符计数仍不等长               |
| `char32_t` | Unicode 码点       | 否               | 4 字节   | 存储体积大，与 UTF-8 互转需要算法      |
| `wchar_t`  | 平台相关宽字符     | 否               | 平台相关 | 宽度和编码随平台变化，不适合跨平台交换 |

需要把“UTF-8 文本”写进类型系统时用 `char8_t`；只是透传二进制数据或与旧 C 接口交互时，继续用 `char` 或 `std::byte` 更直接。升级到 C++20 前要先盘点所有接收 `u8` 字面量的窄字符串接口，把隐式转换改成语义明确的边界转换。
