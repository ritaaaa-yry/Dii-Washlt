"""
算法三：基于 HSV + 形态学特征 + 纹理分析的高级污渍检测

核心思路（旗舰级算法）：
从 3 个角度同时判断污渍：
1. 亮度 V：污渍常有亮度异常 → 过滤暗块/亮块
2. 饱和度 S：污渍常有更丰富的颜色 → 区分污渍 vs 阴影
3. 色调 H：污渍改变衣服原有颜色 → 识别染色情况

处理流程：
1. HSV 转换：分离亮度、色调、饱和度
2. V 通道：自适应阈值识别亮度异常区域
3. S 通道：饱和度分析（污渍饱和度往往高）
4. H 通道：检测色调跳变（污渍颜色改变布料颜色）
5. 多通道融合（严格 + 宽松模式）
6. 形态学轮廓分析（面积、圆形度、矩形度）
7. 纹理边缘分析（Sobel梯度）
8. 颜色一致性检验
9. 最终形态学优化

优点：能区分污渍 vs 阴影，抗光照超强，在彩色衣服上也有效
缺点：计算量最大，参数较多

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


def detect_stains_hsv_improved(original_image):
    """
    算法三核心：优化版污渍检测，基于HSV颜色空间和形态学特征
    
    参数：
        original_image: 原始彩色图像（BGR格式）
    
    返回：
        stain_mask: 污渍检测结果（二值图像）
        intermediate_results: 中间处理结果字典
    """
    intermediate = {}
    
    # 1. 转换到HSV颜色空间
    hsv = cv2.cvtColor(original_image, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    intermediate['h'] = h
    intermediate['s'] = s
    intermediate['v'] = v
    print("✅ HSV 颜色空间转换完成")
    
    # 2. 颜色异常检测 - 检测红色/棕色/黄色污渍（血渍、油渍等）
    # 红色范围: H在 0-10 或 160-180
    red_mask1 = cv2.inRange(hsv, np.array([0, 50, 50]), np.array([10, 255, 255]))
    red_mask2 = cv2.inRange(hsv, np.array([160, 50, 50]), np.array([180, 255, 255]))
    red_mask = cv2.bitwise_or(red_mask1, red_mask2)
    
    # 棕色/黄色范围: H在 10-30
    brown_mask = cv2.inRange(hsv, np.array([10, 50, 30]), np.array([30, 255, 200]))
    
    # 合并颜色异常掩码
    color_stain_mask = cv2.bitwise_or(red_mask, brown_mask)
    intermediate['color_stain_mask'] = color_stain_mask
    print("✅ 颜色异常检测完成（红色/棕色污渍）")
    
    # 3. V通道处理 - 自适应阈值检测亮度异常
    v_blur = cv2.GaussianBlur(v, (9, 9), 0)
    v_thresh = cv2.adaptiveThreshold(
        v_blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY_INV, 21, 8
    )
    intermediate['v_thresh'] = v_thresh
    print("✅ V通道自适应阈值处理完成")
    
    # 4. S通道处理 - 饱和度分析（污渍通常饱和度较高）
    s_blur = cv2.medianBlur(s, 7)
    s_mean = np.mean(s_blur)
    s_std = np.std(s_blur)
    # 降低阈值，更容易检测到污渍
    s_threshold = max(s_mean + 0.5 * s_std, 30)
    _, s_thresh = cv2.threshold(s_blur, s_threshold, 255, cv2.THRESH_BINARY)
    intermediate['s_thresh'] = s_thresh
    print(f"✅ S通道饱和度分析完成 (阈值={s_threshold:.1f})")
    
    # 5. H通道处理 - 色调变异检测
    h_blur = cv2.medianBlur(h, 5)
    h_mean = np.mean(h_blur)
    h_std = np.std(h_blur)
    h_variation = np.zeros_like(h, dtype=np.uint8)
    # 降低阈值，更敏感地检测色调变化
    h_variation[abs(h_blur.astype(np.float32) - h_mean) > max(1.0 * h_std, 15)] = 255
    intermediate['h_variation'] = h_variation
    print(f"✅ H通道色调变异检测完成 (均值={h_mean:.1f}, 标准差={h_std:.1f})")
    
    # 6. 多通道融合策略（改进）
    # 方式1：颜色异常（红/棕色）+ 饱和度高
    color_s_combined = cv2.bitwise_and(color_stain_mask, s_thresh)
    
    # 方式2：色调变异 + 饱和度高
    h_s_combined = cv2.bitwise_and(h_variation, s_thresh)
    
    # 方式3：亮度异常 + 饱和度高
    v_s_combined = cv2.bitwise_and(v_thresh, s_thresh)
    
    # 合并所有检测结果
    combined = cv2.bitwise_or(color_s_combined, cv2.bitwise_or(h_s_combined, v_s_combined))
    
    # 也单独保留颜色异常的区域（因为这些很可能是污渍）
    combined = cv2.bitwise_or(combined, color_stain_mask)
    
    intermediate['combined'] = combined
    intermediate['strict_combined'] = color_s_combined
    intermediate['relaxed_combined'] = h_s_combined
    print("✅ 多通道融合完成（颜色+色调+亮度+饱和度）")
    
    # 6. 形态学操作优化
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    opening = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel, iterations=2)
    intermediate['morphology_opening'] = opening
    print("✅ 形态学开运算完成")
    
    # 7. 轮廓特征分析 - 过滤阴影区域
    contours, _ = cv2.findContours(opening, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filtered_mask = np.zeros_like(opening)
    img_area = opening.shape[0] * opening.shape[1]
    
    valid_contours = []
    for contour in contours:
        area = cv2.contourArea(contour)
        perimeter = cv2.arcLength(contour, True)
        
        # 圆形度
        circularity = 4 * np.pi * area / (perimeter * perimeter) if perimeter > 0 else 0
        
        # 矩形度
        x, y, w, h_rect = cv2.boundingRect(contour)
        rect_area = w * h_rect
        rectangularity = area / rect_area if rect_area > 0 else 0
        
        # 长宽比
        aspect_ratio = max(w, h_rect) / min(w, h_rect) if min(w, h_rect) > 0 else 0
        
        # 面积过滤
        min_area_threshold = 30
        max_area_threshold = img_area * 0.03
        
        if (min_area_threshold < area < max_area_threshold and 
            (circularity > 0.15 or (rectangularity > 0.2 and aspect_ratio < 5))):
            cv2.drawContours(filtered_mask, [contour], -1, 255, -1)
            valid_contours.append({
                'contour': contour,
                'area': area,
                'circularity': circularity,
                'rectangularity': rectangularity,
                'aspect_ratio': aspect_ratio
            })
    
    intermediate['filtered_mask'] = filtered_mask
    print(f"✅ 轮廓特征分析完成 (保留 {len(valid_contours)} 个候选区域)")
    
    # 8. 纹理分析 - Sobel梯度
    gray = cv2.cvtColor(original_image, cv2.COLOR_BGR2GRAY)
    gradient_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    gradient_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    gradient_magnitude = np.sqrt(gradient_x**2 + gradient_y**2)
    gradient_magnitude = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    intermediate['gradient_magnitude'] = gradient_magnitude
    
    _, texture_mask = cv2.threshold(gradient_magnitude, 40, 255, cv2.THRESH_BINARY)
    texture_enhanced_mask = cv2.bitwise_and(filtered_mask, texture_mask)
    intermediate['texture_enhanced_mask'] = texture_enhanced_mask
    print("✅ 纹理分析完成（Sobel梯度）")
    
    # 9. 颜色一致性检验
    consistency_mask = np.zeros_like(texture_enhanced_mask)
    candidate_contours, _ = cv2.findContours(
        texture_enhanced_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    
    try:
        img_color_variation = (np.std(h) + np.std(s) + np.std(v)) / 3
    except:
        img_color_variation = 0
    
    for contour in candidate_contours:
        region_mask = np.zeros_like(gray, dtype=np.uint8)
        cv2.drawContours(region_mask, [contour], -1, 255, -1)
        
        region_points = np.where(region_mask == 255)
        if len(region_points[0]) > 0:
            try:
                h_values = h[region_mask == 255]
                s_values = s[region_mask == 255]
                v_values = v[region_mask == 255]
                
                if len(h_values) > 0 and len(s_values) > 0 and len(v_values) > 0:
                    color_variation = (np.std(h_values) + np.std(s_values) + np.std(v_values)) / 3
                    
                    if img_color_variation > 0:
                        if color_variation > 0.7 * img_color_variation:
                            cv2.drawContours(consistency_mask, [contour], -1, 255, -1)
                    else:
                        if color_variation > 10:
                            cv2.drawContours(consistency_mask, [contour], -1, 255, -1)
            except Exception as e:
                continue
    
    intermediate['consistency_mask'] = consistency_mask
    print("✅ 颜色一致性检验完成")
    
    # 10. 最终形态学优化
    final_kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    final_kernel_large = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    
    stain_mask = cv2.morphologyEx(consistency_mask, cv2.MORPH_CLOSE, final_kernel_small, iterations=1)
    stain_mask = cv2.morphologyEx(stain_mask, cv2.MORPH_OPEN, final_kernel_small, iterations=1)
    stain_mask = cv2.morphologyEx(stain_mask, cv2.MORPH_CLOSE, final_kernel_large, iterations=1)
    
    intermediate['final_stain_mask'] = stain_mask
    print("✅ 最终形态学优化完成")
    
    return stain_mask, intermediate


def mark_stains_on_original(original_image, stain_mask):
    """在原图上标记检测到的污渍区域"""
    marked_image = original_image.copy()
    
    contours, _ = cv2.findContours(
        stain_mask, 
        cv2.RETR_EXTERNAL, 
        cv2.CHAIN_APPROX_SIMPLE
    )
    
    cv2.drawContours(marked_image, contours, -1, (0, 0, 255), 2)
    
    stain_count = len(contours)
    print(f"✅ 检测到 {stain_count} 个可疑污渍区域")
    
    return marked_image, stain_count


def save_results(original, intermediate, stain_mask, marked, image_name, output_dir):
    """保存所有处理步骤的结果"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存单独的图像
    cv2.imwrite(str(output_dir / f'{image_name}_01_original.jpg'), original)
    cv2.imwrite(str(output_dir / f'{image_name}_02_h_channel.jpg'), intermediate['h'])
    cv2.imwrite(str(output_dir / f'{image_name}_03_s_channel.jpg'), intermediate['s'])
    cv2.imwrite(str(output_dir / f'{image_name}_04_v_channel.jpg'), intermediate['v'])
    cv2.imwrite(str(output_dir / f'{image_name}_05_v_thresh.jpg'), intermediate['v_thresh'])
    cv2.imwrite(str(output_dir / f'{image_name}_06_s_thresh.jpg'), intermediate['s_thresh'])
    cv2.imwrite(str(output_dir / f'{image_name}_07_h_variation.jpg'), intermediate['h_variation'])
    cv2.imwrite(str(output_dir / f'{image_name}_08_combined.jpg'), intermediate['combined'])
    cv2.imwrite(str(output_dir / f'{image_name}_09_morphology.jpg'), intermediate['morphology_opening'])
    cv2.imwrite(str(output_dir / f'{image_name}_10_filtered.jpg'), intermediate['filtered_mask'])
    cv2.imwrite(str(output_dir / f'{image_name}_11_gradient.jpg'), intermediate['gradient_magnitude'])
    cv2.imwrite(str(output_dir / f'{image_name}_12_texture.jpg'), intermediate['texture_enhanced_mask'])
    cv2.imwrite(str(output_dir / f'{image_name}_13_consistency.jpg'), intermediate['consistency_mask'])
    cv2.imwrite(str(output_dir / f'{image_name}_14_stain_mask.jpg'), stain_mask)
    cv2.imwrite(str(output_dir / f'{image_name}_15_marked_result.jpg'), marked)
    
    print(f"✅ 单独图像已保存到: {output_dir}")
    
    # 创建处理流程图
    fig, axes = plt.subplots(4, 4, figsize=(16, 16))
    fig.suptitle(f'算法三：HSV + 形态学 + 纹理分析污渍检测 - {image_name}', 
                 fontsize=14, fontweight='bold')
    
    # 第一行：原始图像和HSV通道
    axes[0, 0].imshow(cv2.cvtColor(original, cv2.COLOR_BGR2RGB))
    axes[0, 0].set_title('1. 原始图像')
    axes[0, 0].axis('off')
    
    axes[0, 1].imshow(intermediate['h'], cmap='hsv')
    axes[0, 1].set_title('2. H通道 (色调)')
    axes[0, 1].axis('off')
    
    axes[0, 2].imshow(intermediate['s'], cmap='gray')
    axes[0, 2].set_title('3. S通道 (饱和度)')
    axes[0, 2].axis('off')
    
    axes[0, 3].imshow(intermediate['v'], cmap='gray')
    axes[0, 3].set_title('4. V通道 (亮度)')
    axes[0, 3].axis('off')
    
    # 第二行：各通道阈值处理
    axes[1, 0].imshow(intermediate['v_thresh'], cmap='gray')
    axes[1, 0].set_title('5. V通道自适应阈值')
    axes[1, 0].axis('off')
    
    axes[1, 1].imshow(intermediate['s_thresh'], cmap='gray')
    axes[1, 1].set_title('6. S通道阈值')
    axes[1, 1].axis('off')
    
    axes[1, 2].imshow(intermediate['h_variation'], cmap='gray')
    axes[1, 2].set_title('7. H通道色调变异')
    axes[1, 2].axis('off')
    
    axes[1, 3].imshow(intermediate['combined'], cmap='gray')
    axes[1, 3].set_title('8. 多通道融合')
    axes[1, 3].axis('off')
    
    # 第三行：形态学和纹理分析
    axes[2, 0].imshow(intermediate['morphology_opening'], cmap='gray')
    axes[2, 0].set_title('9. 形态学开运算')
    axes[2, 0].axis('off')
    
    axes[2, 1].imshow(intermediate['filtered_mask'], cmap='gray')
    axes[2, 1].set_title('10. 轮廓特征过滤')
    axes[2, 1].axis('off')
    
    axes[2, 2].imshow(intermediate['gradient_magnitude'], cmap='gray')
    axes[2, 2].set_title('11. Sobel梯度')
    axes[2, 2].axis('off')
    
    axes[2, 3].imshow(intermediate['texture_enhanced_mask'], cmap='gray')
    axes[2, 3].set_title('12. 纹理增强')
    axes[2, 3].axis('off')
    
    # 第四行：最终结果
    axes[3, 0].imshow(intermediate['consistency_mask'], cmap='gray')
    axes[3, 0].set_title('13. 颜色一致性')
    axes[3, 0].axis('off')
    
    axes[3, 1].imshow(stain_mask, cmap='gray')
    axes[3, 1].set_title('14. 最终污渍掩码')
    axes[3, 1].axis('off')
    
    axes[3, 2].imshow(cv2.cvtColor(marked, cv2.COLOR_BGR2RGB))
    axes[3, 2].set_title('15. 污渍标记结果', color='red')
    axes[3, 2].axis('off')
    
    axes[3, 3].axis('off')
    
    plt.tight_layout()
    
    # 保存流程图
    flow_path = output_dir / f'{image_name}_algorithm3_flow.png'
    plt.savefig(flow_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"✅ 处理流程图已保存到: {flow_path}")


