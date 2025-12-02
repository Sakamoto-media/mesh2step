#!/usr/bin/env python3
"""
食堂システム デバイス筐体 - CadQueryソリッドモデル
OpenSCADのデータをCadQueryで再構築してSTEP出力
"""

import cadquery as cq
from cadquery import exporters

# === パラメータ（OpenSCADと同じ値） ===

# 全体サイズ
height = 120
width = 55
depth = 12
corner_r = 5

# ソーラーパネル部分
solar_width = 45
solar_height = 12
solar_depth = 1
solar_y = 48

# ディスプレイ部分
display_width = 40
display_height = 70
display_depth = 1.5
display_y = 0

# ボタン部分
button_width = 16
button_height = 10
button_depth = 2
button_y = -48
button_r = 3
button_spacing = 10

# 内部空洞
wall_thickness = 2
cavity_depth = 9

# 壁取付ベース
base_width = width - wall_thickness * 2 - 0.5
base_height = height - wall_thickness * 2 - 0.5
base_depth = 2
base_corner_r = corner_r - 1 - 0.25

# 爪機構
hook_width = 10
hook_height = 3
hook_depth = 2
hook_offset = 38


def create_rounded_box(w, h, d, r):
    """角丸ボックスを作成"""
    return (
        cq.Workplane("XY")
        .box(w - 2*r, h, d, centered=(True, True, False))
        .faces(">Z or <Z")
        .shell(-r)
        .union(
            cq.Workplane("XY")
            .box(w, h - 2*r, d, centered=(True, True, False))
        )
        # 四隅に円柱を追加
        .union(
            cq.Workplane("XY")
            .pushPoints([
                (w/2 - r, h/2 - r),
                (w/2 - r, -h/2 + r),
                (-w/2 + r, h/2 - r),
                (-w/2 + r, -h/2 + r),
            ])
            .circle(r)
            .extrude(d)
        )
    )


def create_body():
    """筐体本体を作成"""
    # 角丸の長方形ボックス
    body = (
        cq.Workplane("XY")
        .rect(width - 2*corner_r, height)
        .extrude(depth)
        .union(
            cq.Workplane("XY")
            .rect(width, height - 2*corner_r)
            .extrude(depth)
        )
        .union(
            cq.Workplane("XY")
            .pushPoints([
                (width/2 - corner_r, height/2 - corner_r),
                (width/2 - corner_r, -height/2 + corner_r),
                (-width/2 + corner_r, height/2 - corner_r),
                (-width/2 + corner_r, -height/2 + corner_r),
            ])
            .circle(corner_r)
            .extrude(depth)
        )
    )

    # ソーラーパネル凹み
    body = body.cut(
        cq.Workplane("XY")
        .center(0, solar_y)
        .rect(solar_width, solar_height)
        .extrude(depth)
        .translate((0, 0, depth - solar_depth))
    )

    # ディスプレイ凹み（外枠）
    body = body.cut(
        cq.Workplane("XY")
        .center(0, display_y)
        .rect(display_width + 4, display_height + 4)
        .extrude(depth)
        .translate((0, 0, depth - display_depth))
    )

    # 背面空洞
    cavity_r = corner_r - 1
    cavity = (
        cq.Workplane("XY")
        .rect(width - wall_thickness*2 - 2*cavity_r, height - wall_thickness*2)
        .extrude(cavity_depth)
        .union(
            cq.Workplane("XY")
            .rect(width - wall_thickness*2, height - wall_thickness*2 - 2*cavity_r)
            .extrude(cavity_depth)
        )
        .union(
            cq.Workplane("XY")
            .pushPoints([
                ((width - wall_thickness*2)/2 - cavity_r, (height - wall_thickness*2)/2 - cavity_r),
                ((width - wall_thickness*2)/2 - cavity_r, -(height - wall_thickness*2)/2 + cavity_r),
                (-(width - wall_thickness*2)/2 + cavity_r, (height - wall_thickness*2)/2 - cavity_r),
                (-(width - wall_thickness*2)/2 + cavity_r, -(height - wall_thickness*2)/2 + cavity_r),
            ])
            .circle(cavity_r)
            .extrude(cavity_depth)
        )
    )
    body = body.cut(cavity)

    # 爪受け溝（両側面）
    slot_positions = [
        (width/2 - hook_depth/2, hook_offset + hook_width/2),
        (width/2 - hook_depth/2, -hook_offset - hook_width/2),
        (-width/2 + hook_depth/2, hook_offset + hook_width/2),
        (-width/2 + hook_depth/2, -hook_offset - hook_width/2),
    ]
    for x, y in slot_positions:
        body = body.cut(
            cq.Workplane("XY")
            .center(x, y)
            .rect(hook_depth + 2, hook_width)
            .extrude(hook_height + 1)
            .translate((0, 0, depth - hook_height - 1))
        )

    return body


