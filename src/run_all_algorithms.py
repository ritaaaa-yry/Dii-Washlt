"""
衣服污渍检测 - 三种算法对比运行

可以同时运行三种算法并对比结果：
- 算法一：灰度图 + OTSU 自适应阈值
- 算法二：BGR 颜色通道阈值
- 算法三：HSV + 形态学 + 纹理分析（旗舰级）

作者：大创团队 - 污渍检测项目组
"""

import cv2
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import sys

# 导入三个算法模块
from algorithm1_grayscale_otsu import process_image as algorithm1
from algorithm2_color_threshold import process_image as algorithm2
from algorithm3_hsv_improved import process_image as algorithm3

# 配置matplotlib字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def compare_algorithms(image_path, show_display=True):
    """
    使用三种算法处理同一张图像并对比结果
    
    参数：
        image_path: 输入图像路径
        show_display: 是否显示对比图
    """
    image_name = Path(image_path).stem
    
    print("\n" + "="*70)
    print("              衣服污渍检测 - 三种算法对比")
    print("="*70)
    print(f"处理图像: {image_name}")
    print("="*70 + "\n")
    
    # 运行三个算法
    print("▶ 运行算法一...")
    count1 = algorithm1(image_path, 'output/algorithm1', show_display=False)
    
    print("\n▶ 运行算法二...")
    count2 = algorithm2(image_path, 'output/algorithm2', show_display=False)
    
    print("\n▶ 运行算法三...")
    count3 = algorithm3(image_path, 'output/algorithm3', show_display=False)
    
    # 加载结果图像进行对比
    original = cv2.imread(str(image_path))
    
    result1_path = Path('output/algorithm1') / f'{image_name}_7_marked_result.jpg'
    result2_path = Path('output/algorithm2') / f'{image_name}_8_marked_result.jpg'
    result3_path = Path('output/algorithm3') / f'{image_name}_15_marked_result.jpg'
    
    mask1_path = Path('output/algorithm1') / f'{image_name}_6_stain_mask.jpg'
    mask2_path = Path('output/algorithm2') / f'{image_name}_7_stain_mask.jpg'
    mask3_path = Path('output/algorithm3') / f'{image_name}_14_stain_mask.jpg'
    
    result1 = cv2.imread(str(result1_path)) if result1_path.exists() else original
    result2 = cv2.imread(str(result2_path)) if result2_path.exists() else original
    result3 = cv2.imread(str(result3_path)) if result3_path.exists() else original
    
    mask1 = cv2.imread(str(mask1_path), cv2.IMREAD_GRAYSCALE) if mask1_path.exists() else np.zeros(original.shape[:2], dtype=np.uint8)
    mask2 = cv2.imread(str(mask2_path), cv2.IMREAD_GRAYSCALE) if mask2_path.exists() else np.zeros(original.shape[:2], dtype=np.uint8)
    mask3 = cv2.imread(str(mask3_path), cv2.IMREAD_GRAYSCALE) if mask3_path.exists() else np.zeros(original.shape[:2], dtype=np.uint8)
    
    # 创建对比图
    fig, axes = plt.subplots(2, 4, figsize=(20, 10))
    fig.suptitle(f'三种污渍检测算法对比 - {image_name}', fontsize=16, fontweight='bold')
    
    # 第一行：原图和各算法结果
    axes[0, 0].imshow(cv2.cvtColor(original, cv2.COLOR_BGR2RGB))
    axes[0, 0].set_title('原始图像', fontsize=12)
    axes[0, 0].axis('off')
    
    axes[0, 1].imshow(cv2.cvtColor(result1, cv2.COLOR_BGR2RGB))
    axes[0, 1].set_title(f'算法一: 灰度+OTSU\n检测到 {count1} 个污渍', fontsize=11)
    axes[0, 1].axis('off')
    
    axes[0, 2].imshow(cv2.cvtColor(result2, cv2.COLOR_BGR2RGB))
    axes[0, 2].set_title(f'算法二: BGR阈值\n检测到 {count2} 个污渍', fontsize=11)
    axes[0, 2].axis('off')
    
    axes[0, 3].imshow(cv2.cvtColor(result3, cv2.COLOR_BGR2RGB))
    axes[0, 3].set_title(f'算法三: HSV+形态学+纹理\n检测到 {count3} 个污渍', fontsize=11, color='green')
    axes[0, 3].axis('off')
    
    # 第二行：各算法的污渍掩码
    axes[1, 0].axis('off')
    
    axes[1, 1].imshow(mask1, cmap='gray')
    axes[1, 1].set_title('算法一 污渍掩码', fontsize=11)
    axes[1, 1].axis('off')
    
    axes[1, 2].imshow(mask2, cmap='gray')
    axes[1, 2].set_title('算法二 污渍掩码', fontsize=11)
    axes[1, 2].axis('off')
    
    axes[1, 3].imshow(mask3, cmap='gray')
    axes[1, 3].set_title('算法三 污渍掩码', fontsize=11, color='green')
    axes[1, 3].axis('off')
    
    plt.tight_layout()
    
    # 保存对比图
    output_dir = Path('output/comparison')
    output_dir.mkdir(parents=True, exist_ok=True)
    comparison_path = output_dir / f'{image_name}_comparison.png'
    plt.savefig(comparison_path, dpi=150, bbox_inches='tight')
    
    if show_display:
        plt.show()
    else:
        plt.close()
    
    # 打印汇总
    print("\n" + "="*70)
    print("                        对比结果汇总")
    print("="*70)
    print(f"  算法一 (灰度+OTSU):            {count1} 个污渍")
    print(f"  算法二 (BGR阈值):              {count2} 个污渍")
    print(f"  算法三 (HSV+形态学+纹理):      {count3} 个污渍  ← 推荐")
    print("="*70)
    print(f"\n对比图已保存到: {comparison_path}")
    print("各算法详细结果保存在 output/algorithm1, algorithm2, algorithm3 目录下")
    print("="*70 + "\n")
    
    return count1, count2, count3