def process_image(image_path, output_dir='output/algorithm3', show_display=True):
    """
    算法三完整处理流程
    
    参数：
        image_path: 输入图像路径
        output_dir: 输出目录
        show_display: 是否显示图像窗口
    
    返回：
        stain_count: 检测到的污渍数量
    """
    print("\n" + "="*60)
    print("算法三：基于 HSV + 形态学特征 + 纹理分析的高级污渍检测")
    print("="*60)
    
    # 1. 加载图像
    original_image = load_image(image_path)
    
    # 2. 降噪处理
    denoised_image = denoise_color_image(original_image)
    
    # 3. HSV + 形态学 + 纹理分析检测污渍
    stain_mask, intermediate = detect_stains_hsv_improved(denoised_image)
    
    # 4. 在原图上标记污渍
    marked_image, stain_count = mark_stains_on_original(original_image, stain_mask)
    
    # 5. 保存结果
    image_name = Path(image_path).stem
    save_results(original_image, intermediate, stain_mask, marked_image, image_name, output_dir)
    
    # 6. 显示结果（可选）
    if show_display:
        fig, axes = plt.subplots(2, 4, figsize=(16, 8))
        fig.suptitle(f'算法三结果 - {image_name}', fontsize=12)
        
        axes[0, 0].imshow(cv2.cvtColor(original_image, cv2.COLOR_BGR2RGB))
        axes[0, 0].set_title('原始图像')
        axes[0, 0].axis('off')
        
        axes[0, 1].imshow(intermediate['h'], cmap='hsv')
        axes[0, 1].set_title('H通道')
        axes[0, 1].axis('off')
        
        axes[0, 2].imshow(intermediate['s'], cmap='gray')
        axes[0, 2].set_title('S通道')
        axes[0, 2].axis('off')
        
        axes[0, 3].imshow(intermediate['v'], cmap='gray')
        axes[0, 3].set_title('V通道')
        axes[0, 3].axis('off')
        
        axes[1, 0].imshow(intermediate['combined'], cmap='gray')
        axes[1, 0].set_title('多通道融合')
        axes[1, 0].axis('off')
        
        axes[1, 1].imshow(intermediate['gradient_magnitude'], cmap='gray')
        axes[1, 1].set_title('纹理梯度')
        axes[1, 1].axis('off')
        
        axes[1, 2].imshow(stain_mask, cmap='gray')
        axes[1, 2].set_title('污渍掩码')
        axes[1, 2].axis('off')
        
        axes[1, 3].imshow(cv2.cvtColor(marked_image, cv2.COLOR_BGR2RGB))
        axes[1, 3].set_title(f'检测结果 ({stain_count}个污渍)')
        axes[1, 3].axis('off')
        
        plt.tight_layout()
        plt.show()
    
    print("="*60)
    print(f"✅ 处理完成！检测到 {stain_count} 个可疑污渍区域")
    print("="*60 + "\n")
    
    return stain_count


