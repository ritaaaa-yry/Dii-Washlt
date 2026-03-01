"""
批量运行三种算法 - 自动处理所有测试图像
"""

import cv2
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import sys

# 配置matplotlib字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 导入三个算法
from algorithm1_grayscale_otsu import process_image as run_algorithm1
from algorithm2_color_threshold import process_image as run_algorithm2
from algorithm3_hsv_improved import process_image as run_algorithm3


def main():
    # 数据目录
    data_dir = Path(__file__).parent.parent / 'data' / 'data' / 'Clothes_Samples'
    
    # 输出目录（在dachuang/output下）
    output_base = Path(__file__).parent.parent / 'output'
    output_alg1 = output_base / 'algorithm1'
    output_alg2 = output_base / 'algorithm2'
    output_alg3 = output_base / 'algorithm3'
    
    # 获取所有测试图像
    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
    image_files = [f for f in data_dir.iterdir() 
                   if f.suffix.lower() in image_extensions and f.is_file()]
    
    # 只处理前5张图像
    image_files = sorted(image_files, key=lambda x: int(x.stem) if x.stem.isdigit() else 999)[:5]
    
    if not image_files:
        print(f"❌ 未找到测试图像: {data_dir}")
        return
    
    print("\n" + "="*70)
    print("           批量运行三种污渍检测算法")
    print("="*70)
    print(f"\n找到 {len(image_files)} 个测试图像:")
    for f in image_files:
        print(f"  - {f.name}")
    print()
    
    # 处理结果汇总
    results = []
    
    # 处理每张图像
    for image_file in image_files:
        image_path = str(image_file)
        image_name = image_file.stem
        
        print("\n" + "="*70)
        print(f"处理图像: {image_file.name}")
        print("="*70)
        
        try:
            # 运行算法一
            print("\n▶ 算法一: 灰度图 + OTSU")
            count1 = run_algorithm1(image_path, str(output_alg1), show_display=False)
            
            # 运行算法二
            print("\n▶ 算法二: BGR 颜色通道阈值")
            count2 = run_algorithm2(image_path, str(output_alg2), show_display=False)
            
            # 运行算法三
            print("\n▶ 算法三: HSV + 形态学 + 纹理")
            count3 = run_algorithm3(image_path, str(output_alg3), show_display=False)
            
            results.append((image_name, count1, count2, count3))
            
        except Exception as e:
            print(f"❌ 处理出错: {e}")
            results.append((image_name, -1, -1, -1))
    
    # 打印最终汇总
    print("\n\n" + "="*70)
    print("                    处理结果汇总")
    print("="*70)
    print(f"\n{'图像':<15} {'算法一':<12} {'算法二':<12} {'算法三':<12}")
    print("-"*55)
    
    for name, c1, c2, c3 in results:
        if c1 >= 0:
            print(f"{name:<15} {c1:<12} {c2:<12} {c3:<12}")
        else:
            print(f"{name:<15} {'失败':<12} {'失败':<12} {'失败':<12}")
    
    print("\n" + "="*70)
    print("输出目录:")
    print("  - 算法一: output/algorithm1/")
    print("  - 算法二: output/algorithm2/")
    print("  - 算法三: output/algorithm3/")
    print("="*70 + "\n")


if __name__ == '__main__':
    main()
