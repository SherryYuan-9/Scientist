# TestIpInfo/tools/ip_lookup.py
import os
import glob
import socket
import json
from ipwhois import IPWhois
import geoip2.database
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error
from typing import Optional

load_dotenv()  # 会从项目根或运行目录读取 .env

# 自动定位 TestIpInfo-data 目录（从此文件位置往上两级到 project root，然后找 sibling）
THIS_DIR = os.path.dirname(__file__)
PROJECT_ROOT = os.path.abspath(os.path.join(THIS_DIR, "..", ".."))  # e.g. Scientific_research_training-master
DATA_DIR = os.path.join(PROJECT_ROOT, "TestIpInfo-data")

def _find_file(patterns):
    """在 DATA_DIR 下搜索第一个匹配的文件（支持多个备选名）"""
    if not os.path.isdir(DATA_DIR):
        return None
    for p in patterns:
        matches = glob.glob(os.path.join(DATA_DIR, p))
        if matches:
            return matches[0]
    return None

CITY_DB = _find_file(["GeoLite2-City.mmdb", "GeoLite2-City*.mmdb"])
ASN_DB = _find_file(["GeoLite2-ASN.mmdb", "GeoLite2-ASN*.mmdb"])

_city_reader = None
_asn_reader = None

def get_city_reader():
    global _city_reader
    if _city_reader is None and CITY_DB:
        _city_reader = geoip2.database.Reader(CITY_DB)
    return _city_reader

def get_asn_reader():
    global _asn_reader
    if _asn_reader is None and ASN_DB:
        _asn_reader = geoip2.database.Reader(ASN_DB)
    return _asn_reader

def reverse_dns(ip: str) -> Optional[str]:
    try:
        name, _, _ = socket.gethostbyaddr(ip)
        return name
    except Exception:
        return None

def lookup_geoip(ip: str):
    reader = get_city_reader()
    if not reader:
        return None
    try:
        r = reader.city(ip)
        return {
            "country": r.country.name,
            "country_iso": r.country.iso_code,
            "subdivision": r.subdivisions.most_specific.name,
            "city": r.city.name,
            "latitude": r.location.latitude,
            "longitude": r.location.longitude,
        }
    except Exception as e:
        return {"error": str(e)}

def lookup_asn(ip: str):
    reader = get_asn_reader()
    if not reader:
        return None
    try:
        r = reader.asn(ip)
        return {
            "asn": r.autonomous_system_number,
            "asn_org": r.autonomous_system_organization,
            "asn_cidr": r.network
        }
    except Exception as e:
        return {"error": str(e)}

def lookup_whois_asn(ip: str):
    try:
        obj = IPWhois(ip)
        res = obj.lookup_rdap(retry_count=2)
        return {
            "asn": res.get("asn"),
            "asn_country_code": res.get("asn_country_code"),
            "asn_description": res.get("asn_description"),
            "network": res.get("network")  # 可能包含更详细的注册信息
        }
    except Exception as e:
        return {"error": str(e)}

def get_db_connection_from_env():
    """从 .env 读取 DB 配置并返回连接（如果配置完整）"""
    host = os.getenv("DB_HOST", "localhost")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    database = os.getenv("DB_NAME")
    if not (user and database):
        return None
    try:
        conn = mysql.connector.connect(
            host=host, user=user, password=password, database=database,
            auth_plugin=os.getenv("DB_AUTH_PLUGIN", None)  # optional
        )
        return conn
    except Error as e:
        raise

def is_ip_in_blacklist_db(conn, ip: str):
    """按你的实际表结构调整 SQL """
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM ip_blacklist WHERE ip = %s LIMIT 1", (ip,))
        row = cur.fetchone()
        return row
    except Exception:
        return None
    finally:
        cur.close()

def full_ip_lookup(ip: str, blacklist_mgr=None):
    """
    综合查询：reverse DNS, GeoIP (city + ASN), RDAP/WHOIS, 本地 DB 黑名单与最近事件（如有）
    如果传入 blacklist_mgr（你的 BlacklistManager 实例），优先使用它查询黑名单。
    """
    result = {"ip": ip}

    # 1) 反向 DNS
    result["reverse_dns"] = reverse_dns(ip)

    # 2) 本地 GeoIP（City）
    geo = lookup_geoip(ip)
    if geo:
        result["geoip"] = geo

    # 3) 本地 ASN 数据库
    asn = lookup_asn(ip)
    if asn:
        result["asn_db"] = asn

    # 4) whois/rdap (网络请求，可能慢)
    whois = lookup_whois_asn(ip)
    if whois:
        result["whois"] = whois

    # 5) 本地 database 检查（优先使用传入的 blacklist_mgr）
    bl = None
    if blacklist_mgr is not None:
        try:
            if hasattr(blacklist_mgr, "find_ip"):
                bl = blacklist_mgr.find_ip(ip)
            elif hasattr(blacklist_mgr, "is_blacklisted"):
                # adapt to your API
                bl = blacklist_mgr.is_blacklisted(ip)
        except Exception as e:
            result["blacklist_error"] = str(e)
    else:
        # 使用 .env 中的 DB 配置尝试连接
        try:
            conn = get_db_connection_from_env()
            if conn:
                bl = is_ip_in_blacklist_db(conn, ip)
                conn.close()
        except Exception as e:
            result["blacklist_error"] = str(e)

    result["blacklist_entry"] = bl
    return result

if __name__ == "__main__":
    # 简单 CLI 测试
    ip = input("请输入要查询的 IP（空回车退出）: ").strip()
    if not ip:
        print("退出")
    else:
        info = full_ip_lookup(ip)
        print(json.dumps(info, ensure_ascii=False, indent=2))
