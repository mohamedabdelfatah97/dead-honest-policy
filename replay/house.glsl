#version 300 es
// Draws the house. There are no 3D models: every shape is a formula that says how far away it is.
// For each point of the picture, a ray walks from the camera until it touches something.
precision highp float;
out vec4 result;
uniform vec2 size;
uniform float time;
uniform vec4 candles;          // how brightly each candle burns
uniform vec4 robot;            // x, height, z, direction
uniform vec4 robotMood;        // ears direction, ears raised, fear, eyelids
uniform vec4 ghost;            // x, height, z, direction
uniform vec4 ghostMood;        // visible, scare, 0, 0
uniform vec4 creak;            // x, z, ring radius, strength
uniform vec3 creakColour;
uniform vec4 voice;            // x, height, z, strength: the lie on its way
uniform vec4 flash;            // x, height, z, strength
uniform vec4 belief;           // how sure the hunter's memory is of each room
uniform vec3 eye, target;
uniform float zoom;

#define R(a) mat2(cos(a),-sin(a),sin(a),cos(a))
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float box(vec3 p,vec3 b,float r){vec3 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.)-r;}
float cyl(vec3 p,float r,float h,float e){vec2 d=abs(vec2(length(p.xz),p.y))-vec2(r,h)+e;return min(max(d.x,d.y),0.)+length(max(d,0.))-e;}
float ball(vec3 p,vec3 r){float k=length(p/r);return k*(k-1.)/length(p/(r*r));}
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}

// Every shape has a number for its material.
vec2 near(vec2 a,vec2 b){return a.x<b.x?a:b;}
vec3 candleAt(int i){return vec3(i%2==0?-.62:3.58,1.27,i/2==0?-3.62:.62);}

vec2 robotShape(vec3 p){
  p-=robot.xyz; 
  if(length(p-vec3(0,.8,0))>1.35)return vec2(length(p-vec3(0,.8,0))-1.1,1);
  p.xz*=R(robot.w);
  vec3 q=p;q.x=abs(q.x);
  float step1=sin(time*14.)*.06*robotMood.w;
  vec2 d=vec2(ball(p-vec3(.17,.1+max(step1,0.),.05),vec3(.15,.11,.21)),21);
  d=near(d,vec2(ball(p-vec3(-.17,.1+max(-step1,0.),.05),vec3(.15,.11,.21)),21));
  float body=box(p-vec3(0,.47,0),vec3(.29,.25,.23),.13);
  d=near(d,vec2(body,20));
  d=near(d,vec2(length(p-vec3(0,.5,.22))-.055,24));
  d=near(d,vec2(ball(q-vec3(.36,.45+.25*robotMood.z,.06),vec3(.08,.17,.09)),21));
  d=near(d,vec2(cyl(p-vec3(0,.76,0),.09,.08,.02),21));
  vec3 h=p-vec3(0,1.08,0);
  d=near(d,vec2(box(h,vec3(.42,.29,.31),.16),20));
  d=near(d,vec2(box(h-vec3(0,-.01,.27),vec3(.33,.2,.07),.06),22));
  // the big ears turn towards the sound
  float a=robotMood.x;
  for(float s=-1.;s<2.;s+=2.){
    vec3 e=p-vec3(.5*s,1.27+.08*robotMood.y,0);
    e.xy*=R(s*(.32-.15*robotMood.y));
    vec3 c=e-vec3(0,.12,0);
    c.xz*=R(a);
    float dish=max(ball(c,vec3(.27,.3,.13)),-ball(c-vec3(0,0,.12),vec3(.22,.25,.12)));
    d=near(d,vec2(dish*.8,23));
    d=near(d,vec2(length(c-vec3(0,0,.06))-.05,24));
  }
  return d;
}

vec2 candleShape(vec3 p){             // a small table with a candle on it
  vec2 d=vec2(cyl(p-vec3(0,.72,0),.4,.04,.02),10);
  d=near(d,vec2(cyl(p-vec3(0,.36,0),.05,.36,.01),10));
  d=near(d,vec2(cyl(p-vec3(0,.03,0),.22,.03,.02),10));
  d=near(d,vec2(cyl(p-vec3(0,.785,0),.17,.025,.02),12));
  d=near(d,vec2(cyl(p-vec3(0,.96,0),.075,.17,.02),11));
  return near(d,vec2(cyl(p-vec3(0,1.15,0),.012,.04,.0),13));
}

