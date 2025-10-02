#!/usr/bin/env python3
"""
エッジ検出を使ってキャラクターを保護する透過処理スクリプト
"""

import cv2
import numpy as np
from PIL import Image
import os
import glob
import argparse


def _create_character_mask(image):
    """
    エッジ検出を使ってキャラクター領域のマスクを作成
    """
    # グレースケールに変換
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # ガウシアンブラーでノイズ除去
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    # Cannyエッジ検出
    edges = cv2.Canny(blurred, 50, 150)

    # エッジを膨張させてキャラクターの輪郭を強調
    kernel = np.ones((3, 3), np.uint8)
    dilated_edges = cv2.dilate(edges, kernel, iterations=2)

    # 輪郭を見つける
    contours, _ = cv2.findContours(dilated_edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # マスクを作成
    mask = np.zeros(gray.shape, dtype=np.uint8)

    # 一定以上の面積を持つ輪郭のみを保護対象とする
    min_area = image.shape[0] * image.shape[1] * 0.001  # 画像面積の0.1%以上

    for contour in contours:
        area = cv2.contourArea(contour)
        if area > min_area:
            # 輪郭を塗りつぶしてマスクに追加
            cv2.fillPoly(mask, [contour], 255)

    # マスクを少し膨張させて保護範囲を広げる
    mask = cv2.dilate(mask, kernel, iterations=3)

    return mask


def _create_background_mask(image):
    """
    背景領域を検出するマスクを作成
    """
    # HSVカラースペースに変換
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

    # 白っぽい色の範囲を定義
    lower_white = np.array([0, 0, 200])
    upper_white = np.array([180, 30, 255])

    # 白っぽい領域のマスクを作成
    white_mask = cv2.inRange(hsv, lower_white, upper_white)

    # モルフォロジー処理でノイズを除去
    kernel = np.ones((5, 5), np.uint8)
    white_mask = cv2.morphologyEx(white_mask, cv2.MORPH_CLOSE, kernel)
    white_mask = cv2.morphologyEx(white_mask, cv2.MORPH_OPEN, kernel)

    return white_mask


def _make_smart_transparent(input_path, output_path):
    """
    エッジ検出を使った智能透過処理
    """
    # 画像を読み込み
    image = cv2.imread(input_path)
    if image is None:
        print(f"Error: Could not load {input_path}")
        return False

    # キャラクター保護マスクを作成
    character_mask = _create_character_mask(image)

    # 背景マスクを作成
    background_mask = _create_background_mask(image)

    # キャラクター領域を背景マスクから除外
    safe_background_mask = cv2.bitwise_and(background_mask, cv2.bitwise_not(character_mask))

    # 四隅からのフラッドフィルで背景領域を拡張
    h, w = image.shape[:2]
    flood_mask = np.zeros((h + 2, w + 2), np.uint8)

    # 四隅からフラッドフィル
    corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    combined_flood_mask = np.zeros((h, w), np.uint8)

    for x, y in corners:
        temp_mask = flood_mask.copy()
        cv2.floodFill(
            safe_background_mask,
            temp_mask,
            (x, y),
            255,
            loDiff=(10, 10, 10),
            upDiff=(10, 10, 10),
        )
        combined_flood_mask = cv2.bitwise_or(combined_flood_mask, temp_mask[1:-1, 1:-1])

    # 最終的な透過マスクを作成
    final_mask = cv2.bitwise_or(safe_background_mask, combined_flood_mask)

    # キャラクター領域を再度保護
    final_mask = cv2.bitwise_and(final_mask, cv2.bitwise_not(character_mask))

    # BGRAに変換
    image_bgra = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)

    # アルファチャンネルを設定
    image_bgra[:, :, 3] = np.where(final_mask > 0, 0, 255)

    # PIL形式に変換して保存
    image_rgb = cv2.cvtColor(image_bgra, cv2.COLOR_BGRA2RGBA)
    pil_image = Image.fromarray(image_rgb)
    pil_image.save(output_path, "PNG")

    return True


def main(output_dir: str = "output", directories: list[str] = []):
    """
    全ての画像を処理
    """
    # 入力情報の表示
    print("")
    print(f"📂 対象ディレクトリ: {', '.join(directories)}")
    print(f"💾 出力先: {output_dir}/")

    total_success_count = 0
    total_failure_count = 0
    total_image_count = 0

    for directory in directories:
        print("")
        print(f"{'=' * 60}")
        print(f"📍 処理対象ディレクトリ: {directory}")

        # 各ディレクトリ内のPNG画像を取得
        image_pattern = os.path.join(directory, "*.png")
        image_files = glob.glob(image_pattern)
        image_files.sort()
        print(f"🖼️ 検出した画像数: {len(image_files)}枚")
        print(f"{'=' * 60}")
        print("")

        if not os.path.exists(directory):
            print("⚠️ ディレクトリが見つかりません。スキップします...")
            continue

        if not image_files:
            print("⚠️  PNG画像が見つかりませんでした")
            continue

        # 出力サブディレクトリを作成
        dir_output_path = os.path.join(output_dir, directory)
        os.makedirs(dir_output_path, exist_ok=True)

        success_count = 0
        failure_count = 0

        for i, image_file in enumerate(image_files, 1):
            filename = os.path.basename(image_file)
            print(f"[{i}/{len(image_files)}] 🔄 処理中: {filename}")

            output_filename = f"{os.path.splitext(filename)[0]}_transparent.png"
            output_file = os.path.join(dir_output_path, output_filename)

            if _make_smart_transparent(image_file, output_file):
                success_count += 1
                total_success_count += 1
                print(f"✅ 保存完了: {output_filename}")
            else:
                failure_count += 1
                total_failure_count += 1
                print(f"❌ 処理失敗: {filename}")
            print()

        total_image_count += len(image_files)

        # ディレクトリ毎のサマリー
        print(f"{'─' * 60}")
        print(f"📊 {directory} の処理結果:")
        print(f"  ✅ 成功: {success_count}枚")
        if failure_count > 0:
            print(f"  ❌ 失敗: {failure_count}枚")
        print(f"  📈 成功率: {success_count}/{len(image_files)} ({success_count / len(image_files) * 100:.1f}%)")

    # 最終結果
    print(f"\n{'=' * 60}")
    print("🎉 全ての処理が完了しました！")
    print(f"{'=' * 60}")
    print("📊 最終結果:")
    print(f"  🗂️ 処理したディレクトリ: {len(directories)}個")
    print(f"  🖼️ 総画像数: {total_image_count}枚")
    print(f"  ✅ 成功: {total_success_count}枚")
    if total_failure_count > 0:
        print(f"  ❌ 失敗: {total_failure_count}枚")
    print(f"  📈 成功率: {total_success_count}/{total_image_count} ({total_success_count / total_image_count * 100:.1f}%)")
    print(f"  💾 保存先: {output_dir}/")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="エッジ検出を使った透過処理スクリプト")
    parser.add_argument(
        "--directories",
        nargs="+",
        help="処理する画像が含まれるディレクトリ(複数指定可能)",
    )
    parser.add_argument("-o", "--output", default="output", help="出力ディレクトリ (デフォルト: output)")

    args = parser.parse_args()
    main(args.output, args.directories)