def create_button(x_offset):
    """ボタンを作成（角丸）"""
    r = button_r
    btn = (
        cq.Workplane("XY")
        .center(x_offset, button_y)
        .rect(button_width - 2*r, button_height)
        .extrude(button_depth)
        .union(
            cq.Workplane("XY")
            .center(x_offset, button_y)
            .rect(button_width, button_height - 2*r)
            .extrude(button_depth)
        )
        .union(
            cq.Workplane("XY")
            .pushPoints([
                (x_offset + button_width/2 - r, button_y + button_height/2 - r),
                (x_offset + button_width/2 - r, button_y - button_height/2 + r),
                (x_offset - button_width/2 + r, button_y + button_height/2 - r),
                (x_offset - button_width/2 + r, button_y - button_height/2 + r),
            ])
            .circle(r)
            .extrude(button_depth)
        )
        .translate((0, 0, depth - button_depth + 1))
    )
    return btn


def create_buttons():
    """2つのボタンを作成"""
    left_x = -(button_width/2 + button_spacing/2)
    right_x = button_width/2 + button_spacing/2

    return create_button(left_x).union(create_button(right_x))


def create_wall_base():
    """壁取付ベースを作成"""
    r = base_corner_r

    # ベース本体
    base = (
        cq.Workplane("XY")
        .rect(base_width - 2*r, base_height)
        .extrude(base_depth)
        .union(
            cq.Workplane("XY")
            .rect(base_width, base_height - 2*r)
            .extrude(base_depth)
        )
        .union(
            cq.Workplane("XY")
            .pushPoints([
                (base_width/2 - r, base_height/2 - r),
                (base_width/2 - r, -base_height/2 + r),
                (-base_width/2 + r, base_height/2 - r),
                (-base_width/2 + r, -base_height/2 + r),
            ])
            .circle(r)
            .extrude(base_depth)
        )
    )

    # ネジ穴
    hole_positions = [
        (base_width/2 - 8, base_height/2 - 10),
        (base_width/2 - 8, -base_height/2 + 10),
        (-base_width/2 + 8, base_height/2 - 10),
        (-base_width/2 + 8, -base_height/2 + 10),
    ]
    for x, y in hole_positions:
        base = base.cut(
            cq.Workplane("XY")
            .center(x, y)
            .circle(2)
            .extrude(base_depth)
        )

    # 爪（梁付き）
    beam_height = depth - hook_height - 1 - base_depth

    hook_positions = [
        (base_width/2 - hook_depth/2, hook_offset + hook_width/2),
        (base_width/2 - hook_depth/2, -hook_offset - hook_width/2),
        (-base_width/2 + hook_depth/2, hook_offset + hook_width/2),
        (-base_width/2 + hook_depth/2, -hook_offset - hook_width/2),
    ]

    for x, y in hook_positions:
        # 梁
        beam = (
            cq.Workplane("XY")
            .center(x, y)
            .rect(hook_depth, hook_width)
            .extrude(beam_height)
            .translate((0, 0, base_depth))
        )
        base = base.union(beam)

        # 爪先端（テーパー形状）
        hook_tip = (
            cq.Workplane("XY")
            .center(x, y)
            .rect(hook_depth, hook_width)
            .workplane(offset=hook_height)
            .center(0, 0)
            .rect(hook_depth * 0.5, hook_width)
            .loft()
            .translate((0, 0, base_depth + beam_height - hook_height))
        )
        base = base.union(hook_tip)

    # ベースを背面に配置
    base = base.translate((0, 0, -base_depth - 3))

    return base


def main():
    print("食堂システム デバイス筐体を生成中...")

    # 各パーツを作成
    print("  本体を作成中...")
    body = create_body()

    print("  ボタンを作成中...")
    buttons = create_buttons()

    print("  壁取付ベースを作成中...")
    wall_base = create_wall_base()

    # 本体とボタンを結合
    case = body.union(buttons)

    # 出力パス
    output_dir = "/Users/sakamotoryouken/Desktop/明後日工房/食堂システム/3D"

    # ケース本体をSTEP出力
    print("  ケース本体をSTEP出力中...")
    exporters.export(case, f"{output_dir}/cafeteria_device_case.step")
    print(f"    完了: {output_dir}/cafeteria_device_case.step")

    # 壁取付ベースをSTEP出力
    print("  壁取付ベースをSTEP出力中...")
    exporters.export(wall_base, f"{output_dir}/cafeteria_device_base.step")
    print(f"    完了: {output_dir}/cafeteria_device_base.step")

    # 全体をアセンブリとして出力
    print("  アセンブリをSTEP出力中...")
    assembly = case.union(wall_base)
    exporters.export(assembly, f"{output_dir}/cafeteria_device_assembly.step")
    print(f"    完了: {output_dir}/cafeteria_device_assembly.step")

    print("\n変換完了!")


if __name__ == "__main__":
    main()
