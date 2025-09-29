# TestIpInfo/ip_lookup_api.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import sys
import os

# 将上级目录加入 sys.path，保证能导入 tools.ip_lookup
THIS_DIR = os.path.dirname(__file__)
sys.path.append(os.path.join(THIS_DIR, "tools"))

from ip_lookup import full_ip_lookup  # 导入你的查询函数

app = Flask(__name__)
CORS(app)  # 支持跨域请求

@app.route("/api/ip_lookup", methods=["GET"])
def ip_lookup_endpoint():
    ip = request.args.get("ip")
    if not ip:
        return jsonify({"error": "请提供 IP 参数"}), 400
    try:
        result = full_ip_lookup(ip)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
    
#cd /Users/sherry/Codes/Scientific_research_training-master/TestIpInfo    
#source venv/bin/activate 进入虚拟环境
#python ip_lookup_api.py