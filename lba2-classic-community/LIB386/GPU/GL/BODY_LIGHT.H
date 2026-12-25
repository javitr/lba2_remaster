/* Orthographic body maps. All three programs use the same world-to-map
   transform. Depth increases towards the key, or down for the sole map.
   RG encodes 16 bits, A filters coverage at a silhouette. */
#define GL_LIGHT_SPACE \
    "uniform vec4 uFit;\n" \
    "uniform vec4 uLight;\n" \
    "vec3 toKey(vec3 p) {\n" \
    "    vec3 l = uLight.xyz;\n" \
    "    vec3 s = normalize(abs(l.x) < 0.9 ? vec3(0.,l.z,-l.y) : vec3(-l.z,0.,l.x));\n" \
    "    return vec3(dot(s,p), dot(cross(l,s),p), dot(l,p)) + 0.5;\n" \
    "}\n" \
    "vec3 toFeet(vec3 p) { return vec3(p.x,p.z,-p.y) + 0.5; }\n"

#define GL_LIGHT_READ \
    "uniform sampler2D uMap;\n" \
    "float separation(vec4 m, float d) {\n" \
    "    return (dot(m.rg, vec2(65280.,255.) / 65535.) / max(m.a,0.001) - d) * uFit.w;\n" \
    "}\n" \
    "float blocked(vec3 q, vec2 offset, float bias) {\n" \
    "    vec4 m = texture2D(uMap,q.xy + offset);\n" \
    "    return m.a * smoothstep(bias, 2.0*bias, separation(m,q.z));\n" \
    "}\n"

static const char *s_lightMapVert =
    GLSL_VERT_HEADER
    GL_LIGHT_SPACE
    "attribute vec3 aWorld;\n"
    "uniform float uFeet;\n"
    "void main() {\n"
    "    vec3 p = (aWorld - uFit.xyz) / uFit.w;\n"
    "    gl_Position = vec4(mix(toKey(p),toFeet(p),uFeet) * 2.0 - 1.0,1.0);\n"
    "}\n";

static const char *s_lightMapFrag =
    GLSL_FRAG_HEADER
    "void main() {\n"
    "    float z = floor(gl_FragCoord.z * 65535.0 + 0.5);\n"
    "    gl_FragColor = vec4(floor(z / 256.0),mod(z,256.0),0.,255.) / 255.0;\n"
    "}\n";

static const char *s_litVert =
    GLSL_VERT_HEADER
    "attribute vec2 aPos;\n"
    "attribute vec2 aDepth;\n"
    "attribute vec2 aTexLight;\n"
    "attribute vec3 aWorld;\n"
    "attribute vec3 aNormal;\n"
    "attribute vec4 aAmbient;\n"
    "uniform vec2 uScreenScale;\n"
    "varying vec3 vTexOwn;\n"
    "varying vec3 vWorld;\n"
    "varying vec3 vNormal;\n"
    "varying vec4 vAmbient;\n"
    "void main() {\n"
    "    vec2 p = aPos * uScreenScale;\n"
    "    gl_Position = vec4(p.x - 1., 1. - p.y, clamp(aDepth.x,0.,1.) * 2. - 1., 1.);\n"
    "    vTexOwn = vec3(aTexLight,aDepth.y);\n"
    "    vWorld = aWorld;\n"
    "    vNormal = aNormal;\n"
    "    vAmbient = aAmbient;\n"
    "}\n";

static const char *s_litFrag =
    GLSL_FRAG_HEADER
    GL_LIGHT_SPACE
    GL_LIGHT_READ
    "uniform sampler2D uColour;\n"
    "uniform sampler2D uIndex;\n"
    "uniform sampler2D uNearest;\n"
    "uniform vec2 uTexel;\n"
    "uniform vec4 uTint;\n"
    "uniform vec4 uKey;\n"
    "varying vec3 vTexOwn;\n"
    "varying vec3 vWorld;\n"
    "varying vec3 vNormal;\n"
    "varying vec4 vAmbient;\n"
    "vec3 linearRGB(vec3 c) {\n"
    "    return mix(c / 12.92,pow((c + 0.055) / 1.055,vec3(2.4)),step(0.04045,c));\n"
    "}\n"
    "vec3 displayRGB(vec3 c) {\n"
    "    vec3 excess = max(c - 0.8,0.0);\n"
    "    c = min(c,0.8) + 0.2 * (1.0 - 0.2 / (excess + 0.2));\n"
    "    return mix(12.92*c,1.055*pow(c,vec3(1.0/2.4)) - 0.055,step(0.0031308,c));\n"
    "}\n"
    "void main() {\n"
    "    float own = floor(clamp(vTexOwn.z,0.,1.) * 65535.);\n"
    "    vec4 front = texture2D(uNearest,gl_FragCoord.xy*uTexel);\n"
    "    if (own + 1.5 < floor(front.r*255. + 0.5)*256. + floor(front.g*255. + 0.5)) discard;\n"
    "    vec3 n = normalize(vNormal);\n"
    "    float turn = max(dot(n,uLight.xyz),0.);\n"
    "    float key = turn * vAmbient.a;\n"
    "    if (key > 0.) {\n"
    "        float texel = uLight.w;\n"
    "        vec3 q = toKey((vWorld-uFit.xyz)/uFit.w + n*texel*(2.0-turn));\n"
    "        float shade = 0.;\n"
    "        for (int i = -1; i <= 1; i++)\n"
    "            for (int j = -1; j <= 1; j++)\n"
    "                shade += blocked(q,vec2(float(i),float(j))*texel,texel*uFit.w*0.8);\n"
    "        key *= 1.0 - shade / 9.0;\n"
    "    }\n"
    "    vec3 c = linearRGB(texture2D(uColour,vTexOwn.xy).rgb);\n"
    "    c = displayRGB(c * (vAmbient.rgb + uKey.rgb * key));\n"
    "    gl_FragColor = vec4(c*uTint.rgb,texture2D(uIndex,vTexOwn.xy).r);\n"
    "}\n";

