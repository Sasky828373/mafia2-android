#pragma once
namespace m2v120 {
template<bool Quiet,class Read>
inline int diagnosticMode(Read read){
    if constexpr(Quiet)return 0;
    else return read();
}
template<bool Quiet,class Trace>
inline bool fastAllowed(int slow,Trace trace){
    if constexpr(Quiet)return true;
    else return !slow && !trace();
}
}
