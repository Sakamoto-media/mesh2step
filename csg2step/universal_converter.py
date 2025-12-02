#!/usr/bin/env python3
"""
Universal 3D to STEP Converter
様々な3D形式をSTEPファイルに変換する汎用コンバーター

対応形式:
- STL (Stereolithography)
- OBJ (Wavefront)
- PLY (Polygon File Format)
- 3MF (3D Manufacturing Format)
- AMF (Additive Manufacturing Format)
- glTF/GLB (GL Transmission Format)
- FBX (Filmbox) - 要追加ライブラリ
- DAE (Collada) - 要追加ライブラリ
- SCAD (OpenSCAD) - OpenSCAD経由
"""

import os
import sys
import subprocess
import tempfile
import logging
import xml.etree.ElementTree as ET
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# OpenSCAD パス
OPENSCAD_PATH = "/Applications/OpenSCAD-2021.01.app/Contents/MacOS/OpenSCAD"

# 対応形式
SUPPORTED_FORMATS = {
    '.stl': 'STL (Stereolithography)',
    '.obj': 'OBJ (Wavefront)',
    '.ply': 'PLY (Polygon File Format)',
    '.3mf': '3MF (3D Manufacturing Format)',
    '.amf': 'AMF (Additive Manufacturing Format)',
    '.gltf': 'glTF (GL Transmission Format)',
    '.glb': 'GLB (Binary glTF)',
    '.fbx': 'FBX (Filmbox)',
    '.dae': 'DAE (Collada)',
    '.scad': 'SCAD (OpenSCAD)',
}


def get_supported_formats():
    """サポートされている形式のリストを返す"""
    return SUPPORTED_FORMATS.copy()


def check_dependencies():
    """依存ライブラリの確認"""
    deps = {
        'cadquery': False,
        'OCP': False,
        'trimesh': False,
    }

    try:
        import cadquery
        deps['cadquery'] = True
    except ImportError:
        pass

    try:
        from OCP.StlAPI import StlAPI_Reader
        deps['OCP'] = True
    except ImportError:
        pass

    try:
        import trimesh
        deps['trimesh'] = True
    except ImportError:
        pass

    return deps


def scad_to_stl(scad_path: str, stl_path: str) -> bool:
    """OpenSCADファイルをSTLに変換"""
    if not os.path.exists(OPENSCAD_PATH):
        logger.error(f"OpenSCADが見つかりません: {OPENSCAD_PATH}")
        return False

    logger.info(f"SCAD -> STL: {scad_path}")
    result = subprocess.run(
        [OPENSCAD_PATH, "-o", stl_path, scad_path],
        capture_output=True,
        text=True
    )

    if not os.path.exists(stl_path):
        logger.error(f"STL生成に失敗: {result.stderr}")
        return False

    return True


def load_amf(input_path: str):
    """AMFファイルを読み込んでtrimeshメッシュを返す"""
    import trimesh

    logger.info(f"AMFを読み込み中: {input_path}")

    try:
        tree = ET.parse(input_path)
        root = tree.getroot()

        # AMF名前空間を処理
        ns = {'amf': 'http://amf.io/spec/2015/amf'}
        if root.tag.startswith('{'):
            ns_uri = root.tag.split('}')[0][1:]
            ns = {'amf': ns_uri}
            prefix = f"{{{ns_uri}}}"
        else:
            prefix = ""

        vertices = []
        faces = []

        # 頂点を収集
        for vertex in root.iter(f"{prefix}vertex" if prefix else "vertex"):
            coords = vertex.find(f"{prefix}coordinates" if prefix else "coordinates")
            if coords is not None:
                x = float(coords.find(f"{prefix}x" if prefix else "x").text)
                y = float(coords.find(f"{prefix}y" if prefix else "y").text)
                z = float(coords.find(f"{prefix}z" if prefix else "z").text)
                vertices.append([x, y, z])

        # 三角形を収集
        for triangle in root.iter(f"{prefix}triangle" if prefix else "triangle"):
            v1 = int(triangle.find(f"{prefix}v1" if prefix else "v1").text)
            v2 = int(triangle.find(f"{prefix}v2" if prefix else "v2").text)
            v3 = int(triangle.find(f"{prefix}v3" if prefix else "v3").text)
            faces.append([v1, v2, v3])

        if not vertices or not faces:
            raise ValueError("AMFファイルに有効なメッシュデータがありません")

        mesh = trimesh.Trimesh(vertices=np.array(vertices), faces=np.array(faces))
        logger.info(f"AMF読み込み完了: 頂点数={len(vertices)}, 面数={len(faces)}")
        return mesh

    except Exception as e:
        logger.error(f"AMF読み込みに失敗: {e}")
        return None


