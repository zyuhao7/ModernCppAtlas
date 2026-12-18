---
id: cpp26.reflection
title: 静态反射（P2996）
standard: C++26
kind: both
category: [元编程, 编译期计算]
difficulty: 4
status: final
tier: B
compilers: {gcc: "16", clang: "未支持", msvc: "未支持"}
tags: [反射, P2996, "std::meta", 拼接符, 编译期]
alternatives: [手动特化 traits, Boost.PFR, magic_enum, 宏与结构化绑定]
proposal: P2996R13
last_verified: "2026-12-18"
claims:
  - id: c1
    statement: "可用模板 for 展开 nonstatic_data_members_of 的结果，并通过拼接符访问成员"
    evidence: [ev-simdjson-reflection-member-loop-001]
  - id: c2
    statement: "可用 identifier_of 在编译期取得成员名，再与拼接符配合生成字段访问"
    evidence: [ev-simdjson-reflection-extract-002]
  - id: c3
    statement: "可在 consteval 函数中按索引查询结构体成员名"
    evidence: [ev-glaze-reflection-member-name-003]
---

## 解决什么问题

在 P2996 之前，C++ 无法直接询问一个类型有哪些数据成员、成员叫什么名字。序列化、ORM、配置解析和打印调试都需要这些信息，常见做法是手写成员列表、宏展开、结构化绑定或引入第三方库。这些方案要么重复维护字段清单，要么依赖编译器扩展与脆弱技巧。

静态反射通过反射运算符 `^^` 获取实体的编译期表示，用拼接符 `[: :]` 把反射值还原成实体，并通过 `<meta>` 中的 `std::meta` 查询成员列表、名称与属性。配合 `template for` 展开语句，字段遍历完全发生在编译期，不引入运行时代价。

## 基础用法

以下片段在支持反射的实现上查询 `Point` 的第一个数据成员名；在尚未支持的编译器上只输出提示，保证单文件编译通过。

<!-- compile -->

```cpp
#include <cstdio>
#include <version>

#if defined(__cpp_impl_reflection) && defined(__cpp_lib_reflection)
#include <meta>
#include <string_view>

struct Point {
  int x;
  int y;
};

consteval std::string_view first_member_name() {
  auto members = std::meta::nonstatic_data_members_of(
      ^^Point, std::meta::access_context::unchecked());
  return std::meta::identifier_of(members[0]);
}
#endif

int main() {
#if defined(__cpp_impl_reflection) && defined(__cpp_lib_reflection)
  auto name = first_member_name();
  std::printf("%.*s\n", static_cast<int>(name.size()), name.data());
#else
  std::puts("reflection unavailable");
#endif
}
```

`^^Point` 产生类型反射值，`nonstatic_data_members_of` 返回非静态数据成员的反射值序列，`identifier_of` 取得成员标识符。访问实际成员时用拼接符 `out.[:mem:]`；遍历多个成员时用 `template for (constexpr auto mem : ...)` 在编译期展开循环体。

## 真实项目证据

| 项目               | 位置                                                                                                                                                                                                          | 用法                                                                      | 为什么典型                                                                               |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| simdjson/simdjson  | [`include/simdjson/generic/builder/json_builder.h#L192-L198`](https://github.com/simdjson/simdjson/blob/e1aec421bdbb6c0c177ba2c7c8ebb353faa11f5b/include/simdjson/generic/builder/json_builder.h#L192-L198)   | 用 `template for` 遍历 `nonstatic_data_members_of` 并用拼接符递归访问成员 | 展示反射遍历成员、`define_static_array` 固定数组与成员引用的典型组合                     |
| simdjson/simdjson  | [`include/simdjson/generic/ondemand/document-inl.h#L638-L647`](https://github.com/simdjson/simdjson/blob/e1aec421bdbb6c0c177ba2c7c8ebb353faa11f5b/include/simdjson/generic/ondemand/document-inl.h#L638-L647) | 遍历成员时用 `identifier_of` 生成 JSON 键名，再通过拼接符读取字段         | 展示把反射元数据映射成字段名与成员访问的生产路径                                         |
| stephenberry/glaze | [`include/glaze/reflection/get_name.hpp#L32-L38`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/reflection/get_name.hpp#L32-L38)                          | 在 `consteval` 函数中用 `identifier_of` 按索引返回成员名                  | 展示序列化库把标准反射作为成员名查询后端，并用构建开关（`GLZ_REFLECTION26`）与旧实现并存 |

三条证据均为 `manual` 级生产路径。反射依赖编译器实验实现，当前无法在 CI 的 GCC 14 / Clang 18 上运行，因此按 B 级收录。

## 陷阱与边界

- **编译器支持仍处实验阶段。** 据 cppreference，目前仅 GCC 16 提供实现，且需要 `-freflection` 开关，`<meta>` 也只覆盖部分设施；Clang 与 MSVC 尚无支持。库代码应同时检测 `__cpp_impl_reflection`、`__cpp_lib_reflection` 等特性宏，并保留非反射路径。
- **特性宏分属语言与库。** 反射运算与 `template for` 由语言特性宏（如 `__cpp_impl_reflection`、`__cpp_expansion_statements`）控制，`<meta>` 库设施由库宏（如 `__cpp_lib_reflection`、`__cpp_lib_define_static`）控制，只检查其中一个不足以判断完整可用性。
- **拼接符结果受访问控制约束。** `access_context` 决定成员查询时按何种访问语境过滤，但拼接出的表达式仍须满足普通 C++ 的访问规则，不能借反射绕过私有成员保护。
- **并非所有实体都有标识符。** 匿名结构体、匿名联合体和 lambda 的闭包类型可能没有可用名称；调用 `identifier_of` 前应确认其前置条件，或按需处理无名称成员。
- **字符串与数组需要静态存储。** 在 `consteval` 中直接返回局部 `std::string_view` 或 `std::vector` 的指针会悬垂；需要跨运行时使用时用 `std::define_static_string`、`std::define_static_array` 等设施把结果固化为静态存储。
- **编译期开销会放大。** 每个成员访问与每次展开都会增加模板实例化与常量求值工作；对包含大量类型的反射循环要关注编译时间和二进制体积，避免在热点模板中无差别反射完整成员集。

## 横向对比

| 方案                      | 自动获取成员列表 | 声明改动       | 编译开销 | 主要限制                                     |
| ------------------------- | ---------------- | -------------- | -------- | -------------------------------------------- |
| 静态反射（P2996，C++26）  | 是               | 无             | 中到高   | 编译器实验实现，需特性宏门控                 |
| 结构化绑定                | 部分             | 需可见成员数量 | 低       | 只能按位置解构，无法直接取得成员名           |
| 宏与手写 traits           | 否               | 需维护字段清单 | 低       | 增删字段时容易漏改，扩展字段需要重新生成代码 |
| Boost.PFR / magic_enum 等 | 是               | 无或少量注册   | 中       | 依赖非标准技巧，覆盖范围受编译器行为限制     |

跨标准演进：反射在 C++26 中标准化了反射运算符、拼接符与 `<meta>` 查询接口；标注（P3394）与 `consteval` 块（P3289）是同一方向上的配套提案，落地程度取决于具体工具链实现。
