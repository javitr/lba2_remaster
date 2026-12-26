/* Included by RENDER_GL.CPP to share its context, target and picture cache. */
#ifdef USE_GLES2
S32 GL_IsleReady(const GpuIsle *, const U8 *) { return FALSE; }
void GL_IsleFree(void) {}
void GL_IslePass(const GpuIsleView *, S32, const GpuDrawParams *, S32) {}
S32 GL_IsleBody(const GpuPicture *, const GpuBodyVertex *, U32, const U16 *, U32, S32, const GpuDrawParams *) {
    return FALSE;
}
#else
namespace {
const float ShadowWidth = 40000.f;  /* width of the sun's orthographic view */
const float ShadowLead = 13000.f;   /* distance ahead of the eye */
const float PlantReach = 32000.f;   /* beyond this only the landscape remains */

static const char Common[] =
    "#version 330 compatibility\n"
    "// Look controls, in linear light and engine world units.\n"
    "const float LEAN = 85.;              // how far a gust leans a fully weighted leaf tip\n"
    "const float SWING = 26.;             // slow swing about that lean\n"
    "const float FLUTTER = 9.;            // small quick movement of each leaf\n"
    "const float HEIGHT = 0.32;           // height advantage in a splat transition\n"
    "const float BLEND = 0.18;            // width of a stone/grass boundary\n"
    "const float GLOSS = 0.16;            // dry highlight strength\n"
    "const float WET = 0.52;              // extra highlight on wet surfaces\n"
    "const float TRANSMIT = 0.55;         // backlit leaves\n"
    "const float EMISSION = 2.4;          // emissive albedo multiplier\n"
    "const float PENUMBRA = 1.65;         // PCF radius in shadow texels\n"
    "const float BIAS = 7.;               // minimum sun depth bias\n"
    "const float HAZE = 0.58;             // horizon share of distant fog\n"
    "const float DRIFT = 0.0045;          // turn of the sky with the wind, radians a second\n"
    "const float HALO = 0.6;              // sun glow\n"
    "const float GLITTER = 1.3;           // sea sun glint\n"
    "const float FOAM = 0.42;             // foam's share of the light on it\n"
    "const float SLOPE = 0.30;            // steepness of the storm's waves\n"
    "const float SHALLOW = 0.30;          // opacity at the water's edge\n"
    "const float SHORE = 5.3333;          // tiles in the shore's distance map, a quarter of them on land\n"
    "const float PATCHES = 0.22;          // lighter and darker stretches of ground\n"
    "const float KNEE = 0.8;              // shoulder of the display curve\n"
    "uniform float e[40];\n"
    "uniform vec4 eye, origin, offset, lens, screen, camera, basis[3], sunView[3];\n"
    "uniform vec2 turn;\n"
    "uniform int kind, cell;\n"
    "const int GROUND=0, OBJECT=1, BODY=2, SEA=3, SKY=4;\n"
    "vec3 rgb(int k) { return vec3(e[k], e[k+1], e[k+2]); }\n"
    "vec2 wind() { return vec2(e[35], e[36]); }\n"
    "vec3 sun() { return normalize(rgb(0)); }\n"
    "float hash(vec2 p) {\n"
    "    vec3 a=fract(p.xyx*vec3(.1031,.1030,.0973));\n"
    "    a+=dot(a,a.yzx+33.33);\n"
    "    return fract((a.x+a.y)*a.z);\n"
    "}\n"
    "float noise2d(vec2 p) {\n"
    "    vec2 a=floor(p), f=fract(p); f=f*f*(3.-2.*f);\n"
    "    return mix(mix(hash(a),hash(a+vec2(1,0)),f.x),mix(hash(a+vec2(0,1)),hash(a+1.),f.x),f.y);\n"
    "}\n"
    "vec3 lightSpace(vec3 p) {\n"
    "    vec4 v=vec4(p,1.);\n"
    "    return vec3(dot(sunView[0],v),dot(sunView[1],v),dot(sunView[2],v));\n"
    "}\n";

static const char Vertex[] =
    "uniform sampler2D corners;\n"
    "layout(location=0) in vec3 position;\n"
    "layout(location=1) in vec3 normal;\n"
    "layout(location=2) in vec2 tex;\n"
    "layout(location=3) in vec4 colour;\n"
    "layout(location=4) in vec3 material;\n"
    "out vec3 P, N;\n"
    "out vec2 uv;\n"
    "out vec4 tint;\n"
    "flat out int flags, layer;\n"
    "vec3 rotateY(vec3 p) { return vec3(dot(turn,p.xz),p.y,dot(turn,vec2(p.z,-p.x))); }\n"
    "void main() {\n"
    "    flags=int(material.y);\n"
    "    layer=int(material.x);\n"
    "    tint=colour;\n"
    "    uv=tex;\n"
    "    P=rotateY(position)+offset.xyz;\n"
    "    N=rotateY(normal);\n"
    "    if(kind==BODY) {\n"
    "        P=position; N=normal; tint=vec4(1); flags=0; layer=0;\n"
    "    } else if(kind==SEA || kind==SKY) {\n"
    "        vec2 corner=vec2(gl_VertexID & 1,(gl_VertexID>>1)&1);\n"
    "        if(kind==SKY) {\n"
    "            gl_Position=vec4(corner*2.-1.,-1.,1.);\n"
    "            vec2 q=(vec2(corner.x,1.-corner.y)*2./screen.xy-lens.xy)/lens.z;\n"
    "            P=q.x*basis[0].xyz+(q.y/lens.w)*basis[1].xyz-basis[2].xyz;\n"
    "            return;\n"
    "        }\n"
    "        uv=corner;\n"
    "        P=offset.xyz+vec3(corner.x,0.,corner.y)*32768.;\n"
    "    } else if((flags&8)!=0) {\n"
    "        /* Gusts are patches of noise that travel with the wind; nothing repeats in rows.\n"
    "           A tree swings as one, with a phase of its own; grass and leaves add a flutter. */\n"
    "        vec2 w=P.xz+origin.xy, root=offset.w>0.?w:offset.xz+origin.xy;\n"
    "        vec2 blow=wind(), side=vec2(-blow.y,blow.x);\n"
    "        float k=material.z/255., t=eye.w;\n"
    "        float gust=noise2d(root*.00031-blow*t*.55)*.65+noise2d(root*.00083-blow*t*1.1+17.)*.35;\n"
    "        gust=smoothstep(.25,.85,gust);\n"
    "        float own=6.2832*noise2d(root*(offset.w>0.?.0019:.37)+5.);\n"
    "        float slow=sin(t*1.05+own)*.65+sin(t*1.73+own*1.7)*.35;\n"
    "        P.xz+=blow*k*(LEAN*gust+SWING*slow*(.35+gust))+side*k*SWING*.5*sin(t*.83+own*2.3)*(.3+gust);\n"
    "        vec3 leaf=vec3(noise2d(w*.009+P.y*.006),noise2d(w*.011+P.y*.005+31.),noise2d(w*.008-P.y*.007+63.))*6.2832;\n"
    "        P+=sin(leaf*2.+t*vec3(3.1,3.7,2.7))*FLUTTER*k*length(blow)*(.4+gust);\n"
    "    }\n"
    "#ifdef CAST\n"
    "    gl_Position=vec4(lightSpace(P),1.);\n"
    "#else\n"
    "    vec3 r=vec3(dot(basis[0].xyz,P),dot(basis[1].xyz,P),dot(basis[2].xyz,P))-camera.xyz;\n"
    "    float w=-r.z;\n"
    "    vec2 xy=r.xy*lens.z*vec2(1.,lens.w);\n"
    "    if(kind==GROUND) {\n"
    "        vec2 tile=position.xz/512.;\n"
    "        if(all(equal(tile,floor(tile))) && all(greaterThanEqual(tile,vec2(0))) && all(lessThanEqual(tile,vec2(64)))) {\n"
    "            vec4 point=texelFetch(corners,ivec2(tile)+ivec2(0,int(offset.w)),0);\n"
    "            if(point.w==position.y && point.z>=camera.w) {\n"
    "                w=point.z;\n"
    "                xy=point.xy*w;\n"
    "            }\n"
    "        }\n"
    "    }\n"
    "    vec2 q=(xy+(lens.xy+vec2(0.,screen.z))*w)*screen.xy;\n"
    "    gl_Position=vec4(q.x-w,w-q.y,w-2.*camera.w,w);\n"
    "#endif\n"
    "}\n";

static const char Inputs[] =
    "in vec3 P, N;\n"
    "in vec2 uv;\n"
    "in vec4 tint;\n"
    "flat in int flags, layer;\n"
    "uniform sampler2DArray albedo;\n"
    "void cutout() {\n"
    "    if(kind==OBJECT && (flags&2)==0 && !gl_FrontFacing) discard;\n"
    "    if(kind==OBJECT && (flags&1)!=0) {\n"
    "        /* Mipmaps thin a cutout: keep as much of it far away as near. */\n"
    "        vec2 a=dFdx(uv), b=dFdy(uv);\n"
    "        float lod=max(0.,.5*log2(max(dot(a,a),dot(b,b)))+float(log2(float(textureSize(albedo,0).x))));\n"
    "        if(texture(albedo,vec3(uv,layer)).a*(1.+.28*lod)<.5) discard;\n"
    "    }\n"
    "}\n";

static const char Fragment[] =
    "uniform sampler2DArray surface, splat0, splat1, auxMap, waves;\n"
    "uniform sampler2DShadow shade;\n"
    "uniform sampler2D palette, skin, heaven;\n"
    "uniform vec4 lights[16];\n"
    "uniform int lightCount, layers[8];\n"
    "uniform float repeatSize[256];\n"
    "uniform int mask, bed;\n"
    "layout(location=0,index=0) out vec4 result;\n"
    "layout(location=0,index=1) out vec4 coverage;\n"
    "float sat(float v) { return clamp(v,0.,1.); }\n"
    "/* A painted panorama: the horizon at the bottom row, 40 degrees up at the top one. */\n"
    "vec3 sky(vec3 d, float lod) {\n"
    "    float h=asin(clamp(d.y,0.,1.)), s=max(dot(d,sun()),0.);\n"
    "    float turn=atan(d.z,d.x)+eye.w*DRIFT*length(wind());\n"
    "    vec4 c=textureLod(heaven,vec2(turn/6.2831853,1.-h/.6981317),lod);\n"
    "    vec3 a=c.rgb*e[39];\n"
    "    vec2 p=d.xz/(d.y+.2);\n"
    "    a*=1.+e[26]*e[26]*.55*(noise2d(p*1.7-wind()*eye.w*.08)+.5*noise2d(p*4.1-wind()*eye.w*.13)-.75)*smoothstep(.02,.2,d.y);\n"
    "    a=mix(rgb(20),a,smoothstep(0.,.03,d.y));\n"
    "    return lod>0.?a:a+rgb(3)*HALO*(.35*pow(s,40.)+.9*pow(s,750.))*(1.-c.a);\n"
    "}\n"
    "vec3 linearRGB(vec3 c) {\n"
    "    return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));\n"
    "}\n"
    "vec4 displayRGB(vec3 c) {\n"
    "    c=max(vec3(0),c*e[38]);\n"
    "    float k=1.-KNEE;\n"
    "    c=min(c,KNEE)+k*(1.-k/(max(c-KNEE,0.)+k));\n"
    "    c=mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c));\n"
    "    ivec3 a=ivec3(clamp(c*32.,0.,31.));\n"
    "    return vec4(c,texelFetch(palette,ivec2(a.z+a.y*32,a.x),0).r);\n"
    "}\n"
    "float visibility(vec3 n) {\n"
    "    vec3 q=lightSpace(P)*.5+.5;\n"
    "    float edge=max(abs(q.x-.5),abs(q.y-.5));\n"
    "    if(edge>=.5 || abs(q.z-.5)>=.5) return 1.;\n"
    "    q.z+=(BIAS+18.*(1.-abs(dot(n,sun()))))/120000.;\n"
    "    float a=6.283185*hash(floor(gl_FragCoord.xy));\n"
    "    vec2 r=vec2(cos(a),sin(a))*PENUMBRA/float(textureSize(shade,0).x);\n"
    "    float f=0.;\n"
    "    for(int i=0;i<6;i++) {\n"
    "        f+=texture(shade,vec3(q.xy+r*sqrt((float(i)+.5)/6.),q.z));\n"
    "        r=mat2(-.7374,.6755,-.6755,-.7374)*r;\n"
    "    }\n"
    "    return mix(f/6.,1.,smoothstep(.44,.5,edge));\n"
    "}\n"
    "/* Slopes, height and folding of a stretch of sea, from a looped wave spectrum. */\n"
    "vec4 swell(vec2 p, float rate) {\n"
    "    float n=float(textureSize(waves,0).z), f=mod(eye.w*rate*8.,n), a=floor(f);\n"
    "    return mix(texture(waves,vec3(p,a)),texture(waves,vec3(p,mod(a+1.,n))),f-a)*2.-1.;\n"
    "}\n"
    "vec3 sea(vec3 v) {\n"
    "    ivec2 tile=clamp(ivec2(uv*4.),ivec2(0),ivec2(3));\n"
    "    if((mask&(1<<(tile.x+4*tile.y)))==0) discard;\n"
    "    vec2 w=P.xz+origin.xy, blow=normalize(wind()+.0001);\n"
    "    vec2 map=cell<0 ? vec2(1.) : texture(auxMap,vec3(uv,cell)).gb;\n"
    "    float t=eye.w, rough=e[34], depth=map.x, shore=max(map.y-.25,0.)*SHORE;\n"
    "    /* Three sizes of the same sea, turned and at the speed their size asks for. */\n"
    "    mat2 along=mat2(blow.x,-blow.y,blow.y,blow.x), turn1=mat2(.8,.6,-.6,.8), turn2=mat2(.92,-.39,.39,.92);\n"
    "    vec2 q=along*w;\n"
    "    vec4 a=swell(q/17300.,.52), b=swell(turn1*q/6100.,.88), c=swell(turn2*q/2300.,1.43);\n"
    "    float calm=mix(.35,1.,smoothstep(.2,3.5,shore)), wind0=.6+.8*noise2d(w*.00013-wind()*t*.04);\n"
    "    vec2 slope=(a.xy*1.+(b.xy*turn1)*.9*wind0+(c.xy*turn2)*.75*wind0)*along;\n"
    "    slope*=SLOPE*mix(.38,1.,rough)*calm;\n"
    "    float height=a.z*.6+b.z*.4;\n"
    "    vec3 n=normalize(vec3(-slope.x,1.,-slope.y));\n"
    "    float lit=visibility(vec3(0.,1.,0.)), nv=max(dot(v,n),.12);\n"
    "    float fres=.02+.98*pow(1.-nv,5.*exp(-.45*rough))/(1.+2.*rough);\n"
    "    vec3 refl=reflect(-v,n); refl.y=abs(refl.y)+.02;\n"
    "    vec3 mirror=sky(normalize(refl),2.5);\n"
    "    /* The bed is painted here, so the ground's edges under water never show. */\n"
    "    vec3 day=rgb(6)*.9+rgb(3)*max(sun().y,0.)*lit;\n"
    "    vec2 under=w+slope*260.*min(shore,2.);\n"
    "    vec3 sand=texture(albedo,vec3(under/repeatSize[bed],bed)).rgb;\n"
    "    float net=1.-abs(swell(under/3100.,.9).z+swell(under.yx/2300.+.3,1.1).z);\n"
    "    sand*=1.+lit*(1.-rough)*1.4*pow(sat(net),7.)*smoothstep(.1,.8,shore);\n"
    "    vec3 absorb=exp(-depth*vec3(15.,5.,3.6));\n"
    "    vec3 body=mix(rgb(27),rgb(30),smoothstep(0.,.55,depth))*mix(.45,1.,lit);\n"
    "    body*=1.+.35*height*smoothstep(.1,.6,depth);\n"
    "    vec3 water=mix(body,sand*day*.62,absorb)*mix(1.1,.75,rough);\n"
    "    /* Foam: a lace that the swash pushes up the shore, broken lines behind it, and whitecaps. */\n"
    "    vec2 l=w+slope*160.;\n"
    "    float lace=(1.-abs(2.*noise2d(l*.0068+t*.03)-1.))*(1.-abs(2.*noise2d(l.yx*.0127-t*.04)-1.));\n"
    "    lace=lace*.75+.45*noise2d(l*.031);\n"
    "    float along0=noise2d(w*.0007+3.), pulse=sin(t*.62+along0*11.);\n"
    "    float reach=(.30+.16*pulse)*mix(.8,1.35,rough);\n"
    "    float edge=1.-smoothstep(0.,reach,shore+.25*(noise2d(w*.004)-.5));\n"
    "    float trail=1.-smoothstep(reach,reach+1.1,shore);\n"
    "    float roll=fract(shore*.55+t*.075+along0*2.);\n"
    "    float line=smoothstep(.72,.9,roll)*(1.-smoothstep(.93,1.,roll))*(1.-smoothstep(1.2,2.8,shore))*smoothstep(.42,.68,noise2d(w*.0016+t*.05));\n"
    "    float foam=.85*edge*smoothstep(.62-.5*edge,.95-.4*edge,lace+.25*noise2d(l*.021+9.))+.5*trail*smoothstep(.42,.75,lace)+.8*line*smoothstep(.22,.6,lace);\n"
    "    float crest=smoothstep(.15,.75,a.w*.6+b.w*.6+.7*(wind0-1.1))*smoothstep(1.5,4.,shore);\n"
    "    foam+=.8*crest*smoothstep(.5,1.,rough)*exp(-2.e-5*dot(P-eye.xyz,P-eye.xyz)/9000.)*smoothstep(.2,.65,lace);\n"
    "    foam=sat(foam*mix(.75,1.,rough));\n"
    "    float gleam=pow(sat(dot(normalize(refl),sun())),500.)*GLITTER*mix(1.,.4,rough)*lit;\n"
    "    vec3 result=mix(water,mirror,fres)+rgb(3)*gleam*(1.-foam);\n"
    "    coverage.a=sat(mix(SHALLOW,1.,smoothstep(0.,1.1,shore))+foam);\n"
    "    day=mix(vec3(dot(day,vec3(.3,.59,.11))),day,.3);\n"
    "    return mix(result,day*FOAM*mix(1.,1.7,rough),foam*.9);\n"
    "}\n"
    "vec2 slopes(vec4 m) { return (m.xy*255.-128.)/127.; }\n"
    "vec3 ground(inout vec3 n, out float rough, inout float ao) {\n"
    "    vec3 q=vec3((P.xz-offset.xz)/32768.,cell);\n"
    "    vec4 a=texture(splat0,q), b=texture(splat1,q);\n"
    "    ao*=texture(auxMap,q).r;\n"
    "    vec3 w=P+vec3(origin.x,0.,origin.y);\n"
    "    vec3 axis=pow(abs(n),vec3(5)); axis/=dot(axis,vec3(1));\n"
    "    float weight[8], top=-1.;\n"
    "    vec4 base[8], m[8];\n"
    "    vec3 delta[8];\n"
    "    vec3 dx=dFdx(w), dy=dFdy(w);\n"
    "    for(int i=0;i<8;i++) {\n"
    "        float x=i<4?a[i]:b[i-4];\n"
    "        weight[i]=-2.;\n"
    "        if(layers[i]<0 || x<=0.) continue;\n"
    "        float k=float(layers[i]), scale=1./repeatSize[layers[i]];\n"
    "        vec3 p=w*scale, u=dx*scale, v=dy*scale;\n"
    "        vec4 c=textureGrad(albedo,vec3(p.xz,k),u.xz,v.xz);\n"
    "        vec4 r=textureGrad(surface,vec3(p.xz,k),u.xz,v.xz);\n"
    "        vec2 d=slopes(r);\n"
    "        delta[i]=vec3(d.x,0.,d.y);\n"
    "        if(abs(n.y)<.85) {\n"
    "            vec4 cx=textureGrad(albedo,vec3(p.zy,k),u.zy,v.zy);\n"
    "            vec4 cz=textureGrad(albedo,vec3(p.xy,k),u.xy,v.xy);\n"
    "            vec4 rx=textureGrad(surface,vec3(p.zy,k),u.zy,v.zy);\n"
    "            vec4 rz=textureGrad(surface,vec3(p.xy,k),u.xy,v.xy);\n"
    "            c=c*axis.y+cx*axis.x+cz*axis.z;\n"
    "            r=r*axis.y+rx*axis.x+rz*axis.z;\n"
    "            delta[i]=delta[i]*axis.y+vec3(0.,slopes(rx).yx)*axis.x+vec3(slopes(rz),0.)*axis.z;\n"
    "        }\n"
    "        base[i]=c; m[i]=r;\n"
    "        weight[i]=x+c.a*HEIGHT;\n"
    "        top=max(top,weight[i]);\n"
    "    }\n"
    "    vec3 al=vec3(0), bump=vec3(0);\n"
    "    float total=.00001, occ=0.; rough=0.;\n"
    "    for(int i=0;i<8;i++) {\n"
    "        float k=max(0.,weight[i]-top+BLEND)*(i<4?a[i]:b[i-4]);\n"
    "        if(k<=0.) continue;\n"
    "        total+=k; al+=base[i].rgb*k; bump+=delta[i]*k;\n"
    "        rough+=m[i].b*k; occ+=m[i].a*k;\n"
    "    }\n"
    "    n=normalize(n+bump/total);\n"
    "    ao*=occ/total; rough/=total;\n"
    "    float tone=noise2d(w.xz*.00052)*.6+noise2d(w.xz*.0019+7.)*.4;\n"
    "    float damp=smoothstep(-1.,-.1,(texture(auxMap,q).b-.25)*SHORE+.5*tone-.25)*(1.-smoothstep(60.,160.,w.y));  // the sea has just left it\n"
    "    rough=mix(rough,.35,damp*.6);\n"
    "    return al/total*mix(1.-PATCHES,1.+PATCHES,tone)*mix(1.,.62,damp);\n"
    "}\n"
    "vec3 solid(vec3 v) {\n"
    "    cutout();\n"
    "    vec3 n=normalize(N);\n"
    "    bool leaf=(flags&2)!=0;\n"
    "    if(leaf && dot(v,n)<0.) n=-n;\n"
    "    float ao=tint.a, rough=.62;\n"
    "    vec3 c;\n"
    "    if(kind==GROUND) c=ground(n,rough,ao);\n"
    "    else if(kind==BODY) c=linearRGB(texture(skin,uv).rgb);\n"
    "    else {\n"
    "        vec4 r=texture(surface,vec3(uv,layer));\n"
    "        c=texture(albedo,vec3(uv,layer)).rgb;\n"
    "        ao*=r.a; rough=r.b;\n"
    "        vec3 x=dFdx(P), y=dFdy(P);\n"
    "        vec2 a=dFdx(uv), b=dFdy(uv);\n"
    "        vec3 tx=x*b.y-y*a.y, ty=y*a.x-x*b.x;\n"
    "        vec2 d=slopes(r)*sign(a.x*b.y-b.x*a.y);\n"
    "        n=normalize(n+(tx*d.x+ty*d.y)*inversesqrt(max(1.e-10,max(dot(tx,tx),dot(ty,ty)))));\n"
    "    }\n"
    "    c*=linearRGB(tint.rgb);\n"
    "    float wet=e[37], ndl=dot(n,sun());\n"
    "    float diffuse=max(ndl,leaf?-ndl*TRANSMIT:0.);\n"
    "    float gloss=mix(GLOSS,WET,wet)*(1.-rough*.82);\n"
    "    float spec=gloss*pow(sat(dot(n,normalize(sun()+v))),mix(110.,9.,rough*(1.-wet*.7)));\n"
    "    vec3 light=mix(rgb(9),rgb(6),n.y*.5+.5)*ao;\n"
    "    for(int i=0;i<lightCount;i++) {\n"
    "        vec4 l=lights[2*i];\n"
    "        vec3 d=l.xyz-P;\n"
    "        float f=sat(1.-dot(d,d)/(l.w*l.w));\n"
    "        light+=lights[2*i+1].rgb*f*f*sat(dot(n,d)*inversesqrt(max(dot(d,d),1.)));\n"
    "    }\n"
    "    return c*light+(c*diffuse+spec*sat(ndl))*rgb(3)*visibility(n)+((flags&4)!=0?c*EMISSION:vec3(0));\n"
    "}\n"
    "void main() {\n"
    "    coverage=vec4(1.);\n"
    "    if(kind==SKY) {\n"
    "        gl_FragDepth=0.;\n"
    "        result=displayRGB(sky(normalize(P),0.));\n"
    "        return;\n"
    "    }\n"
    "    float z=1./gl_FragCoord.w;\n"
    "    float zo=floor(z*screen.w/65536.);\n"
    "    if(zo>=65535.) discard;\n"
    "    gl_FragDepth=1.-zo/65535.;\n"
    "    vec3 v=normalize(eye.xyz-P);\n"
    "    vec3 c=kind==SEA?sea(v):solid(v);\n"
    "    float fog=smoothstep(e[15],e[16],length(P-eye.xyz));\n"
    "    result=displayRGB(mix(c,mix(rgb(12),rgb(20),HAZE),fog));\n"
    "}\n";


enum { Array2D = 0x8c1a, Depth24 = 0x81a6, CompareMode = 0x884c, CompareRef = 0x884e,
       CompareFunc = 0x884d, Repeat = 0x2901, Src1Alpha = 0x8589, OneMinusSrc1Alpha = 0x88fb };
enum { Base, Surface, Splat0, Splat1, Aux, Waves, Shade, PaletteTex, SkyTex, Textures };
enum { Ground, Model, Body, Sea, Sky };

#define ISLE_FUNCTIONS(X) \
    X(glTexImage3D, (GLenum, GLint, GLint, GLsizei, GLsizei, GLsizei, GLint, GLenum, GLenum, const void *)) \
    X(glTexSubImage3D, (GLenum, GLint, GLint, GLint, GLint, GLsizei, GLsizei, GLsizei, GLenum, GLenum, const void *)) \
    X(glGenerateMipmap, (GLenum)) \
    X(glUniform1fv, (GLint, GLsizei, const GLfloat *)) \
    X(glUniform4fv, (GLint, GLsizei, const GLfloat *)) \
    X(glUniform1iv, (GLint, GLsizei, const GLint *)) \
    X(glDrawBuffer, (GLenum)) \
    X(glReadBuffer, (GLenum)) \
    X(glBlitFramebuffer, (GLint, GLint, GLint, GLint, GLint, GLint, GLint, GLint, GLbitfield, GLenum))
#define X(name, args) static void(LBA2_GL_APIENTRY *name) args;
ISLE_FUNCTIONS(X)
#undef X

struct IsleProgram {
    GLuint id;
    GLint kind, cell, offset, turn, mask, layers, lights, count;
};
static struct {
    const GpuIsle *pack;
    const GpuIsleView *view;
    GLuint fbo, buffer[4], tex[Textures];
    GLuint savedDepth, corners;
    S32 capture;
    IsleProgram pass[2];
    S32 resolution;
    float sun[12];
    U8 lookup[32768];
} I;

static GLuint IsleShader(GLenum type, const char *code, S32 cast) {
    static char src[65536];
    snprintf(src, sizeof src, "%s%s%s%s", Common, cast ? "#define CAST\n" : "",
             type == GL_FRAGMENT_SHADER ? Inputs : "", code);
    return CompileShader(type, src);
}

static S32 IsleLink(IsleProgram *p, S32 cast) {
    GLuint vs = IsleShader(GL_VERTEX_SHADER, Vertex, cast);
    GLuint fs = IsleShader(GL_FRAGMENT_SHADER, cast ? "void main(){cutout();}\n" : Fragment, cast);
    if (vs && fs)
        p->id = LinkProgram(vs, fs);
    if (vs)
        glDeleteShader(vs);
    if (fs)
        glDeleteShader(fs);
    if (!p->id)
        return FALSE;
    glUseProgram(p->id);
    const char *samplers[] = {"albedo", "surface", "splat0", "splat1", "auxMap", "waves", "shade", "palette",
                              "heaven", "skin", "corners"};
    for (S32 i = 0; i < Textures + 2; i++)
        glUniform1i(glGetUniformLocation(p->id, samplers[i]), i);
    p->kind = glGetUniformLocation(p->id, "kind");
    p->cell = glGetUniformLocation(p->id, "cell");
    p->offset = glGetUniformLocation(p->id, "offset");
    p->turn = glGetUniformLocation(p->id, "turn");
    p->mask = glGetUniformLocation(p->id, "mask");
    p->layers = glGetUniformLocation(p->id, "layers");
    p->lights = glGetUniformLocation(p->id, "lights");
    p->count = glGetUniformLocation(p->id, "lightCount");
    glUniform1fv(glGetUniformLocation(p->id, "e"), 40, I.pack->env);
    glUniform1fv(glGetUniformLocation(p->id, "repeatSize"), I.pack->layers, I.pack->repeat);
    glUniform1i(glGetUniformLocation(p->id, "bed"), I.pack->bed);
    glUseProgram(0);
    return TRUE;
}

static void IsleTexture(S32 i, GLint filter, GLint wrap) {
    GLenum target = i < Shade ? Array2D : GL_TEXTURE_2D;
    glBindTexture(target, I.tex[i]);
    glTexParameteri(target, GL_TEXTURE_MIN_FILTER, filter);
    glTexParameteri(target, GL_TEXTURE_MAG_FILTER, filter == GL_NEAREST ? GL_NEAREST : GL_LINEAR);
    glTexParameteri(target, GL_TEXTURE_WRAP_S, wrap);
    glTexParameteri(target, GL_TEXTURE_WRAP_T, wrap);
}

static S32 IsleUpload(const GpuIsle *g) {
    GLint size = 0, layers = 0, major = 0;
    glGetIntegerv(0x821b, &major);
    GLint minor = 0;
    glGetIntegerv(0x821c, &minor);
    if (major < 3 || (major == 3 && minor < 3))
        return FALSE;
#define X(name, args) \
    name = (void(LBA2_GL_APIENTRY *) args)Window_GLProcAddress(#name); \
    if (!name) return FALSE;
    ISLE_FUNCTIONS(X)
#undef X
#undef ISLE_FUNCTIONS
    glGetIntegerv(GL_MAX_TEXTURE_SIZE, &size);
    glGetIntegerv(0x88ff, &layers);
    if (size < 1024 || (U32)size < g->size || (U32)size < g->splat || (U32)size < g->aux ||
        (U32)layers < g->layers || (U32)layers < g->cubes ||
        (U32)size < g->skyWidth || (U32)size < g->skyHeight || (U32)size < g->waveSize || (U32)layers < g->waveFrames)
        return FALSE;
    I.pack = g;
    if (!IsleLink(&I.pass[0], FALSE) || !IsleLink(&I.pass[1], TRUE))
        return FALSE;
    glGenTextures(1, &I.corners);
    glBindTexture(GL_TEXTURE_2D, I.corners);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    glTexImage2D(GL_TEXTURE_2D, 0, 0x8814, 65, 65 * 9, 0, GL_RGBA, GL_FLOAT, NULL);
    glGenTextures(Textures, I.tex);
    glGenBuffers(4, I.buffer);
    glBindBuffer(GL_ARRAY_BUFFER, I.buffer[0]);
    glBufferData(GL_ARRAY_BUFFER, 32 * g->vertices, g->vertex, GL_STATIC_DRAW);
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, I.buffer[1]);
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, 4 * g->indices, g->index, GL_STATIC_DRAW);
    glBindBuffer(GL_ARRAY_BUFFER, 0);
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0);
    for (S32 i = Base; i <= Aux; i++) {
        const S32 n = i < Splat0 ? g->size : i == Aux ? g->aux : g->splat;
        IsleTexture(i, GL_LINEAR_MIPMAP_LINEAR, i < Splat0 ? Repeat : GL_CLAMP_TO_EDGE);
        if (i < Splat0) { /* TEXTURE_MAX_ANISOTROPY, for ground seen at a slant; older cards may refuse it */
            glTexParameteri(Array2D, 0x84fe, 8);
            glGetError();
        }
        glTexImage3D(Array2D, 0, i == Base ? 0x8c43 : 0x8058, n, n, i < Splat0 ? g->layers : g->cubes,
                     0, GL_RGBA, GL_UNSIGNED_BYTE, i == Base ? g->albedo : i == Surface ? g->material : NULL);
        if (i >= Splat0)
            for (U32 j = 0; j < g->cubes; j++)
                glTexSubImage3D(Array2D, 0, 0, 0, j, n, n, 1, GL_RGBA, GL_UNSIGNED_BYTE, g->cube[j].maps[i-Splat0]);
        glGenerateMipmap(Array2D);
        glBindTexture(Array2D, 0);
        if (glGetError())
            return FALSE;
    }
