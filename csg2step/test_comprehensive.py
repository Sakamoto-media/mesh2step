#!/usr/bin/env python3
"""
SCAD2STEP GUI 総合テストレポート
ヘッドレス環境でのGUIテスト
"""

import os
import sys
import time
import tempfile
from pathlib import Path

# GUIスクリプトをインポート
sys.path.insert(0, "/Users/sakamotoryouken/Desktop/明後日工房/食堂システム/3D/csg2step")

TEST_SCAD_FILE = "/Users/sakamotoryouken/Desktop/明後日工房/食堂システム/3D/cafeteria_device.scad"


def print_header(title):
    """ヘッダー表示"""
    print("\n" + "="*70)
    print(f"{title}")
    print("="*70)


def print_test_result(test_name, passed, message=""):
    """テスト結果を表示"""
    status = "✓ 成功" if passed else "✗ 失敗"
    print(f"\n[{status}] {test_name}")
    if message:
        for line in message.split('\n'):
            print(f"    {line}")


def test_module_structure():
    """モジュール構造のテスト"""
    print_header("テスト1: モジュール構造検証")

    try:
        from scad2step_gui import ScadToStepConverter, App

        # クラスが正しく定義されているか
        assert hasattr(ScadToStepConverter, 'convert'), "ScadToStepConverter.convert メソッドが存在しません"
        assert hasattr(ScadToStepConverter, 'scad_to_stl'), "ScadToStepConverter.scad_to_stl メソッドが存在しません"
        assert hasattr(ScadToStepConverter, 'stl_to_step'), "ScadToStepConverter.stl_to_step メソッドが存在しません"

        assert hasattr(App, '_select_input_file'), "App._select_input_file メソッドが存在しません"
        assert hasattr(App, '_select_output_file'), "App._select_output_file メソッドが存在しません"
        assert hasattr(App, '_start_conversion'), "App._start_conversion メソッドが存在しません"
        assert hasattr(App, '_on_conversion_complete'), "App._on_conversion_complete メソッドが存在しません"
        assert hasattr(App, '_on_conversion_error'), "App._on_conversion_error メソッドが存在しません"

        print_test_result("モジュール構造検証", True,
                         "すべての必要なクラスとメソッドが正しく定義されています")
        return True

    except Exception as e:
        print_test_result("モジュール構造検証", False, f"エラー: {e}")
        return False


def test_converter_initialization():
    """Converterクラスの初期化テスト"""
    print_header("テスト2: Converterクラス初期化")

    try:
        from scad2step_gui import ScadToStepConverter

        converter = ScadToStepConverter()

        # OpenSCADパスが検出されているか
        if converter.openscad_path:
            msg = f"OpenSCADパス: {converter.openscad_path}\nOpenSCADが正常に検出されました"
            print_test_result("Converter初期化", True, msg)
            return True
        else:
            print_test_result("Converter初期化", False, "OpenSCADが検出されませんでした")
            return False

    except Exception as e:
        print_test_result("Converter初期化", False, f"エラー: {e}")
        return False


def test_file_validation():
    """ファイル検証テスト"""
    print_header("テスト3: ファイル検証")

    try:
        # テストファイルの存在確認
        if not os.path.exists(TEST_SCAD_FILE):
            print_test_result("ファイル検証", False,
                            f"テストファイルが見つかりません: {TEST_SCAD_FILE}")
            return False

        file_size = os.path.getsize(TEST_SCAD_FILE)

        # ファイルが空でないか
        if file_size == 0:
            print_test_result("ファイル検証", False, "テストファイルが空です")
            return False

        # ファイルが読み取り可能か
        with open(TEST_SCAD_FILE, 'r') as f:
            content = f.read()
            if not content.strip():
                print_test_result("ファイル検証", False, "ファイル内容が空です")
                return False

        msg = f"テストファイル: {TEST_SCAD_FILE}\nファイルサイズ: {file_size} bytes\nファイルは読み取り可能です"
        print_test_result("ファイル検証", True, msg)
        return True

    except Exception as e:
        print_test_result("ファイル検証", False, f"エラー: {e}")
        return False


