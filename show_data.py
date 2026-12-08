# -*- coding: utf-8 -*-
"""答辩演示用：打印 rihui_inventory 数据库内容"""
import sys, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pymysql

# 直接导入项目配置（密码在 config.py 的 MYSQL_CONFIG 里）
from config import MYSQL_CONFIG

conn = pymysql.connect(**MYSQL_CONFIG)
cur = conn.cursor()

print('===== 库中的表 =====')
cur.execute("SHOW TABLES")
for t in cur.fetchall():
    print(' -', t[0])

print('\n===== product 商品表结构 =====')
cur.execute("DESCRIBE product")
cols = [r[0] for r in cur.fetchall()]
print('字段:', ', '.join(cols))

print('\n===== product 商品表数据 =====')
cur.execute("SELECT * FROM product ORDER BY id")
rows = cur.fetchall()
for r in rows:
    print(r)

print('\n===== inventory 库存数据 =====')
cur.execute("DESCRIBE inventory")
print('字段:', ', '.join(r[0] for r in cur.fetchall()))
cur.execute("SELECT * FROM inventory ORDER BY product_id")
for r in cur.fetchall():
    print(r)

print('\n===== 出入库笔数 =====')
cur.execute("SELECT COUNT(*) FROM inbound_record")
n_in = cur.fetchone()[0]
cur.execute("SELECT COUNT(*) FROM outbound_record")
n_out = cur.fetchone()[0]
print('入库:', n_in, '笔 / 出库:', n_out, '笔')

print('\n===== 低于安全库存的商品 =====')
cur.execute("""SELECT p.name, i.current_quantity, i.safety_threshold
               FROM inventory i JOIN product p ON p.id = i.product_id
               WHERE i.current_quantity < i.safety_threshold""")
for r in cur.fetchall():
    print(f"  {r[0]}  当前 {r[1]} / 阈值 {r[2]}")

print('\n===== 畅销 Top 3 =====')
cur.execute("""SELECT p.name, SUM(r.quantity)
               FROM outbound_record r JOIN product p ON p.id = r.product_id
               GROUP BY p.name ORDER BY SUM(r.quantity) DESC LIMIT 3""")
for r in cur.fetchall():
    print(f"  {r[0]}  出库 {r[1]}")

conn.close()
print('\nDONE')