vec2 hall(vec3 p){
  vec2 d=vec2(cyl(p-vec3(-.05,.012,.1),1.2,.014,.01),30);
  vec3 c=p-vec3(-1.35,0,-1.62);                                   // grandfather clock
  d=near(d,vec2(box(c-vec3(0,.95,0),vec3(.27,.75,.2),.03),10));
  d=near(d,vec2(box(c-vec3(0,.13,0),vec3(.34,.13,.26),.03),10));
  d=near(d,vec2(box(c-vec3(0,1.85,0),vec3(.34,.3,.26),.06),10));
  d=near(d,vec2(cyl((c-vec3(0,1.87,.26)).xzy,.21,.02,.01),31));
  d=near(d,vec2(box(c-vec3(0,.95,.19),vec3(.15,.5,.03),.01),14));
  vec3 k=c-vec3(0,1.4,.24);k.xy*=R(sin(time*3.14)*.25);
  d=near(d,vec2(min(box(k-vec3(0,-.3,0),vec3(.012,.3,.01),0.),cyl((k-vec3(0,-.62,0)).xzy,.075,.015,.01)),12));
  vec3 s=p-vec3(-1.72,0,1.45);                                    // umbrella stand
  d=near(d,vec2(max(cyl(s-vec3(0,.25,0),.17,.25,.02),-cyl(s-vec3(0,.35,0),.14,.25,.0)),12));
  vec3 u=s-vec3(0,.5,0);u.xy*=R(.2);
  d=near(d,vec2(cyl(u,.035,.45,.03),32));
  u=s-vec3(.03,.48,0);u.zy*=R(-.22);
  return near(d,vec2(cyl(u,.03,.42,.03),33));
}
vec2 kitchen(vec3 p){
  vec2 d=vec2(box(p-vec3(-.55,.42,-1.62),vec3(1.2,.42,.32),.03),34);
  d=near(d,vec2(box(p-vec3(-.55,.87,-1.6),vec3(1.26,.04,.37),.02),35));
  vec3 s=p-vec3(-1.2,.45,-1.55);
  d=near(d,vec2(box(s,vec3(.4,.45,.36),.04),14));                 // stove
  d=near(d,vec2(cyl(s-vec3(0,.6,0),.22,.14,.04),12));
  d=near(d,vec2(cyl(s-vec3(0,.76,0),.23,.02,.02),12));
  d=near(d,vec2(length(s-vec3(0,.81,0))-.04,14));
  d=near(d,vec2(box(s-vec3(0,-.02,.36),vec3(.26,.16,.02),.02),36));
  d=near(d,vec2(cyl(p-vec3(.1,1.02,-1.65),.1,.12,.03),32));       // jars
  d=near(d,vec2(cyl(p-vec3(.38,.99,-1.68),.08,.09,.03),33));
  vec3 b=p-vec3(1.45,0,1.4);                                      // barrel
  d=near(d,vec2(cyl(b-vec3(0,.38,0),.27+.05*cos(clamp(b.y-.38,-.4,.4)*3.),.38,.03),10));
  d=near(d,vec2(cyl(vec3(b.x,abs(b.y-.38)-.2,b.z),.325,.025,.01),14));
  return d;
}
vec2 study(vec3 p){
  vec2 d=vec2(box(p-vec3(.15,.012,.1),vec3(1.15,.014,.95),.01),37);
  vec3 t=p-vec3(-1.5,0,.1);                                       // desk
  d=near(d,vec2(box(t-vec3(0,.78,0),vec3(.42,.04,.85),.02),10));
  d=near(d,vec2(box(t-vec3(0,.4,.55),vec3(.36,.36,.24),.02),10));
  d=near(d,vec2(box(vec3(t.x,t.y-.4,t.z+.75)-vec3(0),vec3(.36,.38,.04),.01),10));
  d=near(d,vec2(box(t-vec3(.05,.835,.05),vec3(.2,.01,.27),.0),38));
  d=near(d,vec2(box(t-vec3(-.05,.87,.55),vec3(.2,.045,.15),.01),32));
  vec3 b=t-vec3(-.03,.95,.56);b.xz*=R(.35);
  d=near(d,vec2(box(b,vec3(.18,.035,.13),.01),33));
  vec3 g=p-vec3(-1.45,0,-1.45);                                   // globe
  d=near(d,vec2(length(g-vec3(0,.95,0))-.33,39));
  d=near(d,vec2(cyl(g-vec3(0,.35,0),.04,.35,.01),12));
  d=near(d,vec2(cyl(g-vec3(0,.04,0),.24,.04,.02),10));
  vec3 r=g-vec3(0,.95,0);r.xy*=R(.4);
  return near(d,vec2(length(vec2(length(r.xy)-.39,r.z))-.02,12));
}
vec2 shelf(vec3 p,float w){
  float f=max(box(p-vec3(0,.72,0),vec3(w,.72,.2),.02),-box(vec3(p.x,mod(p.y-.06,.46)-.21,p.z-.08),vec3(w-.05,.185,.2),.0));
  f=max(f,p.y-1.44);
  float s=floor((p.y-.06)/.46),i=floor(p.x/.085);
  float h=.24+.1*hash(vec2(i,s)+.5);
  float b=box(vec3(mod(p.x,.085)-.0425,p.y-.06-s*.46-h*.5,p.z-.02),vec3(.037,h*.5,.13),.008);
  b=max(b,max(abs(p.x)-w+.05,p.y-1.4));
  return near(vec2(f,10),vec2(b*.7,40));
}
vec2 library(vec3 p){
  vec2 d=vec2(cyl(p-vec3(.0,.012,.15),1.1,.014,.01),41);
  d=near(d,shelf(p-vec3(-1.27,0,-1.72),.62));
  vec3 q=p-vec3(-1.72,0,1.27);q.xz=vec2(-q.z,q.x);
  d=near(d,shelf(q,.62));
  vec3 c=p-vec3(1.35,0,1.3);c.xz*=R(2.45);                        // armchair
  float a=box(c-vec3(0,.3,0),vec3(.42,.17,.4),.09);
  a=smin(a,box(c-vec3(0,.65,-.36),vec3(.42,.42,.12),.1),.06);
  a=smin(a,box(vec3(abs(c.x)-.42,c.y-.42,c.z),vec3(.1,.22,.4),.09),.05);
  d=near(d,vec2(a,42));
  return near(d,vec2(box(c-vec3(0,.48,.05),vec3(.31,.07,.33),.06),43));
}

