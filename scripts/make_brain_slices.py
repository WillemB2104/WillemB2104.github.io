"""Make assets/data/brain-axial.json for the landing page's scan hero.

Reads assets/data/brain.nii.gz (my defaced T1) and writes 25 axial slices from
roughly eye level to the crown, every second slice (2.4 mm apart), each
averaged over 2 x 2 voxels into a 69 x 87 grid, plus a mid-sagittal slice for
the small locator beside the scan. assets/js/home-scan.js reads the result.

Run from the repository root:

    pip install nibabel numpy
    python scripts/make_brain_slices.py

The output is about 200 KB. Change FIRST/LAST/KEEP below to show other slices;
the script prints what it wrote.
"""
import base64
import json
from pathlib import Path

import nibabel as nib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "data" / "brain.nii.gz"
OUT = ROOT / "assets" / "data" / "brain-axial.json"

FIRST = 34            # lowest axial slice considered (native 1.2 mm slices)
STEP = 2              # every second slice: 2.4 mm apart
KEEP = range(13, 38)  # which of those the hero shows (z = 60..108)
START = 25            # the slice it opens on (z = 84, lateral ventricles)


def main():
    img = nib.as_closest_canonical(nib.load(str(SRC)))          # RAS orientation
    vol = np.asarray(img.dataobj, dtype=np.float32)
    hi = np.percentile(vol[vol > 0], 99.5)
    head = vol > 0.15 * hi

    top_z = int(np.where(head.any(axis=(0, 1)))[0].max()) - 4
    Z = list(range(FIRST, top_z + 1, STEP))

    def axial(z):  # rows: anterior at the top; columns: left to right (neurological)
        return vol[:, :, z].T[::-1, :]

    # one crop box for every slice, so the head does not jump between frames
    m = np.zeros_like(axial(Z[0]), dtype=bool)
    for z in Z:
        m |= axial(z) > 0.15 * hi
    R, C = m.shape
    r0, r1 = np.where(m.any(1))[0][[0, -1]]
    c0, c1 = np.where(m.any(0))[0][[0, -1]]
    r0, c0 = max(r0 - 3, 0), max(c0 - 3, 0)
    r1, c1 = min(r1 + 4, R), min(c1 + 4, C)
    H2, W2 = (r1 - r0) // 2 * 2, (c1 - c0) // 2 * 2

    def small(z):
        s = axial(z)[r0:r0 + H2, c0:c0 + W2]
        return s.reshape(H2 // 2, 2, W2 // 2, 2).mean(axis=(1, 3))

    stack = np.stack([small(z) for z in Z])
    top = np.percentile(stack[stack > 0.15 * hi], 99.5)
    u8 = np.clip(np.round(stack / top * 255), 0, 255).astype(np.uint8)

    # mid-sagittal locator, anterior to the right, 2 x 2 averaged
    sag = vol[vol.shape[0] // 2, :, :].T[::-1, :]
    sh, sw = sag.shape[0] // 2 * 2, sag.shape[1] // 2 * 2
    sag8 = np.clip(np.round(sag[:sh, :sw].reshape(sh // 2, 2, sw // 2, 2).mean(axis=(1, 3)) / top * 255), 0, 255).astype(np.uint8)
    sag_rows = [int(round((vol.shape[2] - 1 - z) / 2)) for z in Z]

    keep = list(KEEP)
    out = {
        "source": "assets/data/brain.nii.gz, axial slices z=%d..%d every 2nd slice (2.4 mm), 2x2 block mean; "
                  "made by scripts/make_brain_slices.py" % (Z[keep[0]], Z[keep[-1]]),
        "n": len(keep), "rows": int(u8.shape[1]), "cols": int(u8.shape[2]),
        "z": [Z[i] for i in keep], "start": keep.index(START),
        "data": base64.b64encode(u8[keep].tobytes()).decode(),
        "sag": {"rows": int(sag8.shape[0]), "cols": int(sag8.shape[1]),
                "data": base64.b64encode(sag8.tobytes()).decode(),
                "slice_rows": [sag_rows[i] for i in keep]},
    }
    OUT.write_text(json.dumps(out, separators=(",", ":")))
    print("wrote %s: %d slices (z=%d..%d) of %d x %d, %d KB"
          % (OUT.relative_to(ROOT), out["n"], out["z"][0], out["z"][-1], out["rows"], out["cols"], OUT.stat().st_size // 1024))


if __name__ == "__main__":
    main()
