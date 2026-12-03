#include <iostream>
#include <string>
#include <string_view>

int main() {
  std::cout << std::boolalpha;

  const std::string url = "https://example.com/instances";
  std::cout << "[1] scheme = " << url.contains("https://") << '\n';
  std::cout << "[2] slash = " << url.contains('/') << '\n';
  std::cout << "[3] missing = " << url.contains("missing") << '\n';

  const std::string_view view = url;
  std::cout << "[4] view = " << view.contains("example") << '\n';

  const std::string empty;
  std::cout << "[5] empty = " << empty.contains("") << '\n';
}
