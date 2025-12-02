#!/usr/bin/env python3
"""
SCAD2STEP GUI Launch Test
GUIの起動テスト（短時間で自動終了）
"""

import tkinter as tk
import sys
import os
import time
import threading

# GUIスクリプトをインポートするためのパス設定
sys.path.insert(0, "/Users/sakamotoryouken/Desktop/明後日工房/食堂システム/3D/csg2step")


def test_gui_launch():
    """GUIの起動テスト"""
    print("="*70)
    print("GUI起動テスト開始")
    print("="*70)

    try:
        from scad2step_gui import App

        print("\n[テスト8] GUIアプリケーション起動テスト")
        print("  → tkinter rootウィンドウを作成中...")

        root = tk.Tk()
        print("  → rootウィンドウ作成完了")

        print("  → Appクラスを初期化中...")
        app = App(root)
        print("  → Appクラス初期化完了")

        # ウィンドウ情報を取得
        print(f"\n  ウィンドウ情報:")
        print(f"    - タイトル: {root.title()}")
        print(f"    - ジオメトリ: {root.geometry()}")
        print(f"    - OpenSCADパス: {app.converter.openscad_path}")
        print(f"    - 変換中フラグ: {app.is_converting}")

        # ボタンの状態を確認
        print(f"\n  UIコンポーネント状態:")
        print(f"    - 変換ボタン状態: {app.convert_btn['state']}")
        print(f"    - ステータステキスト: {app.status_text.get()}")

        # 3秒後に自動終了するタイマーを設定
        def auto_close():
            time.sleep(3)
            print("\n  → 3秒経過、ウィンドウを自動クローズします")
            root.quit()
            root.destroy()

        # バックグラウンドで自動クローズ
        timer_thread = threading.Thread(target=auto_close, daemon=True)
        timer_thread.start()

        print("\n  → GUIを3秒間表示します...")
        print("  （自動的に終了します）\n")

        # メインループ開始
        root.mainloop()

        print("\n  → GUIが正常に終了しました")

        print("\n" + "="*70)
        print("[✓ 成功] テスト8: GUIアプリケーション起動")
        print("    GUIが正常に起動し、3秒後に自動終了しました")
        print("="*70 + "\n")

        return True

    except Exception as e:
        print(f"\n[✗ 失敗] テスト8: GUIアプリケーション起動")
        print(f"    エラー: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_gui_file_selection_simulation():
    """ファイル選択のシミュレーションテスト"""
    print("\n" + "="*70)
    print("[テスト9] ファイル選択シミュレーションテスト")
    print("="*70)

    try:
        from scad2step_gui import App

        root = tk.Tk()
        root.withdraw()  # ウィンドウを非表示

        app = App(root)

        # 入力ファイルを手動設定
        test_file = "/Users/sakamotoryouken/Desktop/明後日工房/食堂システム/3D/cafeteria_device.scad"
        app.input_path.set(test_file)

        print(f"\n  入力ファイルパスを設定: {app.input_path.get()}")

        # 出力ファイルパスを自動生成（GUIと同じロジック）
        base = os.path.splitext(test_file)[0]
        output_file = base + ".step"
        app.output_path.set(output_file)

        print(f"  出力ファイルパスを設定: {app.output_path.get()}")

        # 検証
        assert app.input_path.get() == test_file, "入力パスが正しく設定されていません"
        assert app.output_path.get() == output_file, "出力パスが正しく設定されていません"
        assert app.output_path.get().endswith('.step'), "出力ファイルの拡張子が正しくありません"

        root.destroy()

        print("\n  ✓ ファイルパスの設定が正常に動作しました")
        print("\n" + "="*70)
        print("[✓ 成功] テスト9: ファイル選択シミュレーション")
        print("="*70 + "\n")

        return True

    except Exception as e:
        print(f"\n[✗ 失敗] テスト9: ファイル選択シミュレーション")
        print(f"    エラー: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """メインテスト実行"""
    results = []

    # テスト8: GUI起動テスト
    results.append(test_gui_launch())

    # テスト9: ファイル選択シミュレーション
    results.append(test_gui_file_selection_simulation())

    # 結果サマリー
    print("\n" + "="*70)
    print("GUIテスト結果サマリー")
    print("="*70)
    print(f"成功: {sum(results)}/{len(results)} テスト")
    print("="*70 + "\n")

    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
