#include "junction.hpp"
#include <iostream>
#include <string>

using namespace am::junction;

namespace {
// Couple the three branches to the same input at every tick. Low bits
// encode right-facing gates and high bits encode surviving successes.
constexpr unsigned branches = 3, flags = 7;
using Mass = std::array<unsigned,64>;
using Counts = std::array<unsigned,branches>;

void measure(const Genome& genome, bool slow, bool x, int length, int wait, int slot) {
    const int sign = (slot & 1) ? 1 : -1;
    const int start = length + wait;
    const int pulse_tick = start + (x ? 0 : 1);
    const int last = pulse_tick + 1;
    const bool reverse = !x || (slot & 4);
    Mass mass{};
    mass[(flags<<3) | ((slot & 2) ? flags : 0)] = 1;
    Counts first{}, switched{}, success{}, rescued{}, lost{};
    std::array<FixedController<36>,branches> policy{};
    for (int t=0; t<=last; ++t) {
        if (t==length) policy[2].z = 0;
        const int cue = t<length ? sign : 0;
        const bool token = (!x && t==start) || t==last;
        const bool pulse = reverse && t==pulse_tick;
        const int target = t==last && reverse ? -sign : sign;
        // The trace depends on the cue alone, so every state in a
        // branch shares it. Precompute all gate/noise transitions.
        unsigned right[branches][2][2]{};
        for (unsigned j=0; j<branches; ++j) {
            auto before = policy[j];
            for (int g=0; g<2; ++g) for (int n=0; n<2; ++n) {
                policy[j] = before;
                Local obs{cue,2*g-1,0,pulse,2*n-1,token};
                right[j][g][n] = policy[j].choose(genome,slow,obs)>0;
            }
        }
        Mass next{};
        for (unsigned state=0; state<mass.size(); ++state) {
            if (!mass[state]) continue;
            const unsigned gates = state ^ (t==length ? 2u : 0u);
            for (int n=0; n<2; ++n) {
                unsigned after = 0, valid = state>>3;
                for (unsigned j=0; j<branches; ++j)
                    after |= right[j][(gates>>j)&1][n]<<j;
                unsigned correct = target>0 ? after : flags^after;
                if (token) valid &= correct;
                next[(valid<<3)|after] += mass[state];
                for (unsigned j=0; j<branches; ++j) {
                    const unsigned bit = 1u<<j;
                    if (t==(x ? last : start) && (correct&bit))
                        first[j] += mass[state] << (last-t);
                    if (t==pulse_tick && bool(after&bit)==((reverse ? -sign : sign)>0))
                        switched[j] += mass[state] << (last-t);
                }
            }
        }
        mass = next;
    }
    unsigned total = 0;
    for (unsigned s=0; s<mass.size(); ++s) {
        total += mass[s];
        const auto valid = s>>3;
        for (unsigned j=0; j<branches; ++j) {
            if ((valid>>j)&1) {
                success[j] += mass[s];
                if (!(valid&1)) rescued[j] += mass[s];
            } else if (valid&1) lost[j] += mass[s];
        }
    }
    if (total!=(1u<<(last+1))) throw std::runtime_error("prefix mass mismatch");
    std::cout << length << ' ' << wait << ' ' << slot << ' ' << total;
    for (unsigned j=0; j<branches; ++j)
        std::cout << ' ' << first[j] << ' ' << switched[j] << ' ' << success[j]
                  << ' ' << rescued[j] << ' ' << lost[j];
    std::cout << '\n';
}
}

int main() try {
    unsigned arm;
    uint64_t code;
    char label;
    std::string extra;
    if (!(std::cin >> arm >> label >> code) || arm>1 ||
        (label!='X' && label!='O') || (std::cin >> extra))
        throw std::invalid_argument("expected arm X|O genome");
    const auto genome = unpack(code);
    for (int l=1; l<=7; ++l)
        for (int w=0; w<=7; ++w)
            for (int s=0; s<(label=='X' ? 8 : 4); ++s)
                measure(genome,arm,label=='X',l,w,s);
    if (!std::cout) throw std::runtime_error("output failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
