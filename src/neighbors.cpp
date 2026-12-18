#include "schedule_bank.hpp"
#include <iostream>
#include <map>

using namespace am::junction;

namespace {
// The longest path consumes 3+3+2+3+1 bits. Unused high bits
// repeat short paths with their correct probability.
struct Draws {
    unsigned bits;
    unsigned remaining = 4096;
    unsigned below(unsigned n) {
        if (!n || remaining%n) throw std::runtime_error("invalid draw budget");
        const unsigned value = bits%n;
        bits /= n;
        remaining /= n;
        return value;
    }
};
}

int main() try {
    unsigned seed,slow,task,crossed;
    uint64_t code;
    while (std::cin >> seed) {
        if (!(std::cin >> slow >> task >> crossed >> code) ||
            slow>1 || crossed>1 || (task!=ordered && task!=contextual))
            throw std::invalid_argument("invalid parent context");
        const auto bank = training(seed,Task(task),crossed);
        const auto parent = unpack(code);
        std::map<uint64_t,unsigned> counts;
        for (unsigned i=0; i<4096; ++i) {
            Draws draws{i};
            auto child = parent;
            mutate(child,draws);
            ++counts[child.code()];
        }
        for (auto [child,n] : counts)
            std::cout << code << ' ' << child << ' ' << n << ' '
                      << fitness(unpack(child),slow,bank) << '\n';
    }
    if (!std::cin.eof() || !std::cout) throw std::runtime_error("neighbor I/O failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
