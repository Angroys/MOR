import warnings

import mor_ffi
import numpy as np
from ahrs.filters import Madgwick

port = mor_ffi.load("ahrs")
TOLERANCE = 1e-10
warnings.simplefilter("ignore")

LIBRARY = {
    "topic": "science",
    "purpose": "Orientation from motion sensors",
    "license": "MIT",
    "url": "https://github.com/Mayitzin/ahrs",
    "covers": "The Madgwick filter, with and without a magnetometer, for whole recordings and step by step",
    "limits": "Only this one of the library's filters. Recordings must be float arrays with three columns. Results may "
              "differ in the last digits (1e-10).",
}


def _recording(rng, n):
    t = np.linspace(0, n / 100, n)[:, None]
    gyr = np.sin(t * rng.random(3) * 3) * rng.random(3) + rng.normal(size=(n, 3)) * 0.02
    acc = np.array([0.0, 0.3, 9.7]) + np.sin(t * rng.random(3)) + rng.normal(size=(n, 3)) * 0.1
    mag = np.array([20.0, 1.0, 43.0]) + np.cos(t * rng.random(3)) * 4 + rng.normal(size=(n, 3)) * 0.2
    return gyr, acc, mag


def cases():
    rng = np.random.default_rng(1)

    def both(label, f):
        return label, lambda: f(Madgwick).tolist(), lambda: f(port.Madgwick).tolist()

    for k in range(30):
        gyr, acc, mag = _recording(rng, int(rng.integers(1, 120)))
        if k % 4 == 0:  # samples without movement, gravity or field
            gyr[::5] = acc[1::7] = mag[2::6] = 0
        q0 = rng.normal(size=4)
        yield both(f"imu {k}", lambda M: M(gyr, acc).Q)
        yield both(f"marg {k}", lambda M: M(gyr=gyr, acc=acc, mag=mag, frequency=50.0).Q)
        yield both(f"imu start {k}", lambda M: M(gyr, acc, q0=q0, gain=0.2, Dt=0.02).Q)
        yield both(f"marg gain {k}", lambda M: M(gyr, acc, mag, beta=0.5, q0=q0).Q)
        g, a, m = gyr[0], acc[0], mag[0]
        yield both(f"step {k}", lambda M: M().updateIMU(q0, g, a))
        yield both(f"step dt {k}", lambda M: M(gain_imu=0.1).updateIMU(q0, g, a, 0.5))
        yield both(f"step marg {k}", lambda M: M().updateMARG(q0, g, a, m, 0.3))
        yield both(f"step no field {k}", lambda M: M().updateMARG(q0, g, a, m * 0, 0.3))
        yield both(f"step no gravity {k}", lambda M: M().updateMARG(q0, g, a * 0, m))
    gyr, acc, mag = _recording(rng, 20)
    one = np.array([1.0, 0, 0, 0])
    for label, f in {
        "sizes": lambda M: M(gyr, acc[:5]).Q, "mag size": lambda M: M(gyr, acc, mag[:5]).Q,
        "empty": lambda M: M(gyr[:0], acc[:0]).Q, "frequency": lambda M: M(gyr, acc, frequency=0.0).Q,
        "gain": lambda M: M(gyr, acc, gain=-1.0).Q, "gain text": lambda M: M(gyr, acc, gain="1").Q,
        "zero start": lambda M: M(gyr, acc, q0=one * 0).Q, "start size": lambda M: M(gyr, acc, q0=np.ones(5)).Q,
        "start vector": lambda M: M(gyr, acc, q0=[1.0, 2.0, 3.0]).Q,
        "lists": lambda M: M(gyr.tolist(), acc.tolist()).Q, "text": lambda M: M("a", "b").Q,
        "field along gravity": lambda M: M(gyr, acc, acc).Q, "falling": lambda M: M(gyr, acc * 0).Q,
        "turning only": lambda M: M().updateIMU(one, [0.1, 0.0, 0.0], [0.0, 0.0, 0.0]),
        "zero quaternion": lambda M: M().updateIMU(one * 0, gyr[0], acc[0]),
        "ints": lambda M: M().updateIMU([1, 0, 0, 0], [1, 2, 3], [0, 0, 1]),
        "two numbers": lambda M: M().updateIMU(one, [1.0, 2.0], [0.0, 1.0]),
    }.items():
        yield both(label, f)


def benches():
    rng = np.random.default_rng(2)
    gyr, acc, mag = _recording(rng, 1000)
    q = np.array([1.0, 0.0, 0.0, 0.0])
    a, b = Madgwick(), port.Madgwick()
    g0, a0 = gyr[3], acc[3]
    yield "10 seconds with three sensors, 1,000 samples", lambda: Madgwick(gyr, acc, mag).Q.tolist(), \
        lambda: port.Madgwick(gyr, acc, mag).Q.tolist()
    yield "10 seconds with two sensors", lambda: Madgwick(gyr, acc).Q.tolist(), \
        lambda: port.Madgwick(gyr, acc).Q.tolist()
    yield "One single step", lambda: a.updateIMU(q, g0, a0).tolist(), lambda: b.updateIMU(q, g0, a0).tolist()
