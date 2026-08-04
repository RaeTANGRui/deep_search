import os
from dotenv import load_dotenv
from api.monitor import monitor
from mysql.connector import connect, Error
from typing import Annotated, List
from langchain_core.tools import tool

load_dotenv()


# 加载配置文件方便后续使用
def get_db_config():
    """Get database configuration from environment variables."""
    config = {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER"),
        "password": os.getenv("MYSQL_PASSWORD"),
        "database": os.getenv("MYSQL_DATABASE"),
        "charset": os.getenv("MYSQL_CHARSET", "utf8mb4"),
        "collation": os.getenv("MYSQL_COLLATION", "utf8mb4_unicode_ci"),
        "autocommit": True,
        "sql_mode": os.getenv("MYSQL_SQL_MODE", "TRADITIONAL")
    }
    # 移除 None 值（核心必要操作）
    config = {k: v for k, v in config.items() if v is not None}

    # 补充：校验核心配置是否存在（可选但推荐）
    required_keys = ["user", "password", "database"]
    missing_keys = [k for k in required_keys if k not in config]
    if missing_keys:
        raise ValueError(f"缺失数据库核心配置：{', '.join(missing_keys)}")

    return config


"""
 1. 有哪些表 工具查询表信息  [表]
     select_tables(没有) 返回 表名 表名
 2. 查询指定表名的至多前100条数据 [字段 + 表关系]
     select_table_data(表名) 返回 表的至多100条数据
     注意: 标准的数据库设计'规范' 主外键命名要相同,非主外键命名要不同 table_字段
 3. 执行sql[模型-自定义]语句并且返回结果  select 字段 from 表 where 字段 join 多表关系  mysql关键字
     execute_custom_select_sql(sql) 返回查询结果
"""


"""
【mysql.connector 核心 API 说明（针对 connect/cursor）】
1. connect 函数：
   - 作用：建立与 MySQL 数据库的连接，返回一个 Connection 对象；
   - 使用方式：connect(**config)，config 为包含 host/user/password 等的字典；
   - 上下文管理器：推荐用 with 语句（with connect(**config) as conn），自动关闭连接，避免资源泄露；
   - 核心属性/方法：
     - conn.cursor(): 创建游标对象（执行 SQL 的核心）；
     - conn.commit(): 提交事务（autocommit=True 时无需手动调用）；
     - conn.close(): 关闭连接（with 语句自动执行）。
2. cursor 游标对象：
   - 作用：执行 SQL 语句、获取查询结果的核心对象；
   - 创建方式：conn.cursor()；
   - 上下文管理器：with conn.cursor() as cursor，自动关闭游标；
   - 核心方法：
     - cursor.execute(sql): 执行单条 SQL 语句（如 SHOW TABLES/SELECT/INSERT）；
     - cursor.executemany(sql, params): 批量执行 SQL 语句（如批量插入）；
     - cursor.close(): 关闭游标（with 语句自动执行）。
3. 【重点】cursor 执行 DQL/DML 后的结果解析：
   ▶ DQL（数据查询语言，如 SELECT/SHOW）：查询类操作，返回「数据结果集」
     - 核心方法：
       1. cursor.fetchall(): 获取所有结果（返回列表，每个元素是元组，如 [(1, '张三'), (2, '李四')]）；
       2. cursor.fetchone(): 获取一条结果（返回元组，如 (1, '张三')，多次调用可遍历所有结果）；
       3. cursor.fetchmany(n): 获取前 n 条结果（返回列表）；
       4. cursor.column_names: 获取查询结果的列名（列表，如 ['id', 'name']）；
     - 解析技巧：将「列名 + 元组结果」转为字典（更易读），如 {'id': 1, 'name': '张三'}。
   ▶ DML（数据操作语言，如 INSERT/UPDATE/DELETE）：修改类操作，无「数据结果集」
     - 核心属性：
       1. cursor.rowcount: 返回受影响的行数（整数，如 INSERT 1 条返回 1，UPDATE 3 条返回 3）；
       2. cursor.lastrowid: INSERT 操作后，返回新增记录的自增 ID（仅对有自增主键的表有效）；
     - 解析技巧：通过 rowcount 判断操作是否生效，lastrowid 获取新增数据的主键。
4. 异常处理：
   - Error: mysql.connector 专属异常类，捕获所有数据库操作异常（如连接失败、SQL 语法错误）；
   - 推荐方式：try-except Error as e 捕获异常，返回友好提示。
"""

