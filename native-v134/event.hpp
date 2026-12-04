#pragma once
namespace m2v134 {
// State, registration, predicate checks and acquisition share the kernel lock.
template<class Notify>
inline void setEvent(bool& state,Notify&& notify) {
    if(state)return;
    state=true;
    notify();
}
}
