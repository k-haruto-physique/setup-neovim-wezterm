"""1 コマごとの絵の計算（1080x1920・ぼかし＋明るさの調整）を、numpy と GPU（OpenGL）で比べる見本。

入れる物: pip install moderngl（1MB 未満）。流し方: python gpu/frame_sample.py
自分の道具へ移す時は、Gpu クラスの形（部品は最初に 1 回だけ作る → コマごとに run）を写し、FIN・BLUR の計算を差し替える。
"""
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
import moderngl
import numpy as np
from PIL import Image

W, H, S = 1080, 1920, 1.0
R1, R2, R3 = 18, 2, 12  # 元の画素での半径（4.5s・0.5s・3s を 1/4 の絵で使う形に合わせる）
F = np.float32
rng = np.random.default_rng(1)
small = rng.integers(40, 230, (120, 68, 3), np.uint8)
img = np.asarray(Image.fromarray(small).resize((W, H), Image.BICUBIC)).copy()
img[..., 0] = np.clip(img[..., 0].astype(int) + 60, 0, 255)


def box(v, r):
    r = max(1, int(round(r)))
    for ax in (0, 1):
        c = np.cumsum(np.pad(v, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge").astype(np.float64), ax)
        n = c.shape[ax]
        v = ((np.take(c, range(2 * r + 1, n), ax) - np.take(c, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)).astype(F)
    return v


def cpu(im):
    a = np.asarray(im, F) / 255
    L = a @ np.array([.299, .587, .114], F)
    skin = np.clip((a[..., 0] - a[..., 2] - .16) / .12, 0, 1)

    def q(v, r):
        s = v.reshape(H // 4, 4, W // 4, 4).mean((1, 3))
        return np.asarray(Image.fromarray(box(box(s, r / 4), r / 4)).resize((W, H), Image.BILINEAR))
    w = q(skin, R1); base = q(L * skin, R1) / np.maximum(w, .02); low = q(L * skin, R2) / np.maximum(q(skin, R2), .02)
    d = np.clip(.5 * (low - base), -.06, .04) * skin * np.clip((q(skin, R3) - .8) / .18, 0, 1)
    return (np.clip(a * ((L + d + .01) / (L + .01))[..., None], 0, 1) * 255).astype(np.uint8)


VS = "#version 330\nin vec2 p;out vec2 uv;void main(){uv=p*.5+.5;gl_Position=vec4(p,0.,1.);}"
DOWN = """#version 330
uniform sampler2D t;in vec2 uv;out vec4 o;void main(){vec4 s=vec4(0.);ivec2 b=ivec2(gl_FragCoord.xy)*4;
for(int y=0;y<4;y++)for(int x=0;x<4;x++){vec3 a=texelFetch(t,b+ivec2(x,y),0).rgb;float k=clamp((a.r-a.b-.16)/.12,0.,1.);
s+=vec4(k,dot(a,vec3(.299,.587,.114))*k,0.,0.);}o=s/16.;}"""
BLUR = """#version 330
uniform sampler2D t;uniform ivec2 d;uniform int r;out vec4 o;void main(){ivec2 z=textureSize(t,0)-1;vec4 s=vec4(0.);
for(int i=-r;i<=r;i++)s+=texelFetch(t,clamp(ivec2(gl_FragCoord.xy)+d*i,ivec2(0),z),0);o=s/float(2*r+1);}"""
FIN = """#version 330
uniform sampler2D t,b1,b2,b3;in vec2 uv;out vec4 o;void main(){vec3 a=texelFetch(t,ivec2(gl_FragCoord.xy),0).rgb;
float L=dot(a,vec3(.299,.587,.114)),k=clamp((a.r-a.b-.16)/.12,0.,1.);vec2 p=texture(b1,uv).rg,l=texture(b2,uv).rg;
float d=clamp(.5*(l.g/max(l.r,.02)-p.g/max(p.r,.02)),-.06,.04)*k*clamp((texture(b3,uv).r-.8)/.18,0.,1.);
o=vec4(floor(clamp(a*((L+d+.01)/(L+.01)),0.,1.)*255.)/255.,1.);}"""


class Gpu:
    def __init__(self):
        self.c = c = moderngl.create_standalone_context()
        vb = c.buffer(np.array([-1, -1, 3, -1, -1, 3], F).tobytes())
        self.p = {n: c.program(vertex_shader=VS, fragment_shader=s) for n, s in (("down", DOWN), ("blur", BLUR), ("fin", FIN))}
        self.v = {n: c.vertex_array(p, [(vb, "2f", "p")]) for n, p in self.p.items()}
        self.src = c.texture((W, H), 3, alignment=1)
        self.t = [c.texture((W // 4, H // 4), 4, dtype="f4") for _ in range(5)]
        self.f = [c.framebuffer([t]) for t in self.t]
        self.out = c.framebuffer([c.texture((W, H), 3, alignment=1)])
        for n, u in (("t", 0), ("b1", 1), ("b2", 2), ("b3", 3)):
            self.p["fin"][n].value = u

    def run(self, im):
        self.src.write(im.tobytes()); self.src.use(0); self.f[0].use(); self.v["down"].render()
        for k, r in ((1, R1), (2, R2), (3, R3)):
            a = 0
            for i, d in enumerate(((1, 0), (0, 1)) * 2):
                b = 4 if i % 2 == 0 else k
                self.t[a].use(0); self.p["blur"]["d"].value = d; self.p["blur"]["r"].value = max(1, round(r / 4)); self.f[b].use(); self.v["blur"].render(); a = b
        self.src.use(0)
        for k in (1, 2, 3):
            self.t[k].use(k)
        self.out.use(); self.v["fin"].render()
        return np.frombuffer(self.out.read(components=3, alignment=1), np.uint8).reshape(H, W, 3)


def bench(name, fn, n):
    fn(img)
    t, c = time.perf_counter(), time.process_time()
    for _ in range(n):
        r = fn(img)
    dt, dc = (time.perf_counter() - t) / n, (time.process_time() - c) / n
    print(f"{name}: 1 コマ {dt*1000:.0f}ms・CPU 時間 {dc*1000:.0f}ms")
    return r


g = Gpu()
print("使った GPU:", g.c.info["GL_RENDERER"])
A = bench("numpy（今の書き方）", cpu, 6)
B = bench("GPU（OpenGL）", g.run, 60)
d = np.abs(A.astype(int) - B.astype(int))
print(f"2 つの絵の差（0〜255）: 平均 {d.mean():.2f}・最大 {d.max()}")
