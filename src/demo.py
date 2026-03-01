"""
衣服污渍检测 - 图像处理演示脚本 (demo.py)

功能说明：
1. 加载图像：从指定的文件路径加载衣服图像
2. 图像转换：将图像转为灰度图
3. 图像增强：提高对比度，更好地显示污渍
4. 图像阈值处理：使用 cv2.threshold() 和自适应阈值进行二值化
5. 边缘检测：使用 cv2.Canny() 检测衣服和污渍的边缘
6. 污渍检测：综合多种方法检测污渍区域
7. 显示图像：使用 matplotlib 显示原图和处理后的图像
8. 保存图像：将处理后的图像保存到 output/ 文件夹

适用场景：检测衣服上的污渍、瑕疵等

作者：大创团队 - 污渍检测项目组
日期：2025-10-26
"""

import cv2
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import os

# 配置matplotlib字体，避免中文显示问题和字符缺失错误
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']  # 使用支持中文的字体
plt.rcParams['axes.unicode_minus'] = False  # 解决负号显示问题


def load_image(image_path):
    """
    功能：从指定路径加载图像
    
    参数：
        image_path: 图像文件的路径
    
    返回：
        image: 加载的图像（BGR 格式）
    """
    # 使用 OpenCV 读取图像
    image = cv2.imread(str(image_path))
    
    # 检查图像是否成功加载
    if image is None:
        raise ValueError(f"❌ 无法加载图像: {image_path}")
    print(f"✅ 成功加载图像: {Path(image_path).name}")
    print(f"   - 图像尺寸: {image.shape[1]} x {image.shape[0]} 像素")
    return image


def convert_to_grayscale(image):
    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    print("✅ 图像已转换为灰度图")
    return gray_image


def enhance_contrast(gray_image):
    enhanced = cv2.equalizeHist(gray_image)
    print("✅ 对比度增强完成")
    return enhanced


def denoise_image(gray_image):
    denoised = cv2.GaussianBlur(gray_image, (5, 5), 0)
    print("✅ 图像降噪完成")
    return denoised


def threshold_image(gray_image, threshold_value=127):
    _, binary_image = cv2.threshold(
        gray_image, 
        threshold_value, 
        255, 
        cv2.THRESH_BINARY
    )
    print(f"✅ 固定阈值处理完成（阈值 = {threshold_value}）")
    return binary_image


def adaptive_threshold(gray_image):
    adaptive_binary = cv2.adaptiveThreshold(
        gray_image,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11,  # 邻域大小
        2    # 常数C
    )
    print("✅ 自适应阈值处理完成")
    
    return adaptive_binary


def edge_detection(gray_image, low_threshold=50, high_threshold=150):
    """
    功能：使用 Canny 算法进行边缘检测
    
    参数：
        gray_image: 输入的灰度图像
        low_threshold: Canny 算法的低阈值，默认为 50
        high_threshold: Canny 算法的高阈值，默认为 150
    
    返回：
        edges: 边缘检测后的图像
    """
    # 使用 Canny 边缘检测算法
    # 可以检测出衣服的轮廓和污渍的边缘
    edges = cv2.Canny(gray_image, low_threshold, high_threshold)
    
    print(f"✅ 边缘检测完成（低阈值={low_threshold}, 高阈值={high_threshold}）")
    
    return edges


def detect_stains_color_threshold(original_image, low_threshold=50, high_threshold=150):
    """
    功能：使用颜色通道阈值法检测污渍区域，不经过灰度转换
    
    参数：
        original_image: 原始彩色图像（BGR格式）
        low_threshold: 低阈值
        high_threshold: 高阈值
    
    返回：
        stain_mask: 污渍检测结果（二值图像）
    """
    # 提取BGR三个通道
    b, g, r = cv2.split(original_image)
    brightness = cv2.addWeighted(r, 0.299, g, 0.587, 0)
    _, dark_stains = cv2.threshold(brightness, low_threshold, 255, cv2.THRESH_BINARY_INV)
    _, light_stains = cv2.threshold(brightness, high_threshold, 255, cv2.THRESH_BINARY)
    
    stain_mask = cv2.bitwise_or(dark_stains, light_stains)
    
    kernel = np.ones((3, 3), np.uint8)

    opening = cv2.morphologyEx(stain_mask, cv2.MORPH_OPEN, kernel, iterations=2)
    
    stain_mask = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel, iterations=2)
    
    print("✅ 使用颜色通道阈值法完成污渍检测")
    
    return stain_mask