def test_scad_to_stl_conversion():
    """SCAD → STL 変換テスト"""
    print_header("テスト4: SCAD → STL 変換")

    try:
        from scad2step_gui import ScadToStepConverter

        converter = ScadToStepConverter()

        if not converter.openscad_path:
            print_test_result("SCAD → STL 変換", False, "OpenSCADが検出されていません")
            return False

        # 一時STLファイル
        with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as f:
            stl_path = f.name

        try:
            print("  変換処理を実行中...")
            start_time = time.time()

            converter.scad_to_stl(TEST_SCAD_FILE, stl_path)

            elapsed = time.time() - start_time

            # STLファイルが生成されたか
            if not os.path.exists(stl_path):
                print_test_result("SCAD → STL 変換", False, "STLファイルが生成されませんでした")
                return False

            file_size = os.path.getsize(stl_path)

            # ファイルサイズが妥当か（少なくとも100バイト以上）
            if file_size < 100:
                print_test_result("SCAD → STL 変換", False,
                                f"STLファイルが小さすぎます: {file_size} bytes")
                return False

            msg = f"変換時間: {elapsed:.2f}秒\nSTLファイルサイズ: {file_size} bytes\n変換が正常に完了しました"
            print_test_result("SCAD → STL 変換", True, msg)
            return True

        finally:
            # クリーンアップ
            if os.path.exists(stl_path):
                os.unlink(stl_path)

    except Exception as e:
        print_test_result("SCAD → STL 変換", False, f"エラー: {e}")
        return False


