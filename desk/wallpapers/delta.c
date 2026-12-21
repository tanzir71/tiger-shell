// Procedural "delta" wallpapers: domain-warped height field lit like wet silk.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef struct{float x,y,z;}v3;
static unsigned char P[512];
static void seed(unsigned s){int i;unsigned char t[256];for(i=0;i<256;i++)t[i]=i;for(i=255;i>0;i--){s=s*1664525u+1013904223u;int j=(s>>16)%(i+1);unsigned char a=t[i];t[i]=t[j];t[j]=a;}for(i=0;i<512;i++)P[i]=t[i&255];}
static inline float fade(float t){return t*t*t*(t*(t*6-15)+10);}
static inline float g2(int h,float x,float y){switch(h&7){case 0:return x+y;case 1:return x-y;case 2:return -x+y;case 3:return -x-y;case 4:return 1.414f*x;case 5:return -1.414f*x;case 6:return 1.414f*y;default:return -1.414f*y;}}
static float pn(float x,float y){int X=(int)floorf(x),Y=(int)floorf(y);x-=X;y-=Y;X&=255;Y&=255;float u=fade(x),v=fade(y);int A=P[X]+Y,B=P[X+1]+Y;
 float a=g2(P[A&511],x,y),b=g2(P[B&511],x-1,y),c=g2(P[(A+1)&511],x,y-1),d=g2(P[(B+1)&511],x-1,y-1);
 return (a+u*(b-a))+v*((c+u*(d-c))-(a+u*(b-a)));}
static float fbm(float x,float y,int o){float s=0,a=.5f;for(int i=0;i<o;i++){s+=a*pn(x,y);x=x*1.9f+13.7f;y=y*1.9f-7.1f;a*=.46f;}return s;}
static float FX,FY,ROT,WARP,SCALE;
static float H(float x,float y,float*m){float c=cosf(ROT),s=sinf(ROT);float u=(x*c-y*s)*FX*SCALE,v=(x*s+y*c)*FY*SCALE;
 float q1=fbm(u+1.7f,v+9.2f,3),q2=fbm(u+8.3f,v+2.8f,3);
 float r1=fbm(u+WARP*q1+3.1f,v+WARP*q2+4.4f,2),r2=fbm(u+WARP*q1+7.7f,v+WARP*q2+1.3f,2);
 *m=q1; return fbm(u+WARP*1.15f*r1,v+WARP*1.15f*r2,2)+.18f*r1;}
