---
id: cpp17.weak-from-this
title: std::enable_shared_from_this::weak_from_this
standard: C++17
kind: library
category: [内存管理, 所有权]
difficulty: 2
status: final
tier: A
compilers: {gcc: "7.1", clang: "3.9", msvc: "19.12"}
tags: [weak_from_this, enable_shared_from_this, weak_ptr, 生命周期, 异步回调]
alternatives: [shared_from_this, 保存 weak_ptr 成员, 捕获裸 this, 自定义生命周期令牌]
proposal: P0033R1
last_verified: "2026-12-05"
claims:
  - id: c1
    statement: "数据库连接在投递异步回调前保存 weak_from_this，回调中 lock 后判断连接是否存活"
    evidence: [ev-drogon-weak-from-this-mysql-001]
  - id: c2
    statement: "IPC 异步处理器捕获 weak_from_this，延迟操作前 lock 服务器对象"
    evidence: [ev-nano-weak-from-this-ipc-002]
  - id: c3
    statement: "WebSocket 客户端在解析回调中捕获 weak_from_this，lock 失败时直接返回"
    evidence: [ev-glaze-weak-from-this-websocket-003]
review:
  author: "zyuhao7"
  level: manual
  reviewers: ["zyuhao7"]
---

## 解决什么问题

对象把回调注册到事件循环、线程池或异步 I/O 后，回调执行时对象可能已经销毁。回调如果捕获裸 `this`，只能靠人工保证生命周期，一旦时序改变就是悬垂指针；如果捕获 `shared_ptr`，又会延长对象寿命，可能让对象永远等不到释放。

`std::enable_shared_from_this` 在 C++11 提供了 `shared_from_this()`，但它返回强引用：回调执行期间对象一定活着，代价是对象至少活到回调结束。若回调只是“有机会就处理，对象没了就跳过”，强引用并不合适；没有所有者时调用还会抛 `std::bad_weak_ptr`。

P0033R1 在 C++17 增加 `weak_from_this()`，返回 `std::weak_ptr`。调用方先 `lock()` 拿到临时的 `shared_ptr`，成功才访问对象，失败就直接返回。它既能观察由 `shared_ptr` 管理的对象，又不会延长其生命周期。

## 基础用法

让类公开继承 `std::enable_shared_from_this<T>`，在需要观察自身的地方调用 `weak_from_this()`，使用前再 `lock()`。

<!-- compile -->

```cpp
#include <iostream>
#include <memory>
#include <string>

class session : public std::enable_shared_from_this<session> {
 public:
  explicit session(std::string name) : name_(std::move(name)) {}
  const std::string& name() const { return name_; }

 private:
  std::string name_;
};

int main() {
  auto owner = std::make_shared<session>("alpha");
  std::weak_ptr<session> observer = owner->weak_from_this();

  std::cout << "[1] alive: " << !observer.expired() << '\n';
  if (auto locked = observer.lock()) {
    std::cout << "[2] name: " << locked->name() << '\n';
    std::cout << "[3] use_count: " << locked.use_count() << '\n';
  }

  owner.reset();
  std::cout << "[4] expired: " << observer.expired() << '\n';
}
```

输出为 `1`、`alpha`、`2` 和 `1`。`lock()` 成功期间引用计数为 2（原始 `owner` 加临时 `locked`）；`owner.reset()` 之后弱引用立即过期。

完整示例见 [`examples/cpp17/weak_from_this.cpp`](../../examples/cpp17/weak_from_this.cpp)，六个场景的输出为：

```text
[1] owner alive: 1
[2] locked name: alpha
[3] use_count: 2
[4] observer expired: 1
[5] alias expired: 1
[6] stack weak empty: 1
```

场景 1 与 2 展示正常的观察与加锁；场景 3 说明临时 `shared_ptr` 让计数加一；场景 4 与 5 说明多个弱引用在最后一个强引用释放后一起过期；场景 6 说明栈对象没有共享所有权，`weak_from_this()` 返回空弱引用。

## 进阶用法

**`weak_from_this()` 不拥有对象。** 返回的 `weak_ptr` 只引用控制块，拷贝和析构都不改变强引用计数。它可以在回调、缓存和观察者列表中安全保存，不会把对象钉在内存里。

**每次使用都要重新 `lock()`。** 先 `expired()` 再解引用存在竞态：检查与使用之间对象可能被释放。标准写法是 `if (auto self = weak.lock()) { ... }`，把检查和使用合并到同一个临时强引用上。

**没有共享所有者时返回空。** 在 `shared_ptr` 构造完成之前，`weak_from_this()` 是空的。构造函数里调用它拿不到对象；应当使用工厂函数，在 `make_shared` 之后再注册回调。栈对象或由 `unique_ptr` 管理的对象同样没有共享控制块，返回空弱引用。

**`shared_from_this()` 仍是强引用场景的首选。** 如果回调必须保证对象存活到处理结束，直接用 `shared_from_this()`；只有“对象没了就放弃”时才用弱版本。两者共享同一套 `enable_shared_from_this` 状态。

**const 版本返回 `weak_ptr<const T>`。** 在 `const` 成员函数里调用 `weak_from_this()`，得到的是指向 const 对象的弱引用；`lock()` 后也只能调用 const 成员。

