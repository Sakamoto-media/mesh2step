// 食堂システム デバイス筐体
// 縦: 100mm

// 全体サイズ
height = 120;        // 縦（液晶70mm対応のため拡大）
width = 55;          // 横
depth = 12;          // 厚さ
corner_r = 5;        // 角丸半径

// ソーラーパネル部分
solar_width = 45;
solar_height = 12;
solar_depth = 1;     // 凹みの深さ
solar_y = 48;        // 中心からの位置（上部へ移動）

// ディスプレイ部分
display_width = 40;
display_height = 70;
display_depth = 1.5;
display_y = 0;       // 中心に配置

// ボタン部分
button_width = 16;
button_height = 10;
button_depth = 2;
button_y = -48;      // 中心からの位置（下部へ移動）
button_r = 3;        // ボタンの角丸
button_spacing = 10; // ボタン間の間隔

// 内部空洞（背面くり抜き）
wall_thickness = 2;  // 壁の厚さ
cavity_depth = 9;    // 空洞の深さ

// 壁取付ベース（ケース内寸 - 0.5mm）
base_width = width - wall_thickness*2 - 0.5;    // 51 - 0.5 = 50.5mm
base_height = height - wall_thickness*2 - 0.5;  // 116 - 0.5 = 115.5mm
base_depth = 2;       // 薄くした
base_corner_r = corner_r - 1 - 0.25;  // 内寸の角丸に合わせる

// 爪機構
hook_width = 10;
hook_height = 3;
hook_depth = 2;
hook_offset = 38;    // 中心からの距離
hook_standoff = 4;   // 爪の張り出し高さ（ベースからの立ち上がり）


// メインモジュール
module rounded_box(w, h, d, r) {
    hull() {
        for (x = [-w/2 + r, w/2 - r]) {
            for (y = [-h/2 + r, h/2 - r]) {
                translate([x, y, 0])
                    cylinder(h = d, r = r, $fn = 30);
            }
        }
    }
}

module rounded_rect(w, h, d, r) {
    hull() {
        for (x = [-w/2 + r, w/2 - r]) {
            for (y = [-h/2 + r, h/2 - r]) {
                translate([x, y, 0])
                    cylinder(h = d, r = r, $fn = 20);
            }
        }
    }
}

// 筐体本体
module body() {
    color("DimGray")
    rounded_box(width, height, depth, corner_r);
}

// ソーラーパネル（凹み）
module solar_panel() {
    translate([0, solar_y, depth - solar_depth])
    color("DarkSlateGray")
    cube([solar_width, solar_height, solar_depth + 1], center = true);
}


// ディスプレイ（凹み）
module display() {
    // 外枠（グレー）
    translate([0, display_y, depth - display_depth])
    color("Gray") {
        cube([display_width + 4, display_height + 4, display_depth + 0.5], center = true);
    }
    // 画面（白）
    translate([0, display_y, depth - display_depth + 0.5])
    color("White")
    cube([display_width, display_height, display_depth + 1], center = true);
}

// 背面空洞（内部部品収納用）
module cavity() {
    // メイン空洞
    translate([0, 0, -1])
    rounded_box(width - wall_thickness*2, height - wall_thickness*2, cavity_depth + 1, corner_r - 1);
}

// 本体側の爪受け溝（両側面）
module hook_slots() {
    for (x = [-width/2 - 1, width/2 - hook_depth + 1]) {
        // 上側の溝
        translate([x, hook_offset, depth - hook_height - 1])
        cube([hook_depth + 2, hook_width, hook_height + 1]);
        // 下側の溝
        translate([x, -hook_offset - hook_width, depth - hook_height - 1])
        cube([hook_depth + 2, hook_width, hook_height + 1]);
    }
}

// 壁取付ベース
module wall_base() {
    difference() {
        // ベース本体
        translate([0, 0, -base_depth])
        color("Gray")
        rounded_box(base_width, base_height, base_depth, base_corner_r);

        // ネジ穴（4箇所）
        for (x = [-base_width/2 + 8, base_width/2 - 8]) {
            for (y = [-base_height/2 + 10, base_height/2 - 10]) {
                translate([x, y, -base_depth - 1])
                cylinder(h = base_depth + 2, r = 2, $fn = 20);
            }
        }
    }

    // 爪（両側面から張り出し）
    for (x = [-base_width/2, base_width/2 - hook_depth]) {
        // 上側の爪
        translate([x, hook_offset, 0])
        color("DarkGray")
        hook_with_standoff();
        // 下側の爪
        translate([x, -hook_offset - hook_width, 0])
        color("DarkGray")
        hook_with_standoff();
    }
}

// 爪形状（梁と張り出し付き）
module hook_with_standoff() {
    beam_height = depth - hook_height - 1 - base_depth;  // ケース溝位置に合わせた梁の高さ

    // 梁（立ち上がり部分）
    cube([hook_depth, hook_width, beam_height]);

    // 爪部分（梁の上に配置）
    translate([0, 0, beam_height - hook_height])
    hull() {
        translate([0, 0, hook_height])
        cube([hook_depth, hook_width, 0.1]);
        cube([hook_depth * 0.5, hook_width, 0.1]);
    }
}


// ボタン（2つ）
module buttons() {
    // 左ボタン
    translate([-(button_width/2 + button_spacing/2), button_y, depth - button_depth + 1])
    color("DarkGray")
    rounded_rect(button_width, button_height, button_depth + 1, button_r);

    // 右ボタン
    translate([(button_width/2 + button_spacing/2), button_y, depth - button_depth + 1])
    color("DarkGray")
    rounded_rect(button_width, button_height, button_depth + 1, button_r);
}

// 組み立て
// 本体
difference() {
    body();
    solar_panel();
    display();
    cavity();
    hook_slots();
}
buttons();

// 壁取付ベース（本体の後ろに配置して確認用）
translate([0, 0, -3])
wall_base();
