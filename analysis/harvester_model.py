#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-P-2.0
# Copyright 2026 Christopher Boodoosingh
# TriniCell. Distributed without any express or implied warranty.
"""First-order model of the TriniCell linear electromagnetic harvester.

What it does
  1. Magnet field of the shuttle from closed-form cuboid magnet expressions (magpylib).
  2. Flux linkage of each flat coil against shuttle position, giving the EMF constant K(s) = d(lambda)/ds.
  3. Coil resistance from winding window, turns and copper fill.
  4. Eddy-current drag of the titanium base and lid, and of sheet metal placed against the
     housing (thin-sheet estimate).
  5. Time-stepped motion of the free shuttle with sliding friction and end stops under a
     prescribed housing acceleration. The coils feed either a matched resistor (the most AC
     power the winding can deliver) or a diode rectifier charging a fixed-voltage reservoir:
     a two-diode voltage doubler (one diode drop) or a four-diode bridge (two drops).
  6. Stray field above the lid and in the plane of the module, and the pull of a soft-magnetic
     shield foil.

What it is not
  A substitute for a prototype. No measured data went into it. Gait is replaced by simple
  test waveforms. Coil inductance, shuttle tilt, diode leakage and converter losses are ignored,
  and the rectified figures assume the charger holds the reservoir at the best voltage.

Run:  python3 harvester_model.py            (needs numpy, scipy, magpylib 5 or later)
All lengths in millimetres unless a name ends in _m. z is measured from the outside of the base.
"""
import math
import sys
import numpy as np
import magpylib as magpy
from scipy.interpolate import RegularGridInterpolator

MU0 = 4e-7 * math.pi
G = 9.81
BR = 1.43            # T, N52 remanence (typical 1.43 to 1.48)
RHO_CU = 1.72e-8     # ohm m
SIGMA_TI = 1.0 / 1.71e-6   # S/m, titanium grade 5 (Ti-6Al-4V). Commercially pure titanium conducts about three times better
B_SAT_FOIL = 0.75    # T, saturation of a nickel-iron shield foil
COPPER_FILL = 0.50   # copper area / winding window area
MU_FRICTION = 0.15   # PTFE-filled polymer on polymer, dry
V_DIODE = 0.15       # V per low-drop Schottky diode at these currents

# ---- vertical stack (mm) ------------------------------------------------------------------
Z_COIL = (0.35, 0.70)
Z_MAG = (1.05, 2.25)
Z_BASE_MID, Z_LID_MID, T_PLATE = 0.10, 2.70, 0.20
Z_LID_OUT = 2.80
TRAVEL = 5.0         # mm either side of centre

def layout(name):
    """Return dict(magnets=[(x, y, z, dx, dy, dz, (Jx,Jy,Jz))], coils=[(xc, half_x_in, half_y_in, w)], mass_kg, label)."""
    zc = 0.5 * (Z_MAG[0] + Z_MAG[1]); t = Z_MAG[1] - Z_MAG[0]
    if name == "baseline":      # six magnets in a titanium frame, four series coils
        p = 3.8
        mags = [((i - 2.5) * p, 0, zc, p, 6.2, t, (0, 0, BR * (1 if i % 2 == 0 else -1))) for i in range(6)]
        w = 1.9
        coils = [(xc, p / 2 - w / 2, 3.8 - w, w) for xc in (-3 * p, -p, p, 3 * p)]
        return dict(magnets=mags, coils=coils, mass_kg=1.44e-3, label="Baseline: six-magnet shuttle, four coils")
    if name == "halbach":       # same envelope, twelve magnets in a Halbach sequence, strong side toward the coils
        p = 3.8
        seq = [(0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0)]
        mags = [((i - 5.5) * p / 2, 0, zc, p / 2, 6.2, t, tuple(BR * c for c in seq[i % 4])) for i in range(12)]
        w = 1.9
        coils = [(xc, p / 2 - w / 2, 3.8 - w, w) for xc in (-3 * p, -p, p, 3 * p)]
        return dict(magnets=mags, coils=coils, mass_kg=1.44e-3, label="Variation: Halbach shuttle, four coils")
    if name == "earlier":       # earlier layout: tungsten carrier, four small magnets, two coils
        mags = [(-7.5 + 5 * i, 0, zc, 2.5, 6.0, t, (0, 0, BR * (1 if i % 2 == 0 else -1))) for i in range(4)]
        coils = [(xc, 1.25, 1.30, 2.5) for xc in (-5.0, 5.0)]
        return dict(magnets=mags, coils=coils, mass_kg=2.95e-3, label="Earlier layout: tungsten carrier, two coils")
    raise ValueError(name)

