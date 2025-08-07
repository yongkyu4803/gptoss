import PyPDF2
import pdfplumber
import fitz  # PyMuPDF
from typing import Dict, Any
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PDFParser:
    """PDF 파일을 파싱하여 텍스트를 추출하는 클래스"""
    
    def __init__(self):
        self.supported_methods = ['pdfplumber', 'pymupdf', 'pypdf2']
    
    def extract_text_with_pdfplumber(self, pdf_file) -> str:
        """pdfplumber를 사용한 텍스트 추출"""
        try:
            text = ""
            with pdfplumber.open(pdf_file) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n\n"
            return text.strip()
        except Exception as e:
            logger.error(f"pdfplumber 오류: {str(e)}")
            return ""
    
    def extract_text_with_pymupdf(self, pdf_file) -> str:
        """PyMuPDF를 사용한 텍스트 추출"""
        try:
            text = ""
            # 파일 객체인지 확인하고 처리
            if hasattr(pdf_file, 'read'):
                pdf_bytes = pdf_file.read()
                pdf_file.seek(0)  # 파일 포인터 리셋
                doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            else:
                doc = fitz.open(pdf_file)
            
            for page_num in range(doc.page_count):
                page = doc[page_num]
                page_text = page.get_text()
                if page_text:
                    text += page_text + "\n\n"
            
            doc.close()
            return text.strip()
        except Exception as e:
            logger.error(f"PyMuPDF 오류: {str(e)}")
            return ""
    
    def extract_text_with_pypdf2(self, pdf_file) -> str:
        """PyPDF2를 사용한 텍스트 추출"""
        try:
            text = ""
            # 파일 객체인지 확인하고 처리
            if hasattr(pdf_file, 'read'):
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                pdf_file.seek(0)  # 파일 포인터 리셋
            else:
                with open(pdf_file, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
            
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n\n"
            
            return text.strip()
        except Exception as e:
            logger.error(f"PyPDF2 오류: {str(e)}")
            return ""
    
    def extract_text(self, pdf_file, method: str = 'auto') -> Dict[str, Any]:
        """
        PDF에서 텍스트를 추출합니다.
        
        Args:
            pdf_file: PDF 파일 객체 또는 파일 경로
            method: 추출 방법 ('auto', 'pdfplumber', 'pymupdf', 'pypdf2')
        
        Returns:
            Dict: {'success': bool, 'text': str, 'method': str, 'error': str}
        """
        result = {
            'success': False,
            'text': '',
            'method': '',
            'error': ''
        }
        
        # auto 모드인 경우 우선순위에 따라 시도
        if method == 'auto':
            methods_to_try = self.supported_methods
        else:
            methods_to_try = [method] if method in self.supported_methods else ['pdfplumber']
        
        for try_method in methods_to_try:
            try:
                logger.info(f"{try_method} 방법으로 PDF 텍스트 추출 시도")
                
                if try_method == 'pdfplumber':
                    text = self.extract_text_with_pdfplumber(pdf_file)
                elif try_method == 'pymupdf':
                    text = self.extract_text_with_pymupdf(pdf_file)
                elif try_method == 'pypdf2':
                    text = self.extract_text_with_pypdf2(pdf_file)
                else:
                    continue
                
                if text and len(text.strip()) > 0:
                    result.update({
                        'success': True,
                        'text': text,
                        'method': try_method,
                        'error': ''
                    })
                    logger.info(f"{try_method} 방법으로 텍스트 추출 성공")
                    break
                else:
                    logger.warning(f"{try_method} 방법으로 텍스트를 추출했지만 내용이 비어있음")
                    
            except Exception as e:
                logger.error(f"{try_method} 방법 실패: {str(e)}")
                result['error'] = str(e)
                continue
        
        if not result['success']:
            result['error'] = "모든 PDF 파싱 방법이 실패했습니다."
            logger.error("PDF 텍스트 추출 실패")
        
        return result
    
    def get_pdf_info(self, pdf_file) -> Dict[str, Any]:
        """PDF 파일의 기본 정보를 추출합니다."""
        try:
            # 파일 객체인지 확인하고 처리
            if hasattr(pdf_file, 'read'):
                pdf_bytes = pdf_file.read()
                pdf_file.seek(0)  # 파일 포인터 리셋
                doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            else:
                doc = fitz.open(pdf_file)
            
            info = {
                'page_count': doc.page_count,
                'title': doc.metadata.get('title', ''),
                'author': doc.metadata.get('author', ''),
                'subject': doc.metadata.get('subject', ''),
                'creator': doc.metadata.get('creator', ''),
                'producer': doc.metadata.get('producer', ''),
                'creation_date': doc.metadata.get('creationDate', ''),
                'modification_date': doc.metadata.get('modDate', '')
            }
            
            doc.close()
            return info
            
        except Exception as e:
            logger.error(f"PDF 정보 추출 오류: {str(e)}")
            return {'error': str(e)}


def parse_pdf_file(pdf_file, method: str = 'auto') -> Dict[str, Any]:
    """
    PDF 파일을 파싱하여 텍스트와 메타데이터를 추출하는 편의 함수
    
    Args:
        pdf_file: PDF 파일 객체 또는 파일 경로
        method: 추출 방법
    
    Returns:
        Dict: 파싱 결과
    """
    parser = PDFParser()
    
    # 텍스트 추출
    text_result = parser.extract_text(pdf_file, method)
    
    # PDF 정보 추출
    pdf_info = parser.get_pdf_info(pdf_file)
    
    # 결과 합치기
    result = {
        'text_extraction': text_result,
        'pdf_info': pdf_info,
        'total_characters': len(text_result.get('text', '')),
        'word_count': len(text_result.get('text', '').split()) if text_result.get('text') else 0
    }
    
    return result


# 테스트 코드
if __name__ == "__main__":
    print("PDF Parser가 준비되었습니다.")
    print("지원하는 라이브러리: PyPDF2, pdfplumber, PyMuPDF")