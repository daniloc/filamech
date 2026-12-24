#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace std;
struct P{
 float x,y,z;
 P operator +(P b)const{return{x+b.x,y+b.y,z+b.z};}
 P operator -(P b)const{return{x-b.x,y-b.y,z-b.z};}
 P operator *(float k)const{return{x*k,y*k,z*k};}
 float dot(P b)const{return x*b.x+y*b.y+z*b.z;}
 P cross(P b)const{return{y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 P unit()const{return *this*(1.f/sqrtf(dot(*this)+1e-20f));}
};
int main(int argc,char** argv){
 int w=atoi(argv[1]),h=atoi(argv[2]);
 float s=atof(argv[3]);
 vector<float> z(w*h,-1e5);
 vector<P> n(w*h),rgb(w*h);
 P t[4];
 while(fread(t,sizeof(t),1,stdin)==1){
  P a=t[0]*s+P{w*.5f,h*.5f,0},b=t[1]*s+P{w*.5f,h*.5f,0},c=t[2]*s+P{w*.5f,h*.5f,0},u=b-a,v=c-a,k=u.cross(v);
  if(k.z<1e-6) continue;
  P norm=k.unit();
  for(int y=max(0,int(min({a.y,b.y,c.y})));y<=min(h-1,int(max({a.y,b.y,c.y})));y++)
  for(int x=max(0,int(min({a.x,b.x,c.x})));x<=min(w-1,int(max({a.x,b.x,c.x})));x++){
   float e=((x-a.x)*v.y-(y-a.y)*v.x)/k.z,f=((y-a.y)*u.x-(x-a.x)*u.y)/k.z;
   if(e<-.0001||f<-.0001||e+f>1.0001)continue;
   int i=y*w+x;
   float d=a.z+u.z*e+v.z*f;
   if(z[i]<d){z[i]=d;n[i]=norm;rgb[i]=t[3];}
  }
 }
 P sun=P{-.6f,1,.48f}.unit(),eye={0,0,1};
 for(int y=h-1;y>=0;y--)for(int x=0;x<w;x++){
  int i=y*w+x;P col={245,244,239};
  if(z[i]>-1e4){
   float oc=0;
   for(int j=0;j<56;j++){
    float r=2+powf((j+.5f)/56.f,1.65)*105;
    float a=j*2.4f+((x*147+y*571)%979)*.00642f;
    int dx=round(r*cosf(a)),dy=round(r*sinf(a));
    if(x+dx<0||x+dx>=w||y+dy<0||y+dy>=h)continue;
    P d={float(dx),float(dy),z[i+dx+dy*w]-z[i]};
    oc+=max(0.f,d.unit().dot(n[i])-.04f)*max(0.f,1-d.dot(d)/49000.f);
   }
   float shadow=0;
   for(float j=4;j<440;j+=3){
    int tx=round(x+j*sun.x),ty=round(y+j*sun.y);
    if(tx<0||ty>=h)break;
    float diff=z[tx+ty*w]-z[i]-j*sun.z;
    if(diff>2&&diff<j*.25+13){shadow=.84;break;}
   }
   float li=.665+.12*n[i].y+.42*max(0.f,n[i].dot(sun))*(1-shadow)+.11*max(0.f,n[i].dot(P{.8f,.4f,-.3f}));
   float spec=powf(max(0.f,n[i].dot((eye+sun).unit())),26)*38*(1-shadow)+powf(1-n[i].z,4)*21;
   col=(rgb[i]*li+P{spec,spec,spec})*max(.32f,1-oc*.04f);
  }
  for(float v:{col.x,col.y,col.z})putchar(int(clamp(v,0.f,255.f)));
 }
}
