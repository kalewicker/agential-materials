#pragma once
#include "junction.hpp"

namespace am::junction {
struct Trial {
    int cue, initial, length, event;
    unsigned noise;
    bool x, reverse;
};
using Bank = std::array<Trial,128>;

inline Bank training(unsigned seed, Task task, bool crossed) {
    Bank bank{};
    constexpr int d[] = {3,4,4,5};
    const bool x = task==contextual;
    for (unsigned k=0; k<bank.size(); ++k) {
        unsigned i=k/32, j=k/8%4, s=k%8;
        const unsigned index = k-s+(s & (x ? 2 : 6));
        auto noise = unsigned(mix((uint64_t(seed)<<32) | (unsigned(task)<<16) |
                                  (5u<<8) | index)>>32);
        int event = d[i]+(x ? 7 : 8)-d[crossed ? j : i];
        bank[k] = {(s&1)?1:-1,(s&2)?1:-1,d[i],event,noise,x,x && bool(s&4)};
    }
    return bank;
}

inline unsigned fitness(const Genome& g, bool slow, const Bank& bank) {
    unsigned hits = 0;
    for (const auto& e : bank) {
        FixedController<28> policy;
        int gate = e.initial;
        bool ok = true;
        for (int t=0; t<13; ++t) {
            const int offset = t-e.event;
            const bool token = e.x ? offset==1 : offset==0 || offset==2;
            const bool pulse = e.x ? e.reverse && offset==0 : offset==1;
            Local obs{t<e.length ? e.cue : 0,gate,0,pulse,(e.noise>>t)&1 ? 1 : -1,token};
            gate = policy.choose(g,slow,obs);
            if (token) ok &= gate==((e.reverse || offset==2) ? -e.cue : e.cue);
        }
        hits += ok;
    }
    return hits;
}

}
