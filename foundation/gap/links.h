// A pair of empty squares linked by two stones is a potential forcing relation.
// Describe landing support, common targets, rival links and delayed intersections.
inline void extend(Row& r,U a,U b,U m){
 U z=a|b|m, ready=land(z), next=(ready<<1)&full, arena=ready|next;
 Map own(a|m,b,m,ready),opp(b,a|m,m,ready);
 for(auto q:{&own,&opp}){
  auto e=q==&own?&opp:&own;
  U safe=ready&~(e->win>>1),hot=0,opposed=0,latent=0,targets=0,overlap=0;
  int crosses=0,angular=0,contested=0,chains=0,unopposed=0,pressure=0;
  for(U v=arena;v;v&=v-1){
   U p=lo(v);
   U f=q->link[idx(p)],d=e->link[idx(p)];
   U active=f&arena;
   if((active&safe)&&(p&safe))hot|=p;
   if((active&next)&&(p&safe))latent|=p;
   if(active&(active-1)){
    angular+=pop(active&next);
    if(!(d&ready))unopposed++;
   }
   if((p&ready)&&(d&ready))opposed|=p;
   if(!(p&safe))continue;
   overlap|=targets&active;targets|=active;
   crosses+=pop(active&e->pairs);contested+=pop(f&d);
   pressure+=pop(active&((q->win>>1)|(e->win<<1)));
   for(U w=active;w;w&=w-1){
    U u=lo(w);
    if((u<<1)&full)chains+=pop(q->link[idx(u)+1]&safe&~p);
   }
  }
  r.count(hot);r.count(hot&~opposed);r.count(latent);r.count(hot&latent);
  r.count(targets&ready);r.count(overlap);r.count(targets&e->win);
  r.count(overlap&~e->pairs);r.count(hot&own.live);
  r.put(crosses);r.put(angular);r.put(contested);r.put(chains);
  r.put(unopposed);r.put(pressure);
  int count=0,vertical=0,risky=0,healthy=0;
  for(U w:lines){
   U gap=w&~z;
   if(w&(q==&own?b:(a|m)))continue;
   if(pop(gap)==3 && !(gap&~arena)){
    count++;vertical+=!!(gap&(gap<<1));risky+=!!(gap&e->pairs);
    healthy+=!(gap&~safe);
   }
  }
  r.put(count);r.put(vertical);r.put(risky);r.put(healthy);
 }
}
inline Row observed(U a,U b,U m,int level){
 Row r=features(a,b,m,3);
 if(level==4)extend(r,a,b,m);
 return r;
}
// Oriented comparison. Arguments are the frozen leading two admissible moves.
inline Row contrast(Row x,Row y,int margin){
 Row r;
 for(int i=0;i<x.n;i++)r.put(15+clamp(x.x[i]-y.x[i],-15,15));
 r.put(min(31,margin/1500));
 r.put(x.x[2]);
 r.put(x.x[3]);
 return r;
}