def detect_stains_hsv_improved(original_image):
    """
    功能：优化版污渍检测，基于HSV颜色空间和形态学特征，进一步减少阴影误判
    
    参数：
        original_image: 原始彩色图像（BGR格式）
    
    返回：
        stain_mask: 污渍检测结果（二值图像）
    """
    # 转换到HSV颜色空间
    hsv = cv2.cvtColor(original_image, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    
    v_blur = cv2.GaussianBlur(v, (9, 9), 0)
    
    v_thresh = cv2.adaptiveThreshold(
        v_blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY_INV, 21, 8  
    )
    
    s_blur = cv2.medianBlur(s, 7)

    s_mean = np.mean(s_blur)
    s_std = np.std(s_blur)
    
    s_threshold = min(max(s_mean * 0.8, 40), 60)  
    _, s_thresh = cv2.threshold(s_blur, s_threshold, 255, cv2.THRESH_BINARY)
    
    h_blur = cv2.medianBlur(h, 5)
    
    h_mean = np.mean(h_blur)
    h_std = np.std(h_blur)
    
    h_variation = np.zeros_like(h, dtype=np.uint8)
    h_variation[abs(h_blur - h_mean) > 1.5 * h_std] = 255
    
    # 4. 改进的多通道结合策略
    # 策略1: 严格模式 - 同时满足亮度低、饱和度高、色调变异大
    strict_combined = cv2.bitwise_and(v_thresh, cv2.bitwise_and(s_thresh, h_variation))
    
    # 策略2: 宽松模式 - 满足亮度低和饱和度高，或者亮度低和色调变异大
    s_v_combined = cv2.bitwise_and(v_thresh, s_thresh)
    h_v_combined = cv2.bitwise_and(v_thresh, h_variation)
    relaxed_combined = cv2.bitwise_or(s_v_combined, h_v_combined)
    
    # 最终结合 - 以宽松模式为基础，严格模式作为增强
    combined = cv2.bitwise_or(relaxed_combined, strict_combined)
    
    # 5. 形态学操作优化
    # 使用更大的结构元素进行开运算，更好地去除小噪声
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    opening = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel, iterations=2)
    
    # 6. 增强的区域特征分析 - 更精确地过滤阴影区域
    # 查找轮廓
    contours, _ = cv2.findContours(
        opening, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    
    # 创建一个空白掩码
    filtered_mask = np.zeros_like(opening)
    
   
    img_area = opening.shape[0] * opening.shape[1]
    
    # 分析每个轮廓
    for contour in contours:
        area = cv2.contourArea(contour)
        
        perimeter = cv2.arcLength(contour, True)

        if perimeter > 0:
            circularity = 4 * np.pi * area / (perimeter * perimeter)
        else:
            circularity = 0
        
        x, y, w, h = cv2.boundingRect(contour)
        rect_area = w * h
        rectangularity = area / rect_area if rect_area > 0 else 0

        aspect_ratio = max(w, h) / min(w, h) if min(w, h) > 0 else 0

        min_area_threshold = 30 
        max_area_threshold = img_area * 0.03 
        
        if (min_area_threshold < area < max_area_threshold and 
            (circularity > 0.15 or  # 提高圆形度要求
             (rectangularity > 0.2 and aspect_ratio < 5))):  # 更合理的矩形度和长宽比要求
            # 保留符合条件的轮廓
            cv2.drawContours(filtered_mask, [contour], -1, 255, -1)
    
    gray = cv2.cvtColor(original_image, cv2.COLOR_BGR2GRAY)
    gradient_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    gradient_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    gradient_magnitude = np.sqrt(gradient_x**2 + gradient_y**2)
    gradient_magnitude = cv2.normalize(gradient_magnitude, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    
    _, texture_mask = cv2.threshold(gradient_magnitude, 40, 255, cv2.THRESH_BINARY)
    
    texture_enhanced_mask = cv2.bitwise_and(filtered_mask, texture_mask)
    
    consistency_mask = np.zeros_like(texture_enhanced_mask)
    
    candidate_contours, _ = cv2.findContours(
        texture_enhanced_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    
    # 确保h, s, v是numpy数组
    if not isinstance(h, np.ndarray):
        h = np.array(h)
    if not isinstance(s, np.ndarray):
        s = np.array(s)
    if not isinstance(v, np.ndarray):
        v = np.array(v)
    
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
                if h.ndim >= 2 and s.ndim >= 2 and v.ndim >= 2:
                    h_values = h[region_mask == 255]
                    s_values = s[region_mask == 255]
                    v_values = v[region_mask == 255]
                    

                    if (isinstance(h_values, np.ndarray) and isinstance(s_values, np.ndarray) and 
                        isinstance(v_values, np.ndarray) and len(h_values) > 0 and 
                        len(s_values) > 0 and len(v_values) > 0):
                        h_std = np.std(h_values)
                        s_std = np.std(s_values)
                        v_std = np.std(v_values)
                        

                        color_variation = (h_std + s_std + v_std) / 3
                        

                        if img_color_variation > 0:
                            if color_variation > 0.7 * img_color_variation:
                                cv2.drawContours(consistency_mask, [contour], -1, 255, -1)
                        else:
                            if color_variation > 10:  
                                cv2.drawContours(consistency_mask, [contour], -1, 255, -1)
            except Exception as e:
                print(f"区域分析出错: {str(e)}")
                continue
        else:
            continue
    
    # 9. 最终的形态学优化
    # 使用更精细的形态学操作
    final_kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    final_kernel_large = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    
    # 先进行小的闭运算填充污渍内部的小空洞
    stain_mask = cv2.morphologyEx(consistency_mask, cv2.MORPH_CLOSE, final_kernel_small, iterations=1)
    # 再进行开运算去除剩余的小噪声
    stain_mask = cv2.morphologyEx(stain_mask, cv2.MORPH_OPEN, final_kernel_small, iterations=1)
    # 最后进行一次较大的闭运算连接可能被误分割的污渍区域
    stain_mask = cv2.morphologyEx(stain_mask, cv2.MORPH_CLOSE, final_kernel_large, iterations=1)
    
    print("✅ 使用优化的HSV、形态学特征和纹理分析完成污渍检测（显著减少阴影误判）")
    
    return stain_mask

def detect_stains(gray_image):
    """
    功能：兼容原有接口的污渍检测函数
    
    参数：
        gray_image: 输入的灰度图像
    
    返回：
        stain_mask: 污渍检测结果（二值图像）
    """
    # 这里保留原有实现，确保兼容性
    _, otsu_binary = cv2.threshold(
        gray_image,
        0,
        255,
        cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )
    
    kernel = np.ones((3, 3), np.uint8)
    opening = cv2.morphologyEx(otsu_binary, cv2.MORPH_OPEN, kernel, iterations=2)
    stain_mask = cv2.morphologyEx(opening, cv2.MORPH_CLOSE, kernel, iterations=2)
    
    print("✅ 污渍检测完成")
    
    return stain_mask


def mark_stains_on_original(original_image, stain_mask):
    """
    功能：在原图上标记检测到的污渍区域
    
    参数：
        original_image: 原始彩色图像
        stain_mask: 污渍检测结果（二值图像）
    
    返回：
        marked_image: 标记了污渍的图像
    """
    # 复制原图
    marked_image = original_image.copy()
    
    # 找到污渍的轮廓
    contours, _ = cv2.findContours(
        stain_mask, 
        cv2.RETR_EXTERNAL, 
        cv2.CHAIN_APPROX_SIMPLE
    )
    
    # 在原图上绘制轮廓
    # 用红色标记污渍区域
    cv2.drawContours(marked_image, contours, -1, (0, 0, 255), 2)
    
    # 统计污渍数量
    stain_count = len(contours)
    print(f"   - 检测到 {stain_count} 个可疑污渍区域")
    
    return marked_image, stain_count


def display_images(original, gray, enhanced, binary, adaptive_bin, edges, stains, marked, image_name=""):
    """
    功能：使用 matplotlib 显示原图和所有处理步骤
    
    参数：
        original: 原始彩色图像（BGR 格式）
        gray: 灰度图像
        enhanced: 对比度增强图像
        binary: 固定阈值二值化图像
        adaptive_bin: 自适应阈值二值化图像
        edges: 边缘检测图像
        stains: 污渍检测结果
        marked: 标记了污渍的原图
        image_name: 图像名称（用于标题）
    """
    # 创建一个包含 3x3 子图的画布
    fig, axes = plt.subplots(3, 3, figsize=(15, 15))
    fig.suptitle(f'衣服污渍检测 - 处理流程: {image_name}', fontsize=16, fontweight='bold')
    
    # 第一行：原始处理
    # 1. 原始图像
    axes[0, 0].imshow(cv2.cvtColor(original, cv2.COLOR_BGR2RGB))
    axes[0, 0].set_title('1. 原始图像', fontsize=12)
    axes[0, 0].axis('off')
    
    # 2. 灰度图像
    axes[0, 1].imshow(gray, cmap='gray')
    axes[0, 1].set_title('2. 灰度化', fontsize=12)
    axes[0, 1].axis('off')
    
    # 3. 对比度增强
    axes[0, 2].imshow(enhanced, cmap='gray')
    axes[0, 2].set_title('3. 对比度增强', fontsize=12)
    axes[0, 2].axis('off')
    
    # 第二行：阈值处理
    # 4. 固定阈值二值化
    axes[1, 0].imshow(binary, cmap='gray')
    axes[1, 0].set_title('4. 固定阈值二值化', fontsize=12)
    axes[1, 0].axis('off')
    
    # 5. 自适应阈值二值化
    axes[1, 1].imshow(adaptive_bin, cmap='gray')
    axes[1, 1].set_title('5. 自适应阈值二值化', fontsize=12)
    axes[1, 1].axis('off')
    
    # 6. 边缘检测
    axes[1, 2].imshow(edges, cmap='gray')
    axes[1, 2].set_title('6. Canny边缘检测', fontsize=12)
    axes[1, 2].axis('off')
    
    # 第三行：污渍检测结果
    # 7. 污渍检测掩码
    axes[2, 0].imshow(stains, cmap='gray')
    axes[2, 0].set_title('7. 污渍检测掩码', fontsize=12)
    axes[2, 0].axis('off')
    
    # 8. 标记了污渍的原图
    axes[2, 1].imshow(cv2.cvtColor(marked, cv2.COLOR_BGR2RGB))
    axes[2, 1].set_title('8. 污渍标记结果', fontsize=12, color='red')
    axes[2, 1].axis('off')
    
    # 9. 隐藏最后一个子图
    axes[2, 2].axis('off')
    
    # 调整子图之间的间距
    plt.tight_layout()
    
    # 显示图像
    plt.show()
    
    print("✅ 图像显示完成")


def save_image(image, output_path):
    """
    功能：将处理后的图像保存到指定路径
    
    参数：
        image: 要保存的图像
        output_path: 保存路径
    """
    # 确保输出目录存在
    output_dir = Path(output_path).parent
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存图像
    cv2.imwrite(str(output_path), image)


def save_processing_steps(original, gray, enhanced, binary, adaptive_bin, edges, stains, marked, image_name):
    """
    功能：将所有处理步骤合并保存为一张图片
    
    参数：
        original: 原始彩色图像
        gray: 灰度图像
        enhanced: 对比度增强图像
        binary: 固定阈值二值化图像
        adaptive_bin: 自适应阈值二值化图像
        edges: 边缘检测图像
        stains: 污渍检测结果
        marked: 标记了污渍的原图
        image_name: 图像名称（用于保存文件名）
    """
    # 创建输出目录
    output_dir = Path('output')
    output_dir.mkdir(exist_ok=True)
    
    # 创建画布
    fig, axes = plt.subplots(3, 3, figsize=(15, 15))
    fig.suptitle(f'衣服污渍检测 - 处理流程: {image_name}', fontsize=16, fontweight='bold')
    
    # 显示各个处理步骤
    axes[0, 0].imshow(cv2.cvtColor(original, cv2.COLOR_BGR2RGB))
    axes[0, 0].set_title('1. 原始图像')
    axes[0, 0].axis('off')
    
    axes[0, 1].imshow(gray, cmap='gray')
    axes[0, 1].set_title('2. 灰度化')
    axes[0, 1].axis('off')
    
    axes[0, 2].imshow(enhanced, cmap='gray')
    axes[0, 2].set_title('3. 对比度增强')
    axes[0, 2].axis('off')
    
    axes[1, 0].imshow(binary, cmap='gray')
    axes[1, 0].set_title('4. 固定阈值二值化')
    axes[1, 0].axis('off')
    
    axes[1, 1].imshow(adaptive_bin, cmap='gray')
    axes[1, 1].set_title('5. 自适应阈值二值化')
    axes[1, 1].axis('off')
    
    axes[1, 2].imshow(edges, cmap='gray')
    axes[1, 2].set_title('6. Canny边缘检测')
    axes[1, 2].axis('off')
    
    axes[2, 0].imshow(stains, cmap='gray')
    axes[2, 0].set_title('7. 污渍检测掩码')
    axes[2, 0].axis('off')
    
    axes[2, 1].imshow(cv2.cvtColor(marked, cv2.COLOR_BGR2RGB))
    axes[2, 1].set_title('8. 污渍标记结果', color='red')
    axes[2, 1].axis('off')
    
    axes[2, 2].axis('off')
    
    plt.tight_layout()
    
    # 保存到文件
    output_path = output_dir / f'{image_name}_processing_steps.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"✅ 处理步骤已保存到: {output_path}")


def process_single_image(image_path, show_display=True, use_color_threshold=True, use_improved_hsv=False):
    """
    功能：处理单张图像的完整流程
    
    参数：
        image_path: 图像文件路径
        show_display: 是否显示图像窗口（批量处理时可设为 False）
        use_color_threshold: 是否使用颜色通道阈值法（True）或灰度法（False）
        use_improved_hsv: 是否使用改进的HSV和形态学特征法（减少阴影误判）
    
    返回：
        stain_count: 检测到的污渍数量
    """
    print("\n" + "="*60)
    print(f"开始处理图像: {Path(image_path).name}")
    
    # 确定处理模式
    if use_improved_hsv:
        print(f"处理模式: 改进的HSV和形态学特征法（减少阴影误判）")
    else:
        print(f"处理模式: {'颜色通道阈值法' if use_color_threshold else '灰度法'}")
    
    print("="*60)
    
    # 1. 加载图像
    original_image = load_image(image_path)
    
    # 创建一个彩色图像的副本用于处理
    processed_image = original_image.copy()
    
    # 根据选择的模式进行处理
    if use_improved_hsv:
        # 使用改进的HSV和形态学特征法
        print("✅ 使用改进的HSV和形态学特征法处理")
        
        # 对彩色图像进行降噪
        processed_image = cv2.GaussianBlur(original_image, (5, 5), 0)
        print("✅ 彩色图像降噪完成")
        
        # 使用改进的HSV方法检测污渍
        stain_mask = detect_stains_hsv_improved(processed_image)
        
        # 为了显示和兼容，仍然生成灰度图
        gray_image = convert_to_grayscale(original_image)
        enhanced_image = enhance_contrast(gray_image)
        denoised_image = denoise_image(enhanced_image)
    elif use_color_threshold:
        # 使用颜色通道阈值法
        print("✅ 直接使用彩色图像进行处理")
        
        # 对彩色图像进行降噪
        processed_image = cv2.GaussianBlur(original_image, (5, 5), 0)
        print("✅ 彩色图像降噪完成")
        
        # 使用颜色通道阈值法检测污渍
        stain_mask = detect_stains_color_threshold(processed_image)
        
        # 为了显示和兼容，仍然生成灰度图
        gray_image = convert_to_grayscale(original_image)
        enhanced_image = enhance_contrast(gray_image)
        denoised_image = denoise_image(enhanced_image)
    else:
        # 原有的灰度处理流程
        # 2. 转换为灰度图
        gray_image = convert_to_grayscale(original_image)
        
        # 3. 对比度增强
        enhanced_image = enhance_contrast(gray_image)
        
        # 4. 降噪处理
        denoised_image = denoise_image(enhanced_image)
    
    # 5. 固定阈值二值化
    binary_image = threshold_image(denoised_image, threshold_value=127)
    
    # 6. 自适应阈值二值化
    adaptive_binary = adaptive_threshold(denoised_image)
    
    # 7. 边缘检测
    edges = edge_detection(denoised_image, low_threshold=50, high_threshold=150)
    
    # 如果使用颜色通道阈值法，已经得到了stain_mask
    # 否则使用传统方法
    if not use_color_threshold:
        stain_mask = detect_stains(denoised_image)
    
    # 9. 在原图上标记污渍
    marked_image, stain_count = mark_stains_on_original(original_image, stain_mask)
    
    # 10. 显示图像（可选）
    image_name = Path(image_path).stem
    if show_display:
        display_images(original_image, gray_image, enhanced_image, binary_image, 
                      adaptive_binary, edges, stain_mask, marked_image, image_name)
    
    # 11. 保存处理步骤
    save_processing_steps(original_image, gray_image, enhanced_image, binary_image,
                         adaptive_binary, edges, stain_mask, marked_image, image_name)
    
    # 12. 单独保存关键结果
    output_dir = Path('output')
    save_image(gray_image, output_dir / f'{image_name}_gray.jpg')
    save_image(enhanced_image, output_dir / f'{image_name}_enhanced.jpg')
    save_image(stain_mask, output_dir / f'{image_name}_stain_mask.jpg')
    save_image(marked_image, output_dir / f'{image_name}_marked.jpg')
    
    print("="*60)
    print(f"图像处理完成: {image_name}")
    print(f"检测到 {stain_count} 个可疑污渍区域")
    print("="*60 + "\n")
    
    return stain_count


def batch_process_images(folder_path, max_images=None, show_display=False, use_color_threshold=True, use_improved_hsv=False):
    """
    功能：批量处理文件夹中的所有图像
    
    参数：
        folder_path: 图像文件夹路径
        max_images: 最大处理数量（None 表示处理所有）
        show_display: 是否显示每张图像的处理结果
        use_color_threshold: 是否使用颜色通道阈值法
        use_improved_hsv: 是否使用改进的HSV和形态学特征法（减少阴影误判）
    
    返回：
        results: 处理结果统计
    """
    folder = Path(folder_path)
    
    # 查找所有 .jpg 图像
    image_files = sorted(folder.glob('*.jpg'))
    
    if max_images:
        image_files = image_files[:max_images]
    
    total_images = len(image_files)
    total_stains = 0
    
    print(f"\n📁 开始批量处理 {total_images} 张图像...")
    print(f"📂 文件夹: {folder}")
    
    # 确定使用的方法
    if use_improved_hsv:
        print(f"🔍 使用方法: 改进的HSV和形态学特征法（减少阴影误判）\n")
    else:
        print(f"🔍 使用方法: {'颜色通道阈值法' if use_color_threshold else '灰度法'}\n")
    
    for i, image_path in enumerate(image_files, 1):
        print(f"\n[{i}/{total_images}] 处理进度")
        try:
            stain_count = process_single_image(image_path, show_display=show_display, 
                                             use_color_threshold=use_color_threshold,
                                             use_improved_hsv=use_improved_hsv)
            total_stains += stain_count
        except Exception as e:
            print(f"❌ 处理图像时出错: {e}")
            continue
    
    # 统计结果
    print("\n" + "="*60)
    print("批量处理完成！")
    print("="*60)
    print(f"✅ 总共处理: {total_images} 张图像")
    print(f"🔍 检测到污渍: {total_stains} 个")
    print(f"📊 平均每张图像: {total_stains/total_images:.2f} 个污渍")
    print(f"📁 结果保存在: output/ 文件夹")
    print("="*60 + "\n")
    
    return {
        'total_images': total_images,
        'total_stains': total_stains,
        'average_stains': total_stains / total_images if total_images > 0 else 0
    }


def main():
    """
    主函数：处理 Clothes_Samples 文件夹中的衣服图像
    """
    print("\n" + "👔"*30)
    print("衣服污渍检测系统")
    print("大创团队 - 污渍检测项目")
    print("👔"*30 + "\n")
    
    # 检查数据目录
    clothes_dir = Path('data/Clothes_Samples')
    
    if not clothes_dir.exists():
        print("❌ 错误: data/Clothes_Samples/ 文件夹不存在！")
        print("💡 提示: 请将衣服图片放入 data/Clothes_Samples/ 文件夹")
        return
    
    # 查找所有图像
    image_files = list(clothes_dir.glob('*.jpg'))
    
    if len(image_files) == 0:
        print("❌ 错误: data/Clothes_Samples/ 文件夹中没有找到图像！")
        return
    
    print(f"📁 找到 {len(image_files)} 张衣服图像\n")
    
    # 询问处理模式
    print("请选择处理模式:")
    print("1. 处理单张图像（会显示处理过程）")
    print("2. 批量处理所有图像（不显示，仅保存结果）")
    print("3. 批量处理前 10 张图像（测试模式）")
    
    choice = input("\n请输入选择 (1/2/3) [默认: 3]: ").strip() or "3"
    
    # 询问检测方法
    print("\n请选择污渍检测方法:")
    print("1. 颜色通道阈值法（不使用灰度转换，推荐）")
    print("2. 传统灰度法")
    print("3. 改进的HSV和形态学特征法（减少阴影误判）")
    
    # 询问选择哪种检测方法
    threshold_method = input("\n请输入选择 (1/2/3) [默认: 3]: ").strip() or "3"
    use_color_threshold = threshold_method == "1"
    use_improved_hsv = threshold_method == "3"
    
    if choice == "1":
        # 单张图像处理模式
        print("\n可用的图像:")
        for i, img in enumerate(sorted(image_files)[:10], 1):
            print(f"{i}. {img.name}")
        
        img_num = input("\n请输入要处理的图像编号 [默认: 1]: ").strip() or "1"
        
        try:
            img_index = int(img_num) - 1
            if 0 <= img_index < len(image_files):
                selected_image = sorted(image_files)[img_index]
                process_single_image(selected_image, show_display=True, 
                                  use_color_threshold=use_color_threshold,
                                  use_improved_hsv=use_improved_hsv)
            else:
                print("❌ 无效的图像编号")
        except ValueError:
            print("❌ 请输入有效的数字")
    

    
    if choice == "1":
        # 单张图像处理模式
        print("\n可用的图像:")
        for i, img in enumerate(sorted(image_files)[:10], 1):
            print(f"{i}. {img.name}")
        
        img_num = input("\n请输入要处理的图像编号 [默认: 1]: ").strip() or "1"
        
        try:
            img_index = int(img_num) - 1
            if 0 <= img_index < len(image_files):
                selected_image = sorted(image_files)[img_index]
                process_single_image(selected_image, show_display=True, 
                                  use_color_threshold=use_color_threshold,
                                  use_improved_hsv=use_improved_hsv)
            else:
                print("❌ 无效的图像编号")
        except ValueError:
            print("❌ 请输入有效的数字")
    
    elif choice == "2":
        # 批量处理所有图像
        confirm = input(f"\n将处理所有 {len(image_files)} 张图像，是否继续? (y/n) [y]: ").strip().lower() or "y"
        if confirm == 'y':
            batch_process_images(clothes_dir, max_images=None, show_display=False, 
                               use_color_threshold=use_color_threshold,
                               use_improved_hsv=use_improved_hsv)
        else:
            print("已取消处理")
    
    else:  # choice == "3" 或其他
        # 批量处理前 10 张（测试模式）
        print("\n测试模式: 处理前 10 张图像...")
        batch_process_images(clothes_dir, max_images=10, show_display=False, 
                           use_color_threshold=use_color_threshold,
                           use_improved_hsv=use_improved_hsv)
    
    print("\n" + "🎉"*30)
    print("处理完成！")
    print("请查看 output/ 文件夹获取处理结果")
    # 显示本次使用的检测方法
    if use_improved_hsv:
        print(f"本次使用的检测方法: 改进的HSV和形态学特征法（减少阴影误判）")
    else:
        print(f"本次使用的检测方法: {'颜色通道阈值法' if use_color_threshold else '传统灰度法'}")
    print("🎉"*30 + "\n")


if __name__ == "__main__":
    # 运行主程序
    main()
