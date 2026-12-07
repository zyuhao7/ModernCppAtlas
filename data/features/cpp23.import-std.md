---
id: cpp23.import-std
title: 标准库模块（import std）
standard: C++23
kind: library
category: [模块]
difficulty: 4
status: final
tier: B
compilers: {gcc: "15", clang: "18", msvc: "19.36"}
tags: [import-std, modules, 标准库模块, std.compat, 构建]
alternatives: ["传统标准库头文件 #include", 预编译头 PCH, "头文件单元 import <...>"]
proposal: P2465R3
last_verified: "2026-12-07"
claims:
  - id: c1
    statement: "命名模块接口单元可通过条件宏在全局模块片段之后执行 import std; 引入标准库声明"
    evidence: [ev-mpunits-import-std-core-001]
  - id: c2
    statement: "分层模块体系可在 export import 子模块的同时使用 import std; 共享标准库接口"
    evidence: [ev-mpunits-import-std-systems-002]
---

## 解决什么问题

C++20 引入了语言级命名模块，但标准库本身仍是传统头文件集合：业务代码即便写了 `export module`，仍不得不在全局模块片段里 `#include <vector>`、`#include <string>` 等几十个头文件，每次编译都要重复解析庞大的标准库模板。

C++23 通过 P2465R3 标准化了两个命名模块：`std`（导出 C++ 标准库在 `std` 命名空间中的声明）与 `std.compat`（额外导出 C 兼容头文件在全局命名空间中的声明）。客户端只需一句 `import std;` 即可获得标准库接口，显著降低重复解析开销并隔离宏。

## 基础用法

启用标准库模块后，单文件或模块接口单元可直接写 `import std;`：

```text
import std;

int main() {
  std::vector<int> values{1, 2, 3};
  std::println("size = {}", values.size());
}
```

由于 `import std;` 依赖构建系统（如 CMake 3.30+ 的 `CMAKE_CXX_MODULE_STD`）预先编译标准库 BMI，当前仓库的单文件编译流程无法直接构建命名模块；下面仅编译标准库模块特性宏检测片段：

<!-- compile -->

```cpp
#include <iostream>
#include <version>

int main() {
#if defined(__cpp_lib_modules) && __cpp_lib_modules >= 202207L
  std::cout << "import std: " << __cpp_lib_modules << '\n';
#else
  std::cout << "import std: unavailable\n";
#endif
}
```

生产库（如 `mp-units`、`fmt`）通常把 `import std;` 置于构建开关宏（如 `MP_UNITS_IMPORT_STD`、`FMT_IMPORT_STD`）之下，默认仍保留 `#include` 路径以兼容尚未开启模块扫描的下游工程。

## 真实项目证据

| 项目     | 位置                                                                                                                                                                   | 用法                                                     | 为什么典型                                           |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- | ---------------------------------------------------- |
| mp-units | [`src/core/mp-units-core.cpp#L23-L35`](https://github.com/mpusz/mp-units/blob/27d2def9082ce00d7eb4f75695dbead4a748f23f/src/core/mp-units-core.cpp#L23-L35)             | 在 `export module mp_units.core;` 后条件化 `import std;` | 展示生产库如何用构建宏平滑切换头文件与 `import std;` |
| mp-units | [`src/systems/mp-units-systems.cpp#L23-L35`](https://github.com/mpusz/mp-units/blob/27d2def9082ce00d7eb4f75695dbead4a748f23f/src/systems/mp-units-systems.cpp#L23-L35) | `export import mp_units.core;` 并条件化 `import std;`    | 展示多层模块导出链路与标准库模块协同组织方式         |

两条证据均为 `manual` 级生产路径。当前以 B 级发布，因为 `import std;` 需要多翻译单元与构建系统模块依赖扫描配合，无法纳入单文件示例流水线。

## 陷阱与边界

**宏不会被 `import std;` 导入。** `assert`、`errno`、`INT_MAX`、`__cpp_lib_*` 等标准库宏不属于模块导出实体，需要时仍须在全局模块片段中 `#include <cassert>`、`<cerrno>` 或 `<version>`。

**不要在同一翻译单元随意混用 `import std;` 与 `#include <std_header>`。** 虽然标准允许在全局模块片段中包含头文件，但不同编译器对混用场景的去重与编译期开销差异很大，且极易触发重复声明或 BMI 缓存失效。

**编译器与构建系统门槛较高。** `libstdc++` 从 GCC 15 才完整提供 `std` 模块，`libc++` 从 Clang 18、MSVC 从 19.36 起支持；CMake 对 `import std` 的支持仍需较新版本并显式启用实验性/标准模块配置。

**`std` 与 `std.compat` 职责不同。** `import std;` 不保证把 `printf`、`size_t` 等符号暴露在全局命名空间；依赖未加 `std::` 前缀的 C 标准库名称时需改用 `import std.compat;`。

## 横向对比

| 方案                   | 消除标准库头文件重复解析 | 宏隔离 | 构建复杂度 | 主要代价                                 |
| ---------------------- | ------------------------ | ------ | ---------- | ---------------------------------------- |
| `import std;`（C++23） | 是                       | 是     | 高         | 工具链与构建系统支持尚在普及，宏需另包含 |
| 传统 `#include`        | 否                       | 否     | 低         | 每个翻译单元重复解析，编译时间长         |
| 预编译头（PCH）        | 部分                     | 否     | 中         | 依赖统一编译选项，仍无法隔离宏           |

跨标准演进：C++20 引入命名模块（P1103R3），C++23 通过 P2465R3 补齐标准库自身模块化；实际工程通常先通过开关宏做可选支持，再随工具链升级逐步切换。
