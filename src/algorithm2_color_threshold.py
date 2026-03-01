"""
算法二：基于 BGR 明亮度通道阈值的污渍检测

核心思路：
- 利用 B、G、R 三个通道
- 自己构造一种"亮度" Y = 0.299R + 0.587G
- 检测亮度太高（浅污渍）或太低（深污渍）的区域

处理流程：
1. 提取 B、G、R 通道
2. 计算亮度：Y = 0.299R + 0.587G
3. 分别检测深色污渍（亮度太低）和浅色污渍（亮度太高）
4. 合并两个掩码
5. 使用形态学滤波去噪点

优点：同时检测"深污渍 + 浅污渍"，比灰度图更鲁棒
缺点：光照不均时仍可能误检阴影

作者：大创团队 - 污渍检测项目组
"""

import cv2
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import os

# 配置matplotlib字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def load_image(image_path):
    """加载图像（支持中文路径）"""
    # 使用 numpy 处理中文路径问题
    image = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"❌ 无法加载图像: {image_path}")
    print(f"✅ 成功加载图像: {Path(image_path).name}")
    print(f"   - 图像尺寸: {image.shape[1]} x {image.shape[0]} 像素")
    return image


def denoise_color_image(image):
    """对彩色图像进行高斯降噪"""
    denoised = cv2.GaussianBlur(image, (5, 5), 0)
    print("✅ 彩色图像降噪完成")
    return denoised


def detect_stains_color_threshold(original_image, low_threshold=50, high_threshold=150):
    """
    算法二核心：使用颜色通道阈值法检测污渍区域
    
    参数：
        original_image: 原始彩色图像（BGR格式）
        low_threshold: 低阈值（检测深色污渍）
        high_threshold: 高阈值（检测浅色污渍）
    
    返回：
        stain_mask: 污渍检测结果（二值图像）
        brightness: 计算的亮度图
        dark_stains: 深色污渍掩码
        light_stains: 浅色污渍掩码
    """
    # 1. 提取BGR三个通道
    b, g, r = cv2.split(original_image)
    print("✅ BGR 通道分离完成")
    
    # 2. 计算亮度：Y = 0.299R + 0.587G
    # 注意：这里使用加权方式计算亮度
    brightness = cv2.addWeighted(r, 0.299, g, 0.587, 0)
    print(f"✅ 亮度计算完成 (Y = 0.299R + 0.587G)")
    print(f"   - 亮度范围: {brightness.min()} ~ {brightness.max()}")
    
    # 3. 检测深色污渍（亮度太低）
    _, dark_stains = cv2.threshold(brightness, low_threshold, 255, cv2.THRESH_BINARY_INV)
    dark_count = np.sum(dark_stains > 0)
    print(f"✅ 深色污渍检测 (亮度 < {low_threshold})")
    
    # 4. 检测浅色污渍（亮度太高）
    _, light_stains = cv2.threshold(brightness, high_threshold, 255, cv2.THRESH_BINARY)
    light_count = np.sum(light_stains > 0)
    print(f"✅ 浅色污渍检测 (亮度 > {high_threshold})")
    
    # 5. 合并两个掩码
    combined_mask = cv2.bitwise_or(dark_stains, light_stains)
    print("✅ 深色+浅色污渍掩码合并完成")
    
    # 6. 形态学处理
    kernel = np.ones((3, 3), np.uint8)
    
    # 开运算 - 去除小噪点
    opening = cv2.morphologyEx(combined_mask, cv2.MORPH_OPEN, kernel, iterations=2)
    
    # 闭运算 - 填充小空洞
    stain_mask = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel, iterations=2)
    
    print("✅ 形态学处理完成（开运算 + 闭运算）")
    
    return stain_mask, brightness, dark_stains, light_stains


def mark_stains_on_original(original_image, stain_mask):
    """在原图上标记检测到的污渍区域"""
    marked_image = original_image.copy()
    
    # 找到污渍的轮廓
    contours, _ = cv2.findContours(
        stain_mask, 
        cv2.RETR_EXTERNAL, 
        cv2.CHAIN_APPROX_SIMPLE
    )
    
    # 用红色标记污渍区域
    cv2.drawContours(marked_image, contours, -1, (0, 0, 255), 2)
    
    stain_count = len(contours)
    print(f"✅ 检测到 {stain_count} 个可疑污渍区域")
    
    return marked_image, stain_count