def source(mags):
    return magpy.Collection(*[magpy.magnet.Cuboid(polarization=J, dimension=(dx * 1e-3, dy * 1e-3, dz * 1e-3),
                                                  position=(x * 1e-3, y * 1e-3, z * 1e-3))
                              for x, y, z, dx, dy, dz, J in mags])

def bz_plane(src, z, xlim=26.0, ylim=8.0, h=0.1):
    xs = np.arange(-xlim, xlim + 1e-9, h); ys = np.arange(-ylim, ylim + 1e-9, h)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    P = np.stack([X.ravel() * 1e-3, Y.ravel() * 1e-3, np.full(X.size, z * 1e-3)], axis=1)
    return xs, ys, magpy.getB(src, P)[:, 2].reshape(X.shape)

def flux_integrator(xs, ys, Bz):
    h = xs[1] - xs[0]
    C = np.cumsum(np.cumsum(Bz, axis=0), axis=1) * h * h          # T mm^2
    itp = RegularGridInterpolator((xs, ys), C, bounds_error=False, fill_value=None)
    def F(xa, xb, ya, yb):
        q = lambda x, y: itp(np.stack([x, np.full_like(x, y)], axis=-1))
        return q(xb, yb) - q(xa, yb) - q(xb, ya) + q(xa, ya)
    return F

def emf_constant(src, coils, turns, s, layers=4, strands=14):
    """Series EMF constant K(s) in V s/m for shuttle offset s (mm). The coils sit two pole pitches apart,
    so they see the same pole sequence and are connected series-aiding in the same winding sense."""
    zs = [Z_COIL[0] + (k + 0.5) * (Z_COIL[1] - Z_COIL[0]) / layers for k in range(layers)]
    Fs = [flux_integrator(*bz_plane(src, z)) for z in zs]
    K = np.zeros_like(s)
    for xc, ax, ay, w in coils:
        lam = np.zeros_like(s)
        for F in Fs:
            for u in (np.arange(strands) + 0.5) / strands:
                a, b = ax + u * w, ay + u * w
                lam += F(xc - s - a, xc - s + a, -b, b)
        lam *= turns / (layers * strands) * 1e-6                  # Wb
        K += np.gradient(lam, s * 1e-3)
    return K

def coil_resistance(coil, turns):
    xc, ax, ay, w = coil
    mean_turn_m = 4 * ((ax + w / 2) + (ay + w / 2)) * 1e-3
    window_m2 = w * (Z_COIL[1] - Z_COIL[0]) * 1e-6
    wire_d_um = 2e6 * math.sqrt(COPPER_FILL * window_m2 / turns / math.pi)
    return RHO_CU * turns ** 2 * mean_turn_m / (COPPER_FILL * window_m2), wire_d_um

def eddy_damping(src, z_mid, thickness, sigma):
    """Drag coefficient (N s/m) of a thin conducting sheet at height z_mid. Thin-sheet, low-speed estimate:
    each Fourier component of Bz dissipates sigma*t*v^2*|B|^2*kx^2/(kx^2+ky^2)."""
    xs, ys, Bz = bz_plane(src, z_mid, xlim=40.0, ylim=30.0, h=0.2)
    h = (xs[1] - xs[0]) * 1e-3
    Bk = np.fft.fft2(Bz)
    kx = np.fft.fftfreq(len(xs))[:, None]; ky = np.fft.fftfreq(len(ys))[None, :]
    k2 = kx ** 2 + ky ** 2; k2[0, 0] = 1.0
    weight = kx ** 2 / k2
    integral = float(np.sum(np.abs(Bk) ** 2 * weight)) / Bz.size * h * h   # Parseval
    return sigma * thickness * 1e-3 * integral