IsleTexture(Waves, GL_LINEAR_MIPMAP_LINEAR, Repeat);
    glTexParameteri(Array2D, 0x84fe, 8);
    glGetError();
    glTexImage3D(Array2D, 0, 0x8058, g->waveSize, g->waveSize, g->waveFrames, 0, GL_RGBA, GL_UNSIGNED_BYTE, g->waves);
    glGenerateMipmap(Array2D);
    glBindTexture(Array2D, 0);
    IsleTexture(SkyTex, GL_LINEAR_MIPMAP_LINEAR, Repeat);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glTexImage2D(GL_TEXTURE_2D, 0, 0x8c43, g->skyWidth, g->skyHeight, 0, GL_RGBA, GL_UNSIGNED_BYTE, g->sky);
    glGenerateMipmap(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D, 0);
    if (glGetError())
        return FALSE;
    glGenFramebuffers(1, &I.fbo);
    glBindFramebuffer(GL_FRAMEBUFFER, I.fbo);
    glDrawBuffer(0);
    glReadBuffer(0);
    IsleTexture(Shade, GL_LINEAR, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, CompareMode, CompareRef);
    glTexParameteri(GL_TEXTURE_2D, CompareFunc, GL_GEQUAL);
    for (I.resolution = 4096; I.resolution >= 1024; I.resolution /= 2) {
        if (size < I.resolution)
            continue;
        glTexImage2D(GL_TEXTURE_2D, 0, Depth24, I.resolution, I.resolution, 0, GL_DEPTH_COMPONENT, GL_UNSIGNED_INT, NULL);
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, I.tex[Shade], 0);
        if (!glGetError() && glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE)
            return TRUE;
    }
    return FALSE;
}

