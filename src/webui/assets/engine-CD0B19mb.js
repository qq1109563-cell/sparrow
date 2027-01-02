function e(e,t,{omega:n,zeta:r},i){let a=e.x-t;if(r>.9995){let r=e.v+n*a,o=Math.exp(-n*i);e.x=t+(a+r*i)*o,e.v=(e.v-n*r*i)*o}else{let o=n*Math.sqrt(1-r*r),s=(e.v+r*n*a)/o,c=Math.exp(-r*n*i),l=Math.cos(o*i),u=Math.sin(o*i),d=(a*l+s*u)*c;e.x=t+d,e.v=c*o*(s*l-a*u)-r*n*d}let o=Math.max(1,Math.abs(t)),s=Math.abs(e.x-t)<5e-4*o&&Math.abs(e.v)<.005*o;return s&&(e.x=t,e.v=0),!s}var t={amount:3.55,stack:3,select:.45,selectReach:1.6,selectSpread:1.2,selectLeave:.5,reach:1.65,spread:3,hold:.2,riseSpeed:60,fadeSpeed:5.5,spreadSpeed:5,cover:.9,coverUntil:.1,coverFadeSpeed:10,halo:.35},n={line:1,band:.7,depth:.58,fall:1,soft:1,gain:1.8,dim:.65,under:.08,underFull:.24,reach:.55,reachMin:24,reachMax:96,near:.25,mid:.35,far:.4,bounce:.6,tint:1,fade:600},r={...t,reach:.7,spread:.7,riseSpeed:24,coverUntil:.5},i={hold:.05,riseSpeed:90,fadeSpeed:11,spreadSpeed:10},a={...t,stack:3.5,hold:.5},o={...r,stack:a.stack,hold:a.hold},s={on:!0,strength:.3,strengthDark:.16,press:1,size:.9,sizeMin:36,sizeMax:180,rise:.24,riseBounce:.2,fade:.42},c={press:{omega:16,zeta:.6},hoverX:{omega:17,zeta:.42},hoverY:{omega:12,zeta:.34},dropletOut:{omega:5,zeta:.72},dropletIn:{omega:13,zeta:.7},budBody:{omega:9,zeta:.6},budOut:{omega:10.8,zeta:.75},budIn:{omega:31.46,zeta:1},slide:{omega:14,zeta:.75},drag:{omega:40,zeta:.999}},l={on:!0,smallUntil:72,smallReach:4,smallReachPerPx:.15,reach:3,reachPerPx:.04,reachMax:10,resistance:.55,follow:.18,followPerPx:5e-4,release:.5,releaseBounce:.42,stretch:.5,stretchPerSpeed:7e-5,stretchPerDrift:5e-5,smallStretchMax:.2,stretchMax:.12,driftIn:12,driftOut:10},u={on:!0,reach:1.2,reachMin:2,reachMax:6,light:.07,lightFade:1};function d(e){return u.on?Math.min(Math.max(u.reach*e,u.reachMin),Math.max(u.reachMin,u.reachMax)):0}var f={wait:.117,lead:.05,stagger:.02,from:.5,seed:.35,grown:.55,grownStep:.05,overshoot:.06,softness:.26},p=new WeakSet,m={stretch:{open:2.12,close:1.12},morph:{open:3.4,close:2.08},menu:{open:.4,close:.27}},h=`default`,g=new Set,_=()=>h;function v(e){h=e,typeof document<`u`&&(e===`quick`?document.documentElement.dataset.glassTempo=`quick`:delete document.documentElement.dataset.glassTempo),g.forEach(e=>e())}function y(e){return g.add(e),()=>void g.delete(e)}var b=e=>e??h,x=`[data-glass-tempo=quick]{--glass-swap-time:.25s;--glass-swap-ease:cubic-bezier(0.23,1,0.32,1);--glass-letter-time:.25s;--glass-letter-ease:cubic-bezier(0.23,1,0.32,1)}
[data-glass-tempo=default]{--glass-swap-time:.38s;--glass-swap-ease:cubic-bezier(.2,.8,.2,1);--glass-letter-time:.4s;--glass-letter-ease:ease-out}`;function S(e,t,n=.55){return t>0?Math.sign(e)*t*(1-1/(Math.abs(e)*n/t+1)):0}var ee={weight:6,openSpeed:11,openDamping:1,closeSpeed:26,detachAt:.1,snapSpeed:5.6,neckSoftness:50,neckPull:11,kick:6,recoilSpeed:4,recoilDamping:1,triggerJolt:0,panelJolt:0,triggerSag:6,itemsAt:.85,itemsGap:.06,itemsFade:.22,smallNeckSoftness:14,smallEdgeFade:1,smallEdgeReach:.5,smallNeck:.6,smallNeckWide:1.2},C={openSpeed:30,openDamping:1,crossSpeed:16,crossDamping:.58,pinch:0,calmSpeed:12,closePace:1.7,labelOut:.02,contentFade:.75,labelBlur:0,contentBlur:5.5,zoom:1,gooey:0,softness:40,seed:1,cornersFrom:.3,weight:8,kick:8,swingSpeed:17.5,swingDamping:.6,throw:80,openDelay:.1,drop:60,dropDelay:.2,dropSpeed:9,dropDamping:1,closeDelay:0,closeSoft:1,closeSpeed:14,closeFade:.12,closeGlowReach:1,closeKick:1,frostFrom:0,frostTo:.05},te={open:.94,openBounce:.18,close:.56,closeBounce:.1,reach:.43,reachBounce:.47,size:.33,sizeBounce:0,reachAcross:.54,reachAcrossBounce:.28,sizeAcross:.58,sizeAcrossBounce:.2,round:.5,roundFrom:.55,roundUntil:.85,labelFrom:.01,labelTo:.12,labelBlur:3,contentFrom:.3,contentTo:.7,closeFade:.12,contentBlur:8,contentZoom:.22,contentZoomFrom:.45,frostFrom:0,frostTo:.3},w=(e,t,n)=>e+(t-e)*n,T=(e,t=0,n=1)=>Math.max(t,Math.min(n,e)),ne=(e,t,n)=>{let r=T((n-e)/(t-e));return r*r*(3-2*r)},re=(e,t,n)=>[w(e[0],t[0],n),w(e[1],t[1],n),w(e[2],t[2],n)],ie=e=>`rgb(${Math.round(e[0]*255)} ${Math.round(e[1]*255)} ${Math.round(e[2]*255)})`,ae=e=>!!e&&e!==`transparent`&&!/rgba\(.*,\s*0\)$/.test(e)&&!/\/\s*0\)$/.test(e);function oe(e){for(let t=e;t;t=t.parentElement){let e=getComputedStyle(t).backgroundColor;if(ae(e))return e}return getComputedStyle(document.documentElement).colorScheme.includes(`dark`)?`black`:`white`}var se=120,ce=[`uDrops[0]`,`uDrops[1]`,`uDrops[2]`,`uDrops[3]`],le=`#version 300 es
in vec2 a;
void main() { gl_Position = vec4(a, 0.0, 1.0); }
`,ue=`#version 300 es
precision highp float;
uniform sampler2D uWas, uNext;
uniform vec4 uMix;
out vec4 o;
void main() {
  vec2 st = gl_FragCoord.xy / vec2(textureSize(uNext, 0)) + uMix.xy;
  o = mix(textureLod(uWas, st, 0.0), texelFetch(uNext, ivec2(gl_FragCoord.xy), 0), uMix.z);
}
`,E=`#version 300 es
precision highp float;
uniform vec2 uSize, uCenter, uHalf, uLightDir, uRoom;
uniform vec2 uAt;
uniform float uUnit, uDevicePx, uRadius, uBevel, uBodyX, uBand, uFieldRadius;
uniform vec4 uCorners, uFieldCorners;
#ifdef DROPS
uniform vec3 uDrop;
uniform vec4 uDrops[4];
uniform float uDropCount;
#endif
uniform float uNever;
uniform vec4 uBlob;
uniform vec2 uBlobShape, uBlobNeck, uBlobFade;
uniform vec4 uBlobLine;
uniform float uRim, uCaustic, uInner, uTopRefl, uTopBase, uRimWidth, uFresnel;
uniform float uShadow, uShadowSoft, uShadowOffset, uShadowFlush;
uniform float uLightMix, uEdgeClear;
uniform vec3 uSurface, uColor, uBorder;
uniform float uBorderWidth, uBorderAlpha;
uniform vec4 uOutline;
uniform float uOutlineWidth;
uniform sampler2D uBack, uFront;
uniform float uTextured, uRefract, uMag, uDisp, uBlurCenter, uBlurEdge, uBlurShift, uFrost, uFrostBlur, uFrostMix;
uniform float uFrostEdge, uSaturation, uBendCurve, uEdgeBand;
#ifdef BEND
uniform vec2 uRadial;
uniform vec4 uBezel;
#else
const vec2 uRadial = vec2(0.0);
const vec4 uBezel = vec4(0.0);
#endif
uniform float uBezelShine;
#ifdef FACE
#ifdef TAB
uniform vec4 uTab;
#else
const vec4 uTab = vec4(0.0, 0.0, 1.0, 0.0);
#endif
uniform vec4 uFace, uFaceBend, uFaceLight, uFaceCast;
uniform float uFaceAim;
uniform vec3 uFaceMore;
uniform vec4 uFaceTint;
uniform vec2 uFaceMade;
uniform vec4 uFrame;
uniform vec2 uFrameOn;
uniform vec3 uKept;
uniform highp sampler2DArray uKeptPic;
#endif
uniform vec4 uGlow;
uniform vec2 uGlowHalo;
uniform float uGlowBlob;
uniform vec4 uLight;
uniform vec4 uBlobMat;
uniform vec4 uBlobLook;
uniform sampler2D uFrostPic;
#ifdef PASS
uniform vec4 uFrostPass;
#else
const vec4 uFrostPass = vec4(0.0);
#endif
uniform float uBackSkip;
uniform float uCssPx;
uniform sampler2D uAround;
uniform vec4 uAroundBox;
uniform float uAroundScale, uReach;
uniform vec4 uMirror, uSeen;
uniform vec2 uBounce;
uniform float uFall, uSoft;
uniform vec2 uUnder;
uniform float uNearCount;
uniform vec4 uNear[4], uNearShape[4], uNearTint[4], uNearLine[4], uNearLook[4], uNearShade[4], uNearMirror[4], uNearGlow[4], uNearLight[4];
uniform vec2 uNearPair[4];
uniform float uNearFade;
out vec4 outColor;

vec2 toUv(vec2 d) {
  vec2 q = d * uUnit;
  return clamp(vec2(q.x / uSize.x, 1.0 - q.y / uSize.y), vec2(0.0005), vec2(0.9995));
}
vec3 backdrop(vec2 st, float lod) {
  vec4 c = textureLod(uBack, st, max(lod - uBackSkip, 0.0));
  return c.rgb + (1.0 - c.a) * uSurface;
}
vec3 around(vec2 d, float spread) {
  vec2 st = clamp((d - uAroundBox.xy) / uAroundBox.zw, vec2(0.002), vec2(0.998));
  vec4 c = textureLod(uAround, vec2(st.x, 1.0 - st.y), log2(max(spread * uAroundScale, 1.0)));
  return c.rgb + (1.0 - c.a) * uSurface;
}
#ifdef FACE
float tabProfile(float within, float band) {
  float t = clamp(within / max(band, 1e-4), 0.0, 1.0);
  return 1.0 - sqrt(t * (2.0 - t));
}
float faceCover(float d, float px) {
  return 1.0 - smoothstep(-0.8 * px, 0.8 * px, d);
}
float faceLine(float d, float width, float px) {
  float line = 7.0 * (faceCover(d - width * 0.173, px) + faceCover(d - width * 0.827, px)) + 16.0 * faceCover(d - width * 0.5, px);
  return max(line / 30.0 - faceCover(d, px), 0.0);
}
float faceEdge(float x) {
  float a = abs(x) * 0.70710678;
  float t = 1.0 + a * (0.278393 + a * (0.230389 + a * (0.000972 + a * 0.078108)));
  float t2 = t * t;
  return 0.5 * (1.0 + sign(x) * (1.0 - 1.0 / (t2 * t2)));
}
float faceLuma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
vec3 faceFinish(vec3 seen, vec2 n, float d, float px, vec2 light, float follow) {
  if (d <= -18.0 || follow < 0.0) return seen;
  float depth = max(-d, 0.0);
  vec2 from = normalize(mix(vec2(0.0, -1.0), uLightDir, follow) + vec2(1e-4, 0.0));
  float facing = follow > 0.0 ? dot(n, from) : -n.y;
  float flank = 1.0 - abs(facing);
  float bump = depth < 7.0 ? smoothstep(0.0, 7.0, depth) : 1.0 - smoothstep(7.0, 18.0, depth);
  seen *= 1.0 - 0.019 * (max(facing, 0.0) * bump + flank * (1.0 - smoothstep(5.0, 17.0, depth)));
  float shine = abs(facing * facing * facing);
  shine *= mix(1.0, facing > 0.0 ? 2.8 : 0.6, follow);
  seen += (1.0 - seen) * light.y * shine * max(1.0 - depth / 6.0, 0.0);
  return min(seen + light.x * shine * faceLine(-d, 1.02, px) / max(faceCover(d, px), 1e-4), vec3(1.0));
}
float faceHairline(vec3 page, vec2 n, float d, float px, vec2 dark) {
  return faceLine(d, 0.85, px) * min(dark.x * mix(dark.y, 1.0, 1.0 - abs(n.y)) / max(faceLuma(page), 0.35), 0.9);
}
vec3 tabField(vec2 p, vec2 h) {
  float r = min(h.x, h.y);
  vec2 v = p - clamp(p, r - h, h - r);
  float l = length(v);
  return vec3(l > 1e-4 ? v / l : vec2(0.0, -1.0), l - r);
}
vec2 tabUv(vec2 p) {
  return toUv(uCenter + vec2(uBodyX, 0.0) + p * uCssPx * uFaceCast.w);
}
vec3 tabSeen(vec2 p, vec2 h) {
  vec3 f = tabField(p, h);
  if (f.z >= 0.0) return backdrop(tabUv(p), 0.0);
  float within = -f.z;
  float size = 2.0 * min(h.x, h.y);
  float inner = min(60.0, 0.15 * size) * uTab.x * tabProfile(within, min(0.1 * size, 20.0) * uTab.x);
  float below = 9.0 * uTab.y * tabProfile(within + inner, 36.0);
  vec3 ground = backdrop(tabUv(p + f.xy * (below * uTab.x - inner)), 0.0);
  float material = 0.2 * size * uTab.x * tabProfile(within, 0.16 * size);
  float content = 17.5 * uTab.x * tabProfile(within + material, 11.2);
  vec4 label = textureLod(uFront, tabUv((p - f.xy * (material + content)) / max(uTab.z, 1e-3)), 0.0);
  label.rgb = min(label.rgb + label.a * uTab.w * 0.62 * max(ground - 0.06, 0.0), vec3(label.a));
  return label.rgb + ground * (1.0 - label.a);
}
vec3 tabLens(vec2 p) {
  vec2 h = uHalf / (uCssPx * uFaceCast.w);
  float px = uDevicePx / (uCssPx * uFaceCast.w);
  vec3 f = tabField(p, h);
  vec2 n = f.xy;
  float depth = max(-f.z, 0.0);
  vec3 seen = tabSeen(p, h);
  if (depth < 14.0) {
    vec2 way = mat2(-0.258819, 0.965926, 0.965926, 0.258819) * n * (2.0 * min(h.x, h.y) * uTab.x / 57.0);
    vec3 w1 = tabSeen(p + way, h);
    vec3 c1 = tabSeen(p - way, h);
    vec3 w2 = tabSeen(p + 2.0 * way, h);
    vec3 c2 = tabSeen(p - 2.0 * way, h);
    vec3 w3 = tabSeen(p + 3.0 * way, h);
    vec3 c3 = tabSeen(p - 3.0 * way, h);
    vec3 parted = vec3(
      (w1.r + 2.0 * w2.r + 3.0 * w3.r) / 6.0,
      (3.0 * seen.g + 2.0 * (w1.g + c1.g) + w2.g + c2.g) / 9.0,
      (c1.b + 2.0 * c2.b + 3.0 * c3.b) / 6.0);
    seen = mix(seen, parted, (1.0 - depth / 14.0) * smoothstep(0.0, px, depth) * uTab.x);
  }
  return seen;
}
vec4 tabFace(vec2 p) {
  vec2 h = uHalf / uCssPx;
  float px = uDevicePx / uCssPx;
  vec3 f = tabField(p, h);
  vec2 n = f.xy;
  float d = f.z;
  float cover = faceCover(d, px);
  float dark = 0.0;
  if (cover < 1.0) {
    float sigma = mix(1.0, 3.0, uTab.x);
    float drop = tabField(p - vec2(0.0, 8.0), h).z;
    dark = 0.1 * uTab.x * (faceEdge((drop + 4.0) / sigma) - faceEdge(drop / sigma));
    dark += min((1.45 + 0.6 * abs(n.y)) * faceHairline(backdrop(toUv(uCenter + vec2(uBodyX, 0.0) + p * uCssPx), 0.0), n, d, px, uFaceLight.zw), 0.95) * uTab.x * (1.0 - dark);
  }
  if (cover <= 0.0) return vec4(0.0, 0.0, 0.0, dark);
  vec3 seen = tabLens(p / uFaceCast.w);
  float depth = max(-d, 0.0);
  float weight = uTab.x * (1.0 - smoothstep(0.16, 0.4, depth / min(h.x, h.y)));
  if (weight > 0.0) {
    vec3 lit = faceFinish(seen, n, d, px, uFaceLight.xy, uFaceAim);
    lit *= 1.0 - min(faceLine(-d, px * 0.9, px) / max(cover, 1e-4), 1.0) * mix(0.16, 0.07 * (1.0 - abs(n.y)), uTab.w);
    seen = mix(seen, lit, weight);
  }
  return vec4(seen * cover, cover + dark * (1.0 - cover));
}
#endif
vec3 frosted(vec2 p, float sigma) {
  float lod = max(log2(sigma * 0.8 * uUnit) - 0.5, 0.0);
  vec3 sum = vec3(0.0);
  float total = 0.0;
  for (int i = 0; i < 32; i++) {
    float f = float(i) + 0.5;
    float r = sqrt(f / 32.0) * 2.5 * sigma;
    float a = f * 2.39996323;
    float w = exp(-0.5 * r * r / (sigma * sigma));
    sum += backdrop(toUv(p + r * vec2(cos(a), sin(a))), lod) * w;
    total += w;
  }
  return sum / total;
}
vec3 bent(vec2 p, vec2 bend, float split, float lod) {
  return vec3(
    backdrop(toUv(p + bend * (1.0 + split)), lod).r,
    backdrop(toUv(p + bend), lod).g,
    backdrop(toUv(p + bend * (1.0 - split)), lod).b);
}
float roundRect(vec2 p, vec2 b, float r) {
  vec2 q = abs(p) - b + r;
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}
#ifdef FACE
vec2 squircleTurn(float s, float psi) {
  float from = 1.5707963 - 0.7853982 * s;
  if (s < 1e-3 || psi <= from) return vec2(1.0, 0.0);
  float span = 1.5707963 + atan(s) - from;
  float root = sqrt(1.0 + s * s);
  float m1 = s * root * span;
  float k1 = s * s * (-0.76417 + s * (0.00658 + s * (1.63745 - 0.77474 * s)));
  float k2 = s * s * (0.29963 + s * (-0.15395 + s * (0.60184 + 0.57503 * s)));
  float u = clamp((psi - from) / span, 0.0, 1.0);
  float v = 1.0 - u;
  float bump = u * u * v * v;
  float bumps = 2.0 * u * v * v - 2.0 * u * u * v;
  float at = 1.0 + u * u * ((3.0 - 2.0 * u) * (root - 1.0) + (u - 1.0) * m1) + k1 * bump + k2 * bump * u;
  float slope = u * (6.0 * v * (root - 1.0) + (3.0 * u - 2.0) * m1) + k1 * bumps + k2 * (bumps * u + bump);
  return vec2(at, slope / span);
}
float squircle(vec2 p, vec2 b, float r, float much) {
  r = min(r, min(b.x, b.y));
  vec2 q = abs(p) - b + r;
  float edge = max(q.x, q.y) - r;
  if (r < 1e-3) return edge;
  vec2 s = clamp(b / r - 1.0, 0.0, 0.8125 * much);
  float span = length(q);
  if (span < 1e-4 || q.y < -s.y * q.x || q.x < -s.x * q.y) return edge;
  float phi = atan(q.y, q.x);
  bool top = phi > 0.7853982;
  vec2 turn = squircleTurn(top ? s.x : s.y, top ? phi : 1.5707963 - phi);
  float slope = turn.y / turn.x;
  return max((span - r * turn.x) * inversesqrt(1.0 + slope * slope), edge);
}
#endif
float bodyRect(vec2 p, vec4 r) {
#ifdef FACE
  if (uFaceMade.y > 0.0) return squircle(p, uHalf, p.x < 0.0 ? (p.y < 0.0 ? r.x : r.w) : (p.y < 0.0 ? r.y : r.z), uFaceMade.y);
#endif
  return roundRect(p, uHalf, p.x < 0.0 ? (p.y < 0.0 ? r.x : r.w) : (p.y < 0.0 ? r.y : r.z));
}
float melt(float a, float b, float k) {
  float h = clamp(0.5 + 0.5 * (a - b) / k, 0.0, 1.0);
  return mix(a, b, h) - k * h * (1.0 - h);
}
float bodyShape(vec2 p) {
  float body = bodyRect(p - vec2(uBodyX, 0.0), uCorners);
#ifdef DROPS
  if (uDrop.y > 0.0) {
    float d = length(p - vec2(uDrop.x, 0.0)) - uDrop.y;
    float k = max(uDrop.z, 1e-3);
    float h = clamp(0.5 + 0.5 * (d - body) / k, 0.0, 1.0);
    body = mix(d, body, h) - k * h * (1.0 - h);
  }
  for (int i = 0; i < 4; i++) {
    if (float(i) >= uDropCount) break;
    body = melt(length(p - uDrops[i].xy) - uDrops[i].z, body, max(uDrops[i].w, 1e-3));
  }
#endif
  return body;
}
float blobRect(vec2 p) {
#ifdef FACE
  if (uFrameOn.y > 0.0) return squircle(p - uBlob.xy, uBlob.zw, uBlobShape.x, 1.0);
#endif
  return roundRect(p - uBlob.xy, uBlob.zw, uBlobShape.x);
}
float blobSoft(vec2 p) {
  float k = uBlobShape.y;
  if (uBlobNeck.y > 0.0) {
    float n = (p.x - uBlobNeck.x) / uBlobNeck.y;
    k *= exp(0.2 - sqrt(n * n + 0.04));
  }
  if (uBlobFade.x > 0.0) {
    float back = smoothstep(-uHalf.y, -uHalf.y + 2.0 * uHalf.y * max(uBlobFade.y, 0.01), p.y * sign(uBlob.y));
    k *= mix(1.0, back, uBlobFade.x);
  }
  return max(k, 1e-3);
}
float selfShape(vec2 p) {
  float s = bodyShape(p);
#ifdef BLOB
  if (uBlobShape.y <= 0.0) return s;
  return melt(blobRect(p), s, blobSoft(p));
#else
  return s;
#endif
}
float nearBox(int i, vec2 p) {
  return roundRect(p - uNear[i].xy, uNear[i].zw, uNearShape[i].x);
}
float shape(vec2 p) {
  float s = selfShape(p);
#if defined(NEAR) || defined(BLOB)
  for (int i = 0; i < 4; i++) {
    if (float(i) >= uNearCount) break;
    s = melt(nearBox(i, p), s, max(uNearShape[i].z, 1e-3));
  }
#else
  if (uNever > 0.0) s = min(s, length(p) - uNever);
#endif
  return s;
}
float caster(vec2 p) {
  return uBlobShape.y > 0.0 && uBlobLine.z > 0.5 ? bodyShape(p) : shape(p);
}
float field(vec2 p) {
  float f = bodyRect(p - vec2(uBodyX, 0.0), uFieldCorners);
#ifdef BLOB
  if (uBlobShape.y > 0.0) f = melt(blobRect(p), f, blobSoft(p));
#endif
#ifdef NEAR
  for (int i = 0; i < 4; i++) {
    if (float(i) >= uNearCount) break;
    f = melt(roundRect(p - uNear[i].xy, uNear[i].zw, uNearShape[i].y), f, max(uNearShape[i].z, 1e-3));
  }
#endif
  return f;
}
float dim(float k) { return pow(clamp(k, 0.0, 1.0), 1.0 / 2.2); }
vec3 dim(vec3 k) { return pow(clamp(k, 0.0, 1.0), vec3(1.0 / 2.2)); }
float height(vec2 p, float bevel) {
  float t = pow(clamp(-shape(p) / bevel, 0.0, 1.0), 1.0 / 1.4);
  return sqrt(1.0 - (1.0 - t) * (1.0 - t));
}
float radialRatio(float d) {
  return clamp(1.0 - abs(d) / (min(uHalf.x, uHalf.y) * uEdgeBand / 0.35), 0.0, 1.0);
}
vec2 radialBend(vec2 q, float d) {
  vec2 c = q - vec2(uBodyX, 0.0);
  float k = pow(radialRatio(d), uBendCurve) * smoothstep(1.5 * uCssPx, -0.5 * uCssPx, d);
  return -c / max(length(c), 1e-4) * k * uRadial;
}
vec3 frostedRadial(vec2 q, float dq, float sigma) {
  float lod = max(log2(sigma * 0.8 * uUnit) - 0.5, 0.0);
  vec3 sum = vec3(0.0);
  float total = 0.0;
  for (int i = 0; i < 32; i++) {
    float f = float(i) + 0.5;
    float r = sqrt(f / 32.0) * 2.5 * sigma;
    float a = f * 2.39996323;
    vec2 t = q + r * vec2(cos(a), sin(a));
    float dt = shape(t);
    float w = exp(-0.5 * r * r / (sigma * sigma)) * step(dt, 0.0);
    sum += backdrop(toUv(uCenter + t + radialBend(t, dt)), lod) * w;
    total += w;
  }
  return total > 1e-4 ? sum / total : backdrop(toUv(uCenter + q + radialBend(q, dq)), lod);
}
float frostDeep(float d) {
  if (uFrostPass.x < 1.5) return 0.0;
  float band = 4.0 * uFrostPass.y * uDevicePx;
  return 1.0 - smoothstep(-band, -0.5 * band, d);
}
vec3 frostPicture() {
  return texture(uFrostPic, (gl_FragCoord.xy - uAt) * uFrostPass.zw).rgb;
}

#ifdef FACE
vec4 spelled(float x) {
  highp uint bits = floatBitsToUint(x);
  return vec4(uvec4(bits, bits >> 8, bits >> 16, bits >> 24) & 255u) / 255.0;
}
float kept(int colour) {
  highp uvec4 b = uvec4(texelFetch(uKeptPic, ivec3(ivec2(gl_FragCoord.xy - uAt - uKept.yz), colour), 0) * 255.0 + 0.5);
  return uintBitsToFloat(b.x | b.y << 8 | b.z << 16 | b.w << 24);
}
vec3 faceFrost(vec2 p, float sigma) {
  float lod = max(log2(sigma * 0.8 * uUnit) - 0.5, 0.0);
  vec3 sum = vec3(0.0);
  float total = 0.0;
  for (int i = 0; i < 32; i++) {
    float f = float(i) + 0.5;
    float r = sqrt(f / 32.0) * 2.5 * sigma;
    float a = f * 2.39996323;
    float w = exp(-0.5 * r * r / (sigma * sigma));
    sum += pow(max(backdrop(toUv(p + r * vec2(cos(a), sin(a))), lod), vec3(0.0)), vec3(uFaceBend.w)) * w;
    total += w;
  }
  return pow(sum / total, vec3(1.0 / uFaceBend.w));
}
vec3 faceGlass(vec3 frost, vec2 local, vec2 n, float d) {
  float px = uDevicePx / uCssPx;
  float dist = d / uCssPx;
  float within = max(-dist, 0.0);
  float halfMin = min(uHalf.x, uHalf.y) / uCssPx;
  float luma = faceLuma(frost);
  float most = max(max(frost.r, frost.g), frost.b);
  float chroma = most - min(min(frost.r, frost.g), frost.b);
  float saturation = uFace.w * (1.0 - 0.38 * smoothstep(0.12, 0.72, chroma));
  vec3 seen = uFace.x > 0.0 ? clamp(vec3(uFace.x + luma * (uFace.y - uFace.z * luma)) + (frost - luma) * saturation, 0.0, 1.0) : frost;
  if (within < 1.0 && uFace.x > 0.0) {
    float outer = max(16.0, halfMin * 0.5) * tabProfile(within, max(16.0, halfMin * 0.4));
    seen = mix(seen, faceFrost(uCenter + local + n * outer * uCssPx, uFaceMore.y), 0.6 * (1.0 - within));
  }
  if (uFaceTint.a > 0.0) seen = mix(seen, clamp(uFaceTint.rgb * (0.75 + 0.5 * faceLuma(seen)), 0.0, 1.0), uFaceTint.a);
  vec3 lit = faceFinish(seen, n, dist, px, uFaceLight.xy, uFaceAim);
  bool crisp = uFaceMore.y <= 0.0;
  float reach = min(crisp ? 5.0 : 12.0, 0.6 * halfMin);
  if (within < reach && uFaceAim >= 0.0) {
    float wash = 1.0 - within / reach;
    vec2 edge = uCenter + local - n * d;
    vec2 ray = n * 60.0 * uCssPx;
    float soft = uFaceMore.y * 1.6;
    vec3 nearby;
    if (crisp) {
      vec2 side = vec2(-ray.y, ray.x) * 0.1;
      nearby = 0.24 * around(edge + ray * 0.24 - side, 0.0) + 0.22 * around(edge + ray * 0.4 + side, 0.0) + 0.2 * around(edge + ray * 0.57, 0.0) + 0.18 * around(edge + ray * 0.76 - side, 0.0) + 0.16 * around(edge + ray * 0.98 + side, 0.0);
    } else {
      vec3 far = around(edge + ray, soft);
      nearby = max(0.42 * around(edge + ray * 0.33, soft) + 0.34 * around(edge + ray * 0.66, soft) + 0.24 * far, 0.62 * far);
    }
    float hue = max(max(nearby.r, nearby.g), nearby.b) - min(min(nearby.r, nearby.g), nearby.b);
    if (hue > 0.008) {
      vec3 delta = max(nearby - around(edge, soft), vec3(0.0));
      float peak = max(max(delta.r, delta.g), delta.b);
      if (peak > 0.0) {
        float bevel = faceLine(-dist, 1.2, px) / max(faceCover(dist, px), 1e-4);
        vec2 off = (local - n * d - vec2(uBodyX, 0.0)) / uHalf;
        float glint = 1.0 - smoothstep(0.0, 0.75, abs(dot(off, vec2(-n.y, n.x))));
        lit += (1.0 - lit) * delta * (crisp ? 0.55 : inversesqrt(0.05 + peak)) * smoothstep(0.008, 0.075, hue) * (0.3 * wash * wash + (0.66 + 0.2 * glint) * bevel);
      }
    }
  }
  return lit;
}
#endif
void main() {
  bool pre = uFrostPass.x > 0.5 && uFrostPass.x < 1.5;
  vec2 fc = gl_FragCoord.xy - uAt;
  if (pre) fc *= uFrostPass.y;
  float frostReach = pre ? 1.0 + 2.0 * uFrostPass.y * uDevicePx : 1.0;
  vec2 px = vec2(fc.x, uSize.y - fc.y);
  vec2 local = px / uUnit - uCenter;
  float dist = shape(local);
#ifdef FACE
  bool faced = uFaceBend.x > 0.0;
  bool blends = faced && uFaceMore.x < 1.0;
  if (faced && uTab.x > 0.0) {
    outColor = pre ? vec4(0.0) : tabFace((local - vec2(uBodyX, 0.0)) / uCssPx);
    return;
  }
#endif

  float side = -1.0;
  float share = 1.0;
  float mine = dist;
  float nearTotal = 1.0;
  float nearT[4] = float[4](0.0, 0.0, 0.0, 0.0);
  float nearD[4] = float[4](0.0, 0.0, 0.0, 0.0);
  float scale = 1.0;
  float bevel = uBevel;
  float refract = uRefract;
  float blurShift = uBlurShift;
  float shadowAmount = uShadow;
  float shadowSoft = uShadowSoft;
  float shadowOffset = uShadowOffset;
  float ny = local.y / uHalf.y;
  float nx = (local.x - uBodyX) / uHalf.x;
  float ly = local.y;
  vec2 lightDir = uLightDir;
  vec3 lineColor = uBorder;
  float lineAlpha = step(1e-4, uBorderWidth) * uBorderAlpha;
  float lineWidth = uBorderWidth;
  vec3 mirrorShape = vec3(uMirror.z, uReach, uSoft);
  float glowNear = 0.0;
  float lightNear = 0.0;
  float ownLight = 1.0;
  if (uNearCount > 0.0) {
    mine = selfShape(local);
    float nearest = 1e9;
    float sumScale = 1.0;
    float sumBevel = uBevel;
    float sumRefract = uRefract;
    vec3 sumShadow = vec3(uShadow, uShadowSoft, uShadowOffset);
    vec3 sumPlace = vec3(ny, nx, ly);
    vec2 sumDir = uLightDir;
    vec3 sumLine = uBorder * lineAlpha;
    float sumAlpha = lineAlpha;
    float sumWidth = uBorderWidth * lineAlpha;
    vec3 sumMirror = mirrorShape;
    float apartAll = 0.0;
    float glowJoined = 0.0;
    float lightJoined = 0.0;
    for (int i = 0; i < 4; i++) {
      if (float(i) >= uNearCount) break;
      float d = nearBox(i, local);
      nearD[i] = d;
      nearest = min(nearest, d);
      float t = clamp(0.5 + (mine - d) / max(uNearShape[i].z, 1e-3), 0.0, 1.0);
      nearT[i] = t;
      float r = t / max(1.0 - t, 1e-4);
      nearTotal += r;
      vec4 n = uNear[i];
      sumScale += r * uNearShade[i].w;
      sumBevel += r * uNearShape[i].w;
      sumRefract += r * uNearLook[i].x;
      sumShadow += r * uNearShade[i].xyz;
      sumPlace += r * vec3((local.y - n.y) / n.w, (local.x - n.x) / n.z, local.y - n.y);
      sumDir += r * vec2(cos(uNearLook[i].w), sin(uNearLook[i].w));
      float a = uNearLine[i].w;
      sumLine += r * a * uNearLine[i].rgb;
      sumAlpha += r * a;
      sumWidth += r * a * uNearLook[i].z;
      sumMirror += r * uNearMirror[i].xyz;
      float join = uNearPair[i].y * exp(-max(d - mine, 0.0) / max(uHalf.y * uNearFade, 0.5));
      float apart = r * (1.0 - join);
      apartAll += apart;
      vec2 gd = (local - uNearGlow[i].xy) / max(uNearGlow[i].z, 1.0);
      float glow = uNearGlow[i].w * exp(-dot(gd, gd));
      float light = uNearLight[i].w * max(1.0 - length(local - uNearLight[i].xy) / max(uNearLight[i].z, 1e-3), 0.0);
      glowNear += apart * glow;
      lightNear += apart * light;
      glowJoined += join * glow;
      lightJoined += join * light;
    }
    side = mine - nearest;
    share = clamp(0.5 - side / (4.0 * uDevicePx), 0.0, 1.0);
    scale = sumScale / nearTotal;
    bevel = sumBevel / nearTotal;
    refract = sumRefract / nearTotal;
    blurShift = uBlurShift + log2(max(scale, 1e-3));
    shadowAmount = sumShadow.x / nearTotal;
    shadowSoft = sumShadow.y / nearTotal;
    shadowOffset = sumShadow.z / nearTotal;
    ny = sumPlace.x / nearTotal;
    nx = sumPlace.y / nearTotal;
    ly = sumPlace.z / nearTotal;
    if (dot(sumDir, sumDir) > 1e-6) lightDir = normalize(sumDir);
    lineAlpha = sumAlpha / nearTotal;
    if (sumAlpha > 1e-4) {
      lineColor = sumLine / sumAlpha;
      lineWidth = sumWidth / sumAlpha;
    }
    mirrorShape = sumMirror / nearTotal;
    glowNear = glowNear / nearTotal + glowJoined;
    lightNear = lightNear / nearTotal + lightJoined;
    ownLight = 1.0 - apartAll / nearTotal;
  }

  float aa = max(fwidth(dist), 1e-4);
#ifdef FACE
  if (faced && !blends) aa = 0.8 * uDevicePx;
#endif
  float mask = 1.0 - smoothstep(-aa, aa, dist);
  float cover = 1.0;
#ifdef NEAR
  if (uNearCount > 0.0) {
    float fade = 4.0 * uCssPx;
    for (int i = 0; i < 4; i++) {
      if (float(i) >= uNearCount) break;
      float s = mine - nearD[i];
      if (uNearPair[i].x > 0.5) cover *= step(s, fade + 2.0 * uDevicePx);
      else cover *= smoothstep(fade, -fade, s);
    }
  }
#else
  if (uNever > 0.0) cover *= uNever;
#endif
  bool bare = !pre && mask * cover < 1.0;

  float border = min(min(px.x - uRoom.x, px.y - uRoom.y), min(uSize.x - px.x - uRoom.x, uSize.y - px.y));
  float stacked = 0.0;
#ifdef NEAR
  if (bare && uNearCount > 0.0) {
    for (int i = 0; i < 4; i++) {
      if (float(i) >= uNearCount) break;
      vec4 n = uNear[i];
      float gapX = abs(n.x - uBodyX) - uHalf.x - n.z;
      float gapY = abs(n.y) - uHalf.y - n.w;
      stacked = max(stacked, smoothstep(0.0, 1.0, (gapY - gapX) / max(min(uHalf.y, n.w), 1e-3)));
    }
  }
#endif
  float sh = 0.0;
  bool shaded = bare && (uShadow > 0.0 || uNearCount > 0.0);
#ifdef FACE
  if (faced && !blends) shaded = false;
#endif
  if (shaded) {
    float vFade = smoothstep(-0.1, 0.9, ny) * 0.92 + 0.08;
    float outside = mix(smoothstep(-4.0 * scale, 14.0 * scale, dist), 1.0, uShadowFlush);
    float near = 1.0 - smoothstep(-6.0 * scale, shadowSoft, caster(local - vec2(0.0, shadowOffset)));
    float far = 1.0 - smoothstep(-10.0 * scale, shadowSoft * 1.5, caster(local - vec2(0.0, shadowOffset * 1.6)));
    sh = clamp((near + far) * shadowAmount * vFade * outside, 0.0, 0.85) * smoothstep(0.0, 14.0, border);
    if (stacked > 0.0) {
      bool alone = uBlobShape.y > 0.0 && uBlobLine.z > 0.5;
      vec2 nearAt = local - vec2(0.0, uShadowOffset);
      vec2 farAt = local - vec2(0.0, uShadowOffset * 1.6);
      float ownNear = 1.0 - smoothstep(-6.0, uShadowSoft, alone ? bodyShape(nearAt) : selfShape(nearAt));
      float ownFar = 1.0 - smoothstep(-10.0, uShadowSoft * 1.5, alone ? bodyShape(farAt) : selfShape(farAt));
      float ownFade = smoothstep(-0.1, 0.9, local.y / uHalf.y) * 0.92 + 0.08;
      float ownOutside = mix(smoothstep(-4.0, 14.0, mine), 1.0, uShadowFlush);
      float own = clamp((ownNear + ownFar) * uShadow * ownFade * ownOutside, 0.0, 0.85) * smoothstep(0.0, 14.0, border);
      sh = mix(sh, own, stacked);
    }
  }
  vec4 outsideCol = vec4(0.0, 0.0, 0.0, 1.0 - dim(1.0 - sh));
#ifdef FACE
  if (faced && bare) {
    float shade = uFaceCast.z * (1.0 - faceEdge(caster(local - vec2(0.0, uFaceCast.x * uCssPx)) / (uFaceCast.y * uCssPx)));
    float d = dist / uCssPx;
    if (d < 2.5 && uFaceLight.z > 0.0) {
      float e = 0.5 * uCssPx;
      vec2 n = normalize(vec2(shape(local + vec2(e, 0.0)) - dist, shape(local + vec2(0.0, e)) - dist) + 1e-6);
      shade += (1.0 - shade) * faceHairline(backdrop(toUv(uCenter + local), 0.0), n, d, uDevicePx / uCssPx, uFaceLight.zw);
    }
    outsideCol = mix(outsideCol, vec4(0.0, 0.0, 0.0, shade), uFaceMore.x);
  }
  float frameHere = uFrameOn.y > 0.0 ? max(uFrameOn.x, uBlobShape.y > 0.0 ? smoothstep(-2.0, 8.0, bodyRect(local - vec2(uBodyX, 0.0), uCorners)) : 0.0) : 0.0;
  vec2 frameOut = vec2(0.0, -1.0);
#ifdef FRAME
  if (frameHere > 0.0 && dist > -18.0 * uCssPx && dist < 2.5 * uCssPx) {
    float e = 0.5 * uCssPx;
    frameOut = normalize(vec2(shape(local + vec2(e, 0.0)) - shape(local - vec2(e, 0.0)), shape(local + vec2(0.0, e)) - shape(local - vec2(0.0, e))) + 1e-6);
    float line = frameHere * faceHairline(backdrop(toUv(uCenter + local), 0.0), frameOut, dist / uCssPx, uDevicePx / uCssPx, uFrame.zw);
    outsideCol = vec4(0.0, 0.0, 0.0, line) + outsideCol * (1.0 - line);
  }
#endif
#endif

  float glowAt = 0.0;
  if (uGlow.w > 0.0) {
    vec2 gd = (local - uGlow.xy) / max(uGlow.z, 1.0);
    glowAt = uGlow.w * exp(-dot(gd, gd));
    if (uGlowHalo.x > 0.5) {
      float edgeDist = uGlowHalo.x > 1.5 ? roundRect(local - uBlob.xy, uBlob.zw, uBlobShape.x) : bodyRect(local - vec2(uBodyX, 0.0), uCorners);
      float halo = glowAt * uGlowHalo.y * exp(-max(edgeDist, 0.0) / 28.0) * smoothstep(0.0, 14.0, border);
      float pageL = max(dot(uSurface, vec3(0.2126, 0.7152, 0.0722)), 1e-4);
      float pageMax = max(max(uSurface.r, uSurface.g), uSurface.b);
      float cover = clamp((pow(pageL, 1.0 / (1.0 + halo)) / pageL - 1.0) * pageMax / max(1.0 - pageMax, 1e-3), 0.0, 1.0);
      outsideCol = vec4(uSurface / max(pageMax, 1e-3) * cover, cover + outsideCol.a * (1.0 - cover));
    }
  }

  if (uNearCount > 0.0) {
    outsideCol *= stacked > 0.0 ? mix(share, 1.0, stacked) : share;
    if (cover <= 0.0 && !pre) {
      outColor = outsideCol * (1.0 - mask);
      return;
    }
  }
  if (mask <= 0.0 && !pre) {
    outColor = outsideCol;
    return;
  }

#ifdef FACE
  vec3 faceBody = vec3(0.0);
  float faceShare = blends ? uFaceMore.x * (uBlobShape.y > 0.0 ? 1.0 - smoothstep(-2.0, uFaceMore.z, bodyRect(local - vec2(uBodyX, 0.0), uCorners)) : 1.0) : 1.0;
  if (faced && faceShare > 0.0 && !(pre && blends)) {
    float e = 0.5 * uCssPx;
    vec2 n = normalize(vec2(shape(local + vec2(e, 0.0)) - shape(local - vec2(e, 0.0)), shape(local + vec2(0.0, e)) - shape(local - vec2(0.0, e))) + 1e-6);
    float halfMin = min(uHalf.x, uHalf.y);
    float pull = halfMin * uFaceBend.y * tabProfile(max(-dist, 0.0), clamp(uFaceBend.x * uCssPx, uCssPx, halfMin));
    float deep = pre || blends ? 0.0 : frostDeep(dist);
    vec3 frost = deep > 0.0 ? frostPicture() : vec3(0.0);
    if (uKept.x > 3.5) frost = vec3(kept(0), kept(1), kept(2));
    else if (deep < 1.0) {
      vec2 at = uCenter + local;
      vec3 here = uFaceMore.y > 0.0 ? faceFrost(at - n * pull, uFaceMore.y) : backdrop(toUv(at - n * pull), 0.0);
      float parted = uFaceMade.x * pull / max(halfMin * uFaceBend.y, 1e-3);
      if (parted > 0.001) {
        vec2 red = at - n * pull * (1.0 - parted);
        vec2 blue = at - n * pull * (1.0 + parted);
        here.r = uFaceMore.y > 0.0 ? faceFrost(red, uFaceMore.y).r : backdrop(toUv(red), 0.0).r;
        here.b = uFaceMore.y > 0.0 ? faceFrost(blue, uFaceMore.y).b : backdrop(toUv(blue), 0.0).b;
      }
      frost = mix(here, frost, deep);
    }
    if (pre) {
      outColor = vec4(frost, 1.0);
      return;
    }
    if (uKept.x > 0.5 && uKept.x < 3.5) {
      outColor = spelled(uKept.x < 1.5 ? frost.r : uKept.x < 2.5 ? frost.g : frost.b);
      return;
    }
    vec3 face = faceGlass(frost * (1.0 - uFaceBend.z), local, n, dist);
    faceBody = face;
    if (uFaceAim >= 0.0) {
      float glow = glowAt;
      if (uNearCount > 0.0) glow = glow * ownLight + glowNear;
      float faceL = max(faceLuma(face), 1e-4);
      face *= pow(faceL, 1.0 / (1.0 + glow)) / faceL;
      float white = uLight.w > 0.0 ? uLight.w * max(1.0 - length(local - uLight.xy) / max(uLight.z, 1e-3), 0.0) : 0.0;
      if (uNearCount > 0.0) white = white * ownLight + lightNear;
      face = mix(face, vec3(1.0), min(white, 1.0));
#ifdef LIT
      if (!blends) {
        outColor = mix(outsideCol, vec4(clamp(face, 0.0, 1.0), 1.0), mask * cover);
        return;
      }
      faceBody = face;
#else
      outColor = mix(outsideCol, vec4(clamp(face, 0.0, 1.0), 1.0), mask * cover);
      return;
#endif
    }
  }
#endif

#ifdef LIT
  float lit = 1.0;
  if (uBlobShape.y > 0.0) lit = 1.0 - smoothstep(-2.0, 8.0, bodyRect(local - vec2(uBodyX, 0.0), uCorners));
  float own = (1.0 - lit) * uBlobLine.z;
  float frostCover = mix(uFrost, uBlobMat.x, own);
  float frostBlur = mix(uFrostBlur, uBlobMat.y, own);
  float bendCurve = mix(uBendCurve, uBlobMat.z, own);
  float edgeBand = mix(uEdgeBand, uBlobMat.w, own);

  float e = 1.25 * scale;
  float h = height(local, bevel);
  vec2 grad = vec2(height(local + vec2(e, 0.0), bevel) - h, height(local + vec2(0.0, e), bevel) - h) / e;
  vec3 normal = normalize(vec3(-grad * 42.0 * scale, 1.0));
  float depth = clamp(1.0 - h, 0.0, 1.0);
  float edge = 1.0 - smoothstep(0.0, bevel * edgeBand, -dist);
  vec2 dir = normalize(vec2(shape(local + vec2(e, 0.0)) - dist, shape(local + vec2(0.0, e)) - dist) + 1e-6);

  vec3 glass;
#ifdef FACE
  if (faced && !blends) {
    glass = faceBody;
  } else if (uTab.x > 0.0) {
    glass = tabLens((local - vec2(uBodyX, 0.0)) / (uCssPx * uFaceCast.w));
  } else
#endif
  if (uTextured > 0.5 && uBezel.x > 0.0) {
    float fd = field(local);
    vec2 way = normalize(vec2(field(local + vec2(e, 0.0)) - fd, field(local + vec2(0.0, e)) - fd) + 1e-6);
    float x = clamp(-dist / uBezel.x, 0.0, 1.0);
    float pull = uBezel.y * (1.0 - sqrt((2.0 - x) * x));
    vec2 middle = uCenter + vec2(uBodyX, 0.0);
    vec2 base = middle + (local - vec2(uBodyX, 0.0)) / uBezel.z - way * pull;
    vec2 spread = way * pull * uBezel.w;
    bool split = dot(spread, spread) * uUnit * uUnit >= 0.04;
    if (frostBlur > 0.0 && dist < frostReach) {
      float deep = frostDeep(dist);
      vec3 frost = deep > 0.0 ? frostPicture() : vec3(0.0);
      if (deep < 1.0) {
        vec3 here = split
          ? vec3(frosted(base + spread * 0.7778, frostBlur).r, frosted(base, frostBlur).g, frosted(base - spread * 0.7778, frostBlur).b)
          : frosted(base, frostBlur);
        frost = mix(here, frost, deep);
      }
      if (pre) {
        outColor = vec4(frost, 1.0);
        return;
      }
      glass = frost;
    } else if (split) {
      float wide = max(log2(max(length(spread) * uUnit / 3.0, 1.0)), 0.0);
      vec3 a = backdrop(toUv(base + spread), wide);
      vec3 b = backdrop(toUv(base + spread * 0.6667), wide);
      vec3 c = backdrop(toUv(base + spread * 0.3333), wide);
      vec3 d = backdrop(toUv(base), wide);
      vec3 f = backdrop(toUv(base - spread * 0.3333), wide);
      vec3 g = backdrop(toUv(base - spread * 0.6667), wide);
      vec3 k = backdrop(toUv(base - spread), wide);
      glass = vec3(
        (a.r + b.r * 0.6667 + c.r * 0.3333) * 0.5,
        (b.g * 0.3333 + c.g * 0.6667 + d.g + f.g * 0.6667 + g.g * 0.3333) / 3.0,
        (f.b * 0.3333 + g.b * 0.6667 + k.b) * 0.5);
    } else {
      glass = backdrop(toUv(base), 0.0);
    }
    if (uSaturation != 1.0) glass = max(mix(vec3(dot(glass, vec3(0.2126, 0.7152, 0.0722))), glass, uSaturation), 0.0);
  } else if (uTextured > 0.5 && (uRadial.x > 0.0 || uRadial.y > 0.0)) {
    float ratio = radialRatio(dist);
    float sharpLod = max(uBlurShift, 0.0);
    if (uFrostBlur > 0.0 && dist < frostReach) {
      float deep = frostDeep(dist);
      vec3 frost = deep > 0.0 ? frostPicture() : vec3(0.0);
      if (deep < 1.0) frost = mix(frostedRadial(local, dist, uFrostBlur * mix(1.0, uFrostEdge, pow(ratio, 1.3))), frost, deep);
      if (pre) {
        outColor = vec4(frost, 1.0);
        return;
      }
      glass = uFrostMix < 1.0 ? mix(bent(uCenter + local, radialBend(local, dist), uDisp * 0.35, sharpLod), frost, uFrostMix) : frost;
    } else {
      glass = bent(uCenter + local, radialBend(local, dist), uDisp * 0.35, sharpLod);
    }
    if (uSaturation != 1.0) glass = max(mix(vec3(dot(glass, vec3(0.2126, 0.7152, 0.0722))), glass, uSaturation), 0.0);
  } else if (uTextured > 0.5) {
    float bendEdge = edge;
    vec2 bendDir = dir;
    if (uBand > 0.0) {
      float fd = field(local);
      bendDir = normalize(vec2(field(local + vec2(e, 0.0)) - fd, field(local + vec2(0.0, e)) - fd) + 1e-6);
      bendEdge = 1.0 - smoothstep(0.0, uBand, -fd);
    }
    vec2 magnified = local / (uMag * h + 1.0);
    vec2 bend = -bendDir * refract * pow(bendEdge, bendCurve);
    float split = uDisp * 0.35 * (1.0 - own);
    float lod = max(mix(uBlurCenter, uBlurEdge, pow(bendEdge, 1.3)) + blurShift, 0.0);
    vec2 at = uCenter + magnified;
    if (frostBlur > 0.0 && dist < frostReach) {
      float deep = frostDeep(dist);
      vec3 frost = deep > 0.0 ? frostPicture() : vec3(0.0);
      if (deep < 1.0) frost = mix(frosted(at + bend, frostBlur * mix(1.0, uFrostEdge, pow(bendEdge, 1.3))), frost, deep);
      if (pre) {
        outColor = vec4(frost, 1.0);
        return;
      }
      glass = uFrostMix < 1.0 ? mix(bent(at, bend, split, lod), frost, uFrostMix) : frost;
    } else {
      glass = bent(at, bend, split, lod);
    }
    float vivid = mix(uSaturation, uBlobLook.w, own);
    if (vivid != 1.0) glass = max(mix(vec3(dot(glass, vec3(0.2126, 0.7152, 0.0722))), glass, vivid), 0.0);
  } else {
    glass = mix(uSurface, uColor, 1.0 - edge * uEdgeClear);
  }

  if (pre) {
    outColor = vec4(0.0);
    return;
  }

  float top = ((1.0 - smoothstep(-0.05, 0.75, ny)) * (1.0 - nx * 0.12) * uTopRefl * 0.6 + uTopBase) * lit;
  vec3 topDim = dim(1.0 - vec3(1.0, 1.0, 0.72) * top);
  glass *= topDim;
  vec3 seenThrough = glass;

  glass = mix(glass, mix(uColor, uBlobLook.rgb, own), frostCover * step(0.5, uTextured));
#ifdef FACE
  if (blends && uFaceAim < 0.0) glass = mix(glass, faceBody, faceShare);
#endif
  float mirrorShare = 1.0;
#ifdef NEAR
  if (uNearCount > 0.0) {
    vec3 sumLook = glass;
    float sumW = 1.0;
    float sumMirrors = 1.0;
    for (int i = 0; i < 4; i++) {
      if (float(i) >= uNearCount) break;
      bool clearNear = uNearLook[i].y > 0.5;
      float t = clearNear == (uTextured > 0.5) ? nearT[i] : (clearNear ? 0.0 : min(1.0, 2.0 * nearT[i]));
      float w = t / max(1.0 - t, 1e-4);
      vec3 look = clearNear ? mix(seenThrough, uNearTint[i].rgb, uNearTint[i].a) : mix(uSurface, uNearTint[i].rgb, 1.0 - edge * uEdgeClear) * topDim;
      sumLook += w * look;
      sumW += w;
      sumMirrors += w * uNearMirror[i].w;
    }
    glass = sumLook / sumW;
    mirrorShare = sumMirrors / sumW;
    for (int i = 0; i < 4; i++) {
      if (float(i) >= uNearCount) break;
      mirrorShare *= 1.0 - 4.0 * nearT[i] * (1.0 - nearT[i]);
    }
  }
#endif

  float up = clamp(-dir.y, 0.0, 1.0);
  float right = clamp(dir.x, 0.0, 1.0);
  float left = clamp(-dir.x, 0.0, 1.0);
  float down = clamp(dir.y, 0.0, 1.0);
  float inner = uInner * lit;
  float innerBand = smoothstep(bevel * -0.19, bevel * -0.024, dist);
  glass *= dim(1.0 - innerBand * (up + left * 0.6 + right * 0.3 + down * 0.15) * inner * 2.2);
  float deepBand = smoothstep(bevel * -0.73, bevel * -0.13, dist);
  glass *= dim(1.0 - deepBand * left * inner * 2.0);
  float hx = (dist + bevel * 0.45) / (bevel * 0.26);
  float ring = exp(-hx * hx);
  glass *= dim(1.0 - ring * (right * 0.9 + up * 0.5 + left * 0.4 + down * 0.3) * inner * 1.5);

  float fresnel = pow(clamp(1.0 - normal.z, 0.0, 1.0), 6.0);
  float rimW = max(uDevicePx * 1.1, scale) * uRimWidth;
  float rimLine = 1.0 - smoothstep(0.0, rimW * 1.6, abs(dist + rimW * 1.8));
  float fall = exp(-(ly / (30.0 * scale)) * (ly / (30.0 * scale)));
  float studio = right * right * fall * 0.9 + down * down * 0.2 + left * left * 0.55;
  float lightCos = dot(dir, lightDir);
  float facing = clamp(lightCos, 0.0, 1.0);
  float away = clamp(-lightCos, 0.0, 1.0);
  float aimed = facing * facing * 0.9 + away * away * 0.55;
  float lean = uLightMix * 0.4;
  float rimDir = mix(studio, aimed, lean);
  float front = mix(right, facing, lean);
  float back = mix(left, away, lean);
  float into = clamp(-dist / mirrorShape.x, 0.0, 1.0);
  float look = mirrorShape.y * (1.0 - into);
  vec2 rimAt = uCenter + local - dir * dist;
  vec2 across = vec2(-dir.y, dir.x) * mirrorShape.z * 0.7;
  bool mirrors = uMirror.x + uMirror.y > 0.0 && into < 1.0;
  float inside = min(uHalf.x, uHalf.y);
  vec3 seen = vec3(0.0);
  vec3 under = mirrors ? vec3(0.0) : uSurface;
  for (int i = 0; i < 3; i++) {
    float ahead = look * (0.4 + 0.3 * float(i));
    vec2 at = rimAt + dir * ahead;
    seen += (around(at, mirrorShape.z) * 0.4 + around(at + across, mirrorShape.z) * 0.3 + around(at - across, mirrorShape.z) * 0.3) * uSeen[i];
    if (mirrors) {
      vec2 below = rimAt - dir * min(ahead, inside);
      under += (around(below, mirrorShape.z) * 0.4 + around(below + across, mirrorShape.z) * 0.3 + around(below - across, mirrorShape.z) * 0.3) * uSeen[i];
    }
  }
  vec3 lies = abs(under - uSurface);
  under = mix(uSurface, under, smoothstep(uUnder.x, uUnder.y, max(max(lies.r, lies.g), lies.b)));
  float seenMax = max(max(seen.r, seen.g), seen.b);
  vec3 bounce = mix(vec3(1.0), seen / max(seenMax, 1e-3), smoothstep(0.08, 0.5, seenMax) * uBounce.y);
  vec3 rimCol = mix(vec3(1.0), bounce, down * 0.6);
  rimCol = mix(rimCol, bounce * uBounce.x, back * 0.85);
  glass += rimCol * (rimLine * rimDir * uRim + fresnel * front * uFresnel * step(0.001, uRim)) * lit;

  vec3 differs = (seen - under) * uSeen.w;
  float much = max(max(abs(differs.r), abs(differs.g)), abs(differs.b));
  vec3 hue = differs / max(much, 1e-4);
  much = min(much, 1.0);
  float band = pow(1.0 - into, uFall) * uMirror.y * smoothstep(0.0, rimW * 1.8, -dist);
  float mirror = min(lit * max(rimLine * uMirror.x, band), 1.0) * much * mirrorShare;
  glass *= 1.0 - max(-hue, 0.0) * mirror * uMirror.w;
  glass += max(clamp(under + hue, 0.0, 1.0) - glass, 0.0) * mirror;

  float glassL = max(dot(glass, vec3(0.2126, 0.7152, 0.0722)), 1e-4);
  float glowHere = glowAt * mix(uGlowBlob, 1.0, lit);
  if (uNearCount > 0.0) glowHere = glowHere * ownLight + glowNear;
  glass *= pow(glassL, 1.0 / (1.0 + glowHere)) / glassL;

  float white = uLight.w > 0.0 ? uLight.w * max(1.0 - length(local - uLight.xy) / max(uLight.z, 1e-3), 0.0) : 0.0;
  if (uNearCount > 0.0) white = white * ownLight + lightNear;
  if (white > 0.0) glass = mix(glass, vec3(1.0), min(white, 1.0));

  glass += vec3(1.0, 0.92, 0.86) * smoothstep(0.72, 0.98, depth) * down * uCaustic * lit;

  glass = mix(glass, lineColor, smoothstep(-lineWidth - aa, -lineWidth + aa, dist) * lineAlpha);
  if (uOutlineWidth > 0.0) glass = mix(glass, uOutline.rgb, smoothstep(-uOutlineWidth - aa, -uOutlineWidth + aa, dist) * uOutline.a);
  if (uBezelShine > 0.0) {
    float toLight = abs(dir.x + dir.y);
    float along = max(-dist, 0.0) / (1.22 * uCssPx * sqrt(max(1.0, toLight)));
    if (along < 1.0) glass = mix(glass, vec3(1.0), uBezelShine * pow(min(1.0, toLight), 1.5) * (1.0 - pow(along, 1.5)));
  }
  glass = mix(glass, vec3(uBlobLine.w), smoothstep(-uBlobLine.x - aa, -uBlobLine.x + aa, dist) * uBlobLine.y * own);
#ifdef FACE
  if (frameHere > 0.0 && dist > -18.0 * uCssPx) {
    float px = uDevicePx / uCssPx;
    float d = dist / uCssPx;
    vec3 framed = faceFinish(clamp(glass, 0.0, 1.0), frameOut, d, px, uFrame.xy, 0.0);
    if (d > -12.0) {
      float wash = 1.0 + min(d, 0.0) / 12.0;
      vec2 edge = uCenter + local - frameOut * dist;
      vec2 ray = frameOut * 24.0 * uCssPx;
      float lod = log2(max(12.0 * uCssPx * uUnit, 1.0));
      vec3 nearby = 0.4 * backdrop(toUv(edge + ray * 0.33), lod) + 0.35 * backdrop(toUv(edge + ray * 0.66), lod) + 0.25 * backdrop(toUv(edge + ray), lod);
      vec3 delta = max(nearby - backdrop(toUv(edge), lod), vec3(0.0));
      float peak = max(max(delta.r, delta.g), delta.b);
      float hue = max(max(nearby.r, nearby.g), nearby.b) - min(min(nearby.r, nearby.g), nearby.b);
      if (peak > 0.0 && hue > 0.008) {
        float bevel = faceLine(-d, 1.2, px) / max(faceCover(d, px), 1e-4);
        framed += (1.0 - framed) * delta * inversesqrt(0.05 + peak) * smoothstep(0.008, 0.075, hue) * (0.3 * wash * wash + 0.76 * bevel);
      }
    }
    glass = mix(glass, framed, frameHere);
  }
  if (blends && uFaceAim >= 0.0) glass = mix(glass, faceBody, faceShare);
#endif
  vec4 col = mix(outsideCol, vec4(clamp(glass, 0.0, 1.0), 1.0), mask * cover);
  vec4 fg = texture(uFront, (gl_FragCoord.xy - uAt) / uSize) * mask * cover * uFrost * step(0.5, uTextured);
  outColor = fg + col * (1.0 - fg.a);
#endif
}
`;function de(){let a=document.createElement(`canvas`),o=a.getContext(`webgl2`,{alpha:!0,premultipliedAlpha:!0,antialias:!1,depth:!1,stencil:!1});if(!o)return null;let c=(e,t)=>{let n=o.createShader(e);return n?(o.shaderSource(n,t),o.compileShader(n),n):null},f=o.getExtension(`KHR_parallel_shader_compile`),m=c(o.VERTEX_SHADER,le);if(!m)return null;o.bindBuffer(o.ARRAY_BUFFER,o.createBuffer()),o.bufferData(o.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),o.STATIC_DRAW),o.enableVertexAttribArray(0),o.vertexAttribPointer(0,2,o.FLOAT,!1,0,0);let h=()=>{let e=document.createElement(`canvas`);return{canvas:e,ctx:e.getContext(`2d`)}},g=e=>{o.texParameteri(o.TEXTURE_2D,o.TEXTURE_WRAP_S,o.CLAMP_TO_EDGE),o.texParameteri(o.TEXTURE_2D,o.TEXTURE_WRAP_T,o.CLAMP_TO_EDGE),o.texParameteri(o.TEXTURE_2D,o.TEXTURE_MAG_FILTER,o.LINEAR),o.texParameteri(o.TEXTURE_2D,o.TEXTURE_MIN_FILTER,e?o.LINEAR_MIPMAP_LINEAR:o.LINEAR)},_=e=>{let t=o.createTexture();return o.bindTexture(o.TEXTURE_2D,t),o.texImage2D(o.TEXTURE_2D,0,o.RGBA,1,1,0,o.RGBA,o.UNSIGNED_BYTE,new Uint8Array(4)),g(e),e&&o.generateMipmap(o.TEXTURE_2D),t},v={clear:h(),face:h()},y=(e,t,n,r)=>e.tex&&e.w===t&&e.h===n?(o.bindTexture(o.TEXTURE_2D,e.tex),!1):(e.tex&&o.deleteTexture(e.tex),e.tex=o.createTexture(),o.bindTexture(o.TEXTURE_2D,e.tex),g(r),o.texStorage2D(o.TEXTURE_2D,r?Math.floor(Math.log2(Math.max(t,n)))+1:1,o.RGBA8,t,n),e.w=t,e.h=n,!0),b=(e,t,n,r,i=n,a=v.clear)=>{let s=t.width,c=t.height;if(y(e,s,c,n)&&(r=null),r&&a.ctx){let e=Math.min(s,Math.max(a.canvas.width,r.w)),n=Math.min(c,Math.max(a.canvas.height,r.h));(a.canvas.width!==e||a.canvas.height!==n)&&(a.canvas.width=e,a.canvas.height=n),r={x:Math.min(r.x,s-e),y:Math.min(r.y,c-n),w:e,h:n};let i=a.ctx;i.globalCompositeOperation=`copy`,i.imageSmoothingEnabled=!1,i.drawImage(t,r.x,r.y,r.w,r.h,0,0,r.w,r.h),o.texSubImage2D(o.TEXTURE_2D,0,r.x,c-r.y-r.h,o.RGBA,o.UNSIGNED_BYTE,a.canvas)}else r=null,o.texSubImage2D(o.TEXTURE_2D,0,0,0,o.RGBA,o.UNSIGNED_BYTE,t);return i&&o.generateMipmap(o.TEXTURE_2D),r??null},x=h(),ee=h();if(!x.ctx||!ee.ctx)return null;let C=new Map,te=0,re=(e,t)=>{let n=h();return n.canvas.width=e,n.canvas.height=t,n},ie=(e,t,n,r,i)=>{let a=`${e}x${t}|${n}x${r}`,o=C.get(a);if(!o){if(C.size>=12){let e=``,t=1/0;for(let[n,r]of C)r.used<t&&([e,t]=[n,r.used]);let n=C.get(e);for(let e of n?[n.back,n.front]:[])e&&(e.canvas.width=e.canvas.height=0);C.delete(e)}C.set(a,o={back:re(e,t),front:null,used:0,of:i})}return n&&!o.front&&(o.front=re(n,r)),o.used=++te,o},ae={most:2},oe=(e,t)=>{let n=e.refraction;if(!n||e.blob?.material||T(n.blurMix??1)<1)return 0;let r=Math.max(0,n.blur??0)*Math.min(1,Math.max(.05,e.tune?.frostEdge??1))*t;return r>0?T(Math.floor(Math.log2(r*.8)-.5),0,ae.most):0},se=(e,t,n)=>{let r=e.refraction;return r.tab?!0:n||e.face||e.frame||(r.blur??0)>0||e.blob||(e.droplet?.r??0)>0||e.droplets?.length||(r.radial??0)>0||(r.bezel?.depth??0)>0?!1:Math.max(r.blurCenter,r.blurEdge)+Math.log2(Math.max(e.unit*t/2.27,.001))<-.01},de=new Map,D=h();if(!D.ctx)return null;let he=[],O=new Map,ge=.5,_e=new Set,ve=.25,k=document.createElement(`canvas`),A=k.getContext(`2d`,{willReadFrequently:!0}),ye=e=>{if(!A)return null;let t=Math.max(1,Math.round(e.width*ve)),n=Math.max(1,Math.round(e.height*ve));return(k.width<t||k.height<n)&&(k.width=Math.max(k.width,t),k.height=Math.max(k.height,n)),A.globalCompositeOperation=`copy`,A.imageSmoothingQuality=`high`,A.drawImage(e,0,0,e.width,e.height,0,0,t,n),A.getImageData(0,0,t,n).data},be=(e,t)=>{if(e.length!==t.length)return!0;for(let n=0;n<e.length;n++)if(Math.abs(e[n]-t[n])>2)return!0;return!1},j,xe=()=>{if(j!==void 0)return j;j=null;let e=c(o.FRAGMENT_SHADER,ue),t=o.createProgram(),n=o.createFramebuffer();return!e||!t||!n?null:(o.attachShader(t,m),o.attachShader(t,e),o.bindAttribLocation(t,0,`a`),o.linkProgram(t),j={program:t,at:null,fbo:n,sure:!1})},Se=()=>{let e=xe();if(!e||e.sure)return!!e;if(o.getProgramParameter(e.program,o.LINK_STATUS)){o.useProgram(e.program),o.uniform1i(o.getUniformLocation(e.program,`uWas`),4),o.uniform1i(o.getUniformLocation(e.program,`uNext`),5),e.at=o.getUniformLocation(e.program,`uMix`);let t={tex:null,w:0,h:0};o.activeTexture(o.TEXTURE5),y(t,1,1,!1),o.bindFramebuffer(o.FRAMEBUFFER,e.fbo),o.framebufferTexture2D(o.FRAMEBUFFER,o.COLOR_ATTACHMENT0,o.TEXTURE_2D,t.tex,0),e.sure=o.checkFramebufferStatus(o.FRAMEBUFFER)===o.FRAMEBUFFER_COMPLETE;for(let e of[o.TEXTURE4,o.TEXTURE5])o.activeTexture(e),o.bindTexture(o.TEXTURE_2D,De.front);e.sure&&(o.viewport(0,0,1,1),o.drawArrays(o.TRIANGLES,0,3)),o.deleteTexture(t.tex),o.bindFramebuffer(o.FRAMEBUFFER,null),o.useProgram(Ie?.program??null)}return e.sure||(j=null),e.sure},Ce=e=>{[e.pic,e.next]=[e.next,e.pic],e.since=0},we=(e,t)=>{if(!Se())return Ce(e);let n=j;o.activeTexture(o.TEXTURE4),o.bindTexture(o.TEXTURE_2D,e.was.tex),o.activeTexture(o.TEXTURE5),o.bindTexture(o.TEXTURE_2D,e.next.tex),o.activeTexture(o.TEXTURE2),y(e.pic,e.w,e.h,!0),o.bindFramebuffer(o.FRAMEBUFFER,n.fbo),o.framebufferTexture2D(o.FRAMEBUFFER,o.COLOR_ATTACHMENT0,o.TEXTURE_2D,e.pic.tex,0),o.viewport(0,0,e.w,e.h),o.useProgram(n.program),o.uniform4f(n.at,e.dx,e.dy,t,0),o.drawArrays(o.TRIANGLES,0,3),o.bindFramebuffer(o.FRAMEBUFFER,null),o.useProgram(Ie?.program??null),o.generateMipmap(o.TEXTURE_2D)},Te=!1,Ee=!1,De={back:_(!0),front:_(!1)};for(let e of[o.TEXTURE1,o.TEXTURE2,o.TEXTURE3])o.activeTexture(e),o.bindTexture(o.TEXTURE_2D,De.front);let Oe=o.createTexture();o.activeTexture(o.TEXTURE6),o.bindTexture(o.TEXTURE_2D_ARRAY,Oe),o.texStorage3D(o.TEXTURE_2D_ARRAY,1,o.RGBA8,1,1,3),o.activeTexture(o.TEXTURE0);let ke={reach:48,after:600};o.pixelStorei(o.UNPACK_FLIP_Y_WEBGL,!0),o.pixelStorei(o.UNPACK_PREMULTIPLY_ALPHA_WEBGL,!0);let Ae={area:15e4,sigma:5,texel:2.5,most:3},M={tex:null,fbo:null,w:0,h:0,broken:!1},je=(e,t)=>{if(M.broken)return!1;if(M.tex&&M.w>=e&&M.h>=t)return!0;let n=Math.max(M.w,e),r=Math.max(M.h,t);M.tex&&o.deleteTexture(M.tex),M.tex=o.createTexture(),o.activeTexture(o.TEXTURE3),o.bindTexture(o.TEXTURE_2D,M.tex),g(!1),o.texStorage2D(o.TEXTURE_2D,1,o.RGBA8,n,r);let i=!M.fbo;return M.fbo??=o.createFramebuffer(),o.bindFramebuffer(o.FRAMEBUFFER,M.fbo),o.framebufferTexture2D(o.FRAMEBUFFER,o.COLOR_ATTACHMENT0,o.TEXTURE_2D,M.tex,0),i&&(M.broken=o.checkFramebufferStatus(o.FRAMEBUFFER)!==o.FRAMEBUFFER_COMPLETE),o.bindFramebuffer(o.FRAMEBUFFER,null),M.w=n,M.h=r,!M.broken},N={face:1,tab:2,frame:4,bend:8,pass:16,drops:32,blob:64,near:128,lit:256},Me=[`FACE`,`TAB`,`FRAME`,`BEND`,`PASS`,`DROPS`,`BLOB`,`NEAR`,`LIT`],Ne=N.face|N.tab|N.frame,Pe=e=>f?e|(e&Ne?N.face:N.lit)|(e&N.frame?N.lit:0)|(e&N.bend?N.pass:0):e&Ne?511:511&~Ne,Fe=N.drops|N.blob|N.near,P=new Map,F=new Map,Ie=null,I=e=>{let t=0;for(;e;e&=e-1)t++;return t},Le=e=>{let t=P.get(e);if(t)return t;let n=c(o.FRAGMENT_SHADER,E.replace(`
`,`\n${Me.map((t,n)=>e&1<<n?`#define ${t}\n`:``).join(``)}`)),r=o.createProgram();if(!n||!r)return;o.attachShader(r,m),o.attachShader(r,n),o.bindAttribLocation(r,0,`a`),o.linkProgram(r);let i={parts:e,started:r,shader:n};return P.set(e,i),i},Re=e=>!f||!!o.getProgramParameter(e,f.COMPLETION_STATUS_KHR),ze=e=>e.ready!==void 0||Re(e.started),Be=e=>{if(e.ready!==void 0)return e.ready;if(!o.getProgramParameter(e.started,o.LINK_STATUS))return o.isContextLost()||console.warn(`[liquid-glass] shader failed to compile`,[m,e.shader].map(e=>o.getShaderInfoLog(e)).join(` `)),e.ready=null;F.clear();let t=e.started;return o.useProgram(t),o.uniform1i(o.getUniformLocation(t,`uBack`),0),o.uniform1i(o.getUniformLocation(t,`uFront`),1),o.uniform1i(o.getUniformLocation(t,`uAround`),2),o.uniform1i(o.getUniformLocation(t,`uFrostPic`),3),o.uniform1i(o.getUniformLocation(t,`uKeptPic`),6),Ie=e.ready={program:t,at:new Map,held:new Map,frostPassAt:o.getUniformLocation(t,`uFrostPass`),frostPassHeld:0,keptAt:o.getUniformLocation(t,`uKept`),reads:!1,origin:o.getUniformLocation(t,`uAt`),warm:!1}},Ve=(e,t)=>{let n,r=1/0;for(let i of P.values()){if((i.parts&e)!==e||(i.parts^e)&N.face||!t(i))continue;let a=16*I(i.parts&~e&Fe)+I(i.parts&~e);a<r&&([n,r]=[i,a])}return n},He=e=>(e.sync&&o.getSyncParameter(e.sync,o.SYNC_STATUS)===o.SIGNALED&&(o.deleteSync(e.sync),e.sync=null,F.clear()),e.ready===null||!!e.ready?.warm&&!e.sync),Ue=e=>{let t=F.get(e);if(t)return t;let n=Ve(e,e=>!!e.ready&&He(e))??Ve(e,e=>!!e.ready);for(;!n?.ready&&(n=Ve(e,e=>e.ready===void 0&&Re(e.started))??Ve(e,e=>e.ready===void 0)??(P.has(e)?void 0:Le(e)),n);)Be(n);let r=n?.ready??(e&Ne?Ue(Pe(e&~Ne)):null);return r&&(F.set(e,r),f&&ft(e)),r},We=e=>{Ie!==e&&(Ie=e,o.useProgram(e.program))},Ge=(e,t)=>{let n=e.refraction,r=n&&!e.blob?.material?Math.max(0,n.blur??0)*Math.min(1,Math.max(.05,e.tune?.frostEdge??1))*t:0,i=r>=Ae.sigma&&4*e.hx*e.hy*t*t>=Ae.area?Math.min(Ae.most,Math.floor(r/Ae.texel)):0;return i>=2?i:0},Ke=(e,t,n)=>{let r=e.refraction,i=0;e.face&&(i|=N.face),r?.tab&&(i|=N.tab),e.frame&&(i|=N.frame);let a=e.face?.bezel??0,o=a>0&&(e.face?.share??1)>=1;return!(o&&e.face?.kitLight===void 0)&&!(a>0&&(r?.tab?.lift??0)>0)&&(i|=N.lit),!o&&((r?.radial??0)>0||(r?.bezel?.depth??0)>0)&&(i|=N.bend),n&&(i|=N.pass),((e.droplet?.r??0)>0||e.droplets?.length)&&(i|=N.drops),e.blob&&(i|=N.blob),t&&(i|=N.near),Pe(i)},qe=[511,511&~Ne],L=new Set,Je=!1,R=[],z={wait:100,calm:1e3,most:4e3,last:2e3,tries:30,load:3e3},B=0,Ye=!1,Xe=e=>!!Ve(e,t=>t.ready!==null&&!(t.parts&~e&Fe)),V=e=>{let t=Be(e);if(t){We(t);for(let e of[o.TEXTURE2,o.TEXTURE1,o.TEXTURE0])o.activeTexture(e),o.bindTexture(o.TEXTURE_2D,De.front);o.viewport(0,0,1,1),o.drawArrays(o.TRIANGLES,0,3),e.sync=o.fenceSync(o.SYNC_GPU_COMMANDS_COMPLETE,0),o.flush(),t.warm=!0,F.clear()}},Ze=0,Qe=0,$e=e=>{let{pointerType:t,buttons:n}=e;e.type===`pointermove`&&t===`mouse`&&!n?Qe=performance.now():Ze=performance.now()},H=[`pointermove`,`pointerdown`,`touchmove`,`wheel`,`scroll`,`keydown`],et=e=>{for(let t of H)e?window.addEventListener(t,$e,{passive:!0,capture:!0}):window.removeEventListener(t,$e,{capture:!0})},U=e=>qe.includes(e.parts),tt=0,nt=()=>{let e=[...P.values()].filter(e=>e.sync||e.ready!==null&&!e.ready?.warm&&(tt<z.tries||!U(e)));return e.find(e=>e.sync)??e.find(e=>!U(e)&&ze(e))??e.find(e=>!U(e))??e[0]},rt=()=>f?qe.filter(e=>!P.has(e)):[],it=()=>[...W.keys()].some(e=>e.visible),at=!1,ot=()=>!!document.getAnimations?.().some(e=>e.playState===`running`&&e.playbackRate!==0),st,ct=0,lt=0,ut=!1,dt=()=>{if($t||it())return;if(B){if(!Ye||!R.length)return;clearTimeout(B)}B=0;let e=nt();if(e!==st&&([st,ct]=[e,performance.now()]),ut!==!!e&&et(ut=!!e),!e&&!R.length&&!rt().length)return;let t=()=>{if(B=0,$t)return et(!1);if(it())return;if(document.hidden)return document.addEventListener(`visibilitychange`,dt,{once:!0});j&&!j.sure&&Re(j.program)&&Se();let e=rt();if(R.length){for(let e of R.splice(0))Xe(e)||Le(e);o.flush()}else if(e.length&&[...P.values()].every(ze))e.forEach(Le),o.flush();else{let e=performance.now(),t=nt();if(t?.sync)He(t);else if(t&&ze(t)){lt||=e;let n=e-(U(t)?Math.max(Ze,Qe):Ze)>z.calm;n&&e-ct>z.calm&&!lr&&!ot()?V(t):U(t)?tt+=+!!n:(n&&e-ct>z.most||!bt()&&e-lt<z.load&&!lr&&e-Ze>z.wait)&&V(t)}}dt()};Ye=!R.length&&!!e&&U(e)&&!e.sync&&ze(e);let n=z.calm+Math.max(Ze,Qe,ct)-performance.now();B=window.setTimeout(()=>{Ye=!1,typeof requestIdleCallback==`function`?requestIdleCallback(t,{timeout:1e3}):t()},Ye?n>0?n+z.wait:z.last:z.wait)},ft=e=>{!R.includes(e)&&!Xe(e)&&R.push(e),dt()},pt=e=>Pe(e.reduce((e,t)=>e|N[t],0)),mt=(e=[`face`,`tab`,`lit`],t=!1)=>{let r=pt(e);if(t)return ft(r);L.add(r),!Je&&(Je=!0,queueMicrotask(()=>{Je=!1;let e=[...L];if(L.clear(),!$t){for(let t of[N.face,0]){let n=e.filter(e=>(e&N.face)===t),r=n.reduce((e,t)=>e|t,0);n.length&&!Ve(r,e=>e.ready!==null)&&Le(r)}n.fade>0&&xe(),o.flush(),f&&e.forEach(ft),dt()}}))},ht={most:2e4,after:5e3},W=new Map,gt=new Map,_t=!1,vt=!1,yt=e=>{e.type===`pointerdown`&&(_t=!0);let t=e.target;if(t instanceof Node&&[...W.keys()].some(e=>Q(e)?.contains(t))&&(vt=!0,$()),_t&&!W.size)for(let e of[`pointerdown`,`keydown`])window.removeEventListener(e,yt,{capture:!0})};for(let e of[`pointerdown`,`keydown`])window.addEventListener(e,yt,{passive:!0,capture:!0});let bt=()=>_t||navigator.userActivation?.hasBeenActive!==!1,xt=e=>{if(!f||bt()||e.parts?.includes(`frame`))return!1;let t=performance.getEntriesByType(`navigation`)[0];return!t?.loadEventEnd||performance.now()-t.loadEventEnd<ht.after},St=e=>Ve(e,e=>!!e.ready&&He(e))??Ve(e,e=>e.ready!==null),Ct=e=>W.get(e)?.need??pt(e.parts),wt=e=>{let t=St(e);return!!t&&!He(t)},Tt=()=>[...W.keys()].some(e=>e.visible&&wt(Ct(e))),Et=(e,t)=>{let n=W.get(e);return!n||!e.visible?!1:(n.since||=t||1,!vt&&(wt(Ct(e))||Tt())&&t-n.since<ht.most?!0:(W.delete(e),gt.set(e,n),it()||dt(),!1))},Dt=(e,t)=>{let n=gt.get(e);return!n||(gt.delete(e),vt||performance.now()-n.since>=ht.most)||(!St(t)&&Le(t)&&o.flush(),!wt(t)&&!Tt())?!1:(n.need=t,W.set(e,n),e.dirty=!0,$(),!0)},Ot=({at:e,program:t},n)=>(e.has(n)||e.set(n,o.getUniformLocation(t,n)),e.get(n)??null),G=[],kt=[],At=[],K=(e,t,n,r,i)=>{kt.push(e),At.push(n===void 0?1:r===void 0?2:i===void 0?3:4),G.push(t,n??0,r??0,i??0)},jt=e=>{let{held:t}=e;for(let n=0;n<kt.length;n++){let r=n*4,i=G[r],a=G[r+1],s=G[r+2],c=G[r+3],l=t.get(kt[n]);if(l&&l[0]===i&&l[1]===a&&l[2]===s&&l[3]===c)continue;l?[l[0],l[1],l[2],l[3]]=[i,a,s,c]:t.set(kt[n],l=[i,a,s,c]);let u=Ot(e,kt[n]);u&&(At[n]===1?o.uniform1f(u,i):At[n]===2?o.uniform2f(u,i,a):At[n]===3?o.uniform3f(u,i,a,s):o.uniform4f(u,i,a,s,c))}},Mt=new WeakMap,q=new Set,J={step:256,most:2e6,side:2048,patience:12,rest:1e3,fit:64,spare:1/3},Nt=[],Y={x:0,y:0,row:0},Pt=[],Ft=0,It=0,Lt=null,Rt=!1,zt=!1,Bt=e=>void(e.canvas.shows={}),Vt=()=>{for(let{v:e,x:t,y:n,w:r,h:i,only:o}of Nt){delete e.canvas.settle,Bt(e),e.ctx.clearRect(0,0,r,i);for(let r of o)e.ctx.drawImage(a,t+r.x,a.height-n-i+r.y,r.w,r.h,r.x,r.y,r.w,r.h)}Nt.length=0,Y.x=Y.y=Y.row=0},Ht=(e,t)=>{Rt||=e>a.width||t>a.height,a.width!==e&&(a.width=e),a.height!==t&&(a.height=t)},Ut=(e,t=J.step)=>Math.ceil(e/t)*t,Wt=(e,t)=>Ht(Math.max(a.width,Ut(e)),Math.max(a.height,Ut(t))),Gt=(e,t=1,n=a.width,r=J.step)=>{let i=0,o=n;for(let n=0;n<e.length;n+=2)i+=e[n]*e[n+1]*t,o=Math.max(o,e[n]);o=Ut(Math.max(o,Math.min(J.side,Math.sqrt(i))),r);let s=0,c=0,l=0;for(let n=0;n<e.length*t;n+=2){let t=n%e.length;s+e[t]>o&&(c+=l,s=l=0),s+=e[t],l=Math.max(l,e[t+1])}return{w:o,h:Math.min(c+l,J.side,Math.floor(J.most/o/r)*r)}},Kt=()=>{let e=[...q].filter(e=>e.visible&&Mt.get(e)?.clear===!1).map(({canvas:e})=>({w:e.width,h:e.height,b:e.getBoundingClientRect()})),t=[],n=0;for(;e.length;){let r=e.splice(-1),i=0;for(let{w:t,h:n,b:a}of r){i+=t*n;for(let t=e.length;t--;){let n=e[t].b;n.left<a.right&&n.right>a.left&&n.top<a.bottom&&n.bottom>a.top&&r.push(...e.splice(t,1))}}i<=n||(n=i,t=r.flatMap(({w:e,h:t})=>[e+e%2,t+t%2]))}return t},qt=(e,t)=>{let n=e+e%2,r=t+t%2;if(Pt.push(n,r),Y.x+n>a.width&&(Y.y+=Y.row,Y.x=Y.row=0),n>a.width||Y.y+r>a.height){if(Nt.length&&(Vt(),++Ft>1&&!Te)){let{w:e,h:t}=Gt(Pt,2);Wt(e,t)}Y.x=Y.y=Y.row=0,Wt(n,r)}Nt.length||o.invalidateFramebuffer(o.FRAMEBUFFER,[o.COLOR]);let i={x:Y.x,y:Y.y};return Y.x+=n,Y.row=Math.max(Y.row,r),i},Jt=e=>{Vt(),Ft&&e&&(Lt=Gt(Pt)),Rt&&!e&&(zt=!0),Rt=!1,It=Ft?It+1:0,Lt&&It>=J.patience&&(Wt(Lt.w,Lt.h),Lt=null),Ft=Pt.length=0},Yt=0,Xt=()=>{if(Yt=0,$t||lr)return;let e=2,t=2,n=new Set;for(let{canvas:r}of q)e=Math.max(e,r.width),t=Math.max(t,r.height),n.add(`${r.width}x${r.height}`);if(zt&&q.size){let n=Gt(Kt(),1,e,J.fit),r=Ut(Math.max(t,n.h),J.fit);(!(n.w<=a.width&&r<=a.height)||n.w*r<a.width*a.height*(1-J.spare))&&Ht(n.w,r)}else Lt&&Wt(Lt.w,Lt.h);Lt=null,zt=Rt=!1,(!q.size||a.width*a.height>J.most&&Ut(e)*Ut(t)<=J.most)&&Ht(Ut(e),Ut(t));for(let[e,t]of C)if(!n.has(t.of)){for(let e of[t.back,t.front])e&&(e.canvas.width=e.canvas.height=0);C.delete(e)}for(let[e,t]of de)Mt.get(e)?.clear&&(o.deleteTexture(t.back.tex),o.deleteTexture(t.front.tex),de.delete(e));for(let e of qn.keys())Qn(e);for(let e of O.values())if(!e.since)for(let t of[e.was,e.next])o.deleteTexture(t.tex),t.tex=null,t.w=t.h=0;if(!q.size){for(let e of[v.clear,v.face,D])e.canvas.width=e.canvas.height=1;k.width=k.height=1,M.tex&&o.deleteTexture(M.tex),o.activeTexture(o.TEXTURE3),o.bindTexture(o.TEXTURE_2D,De.front),M.tex=null,M.w=M.h=0}},Zt=()=>{Yt||=window.setTimeout(Xt,J.rest)},Qt=window.matchMedia(`(prefers-reduced-motion: reduce)`),$t=!1,en=document.createElement(`canvas`);en.width=en.height=1;let tn=en.getContext(`2d`,{willReadFrequently:!0}),nn=/^(?:#[0-9a-f]{3,8}|(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\([^()]*\)|black|white|transparent)$/i,rn=new Map,an=e=>{if(!tn)return[1,1,1,1];let t=nn.test(e)&&!/currentcolor/i.test(e),n=t?rn.get(e):void 0;if(n)return[n[0],n[1],n[2],n[3]];let r=document.createElement(`span`);r.style.color=e,document.body.appendChild(r);let i=getComputedStyle(r).color;r.remove(),tn.clearRect(0,0,1,1),tn.fillStyle=i,tn.fillRect(0,0,1,1);let[a,o,s,c]=tn.getImageData(0,0,1,1).data;return t&&(rn.size>400&&rn.clear(),rn.set(e,[a/255,o/255,s/255,c/255])),[a/255,o/255,s/255,c/255]},X={x:0,y:0,active:!1,moved:!1,slid:!1,mix:0},Z={x:0,y:0,over:null,id:-1},on=new Map,sn=!1,Q=e=>e.canvas.parentElement,cn=e=>!!e.blob&&Math.abs(Z.x-(e.sx-e.bodyX+e.blob.x))<=e.blob.hx&&Math.abs(Z.y-(e.sy+e.blob.y))<=e.blob.hy,ln=(e,t)=>{if((Math.abs(Z.x-t.sx)>t.hx||Math.abs(Z.y-t.sy)>t.hy)&&!cn(t))return!1;if(t.free)return!0;let n=Q(e);return!!n&&Z.over instanceof Node&&n.contains(Z.over)&&!n.matches(`:disabled, [data-disabled], [aria-disabled="true"]`)},un=e=>{let t=Q(e);for(let[n,r]of on){let i=Q(n);if(n!==e&&!r.free&&n.visible&&t&&i&&i!==t&&t.contains(i)&&ln(n,r))return!1}return!0},dn=e=>{let t=on.get(e);return!t||e.follows||t.free||t.lent||t.press||t.key||X.mix>0||O.get(e)?.due?!1:!(Z.over instanceof Node&&Q(e)?.contains(Z.over))},fn=(t,n,r)=>{let i=on.get(t);if(!i)return!1;let a=i.press||i.key,o=s.on&&a?s.press:0;if(r){let e=i.glow.x!==o;return i.glow.x=o,i.glow.v=0,e}return e(i.glow,o,a?{omega:2*Math.PI/Math.max(s.rise,.01),zeta:T(1-s.riseBounce,.05,1)}:{omega:2*Math.PI/Math.max(s.fade,.01),zeta:1},n)},pn=`:is([role=option],[role=menuitem],[data-glass-item],[data-glass-pick])`,mn=new Map,hn=(e,n=!1)=>{if(n)return{...hn(e),...i};if(e<=0)return t;if(e>=1)return r;let a={...t};for(let n of Object.keys(a))a[n]=w(t[n],r[n],e);return a},gn=(e,t,n,r,i,a=!1,o=!1)=>{let s=Q(e);if(!s)return null;let c=mn.get(e);c||mn.set(e,c={glow:{x:0,v:0},spread:{x:0,v:0},x:0,y:0,hold:0,level:0,small:0,height:0,by:-1,key:!1,choice:!1,halo:!1,brief:!1});let l=s.getBoundingClientRect();c.glow.x<.08&&(c.spread.x=c.spread.v=0),c.x=t===void 0?0:T(t-(l.left+l.width/2),-l.width/2,l.width/2),c.y=n===void 0?0:T(n-(l.top+l.height/2),-l.height/2,l.height/2),c.choice=!!r,c.halo=a,c.brief=o,c.height=(r??i??s).offsetHeight,c.small=r?0:1-ne(2,2.4,(i??s).offsetWidth/Math.max(c.height,1));let u=hn(c.small,c.brief),d=e.button===!0?1:e.flash??1;return c.level=Math.min(Math.max(c.glow.x,0)+(r?u.select:d),u.stack*d),c.hold=u.hold,$(),c},_n=(t,n,r)=>{let i=mn.get(t);if(!i)return!1;if(r){let e=i.glow.x!==0;return i.glow.x=i.glow.v=i.spread.x=i.spread.v=i.hold=0,e}let a=i.by!==-1||i.key||i.hold>0,o=i.hold>0;i.hold=Math.max(0,i.hold-n);let s=hn(i.small,i.brief),c=e(i.glow,a?i.level:0,{omega:a?s.riseSpeed:s.fadeSpeed,zeta:1},n),l=e(i.spread,a||i.glow.x>.004?1:0,{omega:s.spreadSpeed,zeta:1},n);return o||c||l&&i.glow.x>.004},vn=e=>{let t=mn.get(e);if(!t||t.glow.x<=.004)return;let n=hn(t.small,t.brief),r=Math.max(.5,e.grow??1),i=T(t.spread.x),a=t.choice?n.selectReach+n.selectSpread*i:n.reach+n.spread*i;return{x:t.x/r,y:t.y/r,r:t.height*a,amount:Math.max(0,t.glow.x)*n.amount,blob:1,halo:t.halo?{around:`body`,amount:n.halo}:void 0}},yn=new Map,bn=e=>{let t=yn.get(e);return t||yn.set(e,t={x:{x:0,v:0},y:{x:0,v:0},by:null,driftX:0,driftY:0,own:null,moved:``,scaled:``}),t},xn=(e,t)=>{let n=e.getBoundingClientRect();return{x:n.left+n.width/2-t.x.x,y:n.top+n.height/2-t.y.x}},Sn=(e,t)=>{t.by=null,e.held=!1},Cn=(t,n,r)=>{let i=yn.get(t);if(!i&&t.grow===void 0)return!1;let a=Q(t);if(!a)return!1;let o=i??bn(t);o.by&&(t.pull!==!0||!l.on)&&Sn(t,o);let s=1,c=1,u=!1;if(r)o.x.x=o.x.v=o.y.x=o.y.v=o.driftX=o.driftY=0;else if(o.by||o.x.x!==0||o.y.x!==0||o.x.v!==0||o.y.v!==0||o.driftX!==0||o.driftY!==0){let t=Math.max(a.offsetWidth,1),r=Math.max(a.offsetHeight,1),i=Math.max(t,r),d=i<=l.smallUntil,f=0,p=0,m=o.by;if(m){let e=xn(a,o),s=d?m.nowX-m.x-(e.x-m.cx):m.nowX-T(m.nowX,e.x-t/2,e.x+t/2),c=d?m.nowY-m.y-(e.y-m.cy):m.nowY-T(m.nowY,e.y-r/2,e.y+r/2),u=d?l.smallReach+l.smallReachPerPx*i:Math.min(l.reachMax,l.reach+l.reachPerPx*i);f=S(s,u,l.resistance),p=S(c,u,l.resistance),n>0&&(o.driftX+=((e.x-m.lastX)/n-o.driftX)*Math.min(1,n*l.driftIn),o.driftY+=((e.y-m.lastY)/n-o.driftY)*Math.min(1,n*l.driftIn)),m.lastX=e.x,m.lastY=e.y}else o.driftX=Math.abs(o.driftX)<1?0:o.driftX*Math.exp(-n*l.driftOut),o.driftY=Math.abs(o.driftY)<1?0:o.driftY*Math.exp(-n*l.driftOut);let h=m?{omega:2*Math.PI/(l.follow+l.followPerPx*m.size),zeta:1}:{omega:2*Math.PI/l.release,zeta:1-l.releaseBounce},g=e(o.x,f,h,n),_=e(o.y,p,h,n),v=d?l.smallStretchMax:l.stretchMax,y=(e,t,n)=>Math.min(v,l.stretch*Math.abs(e.x)/t+l.stretchPerSpeed*Math.abs(e.v)+l.stretchPerDrift*Math.abs(n)),b=y(o.x,t,o.driftX),x=y(o.y,r,o.driftY);s=(1+b)/Math.sqrt(1+x),c=(1+x)/Math.sqrt(1+b),u=!!m||g||_||o.driftX!==0||o.driftY!==0}let d=Math.abs(o.x.x)>.01||Math.abs(o.y.x)>.01,f=`${o.x.x.toFixed(3)}px`,p=`${o.y.x.toFixed(3)}px`,m=d?o.own?`calc(${o.own[0]} + ${f}) calc(${o.own[1]??`0px`} + ${p})`:`${f} ${p}`:``,h=t.grow??1,g=Math.abs(s-1)<1e-4&&Math.abs(c-1)<1e-4,_=g?h===1?``:h.toFixed(4):`${(h*s).toFixed(5)} ${(h*c).toFixed(5)}`;(m!==o.moved||_!==o.scaled)&&(u=!0),m!==o.moved&&(a.style.translate=o.moved=m),_!==o.scaled&&(a.style.scale=o.scaled=_);let v=t.pulled??={x:0,y:0,sx:1,sy:1};return v.x=d?o.x.x:0,v.y=d?o.y.x:0,v.sx=g?1:s,v.sy=g?1:c,u},wn=e=>{let t=X.x-e.screenX,n=X.y-e.screenY,r=Math.hypot(t,n),i=e.cursorLight||e.face?.follow?X.mix:0;return{aim:i>0&&r>.5?Math.round(360/Math.PI*Math.atan2(n,t))*Math.PI/360:-Math.PI/2,mix:i}},Tn=(e,t)=>{let n=s.on&&t.pointerLight!==!1?T(e.glow.x):0;if(n<=0)return null;let r=.2126*t.surface[0]+.7152*t.surface[1]+.0722*t.surface[2],i=e.onBlob&&e.blob?Math.max(e.blob.hx,e.blob.hy):Math.max(t.hx,t.hy),a=T(s.size*2*i,s.sizeMin,Math.max(s.sizeMin,s.sizeMax));return[e.x,e.y,a,n*T(w(s.strengthDark,s.strength,ne(.25,.6,r)))]},En=Array.from({length:4},(e,t)=>[`uNear`,`uNearShape`,`uNearTint`,`uNearLine`,`uNearLook`,`uNearShade`,`uNearMirror`,`uNearGlow`,`uNearLight`].map(e=>`${e}[${t}]`)),Dn=Array.from({length:4},(e,t)=>`uNearPair[${t}]`),On=En[0].length*4+2,kn=e=>e.refraction?e.strength*Math.max(0,e.tune?.mirror??1)*T((1-(e.face?.kitLight??e.refraction.frost))/.4):0,An=e=>{let t=e.reflection?T(e.reflection.height*n.reach,n.reachMin,Math.max(n.reachMin,n.reachMax)):0;return{deep:Math.max(.01,n.depth)*Math.max(1,Math.min(e.hx,e.hy,t||1/0)),reach:kn(e)>0&&e.reflection?t:0,soft:Math.max(0,n.soft)*t}},jn=new Set,Mn=new Map,Nn=new Set,Pn=!1,Fn=(e,t)=>{let n=Q(e);if(!n||!t||t.width<2||t.height<2)return null;let r=t.scale&&t.scale>0?t.scale:1,i=Math.max(0,Math.min(t.radius,t.hx-.5,t.hy-.5)),a=t.refraction?(t.band??0)*t.unit:0;return{v:e,m:t,host:n,g:r,sx:t.screenX,sy:t.screenY,x:t.screenX+t.bodyX*r,y:t.screenY,hx:Math.max(t.hx,.5*t.unit)*r,hy:Math.max(t.hy,.5*t.unit)*r,r:i*r,fr:Math.min(Math.max(i,a),Math.max(0,Math.min(t.hx,t.hy)-.5))*r,rest:120*t.unit*r,du:t.unit*r}},In=e=>e.dialog===void 0?e.dialog=e.host.closest(`dialog, [role="dialog"], [role="alertdialog"]`):e.dialog,Ln=e=>Number.parseInt(getComputedStyle(e).zIndex)||0,Rn=(e,t,n,r,i)=>{let a=1/e.du,o=t.m,s=o.refraction,c=o.border?Math.max(0,o.borderWidth??1):0,l=o.border??o.color;i.push((t.x-e.sx)*a,(t.y-e.sy)*a,t.hx*a,t.hy*a),i.push(t.r*a,t.fr*a,Math.max(n*a,.001),Math.max(o.bevel,2)*t.du*a),i.push(o.color[0],o.color[1],o.color[2],s?T(s.frost):0),i.push(l[0],l[1],l[2],c>0?T(o.borderAlpha??1):0),i.push((s?.refract??0)*t.du*a,+!!s,c*t.g*a,wn(o).aim),i.push(o.shadow*o.strength,o.shadowSoftness*t.du*a,o.shadowOffset*t.du*a,t.du*a);let u=An(o),d=kn(e.m);i.push(u.deep*t.g*a,u.reach*t.g*a,u.soft*t.g*a,d>0?kn(o)/d:0);let f=o.glow??vn(t.v);f?i.push((t.sx+f.x*t.g-e.sx)*a,(t.sy+f.y*t.g-e.sy)*a,f.r*t.g*a,Math.max(0,f.amount)):i.push(0,0,1,0);let p=on.get(t.v),m=p?Tn(p,o):null;m?i.push((t.sx+m[0]*t.g-e.sx)*a,(t.sy+m[1]*t.g-e.sy)*a,m[2]*t.g*a,m[3]):i.push(0,0,1,0);let[h,g]=[Ln(e.host),Ln(t.host)];i.push((h===g?e.host.compareDocumentPosition(t.host)&Node.DOCUMENT_POSITION_FOLLOWING:g>h)?1:0,r)},zn=e=>{let t=[],n=new Set;for(let r of q){if(r.button!==!0||!r.visible)continue;n.add(r);let i=e.get(r);i===void 0&&e.set(r,i=r.lens(!1));let a=Fn(r,i);a&&t.push(a)}Nn=n;let r=new Set,i=new Set,a=new Set;for(let e of t){let n=[];for(let r of t){if(r===e)continue;let t=d(Math.min(e.rest,r.rest));if(t<=0)continue;let i=Math.max(Math.abs(r.x-e.x)-e.hx-r.hx,Math.abs(r.y-e.y)-e.hy-r.hy);if(i>=Math.max(t,28)||In(e)!==In(r)||e.host.contains(r.host)||r.host.contains(e.host))continue;if(i<28){let t=Ke(e.m,!0,!1);jn.has(t)||(jn.add(t),ft(t))}let a=t*(1-ne(.5,1,i/t));a>.05&&n.push({b:r,gap:i,k:a,join:(1-ne(t/4,t/2,i))*T(u.light)})}n.sort((e,t)=>e.gap-t.gap);let s=n.length?W.get(e.v):void 0;s&&(s.need=Ke(e.m,!0,Ge(e.m,Math.min(window.devicePixelRatio||1,2))>0),!St(s.need)&&Le(s.need)&&o.flush());let c=[],l=[];for(let{b:t,k:r,join:i}of n.slice(0,4))Rn(e,t,r,i,c),l.push(t.host);let f=Mn.get(e.v);((f?.length??0)!==c.length||c.some((e,t)=>e!==f[t]))&&r.add(e.v),c.length?(Mn.set(e.v,c),a.add(e.v)):Mn.delete(e.v);let p=e.v.near??[];(p.length!==l.length||l.some(e=>!p.includes(e)))&&(e.v.near=l.length?l:void 0,i.add(e.v))}for(let e of[...Mn.keys()])a.has(e)||(Mn.delete(e),r.add(e));return{changed:r,regrouped:i}},Bn={grain:32,most:.85},Vn=(e,t,n,r,i,a)=>{let o=t.refraction;if(!o?.part||a||o.tab||(o.blur??0)>0||(o.radial??0)>0||o.bezel&&o.bezel.depth>0||o.magnify<=-1||t.blob||t.droplet&&t.droplet.r>0||t.droplets?.length||e.button===!0&&u.on&&Mn.get(e)?.length)return null;let s=t.unit,c=o.magnify>=0?1:1/(1+o.magnify),l=Math.max(t.hx,s/2)+2,d=Math.max(t.hy,s/2)+2,f=Math.abs(o.refract)*(1+.35*Math.abs(o.dispersion))*s,p=Math.log2(Math.max(s*n/2.27,.001)),m=Math.max(o.blurCenter,o.blurEdge)+p;if(t.face){let e=Math.max(0,t.face.frost??0);f=Math.max(f,Math.max(16,Math.min(l,d)/2)+2.5*e),m=Math.max(m,Math.log2(Math.max(e*.8*n,1))-.5,Math.max(p,0)+1.4)}let h=2**(Math.ceil(Math.max(m,0))+2)+4,g=(e,t,r)=>{let i=Math.max(0,Math.floor(T(e*n,0,r)-h)),a=Math.min(r,Math.ceil(T(t*n,0,r)+h)),o=Math.min(r,Math.ceil((a-i)/Bn.grain)*Bn.grain);return[Math.max(0,Math.min(i,r-o)),o]},[_,v]=g(t.cx+Math.min(0,c*(t.bodyX-l))-f,t.cx+Math.max(0,c*(t.bodyX+l))+f,r),[y,b]=g(t.cy-c*d-f,t.cy+c*d+f,i);return v*b<Bn.most*r*i?{x:_,y,w:v,h:b}:null},Hn=(e,t)=>!e||!!t&&e.x<=t.x&&e.y<=t.y&&e.x+e.w>=t.x+t.w&&e.y+e.h>=t.y+t.h,Un={pad:3,most:.85},Wn=(e,t,n,r,i,a)=>{if(i||a||e.blob||e.droplet&&e.droplet.r>0||e.droplets?.length)return null;let o=e.unit,s=Math.max(e.hx/o,.5),c=Math.max(e.hy/o,.5),l=s,u=c,d=c;if(e.face){let t=(2.6*e.face.shadow.sigma+e.face.shadow.y+3)/o;l=s+t,u=c+t,d=c+t}if((!e.face||(e.face.share??1)<1)&&e.shadow*e.strength>0){let t=e.shadowSoftness,n=e.shadowOffset;if(!(t>0)||!Number.isFinite(n))return null;l=Math.max(l,s+1.5*t),u=Math.max(u,c+Math.max(0,t-n,1.5*t-1.6*n)),d=Math.max(d,c+Math.max(0,t+n,1.5*t+1.6*n))}let f=o*t,p=(e.cx+e.bodyX)/o,m=e.cy/o,h=Math.max(0,Math.floor((p-l)*f)-Un.pad),g=Math.min(n,Math.ceil((p+l)*f)+Un.pad),_=Math.max(0,Math.floor((m-u)*f)-Un.pad),v=Math.min(r,Math.ceil((m+d)*f)+Un.pad);return g>h&&v>_&&(g-h)*(v-_)<Un.most*n*r?{x:h,y:_,w:g-h,h:v-_}:null},Gn=(e,t,n)=>{let r=(e,t,r)=>T(Math.round(e*n),t,t+r);return e.map(e=>{let n=r(e.x,t.x,t.w),i=r(e.y,t.y,t.h);return{x:n,y:i,w:r(e.x+e.w,t.x,t.w)-n,h:r(e.y+e.h,t.y,t.h)-i}}).filter(e=>e.w>0&&e.h>0)},Kn={after:3,most:25e5},qn=new Map,Jn=o.createFramebuffer(),Yn=new Set([`uFaceAim`,`uLightDir`,`uLightMix`,`uGlow`,`uGlowHalo`,`uGlowBlob`,`uLight`,`uAroundBox`,`uAroundScale`,`uReach`,...En.flatMap(e=>e.filter(e=>/Glow|Light/.test(e)))]),Xn=new Set([...En.flatMap(e=>e.filter(e=>/Look/.test(e)))]),Zn=e=>{if(e.length!==G.length)return!1;for(let t=0;t<kt.length;t++){let n=t*4;if((e[n]!==G[n]||e[n+1]!==G[n+1]||e[n+2]!==G[n+2]||e[n+3]!==G[n+3]&&!Xn.has(kt[t]))&&!Yn.has(kt[t]))return!1}return!0},Qn=e=>{let t=qn.get(e);t&&(o.bindFramebuffer(o.FRAMEBUFFER,Jn),o.framebufferTextureLayer(o.FRAMEBUFFER,o.COLOR_ATTACHMENT0,null,0,0),o.bindFramebuffer(o.FRAMEBUFFER,null),o.activeTexture(o.TEXTURE6),o.bindTexture(o.TEXTURE_2D_ARRAY,Oe),o.deleteTexture(t.tex),qn.delete(e))},$n=(e,t,n,r,i,a)=>{let s=a>0||!!t.blob||(t.droplet?.r??0)>0||!!t.droplets?.length,c=Math.max(t.hx,t.unit/2),l=Math.max(t.hy,t.unit/2),u=e=>Math.max(0,2*Math.floor(e/2)-2),d=s?0:u((t.cx+t.bodyX-c)*n),f=s?0:u(i-(t.cy+l)*n),p=(s?r:Math.min(r,Math.ceil((t.cx+t.bodyX+c)*n)+2))-d,m=(s?i:Math.min(i,Math.ceil(i-(t.cy-l)*n)+2))-f;if(!(p>0&&m>0))return;let h=qn.get(e);if(h&&(h.w!==p||h.h!==m))Qn(e);else if(h)return h.x=d,h.y=f,h;let g=p*m;for(let e of qn.values())g+=e.w*e.h;if(!(g>Kn.most))return h={tex:o.createTexture(),x:d,y:f,w:p,h:m,colours:0},o.activeTexture(o.TEXTURE6),o.bindTexture(o.TEXTURE_2D_ARRAY,h.tex),o.texParameteri(o.TEXTURE_2D_ARRAY,o.TEXTURE_MIN_FILTER,o.NEAREST),o.texParameteri(o.TEXTURE_2D_ARRAY,o.TEXTURE_MAG_FILTER,o.NEAREST),o.texStorage3D(o.TEXTURE_2D_ARRAY,1,o.RGBA8,p,m,3),qn.set(e,h),h},er=(e,t,r,i,a=!1,c=!1)=>{if($t)return;e.canvas.settle&&Vt();let l=i===void 0?e.lens(t):i,d=Mt.get(e);if(d||Mt.set(e,d={sent:[],box:``,still:0}),!l||l.width<2||l.height<2){d.clear||(Bt(e),e.ctx.clearRect(0,0,e.canvas.width,e.canvas.height)),d.clear=!0,d.sent.length=0;return}if(!e.parts&&!vt&&it())return vt=e.dirty=!0,$();let f=Math.min(window.devicePixelRatio||1,2);if(gt.has(e)&&Dt(e,Ke(l,e.button===!0&&!!Mn.get(e)?.length,Ge(l,f)>0)))return;let p=`${l.left}|${l.top}|${l.width}|${l.height}`;if(p!==d.box){d.box=p;let t=e.canvas.style;t.left=`${l.left}px`,t.top=`${l.top}px`,t.width=`${l.width}px`,t.height=`${l.height}px`}let m=Math.max(2,Math.round(l.width*f)),h=Math.max(2,Math.round(l.height*f));(e.canvas.width!==m||e.canvas.height!==h)&&(Bt(e),e.canvas.width=m,e.canvas.height=h,d.sent.length=0);let g=l.unit,_=l.refraction,y=!0,x,S,C=!1,te=!!_&&_.front!==!1&&_.paint.length>1,w=oe(l,f),ne=_?.part?Vn(e,l,f,m,h,w):null;if(_){x=de.get(e),x||de.set(e,x={back:{tex:null,w:0,h:0},front:{tex:null,w:0,h:0},w:0,h:0,skip:0,at:0,held:null,levels:!1,near:-1/0});let t=performance.now(),n=x.w===m&&x.h===h&&x.skip===w,i=Hn(x.held,ne);X.active&&Math.abs(X.x-l.screenX)<=l.width/2+ke.reach&&Math.abs(X.y-l.screenY)<=l.height/2+ke.reach&&(x.near=t);let o=c&&t-x.near>ke.after;if(y=!r&&n&&i&&(a||o||t-x.at<120),!y){let e=w?Math.max(2,Math.ceil(m/2**w)):m,r=w?Math.max(2,Math.ceil(h/2**w)):h,a=ie(e,r,te?m:0,te?h:0,`${m}x${h}`);a.back.ctx.setTransform(1,0,0,1,0,0),a.back.ctx.clearRect(0,0,e,r),w?a.back.ctx.setTransform(e/l.width,0,0,r/l.height,0,0):a.back.ctx.setTransform(f,0,0,f,0,0),te&&a.front&&(a.front.ctx.setTransform(1,0,0,1,0,0),a.front.ctx.clearRect(0,0,m,h),a.front.ctx.setTransform(f,0,0,f,0,0));let o=n&&i&&(!te||!!x.front.tex&&x.front.w===m&&x.front.h===h),s=_.paint(a.back.ctx,(a.front??ee).ctx,o);y=(s===!1||s===`same`)&&n&&i,s===`same`&&(x.at=t),y||(S=a,C=te&&!(o&&s===`back`),x.w=m,x.h=h,x.skip=w,x.at=t)}}G.length=kt.length=At.length=0;let re=_?T((1-(l.face?.kitLight??_.frost))/.4):0,ae=l.strength*Math.max(0,l.tune?.mirror??1)*re,le=!!l.face&&l.face.kitLight===void 0,ue=le||ae>.001?l.reflection:void 0;if(t&&l.reflection&&!ue){let t=O.get(e);t&&(t.due=!0)}let E,fe=!1,pe,me=-1;if(ue){let i=O.get(e);i||(n.fade>0&&xe(),O.set(e,i={pic:{tex:null,w:0,h:0},was:{tex:null,w:0,h:0},next:{tex:null,w:0,h:0},since:0,over:0,even:!1,dx:0,dy:0,glance:null,w:0,h:0,at:0,left:0,top:0,reach:0,due:!0,timer:0,busy:!1})),pe=i;let a=i,o=T(ue.height*n.reach,le?84:n.reachMin,Math.max(n.reachMin,n.reachMax,le?84:0)),s=Math.max(2,Math.ceil((l.width+2*o)*ge)),c=Math.max(2,Math.ceil((l.height+2*o)*ge)),u=performance.now();if((t||ue.live&&r||i.w!==s||i.h!==c||i.reach!==o)&&(i.due=!0),!(i.due&&i.w&&e.around===`moving`&&!ue.live)){if(i.due&&i.w&&Te&&!ue.live&&u-i.at<2e3)i.busy=!0;else if(i.due&&i.w&&u-i.at<400)i.timer||(i.timer=window.setTimeout(()=>{a.timer=0,O.get(e)===a&&(e.repaint=!0,$())},400-(u-i.at)));else if(i.due){i.due=!1,(D.canvas.width!==s||D.canvas.height!==c)&&(D.canvas.width=s,D.canvas.height=c);let e=D.ctx;e.setTransform(1,0,0,1,0,0),e.clearRect(0,0,s,c),e.setTransform(ge,0,0,ge,o*ge,o*ge),ue.paint(e,o),E=i,i.since&&u-i.since>=i.over&&Ce(i);let t=Math.max(0,ue.live?Math.min(n.fade,400):n.fade),r=i.pic.tex!==null&&i.w===s&&i.h===c&&i.reach===o,a=t>0?ye(D.canvas):null;r&&a&&i.glance&&be(a,i.glance)&&xe()?(fe=!0,i.since=u,i.over=t,i.even=!!ue.live,i.dx=(l.left-i.left)*ge/s,i.dy=-(l.top-i.top)*ge/c):r||(i.since=0),i.glance=a,i.w=s,i.h=c,i.at=u,i.left=l.left,i.top=l.top,i.reach=o,he.push(i),y=!1}}if(i.since){y=!1;let t=(u-i.since)/i.over;me=t>=1?1:i.even?t:.5-.5*Math.cos(Math.PI*t),t<1&&_e.add(e)}K(`uAroundBox`,(i.left-l.left-i.reach)/g,(i.top-l.top-i.reach)/g,i.w/ge/g,i.h/ge/g),K(`uAroundScale`,ge*g),K(`uReach`,o/g)}else K(`uAroundBox`,0,0,1,1),K(`uAroundScale`,1),K(`uReach`,0);K(`uTextured`,+!!_),K(`uRefract`,_?.refract??0),K(`uMag`,_?.magnify??0),K(`uDisp`,_?.dispersion??0),K(`uBlurCenter`,_?.blurCenter??0),K(`uBlurEdge`,_?.blurEdge??0),K(`uBlurShift`,Math.log2(Math.max(g*f/2.27,.001))),K(`uFrost`,_?.frost??0),K(`uBackSkip`,w),K(`uFrostBlur`,Math.max(0,_?.blur??0)/g),K(`uFrostMix`,T(_?.blurMix??1));let ve=Math.max(0,_?.radial??0);K(`uRadial`,ve&&ve*window.innerWidth/g,ve&&ve*window.innerHeight/g);let k=_?.bezel&&_.bezel.depth>0?_.bezel:void 0;K(`uBezel`,k?k.depth/g:0,k?k.bend/g:0,k?T(k.zoom??1,.25,8):1,k?Math.max(0,k.split??0):0),K(`uBezelShine`,k?T(k.shine??0):0);let A=l.face;if(A||_?.tab||l.frame){let e=l.frame;K(`uFrame`,e?.shine??0,e?.sheen??0,e?.hairline??0,e?.hairlineCap??0),K(`uFrameOn`,T(e?.body??0),+!!e),K(`uTab`,_?.tab?.lift??0,_?.tab?.size??0,_?.tab?.zoom??1,+!!_?.tab?.dark),K(`uFace`,A?.lift??0,A?.gain??0,A?.curve??0,A?.saturation??0),K(`uFaceBend`,A?.bezel??0,A?.pull??0,T(A?.dim??0),A?.gamma??1),K(`uFaceLight`,A?.shine??0,A?.sheen??0,A?.hairline??0,A?.hairlineCap??0),K(`uFaceMore`,T(A?.share??1),Math.max(0,A?.frost??_?.blur??0)/g,Math.max(1,A?.spread??3)/g);let t=A?.tint;K(`uFaceTint`,t?.color[0]??0,t?.color[1]??0,t?.color[2]??0,T(t?.alpha??0)),K(`uFaceMade`,A?.split??0,A?.squircle?1:T(e?.body??0)),K(`uFaceAim`,A?.kitLight===void 0?(A?.follow??0)*wn(l).mix:-1),K(`uFaceCast`,A?.shadow.y??0,A?.shadow.sigma??1,A?.shadow.alpha??0,_?.tab?.px??1)}K(`uCssPx`,1/g),K(`uSize`,m,h),K(`uRoom`,Math.max(0,l.room?.x??0)*f,Math.max(0,l.room?.top??0)*f),K(`uUnit`,g*f),K(`uDevicePx`,1/(g*f)),K(`uCenter`,l.cx/g,l.cy/g),K(`uHalf`,Math.max(l.hx/g,.5),Math.max(l.hy/g,.5));let j=Math.max(0,Math.min(l.radius,l.hx-.5,l.hy-.5)/g);K(`uRadius`,j);let Se=_?k?k.depth/g:l.band??0:0;K(`uBand`,Se);let Ee=e=>Math.min(Math.max(e,Se),Math.max(0,(Math.min(l.hx,l.hy)-.5)/g));K(`uFieldRadius`,Ee(j));let[Ae,N,Me,Ne]=l.corners?l.corners.map(e=>Math.max(0,Math.min(e,l.hx-.5,l.hy-.5)/g)):[j,j,j,j];K(`uCorners`,Ae,N,Me,Ne),K(`uFieldCorners`,Ee(Ae),Ee(N),Ee(Me),Ee(Ne)),K(`uBodyX`,l.bodyX/g),K(`uDrop`,(l.droplet?.x??0)/g,(l.droplet?.r??0)/g,(l.droplet?.k??0)/g);let Pe=l.droplets,Fe=Pe?Math.min(ce.length,Pe.length):0;K(`uDropCount`,Fe);for(let e=0;e<Fe;e++)K(ce[e],Pe[e].x/g,Pe[e].y/g,Pe[e].r/g,Pe[e].k/g);let P=l.blob;K(`uBlob`,(P?.x??0)/g,(P?.y??0)/g,(P?.hx??0)/g,(P?.hy??0)/g),K(`uBlobShape`,(P?.r??0)/g,(P?.k??0)/g),K(`uBlobNeck`,(P?.neck?.x??0)/g,(P?.neck?.w??0)/g),K(`uBlobFade`,P?.fade?.amount??0,P?.fade?.reach??.5);let F=P?.material;K(`uBlobMat`,T(F?.frost??0),Math.max(0,F?.blur??0)/g,Math.max(.05,F?.bendCurve??1.6),.35*Math.max(.05,F?.bendDepth??1)),K(`uBlobLine`,Math.max(0,F?.borderWidth??0)/g,T(F?.borderAlpha??0),+!!F,T(F?.borderShade??1));let Ie=F?.color??l.color;K(`uBlobLook`,Ie[0],Ie[1],Ie[2],Math.max(0,F?.saturation??l.tune?.saturation??1)),K(`uBevel`,Math.max(l.bevel,2));let I=l.tune??{};K(`uRim`,.55*l.strength*(I.rim??1)),K(`uCaustic`,.08*l.strength*(I.caustic??1)),K(`uInner`,.1*l.strength*(I.inner??1)),K(`uTopRefl`,.3*l.strength*(I.reflection??1)),K(`uTopBase`,.02*l.strength*(I.reflection??1)),K(`uRimWidth`,Math.max(.05,I.rimWidth??1)),K(`uFresnel`,.02*(I.fresnel??1));let Le=l.reflection?T(l.reflection.height*n.reach,n.reachMin,Math.max(n.reachMin,n.reachMax)):0,Re=Math.max(.01,n.depth)*Math.max(1,Math.min(l.hx,l.hy,Le||1/0))/g;K(`uMirror`,T(n.line)*ae,n.band*ae,Re,T(n.dim)),K(`uSoft`,Math.max(0,n.soft)*Le/g);let ze=Math.max(n.near+n.mid+n.far,.001);K(`uSeen`,n.near/ze,n.mid/ze,n.far/ze,Math.max(0,n.gain)),K(`uBounce`,Math.max(0,n.bounce),T(n.tint)*re),K(`uFall`,Math.max(.05,n.fall)),K(`uUnder`,Math.max(0,n.under),Math.max(n.under+.001,n.underFull)),K(`uBendCurve`,Math.max(.05,I.bendCurve??1.6)),K(`uEdgeBand`,.35*Math.max(.05,I.bendDepth??1)),K(`uSaturation`,Math.max(0,I.saturation??1)),K(`uFrostEdge`,Math.max(.05,I.frostEdge??1)),K(`uShadow`,l.shadow*l.strength),K(`uShadowSoft`,l.shadowSoftness),K(`uShadowOffset`,l.shadowOffset),K(`uShadowFlush`,+!!l.shadowFlush),K(`uSurface`,...l.surface),K(`uColor`,...l.color),K(`uEdgeClear`,l.edgeClear),K(`uBorder`,...l.border??l.color);let Be=l.outline&&l.outline.alpha>0?Math.max(0,l.outline.width):0;K(`uBorderWidth`,l.border?(Math.max(0,l.borderWidth??1)+Be)/g:0),K(`uOutline`,...l.outline?.color??l.color,Be?T(l.outline.alpha):0),K(`uOutlineWidth`,Be/g),K(`uBorderAlpha`,T(l.borderAlpha??1));let{aim:Ve,mix:He}=wn(l);K(`uLightDir`,Math.cos(Ve),Math.sin(Ve)),K(`uLightMix`,He);let qe=l.glow??vn(e);K(`uGlow`,(qe?.x??0)/g,(qe?.y??0)/g,(qe?.r??0)/g,Math.max(0,qe?.amount??0)),K(`uGlowHalo`,qe?.halo?qe.halo.around===`blob`&&P?2:1:0,T(qe?.halo?.amount??0)),K(`uGlowBlob`,T(qe?.blob??1));let L=on.get(e),Je=l.lightOf&&l.lightOf!==e?on.get(l.lightOf):void 0;if(L&&(L.lent=!!Je),Je)L={...Je,x:Je.x+Je.sx-Je.bodyX-l.screenX,y:Je.y+Je.sy-l.screenY};else if(s.on&&l.pointerLight!==!1){if(!L){let t=Q(e);L={glow:{x:0,v:0},x:0,y:0,press:!1,key:!1,free:!!t&&getComputedStyle(t).pointerEvents===`none`,sx:0,sy:0,hx:0,hy:0,bodyX:0,blob:null,onBlob:!1,lent:!1},on.set(e,L)}L.sx=l.screenX+l.bodyX,L.sy=l.screenY,L.hx=l.hx,L.hy=l.hy,L.bodyX=l.bodyX,L.blob=P?{x:P.x,y:P.y,hx:P.hx,hy:P.hy}:null;let t=L.press||Z.id!==-1&&ln(e,L)&&un(e);t!==L.press&&(sn=!0,t&&(L.x=Z.x-l.screenX,L.y=Z.y-l.screenY,L.onBlob=cn(L)&&(Math.abs(Z.x-L.sx)>L.hx||Math.abs(Z.y-L.sy)>L.hy))),L.press=t}let R=L?Tn(L,l):null;R?K(`uLight`,R[0]/g,R[1]/g,R[2]/g,R[3]):K(`uLight`,0,0,1,0);let z=e.button===!0&&u.on?Mn.get(e):void 0,B=z?Math.min(4,z.length/On):0;K(`uNearCount`,B),B&&K(`uNearFade`,Math.max(.01,u.lightFade));for(let e=0;e<B;e++){let t=En[e];for(let n=0;n<t.length;n++){let r=e*On+n*4;K(t[n],z[r],z[r+1],z[r+2],z[r+3])}K(Dn[e],z[e*On+On-2],z[e*On+On-1])}for(let e of l.shows??[])K(`uShows`,e.x,e.y,e.w,e.h);if(y&&d.sent.length===G.length&&G.every((e,t)=>e===d.sent[t]))return;d.still=!S&&l.face&&l.face.bezel>0&&(l.face.share??1)>=1&&!((_?.tab?.lift??0)>0)&&Zn(d.sent)?d.still+1:0,d.sent=G.slice(),d.clear=!1;let Ye=qt(m,h);o.activeTexture(o.TEXTURE0);let Xe=!!_&&!se(l,f,B);x&&S?x.held=b(x.back,S.back.canvas,!0,ne,Xe,l.face?v.face:v.clear):o.bindTexture(o.TEXTURE_2D,x?.back.tex??De.back),x?.back.tex&&(Xe&&!S&&!x.levels&&(o.generateMipmap(o.TEXTURE_2D),d.still=0),(Xe||S)&&(x.levels=Xe)),o.activeTexture(o.TEXTURE1),x&&S?.front&&C?b(x.front,S.front.canvas,!1):o.bindTexture(o.TEXTURE_2D,te&&x?.front.tex||De.front),E&&fe?([E.pic,E.was]=[E.was,E.pic],o.activeTexture(o.TEXTURE5),b(E.next,D.canvas,!0)):E&&(o.activeTexture(E.since?o.TEXTURE5:o.TEXTURE2),b(E.since?E.next:E.pic,D.canvas,!0)),pe?.since&&(me>=1?Ce(pe):we(pe,me)),o.activeTexture(o.TEXTURE2),o.bindTexture(o.TEXTURE_2D,pe?.pic.tex||De.back);let V=Ge(l,f),Ze=V?Math.ceil(m/V)+1:0,Qe=V?Math.ceil(h/V)+1:0,$e=V>0&&je(Ze,Qe),H=Ue(Ke(l,B>0,$e));if(!H)return Tr(o.isContextLost()?void 0:null);We(H),jt(H);let et=qn.get(e);et&&!d.still&&(et.colours=0);let U=d.still>=Kn.after&&H.keptAt?$n(e,l,f,m,h,B):void 0,tt=U?.colours===3;if(H.reads&&!tt&&(o.uniform3f(H.keptAt,0,0,0),H.reads=!1),$e&&!tt){let e=1/(V*M.w),t=1/(V*M.h);o.activeTexture(o.TEXTURE3),o.bindTexture(o.TEXTURE_2D,De.front),o.bindFramebuffer(o.FRAMEBUFFER,M.fbo),o.invalidateFramebuffer(o.FRAMEBUFFER,[o.COLOR_ATTACHMENT0]),o.viewport(0,0,Ze,Qe),o.uniform4f(H.frostPassAt,1,V,e,t),o.uniform2f(H.origin,0,0),o.drawArrays(o.TRIANGLES,0,3),o.bindFramebuffer(o.FRAMEBUFFER,null),o.bindTexture(o.TEXTURE_2D,M.tex),o.uniform4f(H.frostPassAt,2,V,e,t),H.frostPassHeld=2}else H.frostPassHeld&&=(o.uniform4f(H.frostPassAt,0,1,0,0),0);U&&!tt&&(o.activeTexture(o.TEXTURE6),o.bindTexture(o.TEXTURE_2D_ARRAY,Oe),o.bindFramebuffer(o.FRAMEBUFFER,Jn),o.framebufferTextureLayer(o.FRAMEBUFFER,o.COLOR_ATTACHMENT0,U.tex,0,U.colours++),o.viewport(-U.x,-U.y,m,h),o.uniform3f(H.keptAt,U.colours,U.x,U.y),o.uniform2f(H.origin,-U.x,-U.y),o.drawArrays(o.TRIANGLES,0,3),o.bindFramebuffer(o.FRAMEBUFFER,null),H.reads=!0),(tt||H.reads)&&(tt&&(o.activeTexture(o.TEXTURE6),o.bindTexture(o.TEXTURE_2D_ARRAY,U.tex)),o.uniform3f(H.keptAt,tt?4:0,U?.x??0,U?.y??0),H.reads=tt);let nt=Wn(l,f,m,h,B,!!qe?.halo)??{x:0,y:0,w:m,h},rt=l.shows?Gn(l.shows,nt,f):[nt];o.uniform2f(H.origin,Ye.x,Ye.y),o.viewport(Ye.x,Ye.y,m,h),o.enable(o.SCISSOR_TEST);for(let e of rt)o.scissor(Ye.x+e.x,Ye.y+h-e.y-e.h,e.w,e.h),o.drawArrays(o.TRIANGLES,0,3);o.disable(o.SCISSOR_TEST),H.warm=!0,Nt.push({v:e,...Ye,w:m,h,only:rt}),e.canvas.settle=Vt,e.drawn?.()},tr=new WeakSet,nr=(...e)=>{try{er(...e)}catch(t){tr.has(e[0])||console.error(`[liquid-glass] a glass could not be drawn`,t),tr.add(e[0]);let n=[v.clear.canvas,v.face.canvas,D.canvas,k];for(let e of C.values())for(let t of[e.back,e.front])t&&n.push(t.canvas);for(let e of n)e.width=e.height=0;v.clear=h(),v.face=h(),D=h(),k=document.createElement(`canvas`),A=k.getContext(`2d`,{willReadFrequently:!0}),C.clear()}},rr=new Set,ir=e=>{let t=!1;for(let n of[...rr])n(e)?t=!0:rr.delete(n);return t},ar=!1,or=0,sr=e=>{let t=or?Math.min((e-or)/1e3,1/30):1/60;or=e,ar=ir(t),ar?requestAnimationFrame(sr):or=0},cr=()=>{!ar&&rr.size&&(ar=!0,requestAnimationFrame(sr))},lr=0,ur=0,dr=e=>{if(lr=0,$t)return;for(let e of W.keys()){let t=e.visible?St(Ct(e)):void 0;t?.ready===void 0&&t&&ze(t)&&V(t)}gt.clear();let t=ur?Math.min((e-ur)/1e3,1/30):1/60;ur=e;let n=Qt.matches,r=X.active&&!n?1:0,i=X.mix;X.mix+=(r-X.mix)*Math.min(1,t*6),Math.abs(X.mix-r)<.002&&(X.mix=r);let a=X.moved||X.mix!==i,o=X.slid;X.moved=X.slid=!1;let s=X.mix!==r;Te=Ee||s,ir(t)&&(s=Te=!0);let c=u.on;if(!c&&Mn.size){for(let e of Mn.keys())e.near=void 0,e.dirty=!0;Mn.clear()}let l=[],d=!1,f=!1,p=Pn;Pn=!1;for(let r of q){if(W.size&&Et(r,e)){r.visible&&(f=!0);continue}let i=r.step(t,n),u=Cn(r,t,n),m=i||u,h=fn(r,t,n),g=_n(r,t,n),_=h||g;(m||_)&&(s=Te=!0);let v=c&&r.button===!0;v&&r.visible!==Nn.has(r)&&(p=!0);let y=_e.delete(r);if(!r.visible)continue;let b=r.repaint===!0;if(r.around===`changed`){let e=O.get(r);e&&d?f=!0:(r.around=void 0,e&&(d=y=e.due=!0))}let x=o&&!a&&dn(r),S=a||o&&!x;if(x&&v&&(p=!0),m||_||r.dirty||b||S||y){let e=!(m||_||r.dirty||b||S),t=r.dirty;r.dirty=!1,r.repaint=!1;let n=!(m||_||t||b);if(v?l.push({v:r,refresh:t,repaint:m||t||b,kept:e,lightOnly:n}):nr(r,t,m||t||b,void 0,e,n),$t)return}}if(c&&(l.length||p)){let e=new Map;for(let t of l)e.set(t.v,t.v.lens(t.refresh));let{changed:t,regrouped:n}=zn(e);for(let r of l)nr(r.v,r.refresh,r.repaint||n.has(r.v),e.get(r.v),r.kept,r.lightOnly&&!t.has(r.v)&&!n.has(r.v));for(let r of t)r.visible&&!W.has(r)&&!l.some(e=>e.v===r)&&nr(r,!1,n.has(r),e.get(r))}if(Jt(s),sn&&(s=!0),sn=!1,s)for(let e of he)e.busy=!0;if(he.length=0,Ee=s,s)$();else{lr||(ur=0);let e=!1;for(let[t,n]of O)n.busy&&(n.busy=!1,n.due=!0,n.at=0,t.repaint=!0,e=!0);e&&$()}(_e.size||f)&&$(),lr||Zt();let m=W.size>0&&it();at&&!m&&dt(),at=m},$=()=>{!lr&&!$t&&(lr=requestAnimationFrame(dr))},fr=()=>{for(let e of q)e.dirty=!0;$()},pr={at:0,timer:0,boxes:new Set,beside:new Set},mr=()=>{let e=120-(performance.now()-pr.at);if(e>1){pr.timer=window.setTimeout(mr,e);return}pr.timer=0,pr.boxes.clear();let t=!1;for(let e of pr.beside)q.has(e)&&(e.around=`changed`,t=!0);pr.beside.clear(),t&&$()};window.addEventListener(`scroll`,e=>{let t=e.target instanceof Element?e.target:null;if(t&&O.size){if(!pr.boxes.has(t)){pr.boxes.add(t);let e;for(let[n,r]of O){if(!n.visible||!r.w||pr.beside.has(n)||t.contains(n.canvas))continue;e??=t.getBoundingClientRect();let i=n.canvas.getBoundingClientRect();e.right>i.left-r.reach&&e.left<i.right+r.reach&&e.bottom>i.top-r.reach&&e.top<i.bottom+r.reach&&(pr.beside.add(n),n.around=`moving`)}}pr.at=e.timeStamp,pr.timer||=window.setTimeout(mr,120)}},{passive:!0,capture:!0}),window.addEventListener(`pointermove`,e=>{e.pointerType===`mouse`&&(X.x=e.clientX,X.y=e.clientY,X.active=!0,X.moved=!0,$())},{passive:!0}),document.documentElement.addEventListener(`pointerleave`,()=>{X.active=!1,X.moved=!0,$()}),window.addEventListener(`pointerdown`,e=>{if(!l.on||e.button!==0||Qt.matches||!(e.target instanceof Node)||p.has(e))return;let t=null,n=null;for(let r of q){let i=Q(r);if(r.pull===!0&&i&&i.contains(e.target)&&!i.matches(`:disabled, [data-disabled], [aria-disabled="true"]`)){if(yn.get(r)?.by)return;(!n||n.contains(i))&&(t=r,n=i)}}if(!t||!n)return;let r=bn(t);if(!r.moved){let e=getComputedStyle(n).translate;r.own=!e||e===`none`?null:e.split(` `)}let i=xn(n,r);r.by={id:e.pointerId,x:e.clientX,y:e.clientY,nowX:e.clientX,nowY:e.clientY,cx:i.x,cy:i.y,lastX:i.x,lastY:i.y,size:Math.max(n.offsetWidth,n.offsetHeight)},r.driftX=r.driftY=0,t.held=!0,$()},{passive:!0,capture:!0}),window.addEventListener(`pointermove`,e=>{for(let t of yn.values())t.by?.id===e.pointerId&&(t.by.nowX=e.clientX,t.by.nowY=e.clientY,$())},{passive:!0,capture:!0});let hr=e=>{for(let[t,n]of yn)n.by?.id===e.pointerId&&(Sn(t,n),$())};window.addEventListener(`pointerup`,hr,{passive:!0,capture:!0}),window.addEventListener(`pointercancel`,hr,{passive:!0,capture:!0});let gr=()=>{X.moved=!0,$()};window.addEventListener(`pointermove`,e=>{s.on&&e.pointerId===Z.id&&(Z.x=e.clientX,Z.y=e.clientY,Z.over=e.target,X.slid=!0,$())},{passive:!0,capture:!0}),window.addEventListener(`pointerdown`,e=>{s.on&&e.button===0&&!p.has(e)&&(Z.x=e.clientX,Z.y=e.clientY,Z.over=e.target,Z.id=e.pointerId,gr())},{passive:!0,capture:!0});let _r=e=>{if(e.pointerId===Z.id){Z.id=-1,Z.over=null;for(let e of on.values())e.press=!1;gr()}};window.addEventListener(`pointerup`,_r,{passive:!0,capture:!0}),window.addEventListener(`pointercancel`,_r,{passive:!0,capture:!0}),window.addEventListener(`pointerdown`,e=>{if(e.button!==0||p.has(e)||!(e.target instanceof Node))return;let t=e.target instanceof Element?e.target.closest(pn):null,n=t&&!t.matches(`[data-disabled], [aria-disabled="true"]`)?t:null,r=null,i=null;for(let t of q){let a=Q(t);a&&!a.matches(`:disabled, [data-disabled], [aria-disabled="true"]`)&&((t.button===!0||t.flash?!(t.pressArea??a).contains(e.target):!n||t.choices===!1||!t.visible||!a.contains(n))||(!i||i.contains(a))&&(r=t,i=a))}let a=r&&gn(r,e.clientX,e.clientY,r.button===!0||r.flash?void 0:n??void 0);a&&(a.by=e.pointerId)},{passive:!0,capture:!0});let vr=e=>{for(let t of mn.values())t.by===e.pointerId&&(t.by=-1,$())};window.addEventListener(`pointerup`,vr,{passive:!0,capture:!0}),window.addEventListener(`pointercancel`,vr,{passive:!0,capture:!0});let yr=e=>{if(e.key!==` `&&e.key!==`Enter`)return;let t=e.type===`keydown`;if(t&&e.repeat)return;if(!t){for(let e of mn.values())e.key=!1;return $()}let n=document.activeElement;if(!n)return;let r=n.closest(pn),i=r&&!r.matches(`[data-disabled], [aria-disabled="true"]`)?r:null,a=null,o=null;for(let e of q){let t=Q(e);if(t&&!t.matches(`:disabled, [data-disabled], [aria-disabled="true"]`)){if(e.button===!0){if(!n.contains(e.canvas))continue;let t=gn(e);t&&(t.key=!0)}else i&&e.choices!==!1&&e.visible&&t.contains(i)&&(!o||o.contains(t))&&(a=e,o=t)}}if(a&&i){let e=i.getBoundingClientRect(),t=gn(a,e.left+e.width/2,e.top+e.height/2,i);t&&(t.key=!0)}$()};window.addEventListener(`keydown`,yr,!0),window.addEventListener(`keyup`,yr,!0),window.addEventListener(`focusout`,()=>{for(let e of mn.values())e.key=!1;$()},!0);let br=e=>{if(e.key!==` `&&e.key!==`Enter`)return;let t=e.type===`keydown`;if(t&&(!s.on||e.repeat))return;let n=document.activeElement;for(let[e,r]of on){let i=t&&!r.free&&!!n&&n.contains(e.canvas);i&&!r.key&&!r.press&&(r.x=r.bodyX,r.y=0),r.key=i}$()};window.addEventListener(`keydown`,br,!0),window.addEventListener(`keyup`,br,!0),window.addEventListener(`focusout`,()=>{for(let e of on.values())e.key=!1;$()},!0),new MutationObserver(fr).observe(document.documentElement,{attributes:!0,attributeFilter:[`class`,`data-theme`,`style`]}),new MutationObserver(fr).observe(document.body,{attributes:!0,attributeFilter:[`data-theme`],subtree:!0}),window.matchMedia(`(prefers-color-scheme: dark)`).addEventListener(`change`,fr),window.addEventListener(`resize`,fr,{passive:!0});let xr=new WeakSet,Sr=()=>{let e=h();return e.canvas.width=e.canvas.height=1,e},Cr=Sr(),wr=null;pe=e=>{if(xr.has(e))return!0;let t=o.getParameter(o.ACTIVE_TEXTURE);o.activeTexture(o.TEXTURE7),wr||o.bindTexture(o.TEXTURE_2D,wr=o.createTexture());try{return Cr.ctx.drawImage(e,0,0,1,1,0,0,1,1),o.texImage2D(o.TEXTURE_2D,0,o.RGBA,o.RGBA,o.UNSIGNED_BYTE,Cr.canvas),!o.isContextLost()}catch{return Cr=Sr(),!1}finally{o.activeTexture(t)}};let Tr=e=>{if(!$t){$t=!0,pe=null;for(let{v:e}of Nt)delete e.canvas.settle;Nt.length=0;for(let e of q)e.lost(),e.ctx.clearRect(0,0,e.canvas.width,e.canvas.height);for(let[e,t]of yn){let n=Q(e);e.held=!1,n&&t.moved&&(n.style.translate=``),n&&t.scaled&&(n.style.scale=``)}yn.clear(),cr(),fe=e}};a.addEventListener(`webglcontextlost`,()=>Tr(void 0));for(let e of me.splice(0))mt(e,!0);return f||mt([]),{prepare:mt,add:e=>{q.add(e),xr.add(e.canvas),Pn=!0,e.parts&&(mt(e.parts),xt(e)&&W.set(e,{since:0})),$()},remove:e=>{e.canvas.settle&&Vt(),delete e.canvas.shows,q.delete(e),Zt(),W.delete(e)&&dt(),on.delete(e),mn.delete(e),e.button===!0&&(Pn=!0,$()),Mn.delete(e),Nn.delete(e),e.near=void 0;let t=yn.get(e);if(t){yn.delete(e),e.held=!1;let n=Q(e);n&&t.moved&&(n.style.translate=``),n&&t.scaled&&(n.style.scale=``)}let n=O.get(e);n&&(O.delete(e),_e.delete(e),clearTimeout(n.timer),o.deleteTexture(n.pic.tex),o.deleteTexture(n.was.tex),o.deleteTexture(n.next.tex)),Qn(e);let r=de.get(e);r&&(de.delete(e),o.deleteTexture(r.back.tex),o.deleteTexture(r.front.tex))},wake:$,light:(e,t)=>{e.button===!0||t?.press?gn(e,void 0,void 0,void 0,t?.on,t?.press===!0&&e.button!==!0,t?.brief):gn(e,void 0,void 0,t?.on??Q(e)??void 0,void 0,!1,t?.brief)},lit:e=>(mn.get(e)?.glow.x??0)>.004||(on.get(e)?.glow.x??0)>.004,drive:e=>(rr.add(e),$t?cr():$(),()=>void rr.delete(e)),awaits:e=>[...W.keys()].some(t=>t.visible&&Q(t)===e),resolveColor:an}}var fe,pe=null,me=[];function D(...e){if(fe)return fe.prepare(e,!0);if(fe===null||me.some(t=>t.join()===e.join())||(me.push(e),me.length>1))return;let t=()=>void(me.length&&O()),n=()=>window.setTimeout(()=>typeof requestIdleCallback==`function`?requestIdleCallback(t,{timeout:4e3}):t(),1e3);document.readyState===`complete`?n():window.addEventListener(`load`,n,{once:!0})}var he=e=>(e.settle?.(),e);function O(){return typeof window>`u`?null:(fe===void 0&&(fe=de()),fe)}export{f as BUD,u as COHESION,se as DESIGN_HEIGHT,t as GLOW,i as GLOW_BRIEF,r as GLOW_SMALL,ee as GOOEY,p as HANDED_ON,s as LIGHT,te as MENU,n as MIRROR,C as MORPH,a as MORPH_GLOW,o as MORPH_GLOW_SMALL,l as PULL,m as QUICK,c as SPRINGS,x as TEMPO_CSS,D as announceGlass,pe as canRead,T as clamp,d as cohesionSoftness,O as getGlassEngine,_ as glassTempo,w as lerp,re as mixRgb,y as onGlassTempo,ie as rgbCss,S as rubberBand,v as setGlassTempo,he as settled,ne as smooth,e as stepSpring,oe as surfaceColorOf,b as tempoOf};