"""
  1. 获取连接 connect(host="",port="",user,password **config) connect 
     with connect(host="",port="",user,password **config) as connect:
  2. 创建执行sql语句对象 cursor
        with connect.cursor() as cursor: 
  3. 执行sql语句
           cursor.execute(sql)  向数据库发起请求获取数据
  4. 解析结果  
            select id,name,age from x  -> x表中有10行数据
               [(id,name,age),(),(),(),(),(),(),(),(),()]
           cursor.fetchall 10 / fetchone 1 第一个 / fetchmany(int) 5 4 3 [分页]
"""
@tool
def select_tables():
    """
      查询数据库中表信息! 用于后续的自定义sql语句提供存在的表名支撑!
        返回结果的格式:
           1. 存在   return "可用的表名为: 1,2,3,4"
           2. 不存在 return "当前库没有任何可用的表"
           3. 报错  return "查询表名过程中报错了,错误信息为:{x}"
    :return:
    """

    monitor.report_tool(tool_name="select_tables",args={})

    try:
        # 1.获取连接
        with connect(**get_db_config())  as conn:
            # 2.创建小车cursor[执行sql和获取结果]
            with conn.cursor() as cursor:
                # 3. cursor执行sql语句 [execute(sql)]
                sql = "show tables;"
                cursor.execute(sql)
                # 4. 获取返回结果
                # [() -> len 列数决定 = 1 ,(),()] -> len 行数决定 = 3
                # [("drugs",),("in,"),("",)]
                result = cursor.fetchall()
                # 5.结果的返回
                if not result:
                    # 空 没有查询到表信息
                    print(f"当前库没有任何可用的表")
                    return "当前库没有任何可用的表"
                table_names = [item[0] for item in result]
                print(f"可用的表名为: {",".join(table_names)}")
                return f"可用的表名为: {",".join(table_names)}"
    except Error as e:
        # Error - mysql -> 自定义异常 可以定义异常的显示格式!
        print(f"查询表名过程中报错了,错误信息为:{str(e)}")
        return f"查询表名过程中报错了,错误信息为:{str(e)}"


# result = select_tables()
# print(result)

# select_table_data(表名) 返回 表的至多100条数据
@tool
def select_table_data(table_name:str):
    """
      查询指定表名的至多前100条数据! 通过查询数据确定表字段和表关系!
      表设计的时候,主外键的命名相同,非主外键命名不同!
      table_name要查询的表名!
      有数据: return CSV格式  列名,列名,列名\n 值1,值2,值3 \n 值1,值2,值3 \n
      没有数据: return 查询{table_name}没有数据!
      报错:  return 查询{table_name}的过程报错,错误信息为:{str(e)}

    :param table_name: 表名
    :return: 返回的结果格式化成CSV(表格)格式
    """

    monitor.report_tool(tool_name="select_table_data",args={"table_name":table_name})

    try:
        # 1.创建连接
        with connect(**get_db_config()) as conn:
            # 2.创建小车cursor[执行sql和获取结果]
            with conn.cursor() as cursor:
                # 3.编写sql语句和执行
                sql = f"select * from {table_name} limit 100;"
                cursor.execute(sql)
                # 4. 获取结果
                # 只能获取数据
                result = cursor.fetchall()
                # [(drug_id,类型,长度,,,),()..]
                description =  cursor.description
                if not result:
                    # 没有数据
                    print(f"查询{table_name}没有数据")
                    return f"查询{table_name}没有数据"
                # [(1),(1)] -> 1,1,1
                csv_head_str:str =  ",".join([t[0] for t in description])
                # [(1,2,3,4) -> 一行,(1,2,3,4)]
                # [(1,"xx",3),(1,2,3)] -->  ["1,2,3" , "1,2,3"]
                csv_body_str_lines:list[str] = [",".join(map(str,t)) for t in result]
                csv_body_str:str = "\n".join(csv_body_str_lines)
                return f"{csv_head_str}\n{csv_body_str}"
    except Error as e:
        print(f"查询{table_name}过程中报错了,错误信息为:{str(e)}")
        return f"查询{table_name}过程中报错了,错误信息为:{str(e)}"

# execute_custom_select_sql(sql) 返回查询结果


@tool
def execute_custom_select_sql(sql: str):
    """
      执行指定查询sql语句,并返回对应的结果!
      注意: 传入sql之前需要使用 select_table_data select_tables工具明确表名和表结构!
      参数 sql传入要执行的语句!
        有数据: return CSV格式  列名,列名,列名\n 值1,值2,值3 \n 值1,值2,值3 \n
        没有数据: return 执行{sql}没有数据!
        报错:  return 执行{sql}的过程报错,错误信息为:{str(e)}
    :param sql: 自定义sql
    :return: 返回的结果格式化成CSV(表格)格式
    """

    monitor.report_tool(tool_name="execute_custom_select_sql", args={"sql": sql})

    try:
        # 1.创建连接
        with connect(**get_db_config()) as conn:
            # 2.创建小车cursor[执行sql和获取结果]
            with conn.cursor() as cursor:
                # 3.编写sql语句和执行
                cursor.execute(sql)
                # 4. 获取结果
                # 只能获取数据
                result = cursor.fetchall()
                # [(drug_id,类型,长度,,,),()..]
                description = cursor.description
                if not result:
                    # 没有数据
                    print(f"执行:{sql}没有查询到数据")
                    return f"执行:{sql}没有查询到数据"
                # [(1),(1)] -> 1,1,1
                csv_head_str: str = ",".join([t[0] for t in description])
                # [(1,2,3,4) -> 一行,(1,2,3,4)]
                # [(1,"xx",3),(1,2,3)] -->  ["1,2,3" , "1,2,3"]
                csv_body_str_lines: list[str] = [",".join(map(str, t)) for t in result]
                csv_body_str: str = "\n".join(csv_body_str_lines)
                return f"{csv_head_str}\n{csv_body_str}"
    except Error as e:
        print(f"执行{sql}过程中报错了,错误信息为:{str(e)}")
        return f"执行{sql}过程中报错了,错误信息为:{str(e)}"


# result = select_table_data("drugs")
# print(result)

# result = execute_custom_select_sql("select drug_id from drugs")
# print(result)