// Column-major bits with one sentinel per column. Functions shared with the trainer.
#pragma once
#include <cstdint>
#include <algorithm>
#include <array>
#include <cassert>
#include <string>
using namespace std;
using U=uint64_t;
constexpr U floorbit=0x40810204081ULL, full=floorbit*63, odd=floorbit*21, even=full^odd;
inline U col(int i){return 63ULL<<(7*i);}
inline int pop(U x){return __builtin_popcountll(x);}
inline U lo(U v){return v&-v;}
inline int idx(U v){return __builtin_ctzll(v);}
inline U land(U z){return (z+floorbit)&full;}
template<int d> inline U miss(U x){
 U a=x<<d,b=x>>d;
 return (a&(x<<(2*d))&((x<<(3*d))|b))|(b&(x>>(2*d))&((x>>(3*d))|a));
}
inline U holes(U x){return (miss<1>(x)|miss<7>(x)|miss<6>(x)|miss<8>(x))&full;}
template<int d>inline U runs(U x){U t=x&(x>>d);return t&(t>>(2*d));}
inline bool won(U x){return runs<1>(x)|runs<6>(x)|runs<7>(x)|runs<8>(x);}
struct Position{U a=0,b=0;};
inline Position parse(const string& s){
 Position p;
 for(auto m:s){
  assert(m>='0' && m<='6');
  U q=land(p.a|p.b)&col(m-'0');
  assert(q&&!won(p.b));p={p.b,p.a|q};
 }
 return p;
}
// Static legal mask: landing on an immediate four or covering a threatened
// landing, excluding support of an opponent four. Return legal if all lose.
inline U permitted(U a,U b){
 U legal=land(a|b),own=holes(a)&legal;
 if(own)return own;
 U trouble=holes(b), cover=trouble&legal;
 U safe=(cover?cover:legal)&~(trouble>>1);
 return safe?safe:(cover?cover:legal);
}
// Hold out entire six-placement ancestor groups including reflections.
inline U flip(U a) {
 U r=0;for(int i=0;i<7;i++)r|=((a>>(i*7))&63)<<((6-i)*7);
 return r;
}
inline U hashkey(U a,U b){
 U x=min(2*a+b,2*flip(a)+flip(b))*0x9e3779b97f4a7c15ULL;
 return x^(x>>31);
}
