#include <algorithm>
#include <array>
#include <iostream>
#include <stdexcept>
#include <string_view>

namespace {
using Cue = std::array<int,2>;
constexpr Cue cues[] = {{1,0},{0,1}};
struct Stimulus { Cue cue; int outcome; };

struct Recurrent {
    int gain;
    std::array<int,2> state{};
    void observe(Stimulus s) {
        for (int i=0; i<2; ++i)
            state[i] = std::clamp(state[i]+gain*(s.cue[i]*s.outcome),-1,1);
    }
    void reset() { state = {}; }
    int action(Cue x) const { return state[0]*x[0]+state[1]*x[1]>=0 ? 1 : -1; }
};

struct Plastic {
    int gain;
    std::array<int,2> weights{};
    void observe(Stimulus s) {
        const int driven = s.outcome;
        for (int i=0; i<2; ++i) {
            const int update = gain*(s.cue[i]*driven);
            weights[i] = std::max(-1,std::min(1,weights[i]+update));
        }
    }
    void reset() { weights = {}; }
    int action(Cue x) const { return weights[0]*x[0]+weights[1]*x[1]>=0 ? 1 : -1; }
};

struct CueOnly {
    void observe(Stimulus) {}
    void reset() {}
    int action(Cue x) const { return x[1] ? 1 : -1; }
};

int outcome(int map, int cue) { return (map>>cue)&1 ? 1 : -1; }

void panel(int target, int reversal, int orders, int delay, int condition) {
    // 0 informative, 1 opposite, 2..5 independent assignments, 6 reset.
    const int last = condition==1 ? target^3 :
                     condition>=2 && condition<=5 ? condition-2 : target;
    std::array<Stimulus,13> history{};
    for (int t=0; t<4; ++t) {
        const int cue = ((orders>>(t/2))&1) ^ (t%2);
        const int map = reversal && t<2 ? last^3 : last;
        history[t] = {cues[cue],outcome(map,cue)};
    }
    for (int query=0; query<2; ++query) {
        auto probe = [&](auto model, int id) {
            int ticks=0, work=0;
            for (; ticks<4+delay; ++ticks) {
                model.observe(history[ticks]);
                if (id) work += 8;
            }
            if (condition==6) model.reset();
            const auto x = cues[query];
            const int action = model.action(x);
            work += id ? 4 : 1;
            std::cout << target << ' ' << reversal << ' ' << orders << ' ' << delay << ' '
                      << condition << ' ' << query << ' ' << id << ' ' << x[0] << ' ' << x[1]
                      << ' ' << action << ' ' << outcome(target,query) << ' ' << ticks << ' '
                      << (condition==6) << ' ' << work;
            for (int j=0; j<ticks; ++j) {
                const auto& s = history[j];
                std::cout << ' ' << s.cue[0] << ' ' << s.cue[1] << ' ' << s.outcome;
            }
            std::cout << '\n';
        };
        probe(CueOnly{},0);
        probe(Recurrent{1},1);
        probe(Plastic{1},2);
        probe(Recurrent{2},3);
        probe(Plastic{2},4);
    }
}

void fixture(auto model, int gain) {
    model.observe({cues[0],-1});
    model.observe({cues[1],1});
    model.observe({cues[1],-1});
    model.observe({});
    if (model.action(cues[0])!=-1 || model.action(cues[1])!=(gain==1 ? 1 : -1))
        throw std::runtime_error("interference");
    model.reset();
    if (model.action(cues[0])!=1 || model.action(cues[1])!=1)
        throw std::runtime_error("reset");
}
}

int main(int argc, char** argv) {
    const std::string_view mode = argc==2 ? argv[1] : "";
    if (mode=="fixture") {
        for (int gain : {1,2}) {
            fixture(Recurrent{gain},gain);
            fixture(Plastic{gain},gain);
        }
        return 0;
    }
    if (mode!="panel") return 2;
    for (int map=0; map<4; ++map)
        for (int reversal : {0,1})
            for (int order=0; order<4; ++order)
                for (int delay : {1,9})
                    for (int condition=0; condition<7; ++condition)
                        panel(map,reversal,order,delay,condition);
    return std::cout.flush() ? 0 : 1;
}