/* The regular snapshot saves both attachments but restores only colour.
   Reuse its depth texture for the unmatched OBLs behind moving geometry. */
static S32 DepthTarget(void) {
    if (!I.savedDepth)
        glGenFramebuffers(1, &I.savedDepth);
    glBindFramebuffer(GL_FRAMEBUFFER, I.savedDepth);
    glDrawBuffer(0);
    glReadBuffer(0);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, s_terrainDepthTex, 0);
    S32 ok = glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE;
    glBindFramebuffer(GL_FRAMEBUFFER, s_fbo);
    return ok && glGetError() == 0;
}

static void TerrainDepth(const GpuDrawParams *params, S32 clip) {
    glDisable(GL_SCISSOR_TEST);
    if (clip)
        GL_ScissorTo(params);
    glBindFramebuffer(0x8ca8, I.savedDepth); /* READ_FRAMEBUFFER */
    glBindFramebuffer(0x8ca9, s_fbo);        /* DRAW_FRAMEBUFFER */
    glBlitFramebuffer(0, 0, s_fboWidth, s_fboHeight, 0, 0, s_fboWidth, s_fboHeight, GL_DEPTH_BUFFER_BIT, GL_NEAREST);
    glBindFramebuffer(GL_FRAMEBUFFER, s_fbo);
}

