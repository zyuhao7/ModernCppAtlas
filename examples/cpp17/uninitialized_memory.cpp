#include <cstddef>
#include <iostream>
#include <memory>
#include <new>

struct Tracked {
  static inline int alive = 0;

  int value;
  Tracked() : value(0) { ++alive; }
  explicit Tracked(int v) : value(v) { ++alive; }
  Tracked(const Tracked& other) : value(other.value) { ++alive; }
  Tracked(Tracked&& other) noexcept : value(other.value) { ++alive; }
  ~Tracked() { --alive; }

  Tracked& operator=(const Tracked&) = delete;
  Tracked& operator=(Tracked&&) = delete;
};

int main() {
  constexpr std::size_t n = 3;

  void* raw = ::operator new(n * sizeof(Tracked));
  Tracked* storage = static_cast<Tracked*>(raw);
  std::uninitialized_value_construct_n(storage, n);
  std::cout << "[1] value-init =";
  for (std::size_t i = 0; i < n; ++i) {
    std::cout << ' ' << storage[i].value;
  }
  std::cout << " alive = " << Tracked::alive << '\n';

  {
    Tracked source[n] = {Tracked(7), Tracked(8), Tracked(9)};
    void* raw_moved = ::operator new(n * sizeof(Tracked));
    Tracked* moved = static_cast<Tracked*>(raw_moved);
    std::uninitialized_move_n(source, n, moved);

    std::cout << "[2] moved =";
    for (std::size_t i = 0; i < n; ++i) {
      std::cout << ' ' << moved[i].value;
    }
    std::cout << " alive = " << Tracked::alive << '\n';

    std::destroy_n(moved, n);
    ::operator delete(raw_moved);
    std::cout << "[3] after destroy moved alive = " << Tracked::alive << '\n';
  }

  std::destroy_n(storage, n);
  ::operator delete(raw);
  std::cout << "[4] after cleanup alive = " << Tracked::alive << '\n';
}
