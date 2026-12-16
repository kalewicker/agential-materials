#include "junction.hpp"
#include <iostream>
#include <string>

using namespace am::junction;

namespace {
struct Trial {
    int cue, initial, length, event;
    unsigned noise;
    bool x, reverse;
};
using Bank = std::array<Trial,128>;

Bank training(unsigned seed, Task task, bool crossed) {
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

unsigned fitness(const Genome& g, bool slow, const Bank& bank) {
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

void block(unsigned seed, std::ostream& out) {
    am::Pcg32 rng(seed);
    Pop start;
    for (auto& g : start) g = fresh(rng);
    for (bool slow : {false,true}) {
        auto save = [&](int id, const auto& history) {
            unsigned t = 0;
            for (const auto& gen : history) {
                ++t;
                for (unsigned i=0; i<population; ++i)
                    out << seed << ' ' << slow << ' ' << id << ' ' << t << ' ' << i << ' '
                        << gen.parent[i] << ' ' << gen.genomes[i].code() << ' ' << gen.fitness[i] << '\n';
            }
        };
        auto history = evolve(start,seed,slow,base,0,false);
        save(0,history);
        Pop clones;
        clones.fill(history.back().genomes[history.back().winner()]);
        for (Task task : {contextual,ordered}) for (bool crossed : {false,true}) {
            const auto bank = training(seed,task,crossed);
            const unsigned charge = 128*(24+13*(slow ? 18 : 16));
            const unsigned stream = task==contextual ? 10 : 12;
            auto fork = search(clones,seed,slow,stream,false,charge,
                               charge*population*generations(slow),
                               [&](const Genome& g){ return fitness(g,slow,bank); });
            save(stream+crossed,fork);
        }
    }
}
}

int main(int argc, char** argv) try {
    if (argc==2 && std::string(argv[1])=="fixture") {
        for (bool slow : {false,true}) for (Task task : {contextual,ordered})
            for (bool crossed : {false,true}) {
                auto bank = training(95,task,crossed);
                Genome solver{255,{3,1,0,-3,0,0,0,0}};
                if (fitness(solver,slow,bank)!=128 ||
                    fitness({},slow,bank)!=(task==contextual ? 64u : 0u))
                    throw std::runtime_error("control failure");
            }
        block(95,std::cout);
    } else if (argc==2 && std::string(argv[1])=="pilot") {
        for (unsigned seed=2501; seed<=2512; ++seed) block(seed,std::cout);
    } else throw std::invalid_argument("expected fixture or pilot");
    if (!std::cout) throw std::runtime_error("write failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
