#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF to JSON Converter Tool
基于KAG项目的PDF Reader实现的PDF转JSON转换工具

使用方法:
    python pdf_to_json_converter.py input.pdf output.json
    或
    python pdf_to_json_converter.py input.pdf output.json --mode outline --cut_depth 3
"""

import os
import re
import json
import argparse
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict

# PDF处理库
import PyPDF2
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextContainer, LTPage
from pdfminer.pdfparser import PDFParser
from pdfminer.pdfdocument import PDFDocument

@dataclass
class ChunkData:
    """文档块数据结构"""
    id: str
    name: str
    content: str
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class PDFToJSONConverter:
    """PDF转JSON转换器"""
    
    def __init__(self, cut_depth: int = 3, outline_flag: bool = True):
        """
        初始化转换器
        
        Args:
            cut_depth: 大纲切分深度
            outline_flag: 是否启用大纲提取
        """
        self.cut_depth = cut_depth
        self.outline_flag = outline_flag
        self.pdf_reader = None
        self.level_outlines = []
        self.fd = None
    
    def generate_hash_id(self, text: str) -> str:
        """生成哈希ID"""
        return hashlib.md5(text.encode('utf-8')).hexdigest()
    
    def _get_full_outlines(self) -> List[Tuple]:
        """提取PDF大纲信息"""
        if not hasattr(self.pdf_reader, 'outline') or not self.pdf_reader.outline:
            return []
            
        outlines = self.pdf_reader.outline
        level_outlines = []

        def _extract_outline_page_numbers(outlines, level=0):
            for outline in outlines:
                if isinstance(outline, list):
                    _extract_outline_page_numbers(outline, level + 1)
                else:
                    title = outline.title
                    page_number = self.pdf_reader.get_destination_page_number(outline)
                    level_outlines.append((title, level, page_number, 0))

        _extract_outline_page_numbers(outlines)
        
        # 计算每个大纲的结束页码
        for idx, outline in enumerate(level_outlines):
            level_outlines[idx] = (
                outline[0],
                outline[1], 
                outline[2],
                level_outlines[idx + 1][2] if idx + 1 < len(level_outlines) else -1,
            )
        return level_outlines

    def normalize_text(self, text: str) -> str:
        """标准化文本中的特殊字符"""
        text = text.replace("—", "一")
        text = re.sub(r"［", "[", text)
        text = re.sub(r"］", "]", text)
        text = re.sub(r"（", "(", text)
        text = re.sub(r"）", ")", text)
        return text

    def fuzzy_search(self, pattern: str, text: str, threshold: float = 0.90) -> int:
        """模糊搜索"""
        from difflib import SequenceMatcher
        
        pattern_len = len(pattern)
        for i in range(len(text) - pattern_len + 1):
            substring = text[i:i + pattern_len]
            similarity = SequenceMatcher(None, pattern, substring).ratio()
            if similarity >= threshold:
                return i
        return -1

    def extract_content_from_outline(self, page_contents: List[str], level_outlines: List[Tuple]) -> List[Tuple]:
        """基于大纲提取内容"""
        total_content = "".join(page_contents)
        
        def get_content_start(outline, page_contents):
            page_start = outline[2]
            page_end = outline[3]
            
            previous_pages_length = sum(len(content) for content in page_contents[:page_start])
            
            find_content = "".join(
                page_contents[page_start:page_end + 1 if page_end != -1 else None]
            )
            
            # 标准化标题
            outline = (self.normalize_text(outline[0]), outline[1], outline[2], outline[3])
            
            # 先尝试使用原始标题进行模糊匹配
            title_with_spaces = outline[0].strip()
            fuzzy_match_pos = self.fuzzy_search(title_with_spaces, find_content)
            if fuzzy_match_pos != -1:
                return previous_pages_length + fuzzy_match_pos
            
            # 如果没找到，尝试使用去除所有空格的标题
            title_no_spaces = title_with_spaces.replace(" ", "")
            find_content_no_spaces = find_content.replace(" ", "")
            fuzzy_match_pos = self.fuzzy_search(title_no_spaces, find_content_no_spaces)
            
            if fuzzy_match_pos != -1:
                # 计算原始文本中的实际位置
                original_pos = 0
                no_spaces_pos = 0
                while no_spaces_pos < fuzzy_match_pos:
                    if find_content[original_pos] != " ":
                        no_spaces_pos += 1
                    original_pos += 1
                return previous_pages_length + original_pos
            
            return -1
        
        final_content = []
        for idx, outline in enumerate(level_outlines):
            start = get_content_start(outline, page_contents)
            next_start = (
                get_content_start(level_outlines[idx + 1], page_contents)
                if idx + 1 < len(level_outlines)
                else -1
            )
            
            if start >= 0 and next_start >= 0:
                content = total_content[start:next_start]
                final_content.append((outline[0], outline[1], start, next_start, content))
            elif start >= 0 and next_start < 0 and idx + 1 == len(level_outlines):
                content = total_content[start:]
                final_content.append((outline[0], outline[1], start, -1, content))
                
        return final_content

    def convert_pdf_to_chunks(self, pdf_path: str) -> List[ChunkData]:
        """将PDF转换为文档块"""
        if not pdf_path.endswith(".pdf"):
            raise ValueError(f"请提供PDF文件，得到的是: {pdf_path}")
        
        if not os.path.isfile(pdf_path):
            raise FileNotFoundError(f"文件不存在: {pdf_path}")
        
        chunks = []
        basename = os.path.splitext(os.path.basename(pdf_path))[0]
        
        try:
            self.fd = open(pdf_path, "rb")
            self.pdf_reader = PyPDF2.PdfReader(self.fd)
            self.level_outlines = self._get_full_outlines()
            self.parser = PDFParser(self.fd)
            self.document = PDFDocument(self.parser)
            
            # 检查是否有大纲
            try:
                outlines = self.document.get_outlines()
                has_outlines = True
            except Exception:
                has_outlines = False
                self.outline_flag = False
            
            if not self.outline_flag or not has_outlines:
                # 无大纲模式：按页面分割
                chunks = self._extract_by_pages(pdf_path, basename)
            else:
                # 有大纲模式：按大纲分割
                chunks = self._extract_by_outline(pdf_path, basename)
                
        except Exception as e:
            raise RuntimeError(f"处理PDF文件时出错: {e}")
        finally:
            if self.fd:
                self.fd.close()
        
        return chunks
    
    def _extract_by_pages(self, pdf_path: str, basename: str) -> List[ChunkData]:
        """按页面提取内容"""
        chunks = []
        
        with open(pdf_path, "rb") as file:
            for idx, page_layout in enumerate(extract_pages(file)):
                content = ""
                for element in page_layout:
                    if hasattr(element, "get_text"):
                        content += element.get_text()
                
                if content.strip():  # 跳过空页面
                    chunk = ChunkData(
                        id=self.generate_hash_id(f"{basename}#{idx}"),
                        name=f"{basename}_page_{idx+1}",
                        content=content.strip(),
                        metadata={
                            "source": pdf_path,
                            "page": idx + 1,
                            "extraction_mode": "page",
                            "total_pages": len(self.pdf_reader.pages)
                        }
                    )
                    chunks.append(chunk)
        
        return chunks
    
    def _extract_by_outline(self, pdf_path: str, basename: str) -> List[ChunkData]:
        """按大纲提取内容"""
        chunks = []
        page_contents = []
        
        # 提取所有页面内容
        with open(pdf_path, "rb") as file:
            for idx, page_layout in enumerate(extract_pages(file)):
                content = ""
                for element in page_layout:
                    if hasattr(element, "get_text"):
                        content += element.get_text()
                content = content.replace("\n", "")
                page_contents.append(content)
        
        # 清理页面内容
        page_contents = [re.sub(r"\s+", "", content) for content in page_contents]
        page_contents = [re.sub(r"[\s\u200b\u200c\u200d\ufeff]+", "", content) for content in page_contents]
        page_contents = ["".join(content.split()) for content in page_contents]
        
        # 基于大纲提取内容
        final_content = self.extract_content_from_outline(page_contents, self.level_outlines)
        
        for title, level, start, end, content in final_content:
            if content.strip():
                chunk = ChunkData(
                    id=self.generate_hash_id(f"{basename}#{title}"),
                    name=f"{basename}_{title}",
                    content=content.strip(),
                    metadata={
                        "source": pdf_path,
                        "title": title,
                        "level": level,
                        "extraction_mode": "outline",
                        "start_pos": start,
                        "end_pos": end if end != -1 else None,
                        "total_pages": len(self.pdf_reader.pages)
                    }
                )
                chunks.append(chunk)
        
        return chunks
    
    def convert_to_json(self, pdf_path: str, output_path: str, 
                       pretty_print: bool = True) -> Dict[str, Any]:
        """
        将PDF转换为JSON格式
        
        Args:
            pdf_path: PDF文件路径
            output_path: 输出JSON文件路径
            pretty_print: 是否格式化输出
            
        Returns:
            转换后的JSON数据
        """
        print(f"正在处理PDF文件: {pdf_path}")
        
        # 转换为文档块
        chunks = self.convert_pdf_to_chunks(pdf_path)
        
        # 构建JSON结构
        json_data = {
            "document_info": {
                "source_file": pdf_path,
                "basename": os.path.splitext(os.path.basename(pdf_path))[0],
                "total_chunks": len(chunks),
                "extraction_mode": "outline" if self.outline_flag else "page",
                "created_at": __import__('datetime').datetime.now().isoformat()
            },
            "chunks": [chunk.to_dict() for chunk in chunks]
        }
        
        # 保存JSON文件
        with open(output_path, 'w', encoding='utf-8') as f:
            if pretty_print:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            else:
                json.dump(json_data, f, ensure_ascii=False)
        
        print(f"转换完成! 共提取 {len(chunks)} 个文档块")
        print(f"JSON文件已保存至: {output_path}")
        
        return json_data

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='PDF转JSON转换工具')
    parser.add_argument('input_pdf', help='输入PDF文件路径')
    parser.add_argument('output_json', help='输出JSON文件路径')
    parser.add_argument('--mode', choices=['page', 'outline'], default='outline',
                       help='提取模式: page(按页面) 或 outline(按大纲)')
    parser.add_argument('--cut_depth', type=int, default=3,
                       help='大纲切分深度 (默认: 3)')
    parser.add_argument('--no-pretty', action='store_true',
                       help='不格式化JSON输出')
    
    args = parser.parse_args()
    
    # 检查输入文件
    if not os.path.exists(args.input_pdf):
        print(f"错误: 输入文件不存在 - {args.input_pdf}")
        return 1
    
    # 创建输出目录
    output_dir = os.path.dirname(args.output_json)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    try:
        # 创建转换器
        converter = PDFToJSONConverter(
            cut_depth=args.cut_depth,
            outline_flag=(args.mode == 'outline')
        )
        
        # 执行转换
        result = converter.convert_to_json(
            args.input_pdf,
            args.output_json,
            pretty_print=not args.no_pretty
        )
        
        # 显示统计信息
        print(f"\n转换统计:")
        print(f"- 提取模式: {result['document_info']['extraction_mode']}")
        print(f"- 文档块数: {result['document_info']['total_chunks']}")
        print(f"- 源文件: {result['document_info']['source_file']}")
        
        return 0
        
    except Exception as e:
        print(f"错误: {e}")
        return 1

if __name__ == "__main__":
    exit(main()) 