def save_results(original, denoised, brightness, dark_stains, light_stains, 
                 combined, stain_mask, marked, image_name, output_dir, 
                 low_threshold, high_threshold):
    """保存所有处理步骤的结果"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 分离BGR通道用于保存
    b, g, r = cv2.split(denoised)
    
    # 保存单独的图像
    cv2.imwrite(str(output_dir / f'{image_name}_1_original.jpg'), original)
    cv2.imwrite(str(output_dir / f'{image_name}_2_denoised.jpg'), denoised)
    cv2.imwrite(str(output_dir / f'{image_name}_3_channel_B.jpg'), b)
    cv2.imwrite(str(output_dir / f'{image_name}_3_channel_G.jpg'), g)
    cv2.imwrite(str(output_dir / f'{image_name}_3_channel_R.jpg'), r)
    cv2.imwrite(str(output_dir / f'{image_name}_4_brightness.jpg'), brightness)
    cv2.imwrite(str(output_dir / f'{image_name}_5_dark_stains.jpg'), dark_stains)
    cv2.imwrite(str(output_dir / f'{image_name}_5_light_stains.jpg'), light_stains)
    cv2.imwrite(str(output_dir / f'{image_name}_6_combined_mask.jpg'), combined)
    cv2.imwrite(str(output_dir / f'{image_name}_7_stain_mask.jpg'), stain_mask)
    cv2.imwrite(str(output_dir / f'{image_name}_8_marked_result.jpg'), marked)
    
    print(f"✅ 单独图像已保存到: {output_dir}")
    
    # 创建处理流程图
    fig, axes = plt.subplots(3, 4, figsize=(16, 12))
    fig.suptitle(f'算法二：BGR颜色通道阈值污渍检测 - {image_name}\n'
                 f'低阈值={low_threshold}, 高阈值={high_threshold}', 
                 fontsize=14, fontweight='bold')
    
    # 第一行：原始图像和通道分离
    axes[0, 0].imshow(cv2.cvtColor(original, cv2.COLOR_BGR2RGB))
    axes[0, 0].set_title('1. 原始图像')
    axes[0, 0].axis('off')
    
    axes[0, 1].imshow(b, cmap='Blues')
    axes[0, 1].set_title('2. B通道 (蓝色)')
    axes[0, 1].axis('off')
    
    axes[0, 2].imshow(g, cmap='Greens')
    axes[0, 2].set_title('3. G通道 (绿色)')
    axes[0, 2].axis('off')
    
    axes[0, 3].imshow(r, cmap='Reds')
    axes[0, 3].set_title('4. R通道 (红色)')
    axes[0, 3].axis('off')
    
    # 第二行：亮度计算和污渍检测
    axes[1, 0].imshow(brightness, cmap='gray')
    axes[1, 0].set_title('5. 亮度图\n(Y=0.299R+0.587G)')
    axes[1, 0].axis('off')
    
    axes[1, 1].imshow(dark_stains, cmap='gray')
    axes[1, 1].set_title(f'6. 深色污渍\n(亮度<{low_threshold})')
    axes[1, 1].axis('off')
    
    axes[1, 2].imshow(light_stains, cmap='gray')
    axes[1, 2].set_title(f'7. 浅色污渍\n(亮度>{high_threshold})')
    axes[1, 2].axis('off')
    
    axes[1, 3].imshow(combined, cmap='gray')
    axes[1, 3].set_title('8. 合并掩码')
    axes[1, 3].axis('off')
    
    # 第三行：形态学处理和最终结果
    axes[2, 0].imshow(stain_mask, cmap='gray')
    axes[2, 0].set_title('9. 形态学处理后')
    axes[2, 0].axis('off')
    
    axes[2, 1].imshow(cv2.cvtColor(marked, cv2.COLOR_BGR2RGB))
    axes[2, 1].set_title('10. 污渍标记结果', color='red')
    axes[2, 1].axis('off')
    
    axes[2, 2].axis('off')
    axes[2, 3].axis('off')
    
    plt.tight_layout()
    
    # 保存流程图
    flow_path = output_dir / f'{image_name}_algorithm2_flow.png'
    plt.savefig(flow_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"✅ 处理流程图已保存到: {flow_path}")


def process_image(image_path, output_dir='output/algorithm2', show_display=True,
                  low_threshold=50, high_threshold=150):
    """
    算法二完整处理流程
    
    参数：
        image_path: 输入图像路径
        output_dir: 输出目录
        show_display: 是否显示图像窗口
        low_threshold: 深色污渍阈值
        high_threshold: 浅色污渍阈值
    
    返回：
        stain_count: 检测到的污渍数量
    """
    print("\n" + "="*60)
    print("算法二：基于 BGR 颜色通道阈值的污渍检测")
    print(f"参数：低阈值={low_threshold}, 高阈值={high_threshold}")
    print("="*60)
    
    # 1. 加载图像
    original_image = load_image(image_path)
    
    # 2. 降噪处理
    denoised_image = denoise_color_image(original_image)
    
    # 3. 颜色通道阈值检测污渍
    stain_mask, brightness, dark_stains, light_stains = detect_stains_color_threshold(
        denoised_image, low_threshold, high_threshold
    )
    
    # 获取合并掩码（用于显示）
    combined = cv2.bitwise_or(dark_stains, light_stains)
    
    # 4. 在原图上标记污渍
    marked_image, stain_count = mark_stains_on_original(original_image, stain_mask)
    
    # 5. 保存结果
    image_name = Path(image_path).stem
    save_results(original_image, denoised_image, brightness, dark_stains, light_stains,
                 combined, stain_mask, marked_image, image_name, output_dir,
                 low_threshold, high_threshold)
    
    # 6. 显示结果（可选）
    if show_display:
        fig, axes = plt.subplots(2, 3, figsize=(12, 8))
        fig.suptitle(f'算法二结果 - {image_name}', fontsize=12)
        
        axes[0, 0].imshow(cv2.cvtColor(original_image, cv2.COLOR_BGR2RGB))
        axes[0, 0].set_title('原始图像')
        axes[0, 0].axis('off')
        
        axes[0, 1].imshow(brightness, cmap='gray')
        axes[0, 1].set_title('亮度图')
        axes[0, 1].axis('off')
        
        axes[0, 2].imshow(dark_stains, cmap='gray')
        axes[0, 2].set_title('深色污渍')
        axes[0, 2].axis('off')
        
        axes[1, 0].imshow(light_stains, cmap='gray')
        axes[1, 0].set_title('浅色污渍')
        axes[1, 0].axis('off')
        
        axes[1, 1].imshow(stain_mask, cmap='gray')
        axes[1, 1].set_title('污渍掩码')
        axes[1, 1].axis('off')
        
        axes[1, 2].imshow(cv2.cvtColor(marked_image, cv2.COLOR_BGR2RGB))
        axes[1, 2].set_title(f'检测结果 ({stain_count}个污渍)')
        axes[1, 2].axis('off')
        
        plt.tight_layout()
        plt.show()
    
    print("="*60)
    print(f"✅ 处理完成！检测到 {stain_count} 个可疑污渍区域")
    print("="*60 + "\n")
    
    return stain_count


def batch_process(input_dir, output_dir='output/algorithm2', show_display=False,
                  low_threshold=50, high_threshold=150):
    """批量处理目录下的所有图像"""
    input_path = Path(input_dir)
    
    if not input_path.exists():
        print(f"❌ 目录不存在: {input_dir}")
        return
    
    # 支持的图像格式
    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
    image_files = [f for f in input_path.iterdir() 
                   if f.suffix.lower() in image_extensions]
    
    if not image_files:
        print(f"❌ 未找到图像文件: {input_dir}")
        return
    
    print(f"\n找到 {len(image_files)} 个图像文件")
    
    results = []
    for image_file in image_files:
        try:
            count = process_image(str(image_file), output_dir, show_display,
                                  low_threshold, high_threshold)
            results.append((image_file.name, count))
        except Exception as e:
            print(f"❌ 处理 {image_file.name} 时出错: {e}")
            results.append((image_file.name, -1))
    
    # 打印汇总
    print("\n" + "="*60)
    print("批量处理汇总")
    print("="*60)
    for name, count in results:
        status = f"{count} 个污渍" if count >= 0 else "处理失败"
        print(f"  {name}: {status}")
    print("="*60)


if __name__ == '__main__':
    import sys
    
    # 默认数据目录
    default_data_dir = Path(__file__).parent.parent / 'data' / 'Clothes_Samples'
    
    print("\n" + "="*60)
    print("     算法二：BGR 颜色通道阈值污渍检测")
    print("="*60)
    print("\n选择运行模式:")
    print("  1. 处理单张图像")
    print("  2. 批量处理目录")
    print("  3. 使用默认测试图像")
    print("  4. 自定义阈值处理")
    
    choice = input("\n请输入选项 (1/2/3/4): ").strip()
    
    if choice == '1':
        image_path = input("请输入图像路径: ").strip()
        if image_path:
            process_image(image_path)
        else:
            print("❌ 未输入路径")
    
    elif choice == '2':
        dir_path = input(f"请输入目录路径 (默认: {default_data_dir}): ").strip()
        if not dir_path:
            dir_path = str(default_data_dir)
        batch_process(dir_path)
    
    elif choice == '3':
        if default_data_dir.exists():
            image_files = list(default_data_dir.glob('*.jpg')) + list(default_data_dir.glob('*.png'))
            if image_files:
                process_image(str(image_files[0]))
            else:
                print(f"❌ 未找到测试图像: {default_data_dir}")
        else:
            print(f"❌ 默认目录不存在: {default_data_dir}")
    
    elif choice == '4':
        image_path = input("请输入图像路径: ").strip()
        if image_path:
            try:
                low = int(input("请输入低阈值 (默认50): ").strip() or "50")
                high = int(input("请输入高阈值 (默认150): ").strip() or "150")
                process_image(image_path, low_threshold=low, high_threshold=high)
            except ValueError:
                print("❌ 阈值必须是整数")
        else:
            print("❌ 未输入路径")
    
    else:
        print("❌ 无效选项")
