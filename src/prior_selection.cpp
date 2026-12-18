#include "schedule_bank.hpp"
#include <iostream>
#include <string_view>

using namespace am::junction;

namespace {
template<class Score>
Genome run(const Pop& start, unsigned seed, bool slow, bool flat, unsigned branch,
           unsigned charge, Score evaluate) {
    const unsigned stream = branch & ~1u;
    am::Pcg32 priorities(mix((uint64_t(seed)<<32) | ((2u+slow)<<16) | stream));
    auto rank = [&](unsigned t, Generation& gen, const Generation*) {
        for (unsigned n=population; n>1; --n)
            std::swap(gen.priority[n-1], gen.priority[priorities.below(n)]);
        gen.tournament_priority = gen.priority;
        for (unsigned i=0; i<population; ++i) {
            const auto actual = gen.fitness[i];
            if (flat && !branch) gen.fitness[i] = 0;
            std::cout << seed << ' ' << slow << ' ' << flat << ' ' << branch << ' '
                      << t << ' ' << i << ' ' << gen.parent[i] << ' ' << gen.genomes[i].code()
                      << ' ' << actual << ' ' << gen.fitness[i] << ' ' << gen.priority[i] << '\n';
        }
    };
    const auto history = search(start,seed,slow,stream,false,charge,
                                charge*population*generations(slow),evaluate,rank);
    const auto& last = history.back();
    return last.genomes[last.winner()];
}

void block(unsigned seed) {
    am::Pcg32 rng(seed);
    Pop start;
    for (auto& g : start) g = fresh(rng);
    for (bool slow : {false,true}) for (bool flat : {false,true}) {
        auto founder = run(start,seed,slow,flat,0,price(slow),
                           [&](const Genome& g){ return test(g,slow,seed,base,0); });
        Pop clones;
        clones.fill(founder);
        for (unsigned branch=10; branch<14; ++branch) {
            const auto bank = training(seed,branch<12 ? contextual : ordered,branch%2);
            run(clones,seed,slow,flat,branch,128*(24+13*(slow ? 18 : 16)),
                [&](const Genome& g){ return fitness(g,slow,bank); });
        }
    }
}
}

int main(int argc, char** argv) try {
    if (argc==2 && std::string_view(argv[1])=="fixture") block(95);
    else if (argc==1) {
        unsigned seed;
        while (std::cin >> seed) {
            if (seed<3801 || seed>3848) throw std::invalid_argument("seed outside E2B-026");
            block(seed);
        }
        if (!std::cin.eof()) throw std::invalid_argument("bad seed input");
    } else throw std::invalid_argument("expected optional fixture");
    if (!std::cout) throw std::runtime_error("write failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
