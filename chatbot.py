from flask import Flask, request, jsonify, render_template
import requests
import json
import os
from pdf import parse_pdf_file

app = Flask(__name__)

# 올라마 API 설정
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "gpt-oss:20b"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    data = request.get_json()
    user_message = data.get('message', '')
    
    try:
        # 올라마 API 요청
        payload = {
            "model": MODEL_NAME,
            "prompt": user_message,
            "stream": False
        }
        
        response = requests.post(OLLAMA_URL, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result.get('response', '응답을 받을 수 없습니다.')
        else:
            ai_response = f"올라마 서버 오류: {response.status_code}"
            
    except requests.exceptions.ConnectionError:
        ai_response = "올라마 서버에 연결할 수 없습니다. 올라마가 실행 중인지 확인해주세요."
    except Exception as e:
        ai_response = f"오류가 발생했습니다: {str(e)}"
    
    return jsonify({'response': ai_response})

@app.route('/parse-pdf', methods=['POST'])
def parse_pdf():
    try:
        # 파일 업로드 확인
        if 'pdf_file' not in request.files:
            return jsonify({'error': 'PDF 파일이 업로드되지 않았습니다.'}), 400
        
        file = request.files['pdf_file']
        
        if file.filename == '':
            return jsonify({'error': '파일이 선택되지 않았습니다.'}), 400
        
        # PDF 파일인지 확인
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({'error': 'PDF 파일만 업로드할 수 있습니다.'}), 400
        
        # 파싱 방법 가져오기
        method = request.form.get('method', 'auto')
        
        # PDF 파일 파싱
        result = parse_pdf_file(file, method)
        
        return jsonify(result)
        
    except ImportError as e:
        error_msg = "PDF 파싱에 필요한 라이브러리가 설치되지 않았습니다."
        missing_libs = []
        
        if "PyPDF2" in str(e):
            missing_libs.append("PyPDF2")
        if "pdfplumber" in str(e):
            missing_libs.append("pdfplumber")
        if "fitz" in str(e):
            missing_libs.append("PyMuPDF")
        
        if missing_libs:
            error_msg += f" 다음 라이브러리를 설치해주세요: {', '.join(missing_libs)}"
            error_msg += "\n\n설치 명령어:"
            for lib in missing_libs:
                if lib == "PyMuPDF":
                    error_msg += f"\npip install {lib}"
                else:
                    error_msg += f"\npip install {lib}"
        
        return jsonify({
            'text_extraction': {
                'success': False,
                'text': '',
                'method': method,
                'error': error_msg
            },
            'pdf_info': {'error': 'PDF 정보를 가져올 수 없습니다.'},
            'total_characters': 0,
            'word_count': 0
        }), 500
        
    except Exception as e:
        return jsonify({
            'text_extraction': {
                'success': False,
                'text': '',
                'method': method,
                'error': f'PDF 파싱 중 오류가 발생했습니다: {str(e)}'
            },
            'pdf_info': {'error': 'PDF 정보를 가져올 수 없습니다.'},
            'total_characters': 0,
            'word_count': 0
        }), 500

if __name__ == '__main__':
    app.run(debug=True)