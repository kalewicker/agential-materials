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
            for (unsigned bank : {1,2}) {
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
