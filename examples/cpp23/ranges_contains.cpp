#include <algorithm>
#include <iostream>
#include <string>
#include <vector>

struct User {
  int id;
  std::string name;
};

int main() {
  std::cout << std::boolalpha;

  std::vector<std::string> urls{"https://a", "http://b"};
  std::cout << "[1] url present = "
            << std::ranges::contains(urls, std::string{"http://b"}) << '\n';
  std::cout << "[2] url missing = "
            << std::ranges::contains(urls, std::string{"ftp://c"}) << '\n';

  std::vector<User> users{{1, "ada"}, {2, "bob"}};
  std::cout << "[3] id 2 = " << std::ranges::contains(users, 2, &User::id)
            << '\n';

  std::vector<int> empty;
  std::cout << "[4] empty = " << std::ranges::contains(empty, 0) << '\n';

  std::cout << "[5] subrange = "
            << std::ranges::contains_subrange(
                   urls, std::vector<std::string>{"http://b"})
            << '\n';
}
