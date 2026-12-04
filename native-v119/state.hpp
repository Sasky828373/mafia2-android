#pragma once
namespace m2v119 {
// Preserve the command buffer's actual comparison value while the
// depth test is disabled. Never assume a value before initialization.
template<class T>
constexpr T depthCompare(bool enabled,bool known,bool reference,T requested,T disabled,T previous){
    return enabled?requested:known&&!reference?previous:disabled;
}
// Front/back masks: 1=front, 2=back, 3=both. Merge only equal values.
template<class T,class Emit>
void stencil(bool known,bool reference,const T& oldFront,const T& oldBack,
             const T& front,const T& back,Emit emit){
    if(known&&oldFront==front&&oldBack==back)return;
    if(front==back){emit(3u,front);return;}
    if(reference||!known||!(oldFront==front))emit(1u,front);
    if(reference||!known||!(oldBack==back))emit(2u,back);
}
}
