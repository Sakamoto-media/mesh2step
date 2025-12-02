#!/bin/bash
# CSG to STEP 変換ツール インストールスクリプト

echo "=== CSG to STEP Converter インストール ==="

# Python確認
if ! command -v python3 &> /dev/null; then
    echo "Python3がインストールされていません"
    exit 1
fi

echo "Python3: $(python3 --version)"

# 必要なライブラリをインストール
echo ""
echo "必要なライブラリをインストールしています..."

pip3 install numpy-stl

# CadQueryのインストール（condaが推奨だがpipでも可）
echo ""
echo "CadQueryをインストールしています..."
echo "（これには時間がかかる場合があります）"

pip3 install cadquery-ocp cadquery

echo ""
echo "=== インストール完了 ==="
echo ""
echo "使い方:"
echo "  python3 csg_to_step.py input.scad output.step"
echo "  python3 csg_to_step.py input.stl output.step"
