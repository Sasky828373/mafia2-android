#pragma once
#include <chrono>
#include <condition_variable>
#include <cstddef>
#include <cstdint>
#include <map>
#include <mutex>
namespace m2v97 {
// All methods, including registration destruction, run under the same kernel mutex.
class TargetWake {
    std::map<std::uint32_t,std::condition_variable*> waiters;
public:
    class Registration {
        TargetWake& owner;
        const std::uint32_t tid;
    public:
        Registration(TargetWake& w,std::uint32_t id,std::condition_variable& cv):owner(w),tid(id) {
            if(tid)owner.waiters.emplace(tid,&cv);
        }
        Registration(const Registration&)=delete;
        Registration& operator=(const Registration&)=delete;
        ~Registration(){if(tid)owner.waiters.erase(tid);}
    };
    void notify(std::uint32_t tid){auto it=waiters.find(tid);if(it!=waiters.end())it->second->notify_one();}
    template<class Pred> bool wait(std::unique_lock<std::mutex>& lock,std::uint32_t tid,std::uint32_t ms,Pred pred){
        if(pred())return true;
        if(!ms)return false;
        std::condition_variable cv;
        Registration registration(*this,tid,cv);
        if(ms==UINT32_MAX){cv.wait(lock,pred);return true;}
        return cv.wait_for(lock,std::chrono::milliseconds(ms),pred);
    }
};
constexpr std::size_t MiB=1024u*1024, Total=32*MiB, Large=8*MiB;
inline constexpr bool largeShadow(bool enabled,bool dynamic,std::size_t n,std::size_t used,std::size_t largeUsed){
    return enabled && dynamic && n>MiB && n<=4*MiB && used<=Total && n<=Total-used && largeUsed<=Large && n<=Large-largeUsed;
}
}