def test_stl_to_step_conversion():
    """STL → STEP 変換テスト"""
    print_header("テスト5: STL → STEP 変換")

    try:
        from scad2step_gui import ScadToStepConverter

        converter = ScadToStepConverter()

        # まずSTLを生成
        with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as f:
            stl_path = f.name

        with tempfile.NamedTemporaryFile(suffix='.step', delete=False) as f:
            step_path = f.name

        try:
            # SCAD → STL
            print("  SCAD → STL 変換中...")
            converter.scad_to_stl(TEST_SCAD_FILE, stl_path)

            # STL → STEP
            print("  STL → STEP 変換中...")
            start_time = time.time()

            converter.stl_to_step(stl_path, step_path)

            elapsed = time.time() - start_time

            # STEPファイルが生成されたか
            if not os.path.exists(step_path):
                print_test_result("STL → STEP 変換", False, "STEPファイルが生成されませんでした")
                return False

            file_size = os.path.getsize(step_path)

            # ファイルサイズが妥当か
            if file_size < 100:
                print_test_result("STL → STEP 変換", False,
                                f"STEPファイルが小さすぎます: {file_size} bytes")
                return False

            # STEPファイルの内容を簡易検証
            with open(step_path, 'r') as f:
                content = f.read(100)
                if 'ISO-10303-21' not in content:
                    print_test_result("STL → STEP 変換", False,
                                    "STEPファイルのヘッダーが正しくありません")
                    return False

            msg = f"変換時間: {elapsed:.2f}秒\nSTEPファイルサイズ: {file_size} bytes\n変換が正常に完了しました"
            print_test_result("STL → STEP 変換", True, msg)
            return True

        finally:
            # クリーンアップ
            if os.path.exists(stl_path):
                os.unlink(stl_path)
            if os.path.exists(step_path):
                os.unlink(step_path)

    except Exception as e:
        print_test_result("STL → STEP 変換", False, f"エラー: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_end_to_end_conversion():
    """エンドツーエンド変換テスト（SCAD → STEP 直接）"""
    print_header("テスト6: エンドツーエンド変換（SCAD → STEP）")

    try:
        from scad2step_gui import ScadToStepConverter

        converter = ScadToStepConverter()

        with tempfile.NamedTemporaryFile(suffix='.step', delete=False) as f:
            step_path = f.name

        try:
            print("  エンドツーエンド変換を実行中...")
            start_time = time.time()

            # ステータスコールバック
            def status_callback(msg):
                print(f"    → {msg}")

            converter.convert(TEST_SCAD_FILE, step_path, callback=status_callback)

            elapsed = time.time() - start_time

            # STEPファイルが生成されたか
            if not os.path.exists(step_path):
                print_test_result("エンドツーエンド変換", False, "STEPファイルが生成されませんでした")
                return False

            file_size = os.path.getsize(step_path)

            # ファイルサイズが妥当か
            if file_size < 100:
                print_test_result("エンドツーエンド変換", False,
                                f"STEPファイルが小さすぎます: {file_size} bytes")
                return False

            msg = f"変換時間: {elapsed:.2f}秒\nSTEPファイルサイズ: {file_size} bytes\n完全な変換パイプラインが正常に動作しました"
            print_test_result("エンドツーエンド変換", True, msg)
            return True

        finally:
            # クリーンアップ
            if os.path.exists(step_path):
                os.unlink(step_path)

    except Exception as e:
        print_test_result("エンドツーエンド変換", False, f"エラー: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_error_handling():
    """エラーハンドリングテスト"""
    print_header("テスト7: エラーハンドリング")

    try:
        from scad2step_gui import ScadToStepConverter

        converter = ScadToStepConverter()

        with tempfile.NamedTemporaryFile(suffix='.step', delete=False) as f:
            step_path = f.name

        try:
            # 存在しないファイルで変換を試みる
            print("  存在しないファイルで変換を試行中...")
            converter.convert("/nonexistent/file.scad", step_path)

            # ここに到達したら失敗
            print_test_result("エラーハンドリング", False,
                            "存在しないファイルに対してエラーが発生しませんでした")
            return False

        except Exception as e:
            # 期待通りエラーが発生
            error_type = type(e).__name__
            msg = f"適切にエラーを検出しました\nエラー型: {error_type}\nエラーメッセージ: {str(e)[:100]}"
            print_test_result("エラーハンドリング", True, msg)
            return True

        finally:
            if os.path.exists(step_path):
                os.unlink(step_path)

    except Exception as e:
        print_test_result("エラーハンドリング", False, f"テスト実行エラー: {e}")
        return False


def test_gui_class_structure():
    """GUIクラス構造テスト（インスタンス化なし）"""
    print_header("テスト8: GUIクラス構造検証")

    try:
        from scad2step_gui import App

        # クラスメソッドの存在確認
        methods = [
            '_setup_ui',
            '_check_queue',
            '_select_input_file',
            '_select_output_file',
            '_update_status',
            '_start_conversion',
            '_run_conversion',
            '_on_conversion_complete',
            '_on_conversion_error'
        ]

        missing_methods = []
        for method in methods:
            if not hasattr(App, method):
                missing_methods.append(method)

        if missing_methods:
            msg = f"以下のメソッドが見つかりません:\n" + "\n".join(f"  - {m}" for m in missing_methods)
            print_test_result("GUIクラス構造", False, msg)
            return False

        msg = f"すべての必要なメソッドが定義されています\n確認したメソッド数: {len(methods)}"
        print_test_result("GUIクラス構造", True, msg)
        return True

    except Exception as e:
        print_test_result("GUIクラス構造", False, f"エラー: {e}")
        return False


def main():
    """メインテスト実行"""
    print_header("SCAD2STEP GUI 総合テストレポート")
    print("テスト実行日時:", time.strftime("%Y-%m-%d %H:%M:%S"))

    # テストスイート実行
    results = []

    results.append(("モジュール構造検証", test_module_structure()))
    results.append(("Converter初期化", test_converter_initialization()))
    results.append(("ファイル検証", test_file_validation()))
    results.append(("SCAD → STL 変換", test_scad_to_stl_conversion()))
    results.append(("STL → STEP 変換", test_stl_to_step_conversion()))
    results.append(("エンドツーエンド変換", test_end_to_end_conversion()))
    results.append(("エラーハンドリング", test_error_handling()))
    results.append(("GUIクラス構造", test_gui_class_structure()))

    # 最終レポート
    print_header("最終テストレポート")

    passed_count = sum(1 for _, result in results if result)
    total_count = len(results)

    print(f"\n総テスト数: {total_count}")
    print(f"成功: {passed_count}")
    print(f"失敗: {total_count - passed_count}")
    print(f"成功率: {passed_count/total_count*100:.1f}%")

    print("\n詳細:")
    for i, (name, result) in enumerate(results, 1):
        status = "✓" if result else "✗"
        print(f"  {i}. [{status}] {name}")

    print("\n" + "="*70)

    if passed_count == total_count:
        print("全テストが成功しました！")
        print("="*70 + "\n")
        return 0
    else:
        print(f"{total_count - passed_count}件のテストが失敗しました")
        print("="*70 + "\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
