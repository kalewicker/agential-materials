#include "schedule_bank.hpp"
#include <iostream>
#include <string_view>

using namespace am::junction;

namespace {
template<class Score>
Generation run(const Pop& start, unsigned seed, bool slow, bool flat, unsigned branch,
               unsigned charge, Score evaluate, int choice=-1, Generation* initial=nullptr) {
    std::array<unsigned,population> last_hits{};
    const unsigned stream = branch & ~1u;
    am::Pcg32 priorities(mix((uint64_t(seed)<<32) | ((2u+slow)<<16) | stream));
    auto rank = [&](unsigned t, Generation& gen, const Generation*) {
        for (unsigned n=population; n>1; --n)
            std::swap(gen.priority[n-1], gen.priority[priorities.below(n)]);
        gen.tournament_priority = gen.priority;
        last_hits = gen.fitness;
        for (unsigned i=0; i<population; ++i) {
            const auto actual = gen.fitness[i];
            if (flat && !branch) gen.fitness[i] = 0;
            std::cout << seed << ' ' << slow << ' ' << flat << ' ' << branch << ' '
                      << t << ' ' << i << ' ' << gen.parent[i] << ' ' << gen.genomes[i].code()
                      << ' ' << actual << ' ' << gen.fitness[i] << ' ' << gen.priority[i];
            if (choice>=0) std::cout << ' ' << choice;
            std::cout << '\n';
        }
    };
    const auto history = search(start,seed,slow,stream,false,charge,
                                charge*population*generations(slow),evaluate,rank);
    if (initial) *initial = history.front();
    auto last = history.back();
    // The same archived population supplies both founder choices.
    last.fitness = last_hits;
    return last;
}

void screen(unsigned seed) {
    am::Pcg32 rng(seed);
    Pop start;
    for (auto& g : start) g = fresh(rng);
    for (bool slow : {false,true}) {
        Generation gen;
        am::Pcg32 priorities(mix((uint64_t(seed)<<32) | ((2u+slow)<<16)));
        for (unsigned n=population; n>1; --n)
            std::swap(gen.priority[n-1], gen.priority[priorities.below(n)]);
        for (unsigned i=0; i<population; ++i)
            gen.fitness[i] = test(start[i],slow,seed,base,0);
        const auto i = gen.winner();
        std::cout << seed << ' ' << slow << ' ' << i << ' ' << start[i].code() << ' '
                  << gen.fitness[i] << ' ' << std::count(gen.fitness.begin(),gen.fitness.end(),8u)
                  << '\n';
    }
}

void block(unsigned seed, bool factorial=false, bool ceiling=false) {
    am::Pcg32 rng(seed);
    Pop start;
    for (auto& g : start) g = fresh(rng);
    for (bool slow : {false,true}) for (bool flat : {false,true}) {
        if (ceiling && flat) continue;
        Generation initial;
        const auto last = run(start,seed,slow,flat,0,price(slow),
            [&](const Genome& g){ return test(g,slow,seed,base,0); },factorial ? 2 : -1,ceiling ? &initial : nullptr);
        const auto& alternate = ceiling ? initial : last;
        for (bool ignore : {false,true}) {
            if (!factorial && ignore!=flat) continue;
            auto slot = ignore ? unsigned(std::min_element(last.priority.begin(),last.priority.end())
                                          -last.priority.begin()) : last.winner();
            const auto& source = ignore ? alternate : last;
            if (ceiling) slot = source.winner();
            Pop clones;
            clones.fill(source.genomes[slot]);
            for (unsigned branch=10; branch<14; ++branch) {
                const auto bank = training(seed,branch<12 ? contextual : ordered,branch%2);
                run(clones,seed,slow,flat,branch,128*(24+13*(slow ? 18 : 16)),
                    [&](const Genome& g){ return fitness(g,slow,bank); },factorial ? int(ignore) : -1);
            }
        }
    }
}
}

int main(int argc, char** argv) try {
    const std::string_view mode = argc==2 ? argv[1] : "";
    if (mode=="fixture" || mode=="factorial-fixture") block(95,mode=="factorial-fixture");
    else if (mode=="screen") {
        for (unsigned seed=4001; seed<=4096; ++seed) screen(seed);
    } else if (mode=="ceiling-fixture") block(95,true,true);
    else if (mode=="ceiling") {
        unsigned seed;
        while (std::cin >> seed) {
            if (seed<4001 || seed>4096) throw std::invalid_argument("seed outside screen");
            block(seed,true,true);
        }
        if (!std::cin.eof()) throw std::invalid_argument("bad seed input");
    } else if (argc==1 || mode=="factorial") {
        const bool factorial = mode=="factorial";
        const unsigned first = factorial ? 3901 : 3801;
        unsigned seed;
        while (std::cin >> seed) {
            if (seed<first || seed>=first+48) throw std::invalid_argument("seed outside panel");
            block(seed,factorial);
        }
        if (!std::cin.eof()) throw std::invalid_argument("bad seed input");
    } else throw std::invalid_argument("unknown prior selection mode");
    if (!std::cout) throw std::runtime_error("write failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