static float ss(float a,float b,float x){x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x);}
static v3 mix(v3 a,v3 b,float t){v3 r={a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t};return r;}
static v3 hex(const char*h){unsigned v=strtoul(h,0,16);v3 r={powf(((v>>16)&255)/255.f,2.2f),powf(((v>>8)&255)/255.f,2.2f),powf((v&255)/255.f,2.2f)};return r;}
// args: out W H seed rot fx fy warp scale bump c0 c1 c2 c3 hi spec gloss fireflies vign [rim]
static unsigned char *render(int n,char**a,int W,int Hh){
 unsigned sd=(unsigned)strtoul(a[4],NULL,10);ROT=atof(a[5]);FX=atof(a[6]);FY=atof(a[7]);WARP=atof(a[8]);SCALE=atof(a[9]);float bump=atof(a[10]);
 v3 c[4]={hex(a[11]),hex(a[12]),hex(a[13]),hex(a[14])},hi=hex(a[15]);float spec=atof(a[16]),gloss=atof(a[17]);int ff=atoi(a[18]);float vg=atof(a[19]);float RIM=n>20?atof(a[20]):.25f;
 seed(sd);float*h=malloc(sizeof(float)*W*Hh),*mm=malloc(sizeof(float)*W*Hh);
 if(!h||!mm){free(h);free(mm);return NULL;}
 #pragma omp parallel for schedule(dynamic,8)
 for(int y=0;y<Hh;y++){
  for(int x=0;x<W;x++){h[y*W+x]=H((x-.5f*W)/Hh+3,(y-.5f*Hh)/Hh+5,&mm[y*W+x]);}
  #ifdef TIGER_WEAVE
  woven_row(Hh);
  #endif
 }
 float lo=1e9,hh=-1e9;for(int i=0;i<W*Hh;i++){if(h[i]<lo)lo=h[i];if(h[i]>hh)hh=h[i];}
 float*fb=calloc(W*Hh*3,sizeof(float));
 if(!fb||hh<=lo){free(h);free(mm);free(fb);return NULL;}
 #pragma omp parallel for schedule(dynamic,8)
 for(int y=0;y<Hh;y++){
  for(int x=0;x<W;x++){int x0=x>0?x-1:0,x1=x<W-1?x+1:x,y0=y>0?y-1:0,y1=y<Hh-1?y+1:y;
  float dx=(h[y*W+x1]-h[y*W+x0])*Hh*.5f*bump,dy=(h[y1*W+x]-h[y0*W+x])*Hh*.5f*bump;
  float l=1/sqrtf(dx*dx+dy*dy+1);v3 N={-dx*l,-dy*l,l};
  float t=(h[y*W+x]-lo)/(hh-lo); t=ss(.1f,.92f,t+.22f*mm[y*W+x]);
  v3 k=t<.38f?mix(c[0],c[1],t/.38f):t<.72f?mix(c[1],c[2],(t-.38f)/.34f):mix(c[2],c[3],(t-.72f)/.28f);
  // key light from upper left, broad softbox + narrow strip
  float L=N.x*-.45f+N.y*-.62f+N.z*.64f;float dif=.30f+.85f*(L>0?L:0);
  v3 R={2*N.z*N.x,2*N.z*N.y,2*N.z*N.z-1};
  float sb=ss(.1f,.95f,R.x*-.5f+R.y*-.62f+R.z*.35f);
  float st=expf(-powf((R.x*.82f+R.y*-.45f-.35f)*gloss,2))*ss(-.2f,.5f,R.z+.4f);
  float fr=powf(1-N.z,2.2f);
  float e=spec*(.60f*powf(sb,3.0f)+.55f*st);v3 rim=mix(c[2],c[3],.35f);
  float px=(x-.5f*W)/W,py=(y-.5f*Hh)/Hh;float V=1-vg*ss(.2f,.85f,sqrtf(px*px*1.2f+py*py*1.4f));
  float*o=fb+3*(y*W+x);float q=RIM*fr;v3 sp=mix(mix(c[1],c[2],.92f),hi,ss(.22f,1.0f,e/(spec+1e-4f)));o[0]=(k.x*dif+sp.x*e*1.15f+rim.x*q)*V;o[1]=(k.y*dif+sp.y*e*1.15f+rim.y*q)*V;o[2]=(k.z*dif+sp.z*e*1.15f+rim.z*q)*V;}
  #ifdef TIGER_WEAVE
  woven_row(Hh);
  #endif
 }
 free(h);free(mm);
 // fireflies
 unsigned s=sd*7919u+17;for(int i=0;i<ff;i++){s=s*1664525u+1013904223u;float fx=(s>>8)%100000/100000.f;s=s*1664525u+1013904223u;float fy=(s>>8)%100000/100000.f;s=s*1664525u+1013904223u;float fr=(s>>8)%1000/1000.f;
  fy=.2f+.7f*fy;float rad=(1.6f+3.2f*fr*fr)*Hh/1800.f,gl=rad*(7+10*fr);int R=(int)(gl*3);float cx=fx*W,cy=fy*Hh;float amp=.35f+.9f*fr;
  for(int y=(int)cy-R;y<=(int)cy+R;y++)for(int x=(int)cx-R;x<=(int)cx+R;x++){if(x<0||y<0||x>=W||y>=Hh)continue;float d2=(x-cx)*(x-cx)+(y-cy)*(y-cy);
   float v=amp*(expf(-d2/(2*rad*rad))*2.2f+.022f*expf(-d2/(2*gl*gl)));float*o=fb+3*(y*W+x);o[0]+=.80f*v;o[1]+=.95f*v;o[2]+=.22f*v;}}
 unsigned char*u=malloc(W*Hh*3);unsigned g=12345;
 if(!u){free(fb);return NULL;}
 for(int i=0;i<W*Hh;i++){g=g*1664525u+1013904223u;float nz=((g>>16)&255)/255.f-.5f;for(int k=0;k<3;k++){float v=fb[3*i+k];v=v/(1+.22f*v)*1.06f;v=powf(v<0?0:v,1/2.2f)*255+nz*2.4f;u[3*i+k]=v<0?0:v>255?255:v;}}
 free(fb);
 return u;
}

#ifndef TIGER_WEAVE
int main(int n, char **a) {
    if (n != 20 && n != 21) return 2;
    long w = strtol(a[2], NULL, 10), h = strtol(a[3], NULL, 10);
    if (w < 2 || h < 2 || w > 16384 || h > 16384 || w*h > 40000000) return 2;
    unsigned char *pixels = render(n, a, w, h);
    if (!pixels) return 1;
    FILE *file = fopen(a[1], "wb");
    if (!file) { free(pixels); return 1; }
    fprintf(file, "P6\n%ld %ld\n255\n", w, h);
    size_t count = (size_t)w*h*3;
    int ok = fwrite(pixels, 1, count, file) == count;
    free(pixels);
    return fclose(file) || !ok;
}
#endif
