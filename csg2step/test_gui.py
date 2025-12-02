#!/usr/bin/env python3
"""
SCAD2STEP GUI Automated Test Suite
GUIアプリケーションの自動テストスクリプト
"""

import os
import sys
import time
import subprocess
import tempfile
from pathlib import Path

# テスト対象のパス
GUI_SCRIPT = "/Users/sakamotoryouken/Desktop/明後日工房/食堂システム/3D/csg2step/scad2step_gui.py"
TEST_SCAD_FILE = "/Users/sakamotoryouken/Desktop/明後日工房/食堂システム/3D/cafeteria_device.scad"


class TestResult:
    """テスト結果を保持するクラス"""
    def __init__(self):
        self.tests = []
        self.passed = 0
        self.failed = 0

    def add_test(self, name, passed, message=""):
        self.tests.append({
            "name": name,
            "passed": passed,
            "message": message
        })
        if passed:
            self.passed += 1
        else:
            self.failed += 1

    def print_results(self):
        print("\n" + "="*70)
        print("テスト結果サマリー")
        print("="*70)

        for test in self.tests:
            status = "✓ 成功" if test["passed"] else "✗ 失敗"
            print(f"\n[{status}] {test['name']}")
            if test["message"]:
                print(f"    {test['message']}")

        print("\n" + "="*70)
        print(f"合計: {len(self.tests)}件 / 成功: {self.passed}件 / 失敗: {self.failed}件")
        print("="*70 + "\n")

        return self.failed == 0


def test_1_import_modules(result):
    """テスト1: 必要なモジュールがインポートできるか"""
    print("\n[テスト1] モジュールインポートチェック")

    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        import subprocess
        import tempfile
        import threading
        import queue

        result.add_test(
            "テスト1: モジュールインポート",
            True,
            "すべての必要なモジュールがインポートできました"
        )
        return True

    except ImportError as e:
        result.add_test(
            "テスト1: モジュールインポート",
            False,
            f"モジュールのインポートエラー: {e}"
        )
        return False


def test_2_openscad_detection(result):
    """テスト2: OpenSCADが検出できるか"""
    print("\n[テスト2] OpenSCAD検出チェック")

    openscad_paths = [
        "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD",
        "/Applications/OpenSCAD-2021.01.app/Contents/MacOS/OpenSCAD",
        "/usr/bin/openscad",
        "/usr/local/bin/openscad",
    ]

    found_path = None
    for path in openscad_paths:
        if os.path.exists(path):
            found_path = path
            break

    if found_path:
        result.add_test(
            "テスト2: OpenSCAD検出",
            True,
            f"OpenSCADが検出されました: {found_path}"
        )
        return True
    else:
        result.add_test(
            "テスト2: OpenSCAD検出",
            False,
            "OpenSCADが見つかりません。変換処理のテストはスキップされます。"
        )
        return False


def test_3_ocp_library(result):
    """テスト3: OCP（CadQuery）ライブラリが利用可能か"""
    print("\n[テスト3] OCPライブラリチェック")

    try:
        from OCP.StlAPI import StlAPI_Reader
        from OCP.TopoDS import TopoDS_Shape
        from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
        from OCP.IFSelect import IFSelect_RetDone
        from OCP.Interface import Interface_Static

        result.add_test(
            "テスト3: OCPライブラリ",
            True,
            "OCPライブラリがインストールされています"
        )
        return True

    except ImportError as e:
        result.add_test(
            "テスト3: OCPライブラリ",
            False,
            f"OCPライブラリがインストールされていません: {e}"
        )
        return False


def test_4_test_file_exists(result):
    """テスト4: テスト用のSCADファイルが存在するか"""
    print("\n[テスト4] テストファイル存在チェック")

    if os.path.exists(TEST_SCAD_FILE):
        file_size = os.path.getsize(TEST_SCAD_FILE)
        result.add_test(
            "テスト4: テストファイル存在",
            True,
            f"ファイルが存在します: {TEST_SCAD_FILE} ({file_size} bytes)"
        )
        return True
    else:
        result.add_test(
            "テスト4: テストファイル存在",
            False,
            f"ファイルが見つかりません: {TEST_SCAD_FILE}"
        )
        return False