vec2 scene(vec3 p){
  vec2 d=vec2(box(p-vec3(0,-.2,0),vec3(4.45,.2,4.45),.05),2);
  d=near(d,vec2(p.y+.75,1));
  d=near(d,vec2(box(p-vec3(0,-.55,0),vec3(4.2,.25,4.2),.03),7));
  if(p.y>3.2)return near(d,vec2(p.y-2.7,3));
  // tall walls at the back, with windows, and low ones in front
  float b=box(p-vec3(0,1.3,-4.3),vec3(4.45,1.35,.12),.02);
  b=max(b,-box(p-vec3(2.25,1.75,-4.3),vec3(.62,.6,.4),.0));
  float l=box(p-vec3(-4.3,1.3,0),vec3(.12,1.35,4.45),.02);
  l=max(l,-box(p-vec3(-4.3,1.65,2.2),vec3(.4,.6,.62),.0));
  l=max(l,-box(p-vec3(-4.3,1.65,-2.),vec3(.4,.6,.5),.0));
  d=near(d,vec2(min(b,l),3));
  float bars=min(box(p-vec3(2.25,1.75,-4.3),vec3(.62,.025,.03),0.),box(p-vec3(2.25,1.75,-4.3),vec3(.025,.6,.03),0.));
  bars=min(bars,min(box(p-vec3(-4.3,1.65,2.2),vec3(.03,.025,.62),0.),box(p-vec3(-4.3,1.65,2.2),vec3(.03,.6,.025),0.)));
  bars=min(bars,min(box(p-vec3(-4.3,1.65,-2.),vec3(.03,.025,.5),0.),box(p-vec3(-4.3,1.65,-2.),vec3(.03,.6,.025),0.)));
  d=near(d,vec2(bars,5));
  float front=min(box(p-vec3(0,.1,4.3),vec3(4.45,.22,.12),.02),box(p-vec3(4.3,.1,0),vec3(.12,.22,4.45),.02));
  vec3 q=abs(p);
  float inner=min(max(box(p-vec3(0,.5,0),vec3(.1,.52,4.2),.02),.68-abs(q.z-2.1)),max(box(p-vec3(0,.5,0),vec3(4.2,.52,.1),.02),.68-abs(q.x-2.1)));
  d=near(d,vec2(min(front,inner),4));
  float rail=min(max(box(p-vec3(0,1.04,0),vec3(.15,.04,4.2),.02),.66-abs(q.z-2.1)),max(box(p-vec3(0,1.04,0),vec3(4.2,.04,.15),.02),.66-abs(q.x-2.1)));
  float post=min(box(vec3(q.x,p.y-.53,abs(q.z-2.1)-.68),vec3(.14,.55,.05),.02),box(vec3(abs(q.x-2.1)-.68,p.y-.53,q.z),vec3(.05,.55,.14),.02));
  d=near(d,vec2(min(rail,post),5));
  d=near(d,vec2(box(p-vec3(-2.05,.95,-4.17),vec3(.5,.95,.05),.02),6));   // front door
  d=near(d,vec2(length(p-vec3(-1.7,.95,-4.08))-.05,12));
  // the furniture of this room only; never step over a border blindly
  vec3 r=p-vec3(p.x<0.?-2.1:2.1,0,p.z<0.?-2.1:2.1);
  vec2 f=p.z<0.?(p.x<0.?hall(r):kitchen(r)):(p.x<0.?study(r):library(r));
  f=near(f,candleShape(r-vec3(1.48,0,-1.5)));
  d=near(d,f);
  float border=max(min(q.x,q.z),.06);
  if(border<d.x)d=vec2(border,0);
  return near(d,robotShape(p));
}

