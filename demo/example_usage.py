#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF转JSON工具使用示例
"""

import os
from demo.pdf_to_json_converter import PDFToJSONConverter

def example_basic_usage():
    """基本使用示例"""
    print("=== 基本使用示例 ===")
    
    # 假设有一个PDF文件
    pdf_path = "example_document.pdf"
    output_path = "output_document.json"
    
    # 创建转换器 (大纲模式)
    converter = PDFToJSONConverter(outline_flag=True, cut_depth=3)
    
    try:
        # 执行转换
        result = converter.convert_to_json(pdf_path, output_path)
        
        print(f"转换成功!")
        print(f"提取了 {result['document_info']['total_chunks']} 个文档块")
        
    except FileNotFoundError:
        print(f"示例PDF文件不存在: {pdf_path}")
    except Exception as e:
        print(f"转换失败: {e}")

def example_page_mode():
    """页面模式示例"""
    print("\n=== 页面模式示例 ===")
    
    pdf_path = "example_document.pdf"
    output_path = "output_pages.json"
    
    # 创建转换器 (页面模式)
    converter = PDFToJSONConverter(outline_flag=False)
    
    try:
        result = converter.convert_to_json(pdf_path, output_path)
        print(f"页面模式转换成功!")
        
    except FileNotFoundError:
        print(f"示例PDF文件不存在: {pdf_path}")
    except Exception as e:
        print(f"转换失败: {e}")

def example_custom_processing():
    """自定义处理示例"""
    print("\n=== 自定义处理示例 ===")
    
    pdf_path = "example_document.pdf"
    
    try:
        # 创建转换器
        converter = PDFToJSONConverter(outline_flag=True, cut_depth=2)
        
        # 只获取文档块，不保存文件
        chunks = converter.convert_pdf_to_chunks(pdf_path)
        
        print(f"提取了 {len(chunks)} 个文档块:")
        for i, chunk in enumerate(chunks[:3]):  # 只显示前3个
            print(f"  块 {i+1}: {chunk.name}")
            print(f"    内容长度: {len(chunk.content)} 字符")
            print(f"    元数据: {chunk.metadata}")
        
        # 自定义过滤和处理
        long_chunks = [chunk for chunk in chunks if len(chunk.content) > 500]
        print(f"\n长内容块 (>500字符): {len(long_chunks)} 个")
        
    except FileNotFoundError:
        print(f"示例PDF文件不存在: {pdf_path}")
    except Exception as e:
        print(f"处理失败: {e}")

def create_sample_json_structure():
    """展示输出JSON结构"""
    print("\n=== 输出JSON结构示例 ===")
    
    sample_json = {
        "document_info": {
            "source_file": "example_document.pdf",
            "basename": "example_document",
            "total_chunks": 5,
            "extraction_mode": "outline",
            "created_at": "2024-01-01T12:00:00"
        },
        "chunks": [
            {
                "id": "hash_id_1",
                "name": "example_document_第一章 概述",
                "content": "这里是第一章的内容...",
                "metadata": {
                    "source": "example_document.pdf",
                    "title": "第一章 概述",
                    "level": 0,
                    "extraction_mode": "outline",
                    "start_pos": 0,
                    "end_pos": 1500,
                    "total_pages": 10
                }
            },
            {
                "id": "hash_id_2", 
                "name": "example_document_1.1 背景",
                "content": "这里是1.1节的内容...",
                "metadata": {
                    "source": "example_document.pdf",
                    "title": "1.1 背景",
                    "level": 1,
                    "extraction_mode": "outline",
                    "start_pos": 1500,
                    "end_pos": 2800,
                    "total_pages": 10
                }
            }
        ]
    }
    
    import json
    print("输出JSON结构示例:")
    print(json.dumps(sample_json, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    # 运行示例
    example_basic_usage()
    example_page_mode() 
    example_custom_processing()
    create_sample_json_structure()
    
    print("\n=== 命令行使用方法 ===")
    print("基本用法:")
    print("  python pdf_to_json_converter.py input.pdf output.json")
    print("\n高级用法:")
    print("  python pdf_to_json_converter.py input.pdf output.json --mode outline --cut_depth 3")
    print("  python pdf_to_json_converter.py input.pdf output.json --mode page")
    print("  python pdf_to_json_converter.py input.pdf output.json --no-pretty") 