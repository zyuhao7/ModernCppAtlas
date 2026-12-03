---
id: cpp23.string-contains
title: std::string::contains 与 string_view::contains
standard: C++23
kind: library
category: [字符串]
difficulty: 1
status: final
tier: A
compilers: {gcc: "11", clang: "12", msvc: "19.30"}
tags: [string, contains, string_view, 子串查找, 可读性]
alternatives: [find != npos, starts_with/ends_with, std::search, std::regex]
proposal: P1679R3
last_verified: "2026-12-03"
claims:
  - id: c1
    statement: "用 string::contains(char) 判断参数中是否出现空格或制表符"
    evidence: [ev-hyprland-string-contains-char-001]
  - id: c2
    statement: "拼接后的请求路径用 contains 判断是否走 instances 分支"
    evidence: [ev-hyprland-string-contains-literal-002]
  - id: c3
    statement: "截掉固定前缀后对子串用 contains 解析附加标志"
    evidence: [ev-hyprland-string-contains-substr-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

判断一个字符串里是否包含另一个子串，C++20 之前的标准写法是 `s.find(part) != std::string::npos`。这个表达式把“存在性”问题编码成“位置不等于特殊值”，读代码时要先在大脑里翻译一次；漏写 `!= npos`、把 `npos` 当成合法位置、或在 `if` 里误用 `find` 返回值都是常见错误。

C++20 为字符串补上了 `starts_with` 与 `ends_with`，但只覆盖两端。C++23 的 P1679R3 增加 `contains`，为 `std::basic_string` 和 `std::basic_string_view` 提供字符串视图、字符和 C 字符串三种重载。它返回 `bool`，把“是否包含”直接写进接口，同时保留 `find` 用于需要位置的场景。

## 基础用法

三个重载分别接受 `basic_string_view`、单个字符和以空字符结尾的字符串。

<!-- compile -->

```cpp
#include <iostream>
#include <string>
#include <string_view>

int main() {
  std::cout << std::boolalpha;

  const std::string url = "https://example.com/instances";
  std::cout << "[1] scheme = " << url.contains("https://") << '\n';
  std::cout << "[2] slash = " << url.contains('/') << '\n';
  std::cout << "[3] missing = " << url.contains("missing") << '\n';

  const std::string_view view = url;
  std::cout << "[4] view = " << view.contains("example") << '\n';

  const std::string empty;
  std::cout << "[5] empty = " << empty.contains("") << '\n';
}
```

输出 `true true false true true`。完整示例见 [`examples/cpp23/string_contains.cpp`](../../examples/cpp23/string_contains.cpp)，五个场景的输出为：

```text
[1] scheme = true
[2] slash = true
[3] missing = false
[4] view = true
[5] empty = true
```

场景 1 与 2 分别走 C 字符串重载和字符重载，场景 3 说明不存在的子串返回 `false`，场景 4 在 `string_view` 上做同样的查询，场景 5 说明空字符串包含空子串，这是 `find("")` 返回 0 的直接结果。

## 进阶用法

**三个重载都等价于 `find(x) != npos`。** 标准规定 `contains` 就是这一表达式的封装，因此复杂度、空串语义和字符匹配规则与 `find` 完全一致。它不引入新的匹配算法，也不改变大小写敏感性。

**字符重载适合分隔符判断。** `s.contains('\t')` 比 `s.find('\t') != npos` 更直接，也不会把 `char` 提升成整数后错误匹配。字符重载对字符串中的任意位置生效，包括内嵌的 `'\0'`，这一点与接受 C 字符串的重载不同。

**视图版本不复制。** `std::string_view::contains` 接受任意 `string_view`，调用方可以用 `substr`、指针加长度或字面量构造视图而无需分配。需要反复查询同一段文本时，先绑定一个 `string_view` 再调用，能避免临时 `std::string`。

**需要位置时仍用 `find`。** `contains` 只回答存在性。若还要取得首次出现位置、从某个偏移继续搜索，或区分 `npos` 与其他返回值，应继续使用 `find`、`rfind` 或 `find_first_of`，不要为了可读性丢掉必要信息。

**特性测试宏。** `__cpp_lib_string_contains` 在 C++23 下的值是 `202011L`。需要兼容 C++20 时，可以用宏选择 `contains` 或 `find(...) != npos` 的回退实现；只检查 `__cplusplus >= 202302L` 不足以保证标准库已经实现。

**与前后缀检查组合。** `starts_with`、`ends_with` 和 `contains` 分别表达边界与任意位置，三者返回类型一致，可以在同一组条件里组合。对路径、协议头或命令行参数做快速筛选时，这种组合比正则表达式更轻。

## 真实项目证据

| 项目            | 固定源码                                                                                                                                                                    | 用法                                   | 为什么典型                                           |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------- | ---------------------------------------------------- |
| hyprwm/Hyprland | [`src/Compositor.cpp#L851-L853`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/Compositor.cpp#L851-L853)                             | 用 `contains(char)` 检查空格与制表符   | 函数先判断无分隔符就原样返回，条件与业务语义同形     |
| hyprwm/Hyprland | [`hyprctl/src/main.cpp#L488-L492`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/hyprctl/src/main.cpp#L488-L492)                         | 格式化后的请求路径用 `contains` 分派   | 完整路径拼接完成后按子串选择处理分支，避免手写 find  |
| hyprwm/Hyprland | [`src/state/workspace/Resolver.cpp#L151-L153`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/state/workspace/Resolver.cpp#L151-L153) | 对 `substr` 结果用 `contains` 解析标志 | 截掉固定前缀后依次检查两个字符，两个判断保持同一形状 |

三条证据来自固定 commit 的生产路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。

## 陷阱与边界

- **需要 C++23 标准库。** GCC 11、Clang 12、MSVC 19.30 起提供；只升级编译器而不启用 `-std=c++23` 仍然找不到成员函数。
- **空子串永远返回 `true`。** `s.contains("")` 等价于 `find("") != npos`，而 `find("")` 返回 0。不要用它判断字符串非空，非空判断应写 `!s.empty()`。
- **C 字符串重载在内嵌空字符处截断。** `contains("a\0b")` 只看到 `"a"`；要搜索含 `'\0'` 的片段，用 `string_view` 并显式给出长度。
- **大小写敏感且不做规范化。** `contains("HTTP")` 与 `contains("http")` 是不同查询；需要大小写无关匹配时，先统一大小写或使用专门的搜索算法。
- **不提供词边界。** `contains("cat")` 会命中 `"concatenate"`；需要整词匹配时不能用 `contains` 代替解析。
- **视图生命周期仍需管理。** `std::string_view` 不拥有字符，绑定到临时字符串后继续使用会悬垂。`contains` 只读取调用期间的视图，不会延长底层对象的生命周期。
- **C++20 没有该成员。** 若项目同时支持 C++20 与 C++23，条件编译应检查 `__cpp_lib_string_contains`，不要假设所有 C++23 编译器都已实现。
- **不是高性能多模式搜索。** 单次查询是线性扫描；需要在大量文本中反复搜索多个模式时，应考虑专门的字符串搜索算法或索引结构。

## 库联动

- [starts_with 与 ends_with](cpp20.string-starts-ends-with.md)：边界检查与任意位置检查互补，三者都返回 `bool`。
- [字符串视图](cpp17.string-view.md)：`string_view::contains` 避免为查询构造临时字符串，是只读扫描的默认选择。
- [范围算法](cpp20.ranges.md)：需要在字符范围而不是子串上做存在性判断时，转到 `std::ranges` 的查找算法。
- [ranges::contains](cpp23.ranges-contains.md)：比较对象是单个元素时用范围版本，比较对象是子串时用字符串版本。
- [std::format](cpp20.format.md)：拼接和格式化生成查询串时，先在 `std::string` 上完成，再用 `contains` 做轻量判断。

## 横向对比

| 写法                | 返回类型 | 是否需要位置 | 空子串语义    | 主要限制                     |
| ------------------- | -------- | ------------ | ------------- | ---------------------------- |
| `s.contains(x)`     | `bool`   | 否           | 总是 `true`   | 仅 C++23 起                  |
| `s.find(x) != npos` | `bool`   | 否           | 总是 `true`   | 模板样板长，容易写错比较     |
| `s.starts_with(x)`  | `bool`   | 否           | 空串为 `true` | 只检查开头                   |
| `s.ends_with(x)`    | `bool`   | 否           | 空串为 `true` | 只检查结尾                   |
| `std::search`       | 迭代器   | 是           | 返回首位置    | 需要迭代器对，表达更底层     |
| `std::regex_search` | `bool`   | 可取得匹配   | 视模式而定    | 编译与运行开销大，语义更复杂 |

只问“有没有”时用 `contains`；需要位置、偏移或多种匹配模式时回到 `find` 或专门算法。空子串与内嵌空字符是两个最容易踩的边界，写测试时应各覆盖一次。