def simulate(mass, s_grid, K, Rc, accel, normal, mode="matched", load=None, v_store=0.0, drops=1,
             c_par=0.0, mu=MU_FRICTION, T=14.0, warm=2.0, dt=1e-4, restitution=0.3):
    """Shuttle motion relative to the housing. accel(t): housing acceleration along the travel axis (m/s^2);
    normal(t): acceleration pressing the shuttle on its rails (m/s^2). Returns averages after the warm-up.
    mode "matched": resistor `load` (default equal to the coil resistance).
    mode "rectified": diodes into a reservoir held at v_store. drops=1 is a voltage doubler, where v_store is
    the voltage on each of its two capacitors; drops=2 is a full bridge."""
    Z = TRAVEL * 1e-3
    s0, ds = s_grid[0] * 1e-3, (s_grid[1] - s_grid[0]) * 1e-3
    Kl = K.tolist(); n = len(Kl)
    RL = Rc if load is None else load
    s = v = 0.0
    e_out = e_cu = t_move = emf_pk = v_pk = 0.0
    transits = 0; last = 0
    steps = int(T / dt)
    for i in range(steps):
        t = i * dt
        f = (s - s0) / ds; j = min(max(int(f), 0), n - 2); k = Kl[j] + (Kl[j + 1] - Kl[j]) * (f - j)
        emf = k * v
        if mode == "matched":
            cur = emf / (Rc + RL)
        else:                                   # diodes into a fixed-voltage reservoir
            over = abs(emf) - v_store - drops * V_DIODE
            cur = math.copysign(over / Rc, emf) if over > 0 else 0.0
        drive = -mass * accel(t)
        fric = mu * mass * abs(normal(t))
        force_e = -k * cur - c_par * v
        if abs(v) < 1e-7:
            net = drive + force_e
            at_stop = (s >= Z and net > 0) or (s <= -Z and net < 0)
            if abs(net) <= fric or at_stop:
                v = 0.0
            else:
                v = (net - math.copysign(fric, net)) / mass * dt
        else:
            vn = v + (drive + force_e - math.copysign(fric, v)) / mass * dt
            v = 0.0 if (vn * v < 0 and abs(drive) <= fric) else vn
        s += v * dt
        if s > Z:
            s = Z; v = -restitution * v if abs(v) > 0.02 else 0.0
            if last != 1: transits += 1; last = 1
        elif s < -Z:
            s = -Z; v = -restitution * v if abs(v) > 0.02 else 0.0
            if last != -1: transits += 1; last = -1
        if t >= warm:
            e_out += (cur * cur * RL if mode == "matched" else v_store * abs(cur)) * dt
            e_cu += cur * cur * Rc * dt
            if abs(v) > 1e-4: t_move += dt
            emf_pk = max(emf_pk, abs(emf)); v_pk = max(v_pk, abs(v))
    span = T - warm
    return dict(p_out_uW=e_out / span * 1e6, p_copper_uW=e_cu / span * 1e6, emf_pk=emf_pk, v_pk=v_pk,
                moving=t_move / span, transits_per_s=transits / T)

def best_rectified(mass, s, K, Rc, accel, normal, c_par, drops):
    """Reservoir voltage that stores the most power, as an ideal maximum-power-point controller would hold it."""
    best = None
    for vs in (0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.65, 0.8, 1.0, 1.25, 1.5, 2.0):
        r = simulate(mass, s, K, Rc, accel, normal, mode="rectified", v_store=vs, drops=drops, c_par=c_par)
        r["v_store"] = vs
        if best is None or r["p_out_uW"] > best["p_out_uW"]: best = r
    return best

