// Пламя, дым и пыль при сходе ракет: спрайты из покадровых листов anim/roblox/*_8x8_1024.png. Всё считается от времени, поэтому кадры можно рисовать в любом порядке.
export async function makeFx(T, S, J) {
  const N = 1400, tl = new T.TextureLoader(), tex = async n => { const t = await tl.loadAsync('/fx/' + n + '_8x8_1024.png'); t.colorSpace = T.NoColorSpace; t.flipY = false; t.premultiplyAlpha = false; t.generateMipmaps = true; return t; }, [A, B, C] = await Promise.all([tex('smoke'), tex('fire'), tex('dust')]);
  const g = new T.InstancedBufferGeometry(); g.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  const at = { c: 3, a: 4, k: 4, q: 4 }, V = {}; for (const n in at) { V[n] = new Float32Array(N * at[n]); g.setAttribute('i_' + n, new T.InstancedBufferAttribute(V[n], at[n]).setUsage(T.DynamicDrawUsage)); }
  // c центр; a ось вытяжения и длина (0 обычный спрайт); k размер, поворот, вид, кадр; q цвет и непрозрачность
  const m = new T.ShaderMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, blendSrcAlpha: T.OneFactor, blendDstAlpha: T.OneMinusSrcAlphaFactor, uniforms: { A: { value: A }, B: { value: B }, C: { value: C } },
    vertexShader: `attribute vec3 i_c;attribute vec4 i_a,i_k,i_q;varying vec2 uv0;varying vec4 col;varying float kind,fr,wz;void main(){uv0=position.xy;col=i_q;kind=i_k.z;fr=i_k.w;vec3 eye=vec3(inverse(viewMatrix)[3]),v=normalize(eye-i_c),r=vec3(viewMatrix[0][0],viewMatrix[1][0],viewMatrix[2][0]),u=vec3(viewMatrix[0][1],viewMatrix[1][1],viewMatrix[2][1]);vec3 p;if(i_a.w>0.){vec3 s=normalize(cross(i_a.xyz,v));p=i_c+i_a.xyz*(position.y*.5+.5)*i_a.w+s*position.x*i_k.x;}else{float c=cos(i_k.y),d=sin(i_k.y);vec2 e=vec2(c*position.x-d*position.y,d*position.x+c*position.y)*i_k.x;p=i_c+r*e.x+u*e.y;}wz=p.z;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
    fragmentShader: `uniform sampler2D A,B,C;varying vec2 uv0;varying vec4 col;varying float kind,fr,wz;
      vec4 cell(sampler2D t,float f){f=clamp(f,0.,63.);vec2 c=vec2(mod(f,8.),floor(f/8.)),q=clamp(vec2(uv0.x,-uv0.y)*.5+.5,.01,.99);return texture2D(t,(c+q)/8.);}
      vec4 two(sampler2D t){float f=floor(fr);return mix(cell(t,f),cell(t,f+1.),fr-f);}
      void main(){vec4 o;if(kind<.5){o=two(A);o.rgb=pow(o.rgb,vec3(2.2))*col.rgb;}else if(kind<1.5){o=two(B);o.rgb=pow(o.rgb,vec3(2.2))*col.rgb;}else if(kind<2.5){o=two(C);o.rgb=pow(o.rgb,vec3(2.2))*col.rgb;}
        else if(kind<3.5){float y=uv0.y*.5+.5,w=mix(.42,1.,smoothstep(0.,.16,y))*pow(1.-y,.55),x=abs(uv0.x)/max(w,.001),b=smoothstep(1.,.15,x)*smoothstep(0.,.03,y);float core=smoothstep(.75,.0,x)*pow(1.-y,1.6);gl_FragColor=vec4(mix(vec3(1.,.42,.10),vec3(1.,.86,.55),core)*col.rgb*(b*(.8+5.*core))*col.a,b*col.a*.55);return;}
        else {float d=length(uv0);float b=pow(max(0.,1.-d),2.6);gl_FragColor=vec4(col.rgb*b*col.a,0.);return;}
        float a=o.a*col.a*smoothstep(-.05,.55,wz);if(a<.003)discard;gl_FragColor=vec4(o.rgb*a,a);}` });
  const mesh = new T.Mesh(g, m); mesh.frustumCulled = false; mesh.renderOrder = 5; S.add(mesh);
  const light = new T.PointLight(new T.Color(1, .55, .22), 0, 40, 1.6); S.add(light);
  const rnd = s => { let x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }, wind = [1.1, .7, .12], list = [];
  const add = (c, size, rot, kind, fr, col, a, ax, len) => list.push({ c, size, rot, kind, fr, col, a, ax, len });
  function build(t) {
    list.length = 0; let L = 0, lp = null;
    J.launch.forEach(([t0, p, d, acc], n) => {
      const e = t - t0; if (e < 0) return; const s = x => acc / 2 * x * x, at = (x, k = 0) => [0, 1, 2].map(i => p[i] + d[i] * (s(x) + k)), D = d.map(x => -x), H = n * 1000;
      // струя у сопла
      if (e < 3) { const w = .86 + .14 * Math.sin(t * 190 + n) + .1 * rnd(Math.floor(t * 120) + H), c = at(e, .05), gr = Math.min(1, e / .05); add(c, .34 * gr * w, 0, 3, 0, [9, 9, 9], 1, D, (2.6 + Math.min(1.6, e * 4)) * w * gr); add(c.map((x, i) => x + D[i] * .7), 2.6 * w * gr, 0, 4, 0, [3.2, 1.25, .35], .55 + .25 * w); if (e < .9 && (!lp || e < .5)) { L = 420 * gr * Math.max(0, 1 - e / .9) * w; lp = c.map((x, i) => x + D[i] * 1.3); } }
      // дымный след
      for (let i = 0; i < 190; i++) { const l = i < 110 ? (i + rnd(i + H)) * .42 : 46 + (i - 110 + rnd(i + H)) * 1.25, b = Math.sqrt(2 * l / acc), a = e - b; if (a < .012 || a > 5.2) continue; const v = Math.min(1, b / .35), r = .34 + (1.25 + .8 * rnd(i + H + .3)) * (1 - Math.exp(-a / 1.15)), q = at(b, -.5), drag = 1 - Math.exp(-a / .22), k = 3.4 * drag * (1 - .55 * v), o = [rnd(i + H + .1) - .5, rnd(i + H + .7) - .5, rnd(i + H + .9) - .5]; add([0, 1, 2].map(j => q[j] + D[j] * k + o[j] * (.25 + 1.25 * a / (1 + a)) + wind[j] * a), r, 6.28 * rnd(i + H + .5) + a * .25 * (rnd(i + H + .6) - .5), 0, 6 + 34 * Math.min(1, a / 3.6), hot(a, [1.75, 1.72, 1.68], .16), .80 * Math.min(1, a / .05) * Math.pow(Math.max(0, 1 - a / 5.2), 1.3)); }
      // выхлоп за машиной: бьёт назад и вниз, стелется по земле
      for (let i = 0; i < 58; i++) { const b = .30 * rnd(i + H + 11.3), a = e - b; if (a < .01 || a > 6.4) continue; const r = .55 + (1.5 + 1.5 * rnd(i + H + 12)) * (1 - Math.exp(-a / 1.0)), sp = (5 + 9 * rnd(i + H + 13)) * (1 - Math.exp(-a / .42)), y = (rnd(i + H + 14) - .5) * 1.5, q = at(b), dir = [D[0] + y * D[1] * -1.2 + y * .9, D[1], D[2]]; const c = [0, 1, 2].map(j => q[j] + dir[j] * sp * .8 + wind[j] * a * .9); const g0 = .42 * r; if (c[2] < g0) { const h = g0 - c[2]; c[1] += h * .85 * Math.sign(D[1]); c[0] += h * y * 1.2; c[2] = g0 + .25 * r * rnd(i + H + 15); } c[2] += .22 * a; add(c, r, 6.28 * rnd(i + H + 16) + a * .2 * (rnd(i + H + 17) - .5), 0, 5 + 38 * Math.min(1, a / 5), hot(a, [1.62, 1.53, 1.40], .13), .74 * Math.min(1, a / .06) * Math.pow(Math.max(0, 1 - a / 6.4), 1.25)); }
      // пыль с земли
      for (let i = 0; i < 15; i++) { const b = .06 + .2 * rnd(i + H + 21), a = e - b; if (a < 0 || a > 5.5) continue; const y = (rnd(i + H + 22) - .5) * 2, k = 1 - Math.exp(-a / .6), r = 1.0 + 2.1 * k; add([p[0] + y * 4.4 * k + wind[0] * a * .8, p[1] + Math.sign(D[1]) * (1.6 + 5.5 * k * rnd(i + H + 23)) + wind[1] * a * .8, r * .62], r, (rnd(i + H + 24) - .5) * .3, 2, 4 + 44 * Math.min(1, a / 5), [1.05, .92, .74], .62 * Math.pow(Math.max(0, 1 - a / 5.5), 1.2)); }
      // вспышка в первые мгновения
      for (let i = 0; i < 9; i++) { const b = .02 * i, a = e - b; if (a < 0 || a > .34) continue; const q = at(b); add([0, 1, 2].map(j => q[j] + D[j] * (1.2 + 9 * a) + (rnd(i + H + 31 + j) - .5) * .7), .55 + 2.4 * a, 6.28 * rnd(i + H + 35), 1, 8 + 100 * a, [5.5, 3.6, 2.0], .85 * (1 - a / .34)); }
    });
    light.intensity = L; if (lp) light.position.set(...lp); return list;
  }
  const hot = (a, c, k) => { const h = Math.exp(-a / k); return [c[0] + 6 * h, c[1] + 2.4 * h, c[2] + .7 * h]; };      // у самого сопла дым светится от пламени
  return { update(f, s, cam) {
    const t = J.t[f] + s / (J.fps * J.sub * 2), L = build(t), e = cam.matrixWorld.elements, o = [e[12], e[13], e[14]]; for (const q of L) q.z = (q.c[0] - o[0]) ** 2 + (q.c[1] - o[1]) ** 2 + (q.c[2] - o[2]) ** 2 + (q.kind > 2.5 ? -30 : 0); L.sort((a, b) => b.z - a.z); const n = Math.min(N, L.length);
    for (let i = 0; i < n; i++) { const q = L[L.length - n + i]; V.c.set(q.c, i * 3); V.a.set(q.len ? [...q.ax, q.len] : [0, 0, 1, 0], i * 4); V.k.set([q.size, q.rot, q.kind, q.fr], i * 4); V.q.set([...q.col, Math.max(0, Math.min(1, q.a))], i * 4); }
    for (const k in at) g.attributes['i_' + k].needsUpdate = true; g.instanceCount = n; mesh.visible = n > 0;
  } };
}
