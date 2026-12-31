// Use the original recursive split fitter on within-state residuals.
#include "fit_core.h"
int main(int argc,char**argv){
 assert(argc==5);
 string arm=argv[1]; int level=arm=="expanded"?4:3, rounds=atoi(argv[3]);
 rng.seed(atoi(argv[2]));minimum=10;eta=.105;
 ifstream src(argv[4]); string raw((istreambuf_iterator<char>(src)),{});
 Policy student(raw.c_str());student.level=level;
 string p;vector<int> start,repeat;int agree=0,pairs=0,count=0;
 while(cin>>p){
  auto [a,b]=parse(p);U landings=land(a|b);
  int y[7],votes;vector<int> options;
  for(int i=0;i<7;i++){cin>>y[i];if(y[i]!=-3000)options.push_back(i);}
  cin>>votes;assert(cin&&options.size()>=2);
  int best=*max_element(y,y+7);
  vector<pair<int,int>> ranked;
  for(int j:options){
    Row row=observed(a,b,col(j)&landings,level);
    int total=0;for(auto&t:student.forest)total+=apply_tree(t,row);
    ranked.emplace_back(total,j);
  }
  stable_sort(ranked.begin(),ranked.end(),[](auto u,auto v){return u.first>v.first;});
  int x=ranked[0].second,w=ranked[1].second;
  bool wrong=y[x]<best;
  bool pair=(arm=="pair"||arm=="margin")&&count%4&&max(y[x],y[w])==best;
  ++count;pairs+=pair;agree+=!wrong;
  int weight=1;
  if(arm=="disagree"||arm=="iter"||arm=="expanded")weight+=wrong*2;
  if(arm=="shared")weight+=(votes>=4)*2;
  int st=rows.size();start.push_back(st);repeat.push_back(weight);
  for(auto [score,j]:ranked){
    if(pair&&j!=x&&j!=w)continue;
    rows.push_back(observed(a,b,col(j)&landings,level));
    auto value=[](int v){return abs(v)>800?copysign(1.+(abs(v)-1000)*.003,v):.68*tanh(v/120.);};
    double target=pair&&arm=="pair"?(y[j]==best?.20:-.20):value(y[j]);
    residual.push_back(target-score/100000.);
  }
  rootEnds.push_back(rows.size());
 }
 fields=rows[0].n;columns.resize(fields);
 for(int j=0;j<fields;j++)for(auto&r:rows)columns[j].push_back(r.x[j]);
 for(int n=0;n<rounds;n++){
  vector<int> ids;
  for(int j=0;j<count;j++){
   int a=start[j],b=rootEnds[j];
   double avg=accumulate(residual.begin()+a,residual.begin()+b,0.)/(b-a);
   bool keep=rng()%100<85;
   for(int i=a;i<b;i++){
    residual[i]-=avg;if(keep)for(int r=0;r<repeat[j];r++)ids.push_back(i);
   }
  }
  Tree t;grow(t,ids,0,ids.size(),6);
  for(int i=0;i<int(rows.size());i++)residual[i]-=apply_tree(t,rows[i])/100000.;
  student.forest.push_back(t);
 }
 cout<<level<<'\n';
 for(auto&t:student.forest){
  cout<<t.size();for(auto n:t)cout<<" "<<n.key<<" "<<n.cut<<" "<<n.right<<" "<<n.score;
  cout<<'\n';
 }
 cerr<<count<<" "<<agree<<" "<<pairs<<" "<<rows.size()<<" "<<fields<<endl;
}
