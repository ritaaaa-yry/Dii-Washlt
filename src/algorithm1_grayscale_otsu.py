"""
算法一：基于灰度图 + OTSU 自适应阈值的基本污渍检测

核心思路：
- 污渍通常比衣服其他区域更暗或更亮
- 将图像转成灰度，通过亮度差区分污渍
- OTSU 自动计算最佳阈值

处理流程：
1. 灰度图 → 只看亮度，不看颜色
2. OTSU 自动计算最佳阈值 → 自动把"暗区域（污渍）"分出来
3. 二值化 → 亮区域变白，暗区域变黑
4. 形态学开/闭运算 → 去噪点、补洞

优点：简单、速度快
缺点：受光照影响大、阴影可能被误判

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


def convert_to_grayscale(image):
    """转换为灰度图"""
    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    print("✅ 图像已转换为灰度图")
    return gray_image


def enhance_contrast(gray_image):
    """对比度增强（直方图均衡化）"""
    enhanced = cv2.equalizeHist(gray_image)
    print("✅ 对比度增强完成")
    return enhanced


def denoise_image(gray_image):
    """高斯模糊降噪"""
    denoised = cv2.GaussianBlur(gray_image, (5, 5), 0)
    print("✅ 图像降噪完成")
    return denoised


def detect_stains_otsu(gray_image, original_image=None):
    """
    算法一核心：基于 OTSU 自适应阈值的污渍检测（改进版）
    
    参数：
        gray_image: 输入的灰度图像
        original_image: 原始彩色图像（用于颜色分析）
    
    返回：
        stain_mask: 污渍检测结果（二值图像）
        otsu_threshold: OTSU 计算出的阈值
    """
    # 1. OTSU 自动阈值
    otsu_threshold, otsu_binary = cv2.threshold(
        gray_image,
        0,
        255,
        cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )
    print(f"✅ OTSU 自动阈值: {otsu_threshold:.1f}")
    
    # 2. 使用更大的核进行形态学开运算 - 更有效地去除小噪点
    kernel_large = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    
    opening = cv2.morphologyEx(otsu_binary, cv2.MORPH_OPEN, kernel_large, iterations=2)
    
    # 3. 形态学闭运算 - 填充小空洞
    closing = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel_small, iterations=2)
    
    # 4. 面积过滤 - 只保留合理大小的区域
    contours, _ = cv2.findContours(closing, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    stain_mask = np.zeros_like(closing)
    
    img_area = gray_image.shape[0] * gray_image.shape[1]
    min_area = img_area * 0.0001  # 最小0.01%
    max_area = img_area * 0.05   # 最大5%
    
    valid_count = 0
    for contour in contours:
        area = cv2.contourArea(contour)
        if min_area < area < max_area:
            # 检查长宽比，排除织线等细长物体
            x, y, w, h = cv2.boundingRect(contour)
            aspect_ratio = max(w, h) / min(w, h) if min(w, h) > 0 else 999
            if aspect_ratio < 8:  # 排除太细长的线条
                cv2.drawContours(stain_mask, [contour], -1, 255, -1)
                valid_count += 1
    
    print(f"✅ 形态学+面积过滤完成（保留 {valid_count} 个候选区域）")
    
    return stain_mask, otsu_threshold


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


def save_results(original, gray, enhanced, denoised, otsu_binary, stain_mask, marked, 
                 image_name, output_dir, otsu_threshold):
    """保存所有处理步骤的结果"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存单独的图像
    cv2.imwrite(str(output_dir / f'{image_name}_1_original.jpg'), original)
    cv2.imwrite(str(output_dir / f'{image_name}_2_gray.jpg'), gray)
    cv2.imwrite(str(output_dir / f'{image_name}_3_enhanced.jpg'), enhanced)
    cv2.imwrite(str(output_dir / f'{image_name}_4_denoised.jpg'), denoised)
    cv2.imwrite(str(output_dir / f'{image_name}_5_otsu_binary.jpg'), otsu_binary)
    cv2.imwrite(str(output_dir / f'{image_name}_6_stain_mask.jpg'), stain_mask)
    cv2.imwrite(str(output_dir / f'{image_name}_7_marked_result.jpg'), marked)
    
    print(f"✅ 单独图像已保存到: {output_dir}")
    
    # 创建处理流程图
    fig, axes = plt.subplots(2, 4, figsize=(16, 8))
    fig.suptitle(f'算法一：灰度图 + OTSU 污渍检测 - {image_name}\nOTSU阈值: {otsu_threshold:.1f}', 
                 fontsize=14, fontweight='bold')
    
    # 第一行
    axes[0, 0].imshow(cv2.cvtColor(original, cv2.COLOR_BGR2RGB))
    axes[0, 0].set_title('1. 原始图像')
    axes[0, 0].axis('off')
    
    axes[0, 1].imshow(gray, cmap='gray')
    axes[0, 1].set_title('2. 灰度化')
    axes[0, 1].axis('off')
    
    axes[0, 2].imshow(enhanced, cmap='gray')
    axes[0, 2].set_title('3. 对比度增强')
    axes[0, 2].axis('off')
    
    axes[0, 3].imshow(denoised, cmap='gray')
    axes[0, 3].set_title('4. 高斯降噪')
    axes[0, 3].axis('off')
    
    # 第二行
    axes[1, 0].imshow(otsu_binary, cmap='gray')
    axes[1, 0].set_title(f'5. OTSU二值化\n(阈值={otsu_threshold:.1f})')
    axes[1, 0].axis('off')
    
    axes[1, 1].imshow(stain_mask, cmap='gray')
    axes[1, 1].set_title('6. 形态学处理后')
    axes[1, 1].axis('off')
    
    axes[1, 2].imshow(cv2.cvtColor(marked, cv2.COLOR_BGR2RGB))
    axes[1, 2].set_title('7. 污渍标记结果', color='red')
    axes[1, 2].axis('off')
    
    axes[1, 3].axis('off')
    
    plt.tight_layout()
    
    # 保存流程图
    flow_path = output_dir / f'{image_name}_algorithm1_flow.png'
    plt.savefig(flow_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"✅ 处理流程图已保存到: {flow_path}")