static float Dot(const float *a, const float *b) {
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
}

static void SunMatrix(const GpuIsleView *v) {
    const float *s = I.pack->env;
    float *x = I.sun, *y = x + 4, *z = y + 4;
    float len = sqrtf(Dot(s, s)), centre[3];
    for (S32 i = 0; i < 3; i++) {
        z[i] = s[i] / len;
        centre[i] = v->eye[i] - v->rotation[6+i] * ShadowLead;
    }
    x[0] = z[2]; x[1] = 0; x[2] = -z[0];
    if (Dot(x, x) < .000001f) {
        x[0] = z[1]; x[1] = -z[0]; x[2] = 0;
    }
    len = sqrtf(Dot(x, x));
    for (S32 i = 0; i < 3; i++)
        x[i] /= len;
    y[0] = z[1]*x[2]-z[2]*x[1];
    y[1] = z[2]*x[0]-z[0]*x[2];
    y[2] = z[0]*x[1]-z[1]*x[0];
    for (S32 i = 0; i < 3; i++) {
        float *a = I.sun + 4*i;
        const float span = i == 2 ? 120000.f : ShadowWidth;
        const float step = span / I.resolution;
        const float shift = a[0]*v->origin[0] + a[2]*v->origin[1];
        a[3] = shift - floorf((Dot(a, centre) + shift) / step + .5f) * step;
        for (S32 j = 0; j < 4; j++)
            a[j] *= 2.f / span;
    }
}