def load_fbx(input_path: str):
    """FBXファイルをassimp-pyで読み込んでtrimeshメッシュを返す"""
    import trimesh

    logger.info(f"FBXを読み込み中 (assimp-py): {input_path}")

    try:
        import assimp_py

        scene = assimp_py.import_file(input_path, assimp_py.Process_Triangulate)

        if not scene or not scene.meshes:
            raise ValueError("FBXファイルにメッシュが見つかりません")

        all_vertices = []
        all_faces = []
        vertex_offset = 0

        for mesh in scene.meshes:
            vertices = np.array(mesh.vertices).reshape(-1, 3)
            all_vertices.append(vertices)

            # インデックスを処理（三角形化済み）
            indices = np.array(mesh.indices)
            for i in range(0, len(indices), 3):
                all_faces.append([
                    indices[i] + vertex_offset,
                    indices[i + 1] + vertex_offset,
                    indices[i + 2] + vertex_offset
                ])

            vertex_offset += len(vertices)

        combined_vertices = np.vstack(all_vertices)
        combined_faces = np.array(all_faces)

        mesh = trimesh.Trimesh(vertices=combined_vertices, faces=combined_faces)
        logger.info(f"FBX読み込み完了: 頂点数={len(combined_vertices)}, 面数={len(combined_faces)}")
        return mesh

    except ImportError:
        logger.error("assimp-pyがインストールされていません。pip install assimp-py を実行してください。")
        return None
    except Exception as e:
        logger.error(f"FBX読み込みに失敗: {e}")
        import traceback
        traceback.print_exc()
        return None


def load_mesh_with_trimesh(input_path: str):
    """trimeshを使用してメッシュを読み込む"""
    import trimesh

    ext = os.path.splitext(input_path)[1].lower()
    logger.info(f"trimeshで読み込み中: {input_path} ({ext})")

    # AMFは専用パーサーを使用
    if ext == '.amf':
        return load_amf(input_path)

    # FBXはassimp-pyを使用
    if ext == '.fbx':
        return load_fbx(input_path)

    try:
        # trimeshは多くの形式を自動認識
        mesh = trimesh.load(input_path, force='mesh')

        if isinstance(mesh, trimesh.Scene):
            # シーンの場合、メッシュを結合
            logger.info("シーンからメッシュを抽出中...")
            meshes = []
            for name, geometry in mesh.geometry.items():
                if isinstance(geometry, trimesh.Trimesh):
                    meshes.append(geometry)
            if meshes:
                mesh = trimesh.util.concatenate(meshes)
            else:
                raise ValueError("シーンにメッシュが見つかりません")

        logger.info(f"メッシュ読み込み完了: 頂点数={len(mesh.vertices)}, 面数={len(mesh.faces)}")
        return mesh

    except Exception as e:
        logger.error(f"trimeshでの読み込みに失敗: {e}")
        return None


def mesh_to_step_via_stl(mesh, step_path: str) -> bool:
    """メッシュをSTL経由でSTEPに変換"""
    import trimesh

    # 一時STLファイルを作成
    with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as f:
        temp_stl = f.name

    try:
        # メッシュをSTLに書き出し
        mesh.export(temp_stl, file_type='stl')

        # STLをSTEPに変換
        return stl_to_step_direct(temp_stl, step_path)

    finally:
        if os.path.exists(temp_stl):
            os.unlink(temp_stl)


