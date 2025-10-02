#!/usr/bin/env python3
"""
エッジ検出を使ってキャラクターを保護する透過処理スクリプト
"""

import cv2
import numpy as np
from PIL import Image, ImageFilter
import os
import glob

def create_character_mask(image):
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

def create_background_mask(image):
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

def make_smart_transparent(input_path, output_path):
    """
    エッジ検出を使った智能透過処理
    """
    # 画像を読み込み
    image = cv2.imread(input_path)
    if image is None:
        print(f"Error: Could not load {input_path}")
        return False

    # キャラクター保護マスクを作成
    character_mask = create_character_mask(image)

    # 背景マスクを作成
    background_mask = create_background_mask(image)

    # キャラクター領域を背景マスクから除外
    safe_background_mask = cv2.bitwise_and(background_mask, cv2.bitwise_not(character_mask))

    # 四隅からのフラッドフィルで背景領域を拡張
    h, w = image.shape[:2]
    flood_mask = np.zeros((h+2, w+2), np.uint8)

    # 四隅からフラッドフィル
    corners = [(0, 0), (w-1, 0), (0, h-1), (w-1, h-1)]
    combined_flood_mask = np.zeros((h, w), np.uint8)

    for x, y in corners:
        temp_mask = flood_mask.copy()
        cv2.floodFill(safe_background_mask, temp_mask, (x, y), 255,
                     loDiff=(10, 10, 10), upDiff=(10, 10, 10))
        combined_flood_mask = cv2.bitwise_or(combined_flood_mask,
                                           temp_mask[1:-1, 1:-1])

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

def process_all_images():
    """
    全ての画像を処理
    """
    # 出力ディレクトリを作成
    output_dir = "edge_protected_transparent"
    os.makedirs(output_dir, exist_ok=True)

    # 3つのディレクトリを処理
    directories = ["6-2_26_20250801"]

    total_success_count = 0
    total_image_count = 0

    for directory in directories:
        if not os.path.exists(directory):
            print(f"Directory {directory} not found, skipping...")
            continue

        print(f"\n=== Processing directory: {directory} ===")

        # 各ディレクトリ内のPNG画像を取得
        image_pattern = os.path.join(directory, "*.png")
        image_files = glob.glob(image_pattern)
        image_files.sort()

        if not image_files:
            print(f"No PNG files found in {directory}")
            continue

        print(f"Found {len(image_files)} images in {directory}")

        success_count = 0
        for i, image_file in enumerate(image_files, 1):
            filename = os.path.basename(image_file)
            print(f"Processing {i}/{len(image_files)}: {filename}")

            output_filename = f"{os.path.splitext(filename)[0]}_edge_protected.png"
            output_file = os.path.join(output_dir, output_filename)

            if make_smart_transparent(image_file, output_file):
                success_count += 1
                total_success_count += 1
                print(f"  ✓ Saved to {output_file}")
            else:
                print(f"  ✗ Failed to process {image_file}")

        total_image_count += len(image_files)
        print(f"Directory {directory}: {success_count}/{len(image_files)} images processed successfully")

    print(f"\n=== Final Results ===")
    print(f"Total: Successfully processed {total_success_count}/{total_image_count} images.")
    print(f"Results saved in '{output_dir}/' directory")

if __name__ == "__main__":
    process_all_images()