#include "schedule_bank.hpp"
#include <iostream>
#include <string>

using namespace am::junction;

namespace {
void block(unsigned seed, std::ostream& out, bool founders_only=false) {
    am::Pcg32 rng(seed);
    Pop start;
    for (auto& g : start) g = fresh(rng);
    for (bool slow : {false,true}) {
        if (founders_only && !slow) continue;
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
        if (founders_only) continue;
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
    } else if (argc==2 && std::string(argv[1])=="neutral-sample") {
        for (unsigned seed=3101; seed<=3124; ++seed) block(seed,std::cout);
    } else if (argc==2 && std::string(argv[1])=="delayed-sample") {
        for (unsigned seed=3201; seed<=3224; ++seed) block(seed,std::cout);
    } else if (argc==2 && std::string(argv[1])=="founders") {
        for (unsigned seed=3501; seed<=3596; ++seed) block(seed,std::cout,true);
    } else if (argc==2 && std::string(argv[1])=="founder-fixture") {
        block(95,std::cout,true);
    } else throw std::invalid_argument("unknown schedule panel");
    if (!std::cout) throw std::runtime_error("write failure");
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
