# CSG to STEP 変換ツール

OpenSCADのCSGデータをCADで編集可能なSTEPファイルに変換するツール群です。

## ファイル構成

```
csg2step/
├── README.md                  # このファイル
├── simple_converter.py        # STL経由の簡易変換（メッシュ出力）
├── cafeteria_device_cq.py     # CadQueryによるソリッド再構築
└── install.sh                 # 依存ライブラリのインストール
```

## 変換方法の違い

### 1. simple_converter.py（メッシュ変換）

```
OpenSCAD (.scad) → STL (三角形メッシュ) → STEP (面の集合)
```

**特徴：**
- 自動変換が可能
- 出力は三角形面の集合（メッシュ）
- ファイルサイズが大きい
- CADでの編集が困難

**処理フロー：**
1. OpenSCADのCLIでSCADファイルをSTLに変換
2. OCP（OpenCASCADE Python）でSTLを読み込み
3. STEPフォーマットで書き出し

### 2. cafeteria_device_cq.py（ソリッド再構築）

```
OpenSCAD (.scad) → 手動でCadQueryコードに変換 → STEP (ソリッド)
```

**特徴：**
- 手動でのコード書き換えが必要
- 出力は本物のソリッドモデル
- ファイルサイズが小さい
- CADで自由に編集可能

**処理フロー：**
1. OpenSCADのパラメータをPython変数として定義
2. CadQueryのAPIで形状を構築
   - `Workplane()`: 作業平面の作成
   - `rect()`, `circle()`: 2Dスケッチ
   - `extrude()`: 押し出し
   - `loft()`: ロフト（2つのスケッチ間を滑らかに接続）
   - `cut()`: 切り取り（差集合）
   - `union()`: 結合（和集合）
3. `exporters.export()`でSTEPファイルに出力

## CadQueryの主要API

### ワークプレーン
```python
cq.Workplane("XY")  # XY平面で作業開始
```

### 2Dスケッチ
```python
.rect(width, height)    # 長方形
.circle(radius)         # 円
.center(x, y)           # 中心位置を移動
.pushPoints([(x1,y1), (x2,y2)])  # 複数点に配置
```

### 3D操作
```python
.extrude(height)        # 押し出し
.cut(other)             # 切り取り（ブーリアン差）
.union(other)           # 結合（ブーリアン和）
.translate((x, y, z))   # 移動
.loft()                 # 2つのスケッチ間をロフト
```

### エクスポート
```python
from cadquery import exporters
exporters.export(shape, "output.step")
```

## OpenSCAD → CadQuery 変換のコツ

### 角丸ボックス
OpenSCAD（hull + cylinder）:
```openscad
module rounded_box(w, h, d, r) {
    hull() {
        for (x = [-w/2+r, w/2-r])
            for (y = [-h/2+r, h/2-r])
                translate([x, y, 0])
                    cylinder(h=d, r=r);
    }
}
```

CadQuery（長方形の組み合わせ + 角の円柱）:
```python
def create_rounded_box(w, h, d, r):
    return (
        cq.Workplane("XY")
        .rect(w - 2*r, h).extrude(d)
        .union(cq.Workplane("XY").rect(w, h - 2*r).extrude(d))
        .union(
            cq.Workplane("XY")
            .pushPoints([
                (w/2-r, h/2-r), (w/2-r, -h/2+r),
                (-w/2+r, h/2-r), (-w/2+r, -h/2+r)
            ])
            .circle(r).extrude(d)
        )
    )
```

### 差集合（切り取り）
OpenSCAD:
```openscad
difference() {
    body();
    hole();
}
```

CadQuery:
```python
body.cut(hole)
```

### 和集合（結合）
OpenSCAD:
```openscad
union() {
    part1();
    part2();
}
```

CadQuery:
```python
part1.union(part2)
```

## 必要なライブラリ

```bash
pip install cadquery-ocp cadquery
```

## 使い方

### メッシュ変換（自動・簡易）
```bash
python3 simple_converter.py input.scad output.step
```

### ソリッド変換（手動・高品質）
```bash
# cafeteria_device_cq.py を参考に、対象モデル用のスクリプトを作成
python3 cafeteria_device_cq.py
```

## 出力ファイルの比較

| 変換方法 | ファイルサイズ | 形状タイプ | CAD編集 |
|---------|--------------|-----------|--------|
| simple_converter.py | 4.9MB | メッシュ | 困難 |
| cafeteria_device_cq.py | 350KB | ソリッド | 可能 |
