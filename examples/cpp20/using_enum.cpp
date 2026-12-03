#include <iostream>

enum class Color { red, green, blue };
enum class Traffic { red, yellow, green };

const char* color_name(Color color) {
  using enum Color;
  switch (color) {
    case red:
      return "red";
    case green:
      return "green";
    case blue:
      return "blue";
  }
  return "unknown";
}

const char* signal_name(Traffic signal) {
  using enum Traffic;
  switch (signal) {
    case red:
      return "stop";
    case yellow:
      return "wait";
    case green:
      return "go";
  }
  return "unknown";
}

int main() {
  std::cout << "[1] blue -> " << color_name(Color::blue) << '\n';

  {
    using enum Traffic;
    std::cout << "[2] yellow = " << static_cast<int>(yellow) << '\n';
  }

  std::cout << "[3] green -> " << signal_name(Traffic::green) << '\n';
  std::cout << "[4] red = " << static_cast<int>(Color::red) << " and "
            << static_cast<int>(Traffic::red) << '\n';
}
