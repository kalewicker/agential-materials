#include "outcomes.hpp"
#include "probes.hpp"
#include <numeric>
#include <iostream>

using namespace am;
#define CHECK(x) do { if (!(x)) throw std::runtime_error(#x); } while(false)

void check_probes() {
    Pcg32 rng(42);
    for (auto x : {0xa15c02b7u,0x7b47f409u,0xba1d3330u,0x83d2f293u})
        CHECK(rng.next()==x);
    for (unsigned seed=0; seed<256; ++seed) {
        const auto cases = assignments(seed);
        for (unsigned i=0; i<3; ++i) {
            int count=0, outcomes=0, joint=0;
            for (unsigned j=0; j<12; ++j) {
                auto t = cases[i][j];
                CHECK(t.reward==cases[0][j].reward);
                count += t.cue>0;
                outcomes += t.reward;
                joint += t.reward && t.cue>0;
            }
            CHECK(count==6 && outcomes==6 && joint==(i==0 ? 6 : i==1 ? 0 : 3));
        }
        Ledger work{10000};
        CHECK(discriminate(Path{Learner{},work},cases).passes());
        CHECK(!discriminate(Path{gain_switch(),work},cases).passes());
    }
    Ledger work{216};
    Path path{gain_switch(),work};
    path.idle(192);
    auto saved = path.model.x;
    double a = response(path,.8);
    CHECK(response(path,.8)==a && path.model.x==saved && work.used==208);
    path.idle(8);
    auto end = path.model.x;
    try { path.step(); CHECK(false); } catch (const std::runtime_error& error) {
        CHECK(std::string_view(error.what()).find("tick limit")!=std::string_view::npos);
    }
    CHECK(work.used==216 && path.model.x==end);
}

void check_outcomes() {
    CHECK(!repair(1,.7,.7,.7).restored(.01));
    CHECK(!repair(1,.7,.7,.4).restored(.01));
    CHECK(!repair(1,1,1,1).restored(.01));
    CHECK(repair(1,.7,.95,.8).restored(.01));
    for (int n : {2,3,4,5,6,32,50}) {
        std::vector<int> v(n);
        std::iota(v.rbegin(),v.rend(),0);
        do {
            for (unsigned k : {0u,1u,8u,64u}) {
                auto x = develop(v,k);
                CHECK(x.attempts==k && x.swaps<=k);
                CHECK(x.initial==x.remaining+x.swaps);
            }
        } while (n<7 && std::prev_permutation(v.begin(),v.end()));
    }
    try { develop({1,1},8); CHECK(false); } catch (const std::invalid_argument&) {}
    std::vector<Birth> births{{0,10},{0,11},{1,12},{2,12},{0,13},{3,14}};
    Followup good{Observation{1,true,true},Observation{3,true,true},Observation{5,true,true}};
    CHECK(classify(births,false,good)==Outcome::retained);
    CHECK(classify(births,true,good)==Outcome::entry);
    auto f = good;
    f[2].reset();
    CHECK(classify(births,false,f)==Outcome::missing);
    f=good;
    f[2]->id=4;
    CHECK(classify(births,false,f)==Outcome::no_acquisition);
    f[2]->id=3;
    CHECK(classify(births,false,f)==Outcome::no_acquisition);
    f=good;
    f[1]->anchors=false;
    CHECK(classify(births,false,f)==Outcome::no_acquisition);
    births[1].genome=10;
    CHECK(classify(births,false,good)==Outcome::no_acquisition);
}
int main() {
    check_probes();
    check_outcomes();
    std::cout << "invariants passed\n";
}