def stray_field(src, heights=(1, 2, 5, 10, 20)):
    out = []
    for hgt in heights:
        xs = np.arange(-30, 30.01, 0.5); ys = np.arange(-15, 15.01, 0.5)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        P = np.stack([X.ravel() * 1e-3, Y.ravel() * 1e-3, np.full(X.size, (Z_LID_OUT + hgt) * 1e-3)], axis=1)
        out.append((hgt, float(np.linalg.norm(magpy.getB(src, P), axis=1).max())))
    return out

def inplane_field(mags, distances=(20, 30, 50, 80)):
    """Field in the plane of the module at a distance from the harvester centre, along the travel axis and across it.
    Returns rows (distance mm, largest |B| over the stroke in T, largest change of the field vector over the stroke in T)."""
    zc = 0.5 * (Z_MAG[0] + Z_MAG[1]); rows = []
    for d in distances:
        pts = np.array([(d, 0, zc), (-d, 0, zc), (0, d, zc), (0, -d, zc)]) * 1e-3
        B = []
        for shift in (-TRAVEL, 0.0, TRAVEL):
            moved = [(x + shift, y, z, dx, dy, dz, J) for x, y, z, dx, dy, dz, J in mags]
            B.append(magpy.getB(source(moved), pts))
        B = np.array(B)                                    # shift, point, xyz
        mag = np.linalg.norm(B, axis=2).max()
        swing = max(np.linalg.norm(B[i] - B[j], axis=1).max() for i in range(3) for j in range(3))
        rows.append((d, float(mag), float(swing)))
    return rows

def shield_pull(src, z_plane, foil_t=0.05):
    """Pull (N) of the shuttle toward a soft-magnetic foil at z_plane. Returns (saturated thin-foil estimate,
    ideal thick-plate upper bound). Saturated foil: F = Bsat * t * integral d|H_t|/dz dA.
    Ideal plate (method of images): F = (2/mu0) * integral Bz^2 dA."""
    h = 0.1; d = 0.02
    xs = np.arange(-30, 30 + 1e-9, h); ys = np.arange(-15, 15 + 1e-9, h)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    def B(z):
        P = np.stack([X.ravel() * 1e-3, Y.ravel() * 1e-3, np.full(X.size, z * 1e-3)], axis=1)
        return magpy.getB(src, P)
    B0, Bm, Bp = B(z_plane), B(z_plane - d), B(z_plane + d)
    ht = lambda b: np.hypot(b[:, 0], b[:, 1]) / MU0
    dA = (h * 1e-3) ** 2
    f_sat = B_SAT_FOIL * foil_t * 1e-3 * float(np.sum(np.abs(ht(Bp) - ht(Bm)))) / (2 * d * 1e-3) * dA
    f_ideal = 2.0 / MU0 * float(np.sum(B0[:, 2] ** 2)) * dA
    return f_sat, f_ideal

WAVES = {
    "sine 3 m/s2, 2 Hz, level": (lambda t: 3.0 * math.sin(2 * math.pi * 2.0 * t), lambda t: G),
    "sine 1.5 m/s2, 2 Hz, level": (lambda t: 1.5 * math.sin(2 * math.pi * 2.0 * t), lambda t: G),
    "sine 5 m/s2, 2 Hz, level": (lambda t: 5.0 * math.sin(2 * math.pi * 2.0 * t), lambda t: G),
    "tilt +/-25 deg, 1 Hz": (lambda t: G * math.sin(math.radians(25) * math.sin(2 * math.pi * t)),
                             lambda t: G * math.cos(math.radians(25) * math.sin(2 * math.pi * t))),
    "sine 1 m/s2, 2 Hz, level": (lambda t: 1.0 * math.sin(2 * math.pi * 2.0 * t), lambda t: G),
}

