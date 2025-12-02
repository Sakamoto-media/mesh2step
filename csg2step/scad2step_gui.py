#!/usr/bin/env python3
"""
SCAD to STEP Converter GUI
OpenSCADファイルをSTEPファイルに変換するGUIアプリケーション
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import subprocess
import tempfile
import threading
import queue
import logging
from datetime import datetime

# オプショナルなドラッグ&ドロップサポート
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DRAG_DROP_AVAILABLE = True
except ImportError:
    DRAG_DROP_AVAILABLE = False
    TkinterDnD = None
    DND_FILES = None

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scad2step_converter.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# OpenSCADのパス
OPENSCAD_PATHS = [
    "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD",
    "/Applications/OpenSCAD-2021.01.app/Contents/MacOS/OpenSCAD",
    "/usr/bin/openscad",
    "/usr/local/bin/openscad",
]


class ScadToStepConverter:
    """SCAD to STEP 変換クラス"""

    def __init__(self):
        self.openscad_path = self._find_openscad()
        logger.info(f"OpenSCAD path: {self.openscad_path}")

    def _find_openscad(self):
        """OpenSCADを探す"""
        logger.info("OpenSCADを検索中...")
        for path in OPENSCAD_PATHS:
            if os.path.exists(path):
                logger.info(f"OpenSCAD検出: {path}")
                return path
        logger.warning("OpenSCADが見つかりませんでした")
        return None

    def scad_to_stl(self, scad_path, stl_path, callback=None):
        """SCADをSTLに変換"""
        logger.info(f"SCAD to STL変換開始: {scad_path} -> {stl_path}")

        if not self.openscad_path:
            error_msg = "OpenSCADが見つかりません"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)

        if callback:
            callback("OpenSCADでSTLを生成中...")

        try:
            logger.info(f"OpenSCADコマンド実行: {self.openscad_path} -o {stl_path} {scad_path}")
            result = subprocess.run(
                [self.openscad_path, "-o", stl_path, scad_path],
                capture_output=True,
                text=True,
                timeout=300  # 5分のタイムアウト
            )

            logger.info(f"OpenSCAD stdout: {result.stdout}")
            if result.stderr:
                logger.warning(f"OpenSCAD stderr: {result.stderr}")

            if not os.path.exists(stl_path):
                error_msg = f"STL生成に失敗: {result.stderr}"
                logger.error(error_msg)
                raise RuntimeError(error_msg)

            logger.info("STL生成成功")
            return stl_path

        except subprocess.TimeoutExpired:
            error_msg = "OpenSCADの実行がタイムアウトしました（5分以上）"
            logger.error(error_msg)
            raise RuntimeError(error_msg)
        except Exception as e:
            logger.error(f"STL変換中にエラー: {str(e)}", exc_info=True)
            raise

    def stl_to_step(self, stl_path, step_path, callback=None):
        """STLをSTEPに変換（メッシュ）"""
        logger.info(f"STL to STEP変換開始: {stl_path} -> {step_path}")

        try:
            from OCP.StlAPI import StlAPI_Reader
            from OCP.TopoDS import TopoDS_Shape
            from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
            from OCP.IFSelect import IFSelect_RetDone
            from OCP.Interface import Interface_Static

            if callback:
                callback("STLをSTEPに変換中...")

            logger.info("STEPスキーマをAP214に設定")
            Interface_Static.SetCVal_s("write.step.schema", "AP214")

            logger.info("STLファイルを読み込み中...")
            reader = StlAPI_Reader()
            shape = TopoDS_Shape()
            read_result = reader.Read(shape, stl_path)

            if not read_result:
                error_msg = "STLファイルの読み込みに失敗しました"
                logger.error(error_msg)
                raise RuntimeError(error_msg)

            logger.info("STEPファイルへ書き込み中...")
            writer = STEPControl_Writer()
            writer.Transfer(shape, STEPControl_AsIs)
            status = writer.Write(step_path)

            if status != IFSelect_RetDone:
                error_msg = "STEP書き出しに失敗"
                logger.error(error_msg)
                raise RuntimeError(error_msg)

            if not os.path.exists(step_path):
                error_msg = "STEPファイルが生成されませんでした"
                logger.error(error_msg)
                raise RuntimeError(error_msg)

            file_size = os.path.getsize(step_path)
            logger.info(f"STEP変換成功 (ファイルサイズ: {file_size} bytes)")
            return True

        except ImportError as e:
            error_msg = f"必要なライブラリがありません: {e}"
            logger.error(error_msg, exc_info=True)
            raise ImportError(error_msg)
        except Exception as e:
            logger.error(f"STEP変換中にエラー: {str(e)}", exc_info=True)
            raise

    def convert(self, input_path, output_path, callback=None):
        """変換を実行"""
        logger.info(f"変換処理開始: {input_path} -> {output_path}")
        ext = os.path.splitext(input_path)[1].lower()

        try:
            if ext == '.scad':
                logger.info("SCADファイルを検出、STL経由で変換します")
                with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as f:
                    stl_path = f.name
                logger.info(f"一時STLファイル: {stl_path}")

                try:
                    self.scad_to_stl(input_path, stl_path, callback)
                    self.stl_to_step(stl_path, output_path, callback)
                finally:
                    if os.path.exists(stl_path):
                        logger.info(f"一時ファイル削除: {stl_path}")
                        os.unlink(stl_path)

            elif ext == '.stl':
                logger.info("STLファイルを検出、直接変換します")
                self.stl_to_step(input_path, output_path, callback)

            else:
                error_msg = f"サポートされていない形式: {ext}"
                logger.error(error_msg)
                raise ValueError(error_msg)

            logger.info("変換処理完了")
            return True

        except Exception as e:
            logger.error(f"変換処理中にエラー: {str(e)}", exc_info=True)
            raise


class App:
    """GUIアプリケーション"""

    def __init__(self, root):
        self.root = root
        self.root.title("SCAD to STEP Converter")
        self.root.geometry("650x500")
        self.root.resizable(True, True)

        logger.info("アプリケーション起動")

        self.converter = ScadToStepConverter()
        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.status_text = tk.StringVar(value="ファイルを選択してください")
        self.is_converting = False
        self.conversion_thread = None

        # メッセージキュー（スレッド間通信用）
        self.message_queue = queue.Queue()

        self._setup_ui()
        self._setup_drag_and_drop()

        # キューを定期的にチェック
        self._check_queue()

        # ウィンドウクローズ時のハンドラ
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _setup_ui(self):
        """UIをセットアップ"""
        # メインフレーム
        main_frame = ttk.Frame(self.root, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # タイトル
        title_label = ttk.Label(
            main_frame,
            text="SCAD to STEP Converter",
            font=("Helvetica", 18, "bold")
        )
        title_label.pack(pady=(0, 10))

        # 説明
        desc_label = ttk.Label(
            main_frame,
            text="OpenSCADファイル(.scad)またはSTLファイル(.stl)を\nSTEPファイルに変換します",
            justify=tk.CENTER
        )
        desc_label.pack(pady=(0, 20))

        # 入力ファイル選択
        input_frame = ttk.LabelFrame(main_frame, text="入力ファイル", padding=10)
        input_frame.pack(fill=tk.X, pady=5)

        input_entry = ttk.Entry(input_frame, textvariable=self.input_path, width=50)
        input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        input_btn = ttk.Button(
            input_frame,
            text="参照...",
            command=self._select_input_file
        )
        input_btn.pack(side=tk.RIGHT)

        # 出力ファイル選択
        output_frame = ttk.LabelFrame(main_frame, text="出力ファイル", padding=10)
        output_frame.pack(fill=tk.X, pady=5)

        output_entry = ttk.Entry(output_frame, textvariable=self.output_path, width=50)
        output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        output_btn = ttk.Button(
            output_frame,
            text="参照...",
            command=self._select_output_file
        )
        output_btn.pack(side=tk.RIGHT)

        # 変換ボタン
        self.convert_btn = ttk.Button(
            main_frame,
            text="変換開始",
            command=self._start_conversion
        )
        self.convert_btn.pack(pady=20)

        # プログレスバー
        self.progress = ttk.Progressbar(
            main_frame,
            mode='indeterminate',
            length=400
        )
        self.progress.pack(pady=5)

        # ステータス表示
        self.status_label = ttk.Label(
            main_frame,
            textvariable=self.status_text,
            font=("Helvetica", 11)
        )
        self.status_label.pack(pady=10)

        # 情報フレーム
        info_frame = ttk.LabelFrame(main_frame, text="情報", padding=10)
        info_frame.pack(fill=tk.X, pady=10)

        # OpenSCADパス表示
        openscad_status = "検出済み ✓" if self.converter.openscad_path else "未検出 ✗"
        openscad_label = ttk.Label(
            info_frame,
            text=f"OpenSCAD: {openscad_status}"
        )
        openscad_label.pack(anchor=tk.W)

        if self.converter.openscad_path:
            path_label = ttk.Label(
                info_frame,
                text=f"  パス: {self.converter.openscad_path}",
                font=("Helvetica", 9)
            )
            path_label.pack(anchor=tk.W)

        # ライブラリ状態
        try:
            import OCP
            lib_status = "インストール済み ✓"
        except ImportError:
            lib_status = "未インストール ✗"

        lib_label = ttk.Label(
            info_frame,
            text=f"CadQuery/OCP: {lib_status}"
        )
        lib_label.pack(anchor=tk.W)

        # ログ表示エリア
        log_frame = ttk.LabelFrame(main_frame, text="処理ログ", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # ログテキストエリア
        self.log_text = tk.Text(log_frame, height=8, wrap=tk.WORD, state=tk.DISABLED)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # スクロールバー
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)

    def _setup_drag_and_drop(self):
        """ドラッグ&ドロップのセットアップ"""
        if not DRAG_DROP_AVAILABLE:
            logger.info("TkinterDnD2が利用できないため、ドラッグ&ドロップ機能は無効です")
            return

        try:
            # TkinterDnD2が利用可能か確認
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind('<<Drop>>', self._on_drop)
            logger.info("ドラッグ&ドロップ機能を有効化")
            self._add_log("ドラッグ&ドロップ対応")
        except Exception as e:
            logger.warning(f"ドラッグ&ドロップ機能を有効化できませんでした: {e}")

    def _on_drop(self, event):
        """ファイルがドロップされた時の処理"""
        try:
            # ドロップされたファイルパスを取得
            files = self.root.tk.splitlist(event.data)
            if files:
                file_path = files[0]
                logger.info(f"ファイルがドロップされました: {file_path}")

                # 拡張子チェック
                ext = os.path.splitext(file_path)[1].lower()
                if ext in ['.scad', '.stl']:
                    self.input_path.set(file_path)
                    # 出力パスを自動設定
                    base = os.path.splitext(file_path)[0]
                    self.output_path.set(base + ".step")
                    self.status_text.set("変換開始ボタンを押してください")
                    self._add_log(f"入力ファイル: {os.path.basename(file_path)}")
                else:
                    messagebox.showwarning("警告", f"サポートされていないファイル形式です: {ext}")
        except Exception as e:
            logger.error(f"ドロップ処理でエラー: {str(e)}", exc_info=True)
            messagebox.showerror("エラー", f"ファイルの処理に失敗しました: {str(e)}")

    def _add_log(self, message):
        """ログエリアにメッセージを追加"""
        try:
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        except Exception as e:
            logger.error(f"ログ追加でエラー: {str(e)}")

    def _on_closing(self):
        """ウィンドウが閉じられる時の処理"""
        if self.is_converting:
            result = messagebox.askyesno(
                "確認",
                "変換処理中です。本当に終了しますか?"
            )
            if not result:
                return

        logger.info("アプリケーション終了")
        self.root.destroy()

    def _check_queue(self):
        """メッセージキューをチェック（スレッドセーフなUI更新）"""
        try:
            while True:
                msg_type, msg_data = self.message_queue.get_nowait()

                if msg_type == "status":
                    self.status_text.set(msg_data)
                    self._add_log(msg_data)
                    logger.debug(f"ステータス更新: {msg_data}")

                elif msg_type == "progress":
                    # 進捗情報の更新（将来の拡張用）
                    logger.debug(f"進捗: {msg_data}")

                elif msg_type == "complete":
                    # メインスレッドで完了処理を実行
                    self.root.after(0, lambda: self._on_conversion_complete(msg_data))

                elif msg_type == "error":
                    # メインスレッドでエラー処理を実行
                    self.root.after(0, lambda e=msg_data: self._on_conversion_error(e))

        except queue.Empty:
            pass
        except Exception as e:
            logger.error(f"キューチェック中にエラー: {str(e)}", exc_info=True)

        # 100msごとにチェック
        self.root.after(100, self._check_queue)

    def _select_input_file(self):
        """入力ファイルを選択"""
        logger.info("入力ファイル選択ダイアログを表示")
        filetypes = [
            ("OpenSCAD/STL files", "*.scad *.stl"),
            ("OpenSCAD files", "*.scad"),
            ("STL files", "*.stl"),
            ("All files", "*.*")
        ]
        path = filedialog.askopenfilename(filetypes=filetypes)
        if path:
            logger.info(f"入力ファイル選択: {path}")
            self.input_path.set(path)
            # 出力パスを自動設定
            base = os.path.splitext(path)[0]
            self.output_path.set(base + ".step")
            self.status_text.set("変換開始ボタンを押してください")
            self._add_log(f"入力ファイル: {os.path.basename(path)}")

    def _select_output_file(self):
        """出力ファイルを選択"""
        logger.info("出力ファイル選択ダイアログを表示")
        filetypes = [
            ("STEP files", "*.step"),
            ("All files", "*.*")
        ]
        path = filedialog.asksaveasfilename(
            filetypes=filetypes,
            defaultextension=".step"
        )
        if path:
            logger.info(f"出力ファイル選択: {path}")
            self.output_path.set(path)
            self._add_log(f"出力ファイル: {os.path.basename(path)}")

    def _update_status(self, message):
        """ステータスを更新（スレッドセーフ）"""
        self.message_queue.put(("status", message))

    def _start_conversion(self):
        """変換を開始"""
        if self.is_converting:
            logger.warning("既に変換処理が実行中です")
            return

        input_path = self.input_path.get().strip()
        output_path = self.output_path.get().strip()

        # 入力検証
        if not input_path:
            logger.error("入力ファイルが選択されていません")
            messagebox.showerror("エラー", "入力ファイルを選択してください")
            return

        if not os.path.exists(input_path):
            logger.error(f"入力ファイルが存在しません: {input_path}")
            messagebox.showerror("エラー", f"入力ファイルが見つかりません:\n{input_path}")
            return

        if not output_path:
            logger.error("出力ファイルが選択されていません")
            messagebox.showerror("エラー", "出力ファイルを選択してください")
            return

        # 出力ディレクトリの確認
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            logger.error(f"出力ディレクトリが存在しません: {output_dir}")
            messagebox.showerror("エラー", f"出力ディレクトリが見つかりません:\n{output_dir}")
            return

        # 変換開始
        logger.info(f"変換開始: {input_path} -> {output_path}")
        self.is_converting = True
        self.convert_btn.config(state=tk.DISABLED)
        self.progress.start(10)
        self.status_text.set("変換を開始しています...")
        self._add_log("変換処理を開始します...")

        # バックグラウンドで変換
        self.conversion_thread = threading.Thread(
            target=self._run_conversion,
            args=(input_path, output_path),
            daemon=True
        )
        self.conversion_thread.start()

    def _run_conversion(self, input_path, output_path):
        """変換を実行（バックグラウンド）"""
        try:
            logger.info("バックグラウンド変換スレッド開始")
            start_time = datetime.now()

            self.converter.convert(
                input_path,
                output_path,
                callback=self._update_status
            )

            end_time = datetime.now()
            elapsed_time = (end_time - start_time).total_seconds()
            logger.info(f"変換完了 (所要時間: {elapsed_time:.2f}秒)")

            self.message_queue.put(("complete", output_path))

        except Exception as e:
            logger.error(f"変換スレッドでエラー: {str(e)}", exc_info=True)
            self.message_queue.put(("error", str(e)))

    def _on_conversion_complete(self, output_path):
        """変換完了時の処理"""
        try:
            logger.info(f"変換完了処理を実行: {output_path}")
            self.is_converting = False
            self.convert_btn.config(state=tk.NORMAL)
            self.progress.stop()

            # ファイルサイズを取得
            file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            file_size_mb = file_size / (1024 * 1024)

            success_msg = f"変換完了: {os.path.basename(output_path)} ({file_size_mb:.2f} MB)"
            self.status_text.set(success_msg)
            self._add_log(success_msg)

            # 完了ダイアログを表示
            result = messagebox.askyesno(
                "変換完了",
                f"STEPファイルを生成しました:\n{output_path}\n\nサイズ: {file_size_mb:.2f} MB\n\nFinderで表示しますか?"
            )

            if result:
                try:
                    logger.info(f"Finderでファイルを表示: {output_path}")
                    subprocess.run(["open", "-R", output_path], check=True)
                except Exception as e:
                    logger.error(f"Finderで表示できませんでした: {str(e)}")
                    messagebox.showerror("エラー", f"Finderで表示できませんでした:\n{str(e)}")

        except Exception as e:
            logger.error(f"完了処理でエラー: {str(e)}", exc_info=True)
            messagebox.showerror("エラー", f"完了処理でエラーが発生しました:\n{str(e)}")

    def _on_conversion_error(self, error_message):
        """変換エラー時の処理"""
        try:
            logger.error(f"変換エラー処理を実行: {error_message}")
            self.is_converting = False
            self.convert_btn.config(state=tk.NORMAL)
            self.progress.stop()
            self.status_text.set("変換に失敗しました")
            self._add_log(f"エラー: {error_message}")

            # エラーメッセージを整形
            error_lines = error_message.split('\n')
            if len(error_lines) > 10:
                # 長すぎる場合は最初の10行のみ表示
                display_message = '\n'.join(error_lines[:10]) + '\n...(詳細はログファイルを参照)'
            else:
                display_message = error_message

            messagebox.showerror("エラー", f"変換に失敗しました:\n\n{display_message}")

        except Exception as e:
            logger.error(f"エラー処理でエラー: {str(e)}", exc_info=True)
            messagebox.showerror("エラー", f"エラー処理中に問題が発生しました:\n{str(e)}")


def main():
    """メイン関数"""
    try:
        logger.info("=" * 60)
        logger.info("SCAD to STEP Converter アプリケーション起動")
        logger.info("=" * 60)

        # TkinterDnD2が利用可能かチェック
        if DRAG_DROP_AVAILABLE:
            try:
                root = TkinterDnD.Tk()
                logger.info("TkinterDnD2を使用してウィンドウを作成")
            except Exception as e:
                logger.warning(f"TkinterDnD2のウィンドウ作成に失敗: {e}")
                logger.info("標準のTkinterを使用します（ドラッグ&ドロップ無効）")
                root = tk.Tk()
        else:
            logger.info("標準のTkinterを使用します（ドラッグ&ドロップ無効）")
            root = tk.Tk()

        # スタイル設定
        style = ttk.Style()
        if "aqua" in style.theme_names():
            style.theme_use("aqua")
            logger.info("Aquaテーマを適用")

        app = App(root)

        logger.info("メインループ開始")
        root.mainloop()

        logger.info("アプリケーション正常終了")

    except Exception as e:
        logger.critical(f"アプリケーション起動に失敗: {str(e)}", exc_info=True)
        try:
            messagebox.showerror(
                "起動エラー",
                f"アプリケーションの起動に失敗しました:\n\n{str(e)}\n\n詳細はログファイルを確認してください。"
            )
        except:
            print(f"致命的エラー: {str(e)}")
        raise


if __name__ == "__main__":
    main()
