/* Растеризатор и лучи затенения. Сборка: см. native.py */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

/* tri: n*3 вершин (x, y, depth, invw). Меньшая depth выигрывает. Барицентрические с поправкой на перспективу. */
void raster(const double *tri, int n, int W, int H, float *zbuf, int *idbuf, float *bary, double eps) {
    for (int t = 0; t < n; t++) {
        const double *a = tri + t * 12, *b = a + 4, *c = a + 8;
        double area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
        if (fabs(area) < 1e-12) continue;
        double mnx = fmin(a[0], fmin(b[0], c[0])), mxx = fmax(a[0], fmax(b[0], c[0]));
        double mny = fmin(a[1], fmin(b[1], c[1])), mxy = fmax(a[1], fmax(b[1], c[1]));
        int x0 = (int)floor(mnx - 1), x1 = (int)ceil(mxx + 1), y0 = (int)floor(mny - 1), y1 = (int)ceil(mxy + 1);
        if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > W - 1) x1 = W - 1; if (y1 > H - 1) y1 = H - 1;
        double la = hypot(c[0] - b[0], c[1] - b[1]), lb = hypot(a[0] - c[0], a[1] - c[1]), lc = hypot(b[0] - a[0], b[1] - a[1]);
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            double px = x + .5, py = y + .5;
            double w0 = ((b[0] - px) * (c[1] - py) - (b[1] - py) * (c[0] - px)) / area;
            double w1 = ((c[0] - px) * (a[1] - py) - (c[1] - py) * (a[0] - px)) / area;
            double w2 = 1. - w0 - w1;
            /* eps: запас в точках за краем треугольника */
            double k = fabs(area);
            if (w0 * k / (la + 1e-12) < -eps || w1 * k / (lb + 1e-12) < -eps || w2 * k / (lc + 1e-12) < -eps) continue;
            double inside = fmin(w0, fmin(w1, w2));
            double q0 = w0, q1 = w1, q2 = w2;
            if (inside < 0) { q0 = q0 < 0 ? 0 : q0; q1 = q1 < 0 ? 0 : q1; q2 = q2 < 0 ? 0 : q2; double s = q0 + q1 + q2; q0 /= s; q1 /= s; q2 /= s; }
            double z = q0 * a[2] + q1 * b[2] + q2 * c[2];
            if (eps > 0 && inside < 0) z += 1e6; /* точка внутри треугольника важнее запаса соседа */
            int i = y * W + x;
            if (z < zbuf[i]) {
                zbuf[i] = (float)z; idbuf[i] = t;
                double e0 = q0 * a[3], e1 = q1 * b[3], e2 = q2 * c[3], s = e0 + e1 + e2;
                bary[i * 3] = (float)(e0 / s); bary[i * 3 + 1] = (float)(e1 / s); bary[i * 3 + 2] = (float)(e2 / s);
            }
        }
    }
}

typedef struct { float lo[3], hi[3]; int left, start, count; } Node;
static Node *nodes; static int nn; static float *T; static int *order; static float *cent;