def report(name, turns):
    L = layout(name); src = source(L["magnets"])
    s = np.arange(-TRAVEL, TRAVEL + 1e-9, 0.05)
    K = emf_constant(src, L["coils"], turns, s)
    R1, wire = coil_resistance(L["coils"][0], turns); Rc = R1 * len(L["coils"])
    c_lid = eddy_damping(src, Z_LID_MID, T_PLATE, SIGMA_TI); c_base = eddy_damping(src, Z_BASE_MID, T_PLATE, SIGMA_TI)
    c_short = K ** 2 / Rc
    xs, ys, Bz = bz_plane(src, 0.5 * (Z_COIL[0] + Z_COIL[1]))
    print("\n=== %s ===" % L["label"])
    print("moving mass %.2f g | %d coils x %d turns | wire %.0f um | %.0f ohm per coil, %.0f ohm in series"
          % (L["mass_kg"] * 1e3, len(L["coils"]), turns, wire, R1, Rc))
    print("peak Bz at coil mid-plane %.2f T | EMF constant peak %.2f V s/m" % (np.abs(Bz).max(), np.abs(K).max()))
    print("electrical damping, coils shorted: peak %.4f, stroke mean %.4f N s/m" % (c_short.max(), c_short.mean()))
    print("eddy drag: lid %.5f, base %.5f N s/m (titanium grade 5, 0.20 mm)" % (c_lid, c_base))
    print("%-28s %10s %14s %14s %8s %9s %7s" % ("excitation", "matched uW", "doubler uW @V", "bridge uW @V", "EMF pk", "v pk m/s", "moving"))
    rows = []
    for label, (acc, nrm) in WAVES.items():
        m = simulate(L["mass_kg"], s, K, Rc, acc, nrm, c_par=c_lid + c_base)
        d = best_rectified(L["mass_kg"], s, K, Rc, acc, nrm, c_lid + c_base, 1)
        b = best_rectified(L["mass_kg"], s, K, Rc, acc, nrm, c_lid + c_base, 2)
        print("%-28s %10.1f %8.1f @%4.2f %8.1f @%4.2f %8.2f %9.3f %6.0f%%"
              % (label, m["p_out_uW"], d["p_out_uW"], 2 * d["v_store"], b["p_out_uW"], b["v_store"], m["emf_pk"], m["v_pk"], 100 * m["moving"]))
        rows.append((label, m, d, b))
    f, a = 2.0, 3.0
    print("mechanical ceiling 4 f m a Z at 3 m/s2, 2 Hz: %.0f uW" % (4 * f * L["mass_kg"] * a * TRAVEL * 1e-3 * 1e6))
    print("stray |B| above the lid: " + ", ".join("%g mm: %.3g mT" % (h, b * 1e3) for h, b in stray_field(src)))
    print("field in the module plane, largest over the stroke (change as the shuttle moves): "
          + ", ".join("%g mm: %.0f uT (%.0f uT)" % (d, m * 1e6, sw * 1e6) for d, m, sw in inplane_field(L["magnets"])))
    c_ref = c_short.mean()
    for label, sigma in (("aluminium", 2.5e7), ("copper", 5.8e7), ("austenitic stainless steel", 1.35e6)):
        up = eddy_damping(src, Z_LID_OUT + 0.25, 0.5, sigma); dn = eddy_damping(src, -0.25, 0.5, sigma)
        print("0.5 mm %s sheet against the lid: drag %.4f N s/m (%.0f%% of the coils' mean damping); against the base: %.4f (%.0f%%)"
              % (label, up, 100 * up / c_ref, dn, 100 * dn / c_ref))
    for gap in (1.0, 2.0, 3.0):
        up = eddy_damping(src, Z_LID_OUT + gap + 0.25, 0.5, 2.5e7)
        print("0.5 mm aluminium sheet %.0f mm clear of the lid: %.0f%% of the coils' mean damping" % (gap, 100 * up / c_ref))
    fs, fi = shield_pull(src, Z_MAG[1] + 0.325)
    print("pull toward a 0.05 mm shield foil 0.30 mm above the magnets: about %.1f N if saturated, %.0f N ideal-plate bound "
          "(shuttle weight %.3f N)" % (fs, fi, L["mass_kg"] * G))
    return dict(K=K, Rc=Rc, rows=rows, c_par=c_lid + c_base)

if __name__ == "__main__":
    which = sys.argv[1:] or ["baseline", "halbach", "earlier"]
    turns = {"baseline": 1000, "halbach": 1000, "earlier": 600}
    for name in which:
        report(name, turns[name])
