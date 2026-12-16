#include "junction.hpp"
#include <iostream>
using namespace am::junction;
void check(bool x) {
    if (!x) throw std::runtime_error("junction fixture failed");
}
int main() {
    const Genome solver{15,{3,1,-6,-3,0,0,0,0}};
    const Genome trace{32,{0,0,0,0,0,1,0,0}};
    for (bool c : {false,true}) {
        check(price(c)*population*generations(c)==budget);
        for (unsigned seed=1; seed<=16; ++seed) {
            am::Pcg32 rng(seed);
            for (unsigned bank : {0,1,2}) {
                unsigned total = bank ? 32 : 8;
                check(test(solver,c,seed,contextual,bank)==total);
                check(test({},c,seed,contextual,bank)==total/2);
                check(test(trace,c,seed,contextual,bank)==total/2);
                for (unsigned i=0; i<total; ++i) {
                    auto v = scenario(seed,contextual,bank,i);
                    auto alt = scenario(seed,contextual,bank,i^5);
                    check(v.length<=7 && v.length==alt.length && v.noise==alt.noise);
                    check(v.initial==alt.initial && v.reverse!=alt.reverse && v.sign==-alt.sign);
                }
                for (int j=0; j<16; ++j) {
                    auto g = fresh(rng);
                    for (auto edit : {Intervention::no_cue,Intervention::no_pulse})
                        check(test(g,c,seed,contextual,bank,edit)==total/2);
                    if (!c) check(test(g,c,seed,contextual,bank,Intervention::no_trace)
                                  ==test(g,c,seed,contextual,bank));
                }
                if (!bank) continue;
                for (Task task : {maintain,repair,transport,detour,delayed,ordered}) {
                    check(test(solver,c,seed,task,bank)==32);
                    check(test({},c,seed,task,bank)<26);
                }
                check(test(trace,c,seed,delayed,bank)==(c?32u:16u));
                auto no_flip = solver;
                no_flip.mask &= ~8u;
                check(test(no_flip,c,seed,ordered,bank)==0);
                auto no_gate = solver;
                no_gate.mask &= ~2u;
                check(test(no_gate,c,seed,delayed,bank)==16);
            }
        }
    }
    std::cout << "Both arms solve every anchor and objective through local ports.\n";
}
