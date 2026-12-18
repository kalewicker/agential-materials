#include "junction.hpp"
#include <iostream>

using namespace am::junction;

// Count successful prefixes by current gate. Drop a path on the first
// incorrect delivery. The cue trace is the same on all surviving paths.
unsigned successes(const Genome& g, bool slow, bool x, int length, int wait) {
    unsigned hits = 0;
    const int start = length + wait;
    const int last = start + (x ? 1 : 2);
    for (int s=0; s<(x ? 8 : 4); ++s) {
        const int sign = (s&1) ? 1 : -1;
        const bool reverse = !x || (s&4);
        std::array<unsigned,2> paths{};
        paths[(s>>1)&1] = 1;
        FixedController<36> trace;
        for (int t=0; t<=last; ++t) {
            const bool pulse = reverse && t==last-1;
            const bool token = t==last || (!x && t==start);
            const int target = t==last && reverse ? -sign : sign;
            const auto prior = trace;
            std::array<unsigned,2> next{};
            for (int gate=0; gate<2; ++gate) {
                for (int noise : {-1,1}) {
                    trace = prior;
                    Local obs{t<length ? sign : 0,2*gate-1,0,pulse,noise,token};
                    int side = trace.choose(g,slow,obs);
                    if (!token || side==target) next[side>0] += paths[gate];
                }
            }
            paths = next;
        }
        hits += paths[0]+paths[1];
    }
    return hits;
}

int main() try {
    char arm, task;
    uint64_t code;
    while (std::cin >> arm) {
        if (!(std::cin >> task >> code) || (arm!='B' && arm!='C') ||
            (task!='X' && task!='O')) throw std::invalid_argument("bad census input");
        auto g = unpack(code);
        std::cout << arm << ' ' << task << ' ' << code;
        for (int d : {1,2,6,7}) for (int w : {0,1,6,7})
            std::cout << ' ' << successes(g,arm=='C',task=='X',d,w);
        std::cout << '\n';
    }
    if (!std::cin.eof() || !std::cout) throw std::runtime_error("census I/O failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
