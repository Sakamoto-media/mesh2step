#!/usr/bin/env python3
"""
シンプルなSCAD to STEP変換スクリプト
OpenSCADでSTLを生成し、OpenCASCADEでSTEPに変換
"""

import sys
import os
import subprocess
import tempfile

OPENSCAD_PATH = "/Applications/OpenSCAD-2021.01.app/Contents/MacOS/OpenSCAD"

def scad_to_stl(scad_path, stl_path):
    """SCADをSTLに変換"""
    if not os.path.exists(OPENSCAD_PATH):
        raise FileNotFoundError(f"OpenSCADが見つかりません: {OPENSCAD_PATH}")

    print(f"SCAD -> STL: {scad_path}")

    result = subprocess.run(
        [OPENSCAD_PATH, "-o", stl_path, scad_path],
        capture_output=True,
        text=True
    )

    if not os.path.exists(stl_path):
        print(f"stderr: {result.stderr}")
        raise RuntimeError("STL生成に失敗しました")

    print(f"  完了: {stl_path}")
    return stl_path

def stl_to_step_with_occ(stl_path, step_path):
    """OCP (cadquery-ocp) を使用してSTLをSTEPに変換"""
    try:
        from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
        from OCP.StlAPI import StlAPI_Reader
        from OCP.TopoDS import TopoDS_Shape
        from OCP.IFSelect import IFSelect_RetDone
        from OCP.BRepMesh import BRepMesh_IncrementalMesh

        print(f"STL -> STEP (OCP): {stl_path}")

        # STL読み込み
        reader = StlAPI_Reader()
        shape = TopoDS_Shape()
        success = reader.Read(shape, stl_path)

        if not success:
            raise RuntimeError("STL読み込みに失敗")

        # STEP書き出し
        writer = STEPControl_Writer()
        writer.Transfer(shape, STEPControl_AsIs)
        status = writer.Write(step_path)

        if status == IFSelect_RetDone:
            print(f"  完了: {step_path}")
            return True
        else:
            raise RuntimeError("STEP書き出しに失敗")

    except ImportError as e:
        print(f"  OCP未インストール: {e}")
        return False
    except Exception as e:
        print(f"  OCPエラー: {e}")
        return False

def stl_to_step_with_cadquery(stl_path, step_path):
    """CadQueryを使用してSTLをSTEPに変換"""
    try:
        import cadquery as cq
        from cadquery import importers

        print(f"STL -> STEP (cadquery): {stl_path}")

        # STLをインポートしてソリッドとして扱う
        # CadQuery 2.xではimportMeshではなく別の方法を使用
        from OCP.StlAPI import StlAPI_Reader
        from OCP.TopoDS import TopoDS_Shape
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Compound

        reader = StlAPI_Reader()
        shape = TopoDS_Shape()
        reader.Read(shape, stl_path)

        # Workplaneでラップ
        result = cq.Workplane("XY").add(cq.Shape(shape))

        # STEPとしてエクスポート
        cq.exporters.export(result, step_path)

        print(f"  完了: {step_path}")
        return True

    except ImportError as e:
        print(f"  cadquery未インストール: {e}")
        return False
    except Exception as e:
        print(f"  cadqueryエラー: {e}")
        # フォールバック: OCP直接使用
        return stl_to_step_with_occ(stl_path, step_path)

def stl_to_step_direct(stl_path, step_path):
    """OCP直接使用でSTL->STEP変換"""
    try:
        from OCP.StlAPI import StlAPI_Reader
        from OCP.TopoDS import TopoDS_Shape
        from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
        from OCP.IFSelect import IFSelect_RetDone
        from OCP.Interface import Interface_Static

        print(f"STL -> STEP (直接変換): {stl_path}")

        # STEP出力設定
        Interface_Static.SetCVal_s("write.step.schema", "AP214")

        # STL読み込み
        reader = StlAPI_Reader()
        shape = TopoDS_Shape()
        reader.Read(shape, stl_path)

        # STEP書き出し
        writer = STEPControl_Writer()
        writer.Transfer(shape, STEPControl_AsIs)
        status = writer.Write(step_path)

        if status == IFSelect_RetDone:
            print(f"  完了: {step_path}")
            return True
        else:
            print(f"  STEP書き出しステータス: {status}")
            return False

    except ImportError as e:
        print(f"  OCPインポートエラー: {e}")
        return False
    except Exception as e:
        print(f"  変換エラー: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    if len(sys.argv) < 3:
        print("使い方: python simple_converter.py input.scad output.step")
        print("        python simple_converter.py input.stl output.step")
        sys.exit(1)

    input_path = os.path.abspath(sys.argv[1])
    output_path = os.path.abspath(sys.argv[2])

    if not os.path.exists(input_path):
        print(f"エラー: ファイルが見つかりません: {input_path}")
        sys.exit(1)

    ext = os.path.splitext(input_path)[1].lower()

    # STLファイルを準備
    if ext == '.scad':
        with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as f:
            stl_path = f.name
        try:
            scad_to_stl(input_path, stl_path)
            success = stl_to_step_direct(stl_path, output_path)
        finally:
            if os.path.exists(stl_path):
                os.unlink(stl_path)

    elif ext == '.stl':
        stl_path = input_path
        success = stl_to_step_direct(stl_path, output_path)
    else:
        print(f"エラー: サポートされていない形式: {ext}")
        sys.exit(1)

    if not success:
        print("\n=== 変換に失敗しました ===")
        print("以下を確認してください:")
        print("  pip install cadquery-ocp cadquery")
        sys.exit(1)

    print(f"\n変換完了: {output_path}")

if __name__ == "__main__":
    main()
