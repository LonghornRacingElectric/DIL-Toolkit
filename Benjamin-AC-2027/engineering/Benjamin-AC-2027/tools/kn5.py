"""Small, independent KN5 v5 writer for rigid meshes, in meters, Y up, +Z forward."""

from common import *
from io import BytesIO
from struct import pack
from PIL import Image, ImageDraw, ImageFont
from collections import OrderedDict


def font(n, bold=True):
    for name in (
        ["bahnschrift.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"]
        if bold
        else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"]
    ):
        try:
            return ImageFont.truetype(name, n)
        except OSError:
            pass
    return ImageFont.load_default(size=n)


def normal(x):
    v = np.asarray(x, dtype=float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-14)


def transform(position=(0, 0, 0), pitch=0, yaw=0):
    p, q = math.radians(pitch), math.radians(yaw)
    tx = np.array([[1, 0, 0], [0, math.cos(p), math.sin(p)], [0, -math.sin(p), math.cos(p)]])
    ty = np.array([[math.cos(q), 0, -math.sin(q)], [0, 1, 0], [math.sin(q), 0, math.cos(q)]])
    a = np.eye(4)
    a[:3, :3] = tx @ ty
    a[3, :3] = position
    return a


def image_bytes(image):
    b = BytesIO()
    image.convert("RGBA").save(b, format="DDS")
    return b.getvalue()