static void IsleStart(const IsleProgram *p, S32 shadow, const GpuDrawParams *params, S32 clip) {
    const GpuIsleView *v = I.view;
    glBindFramebuffer(GL_FRAMEBUFFER, shadow ? I.fbo : s_fbo);
    glViewport(0, 0, shadow ? I.resolution : s_fboWidth, shadow ? I.resolution : s_fboHeight);
    glDisable(GL_SCISSOR_TEST);
    if (clip && !shadow)
        GL_ScissorTo(params);
    glEnable(GL_DEPTH_TEST);
    glDepthMask(GL_TRUE);
    glDepthFunc(GL_GEQUAL);
    glDisable(GL_CULL_FACE);
    glFrontFace(GL_CCW);
    glDisable(GL_BLEND);
    glUseProgram(p->id);
    glUniform4fv(glGetUniformLocation(p->id, "sunView"), 3, I.sun);
    glUniform4f(glGetUniformLocation(p->id, "eye"), v->eye[0], v->eye[1], v->eye[2], v->time);
    glUniform4f(glGetUniformLocation(p->id, "origin"), v->origin[0], v->origin[1], 0, 0);
    if (!shadow) {
        float basis[12] = {0};
        for (S32 i = 0; i < 3; i++)
            memcpy(basis + 4*i, v->rotation + 3*i, 3 * sizeof(float));
        glUniform4fv(glGetUniformLocation(p->id, "basis"), 3, basis);
        glUniform4f(glGetUniformLocation(p->id, "camera"), v->rotated[0], v->rotated[1], v->rotated[2], v->nearZ);
        glUniform4f(glGetUniformLocation(p->id, "lens"), v->centre[0], v->centre[1], v->ratio[0], v->ratio[1]);
        glUniform4f(glGetUniformLocation(p->id, "screen"), params->screenScale[0], params->screenScale[1],
                    params->rowShift, v->factor);
    }
    for (S32 i = 0; i < (shadow ? 1 : Textures); i++) {
        glActiveTexture(GL_TEXTURE0 + i);
        glBindTexture(i < Shade ? Array2D : GL_TEXTURE_2D, I.tex[i]);
    }
}

