#include "schedule_bank.hpp"
#include <iostream>
#include <string_view>

using namespace am::junction;

int main(int argc, char** argv) try {
    const bool ties = argc == 2 && std::string_view(argv[1]) == "ties";
    const bool factorial = argc == 2 && std::string_view(argv[1]) == "factorial";
    const bool pin = factorial || ties || (argc == 2 && std::string_view(argv[1]) == "pin");
    if (argc != 1 && !pin) throw std::invalid_argument("expected pin, ties or factorial");
    constexpr unsigned seed = 3212, horizon = 13, charge = 128*(24+13*18);
    const auto bank = training(seed,contextual,false);
    unsigned stream,blocked;
    uint64_t code;
    std::cin.tie(nullptr);
    while (std::cin >> stream) {
        if (!(std::cin >> blocked >> code) || stream>=65536 || blocked>1)
            throw std::invalid_argument("bad activation assignment");
        unsigned shuffled = 0;
        if ((ties || factorial) && (!(std::cin >> shuffled) || shuffled>1))
            throw std::invalid_argument("bad tie policy");
        unsigned tournament = shuffled;
        if (factorial && (!(std::cin >> tournament) || tournament>1))
            throw std::invalid_argument("bad tournament policy");
        Pop start;
        start.fill(unpack(code));
        const int weight = start.front().w[3];
        auto score = [&](Genome& proposal) {
            // Pin after all mutation draws, before evaluation and inheritance.
            if (pin) proposal.w[3] = weight;
            Genome expressed = proposal;
            if (blocked) expressed.mask &= ~(1u<<3);
            return fitness(expressed,true,bank);
        };
        am::Pcg32 priority_rng(mix((uint64_t(seed)<<32) | (2u<<16) | stream));
        auto prioritize = [&](unsigned t, Generation& gen, const Generation*) {
            if ((shuffled || tournament) && t<horizon) {
                auto order = gen.priority;
                for (unsigned n=population; n>1; --n)
                    std::swap(order[n-1], order[priority_rng.below(n)]);
                if (shuffled) gen.priority = order;
                if (tournament) gen.tournament_priority = order;
            }
        };
        auto archive = search(start,seed,true,stream,false,charge,charge*population*horizon,
                              score,prioritize,horizon);
        unsigned t = 0;
        for (const auto& gen : archive) {
            ++t;
            for (unsigned i=0; i<population; ++i)
                std::cout << seed << " 1 10 " << t << ' ' << i << ' ' << gen.parent[i]
                          << ' ' << gen.genomes[i].code() << ' ' << gen.fitness[i] << '\n';
        }
    }
    if (!std::cin.eof() || !std::cout) throw std::runtime_error("activation I/O failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
