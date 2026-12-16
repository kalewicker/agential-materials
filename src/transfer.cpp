#include "junction.hpp"
#include <iostream>
#include <string>

using namespace am::junction;

Genome unpack(uint64_t code) {
    Genome g;
    if (code>>40) throw std::invalid_argument("genome overflow");
    g.mask = unsigned(code>>32);
    for (int j=7; j>=0; --j) {
        g.w[j] = int(code & 15)-7;
        if (g.w[j]>7) throw std::invalid_argument("invalid weight");
        code >>= 4;
    }
    return g;
}

// Each invocation evaluates one frozen slot. The parent process checks the panel.
int main() try {
    unsigned seed, arm;
    uint64_t code;
    char label;
    std::string extra;
    if (!(std::cin >> seed >> arm >> label >> code) || arm>1 ||
        (label!='X' && label!='O') || (std::cin >> extra))
        throw std::invalid_argument("expected seed arm X|O genome");
    const auto g = unpack(code);
    const bool x = label=='X';
    const Task task = x ? contextual : ordered;
    unsigned count = 0;
    for (unsigned bank=0; bank<3; ++bank) {
        std::cout << test(g,arm,seed,task,bank) << ' ';
        count += bank ? 32 : 8;
    }
    std::cout << '\n';
    const unsigned size = x ? 512 : 2048;
    for (int duration=1; duration<=7; ++duration) {
        for (unsigned slot=0; slot<(x ? 8u : 4u); ++slot) {
            Episode e{task,slot&1 ? 1 : -1,slot&2 ? 1 : -1,duration,0,false,bool(slot&4)};
            std::string bits;
            bits.reserve(size+1);
            for (unsigned i=0; i<size; ++i) {
                e.noise = i;
                bits += episode(g,arm,e) ? '1' : '0';
            }
            bits += episode(g,arm,e,Intervention::no_noise) ? '1' : '0';
            count += size+1;
            std::cout << duration << ' ' << slot << ' ' << bits << '\n';
        }
    }
    std::cout << count << ' ' << count*(216+24*arm) << '\n';
    if (!std::cout) throw std::runtime_error("output failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
