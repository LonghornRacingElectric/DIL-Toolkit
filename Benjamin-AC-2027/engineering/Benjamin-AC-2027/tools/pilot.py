"""A small helmeted driver designed for Benjamin's cockpit. No external meshes."""

from kn5 import *


def dome(mesh, center, r, az0, az1, el0, el1, n=32, m=12):
    az = np.radians(np.linspace(az0, az1, n + 1))
    el = np.radians(np.linspace(el0, el1, m + 1))
    unit = np.array(
        [(math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)) for e in el for a in az]
    )
    ids = np.arange((n + 1) * m)
    i = ids[ids % (n + 1) < n]
    j = i + n + 1
    mesh.add(
        unit * r + center,
        np.vstack([np.stack([i, i + 1, j + 1], 1), np.stack([i, j + 1, j], 1)]),
        normal(unit / r),
    )


def pilot(scene):
    scene.material("suit", "#1c2631", 0.32, 0.36, 0.07, 15)
    scene.material("fabric", "#3a4854", 0.38, 0.30, 0.06, 20)
    scene.material("visor", "#102739", 0.27, 0.28, 0.7, 36)
    scene.material("ceramic", "#d6d8d4", 0.34, 0.28, 0.19, 43)
    scene.material("strap", "#aa1d08", 0.37, 0.32, 0.08, 22)
    scene.material("cuff", "#f44c09", 0.33, 0.25, 0.08, 18)
    root = scene.root.child("B27_PILOT")
    g = {
        k: root.mesh(k, "PILOT_" + k)
        for k in ("suit", "fabric", "ceramic", "visor", "amber", "graphite", "billet", "cuff", "strap")
    }
    # Torso and head are independent of the cockpit first-person view.
    g["suit"].tube([0, 0.26, -0.133], [0, 0.588, -0.227], 0.116, 22, 0.147)
    g["suit"].ellipsoid([0, 0.561, -0.213], [0.211, 0.105, 0.107], 26)
    g["fabric"].ellipsoid([0, 0.272, -0.092], [0.179, 0.098, 0.159])
    g["graphite"].tube([0, 0.61, -0.217], [0, 0.726, -0.232], 0.078, 18)
    g["graphite"].ellipsoid([0, 0.63, -0.247], [0.174, 0.05, 0.125])
    for si in [1, -1]:
        g["suit"].tube([si * 0.077, 0.254, -0.087], [si * 0.114, 0.29, 0.246], 0.079, 16, 0.068)
        g["fabric"].tube([si * 0.084, 0.614, -0.153], [si * 0.141, 0.53, -0.145], 0.027, 10)
        # Shoulder belts and buckle
        g["strap"].tube([si * 0.117, 0.636, -0.251], [si * 0.078, 0.615, -0.107], 0.026, 10)
        g["strap"].tube([si * 0.078, 0.615, -0.107], [si * 0.054, 0.464, -0.06], 0.023, 10)
        g["strap"].tube([si * 0.054, 0.464, -0.06], [si * 0.034, 0.34, 0.015], 0.023, 10)
        g["strap"].tube([si * 0.036, 0.34, 0.015], [si * 0.185, 0.26, -0.02], 0.019, 10)
        g["billet"].box([si * 0.064, 0.493, -0.065], [0.049, 0.024, 0.017], transform(pitch=-20))
    g["graphite"].tube([0, 0.351, -0.01], [0, 0.351, 0.028], 0.044, 12)
    g["billet"].tube([0, 0.351, 0.029], [0, 0.351, 0.032], 0.023, 12)
    c = np.array([0, 0.816, -0.236])
    g["ceramic"].ellipsoid(c, [0.132, 0.156, 0.163], 40)
    dome(g["cuff"], c, (0.134, 0.158, 0.165), -180, 180, 19, 36, 44, 5)
    dome(g["graphite"], c, (0.135, 0.159, 0.166), -180, 180, 15, 19, 44, 3)
    dome(g["graphite"], c, (0.136, 0.158, 0.169), -92, 92, -18, 16, 32, 8)
    dome(g["visor"], c, (0.137, 0.159, 0.171), -84, 84, -14, 12, 36, 8)
    dome(g["amber"], c, (0.134, 0.158, 0.165), -180, 180, -53, -35, 44, 5)
    g["graphite"].ellipsoid([0, 0.699, -0.219], [0.109, 0.022, 0.13], 24)
    for si, name in [(1, "L"), (-1, "R")]:
        g["graphite"].tube([si * 0.135, 0.81, -0.237], [si * 0.14, 0.81, -0.237], 0.021, 16)
        g["billet"].tube([si * 0.14, 0.81, -0.237], [si * 0.142, 0.81, -0.237], 0.009, 12)
        # Each segment has its local +Z pointing at the next joint.
        shoulder = np.array([si * 0.172, 0.585, -0.217])
        hand = np.array([si * 0.131, 0.531, 0.224])
        axis = normal(hand - shoulder)
        dist = np.linalg.norm(hand - shoulder)
        reach = (dist * dist + 0.253**2 - 0.255**2) / (2 * dist)
        pole = np.array([si * 0.32, -1.0, -0.21])
        elbow = (
            shoulder
            + axis * reach
            + normal(pole - axis * np.dot(pole, axis)) * math.sqrt(0.253**2 - reach**2)
        )

        def segment(joint, p, q):
            n = root.child("B27_" + joint + "_" + name, p)
            z = normal(q - p)
            x = normal(np.cross([0, 1, 0], z))
            n.mat[:3, :3] = np.array([x, np.cross(z, x), z])
            return n

        arm = segment("BICEPS", shoulder, elbow)
        sleeve = arm.mesh("suit", "ARM_" + name)
        sleeve.ellipsoid((0, 0, 0), (0.056, 0.072, 0.069))
        sleeve.tube((0, 0, 0), (0, 0, 0.253), 0.062, 14, 0.044)
        arm.mesh("fabric", "BAND_" + name).tube((0, 0, 0.040), (0, 0, 0.103), 0.062, 14, 0.056)
        arm.mesh("cuff", "TRIM_" + name).tube((0, 0, 0.108), (0, 0, 0.122), 0.056, 14, 0.055)
        arm = segment("WRIST", elbow, hand)
        sleeve = arm.mesh("suit", "FOREARM_" + name)
        sleeve.ellipsoid((0, 0, 0), (0.049, 0.049, 0.049))
        sleeve.tube((0, 0, 0), (0, 0, 0.26), 0.048, 16, 0.034)
        arm.mesh("cuff", "SLEEVE_" + name).tube((0, 0, 0.181), (0, 0, 0.215), 0.041, 14, 0.038)
        arm.mesh("graphite", "GLOVE_" + name).ellipsoid((0, 0, 0.255), (0.043, 0.046, 0.057))
        arm.mesh("ceramic", "GLOVETRIM_" + name).tube((0, 0, 0.219), (0, 0, 0.227), 0.038, 14)
