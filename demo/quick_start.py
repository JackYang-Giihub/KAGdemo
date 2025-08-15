#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF转JSON工具快速开始脚本
"""

import os
import sys
from pdf_to_json_converter import PDFToJSONConverter

def main():
    print("=== PDF转JSON工具快速开始 ===\n")
    
    # 检查命令行参数
    if len(sys.argv) < 2:
        print("使用方法:")
        print("  python quick_start.py <PDF文件路径>")
        print("\n示例:")
        print("  python quick_start.py example.pdf")
        print("  python quick_start.py C:\\Users\\Documents\\report.pdf")
        return
    
    pdf_path = sys.argv[1]
    
    # 检查文件是否存在
    if not os.path.exists(pdf_path):
        print(f"❌ 错误: PDF文件不存在 - {pdf_path}")
        return
    
    # 生成输出文件名
    basename = os.path.splitext(os.path.basename(pdf_path))[0]
    output_path = f"{basename}_converted.json"
    
    print(f"📄 输入PDF: {pdf_path}")
    print(f"📝 输出JSON: {output_path}")
    print()
    
    try:
        # 方法1: 大纲模式（推荐）
        print("🔍 尝试大纲模式...")
        converter = PDFToJSONConverter(outline_flag=True, cut_depth=3)
        result = converter.convert_to_json(pdf_path, output_path)
        
        print("✅ 转换成功!")
        print(f"📊 提取模式: {result['document_info']['extraction_mode']}")
        print(f"📋 文档块数: {result['document_info']['total_chunks']}")
        
        # 显示前几个文档块的信息
        chunks = result['chunks'][:3]  # 显示前3个
        print(f"\n📋 文档块预览 (前{min(3, len(result['chunks']))}个):")
        for i, chunk in enumerate(chunks, 1):
            print(f"  {i}. 标题: {chunk['name']}")
            print(f"     内容长度: {len(chunk['content'])} 字符")
            if 'title' in chunk['metadata']:
                print(f"     章节: {chunk['metadata']['title']}")
            print(f"     预览: {chunk['content'][:100]}...")
            print()
        
    except Exception as e:
        print(f"❌ 大纲模式失败: {e}")
        print("🔄 尝试页面模式...")
        
        try:
            # 方法2: 页面模式（备选）
            converter = PDFToJSONConverter(outline_flag=False)
            result = converter.convert_to_json(pdf_path, f"{basename}_pages.json")
            
            print("✅ 页面模式转换成功!")
            print(f"📋 页面数: {result['document_info']['total_chunks']}")
            
        except Exception as e2:
            print(f"❌ 页面模式也失败: {e2}")
            return
    
    print(f"\n🎉 转换完成! JSON文件已保存到: {os.path.abspath(output_path)}")
    print("\n💡 提示:")
    print("- 大纲模式: 按PDF书签/目录结构分割，适合结构化文档")
    print("- 页面模式: 按页面分割，适合扫描文档或无目录的PDF")
    print("- 可以直接用于KAG知识库构建")

if __name__ == "__main__":
    main() 