def stl_to_step_direct(stl_path: str, step_path: str) -> bool:
    """OCP直接使用でSTL->STEP変換"""
    try:
        from OCP.StlAPI import StlAPI_Reader
        from OCP.TopoDS import TopoDS_Shape
        from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
        from OCP.IFSelect import IFSelect_RetDone
        from OCP.Interface import Interface_Static

        logger.info(f"STL -> STEP (OCP): {stl_path}")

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
            logger.info(f"STEP出力完了: {step_path}")
            return True
        else:
            logger.error(f"STEP書き出しステータス: {status}")
            return False

    except ImportError as e:
        logger.error(f"OCPインポートエラー: {e}")
        return False
    except Exception as e:
        logger.error(f"変換エラー: {e}")
        import traceback
        traceback.print_exc()
        return False


def convert_to_step(input_path: str, output_path: str = None) -> tuple[bool, str]:
    """
    任意の3D形式をSTEPに変換

    Args:
        input_path: 入力ファイルパス
        output_path: 出力ファイルパス (省略時は入力と同じディレクトリに.step)

    Returns:
        (成功フラグ, メッセージ)
    """
    if not os.path.exists(input_path):
        return False, f"ファイルが見つかりません: {input_path}"

    ext = os.path.splitext(input_path)[1].lower()

    if ext not in SUPPORTED_FORMATS:
        return False, f"未対応の形式です: {ext}\n対応形式: {', '.join(SUPPORTED_FORMATS.keys())}"

    # 出力パスの決定
    if output_path is None:
        output_path = os.path.splitext(input_path)[0] + '.step'

    # 依存関係チェック
    deps = check_dependencies()

    if not deps['OCP']:
        return False, "OCPがインストールされていません。\npip install cadquery-ocp を実行してください。"

    logger.info(f"変換開始: {input_path} -> {output_path}")
    logger.info(f"形式: {SUPPORTED_FORMATS[ext]}")

    try:
        # SCAD形式の場合
        if ext == '.scad':
            with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as f:
                temp_stl = f.name
            try:
                if not scad_to_stl(input_path, temp_stl):
                    return False, "OpenSCADでのSTL変換に失敗しました"
                if not stl_to_step_direct(temp_stl, output_path):
                    return False, "STL->STEP変換に失敗しました"
                return True, f"変換完了: {output_path}"
            finally:
                if os.path.exists(temp_stl):
                    os.unlink(temp_stl)

        # STL形式の場合（直接変換）
        elif ext == '.stl':
            if stl_to_step_direct(input_path, output_path):
                return True, f"変換完了: {output_path}"
            else:
                return False, "STL->STEP変換に失敗しました"

        # その他のメッシュ形式（trimesh経由）
        else:
            if not deps['trimesh']:
                return False, "trimeshがインストールされていません。\npip install trimesh を実行してください。"

            mesh = load_mesh_with_trimesh(input_path)
            if mesh is None:
                return False, f"{ext}ファイルの読み込みに失敗しました"

            if mesh_to_step_via_stl(mesh, output_path):
                return True, f"変換完了: {output_path}"
            else:
                return False, "メッシュ->STEP変換に失敗しました"

    except Exception as e:
        logger.error(f"変換中にエラー: {e}")
        import traceback
        traceback.print_exc()
        return False, f"変換中にエラーが発生しました: {e}"


def main():
    """コマンドライン実行"""
    if len(sys.argv) < 2:
        print("使い方: python universal_converter.py <入力ファイル> [出力ファイル]")
        print("\n対応形式:")
        for ext, desc in SUPPORTED_FORMATS.items():
            print(f"  {ext}: {desc}")
        print("\n依存ライブラリ:")
        deps = check_dependencies()
        for name, installed in deps.items():
            status = "✓ インストール済み" if installed else "✗ 未インストール"
            print(f"  {name}: {status}")
        sys.exit(1)

    input_path = os.path.abspath(sys.argv[1])
    output_path = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None

    success, message = convert_to_step(input_path, output_path)
    print(message)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