def batch_compare(input_dir, show_display=False):
    """批量对比三种算法"""
    input_path = Path(input_dir)
    
    if not input_path.exists():
        print(f"❌ 目录不存在: {input_dir}")
        return
    
    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
    image_files = [f for f in input_path.iterdir() 
                   if f.suffix.lower() in image_extensions]
    
    if not image_files:
        print(f"❌ 未找到图像文件: {input_dir}")
        return
    
    print(f"\n找到 {len(image_files)} 个图像文件\n")
    
    results = []
    for image_file in image_files:
        try:
            c1, c2, c3 = compare_algorithms(str(image_file), show_display)
            results.append((image_file.name, c1, c2, c3))
        except Exception as e:
            print(f"❌ 处理 {image_file.name} 时出错: {e}")
            results.append((image_file.name, -1, -1, -1))
    
    # 打印最终汇总表
    print("\n" + "="*70)
    print("                    批量对比最终汇总")
    print("="*70)
    print(f"{'图像文件':<20} {'算法一':<10} {'算法二':<10} {'算法三':<10}")
    print("-"*70)
    for name, c1, c2, c3 in results:
        if c1 >= 0:
            print(f"{name:<20} {c1:<10} {c2:<10} {c3:<10}")
        else:
            print(f"{name:<20} {'失败':<10} {'失败':<10} {'失败':<10}")
    print("="*70)


if __name__ == '__main__':
    default_data_dir = Path(__file__).parent.parent / 'data' / 'Clothes_Samples'
    
    print("\n" + "="*70)
    print("           衣服污渍检测 - 三种算法对比运行")
    print("="*70)
    print("\n算法说明:")
    print("  算法一: 灰度图 + OTSU 自适应阈值 (基础版)")
    print("  算法二: BGR 颜色通道阈值 (检测深/浅污渍)")
    print("  算法三: HSV + 形态学 + 纹理分析 (旗舰版，抗阴影)")
    print("\n选择运行模式:")
    print("  1. 对比处理单张图像")
    print("  2. 批量对比处理目录")
    print("  3. 使用默认测试图像对比")
    
    choice = input("\n请输入选项 (1/2/3): ").strip()
    
    if choice == '1':
        image_path = input("请输入图像路径: ").strip()
        if image_path:
            compare_algorithms(image_path)
        else:
            print("❌ 未输入路径")
    
    elif choice == '2':
        dir_path = input(f"请输入目录路径 (默认: {default_data_dir}): ").strip()
        if not dir_path:
            dir_path = str(default_data_dir)
        batch_compare(dir_path)
    
    elif choice == '3':
        if default_data_dir.exists():
            image_files = list(default_data_dir.glob('*.jpg')) + list(default_data_dir.glob('*.png'))
            if image_files:
                compare_algorithms(str(image_files[0]))
            else:
                print(f"❌ 未找到测试图像: {default_data_dir}")
        else:
            print(f"❌ 默认目录不存在: {default_data_dir}")
    
    else:
        print("❌ 无效选项")