float ghostShape(vec3 p){
  p-=ghost.xyz;
  float big=1.+.35*ghostMood.y;
  p/=big;
  p.xz*=R(ghost.w);
  p.z-=.16*ghostMood.y*max(p.y-.4,0.);
  float a=atan(p.x,p.z);
  float wide=.4+.12*smoothstep(1.1,.2,p.y);
  float d=length(vec3(p.x,p.y-clamp(p.y,.3,1.2),p.z)/vec3(wide/.5,1,wide/.5))-.5;
  d=max(d,.24+.09*sin(a*5.+time*3.)-p.y);
  vec3 q=vec3(abs(p.x)-.52,p.y-.78-.35*ghostMood.y,p.z-.18);
  q.xy*=R(-.5-.7*ghostMood.y);
  d=smin(d,ball(q,vec3(.24,.11,.12)),.14);
  return d*.6*big;
}

vec3 normalAt(vec3 p){vec2 e=vec2(.0015,0);return normalize(vec3(scene(p+e.xyy).x-scene(p-e.xyy).x,scene(p+e.yxy).x-scene(p-e.yxy).x,scene(p+e.yyx).x-scene(p-e.yyx).x));}
float shadow(vec3 p,vec3 dir,float far,float soft){
  float s=1.,t=.02;
  for(int i=0;i<90&&t<far;i++){vec2 w=scene(p+dir*t);float h=w.x;if(w.y>.5)s=min(s,soft*h/t);if(s<.004)break;t+=clamp(h*.6,.02,.16);}
  s=clamp(s,0.,1.);return s*s*(3.-2.*s);
}
float hidden(vec3 p,vec3 n){float o=0.,k=1.;for(int i=1;i<6;i++){float h=.05*float(i*i)*.55+.02;vec2 w=scene(p+n*h);if(w.y>.5)o+=(h-w.x)*k;k*=.72;}return clamp(1.-1.5*o,0.,1.);}

