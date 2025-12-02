#!/usr/bin/env python3
"""
Universal 3D to STEP Converter GUI
様々な3D形式をSTEPファイルに変換するGUIアプリケーション

対応形式:
- STL, OBJ, PLY, 3MF, AMF, glTF, GLB, FBX, DAE, SCAD
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import threading
import queue
import logging
from datetime import datetime

# 汎用コンバーターをインポート
from universal_converter import convert_to_step, get_supported_formats, check_dependencies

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
        logging.FileHandler('mesh2step_converter.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class App:
    """GUIアプリケーション"""

    def __init__(self, root):
        self.root = root
        self.root.title("Universal 3D to STEP Converter")
        self.root.geometry("700x600")
        self.root.resizable(True, True)

        logger.info("アプリケーション起動")

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.status_text = tk.StringVar(value="ファイルを選択してください")
        self.is_converting = False
        self.conversion_thread = None

        # 対応形式
        self.supported_formats = get_supported_formats()
        self.deps = check_dependencies()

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
            text="Universal 3D to STEP Converter",
            font=("Helvetica", 18, "bold")
        )
        title_label.pack(pady=(0, 10))

        # 説明
        desc_label = ttk.Label(
            main_frame,
            text="様々な3D形式をSTEPファイルに変換します",
            justify=tk.CENTER
        )
        desc_label.pack(pady=(0, 5))

        # 対応形式表示
        formats_text = ", ".join(self.supported_formats.keys())
        formats_label = ttk.Label(
            main_frame,
            text=f"対応形式: {formats_text}",
            font=("Helvetica", 9),
            foreground="gray"
        )
        formats_label.pack(pady=(0, 15))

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
        info_frame = ttk.LabelFrame(main_frame, text="ライブラリ状態", padding=10)
        info_frame.pack(fill=tk.X, pady=10)

        # ライブラリ状態を表示
        for lib_name, installed in self.deps.items():
            status = "✓" if installed else "✗"
            color = "green" if installed else "red"
            lib_label = ttk.Label(
                info_frame,
                text=f"{lib_name}: {status}",
                foreground=color
            )
            lib_label.pack(side=tk.LEFT, padx=10)

        # 対応形式詳細
        formats_frame = ttk.LabelFrame(main_frame, text="対応形式詳細", padding=10)
        formats_frame.pack(fill=tk.X, pady=10)

        # 2列で表示
        left_frame = ttk.Frame(formats_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        right_frame = ttk.Frame(formats_frame)
        right_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        formats_list = list(self.supported_formats.items())
        mid = len(formats_list) // 2 + 1

        for i, (ext, desc) in enumerate(formats_list):
            frame = left_frame if i < mid else right_frame
            lbl = ttk.Label(frame, text=f"{ext}: {desc}", font=("Helvetica", 9))
            lbl.pack(anchor=tk.W)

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
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind('<<Drop>>', self._on_drop)
            logger.info("ドラッグ&ドロップ機能を有効化")
            self._add_log("ドラッグ&ドロップ対応")
        except Exception as e:
            logger.warning(f"ドラッグ&ドロップ機能を有効化できませんでした: {e}")

    def _on_drop(self, event):
        """ファイルがドロップされた時の処理"""
        try:
            files = self.root.tk.splitlist(event.data)
            if files:
                file_path = files[0]
                logger.info(f"ファイルがドロップされました: {file_path}")

                ext = os.path.splitext(file_path)[1].lower()
                if ext in self.supported_formats:
                    self.input_path.set(file_path)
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

                elif msg_type == "complete":
                    self.root.after(0, lambda: self._on_conversion_complete(msg_data))

                elif msg_type == "error":
                    self.root.after(0, lambda e=msg_data: self._on_conversion_error(e))

        except queue.Empty:
            pass
        except Exception as e:
            logger.error(f"キューチェック中にエラー: {str(e)}", exc_info=True)

        self.root.after(100, self._check_queue)

    def _select_input_file(self):
        """入力ファイルを選択"""
        # ファイルタイプを構築
        extensions = " ".join([f"*{ext}" for ext in self.supported_formats.keys()])
        filetypes = [
            ("3D files", extensions),
            ("All files", "*.*")
        ]

        path = filedialog.askopenfilename(filetypes=filetypes)
        if path:
            logger.info(f"入力ファイル選択: {path}")
            self.input_path.set(path)
            base = os.path.splitext(path)[0]
            self.output_path.set(base + ".step")
            self.status_text.set("変換開始ボタンを押してください")
            self._add_log(f"入力ファイル: {os.path.basename(path)}")

    def _select_output_file(self):
        """出力ファイルを選択"""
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

    def _start_conversion(self):
        """変換を開始"""
        if self.is_converting:
            logger.warning("既に変換処理が実行中です")
            return

        input_path = self.input_path.get().strip()
        output_path = self.output_path.get().strip()

        # 入力検証
        if not input_path:
            messagebox.showerror("エラー", "入力ファイルを選択してください")
            return

        if not os.path.exists(input_path):
            messagebox.showerror("エラー", f"入力ファイルが見つかりません:\n{input_path}")
            return

        ext = os.path.splitext(input_path)[1].lower()
        if ext not in self.supported_formats:
            messagebox.showerror("エラー", f"サポートされていない形式です: {ext}")
            return

        if not output_path:
            messagebox.showerror("エラー", "出力ファイルを選択してください")
            return

        # 出力ディレクトリの確認
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            messagebox.showerror("エラー", f"出力ディレクトリが見つかりません:\n{output_dir}")
            return

        # 変換開始
        logger.info(f"変換開始: {input_path} -> {output_path}")
        self.is_converting = True
        self.convert_btn.config(state=tk.DISABLED)
        self.progress.start(10)
        self.status_text.set("変換を開始しています...")
        self._add_log(f"変換開始: {self.supported_formats[ext]}")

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

            success, message = convert_to_step(input_path, output_path)

            end_time = datetime.now()
            elapsed_time = (end_time - start_time).total_seconds()
            logger.info(f"変換完了 (所要時間: {elapsed_time:.2f}秒)")

            if success:
                self.message_queue.put(("complete", output_path))
            else:
                self.message_queue.put(("error", message))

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

            file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            file_size_mb = file_size / (1024 * 1024)

            success_msg = f"変換完了: {os.path.basename(output_path)} ({file_size_mb:.2f} MB)"
            self.status_text.set(success_msg)
            self._add_log(success_msg)

            result = messagebox.askyesno(
                "変換完了",
                f"STEPファイルを生成しました:\n{output_path}\n\nサイズ: {file_size_mb:.2f} MB\n\nFinderで表示しますか?"
            )

            if result:
                try:
                    import subprocess
                    subprocess.run(["open", "-R", output_path], check=True)
                except Exception as e:
                    logger.error(f"Finderで表示できませんでした: {str(e)}")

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

            messagebox.showerror("エラー", f"変換に失敗しました:\n\n{error_message}")

        except Exception as e:
            logger.error(f"エラー処理でエラー: {str(e)}", exc_info=True)


def main():
    """メイン関数"""
    try:
        logger.info("=" * 60)
        logger.info("Universal 3D to STEP Converter アプリケーション起動")
        logger.info("=" * 60)

        if DRAG_DROP_AVAILABLE:
            try:
                root = TkinterDnD.Tk()
                logger.info("TkinterDnD2を使用してウィンドウを作成")
            except Exception as e:
                logger.warning(f"TkinterDnD2のウィンドウ作成に失敗: {e}")
                root = tk.Tk()
        else:
            root = tk.Tk()

        style = ttk.Style()
        if "aqua" in style.theme_names():
            style.theme_use("aqua")

        app = App(root)
        root.mainloop()

        logger.info("アプリケーション正常終了")

    except Exception as e:
        logger.critical(f"アプリケーション起動に失敗: {str(e)}", exc_info=True)
        try:
            messagebox.showerror(
                "起動エラー",
                f"アプリケーションの起動に失敗しました:\n\n{str(e)}"
            )
        except:
            print(f"致命的エラー: {str(e)}")
        raise


if __name__ == "__main__":
    main()