static void IsleFinish(void) {
    for (S32 i = 0; i < 5; i++)
        glDisableVertexAttribArray(i);
    glBindBuffer(GL_ARRAY_BUFFER, 0);
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0);
    for (S32 i = Textures + 1; i >= 0; i--) {
        glActiveTexture(GL_TEXTURE0 + i);
        glBindTexture(i < Shade ? Array2D : GL_TEXTURE_2D, 0);
    }
    glUseProgram(0);
    glBindFramebuffer(GL_FRAMEBUFFER, s_fbo);
    glViewport(0, 0, s_fboWidth, s_fboHeight);
    glDisable(GL_SCISSOR_TEST);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_BLEND);
    glDepthMask(GL_TRUE);
}

/* Cull against the four asymmetric frustum planes, or the shadow box. */
static S32 Visible(const float *c, float radius, const GpuDrawParams *params, S32 shadow, S32 plants) {
    const GpuIsleView *v = I.view;
    if (shadow) {
        for (S32 i = 0; i < 3; i++) {
            const float *a = I.sun + 4*i;
            if (fabsf(Dot(a,c) + a[3]) > 1.f + radius * sqrtf(Dot(a,a)))
                return FALSE;
        }
        return TRUE;
    }
    const float z = v->rotated[2] - Dot(v->rotation+6,c);
    if (z + radius < v->nearZ || z - radius > I.pack->env[16])
        return FALSE;
    if (plants) {
        float d[3] = {c[0]-v->eye[0], c[1]-v->eye[1], c[2]-v->eye[2]};
        if (Dot(d,d) > (PlantReach + radius)*(PlantReach + radius))
            return FALSE;
    }
    for (S32 i = 0; i < 2; i++) {
        float f = v->ratio[0] * (i ? v->ratio[1] : 1.f);
        float a = (Dot(v->rotation+3*i,c) - v->rotated[i]) * f;
        float b = v->centre[i], t = 2.f/params->screenScale[i]-b;
        if (a+b*z < -radius*sqrtf(f*f+b*b) || t*z-a < -radius*sqrtf(f*f+t*t))
            return FALSE;
    }
    return TRUE;
}

