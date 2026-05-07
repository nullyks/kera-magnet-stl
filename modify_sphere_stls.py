from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh


ROOT = Path(__file__).resolve().parent
DOWNLOADS = Path(r"C:\Users\nullyks\Downloads")
OUT_DIR = ROOT / "modified_stl"

SOURCE_BODY = DOWNLOADS / "kera_ilma_kaheksandikuta_ultrasile.stl"
SOURCE_SECTOR = DOWNLOADS / "kera_kaheksandik_ultrasile.stl"

MAGNET_DIAMETER_MM = 15.2
MAGNET_DEPTH_MM = 1.2
MAGNET_RADIUS_MM = MAGNET_DIAMETER_MM / 2.0
MAGNET_OUTSIDE_EXTENSION_MM = 0.3
MAGNET_SECTIONS = 128

# One matched magnet pocket on each vertical sector contact plane.
# No pocket is placed on z=0, because that is the hemisphere glue plane.
MAGNET_CENTER_MM = 36.0


def load_mesh(path: Path) -> trimesh.Trimesh:
    mesh = trimesh.load_mesh(path, process=True, validate=False)
    if isinstance(mesh, trimesh.Scene):
        mesh = trimesh.util.concatenate(tuple(mesh.geometry.values()))
    mesh.remove_unreferenced_vertices()
    return mesh


def cylinder_cutter(axis: tuple[float, float, float], plane_center: tuple[float, float, float]) -> trimesh.Trimesh:
    """Create a cutter extending from just outside a contact plane into material."""
    axis_vector = np.array(axis, dtype=float)
    axis_vector /= np.linalg.norm(axis_vector)

    height = MAGNET_DEPTH_MM + MAGNET_OUTSIDE_EXTENSION_MM
    cutter = trimesh.creation.cylinder(
        radius=MAGNET_RADIUS_MM,
        height=height,
        sections=MAGNET_SECTIONS,
    )

    # Local z runs from -outside_extension to +depth after this translation.
    cutter.apply_translation([0.0, 0.0, (MAGNET_DEPTH_MM - MAGNET_OUTSIDE_EXTENSION_MM) / 2.0])
    cutter.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], axis_vector))
    cutter.apply_translation(plane_center)
    return cutter


def add_sector_magnet_pockets(mesh: trimesh.Trimesh, sector_piece: bool) -> trimesh.Trimesh:
    """Cut pockets on x=0 and y=0 only.

    For the removable sector the pockets go into +x and +y. For the upper
    body half they go into -x and -y, so the magnet centers match after assembly.
    """
    x_axis = (1.0, 0.0, 0.0) if sector_piece else (-1.0, 0.0, 0.0)
    y_axis = (0.0, 1.0, 0.0) if sector_piece else (0.0, -1.0, 0.0)
    cutters = [
        cylinder_cutter(x_axis, (0.0, MAGNET_CENTER_MM, MAGNET_CENTER_MM)),
        cylinder_cutter(y_axis, (MAGNET_CENTER_MM, 0.0, MAGNET_CENTER_MM)),
    ]
    result = trimesh.boolean.difference([mesh, *cutters], engine="manifold", check_volume=True)
    result.process(validate=False)
    trimesh.repair.fix_normals(result)
    return result


def plane_area(mesh: trimesh.Trimesh, axis: int, coord: float = 0.0, tol: float = 0.02) -> float:
    centers = mesh.triangles_center[:, axis]
    normals = mesh.face_normals[:, axis]
    mask = (np.abs(centers - coord) <= tol) & (np.abs(normals) > 0.999)
    return float(mesh.area_faces[mask].sum())


def mesh_stats(mesh: trimesh.Trimesh) -> dict[str, object]:
    return {
        "vertices": int(len(mesh.vertices)),
        "faces": int(len(mesh.faces)),
        "watertight": bool(mesh.is_watertight),
        "winding_consistent": bool(mesh.is_winding_consistent),
        "euler_number": int(mesh.euler_number),
        "body_count": int(mesh.body_count),
        "volume_mm3": float(mesh.volume),
        "bounds_mm": mesh.bounds.round(5).tolist(),
        "plane_area_x0_mm2": plane_area(mesh, 0),
        "plane_area_y0_mm2": plane_area(mesh, 1),
        "plane_area_z0_mm2": plane_area(mesh, 2),
    }


def export_checked(mesh: trimesh.Trimesh, path: Path) -> dict[str, object]:
    if mesh.volume < 0:
        mesh.invert()
    if not mesh.is_watertight:
        raise RuntimeError(f"{path.name} is not watertight")
    if mesh.body_count != 1:
        raise RuntimeError(f"{path.name} has {mesh.body_count} connected bodies")

    mesh.export(path)
    reloaded = load_mesh(path)
    stats = mesh_stats(reloaded)
    if not stats["watertight"] or stats["body_count"] != 1:
        raise RuntimeError(f"{path.name} failed reload validation: {stats}")
    return stats


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)

    body = load_mesh(SOURCE_BODY)
    sector = load_mesh(SOURCE_SECTOR)

    upper_missing_sector = body.slice_plane(plane_origin=[0, 0, 0], plane_normal=[0, 0, 1], cap=True)
    lower_complete = body.slice_plane(plane_origin=[0, 0, 0], plane_normal=[0, 0, -1], cap=True)

    upper_with_magnets = add_sector_magnet_pockets(upper_missing_sector, sector_piece=False)
    sector_with_magnets = add_sector_magnet_pockets(sector, sector_piece=True)

    outputs = {
        "kera_poolkera_taielik.stl": lower_complete,
        "kera_poolkera_sektoripuuduga_magnetipesad_15_2x1_2.stl": upper_with_magnets,
        "kera_kaheksandik_magnetipesad_15_2x1_2.stl": sector_with_magnets,
    }

    manifest: dict[str, object] = {
        "source_body": str(SOURCE_BODY),
        "source_sector": str(SOURCE_SECTOR),
        "magnet_diameter_mm": MAGNET_DIAMETER_MM,
        "magnet_depth_mm": MAGNET_DEPTH_MM,
        "magnet_centers": {
            "x0_contact_plane": [0.0, MAGNET_CENTER_MM, MAGNET_CENTER_MM],
            "y0_contact_plane": [MAGNET_CENTER_MM, 0.0, MAGNET_CENTER_MM],
        },
        "notes": [
            "Cut plane is z=0.",
            "The lower half is a complete hemisphere and has no magnet pockets.",
            "The upper missing-sector half and octant sector have matching pockets on x=0 and y=0 only.",
            "No magnet pockets were cut on z=0, the hemisphere glue plane.",
        ],
        "outputs": {},
    }

    for filename, mesh in outputs.items():
        path = OUT_DIR / filename
        manifest["outputs"][filename] = export_checked(mesh, path)

    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