vec3 wood(vec2 p,vec3 a,vec3 b){
  float i=floor(p.x/.3);float j=floor(p.y/1.9+hash(vec2(i,3.))*7.);
  float g=noise(vec2(p.x*38.,p.y*2.5)+i*9.)*.55+noise(vec2(p.x*9.,p.y*.8)+j*5.)*.45;
  vec3 c=mix(a,b,g*.6+.4*hash(vec2(i,j)));
  float gap=min(abs(fract(p.x/.3)-.5),1.);gap=smoothstep(.5,.465,gap);
  float cut=fract(p.y/1.9+hash(vec2(i,3.))*7.);gap*=smoothstep(0.,.008,min(cut,1.-cut));
  return c*(.35+.65*gap);
}
// colour, and how shiny it is
vec4 paint(float m,vec3 p,vec3 n,out vec3 shine){
  shine=vec3(0);vec3 c=vec3(.5);float gloss=.15;
  bool left=p.x<0.,back=p.z<0.;
  vec3 r=p-vec3(left?-2.1:2.1,0,back?-2.1:2.1);
  if(m<1.5){c=mix(vec3(.035,.06,.05),vec3(.05,.085,.06),noise(p.xz*5.)*.6+noise(p.xz*23.)*.4);gloss=0.;}
  else if(m<2.5){
    if(n.y<.5||max(abs(p.x),abs(p.z))>4.2)c=vec3(.2,.13,.1);
    else if(!left&&back){vec2 t=p.xz/.42;float k=mod(floor(t.x)+floor(t.y),2.);c=mix(vec3(.62,.6,.55),vec3(.13,.24,.26),k);vec2 e=abs(fract(t)-.5);c*=.55+.45*smoothstep(.5,.47,max(e.x,e.y));c*=.85+.15*hash(floor(t));gloss=.5;}
    else if(left&&back)c=wood(p.zx,vec3(.33,.17,.09),vec3(.5,.28,.15));
    else if(left)c=wood(p.xz,vec3(.24,.13,.08),vec3(.38,.21,.12));
    else c=wood(p.zx,vec3(.27,.12,.08),vec3(.42,.2,.12));
    gloss=max(gloss,.3);}
  else if(m<3.5){                                              // wallpaper
    vec2 u=n.z>.5?p.xy*vec2(1,1):p.zy;
    vec3 base=back?(left?vec3(.42,.16,.2):vec3(.5,.45,.3)):vec3(.15,.3,.27);
    if(max(n.x,n.z)>.5&&abs(p.x)<4.21&&abs(p.z)<4.21){
      float s=smoothstep(.42,.5,abs(fract(u.x/.36)-.5)*2.);
      vec2 g=vec2(fract(u.x/.36)-.5,fract(u.y/.36)-.5);
      float dots=smoothstep(.1,.07,abs(g.x)+abs(g.y));
      c=mix(base,base*1.35,s*.5)+dots*base*.7;
      if(u.y<.75){c=vec3(.3,.17,.1)*(.75+.25*smoothstep(.0,.04,abs(fract(u.x/.42)-.5)*.42));if(u.y>.68||u.y<.12)c=vec3(.4,.24,.14);}
      if(u.y>2.5)c=vec3(.4,.24,.14);
    }else c=vec3(.23,.17,.2);
    gloss=.08;}
  else if(m<4.5){vec2 u=abs(n.x)>.5?p.zy:p.xy;
    c=vec3(.31,.2,.17)*(.8+.2*smoothstep(.0,.03,abs(fract(u.x/.4)-.5)*.4));}
  else if(m<5.5)c=vec3(.47,.29,.17);
  else if(m<6.5){vec2 u=vec2(abs(p.x+2.05),p.y);float e=box(vec3(u.x-.22,abs(u.y-.95)-.42,0),vec3(.15,.32,1),.0);c=vec3(.13,.3,.33)*(e<0.?.75:1.);}
  else if(m<7.5)c=vec3(.18,.15,.17)*(.6+.4*step(.06,fract(p.y/.17)));
  else if(m<10.5){float g=noise(vec2(p.y*3.,(p.x+p.z)*22.));c=mix(vec3(.3,.15,.075),vec3(.44,.24,.12),g);gloss=.35;}
  else if(m<11.5){int i=(left?0:1)+(back?0:2);c=vec3(.95,.88,.72);shine=vec3(1.,.5,.16)*candles[i]*.55*smoothstep(.75,1.15,p.y);}
  else if(m<12.5){c=vec3(.8,.55,.22);gloss=1.;}
  else if(m<13.5)c=vec3(.03);
  else if(m<14.5){c=vec3(.07,.075,.09);gloss=.8;}
  else if(m<20.5){c=vec3(.33,.72,.78);gloss=.7;}
  else if(m<21.5){c=vec3(.16,.2,.27);gloss=.5;}
  else if(m<22.5){                                             // the face is a small screen
    c=vec3(.01,.02,.03);gloss=.9;
    vec3 q=p-robot.xyz;q.xz*=R(robot.w);q.y-=1.07;
    float fear=robotMood.z;
    float blink=1.-.92*step(.965,fract(time*.31))*(1.-fear);
    float e=length(vec2(abs(q.x)-.155,q.y-.015)/vec2(.06+.025*fear,(.085+.03*fear)*blink));
    float on=smoothstep(1.08,.92,e);
    if(fear>.5)on*=smoothstep(.36,.5,e);
    float mouth=fear>.5?smoothstep(.012,.0,abs(length((q.xy-vec2(0,-.115))/vec2(1.4,1.))-.035)-.006):smoothstep(.012,.0,abs(q.y+.1+.0*q.x)-.004)*step(abs(q.x),.05);
    if(q.z>.3)shine=mix(vec3(.25,1.,1.),vec3(1.,.85,.55),fear*.6)*max(on,mouth)*1.9;}
  else if(m<23.5){c=vec3(.36,.76,.82);gloss=.4;vec3 q=p-robot.xyz;}
  else if(m<24.5){c=vec3(1.,.5,.25);shine=vec3(1.,.4,.12)*.7;}
  else if(m<30.5){float d=length(r.xz-vec2(-.05,.1));c=d>1.08?vec3(.75,.55,.28):d>.95?vec3(.42,.08,.1):mix(vec3(.5,.1,.12),vec3(.75,.55,.28),smoothstep(.03,.0,abs(d-.55+.09*sin(atan(r.x+.05,r.z-.1)*8.))-.02));gloss=0.;}
  else if(m<31.5){vec2 q=(p-vec3(-3.45,1.87,0)).xy;float a=atan(q.x,q.y);c=vec3(.93,.87,.7);
    if(length(q)>.15&&abs(fract(a/6.2832*12.+.5)-.5)<.12)c=vec3(.1);
    vec2 h=q*R(.5);if(abs(h.x)<.012&&h.y>0.&&h.y<.15)c=vec3(.05);h=q*R(-.9);if(abs(h.x)<.015&&h.y>0.&&h.y<.1)c=vec3(.05);}
  else if(m<32.5)c=vec3(.6,.16,.14);
  else if(m<33.5)c=vec3(.16,.4,.42);
  else if(m<34.5){c=vec3(.26,.42,.4);float q=fract((p.x+.05)/.62);if(n.z>.5)c*=.6+.4*smoothstep(.02,.04,min(q,1.-q));}
  else if(m<35.5){c=vec3(.7,.62,.52);gloss=.5;}
  else if(m<36.5){c=vec3(.2,.08,.03);shine=vec3(1.,.3,.06)*(.75+.25*noise(p.xy*14.+vec2(0,-time*2.)));}
  else if(m<37.5){vec2 q=abs(r.xz-vec2(.15,.1));float e=max(q.x-1.15,q.y-.95);c=e>-.09?vec3(.7,.55,.32):e>-.17?vec3(.1,.17,.24):mix(vec3(.13,.27,.36),vec3(.2,.4,.46),step(.5,fract((q.x+q.y)/.36)));gloss=0.;}
  else if(m<38.5)c=vec3(.85,.8,.66)*(.75+.25*step(.3,fract(p.x*18.)));
  else if(m<39.5){vec3 q=p-vec3(-3.55,.95,.65);q.xz*=R(time*.0+.6);float a=noise(vec2(atan(q.x,q.z)*2.2,q.y*7.)+3.);c=a>.52?vec3(.5,.52,.26):vec3(.1,.32,.45);gloss=.7;}
  else if(m<40.5){bool side=r.z>.5;float x=side?-(r.z-1.27):r.x+1.27;vec2 i=vec2(floor(x/.085),floor((p.y-.06)/.46));float k=hash(i+7.);
    c=k<.25?vec3(.5,.13,.12):k<.5?vec3(.13,.3,.34):k<.7?vec3(.6,.42,.17):k<.85?vec3(.2,.3,.16):vec3(.55,.48,.38);float y=fract((p.y-.06)/.46);if(abs(y-.4)<.03)c*=1.7;}
  else if(m<41.5){float d=length(r.xz-vec2(0,.15));c=mix(vec3(.13,.3,.22),vec3(.65,.5,.26),smoothstep(.05,.03,abs(fract(d/.36)-.5)));gloss=0.;}
  else if(m<42.5){c=vec3(.52,.24,.1);gloss=.25;}
  else c=vec3(.66,.36,.16);
  return vec4(c,gloss);
}

