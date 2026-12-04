#include <iostream>
#include <string>
#include <string_view>
#include <type_traits>

int main() {
  const char8_t* literal = u8"λ";
  std::u8string word = literal;

  std::cout << std::boolalpha;
  std::cout << "[1] code units = " << word.size() << '\n';
  std::cout << "[2] first byte = " << static_cast<unsigned>(word[0]) << '\n';
  std::cout << "[3] literal is char8_t = "
            << std::is_same_v<
                   std::remove_cv_t<std::remove_pointer_t<decltype(literal)>>,
                   char8_t> << '\n';

  std::u8string_view view = word;
  std::cout << "[4] view size = " << view.size() << '\n';
  std::cout << "[5] u8 pointer to char pointer = "
            << std::is_convertible_v<const char8_t*, const char*> << '\n';
}
