#include "junction.hpp"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string_view>

using namespace am::junction;

namespace {
enum Rule { R0, D, V, P };
struct Cell { int length, wait; };
constexpr Cell train[] = {{2,1},{2,2},{3,1},{3,2}};
constexpr Cell held[] = {{1,0},{1,3},{4,0},{4,3},{5,0},{5,3}};

unsigned hits(const Genome& g, bool slow, unsigned seed, Rule rule, bool probe,
              unsigned cell, bool clamp=false, bool reset=false) {
    const auto [length,wait] = probe ? held[cell] : train[cell];
    const int first = length+wait;
    unsigned correct = 0;
    for (unsigned i=0; i<(rule==D ? 4u : 32u); ++i) {
        const auto key = (uint64_t(seed)<<32) | (29u<<16) | (unsigned(probe)<<8) |
                         (2*cell + ((i>>1)&1));
        const unsigned noise = unsigned(mix(key)>>32);
        const int sign = i&1 ? 1 : -1, hazard = i&16 ? 1 : -1;
        int gate = i&2 ? 1 : -1;
        Controller policy;
        bool good = true;
        int destination = sign;
        for (int t=0; t<12; ++t) {
            if (reset && t==length) gate = 1;
            const int offset = t-first;
            const bool pulse = rule!=D && ((offset==1 && (i&4)) || (offset==2 && (i&8)));
            const bool token = offset==0 || (rule!=D && offset==3);
            const int obstruction = rule!=D && offset==2 ? hazard : 0;
            if (rule==P && pulse) destination = -destination;
            if (rule==V && obstruction) destination = -obstruction;
            gate = policy.choose(g,slow,{t<length ? sign : 0,gate,obstruction,pulse,
                                         (noise>>t)&1 ? 1 : -1,token},clamp);
            if (token && gate!=destination) good = false;
        }
        correct += good;
    }
    return correct;
}

void controls() {
    const Genome reader{255,{0,0,0,0,0,1,0,0}}, memory{255,{3,1,0,0,0,0,0,0}};
    const Genome avoid{255,{3,1,-3,0,0,0,0,0}}, parity{255,{3,1,0,-3,0,0,0,0}};
    for (bool slow : {false,true}) {
        for (const auto& g : {avoid,parity})
            for (Task task : {maintain,repair})
                if (test(g,slow,95,task,1)!=32) throw std::runtime_error("anchor control");
        for (unsigned k=0; k<6; ++k) {
            if (hits(reader,slow,95,D,true,k,false,true)!=(slow ? 4u : 2u) ||
                hits(reader,slow,95,D,true,k,true,true)!=2 ||
                hits(memory,slow,95,D,true,k)!=4 || hits(memory,slow,95,D,true,k,false,true)!=2)
                throw std::runtime_error("reset control");
            for (Rule r : {V,P})
                if (hits(avoid,slow,95,r,true,k)!=(r==V ? 32u : 16u) ||
                    hits(parity,slow,95,r,true,k)!=(r==P ? 32u : 16u) ||
                    hits({},slow,95,r,true,k)>=26)
                    throw std::runtime_error("rule control");
        }
    }
}

Generation run(std::ostream& log, std::ostream& probes, const Pop& start, unsigned seed,
               bool slow, Rule rule, unsigned stage, bool frozen=false) {
    const unsigned stream = rule< V ? unsigned(rule) : rule==V ? 10 : 12;
    am::Pcg32 ranks(mix((uint64_t(seed)<<32) | ((2u+slow)<<16) | stream));
    auto shuffle = [&](unsigned, Generation& gen, const Generation*) {
        for (unsigned n=population; n>1; --n)
            std::swap(gen.priority[n-1],gen.priority[ranks.below(n)]);
        gen.tournament_priority = gen.priority;
    };
    auto train_score = [&](const Genome& g) {
        if (rule==R0) return test(g,slow,seed,base,0);
        unsigned score = 0;
        for (unsigned k=0; k<4; ++k) score += hits(g,slow,seed,rule,false,k);
        return score;
    };
    const unsigned scale = rule==R0 ? 1 : rule==D ? 2 : 16;
    const auto tree = search(start,seed,slow,stream,frozen,price(slow)*scale,
                             budget*scale,train_score,shuffle);
    // No diagnostic can enter selection. Score only after the entire fork has closed.
    const unsigned end = unsigned(tree.size());
    for (unsigned t=1; t<=end; ++t) {
        const auto& gen = tree[t-1];
        for (unsigned i=0; i<population; ++i) {
            const auto& g = gen.genomes[i];
            log << seed << ' ' << slow << ' ' << stage << ' ' << rule << ' ' << frozen
                << ' ' << t << ' ' << i << ' ' << gen.parent[i] << ' ' << g.code()
                << ' ' << gen.fitness[i] << ' ' << gen.priority[i];
            if (rule>=V) for (unsigned k=0; k<6; ++k)
                log << ' ' << hits(g,slow,seed,rule,true,k);
            log << '\n';
        }
    }
    if (rule>=V) {
        unsigned i = tree.back().winner();
        for (unsigned t=end; t>0; --t) {
            const auto& gen = tree[t-1];
            if (t==end || t==end*3/4 || t==end/2 || t==1) {
                const auto& g = gen.genomes[i];
                probes << seed << ' ' << slow << ' ' << stage << ' ' << rule << ' '
                       << frozen << ' ' << t << ' ' << i << ' ' << g.code()
                       << ' ' << test(g,slow,seed,maintain,1) << ' ' << test(g,slow,seed,repair,1);
                unsigned delayed_hits = 0;
                for (unsigned k=0; k<6; ++k) {
                    delayed_hits += hits(g,slow,seed,D,true,k);
                    probes << ' ' << hits(g,slow,seed,rule,true,k,true);
                }
                probes << ' ' << delayed_hits << '\n';
            }
            i = gen.parent[i];
        }
    }
    return tree.back();
}

void block(std::ostream& log, std::ostream& probes, unsigned seed) {
    am::Pcg32 rng(seed);
    Pop initial;
    for (auto& g : initial) g = fresh(rng);
    for (bool slow : {false,true}) {
        Pop population_start = initial;
        for (unsigned stage : {0u,1u}) {
            auto last = run(log,probes,population_start,seed,slow,stage ? D : R0,stage);
            population_start = last.genomes;
            Pop clones;
            clones.fill(last.genomes[last.winner()]);
            for (Rule rule : {V,P}) for (bool frozen : {false,true})
                run(log,probes,clones,seed,slow,rule,stage,frozen);
        }
    }
}
}

int main(int argc, char** argv) try {
    const std::string_view mode = argc==3 ? argv[1] : "";
    if (mode!="fixture" && mode!="pilot") throw std::invalid_argument("fixture|pilot NEW_DIRECTORY");
    controls();
    const std::filesystem::path dst(argv[2]);
    if (!std::filesystem::create_directory(dst)) throw std::runtime_error("destination exists");
    std::ofstream log, probes;
    for (auto* f : {&log,&probes}) f->exceptions(std::ios::failbit | std::ios::badbit);
    log.open(dst/"births.txt");
    probes.open(dst/"probes.txt");
    if (mode=="fixture") block(log,probes,95);
    else for (unsigned seed=4101; seed<=4124; ++seed) block(log,probes,seed);
    log.close();
    probes.close();
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
