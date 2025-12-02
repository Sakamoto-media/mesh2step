# Universal 3D to STEP 変換ツール

様々な3D形式をCADで編集可能なSTEPファイルに変換するツール群です。

## 対応形式

| 形式 | 拡張子 | 説明 | 変換方法 |
|------|--------|------|----------|
| STL | .stl | Stereolithography | 直接変換 |
| OBJ | .obj | Wavefront | trimesh経由 |
| PLY | .ply | Polygon File Format | trimesh経由 |
| 3MF | .3mf | 3D Manufacturing Format | trimesh経由 |
| AMF | .amf | Additive Manufacturing Format | XMLパーサー |
| glTF | .gltf | GL Transmission Format | trimesh経由 |
| GLB | .glb | Binary glTF | trimesh経由 |
| FBX | .fbx | Filmbox | assimp-py経由 |
| DAE | .dae | Collada | pycollada経由 |
| SCAD | .scad | OpenSCAD | OpenSCAD CLI経由 |

## ファイル構成

```
csg2step/
├── README.md                  # このファイル
├── universal_converter.py     # 汎用コンバーター（コマンドライン）
├── mesh2step_gui.py           # GUIアプリケーション
├── MESH2STEP.command          # GUI起動スクリプト（ダブルクリック）
├── simple_converter.py        # 旧：STL経由の簡易変換
├── scad2step_gui.py           # 旧：SCAD専用GUI
├── cafeteria_device_cq.py     # CadQueryによるソリッド再構築例
├── install.sh                 # 依存ライブラリのインストール
└── test_samples/              # テスト用サンプルファイル
```

## クイックスタート

### GUIアプリケーション（推奨）

```bash
# ダブルクリックで起動
MESH2STEP.command

# または
python3 mesh2step_gui.py
```

### コマンドライン

```bash
python3 universal_converter.py input.obj output.step
python3 universal_converter.py input.fbx output.step
python3 universal_converter.py input.scad output.step
```

## 必要なライブラリ

### 基本（必須）
```bash
pip install cadquery-ocp cadquery trimesh numpy
```

### 追加形式サポート
```bash
pip install pycollada  # DAE (Collada) サポート
pip install assimp-py  # FBX サポート
```

### 全てインストール
```bash
pip install cadquery-ocp cadquery trimesh numpy pycollada assimp-py
```

## 変換の仕組み

```
入力ファイル
    ↓
[形式別パーサー]
  - STL → OCP直接読み込み
  - OBJ/PLY/3MF/glTF/GLB → trimesh
  - AMF → XMLパーサー + trimesh
  - FBX → assimp-py
  - DAE → pycollada (trimesh経由)
  - SCAD → OpenSCAD CLI → STL
    ↓
メッシュデータ (vertices, faces)
    ↓
一時STLファイル
    ↓
OCP (OpenCASCADE Python)
    ↓
STEP出力
```

## 注意事項

- 出力はメッシュ（三角形面の集合）としてのSTEPです
- 元のCAD形状（円柱、球など）は保持されません
- 高品質なソリッドが必要な場合は `cafeteria_device_cq.py` のように CadQuery で再構築してください

## 元形式別のファイルサイズ目安

| 入力 | 面数 | STEPサイズ |
|------|------|------------|
| 単純な立方体 | 12面 | 約50KB |
| ティーポット | 6320面 | 約31MB |
| 複雑なモデル | 10000面+ | 50MB以上 |

## トラブルシューティング

### OpenSCADが見つからない
```
OPENSCAD_PATH を環境変数で設定するか、
universal_converter.py の OPENSCAD_PATH を編集してください
```

### FBXが読み込めない
```bash
pip install assimp-py
```

### DAEが読み込めない
```bash
pip install pycollada
```

### glTFで「.binが見つからない」エラー
glTFファイルと同じディレクトリに参照されている.binファイルが必要です。
GLB形式（バイナリglTF）を使用すると単一ファイルで済みます。

## 開発者向け

### 新しい形式のサポートを追加

1. `universal_converter.py` の `SUPPORTED_FORMATS` に形式を追加
2. `load_mesh_with_trimesh()` に専用パーサーを追加
3. テストを実行して動作確認

### APIとして使用

```python
from universal_converter import convert_to_step

success, message = convert_to_step("input.obj", "output.step")
if success:
    print("変換成功")
else:
    print(f"失敗: {message}")
```