static void bounds(Node *nd, int s, int c) {
    for (int k = 0; k < 3; k++) { nd->lo[k] = 1e30f; nd->hi[k] = -1e30f; }
    for (int i = s; i < s + c; i++) { const float *t = T + order[i] * 9;
        for (int v = 0; v < 3; v++) for (int k = 0; k < 3; k++) { float q = t[v * 3 + k]; if (q < nd->lo[k]) nd->lo[k] = q; if (q > nd->hi[k]) nd->hi[k] = q; } }
}
static void build(int id, int s, int c) {
    Node *nd = &nodes[id]; bounds(nd, s, c); nd->start = s; nd->count = c; nd->left = -1;
    if (c <= 4) return;
    float lo[3] = {1e30f, 1e30f, 1e30f}, hi[3] = {-1e30f, -1e30f, -1e30f};
    for (int i = s; i < s + c; i++) for (int k = 0; k < 3; k++) { float q = cent[order[i] * 3 + k]; if (q < lo[k]) lo[k] = q; if (q > hi[k]) hi[k] = q; }
    int ax = 0; for (int k = 1; k < 3; k++) if (hi[k] - lo[k] > hi[ax] - lo[ax]) ax = k;
    float mid = (lo[ax] + hi[ax]) / 2; int i = s, j = s + c - 1;
    while (i <= j) { if (cent[order[i] * 3 + ax] < mid) i++; else { int t = order[i]; order[i] = order[j]; order[j] = t; j--; } }
    int m = i - s; if (m == 0 || m == c) m = c / 2;
    int l = nn; nn += 2; nd->left = l; build(l, s, m); build(l + 1, s + m, c - m);
}
static int hit(const float *o, const float *d, const float *inv, float tmax) {
    int st[128], sp = 0; st[sp++] = 0;
    while (sp) {
        Node *nd = &nodes[st[--sp]]; float t0 = 0, t1 = tmax; int miss = 0;
        for (int k = 0; k < 3; k++) { float a = (nd->lo[k] - o[k]) * inv[k], b = (nd->hi[k] - o[k]) * inv[k];
            if (a > b) { float q = a; a = b; b = q; } if (a > t0) t0 = a; if (b < t1) t1 = b; if (t0 > t1) { miss = 1; break; } }
        if (miss) continue;
        if (nd->left >= 0) { st[sp++] = nd->left; st[sp++] = nd->left + 1; continue; }
        for (int i = nd->start; i < nd->start + nd->count; i++) {
            const float *t = T + order[i] * 9;
            float e1[3] = {t[3] - t[0], t[4] - t[1], t[5] - t[2]}, e2[3] = {t[6] - t[0], t[7] - t[1], t[8] - t[2]};
            float p[3] = {d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]};
            float det = e1[0] * p[0] + e1[1] * p[1] + e1[2] * p[2]; if (fabsf(det) < 1e-9f) continue;
            float f = 1.f / det, s[3] = {o[0] - t[0], o[1] - t[1], o[2] - t[2]};
            float u = f * (s[0] * p[0] + s[1] * p[1] + s[2] * p[2]); if (u < 0 || u > 1) continue;
            float q[3] = {s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]};
            float v = f * (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]); if (v < 0 || u + v > 1) continue;
            float tt = f * (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]); if (tt > 1e-4f && tt < tmax) return 1;
        }
    }
    return 0;
}
/* доля открытого неба: nrays лучей по косинусу вокруг нормали */
void ao(const float *tris, int ntri, const float *pts, const float *nrm, int npts, int nrays, float maxd, float *out) {
    T = (float *)tris; nodes = malloc(sizeof(Node) * (ntri * 2 + 4)); order = malloc(sizeof(int) * ntri); cent = malloc(sizeof(float) * ntri * 3);
    for (int i = 0; i < ntri; i++) { order[i] = i; for (int k = 0; k < 3; k++) cent[i * 3 + k] = (tris[i * 9 + k] + tris[i * 9 + 3 + k] + tris[i * 9 + 6 + k]) / 3; }
    nn = 1; build(0, 0, ntri);
#pragma omp parallel for schedule(dynamic, 256)
    for (int i = 0; i < npts; i++) {
        const float *n = nrm + i * 3; float a[3] = {fabsf(n[0]) < .9f ? 1 : 0, fabsf(n[0]) < .9f ? 0 : 1, 0}, b1[3], b2[3];
        b1[0] = a[1] * n[2] - a[2] * n[1]; b1[1] = a[2] * n[0] - a[0] * n[2]; b1[2] = a[0] * n[1] - a[1] * n[0];
        float l = sqrtf(b1[0] * b1[0] + b1[1] * b1[1] + b1[2] * b1[2]); for (int k = 0; k < 3; k++) b1[k] /= l + 1e-12f;
        b2[0] = n[1] * b1[2] - n[2] * b1[1]; b2[1] = n[2] * b1[0] - n[0] * b1[2]; b2[2] = n[0] * b1[1] - n[1] * b1[0];
        unsigned h = (unsigned)i * 2654435761u; float jit = (h % 10000) / 10000.f;
        float o[3]; for (int k = 0; k < 3; k++) o[k] = pts[i * 3 + k] + n[k] * .012f;
        int open = 0;
        for (int r = 0; r < nrays; r++) {
            float u = (r + .5f) / nrays, ph = (r * .61803398875f + jit) * 6.2831853f, sq = sqrtf(u), z = sqrtf(1 - u);
            float d[3], inv[3]; for (int k = 0; k < 3; k++) { d[k] = b1[k] * sq * cosf(ph) + b2[k] * sq * sinf(ph) + n[k] * z; inv[k] = 1.f / (fabsf(d[k]) < 1e-8f ? 1e-8f : d[k]); }
            if (!hit(o, d, inv, maxd)) open++;
        }
        out[i] = (float)open / nrays;
    }
    free(nodes); free(order); free(cent);
}