vec3 view(vec2 at){
  vec3 f=normalize(target-eye),s=normalize(cross(f,vec3(0,1,0))),u=cross(s,f);
  vec3 dir=normalize(f*zoom+s*at.x+u*at.y),from=eye;
  float t=11.;vec2 h;
  for(int i=0;i<170;i++){h=scene(from+dir*t);if(h.x<.0012*t*.12||t>60.)break;t+=h.x*.9;}
  vec3 p=from+dir*t,n=normalAt(p),shine;
  vec4 m=paint(h.y,p,n,shine);
  float open=hidden(p,n);
  // night: a blue sky and a moon that shines through the windows
  vec3 light=vec3(.032,.05,.115)*(.55+.45*n.y)*open;
  vec3 moon=normalize(vec3(-.62,.95,-.5));
  float a=max(dot(n,moon),0.);
  if(a>0.)light+=vec3(.085,.15,.36)*a*shadow(p+n*.01,moon,9.,14.);
  vec3 spark=vec3(0);
  vec3 halfway=normalize(moon-dir);spark+=vec3(.2,.3,.5)*pow(max(dot(n,halfway),0.),40.)*m.w;
  for(int i=0;i<4;i++){
    if(candles[i]<.01)continue;
    vec3 c=candleAt(i)+vec3(0,.12,0)-p;float d=length(c);c/=d;
    float k=max(dot(n,c),0.)*.85+.15*open;
    float dim=candles[i];                                      // steady, so still rooms need no space in the film
    vec3 warm=vec3(1.,.5,.17)*dim*6.4/(1.+d*d*.95);
    if(d<9.){float q=shadow(p+n*.015,c,d-.12,9.);light+=warm*k*mix(.12,1.,q);
      spark+=warm*q*.35*pow(max(dot(n,normalize(c-dir)),0.),50.)*m.w;}
  }
  vec3 stove=vec3(.9,.55,-2.7)-p;float sd=length(stove);
  light+=vec3(1.,.32,.08)*.35*max(dot(n,stove/sd),0.)/(1.+sd*sd*2.);
  if(ghostMood.x>.01){vec3 g=vec3(ghost.x,1.05,ghost.z)-p;float d=length(g);light+=mix(vec3(.45,.65,1.),vec3(1.,.25,.25),ghostMood.y*.8)*ghostMood.x*(.75+1.3*ghostMood.y)*(max(dot(n,g/d),0.)*.8+.2)*open/(.6+d*d);}
  if(flash.w>.01){vec3 g=flash.xyz-p;float d=length(g);light+=vec3(.95,.97,1.)*flash.w*9.*(max(dot(n,g/d),0.)*.8+.2)/(1.+d*d*.55);}
  if(voice.w>.01){vec3 g=voice.xyz-p;float d=length(g);light+=creakColour*voice.w*.8*open/(.35+d*d);}
  if(h.y>19.5&&h.y<24.5)light+=vec3(.34,.38,.48)*(.35+.65*max(dot(n,-dir),0.))*open;   // so the robot stays easy to see
  vec3 c=m.rgb*light+spark+shine;
  // the belief: a violet glow that fills the room, strongest along its edges
  if(max(abs(p.x),abs(p.z))<4.25&&p.y>-.05){
    float sure=belief[(p.x<0.?0:1)+(p.z<0.?0:2)];
    vec2 q=abs(abs(p.xz)-2.1);
    float edge=smoothstep(1.3,2.05,max(q.x,q.y));
    c+=vec3(.42,.16,1.)*sure*(.1+(p.y<.07?.05+.5*edge:.12*exp(-p.y*1.5)));
  }
  // the creak: rings running over the floor
  if(creak.w>.01&&p.y>-.05&&p.y<.07){
    vec2 q=p.xz-creak.xy;float d=length(q);
    bool same=sign(p.x)==sign(creak.x)&&sign(p.z)==sign(creak.y);
    if(same&&max(abs(p.x),abs(p.z))<4.2){float w=0.;
      for(float k=0.;k<3.;k++){float rr=creak.z-.38*k;if(rr>0.)w+=(1.-.28*k)*(smoothstep(.055,.02,abs(d-rr))+.35*exp(-abs(d-rr)*9.));}
      c+=creakColour*w*creak.w;
      c+=creakColour*creak.w*.1*exp(-d*.8);}
  }
  // soft light around flames, and the flames
  for(int i=0;i<4;i++){
    if(candles[i]<.01)continue;
    vec3 o=candleAt(i)+vec3(0,.04,0);float k=dot(o-from,dir);if(k>t+.25)continue;
    vec3 q=from+dir*k-o;float sway=.02*sin(time*6.+float(i));
    float d=length(q);
    c+=vec3(1.,.45,.13)*candles[i]*(.05/(d*d*5.+.09)+.018/(d*d+.35));
    vec2 z=vec2(dot(q,s)-sway*max(dot(q,u),0.)*5.,dot(q,u));
    float fl=length(z/vec2(.07*(1.-.6*smoothstep(-.02,.17,z.y)),.14)+vec2(0,-.1));
    c+=vec3(1.6,.95,.4)*candles[i]*smoothstep(1.,.35,fl)*2.;
  }
  if(voice.w>.01){float k=dot(voice.xyz-from,dir);if(k<t+.2){float d=length(from+dir*k-voice.xyz);c+=creakColour*voice.w*(.012/(d*d+.006)+.02/(d*d+.12));}}
  // the ghost is see-through
  if(ghostMood.x>.01){
    vec3 g=vec3(ghost.x,1.05,ghost.z);float k=dot(g-from,dir);
    float d=length(from+dir*k-g);
    vec3 cold=mix(vec3(.4,.62,1.),vec3(1.,.28,.3),ghostMood.y*.75);
    if(k<t+.8)c+=cold*ghostMood.x*.04/(d*d*.9+.35);
    if(d<1.7){
      float w=k-1.8,x;bool hit=false;
      for(int i=0;i<70;i++){x=ghostShape(from+dir*w);if(x<.003){hit=true;break;}w+=x;if(w>k+2.)break;}
      if(hit&&w<t){
        vec3 q=from+dir*w;vec2 e=vec2(.004,0);
        vec3 gn=normalize(vec3(ghostShape(q+e.xyy)-x,ghostShape(q+e.yxy)-x,ghostShape(q+e.yyx)-x));
        float rim=pow(1.-max(dot(gn,-dir),0.),1.6);
        float top=.5+.5*gn.y;
        vec3 body=mix(vec3(.10,.15,.36),vec3(.42,.52,.74),top*top)+cold*rim*.55;
        for(int i=0;i<4;i++){vec3 l=candleAt(i)-q;float dd=length(l);body+=vec3(1.,.5,.18)*candles[i]*max(dot(gn,l/dd),0.)*.8/(1.+dd*dd);}
        vec3 v=(q-ghost.xyz)/(1.+.35*ghostMood.y);v.xz*=R(ghost.w);
        float hem=smoothstep(.1,.75,v.y);
        float sc=ghostMood.y;
        if(v.z>0.){
          float ey=length(vec2(abs(v.x)-.16,v.y-1.27+.35*sc*(abs(v.x)-.16))/vec2(.075+.02*sc,.115+.02*sc));
          float mo=length((v.xy-vec2(0,1.02-.06*sc))/vec2(.06+.07*sc,.045+.12*sc));
          float dark=max(smoothstep(1.1,.9,ey),smoothstep(1.1,.9,mo));
          body=mix(body,vec3(.03,.03,.09),dark);
          body+=vec3(.8)*smoothstep(1.2,.7,length(vec2(abs(v.x)-.135,v.y-1.31)/vec2(.02,.025)))*(1.-sc)*.9;
          body+=vec3(1.3,.2,.1)*smoothstep(.5,.2,ey)*sc;
        }
        c=mix(c,body,ghostMood.x*(.3+.52*hem+.18*rim));
      }
    }
  }
  c=mix(c,vec3(.018,.024,.05),smoothstep(5.8,13.,length(p.xz))*step(h.y,1.5));
  return c;
}

void main(){
  vec3 c=vec3(0);
  for(int i=0;i<AA*AA;i++){
    vec2 o=(vec2(i%AA,i/AA)+.5)/float(AA)-.5;
    vec2 at=(2.*(gl_FragCoord.xy+o)-size)/size.x;
    vec3 v=view(at);
    v=v*(2.51*v+.03)/(v*(2.43*v+.59)+.14);
    c+=pow(clamp(v,0.,1.),vec3(1./2.2));
  }
  c/=float(AA*AA);
  vec2 e=gl_FragCoord.xy/size-.5;
  c*=1.-.55*dot(e,e);
  result=vec4(c,1);
}