def batch_process(input_dir, output_dir='output/algorithm3', show_display=False):
    """批量处理目录下的所有图像"""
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
    
    print(f"\n找到 {len(image_files)} 个图像文件")
    
    results = []
    for image_file in image_files:
        try:
            count = process_image(str(image_file), output_dir, show_display)
            results.append((image_file.name, count))
        except Exception as e:
            print(f"❌ 处理 {image_file.name} 时出错: {e}")
            results.append((image_file.name, -1))
    
    print("\n" + "="*60)
    print("批量处理汇总")
    print("="*60)
    for name, count in results:
        status = f"{count} 个污渍" if count >= 0 else "处理失败"
        print(f"  {name}: {status}")
    print("="*60)


if __name__ == '__main__':
    import sys
    
    default_data_dir = Path(__file__).parent.parent / 'data' / 'Clothes_Samples'
    
    print("\n" + "="*60)
    print("     算法三：HSV + 形态学 + 纹理分析污渍检测")
    print("          （旗舰级算法 - 抗阴影误判）")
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
            image_files = list(default_data_dir.glob('*.jpg')) + list(default_data_dir.glob('*.png'))
            if image_files:
                process_image(str(image_files[0]))
            else:
                print(f"❌ 未找到测试图像: {default_data_dir}")
        else:
            print(f"❌ 默认目录不存在: {default_data_dir}")
    
    else:
        print("❌ 无效选项")
