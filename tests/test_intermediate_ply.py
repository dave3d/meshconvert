"""Regression tests for preserving existing PLY files during conversions."""
import os
import tempfile
from pathlib import Path
import unittest
import subprocess
import sys

import pymeshlab
import trimesh


class TestIntermediatePly(unittest.TestCase):
    def test_glb_to_x3d(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            mesh = trimesh.creation.box()
            mesh.export(root / "shape.glb")
            mesh.export(root / "shape.ply")
            original = (root / "shape.ply").read_bytes()
            subprocess.run(
                [sys.executable, "glb2mesh.py", str(root / "shape.glb"), str(root / "shape.x3d")],
                check=True,
            )
            self.assertEqual((root / "shape.ply").read_bytes(), original)
            result = pymeshlab.MeshSet()
            result.load_new_mesh(str(root / "shape.x3d"))
            self.assertEqual(result.current_mesh().face_number(), 12)

    def test_failed_conversion_preserves_ply_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            scratch = root / "scratch"
            scratch.mkdir()
            mesh = trimesh.creation.box()
            mesh.export(root / "shape.glb")
            mesh.export(root / "shape.ply")
            original = (root / "shape.ply").read_bytes()
            result = subprocess.run(
                [sys.executable, "glb2mesh.py", str(root / "shape.glb"), str(root / "missing" / "shape.x3d")],
                env={**os.environ, "TMPDIR": str(scratch)},
                capture_output=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((root / "shape.ply").read_bytes(), original)
            self.assertEqual(list(scratch.iterdir()), [])

    def test_direct_stl_and_ply_conversions(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            mesh = trimesh.creation.box()
            mesh.export(root / "shape.ply")
            original = (root / "shape.ply").read_bytes()
            subprocess.run(
                [sys.executable, "mesh2glb.py", str(root / "shape.ply"), str(root / "shape.glb")],
                check=True,
            )
            subprocess.run(
                [sys.executable, "glb2mesh.py", str(root / "shape.glb"), str(root / "shape.stl")],
                check=True,
            )
            self.assertEqual((root / "shape.ply").read_bytes(), original)
            self.assertEqual(len(trimesh.load(root / "shape.stl").faces), 12)

    def test_x3d_to_glb(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            mesh = trimesh.creation.box()
            mesh.export(root / "shape.ply")
            ms = pymeshlab.MeshSet()
            ms.load_new_mesh(str(root / "shape.ply"))
            ms.save_current_mesh(str(root / "shape.x3d"))
            original = (root / "shape.ply").read_bytes()
            subprocess.run(
                [sys.executable, "mesh2glb.py", str(root / "shape.x3d"), str(root / "shape.glb")],
                check=True,
            )
            self.assertEqual((root / "shape.ply").read_bytes(), original)
            self.assertEqual(len(trimesh.load(root / "shape.glb", force="mesh").faces), 12)


if __name__ == "__main__":
    unittest.main()