class Mesh:
    def __init__(self, mat, name, visible=True, render=True, shadow=True):
        self.mat = mat
        self.name = name
        self.parts = []
        self.visible = visible
        self.render = render
        self.shadow = shadow

    def add(self, pts, idx, normals=None, uv=None):
        p = np.reshape(pts, (-1, 3)).astype(float)
        ix = np.reshape(idx, (-1, 3)).astype(int)
        if normals is None:
            tri = p[ix]
            vec = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            n = np.zeros_like(p)
            for i in range(3):
                np.add.at(n, ix[:, i], vec)
            n = normal(n)
        else:
            n = np.broadcast_to(np.asarray(normals), p.shape).copy().astype(float)
            tri = p[ix]
            bad = np.sum(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) * n[ix[:, 0]], axis=1) < 0
            ix[bad] = ix[bad, ::-1]
        if uv is None:
            uv = np.zeros((len(p), 2)) + 0.5
        else:
            uv = np.reshape(uv, (-1, 2))
        if np.any(np.linalg.norm(n, axis=1) < 0.5):
            raise ValueError("Bad normals " + self.name)
        assert np.isfinite(p).all() and len(uv) == len(p)
        self.parts.append((p, n, uv, ix))

    def quad(self, a, b, c, d, n=None, uv=None):
        self.add(
            [a, b, c, d], [0, 1, 2, 0, 2, 3], n, [(0, 1), (1, 1), (1, 0), (0, 0)] if uv is None else uv
        )

    def box(self, center, size, rot=None):
        a, b, c = np.array(size) / 2
        t = np.array(
            [
                [-a, -b, -c],
                [a, -b, -c],
                [a, b, -c],
                [-a, b, -c],
                [-a, -b, c],
                [a, -b, c],
                [a, b, c],
                [-a, b, c],
            ]
        )
        if rot is not None:
            t = t @ rot[:3, :3]
        t += np.asarray(center)
        for q in ([0, 3, 2, 1], [4, 5, 6, 7], [0, 4, 7, 3], [1, 2, 6, 5], [3, 7, 6, 2], [0, 1, 5, 4]):
            self.quad(*t[q])

    def tube(self, start, end, r, n=12, r2=None, caps=True):
        a = np.array(start)
        b = np.array(end)
        z = normal(b - a)
        x = normal(np.cross([0.0, 1.0, 0.0] if abs(z[1]) < 0.9 else [1.0, 0.0, 0.0], z))
        y = np.cross(z, x)
        angle = np.arange(n) * math.tau / n
        vec = np.outer(np.cos(angle), x) + np.outer(np.sin(angle), y)
        r2 = r if r2 is None else r2
        u = a + vec * r
        v = b + vec * r2
        face = normal(vec + (r - r2) / np.linalg.norm(b - a) * z)
        ix = np.arange(n)
        j = (ix + 1) % n
        self.add(
            np.vstack((u, v)),
            np.vstack((np.stack([ix, j, j + n], 1), np.stack([ix, j + n, ix + n], 1))),
            np.vstack([face, face]),
        )
        if caps:
            for w, k, sign in [(u, a, -1), (v, b, 1)]:
                self.add(np.vstack([w, k]), np.stack([np.full(n, n), ix, j], 1), z * sign)

    def ring(self, profile, n=48):
        # X-axis of revolution. Profile goes from inboard tread edge towards outboard.
        a = np.arange(n) * math.tau / n
        ca, sa = np.cos(a), np.sin(a)
        i = np.arange(n)
        j = (i + 1) % n
        tri = np.vstack([np.stack((i, j, j + n), 1), np.stack((i, j + n, i + n), 1)])
        for (x, r), (xx, rr) in zip(profile, profile[1:]):

            def band(b, q):
                return np.column_stack([np.full(n, b), q * ca, q * sa])

            no = normal(
                band(
                    (r - rr) * np.sign(profile[-1][0] - profile[0][0] or 1),
                    (xx - x) * np.sign(profile[-1][0] - profile[0][0] or 1),
                )
            )
            self.add(np.vstack([band(x, r), band(xx, rr)]), tri, np.vstack([no, no]))

    def ellipsoid(self, center, radius, n=20):
        a = np.arange(n) * math.tau / n
        h = np.linspace(-math.pi / 2 + 0.0005, math.pi / 2 - 0.0005, n // 2 + 1)
        q = np.array(
            [[math.cos(v) * math.cos(u), math.sin(v), math.cos(v) * math.sin(u)] for v in h for u in a]
        )
        tri = []
        for i in range(n * (len(h) - 1)):
            j = i + 1 if i % n != n - 1 else i - n + 1
            tri.extend([[i, j, i + n], [j, j + n, i + n]])
        self.add(center + q * radius, tri, normal(q / radius))

    def data(self):
        if hasattr(self, "_data"):
            return self._data
        p, n, u, t = zip(*self.parts)
        ix = np.concatenate([v + o for v, o in zip(t, np.cumsum([0] + [len(v) for v in p[:-1]]))])
        p = np.concatenate(p)
        n = np.concatenate(n)
        u = np.concatenate(u)
        assert 0 < len(p) < 65536, (self.name, len(p))
        assert np.min(ix) >= 0 and np.max(ix) < len(p)
        tv = np.cross(n, [0, 1, 0])
        tv[np.abs(n[:, 1]) > 0.999] = [1, 0, 0]
        self._data = (np.column_stack([p, n, u, normal(tv)]).astype("<f4"), ix.astype("<u2"))
        return self._data


class Node:
    def __init__(self, name, mat=None):
        self.name = name
        self.mat = np.eye(4) if mat is None else mat
        self.children = []

    def child(self, name, origin=(0, 0, 0), **kw):
        m = Node(name, transform(origin, **kw))
        self.children.append(m)
        return m

    def mesh(self, mat, name=None, **kw):
        q = Mesh(mat, name or self.name + "_" + mat, **kw)
        self.children.append(q)
        return q


class Scene:
    def __init__(self):
        self.materials = OrderedDict()
        self.images = {}
        self.root = Node("FBX: Scene")

    def material(self, name, color, amb=0.36, dif=0.52, spec=0.12, exp=28, emit=0, shader="ksPerPixel"):
        pic = Image.new("RGB", (8, 8), color) if not isinstance(color, Image.Image) else color
        tex = name + ".dds"
        self.images[tex] = pic
        self.materials[name] = [
            shader,
            {
                "ksAmbient": amb,
                "ksDiffuse": dif,
                "ksSpecular": spec,
                "ksSpecularEXP": exp,
                "ksEmissive": (emit, emit, emit),
                "ksAlphaRef": 0,
            },
            tex,
        ]
        return name

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        out = BytesIO()
        write = out.write

        def num(x):
            write(pack("<i", int(x)))

        def txt(s):
            b = s.encode("utf8")
            num(len(b))
            write(b)

        write(b"sc6969")
        num(5)
        num(len(self.images))
        for k, v in self.images.items():
            num(1)
            txt(k)
            raw = image_bytes(v)
            num(len(raw))
            write(raw)
        num(len(self.materials))
        for k, (shader, props, tex) in self.materials.items():
            txt(k)
            txt(shader)
            write(pack("<BBi", 0, 0, 0))
            num(len(props))
            for name, param in props.items():
                txt(name)
                a = np.zeros(10, dtype="<f4")
                if isinstance(param, tuple):
                    a[3:6] = param
                else:
                    a[0] = param
                write(a.tobytes())
            if tex:
                num(1)
                txt("txDiffuse")
                num(0)
                txt(tex)
            else:
                num(0)
        count = [0, 0, 0]
        names = set()

        def save_node(node):
            if isinstance(node, Node):
                num(1)
                txt(node.name)
                num(len(node.children))
                write(b"\x01")
                write(node.mat.astype("<f4").tobytes())
                for x in node.children:
                    save_node(x)
            else:
                assert node.name not in names, node.name
                names.add(node.name)
                num(2)
                txt(node.name)
                num(0)
                write(pack("<4?", True, node.shadow, node.visible, False))
                vert, ix = node.data()
                num(len(vert))
                write(vert.tobytes())
                num(ix.size)
                write(ix.tobytes())
                num(list(self.materials).index(node.mat))
                num(0)
                mid = (vert[:, :3].min(axis=0) + vert[:, :3].max(axis=0)) * 0.5
                rad = np.linalg.norm(vert[:, :3] - mid, axis=1).max()
                write(pack("<6f?", 0.0, 0.0, *mid, rad, node.render))
                count[0] += 1
                count[1] += len(vert)
                count[2] += len(ix)

        save_node(self.root)
        print(path.name, "mesh, vertices, triangles", *count)
        path.write_bytes(out.getvalue())
