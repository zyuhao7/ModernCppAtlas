---
id: cpp26.embed
title: "#embed 前置指令嵌入文件资源"
standard: C++26
kind: language
category: [语法, 编译期计算]
difficulty: 2
status: final
tier: B
compilers: {gcc: "15", clang: "19", msvc: "未支持"}
tags: ["#embed", 文件资源, 编译期, 特性宏, 预处理器]
alternatives: [xxd 生成头文件, CMake 资源脚本, 运行时读取文件, objcopy]
proposal: P1967R14
last_verified: "2026-12-28"
claims:
  - id: c1
    statement: "可在支持 #embed 的实现上把文件字节直接展开到 constexpr 字符数组，无需生成源码或运行时读取"
    evidence: [ev-hyprland-embed-default-config-001]
  - id: c2
    statement: "可用 __cpp_pp_embed 特性宏与 #embed 配合，让旧编译器保留不嵌入资源的回退路径"
    evidence: [ev-simdjson-embed-compile-time-json-002]
---

## 解决什么问题

把配置文件、着色器、脚本、图标或测试数据嵌进可执行文件时，传统做法是运行 `xxd -i`、`objcopy` 或在构建系统里生成头文件，再交给编译器包含。这会引入额外的构建步骤和生成代码，且生成结果难以阅读。

C++26 通过 P1967R14 引入 `#embed` 前置指令：`#embed "file"` 在预处理阶段读取文件，把每个字节展开成整数常量序列，可直接放入数组初始化列表。资源仍来自源码里的 `#embed` 行，无需生成中间文件，也不在运行时做文件 I/O。

## 基础用法

以下片段检查 `__cpp_pp_embed` 特性宏；真正使用 `#embed` 的代码放在后面说明，避免在不支持该指令的 CI 工具链上让带标记的片段编译失败。

<!-- compile -->

```cpp
#include <cstdio>
#include <version>

int main() {
#if defined(__cpp_pp_embed) && __cpp_pp_embed >= 202502L
  std::puts("embed available");
#else
  std::puts("embed unavailable");
#endif
}
```

实际嵌入资源时，把 `#embed` 写进数组初始化列表：

```cpp
inline constexpr char config_text[] = {
#embed "default_config.lua"
};

static_assert(sizeof(config_text) > 0);
```

`#embed` 的 `limit`、`prefix`、`suffix`、`if_empty` 参数可控制读取长度、前置/后置分隔符和空文件处理；`__has_embed` 可在预处理阶段判断某个文件能否嵌入，常用于条件编译。

## 真实项目证据

| 项目              | 位置                                                                                                                                                                                                      | 用法                                                                     | 为什么典型                                                           |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ | -------------------------------------------------------------------- |
| hyprwm/Hyprland   | [`src/config/lua/DefaultConfig.hpp#L14-L16`](https://github.com/hyprwm/Hyprland/blob/0aa6745f705f2c4b0a5004eb019ef76e5bbdb426/src/config/lua/DefaultConfig.hpp#L14-L16)                                   | 用 `#embed` 把默认 Lua 配置文件直接展开到 `constexpr char` 数组          | 生产代码把示例配置随二进制分发，避免构建期生成源码和运行时读文件     |
| simdjson/simdjson | [`tests/compile_time/compile_time_json_tests.cpp#L710-L723`](https://github.com/simdjson/simdjson/blob/e1aec421bdbb6c0c177ba2c7c8ebb353faa11f5b/tests/compile_time/compile_time_json_tests.cpp#L710-L723) | 用 `__cpp_pp_embed` 门控 `#embed`，把 JSON 样例嵌入 `constexpr` 字节数组 | 编译期测试既验证嵌入资源，又通过特性宏兼容不支持 `#embed` 的旧编译器 |

两条证据均为 `manual` 级。第一条是生产路径，第二条是测试路径，按 B 级收录；当前 CI 的 GCC 14 / Clang 18 尚未完整支持，因此基础片段只做宏检测。

## 陷阱与边界

- **文件路径在预处理阶段解析。** `#embed` 的搜索规则与 `#include` 类似，相对路径以当前源文件为基准；构建时若复制源码或改变工作目录，需要同时保证资源文件的相对位置。
- **展开结果是整数序列，不是字符串字面量。** 未指定 `limit` 时，数组元素类型由目标数组决定；若直接初始化 `const char` 数组且文件末尾没有空字符，别把它当以 `\0` 结尾的 C 字符串使用。
- **用特性宏与 `__has_embed` 门控。** 据 cppreference，GCC 15、Clang 19\* 提供支持，Clang 可能以扩展形式给出警告，MSVC 尚未支持；库代码应以 `__cpp_pp_embed`（202502L）或 `__has_embed` 保护并保留回退资源。
- **可嵌入资源受编译期限制。** 某些实现有文件大小上限或对二进制内容有额外诊断；嵌入大文件会增加编译内存与二进制体积，需评估是否值得放进可执行文件。
- **构建可重现性与依赖追踪。** 构建系统需把被嵌入文件当作依赖跟踪，否则修改资源后可能不触发重新编译；跨平台路径分隔符与文件权限也应在构建脚本中统一。
- **空文件与参数错误要处理。** 空文件会展开为零个元素，可能导致数组长度为零；`if_empty` 可指定替代内容，`limit` 超过文件长度或非法参数会触发诊断。

## 横向对比

| 方案                   | 无需额外构建步骤 | 编译期字节序列 | 保留可读源码 | 主要代价                              |
| ---------------------- | ---------------- | -------------- | ------------ | ------------------------------------- |
| `#embed`（C++26）      | 是               | 是             | 是           | 工具链支持仍有限，需特性宏门控        |
| `xxd -i` 生成头文件    | 否               | 是             | 否           | 生成代码冗长，资源更新需要重新生成    |
| `objcopy` 嵌入二进制段 | 否               | 否             | 是           | 平台与链接器相关，运行时要按符号读取  |
| 运行时读取文件         | 是               | 否             | 是           | 依赖外部文件，启动 I/O 与部署路径问题 |
| 构建系统资源脚本       | 否               | 是             | 部分         | 构建配置复杂，跨平台行为不一致        |

跨标准演进：C++26 通过 P1967 把资源嵌入从构建工具与编译器扩展提升为语言级前置指令，与 `__has_embed`、`__cpp_pp_embed` 一起提供可移植的检测与条件编译手段。
