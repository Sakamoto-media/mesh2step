#!/usr/bin/env python3
"""
CSG to STEP Converter
OpenSCADの.scadファイルをSTL経由でSTEPに変換します。

必要なライブラリ:
  pip install numpy-stl cadquery

使い方:
  python csg_to_step.py input.scad output.step
  python csg_to_step.py input.stl output.step
"""

import sys
import os
import subprocess
import tempfile
import argparse

def check_dependencies():
    """必要なライブラリをチェック"""
    missing = []

    try:
        import cadquery as cq
    except ImportError:
        missing.append("cadquery")

    try:
        from stl import mesh
    except ImportError:
        missing.append("numpy-stl")

    if missing:
        print("以下のライブラリをインストールしてください:")
        print(f"  pip install {' '.join(missing)}")
        return False
    return True

def scad_to_stl(scad_path, stl_path, openscad_path=None):
    """OpenSCADでSCADファイルをSTLに変換"""

    # OpenSCADのパスを探す
    if openscad_path is None:
        possible_paths = [
            "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD",
            "/Applications/OpenSCAD-2021.01.app/Contents/MacOS/OpenSCAD",
            "/usr/bin/openscad",
            "/usr/local/bin/openscad",
        ]
        for path in possible_paths:
            if os.path.exists(path):
                openscad_path = path
                break

    if openscad_path is None or not os.path.exists(openscad_path):
        raise FileNotFoundError("OpenSCADが見つかりません。パスを指定してください。")

    print(f"OpenSCAD: {openscad_path}")
    print(f"変換中: {scad_path} -> {stl_path}")

    result = subprocess.run(
        [openscad_path, "-o", stl_path, scad_path],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        print(f"エラー: {result.stderr}")
        raise RuntimeError("OpenSCADでの変換に失敗しました")

    if not os.path.exists(stl_path):
        raise FileNotFoundError("STLファイルが生成されませんでした")

    print(f"STL生成完了: {stl_path}")

def stl_to_step(stl_path, step_path):
    """STLファイルをSTEPに変換"""
    import cadquery as cq

    print(f"変換中: {stl_path} -> {step_path}")

    # STLを読み込み
    result = cq.importers.importStep(stl_path) if stl_path.endswith('.step') else None

    # STLからShapeを作成
    shape = cq.importers.importMesh(stl_path)

    # STEPとしてエクスポート
    cq.exporters.export(shape, step_path)

    print(f"STEP生成完了: {step_path}")

def stl_to_step_alternative(stl_path, step_path):
    """代替方法: OCC直接使用"""
    try:
        from OCC.Core.STEPControl import STEPControl_Writer, STEPControl_AsIs
        from OCC.Core.StlAPI import StlAPI_Reader
        from OCC.Core.TopoDS import TopoDS_Shape
        from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_Sewing
        from OCC.Core.IFSelect import IFSelect_RetDone

        print(f"変換中 (OCC): {stl_path} -> {step_path}")

        # STL読み込み
        reader = StlAPI_Reader()
        shape = TopoDS_Shape()
        reader.Read(shape, stl_path)

        # STEP書き出し
        writer = STEPControl_Writer()
        writer.Transfer(shape, STEPControl_AsIs)
        status = writer.Write(step_path)

        if status == IFSelect_RetDone:
            print(f"STEP生成完了: {step_path}")
        else:
            raise RuntimeError("STEP変換に失敗しました")

    except ImportError:
        raise ImportError("OCCがインストールされていません")

def convert_with_freecad(stl_path, step_path):
    """FreeCADを使用した変換（FreeCADがインストールされている場合）"""

    freecad_script = f'''
import FreeCAD
import Mesh
import Part

# STLを読み込み
mesh = Mesh.Mesh("{stl_path}")

# メッシュをソリッドに変換
shape = Part.Shape()
shape.makeShapeFromMesh(mesh.Topology, 0.1)

# ソリッドを作成
solid = Part.makeSolid(shape)

# STEPとしてエクスポート
solid.exportStep("{step_path}")

print("変換完了")
'''

    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(freecad_script)
        script_path = f.name

    try:
        # FreeCADのパスを探す
        freecad_paths = [
            "/Applications/FreeCAD.app/Contents/MacOS/FreeCADCmd",
            "/usr/bin/freecadcmd",
            "/usr/local/bin/freecadcmd",
        ]

        freecad_path = None
        for path in freecad_paths:
            if os.path.exists(path):
                freecad_path = path
                break

        if freecad_path:
            result = subprocess.run(
                [freecad_path, script_path],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print(f"STEP生成完了 (FreeCAD): {step_path}")
                return True
    finally:
        os.unlink(script_path)

    return False

def main():
    parser = argparse.ArgumentParser(description='CSG/SCAD/STL to STEP Converter')
    parser.add_argument('input', help='入力ファイル (.scad, .stl)')
    parser.add_argument('output', help='出力ファイル (.step)')
    parser.add_argument('--openscad', help='OpenSCADのパス', default=None)

    args = parser.parse_args()

    input_path = os.path.abspath(args.input)
    output_path = os.path.abspath(args.output)

    if not os.path.exists(input_path):
        print(f"エラー: 入力ファイルが見つかりません: {input_path}")
        sys.exit(1)

    # 拡張子で処理を分岐
    ext = os.path.splitext(input_path)[1].lower()

    try:
        if ext == '.scad':
            # SCAD -> STL -> STEP
            with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as f:
                stl_path = f.name

            try:
                scad_to_stl(input_path, stl_path, args.openscad)

                if check_dependencies():
                    stl_to_step(stl_path, output_path)
                else:
                    # FreeCADを試す
                    if not convert_with_freecad(stl_path, output_path):
                        print("変換ライブラリがインストールされていません。")
                        print("以下のいずれかをインストールしてください:")
                        print("  pip install cadquery")
                        print("  または FreeCAD をインストール")
                        sys.exit(1)
            finally:
                if os.path.exists(stl_path):
                    os.unlink(stl_path)

        elif ext == '.stl':
            # STL -> STEP
            if check_dependencies():
                stl_to_step(input_path, output_path)
            else:
                if not convert_with_freecad(input_path, output_path):
                    print("変換ライブラリがインストールされていません。")
                    sys.exit(1)
        else:
            print(f"エラー: サポートされていないファイル形式: {ext}")
            sys.exit(1)

        print(f"\n変換完了: {output_path}")

    except Exception as e:
        print(f"エラー: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
