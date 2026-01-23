from flask import Flask, render_template, request, jsonify, send_file
from pathlib import Path
import os
import threading

from main import DocumentProcessor
import database as db

app = Flask(__name__)

# 存储处理状态
processing_status = {
    "is_processing": False,
    "message": "",
    "excel_path": None,
    "review_path": None,
    "error": None,
    "results": []  # 存储结果用于预览
}

@app.route('/')
def index():
    """返回前端页面"""
    return render_template('index.html')

@app.route('/api/process', methods=['POST'])
def process_folder():
    """处理文件夹"""
    global processing_status

    if processing_status["is_processing"]:
        return jsonify({"error": "正在处理中，请稍候"}), 400

    data = request.get_json()
    folder_path = data.get('folder_path', '').strip()

    if not folder_path:
        return jsonify({"error": "请输入文件夹路径"}), 400

    if not os.path.isdir(folder_path):
        return jsonify({"error": "文件夹路径不存在"}), 400

    # 重置状态
    processing_status = {
        "is_processing": True,
        "message": "开始处理...",
        "excel_path": None,
        "review_path": None,
        "error": None,
        "results": []
    }

    # 在后台线程中处理
    thread = threading.Thread(target=run_processing, args=(folder_path,))
    thread.start()

    return jsonify({"message": "处理已开始"})

def run_processing(folder_path):
    """后台处理函数"""
    global processing_status

    try:
        processing_status["message"] = "正在处理文件..."

        processor = DocumentProcessor()
        result = processor.process_folder(folder_path)

        # 获取生成的文件路径
        results = result["results"]
        processing_status["excel_path"] = result["excel_path"]
        processing_status["review_path"] = result["review_path"]
        processing_status["results"] = results  # 存储结果用于预览

        # 统计结果
        total = len(results)
        passed = sum(1 for r in results if r.get('status') == '验证通过')
        review = sum(1 for r in results if r.get('status') == '需复核')
        failed = sum(1 for r in results if r.get('status') == '提取失败')

        # 保存到数据库
        db.save_batch(folder_path, results, processing_status["excel_path"])

        processing_status["message"] = f"处理完成！总计{total}份，通过{passed}份，需复核{review}份，失败{failed}份"
        processing_status["is_processing"] = False

    except Exception as e:
        processing_status["error"] = str(e)
        processing_status["message"] = f"处理出错: {str(e)}"
        processing_status["is_processing"] = False

@app.route('/api/status')
def get_status():
    """获取处理状态"""
    return jsonify(processing_status)

@app.route('/api/download/<file_type>')
def download_file(file_type):
    """下载文件"""
    if file_type == 'excel':
        file_path = processing_status.get("excel_path")
    elif file_type == 'review':
        file_path = processing_status.get("review_path")
    else:
        return jsonify({"error": "无效的文件类型"}), 400

    if not file_path or not os.path.exists(file_path):
        return jsonify({"error": "文件不存在"}), 404

    return send_file(
        file_path,
        as_attachment=True,
        download_name=os.path.basename(file_path)
    )


@app.route('/api/history')
def get_history():
    """获取历史处理列表"""
    limit = request.args.get('limit', 50, type=int)
    offset = request.args.get('offset', 0, type=int)
    history = db.get_history(limit, offset)
    return jsonify(history)


@app.route('/api/history/<int:batch_id>')
def get_batch_detail(batch_id):
    """获取批次详情"""
    detail = db.get_batch_detail(batch_id)
    if not detail:
        return jsonify({"error": "批次不存在"}), 404
    return jsonify(detail)


@app.route('/api/history/<int:batch_id>/download')
def download_history_excel(batch_id):
    """下载历史批次的Excel文件"""
    detail = db.get_batch_detail(batch_id)
    if not detail:
        return jsonify({"error": "批次不存在"}), 404

    excel_path = detail.get('excel_path')
    if not excel_path or not os.path.exists(excel_path):
        return jsonify({"error": "Excel文件不存在"}), 404

    return send_file(
        excel_path,
        as_attachment=True,
        download_name=os.path.basename(excel_path)
    )


@app.route('/api/browse')
def browse_folder():
    """浏览文件夹"""
    path = request.args.get('path', '')

    # 默认显示常用位置
    if not path:
        drives = []
        # Windows 盘符
        for letter in 'CDEFGH':
            drive = f'{letter}:\\'
            if os.path.exists(drive):
                drives.append({'name': drive, 'path': drive, 'type': 'drive'})
        # 添加桌面
        desktop = os.path.join(os.path.expanduser('~'), 'Desktop')
        if os.path.exists(desktop):
            drives.insert(0, {'name': '桌面', 'path': desktop, 'type': 'folder'})
        return jsonify({'folders': drives, 'current': ''})

    if not os.path.isdir(path):
        return jsonify({'error': '路径不存在'}), 400

    folders = []
    try:
        for item in os.listdir(path):
            item_path = os.path.join(path, item)
            if os.path.isdir(item_path):
                folders.append({'name': item, 'path': item_path, 'type': 'folder'})
        folders.sort(key=lambda x: x['name'].lower())
    except PermissionError:
        return jsonify({'error': '无权限访问'}), 403

    return jsonify({'folders': folders, 'current': path})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