**特性测试宏。** `__cpp_lib_enable_shared_from_this` 在 C++17 下的值是 `201603L`。需要兼容 C++14 时，可以用成员 `std::weak_ptr<T> weak_self_` 手工保存，或退回 `shared_from_this()` 并接受强引用语义。

## 真实项目证据

| 项目                   | 固定源码                                                                                                                                                                                             | 用法                                             | 为什么典型                                       |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ | ------------------------------------------------ |
| drogonframework/drogon | [`orm_lib/src/mysql_impl/MysqlConnection.cc#L108-L114`](https://github.com/drogonframework/drogon/blob/3aae769cc405cf5abb9d477675c6430924f02c7c/orm_lib/src/mysql_impl/MysqlConnection.cc#L108-L114) | 队列回调捕获弱引用，执行时 `lock()` 判活         | 客户端可能先释放连接，热路径不能把连接钉在内存里 |
| nanocurrency/nano-node | [`nano/node/ipc/ipc_server.cpp#L291-L297`](https://github.com/nanocurrency/nano-node/blob/6b5f63ce04c9a1ffe37b8c687fffc1bef941bf98/nano/node/ipc/ipc_server.cpp#L291-L297)                           | IPC 处理器捕获 `weak_from_this` 后延迟访问服务器 | 异步动作可能晚于服务器析构，失败路径必须安静退出 |
| stephenberry/glaze     | [`include/glaze/net/websocket_client.hpp#L269-L275`](https://github.com/stephenberry/glaze/blob/d78832c82289c61a9315bfbc35332cec9f4e93ca/include/glaze/net/websocket_client.hpp#L269-L275)           | `async_resolve` 回调捕获弱引用并检查客户端       | I/O 线程回调与客户端析构可能并发，弱引用避免悬垂 |

三条证据来自固定 commit 的生产路径，现为 `manual` 级：作者复核，尚未引入第二名审核者。三处都在异步边界保存弱引用，并在回调入口立即 `lock()`。

## 陷阱与边界

- **必须在共享所有权建立之后调用。** `weak_from_this()` 依赖 `shared_ptr` 构造函数初始化内部弱引用；在构造函数、`make_shared` 之前或栈对象上调用会得到空值。
- **必须公开且无歧义地继承。** 私有或保护继承不仅让 `weak_from_this()` 在类外不可访问，还会导致 `std::shared_ptr` 构造函数无法探测并初始化内部的弱引用，使 `weak_from_this()` 即使在成员函数内部也永远返回空；多重继承中出现两个 `enable_shared_from_this` 基类同样会破坏这一机制。
- **不要缓存 `lock()` 结果。** 把临时 `shared_ptr` 存成成员会形成强引用，可能造成循环；每次使用重新 `lock()`，让强引用只覆盖本次操作。
- **`expired()` 单独使用有竞态。** 多线程环境下，`expired()` 返回 `false` 后对象仍可能被其他线程释放；把判断和解引用放进同一个 `lock()` 结果。
- **弱引用不析构对象。** 最后一个 `shared_ptr` 释放时对象立即析构，`weak_ptr` 只能观察到过期状态，不能阻止析构。
- **析构函数里不要调用。** 析构开始时强引用计数已归零，`weak_from_this()` 返回空；需要清理逻辑时放在析构函数体内直接做。
- **别名 `shared_ptr` 共享控制块。** 通过别名构造函数得到的 `shared_ptr` 与原对象共享控制块，`weak_from_this()` 观察的仍是原对象的生命周期，不是别名指向的子对象。
- **C++17 才有。** GCC 7.1、Clang 3.9、MSVC 19.12 起提供；更早版本只能手工保存 `weak_ptr` 成员。

## 库联动

- [std::shared_ptr](cpp11.shared-ptr.md)：`weak_from_this` 观察的正是 `shared_ptr` 的控制块，理解强引用计数是前提。
- [移动语义](cpp11.move-semantics.md)：回调捕获弱引用而非裸指针，移动对象时不会留下指向旧地址的观察者。
- [std::function](cpp11.function.md)：回调容器保存 `weak_ptr` 与保存 `shared_ptr` 的生命周期语义完全不同。
- [std::thread](cpp11.thread.md)：线程函数捕获弱引用，线程晚于对象结束时可以安全放弃访问。
- [协程](cpp20.coroutines.md)：协程帧可能比对象活得更久，等待或恢复前用 `lock()` 检查对象仍是常见模式。

## 横向对比

| 方案                      | 拥有对象 | 对象销毁后行为         | 主要限制                         |
| ------------------------- | -------- | ---------------------- | -------------------------------- |
| `weak_from_this().lock()` | 否       | 返回空 `shared_ptr`    | 仅在共享所有权建立后可用         |
| `shared_from_this()`      | 是       | 对象一定存活到引用释放 | 延长生命周期，无所有者时抛异常   |
| 捕获裸 `this`             | 否       | 悬垂指针，未定义行为   | 完全依赖人工保证时序             |
| 成员 `std::weak_ptr<T>`   | 否       | 返回空 `shared_ptr`    | 需要手工在构造后赋值，易漏初始化 |
| 自定义生命周期令牌        | 视实现   | 由令牌协议决定         | 需要额外类型与同步，标准库不统一 |

回调只需要“有机会就处理”时用 `weak_from_this()`；必须保证对象存活到处理结束，用 `shared_from_this()`；没有共享所有权时，手工 `weak_ptr` 成员或外部令牌更合适。
