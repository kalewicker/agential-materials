#include "junction.hpp"
#include <iostream>
#include <fstream>
#include <filesystem>
#include <string>
using namespace am::junction;

void write_archive(std::ostream& out, unsigned seed, bool slow, unsigned stream,
                   const std::vector<Generation>& generations) {
    for (unsigned t=0; t<generations.size(); ++t) {
        const auto& g = generations[t];
        for (unsigned i=0; i<population; ++i)
            out << seed << ' ' << slow << ' ' << stream << ' ' << t+1 << ' ' << i
                << ' ' << g.parent[i] << ' ' << g.genomes[i].code() << ' ' << g.fitness[i] << '\n';
    }
}

void run(unsigned seed, std::ostream& log, std::ostream& probes, std::ostream* controls) {
    am::Pcg32 rng(seed);
    Pop initial;
    for (auto& g : initial) g = fresh(rng);
    for (bool slow : {false,true}) {
        Pop start = initial;
        for (unsigned r=0; r<=2; ++r) {
            auto hist = evolve(start,seed,slow,Task(r),r,false);
            write_archive(log,seed,slow,r,hist);
            start = hist.back().genomes;
            if (r==1) continue;
            const auto founder = start[hist.back().winner()];
            Pop clones;
            clones.fill(founder);
            const Task first = controls ? contextual : delayed;
            for (Task task : {first,ordered}) for (bool frozen : {false,true}) {
                unsigned id = 10 + 2*r + 2*(task==ordered) + frozen;
                auto fork = evolve(clones,seed,slow,task,id,frozen);
                write_archive(log,seed,slow,id,fork);
                unsigned pos = fork.back().winner();
                const auto size = fork.size();
                auto measure = [&](unsigned t, const Genome& g) {
                    std::array<unsigned,4> bins{};
                    auto* counts = task==contextual ? &bins : nullptr;
                    const auto left = test(g,slow,seed,task,1,Intervention::intact,counts);
                    const auto right = test(g,slow,seed,task,2,Intervention::intact,counts);
                    if (task==contextual) {
                        auto& out = *controls;
                        out << seed << ' ' << slow << ' ' << id << ' ' << t;
                        for (auto hits : bins) out << ' ' << hits;
                        for (auto edit : {Intervention::no_cue, Intervention::no_pulse, Intervention::no_trace})
                            out << ' ' << test(g,slow,seed,task,1,edit)+test(g,slow,seed,task,2,edit);
                        if (!t && !frozen)
                            out << ' ' << test(g,slow,seed,delayed,1)+test(g,slow,seed,delayed,2);
                        out << '\n';
                    }
                    probes << seed << ' ' << slow << ' ' << id << ' ' << t << ' ' << pos
                           << ' ' << g.code() << ' ' << left << ' ' << right
                           << ' ' << test(g,slow,seed,maintain,1)
                           << ' ' << test(g,slow,seed,repair,1) << '\n';
                };
                for (unsigned t=size; t>0; --t) {
                    if (t==size || t==size*3/4 || t==size/2)
                        measure(t,fork[t-1].genomes[pos]);
                    pos = fork[t-1].parent[pos];
                }
                measure(0,founder);
            }
        }
    }
}

int main(int argc, char** argv) try {
    if (argc!=3) throw std::invalid_argument("usage: am_e2b NEW_DIRECTORY pilot|test|pilot-002|test-002");
    const std::string mode = argv[2];
    const bool revised = mode=="pilot-002" || mode=="test-002";
    if (!revised && mode!="pilot" && mode!="test") throw std::invalid_argument("unknown mode");
    std::filesystem::path dst(argv[1]);
    if (!std::filesystem::create_directory(dst)) throw std::runtime_error("directory exists");
    std::ofstream log, probes;
    for (auto file : {&log,&probes}) file->exceptions(std::ios::failbit|std::ios::badbit);
    log.open(dst/"births.txt");
    probes.open(dst/"probes.txt");
    std::ofstream controls;
    if (revised) {
        controls.exceptions(std::ios::failbit|std::ios::badbit);
        controls.open(dst/"controls.txt");
    }
    const unsigned first = revised ? 2201 : 2101;
    if (mode.starts_with("test")) run(revised ? 98 : 97,log,probes,revised ? &controls : nullptr);
    else for (unsigned seed=first; seed<first+6; ++seed)
        run(seed,log,probes,revised ? &controls : nullptr);
    if (revised) controls.close();
    log.close();
    probes.close();
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