def test_5_converter_class(result):
    """テスト5: ScadToStepConverterクラスの初期化"""
    print("\n[テスト5] Converterクラス初期化チェック")

    try:
        # GUIスクリプトから直接インポート
        sys.path.insert(0, os.path.dirname(GUI_SCRIPT))
        from scad2step_gui import ScadToStepConverter

        converter = ScadToStepConverter()

        if converter.openscad_path:
            result.add_test(
                "テスト5: Converterクラス初期化",
                True,
                f"Converterクラスが正常に初期化されました（OpenSCAD: {converter.openscad_path}）"
            )
            return True
        else:
            result.add_test(
                "テスト5: Converterクラス初期化",
                True,
                "Converterクラスが初期化されましたが、OpenSCADは未検出です"
            )
            return True

    except Exception as e:
        result.add_test(
            "テスト5: Converterクラス初期化",
            False,
            f"初期化エラー: {e}"
        )
        return False


def test_6_conversion_process(result, has_openscad, has_ocp):
    """テスト6: 実際の変換処理テスト（統合テスト）"""
    print("\n[テスト6] 変換処理統合テスト")

    if not has_openscad:
        result.add_test(
            "テスト6: 変換処理",
            False,
            "OpenSCADが検出されないため、テストをスキップしました"
        )
        return False

    if not has_ocp:
        result.add_test(
            "テスト6: 変換処理",
            False,
            "OCPライブラリがないため、テストをスキップしました"
        )
        return False

    if not os.path.exists(TEST_SCAD_FILE):
        result.add_test(
            "テスト6: 変換処理",
            False,
            "テストファイルが存在しないため、テストをスキップしました"
        )
        return False

    try:
        sys.path.insert(0, os.path.dirname(GUI_SCRIPT))
        from scad2step_gui import ScadToStepConverter

        converter = ScadToStepConverter()

        # 一時的な出力ファイル
        with tempfile.NamedTemporaryFile(suffix='.step', delete=False) as f:
            output_path = f.name

        print(f"  入力: {TEST_SCAD_FILE}")
        print(f"  出力: {output_path}")
        print("  変換処理を開始します...")

        start_time = time.time()

        # 変換実行
        converter.convert(
            TEST_SCAD_FILE,
            output_path,
            callback=lambda msg: print(f"    → {msg}")
        )

        elapsed_time = time.time() - start_time

        # 結果検証
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)

            # ファイルサイズチェック（STEPファイルは通常数KB以上）
            if file_size > 100:
                result.add_test(
                    "テスト6: 変換処理",
                    True,
                    f"変換成功 ({elapsed_time:.2f}秒, {file_size} bytes)"
                )

                # クリーンアップ
                os.unlink(output_path)
                return True
            else:
                result.add_test(
                    "テスト6: 変換処理",
                    False,
                    f"出力ファイルが小さすぎます ({file_size} bytes)"
                )
                os.unlink(output_path)
                return False
        else:
            result.add_test(
                "テスト6: 変換処理",
                False,
                "出力ファイルが生成されませんでした"
            )
            return False

    except Exception as e:
        result.add_test(
            "テスト6: 変換処理",
            False,
            f"変換エラー: {e}"
        )

        # クリーンアップ
        if 'output_path' in locals() and os.path.exists(output_path):
            os.unlink(output_path)

        return False


def test_7_error_handling(result):
    """テスト7: エラーハンドリングのテスト"""
    print("\n[テスト7] エラーハンドリングチェック")

    try:
        sys.path.insert(0, os.path.dirname(GUI_SCRIPT))
        from scad2step_gui import ScadToStepConverter

        converter = ScadToStepConverter()

        # 存在しないファイルでテスト
        with tempfile.NamedTemporaryFile(suffix='.step', delete=False) as f:
            output_path = f.name

        try:
            converter.convert(
                "/nonexistent/file.scad",
                output_path
            )
            # エラーが発生しなかった場合は失敗
            result.add_test(
                "テスト7: エラーハンドリング",
                False,
                "存在しないファイルに対してエラーが発生しませんでした"
            )
            return False

        except Exception as e:
            # 期待通りエラーが発生
            result.add_test(
                "テスト7: エラーハンドリング",
                True,
                f"適切にエラーをキャッチしました: {type(e).__name__}"
            )
            return True
        finally:
            if os.path.exists(output_path):
                os.unlink(output_path)

    except Exception as e:
        result.add_test(
            "テスト7: エラーハンドリング",
            False,
            f"テスト実行エラー: {e}"
        )
        return False


def main():
    """メインテスト実行"""
    print("="*70)
    print("SCAD2STEP GUI - 自動テストスイート")
    print("="*70)

    result = TestResult()

    # テスト実行
    test_1_import_modules(result)
    has_openscad = test_2_openscad_detection(result)
    has_ocp = test_3_ocp_library(result)
    test_4_test_file_exists(result)
    test_5_converter_class(result)
    test_6_conversion_process(result, has_openscad, has_ocp)
    test_7_error_handling(result)

    # 結果表示
    all_passed = result.print_results()

    # 終了コード
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
