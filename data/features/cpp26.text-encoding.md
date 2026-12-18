---
id: cpp26.text-encoding
title: std::text_encoding
standard: C++26
kind: library
category: [字符串]
difficulty: 2
status: final
tier: B
compilers: {gcc: "14", clang: "未支持", msvc: "未支持"}
tags: [字符编码, MIB, 编码名称, UTF-8, 字面量编码]
alternatives: [iconv, ICU, 平台 API, 手写编码名映射]
proposal: P1885R12
last_verified: "2026-12-18"
claims:
  - id: c1
    statement: "可把库内部编码枚举映射为 std::text_encoding 的标准 id 枚举"
    evidence: [ev-simdutf-text-encoding-convert-001]
  - id: c2
    statement: "可用 text_encoding::literal() 检查源字符串字面量编码是否为 UTF-8"
    evidence: [ev-mpunits-text-encoding-literal-002]
---

## 解决什么问题

同一份文本在不同平台、区域设置和编译器选项下可能使用不同字符编码，而传统 C++ 只有窄字符、宽字符和 `std::codecvt` 等零散设施，无法可移植地获知当前编码，也无法把编码名称稳定地传给外部接口。

`std::text_encoding` 在 `<text_encoding>` 中提供统一的编码标识：既能用 MIBenum 编号或标准名称构造，也能查询系统环境与源文件字面量的编码，并以稳定编号和名称与标准接口对接。它只描述编码，不负责转码。

## 基础用法

<!-- compile -->

```cpp
#include <cstdio>
#include <version>

#if defined(__cpp_lib_text_encoding) && __cpp_lib_text_encoding >= 202306L
#include <text_encoding>
#endif

int main() {
#if defined(__cpp_lib_text_encoding) && __cpp_lib_text_encoding >= 202306L
  std::text_encoding utf8(std::text_encoding::id::UTF8);
  std::puts(utf8.name());
  std::printf("%d\n", static_cast<int>(std::text_encoding::literal().mib() ==
                                       std::text_encoding::id::UTF8));
#else
  std::puts("text_encoding unavailable");
#endif
}
```

`std::text_encoding::id` 是标准化的编码编号枚举（如 `UTF8`、`UTF16LE`、`UTF32BE`、`ISOLatin1`、`unknown`）。`mib()` 返回对象对应的 `id`，`name()` 返回主名称，`aliases()` 返回别名视图；静态成员 `literal()` 返回源字符串字面量编码，`environment()` 返回运行环境编码。

## 真实项目证据

| 项目           | 位置                                                                                                                                                                                             | 用法                                                                         | 为什么典型                                                                    |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| simdutf        | [`include/simdutf/encoding_types.h#L78-L92`](https://github.com/simdutf/simdutf/blob/59589cd3df6823cbfdbd253cde3377e7c3e1fe9b/include/simdutf/encoding_types.h#L78-L92)                          | 把内部编码枚举映射为 `std::text_encoding(id::...)` 标准对象                  | 展示库对外接口采用标准编码枚举，并被 `SIMDUTF_HAS_STD_TEXT_ENCODING` 开关保护 |
| mpusz/mp-units | [`src/core/include/mp-units/bits/text_tools.h#L108-L112`](https://github.com/mpusz/mp-units/blob/27d2def9082ce00d7eb4f75695dbead4a748f23f/src/core/include/mp-units/bits/text_tools.h#L108-L112) | 用 `literal().mib() != id::UTF8` 判断字面量编码，非 UTF-8 时回退到可移植文本 | 展示在输出 Unicode 单位符号前检查字面量编码，避免按错误编码拷贝字符           |

两条证据均为 `manual` 级生产路径。工具链支持面尚窄，页面按 B 级收录。

## 陷阱与边界

- **它描述编码，不执行转码。** `std::text_encoding` 不提供字符串编码转换；实际转换仍需 `iconv`、ICU 或平台 API，然后可用它统一描述源与目标编码。
- **名称与别名由实现提供。** MIBenum 编号是跨实现的稳定标识，但 `name()`、`aliases()` 的具体字符串集合与顺序由实现决定；比较编码时应比较 `mib()` 或 `id`，而不是硬编码拼写或依赖别名列表顺序。
- **`literal()` 反映执行字符集。** 它返回的是源字符串字面量在翻译时的编码，受编译器选项与源文件编码影响，不等于运行环境编码；判断环境编码应用 `environment()`。
- **未知编码要处理。** 通过名称构造或识别编码时可能得到 `id::unknown`，涉及外部数据交换的代码应显式检查并拒绝或回退。
- **工具链支持有限。** 据 cppreference，目前仅 GCC 14 起提供，Clang 与 MSVC 尚未支持；代码应以 `__cpp_lib_text_encoding`（202306L）门控并保留回退路径。

## 横向对比

| 方案                          | 标准可移植标识   | 支持枚举系统编码 | 执行转码 | 主要代价                                       |
| ----------------------------- | ---------------- | ---------------- | -------- | ---------------------------------------------- |
| `std::text_encoding`（C++26） | 是               | 是               | 否       | 编译器支持有限，需与转码库配合使用             |
| iconv / ICU                   | 否（库内自定义） | 部分             | 是       | 跨平台构建依赖，接口与数据体积较大             |
| 平台 API                      | 否               | 是               | 部分     | 代码不可移植，编码名称与行为随平台变化         |
| 手写编码名映射                | 否               | 否               | 否       | 维护别名与平台差异成本高，容易与标准编号不一致 |

跨标准演进：C++26 通过 P1885 引入统一的编码描述类型，先解决“识别与命名编码”的可移植性问题，实际转码仍由外部库或平台能力承担。
