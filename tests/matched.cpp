#include "matched.hpp"
#include <iostream>
#include <iomanip>

using namespace am;

void fixture(auto model) {
    Ledger limit{17624};
    auto result = matched(Path{model,limit},42);
    if (limit.used != 17624) throw std::runtime_error("tick mismatch");
    std::cout << R"({"access":[true,true],"pre":)";
    emit(std::cout,result.pre);
    std::cout << R"(,"blocks":)";
    emit(std::cout,result.blocks);
    std::cout << R"(,"cell":0,"traces":)";
    emit(std::cout,result.timing);
    std::cout << "}\n";
}

int main() {
    std::cout << std::setprecision(17);
    fixture(Learner{});
    fixture(gain_switch());
    fixture(Constant{});
}
