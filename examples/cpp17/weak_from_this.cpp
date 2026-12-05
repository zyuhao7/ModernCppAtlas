// weak_from_this 返回不拥有对象的 weak_ptr，用于观察由 shared_ptr 管理的对象。
#include <iostream>
#include <memory>
#include <string>
#include <utility>

class session : public std::enable_shared_from_this<session> {
 public:
  explicit session(std::string name) : name_(std::move(name)) {}

  const std::string& name() const { return name_; }

  std::weak_ptr<session> observe() { return weak_from_this(); }

 private:
  std::string name_;
};

int main() {
  auto owner = std::make_shared<session>("alpha");

  // [1] 对象由 shared_ptr 管理后，weak_from_this 才指向它。
  std::weak_ptr<session> observer = owner->weak_from_this();
  std::weak_ptr<session> alias = owner->observe();
  std::cout << "[1] owner alive: " << !observer.expired() << '\n';

  // [2] lock 成功时获得临时 shared_ptr，可安全访问对象。
  if (auto locked = observer.lock()) {
    std::cout << "[2] locked name: " << locked->name() << '\n';
    std::cout << "[3] use_count: " << locked.use_count() << '\n';
  }

  // [4] 最后一个 shared_ptr 释放后，所有 weak_ptr 都过期。
  owner.reset();
  std::cout << "[4] observer expired: " << observer.expired() << '\n';
  std::cout << "[5] alias expired: " << alias.expired() << '\n';

  // [6] 栈对象没有 shared_ptr 所有权，weak_from_this 为空。
  session stack_session("beta");
  std::cout << "[6] stack weak empty: "
            << stack_session.weak_from_this().expired() << '\n';
}