/* Rank the lights of every cell, so crossing a seam does not turn a lamp off. */
static void Nearest(const IsleProgram *p, const float *centre) {
    float dist[8], data[8][8];
    S32 n = 0;
    for (U32 i = 0; i < I.pack->cubes; i++) {
        const GpuIsleCube *c = &I.pack->cube[i];
        for (U32 j = 0; j < c->lights; j++) {
            const float *l = c->light[j];
            float x = l[0] + c->x*32768.f - I.view->origin[0];
            float z = l[2] + c->z*32768.f - I.view->origin[1];
            float d[3] = {x-centre[0], l[1]-centre[1], z-centre[2]};
            float r = Dot(d,d);
            if (n == 8 && r >= dist[7])
                continue;
            S32 k = n < 8 ? n++ : 7;
            while (k && r < dist[k-1]) {
                dist[k] = dist[k-1];
                memcpy(data[k], data[k-1], sizeof data[k]);
                k--;
            }
            dist[k] = r;
            memcpy(data[k], l, sizeof data[k]);
            data[k][0] = x;
            data[k][2] = z;
        }
    }
    glUniform1i(p->count, n);
    if (n)
        glUniform4fv(p->lights, 2*n, &data[0][0]);
}

static void Instance(const IsleProgram *p, const GpuIsleDraw *d, S32 shadow, const GpuDrawParams *params) {
    const GpuIsleRange *r = d->range;
    const GpuIsleCube *cube = &I.pack->cube[d->cube];
    const S32 ground = r == &cube->ground;
    const float loose = r == &cube->plants ? 1.f : 0.f; /* plants sway by where they are, a model as one */
    const float *a = r->centre;
    float c[3] = {d->x + d->cosine*a[0] + d->sine*a[2], d->y + a[1], d->z + d->cosine*a[2] - d->sine*a[0]};
    /* Grass on grass only makes noise of its shadow. */
    if (shadow && r == &cube->plants)
        return;
    if (!r->count || !Visible(c, r->radius, params, shadow, r == &cube->plants))
        return;
    glUniform1i(p->kind, ground ? Ground : Model);
    glUniform4f(p->offset, d->x, d->y, d->z, ground ? (float)(65 * d->grid) : loose);
    glUniform2f(p->turn, d->cosine, d->sine);
    if (!shadow) {
        if (ground) {
            glUniform1i(p->cell, d->cube);
            GLint ids[8];
            for (S32 i = 0; i < 8; i++)
                ids[i] = (GLint)cube->layer[i];
            glUniform1iv(p->layers, 8, ids);
        }
        Nearest(p, c);
    }
    glDrawElements(GL_TRIANGLES, r->count, GL_UNSIGNED_INT, (const void *)(size_t)(4*r->first));
}
} /* namespace */

