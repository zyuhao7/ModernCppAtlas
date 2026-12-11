---
id: cpp11.exception-ptr
title: std::exception_ptr 与异常跨上下文传播
standard: C++11
kind: library
category: [错误处理, 并发]
difficulty: 3
status: final
tier: A
compilers: {gcc: "4.4", clang: "3.0", msvc: "19.0"}
tags: [exception_ptr, current_exception, rethrow_exception, 协程, 异步]
alternatives: [在回调内直接重抛, 把异常转换成 error_code, 返回 std::optional 或 std::expected]
proposal: N2179
last_verified: "2026-12-11"
claims:
  - id: c1
    statement: "协程 promise 在 unhandled_exception() 中把异常存成 exception_ptr，等待方 result() 时用 rethrow_exception 在调用点重抛"
    evidence: [ev-drogon-exception-ptr-coroutine-001]
  - id: c2
    statement: "co_spawn 在 catch(...) 中把当前异常保存为 exception_ptr，随后传给完成处理器，让异常跨协程与线程边界传播"
    evidence: [ev-asio-exception-ptr-cospawn-002]
  - id: c3
    statement: "task 的等待操作在 catch 中记录 current_exception，await_resume 再 rethrow_exception，异常不会因脱离原 catch 栈帧而丢失"
    evidence: [ev-stdexec-exception-ptr-task-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

C++11 之前，异常只能沿当前调用栈向上传播。一旦越过线程入口、回调边界或事件循环，原始异常对象就随栈帧销毁而丢失。常见后果是异步框架只能把异常降级成错误码、日志或 `std::terminate`，调用方拿到的是二手信息。

```cpp
std::thread worker([] {
  try {
    run_task();
  } catch (const std::exception& error) {
    // 无法把 error 送回创建线程，只能在这里吞掉或终止进程
    std::fprintf(stderr, "%s\n", error.what());
  }
});
```

`std::exception_ptr` 是对“正在传播的异常对象”的可复制句柄。`std::current_exception()` 在 `catch` 块内把异常对象复制到引用计数存储中；句柄可以存进队列、传给另一个线程或协程，之后用 `std::rethrow_exception()` 在任意位置重新抛出，动态类型与 `what()` 内容保持不变。标准提案为 N2179。

## 基础用法

在 `catch (...)` 中捕获当前异常，离开作用域后再重抛。

<!-- compile -->

```cpp
#include <exception>
#include <iostream>
#include <stdexcept>

int main() {
  std::exception_ptr saved;
  try {
    throw std::runtime_error("disk full");
  } catch (...) {
    saved = std::current_exception();
  }

  if (saved) {
    try {
      std::rethrow_exception(saved);
    } catch (const std::exception& error) {
      std::cout << error.what() << '\n';
    }
  }
}
```

输出 `disk full`。`saved` 本身不包含异常信息，它只指向运行时维护的异常对象；第二个 `try` 块并不在原 `catch` 的作用域内，`rethrow_exception` 仍然能恢复原始异常。完整版本见 [`examples/cpp11/exception_ptr.cpp`](../../examples/cpp11/exception_ptr.cpp)，六个场景的输出为：

```text
[1] captured = yes
[1] rethrown: disk full
[2] made: bad state
[3] worker error = set
[3] main caught: worker failed
[4] dynamic type = out_of_range: index 9
[5] rethrows = 2
[6] empty = no, copied = yes
```

场景 1 演示最小闭环：捕获、保存、重抛、再次捕获。场景 2 用 `std::make_exception_ptr` 在没有活动异常时凭空构造句柄。场景 3 把异常从工作线程送回主线程，`join` 之后重抛。场景 4 先用基类引用捕获，再重抛后按派生类捕获，证明动态类型没有被切掉。场景 5 对同一个句柄连续重抛两次，两次都能进入 `catch`。场景 6 检查空句柄，并展示赋值只复制句柄。

## 进阶用法

**句柄是共享引用，不是深拷贝。** 复制 `exception_ptr` 只增加引用计数，多个副本指向同一个异常对象。若异常对象持有资源，其生命周期延续到最后一个句柄销毁。

**重抛保留动态类型。** `current_exception` 复制的是完整异常对象，`rethrow_exception` 重新抛出该对象。只有在 `catch` 处按值接收才会切片，句柄本身不受影响。

**`make_exception_ptr` 适合构造错误信号。** 它接受任意异常对象并在内部保存副本，可以在 `catch` 之外使用；异步接口可以用它把校验失败包装成 `exception_ptr` 交给统一的完成回调。

**空句柄不能重抛。** 默认构造的 `exception_ptr` 与 `nullptr` 比较相等；对空句柄调用 `rethrow_exception` 是未定义行为，重抛前必须判空。`current_exception()` 在 `catch` 块之外调用返回空句柄。

**跨线程传播需要接收方自己重抛。** 工作线程保存句柄后正常返回，主线程在合适的同步点（如 `join`、future 就绪、事件循环回调）重抛。若异常在工作线程中未被捕获，仍然会触发 `std::terminate`，句柄不能替代线程入口的兜底 `try`。

**同一运行时内传递。** `exception_ptr` 依赖 C++ 运行时（如 Itanium ABI 的 `__cxa_exception`）。跨动态库边界传递时，两端必须使用兼容的 C++ 运行时与异常模型；`-fno-exceptions` 编译的模块也不应参与。

**协程与 sender 在边界处统一形态。** 协程的 `unhandled_exception()` 只能把异常存进 promise；异步 API 需要把异常转换为可存储的 `exception_ptr`，再由消费者在执行上下文中重抛。这是 C++20 协程库与 C++23 `std::expected` 风格错误处理之间的桥接点。

## 真实项目证据

| 项目    | 位置                                                                                                                                                                               | 用法                                                                | 为什么典型                                                         |
| ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------ |
| Drogon  | [`lib/inc/drogon/utils/coroutine.h#L229-L240`](https://github.com/drogonframework/drogon/blob/3aae769cc405cf5abb9d477675c6430924f02c7c/lib/inc/drogon/utils/coroutine.h#L229-L240) | `unhandled_exception()` 保存 `current_exception()`，`result()` 重抛 | Web 框架的协程任务在恢复时把异常还给等待的调用方                   |
| Asio    | [`include/asio/impl/co_spawn.hpp#L164-L172`](https://github.com/chriskohlhoff/asio/blob/190a8d8daf1cc62909b4e0c72ff491ba264ca98e/include/asio/impl/co_spawn.hpp#L164-L172)         | `catch (...)` 中 `e = std::current_exception()`                     | 完成处理器签名固定为 `void(std::exception_ptr, T)`，异常随回调投递 |
| stdexec | [`include/exec/task.hpp#L460-L473`](https://github.com/NVIDIA/stdexec/blob/6d7ad689f4d4831c5136e4abe1c601f9a3b64e43/include/exec/task.hpp#L460-L473)                               | 捕获后存 `__eptr_`，`await_resume` 中 `rethrow_exception`           | sender/awaitable 适配层用同一句柄把 `set_error` 接回协程           |

三条证据都是 `manual` 级生产路径，覆盖协程 promise、异步完成回调与 awaitable 适配三种传播边界。当前以 A 级发布。

## 陷阱与边界

**不要把句柄当成异常对象的替代品。** 它只回答“有没有异常、如何重抛”，不提供类型查询。需要区分错误种类时，重抛后按异常类型捕获，或改用 `std::error_code`。

**`current_exception()` 必须在 `catch` 内调用。** 在 `catch` 之外调用返回空句柄；常见错误是在 `catch` 中只记录日志、离开后才尝试保存。

**判空后再重抛。** `std::rethrow_exception(nullptr)` 是未定义行为，不是空操作。异步回调中收到空 `exception_ptr` 表示成功，必须先检查再决定是否重抛。

**异常对象可能长期存活。** 只要还有句柄引用，异常对象及其捕获的资源就不会释放。把句柄存进长生命周期队列时，要意识到这相当于延长了异常对象的生命。

**线程入口仍要兜底。** 句柄只传播已经被捕获的异常。工作线程中未捕获的异常会直接终止进程；正确做法是在线程入口统一 `try/catch`，把句柄交给等待方。

**异常模型要一致。** 禁用异常的构建、使用不同 C++ 运行时的动态库、或跨语言边界，都可能让 `exception_ptr` 无法按预期工作。不要把它当作跨 ABI 的错误通道。

## 库联动

- **Asio**：`co_spawn` 的完成处理器签名为 `void(std::exception_ptr, T)`；协程体内抛出的异常由 Asio 捕获并作为第一个参数投递，处理器判空后决定重抛还是当作成功。
- **Drogon**：`Task<T>` 的 promise 保存 `exception_ptr`，`result()` 在消费协程恢复时重抛；异常因此能穿过事件循环而不丢失类型。
- **stdexec**：`task` 的完成签名包含 `set_error_t(std::exception_ptr)`，适配层在 `await_resume` 中重抛，使 sender 错误通道与协程异常语义对齐。
- **fmt / spdlog**：日志库本身不使用 `exception_ptr`，但常见模式是在日志宏外捕获异常、记录后把句柄继续向上传递，而不是在日志层吞掉。

## 横向对比

| 方案                     | 保留原始异常类型   | 跨线程/回调 | 需要运行时支持 | 主要代价                                    |
| ------------------------ | ------------------ | ----------- | -------------- | ------------------------------------------- |
| `std::exception_ptr`     | 是                 | 是          | 是             | 依赖异常运行时，空句柄重抛是未定义行为      |
| `std::error_code`        | 否                 | 是          | 否             | 丢失异常类型与 `what()`，需要预先定义错误码 |
| `std::optional`          | 否                 | 是          | 否             | 只表达“有无失败”，不携带原因                |
| `std::expected`（C++23） | 否（错误类型固定） | 是          | 否             | 错误类型在编译期确定，不适合任意异常        |
| 回调内直接 `throw`       | 是                 | 否          | 是             | 异常只能沿当前调用栈传播                    |

跨标准演进：C++11 引入 `exception_ptr` 与 `current_exception` / `rethrow_exception` / `make_exception_ptr`；C++17 的 `std::uncaught_exceptions` 用于判断析构期间是否已有异常在传播；C++23 的 `std::expected` 为不依赖异常的错误处理提供了另一种选择，但两者解决的问题不同，可以并存。