/* A fixed golden-angle disk avoids screen-space noise when the camera pans.
   Estimate blocker distance over the widest penumbra before filtering. */
static const char *s_castFrag =
#ifdef USE_GLES2
    "#version 100\n"
    "#extension GL_EXT_frag_depth : require\n"
    "precision highp float;\n"
    "#define FRAG_DEPTH gl_FragDepthEXT\n"
#else
    GLSL_FRAG_HEADER
    "#define FRAG_DEPTH gl_FragDepth\n"
#endif
    GL_LIGHT_SPACE
    GL_LIGHT_READ
    "varying vec2 vTexCoord;\n"
    "uniform sampler2D uColour;\n"
    "uniform sampler2D uDepth;\n"
    "uniform sampler2D uFeetMap;\n"
    "uniform vec4 uTile;\n"
    "uniform vec4 uPixel;\n"
    "uniform vec4 uRay;\n"
    "const mat2 spin = mat2(-0.737369,0.675490,-0.675490,-0.737369);\n"
    "float cast(vec3 q) {\n"
    "    vec2 dir = vec2(1.,0.);\n"
    "    float sum = 0., count = 0.;\n"
    "    for (int i = 0; i < 12; i++) {\n"
    "        vec4 m = texture2D(uMap,q.xy + dir * (float(i)*9.0/uFit.w));\n"
    "        float gap = separation(m,q.z);\n"
    "        float w = m.a * step(1.,gap);\n"
    "        sum += gap*w;\n"
    "        count += w;\n"
    "        dir = spin*dir;\n"
    "    }\n"
    "    float radius = clamp(5. + 0.075 * sum/max(count,0.01),5.,100.) / uFit.w;\n"
    "    float shade = 0.;\n"
    "    for (int i = 0; i < 32; i++) {\n"
    "        shade += blocked(q,dir * sqrt((float(i)+0.5)/32.) * radius, 1.5);\n"
    "        dir = spin*dir;\n"
    "    }\n"
    "    return shade/32.;\n"
    "}\n"
    "float contact(vec3 q) {\n"
    "    vec2 dir = vec2(1.,0.);\n"
    "    float sum = 0.;\n"
    "    for (int i = 0; i < 24; i++) {\n"
    "        vec4 m = texture2D(uFeetMap,q.xy + dir * sqrt((float(i)+0.5)/24.)*(92./uFit.w));\n"
    "        float gap = -separation(m,q.z);\n"
    "        sum += m.a * smoothstep(-90.,-12.,gap) * (1. - smoothstep(0.,300.,gap));\n"
    "        dir = spin*dir;\n"
    "    }\n"
    "    return 0.6 * sum/24.;\n"
    "}\n"
    /* Match the picture shader's highp arithmetic exactly for GEQUAL. */
    "float xzAt(vec2 uv) {\n"
    "    vec4 d = texture2D(uDepth,uv);\n"
    "    return d.r * 255.0 + d.a * 65280.0;\n"
    "}\n"
    "void main() {\n"
    "    float xz = xzAt(vTexCoord);\n"
    "    if (xz < 0.5 || xz > uRay.w) discard;\n"
    "    FRAG_DEPTH = xz / 65535.;\n"
    "    vec2 uv = (floor(vTexCoord/uPixel.zw)+0.5)*uPixel.zw;\n"
    "    vec2 xy = (uTile.xy + uv*uTile.zw)*uPixel.xy;\n"
    "    vec3 p = (vec3(xy.x,xy.y,-xy.x) + xz*uRay.xyz - uFit.xyz)/uFit.w;\n"
    "    vec3 q = toKey(p);\n"
    "    float share = 1.0 - texture2D(uColour,vTexCoord).a;\n"
    "    float light = 1.;\n"
    "    if (share > 0. && all(lessThan(abs(q.xy-0.5),vec2(0.5+100./uFit.w))))\n"
    "        light -= share * cast(q);\n"
    "    q = toFeet(p);\n"
    "    if (all(lessThan(abs(q.xy-0.5),vec2(0.5+92./uFit.w)))) {\n"
    "        vec2 dy = vec2(0.,uPixel.w);\n"
    "        float rise = (xzAt(vTexCoord+dy)-xzAt(vTexCoord-dy))/(2.*dy.y*uTile.w);\n"
    "        float floorWeight = smoothstep(4.,28.,rise) * (1.-smoothstep(70.,130.,rise));\n"
    "        float edge = 1. - smoothstep(uRay.w-64.,uRay.w,xz);\n"
    "        light *= 1.0 - edge*floorWeight*contact(q);\n"
    "    }\n"
    "    gl_FragColor = vec4(vec3(light),1.);\n"
    "}\n";

#undef GL_LIGHT_SPACE
#undef GL_LIGHT_READ
