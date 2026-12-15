#include "network.hpp"
#include <iostream>
using namespace am;

void require(bool ok) {
    if (!ok) throw std::runtime_error("control invariant");
}

struct Leak {
    double x{};
    void step(double c, double u) { x = .8*x+.2*(c+u); }
    double output() const { return x; }
};
struct Fatigue {
    double sensitivity=1, r=0;
    double output() const { return r; }
    void step(double c,double u) {
        r = sensitivity*(c+u);
        sensitivity = c || u ? .7*sensitivity : .98*sensitivity+.02;
    }
};
int main() {
    Ledger ledger{1000000};
    // P01 passive decay and P04 loss of short persistence.
    Path leaky{Leak{},ledger};
    leaky.step(1);
    require(leaky.model.x>.1);
    leaky.idle(64);
    require(leaky.model.x<1e-5);
    require(!discriminate(Path{Leak{},ledger},assignments(1)).passes());

    // P02 response diminishes for both inputs. Rest alone restores it.
    Path fatigue{Fatigue{},ledger};
    double first = response(fatigue,.8);
    for (int i=0; i<8; ++i) fatigue.step(.8);
    fatigue.idle(1);
    require(response(fatigue,.8)<first*.2);
    require(response(fatigue,0,.8)<first*.2);
    fatigue.idle(256);
    require(response(fatigue,.8)>first*.95);

    // P03 broad sensitivity in the gain fixture includes the outcome alone.
    auto rows = screen(ledger);
    require(rows[0].us-rows[1].us>.1);
    require(!discriminate(Path{gain_switch(),ledger},assignments(1)).passes());

    // P05 a Boolean latch persists until reset, a delay line copies once.
    Boolean latch;
    latch.table[0] = 10;
    latch.table[7] = 10;
    Path bit{latch,ledger};
    bit.step(1);
    bit.idle(512);
    require(bit.model.output()==1);
    bit.model = latch;
    bit.idle(512);
    require(bit.model.output()==0);
    Boolean delay;
    for (unsigned i=1; i<8; ++i) {
        delay.inputs[i][0]=i-1;
        delay.table[i]=10;
    }
    Path copy{delay,ledger};
    copy.step(1);
    copy.idle(6);
    require(!copy.model.output());
    copy.step();
    require(copy.model.output());
    copy.step();
    require(!copy.model.output());

    // P06 reverse after a randomized gap, keeping the original history as sham.
    for (unsigned seed=1; seed<=32; ++seed) {
        auto h = assignments(seed);
        Pcg32 rng(seed);
        int gap = 24+int(rng.below(25));
        auto trained = train(Path{Learner{},ledger},h[0],gap,32);
        require(response(trained,.8)>response(trained,-.8));
        auto switched = trained;
        auto sham = trained;
        unsigned rewarded = 0;
        for (unsigned j=0; rewarded<7; ++j) {
            auto t = h[1][j%12];
            for (int i=0; i<8; ++i) {
                double u = i>=4 && t.reward ? .8 : 0;
                switched.step(t.cue,u);
                sham.step(-t.cue,u);
            }
            rewarded += t.reward;
            switched.idle(gap);
            sham.idle(gap);
        }
        require(response(sham,.8)>response(sham,-.8));
        require(response(switched,-.8)>response(switched,.8));
        require(response(trained,-.8)==0);
    }
    std::cout << "P01-P06 engineering controls passed\n";
}
