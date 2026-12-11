#include <exception>
#include <iostream>
#include <stdexcept>
#include <thread>

int main() {
  // 场景 1：在 catch 中保存当前异常，离开作用域后重抛。
  std::exception_ptr captured;
  try {
    throw std::runtime_error("disk full");
  } catch (...) {
    captured = std::current_exception();
  }
  std::cout << "[1] captured = " << (captured ? "yes" : "no") << '\n';
  try {
    std::rethrow_exception(captured);
  } catch (const std::exception& error) {
    std::cout << "[1] rethrown: " << error.what() << '\n';
  }

  // 场景 2：没有活动异常时用 make_exception_ptr 构造句柄。
  std::exception_ptr made =
      std::make_exception_ptr(std::logic_error("bad state"));
  try {
    std::rethrow_exception(made);
  } catch (const std::exception& error) {
    std::cout << "[2] made: " << error.what() << '\n';
  }

  // 场景 3：工作线程捕获异常，主线程 join 之后重抛。
  std::exception_ptr worker_error;
  std::thread worker([&worker_error] {
    try {
      throw std::runtime_error("worker failed");
    } catch (...) {
      worker_error = std::current_exception();
    }
  });
  worker.join();
  std::cout << "[3] worker error = " << (worker_error ? "set" : "empty")
            << '\n';
  try {
    std::rethrow_exception(worker_error);
  } catch (const std::exception& error) {
    std::cout << "[3] main caught: " << error.what() << '\n';
  }

  // 场景 4：按基类捕获，重抛后仍能按派生类捕获。
  std::exception_ptr typed;
  try {
    throw std::out_of_range("index 9");
  } catch (const std::exception&) {
    typed = std::current_exception();
  }
  try {
    std::rethrow_exception(typed);
  } catch (const std::out_of_range& error) {
    std::cout << "[4] dynamic type = out_of_range: " << error.what() << '\n';
  }

  // 场景 5：同一个句柄可以重复重抛。
  int rethrows = 0;
  for (int i = 0; i < 2; ++i) {
    try {
      std::rethrow_exception(typed);
    } catch (const std::exception&) {
      ++rethrows;
    }
  }
  std::cout << "[5] rethrows = " << rethrows << '\n';

  // 场景 6：空句柄判空，赋值只复制句柄。
  std::exception_ptr empty;
  empty = captured;
  std::cout << "[6] empty = no, copied = " << (empty ? "yes" : "no") << '\n';
}