def process_image(image_path, output_dir='output/algorithm1', show_display=True):
    """
    算法一完整处理流程
    
    参数：
        image_path: 输入图像路径
        output_dir: 输出目录
        show_display: 是否显示图像窗口
    
    返回：
        stain_count: 检测到的污渍数量
    """
    print("\n" + "="*60)
    print("算法一：基于灰度图 + OTSU 自适应阈值的污渍检测")
    print("="*60)
    
    # 1. 加载图像
    original_image = load_image(image_path)
    
    # 2. 转换为灰度图
    gray_image = convert_to_grayscale(original_image)
    
    # 3. 对比度增强
    enhanced_image = enhance_contrast(gray_image)
    
    # 4. 降噪处理
    denoised_image = denoise_image(enhanced_image)
    
    # 5. OTSU 阈值检测污渍
    stain_mask, otsu_threshold = detect_stains_otsu(denoised_image)
    
    # 获取 OTSU 二值化结果（用于显示）
    _, otsu_binary = cv2.threshold(denoised_image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    
    # 6. 在原图上标记污渍
    marked_image, stain_count = mark_stains_on_original(original_image, stain_mask)
    
    # 7. 保存结果
    image_name = Path(image_path).stem
    save_results(original_image, gray_image, enhanced_image, denoised_image,
                 otsu_binary, stain_mask, marked_image, image_name, output_dir, otsu_threshold)
    
    # 8. 显示结果（可选）
    if show_display:
        fig, axes = plt.subplots(1, 3, figsize=(12, 4))
        fig.suptitle(f'算法一结果 - {image_name}', fontsize=12)
        
        axes[0].imshow(cv2.cvtColor(original_image, cv2.COLOR_BGR2RGB))
        axes[0].set_title('原始图像')
        axes[0].axis('off')
        
        axes[1].imshow(stain_mask, cmap='gray')
        axes[1].set_title('污渍掩码')
        axes[1].axis('off')
        
        axes[2].imshow(cv2.cvtColor(marked_image, cv2.COLOR_BGR2RGB))
        axes[2].set_title(f'检测结果 ({stain_count}个污渍)')
        axes[2].axis('off')
        
        plt.tight_layout()
        plt.show()
    
    print("="*60)
    print(f"✅ 处理完成！检测到 {stain_count} 个可疑污渍区域")
    print("="*60 + "\n")
    
    return stain_count


def batch_process(input_dir, output_dir='output/algorithm1', show_display=False):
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
            count = process_image(str(image_file), output_dir, show_display)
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
    print("     算法一：灰度图 + OTSU 自适应阈值污渍检测")
    print("="*60)
    print("\n选择运行模式:")
    print("  1. 处理单张图像")
    print("  2. 批量处理目录")
    print("  3. 使用默认测试图像")
    
    choice = input("\n请输入选项 (1/2/3): ").strip()
    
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
            # 获取第一个图像文件
            image_files = list(default_data_dir.glob('*.jpg')) + list(default_data_dir.glob('*.png'))
            if image_files:
                process_image(str(image_files[0]))
            else:
                print(f"❌ 未找到测试图像: {default_data_dir}")
        else:
            print(f"❌ 默认目录不存在: {default_data_dir}")
    
    else:
        print("❌ 无效选项")
