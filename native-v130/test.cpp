#include <cassert>
#include <memory>
#include <vector>
#include <cstdio>
struct Coverage {unsigned pending=0,unsubmitted=0;};
int main(){
    std::vector<std::shared_ptr<Coverage>> frame;
    for(unsigned i=0;i<100000;++i) {
        auto owner=std::make_shared<Coverage>();
        auto deferredCoverage=owner;
        assert(owner.use_count()==2);
        frame.push_back(std::move(deferredCoverage));
        const auto& result=frame.back();
        ++result->pending;
        ++result->unsubmitted;
        assert(!deferredCoverage&&owner.use_count()==2);
        assert(owner->pending==1&&owner->unsubmitted==1);
        --result->unsubmitted;
        --result->pending;
        frame.pop_back();
        assert(owner.use_count()==1&&owner->pending==0&&owner->unsubmitted==0);
    }
    std::puts("V130: 100000 ownership transfer and completion checks passed");
}