void GL_IsleFree(void) {
    if (!I.pack)
        return;
    for (S32 i = 0; i < 2; i++)
        if (I.pass[i].id)
            glDeleteProgram(I.pass[i].id);
    glDeleteBuffers(4, I.buffer);
    glDeleteTextures(Textures, I.tex);
    glDeleteFramebuffers(1, &I.fbo);
    glDeleteFramebuffers(1, &I.savedDepth);
    glDeleteTextures(1, &I.corners);
    memset(&I, 0, sizeof I);
}

S32 GL_IsleReady(const GpuIsle *g, const U8 *lookup) {
    if (!s_fbo || !Window_GLMakeCurrent())
        return FALSE;
    glGetError();
    I.capture = TRUE;
    if (I.pack == g && !memcmp(I.lookup, lookup, sizeof I.lookup))
        return DepthTarget();
    glActiveTexture(GL_TEXTURE0);
    if (I.pack != g) {
        GL_IsleFree();
        if (!IsleUpload(g)) {
            glBindFramebuffer(GL_FRAMEBUFFER, s_fbo);
            GL_IsleFree();
            return FALSE;
        }
    }
    memcpy(I.lookup, lookup, sizeof I.lookup);
    IsleTexture(PaletteTex, GL_NEAREST, GL_CLAMP_TO_EDGE);
    glTexImage2D(GL_TEXTURE_2D, 0, 0x8229, 1024, 32, 0, 0x1903, GL_UNSIGNED_BYTE, lookup);
    glBindTexture(GL_TEXTURE_2D, 0);
    glBindFramebuffer(GL_FRAMEBUFFER, s_fbo);
    I.capture = TRUE;
    return glGetError() == 0 && DepthTarget();
}

void GL_IslePass(const GpuIsleView *view, S32 shadow, const GpuDrawParams *params, S32 clip) {
    if (!I.pack || !s_fbo || !Window_GLMakeCurrent())
        return;
    I.view = view;
    const IsleProgram *p = &I.pass[shadow != 0];
    if (shadow) {
        if (I.capture) {
            glActiveTexture(GL_TEXTURE0);
            glBindTexture(GL_TEXTURE_2D, I.corners);
            glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 65, view->grids * 65, GL_RGBA, GL_FLOAT, view->corner);
            glBindTexture(GL_TEXTURE_2D, 0);
            I.capture = FALSE;
        } else {
            TerrainDepth(params, clip);
        }
        SunMatrix(view);
    }
    IsleStart(p, shadow, params, clip);
    if (shadow)
        glClear(GL_DEPTH_BUFFER_BIT);
    else {
        glActiveTexture(GL_TEXTURE0 + Textures + 1);
        glBindTexture(GL_TEXTURE_2D, I.corners);
    }
    glBindBuffer(GL_ARRAY_BUFFER, I.buffer[0]);
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, I.buffer[1]);
    for (S32 i = 0; i < 5; i++)
        glEnableVertexAttribArray(i);
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 32, 0);
    glVertexAttribPointer(1, 3, 0x1400, GL_TRUE, 32, (const void *)12);
    glVertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, 32, (const void *)16);
    glVertexAttribPointer(3, 4, GL_UNSIGNED_BYTE, GL_TRUE, 32, (const void *)24);
    glVertexAttribPointer(4, 3, GL_UNSIGNED_BYTE, GL_FALSE, 32, (const void *)28);
    for (U32 i = 0; i < view->count; i++)
        if (view->draw[i].range)
            Instance(p, &view->draw[i], shadow, params);
    if (!shadow) {
        for (S32 i = 0; i < 5; i++)
            glDisableVertexAttribArray(i);
        glUniform1i(p->kind, Sky);
        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
        glUniform1i(p->kind, Sea);
        glEnable(GL_BLEND);
        /* Second output carries opacity. The first alpha stays an index. */
        glBlendFuncSeparate(Src1Alpha, OneMinusSrc1Alpha, GL_ONE, GL_ZERO);
        for (U32 i = 0; i < view->count; i++) {
            const GpuIsleDraw *d = &view->draw[i];
            float c[3] = {d->x+16384.f, d->y, d->z+16384.f};
            if (d->range || !d->water || !Visible(c, 23171.f, params, FALSE, FALSE))
                continue;
            glUniform1i(p->mask, d->water);
            glUniform1i(p->cell, d->cube);
            glUniform4f(p->offset, d->x, d->y, d->z, 0);
            glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
        }
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    }
    IsleFinish();
}

S32 GL_IsleBody(const GpuPicture *texture, const GpuBodyVertex *vertices, U32 count,
                const U16 *indices, U32 elements, S32 shadow, const GpuDrawParams *params) {
    if (!I.pack || !I.view || !s_fbo || !Window_GLMakeCurrent())
        return FALSE;
    glActiveTexture(GL_TEXTURE0);
    const GlPicture *pic = shadow ? NULL : GL_FindPicture(texture);
    if (!shadow && !pic)
        return FALSE;
    const IsleProgram *p = &I.pass[shadow != 0];
    IsleStart(p, shadow, params, TRUE);
    glUniform1i(p->kind, Body);
    if (!shadow) {
        glActiveTexture(GL_TEXTURE0 + Textures);
        glBindTexture(GL_TEXTURE_2D, pic->colour);
        Nearest(p, vertices[0].world);
    }
    glBindBuffer(GL_ARRAY_BUFFER, I.buffer[2]);
    glBufferData(GL_ARRAY_BUFFER, count * sizeof *vertices, vertices, GL_STREAM_DRAW);
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, I.buffer[3]);
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, elements * sizeof *indices, indices, GL_STREAM_DRAW);
    for (S32 i = 0; i < 3; i++)
        glEnableVertexAttribArray(i);
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, sizeof *vertices, (const void *)offsetof(GpuBodyVertex, world));
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, sizeof *vertices, (const void *)offsetof(GpuBodyVertex, normal));
    glVertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, sizeof *vertices, (const void *)offsetof(GpuBodyVertex, u));
    glDrawElements(GL_TRIANGLES, elements, GL_UNSIGNED_SHORT, 0);
    IsleFinish();
    return TRUE;
}
#endif
