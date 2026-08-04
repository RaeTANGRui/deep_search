# 加载yaml配置文件!
# 存储对应的数据字典 -> 创建agent的读取
"""
  yaml有格式化的配置文件,结构清晰,可以简化key的缩写!

  key.key.key = x
  key:
   key:
     key:[空格]值

  加载配置文件
     from yaml import safe_load(stream)-> 函数 -> 加载外部的yaml配置文件 -> 字典
"""
from yaml import safe_load
from pathlib import Path

# 1. 找到配置文件对应的Path对象
config_path_obj:Path = Path(__file__).parents[1] / "prompt" / "config.yml"

# 2. open获取流对象
config_dict:dict = {}
with open(config_path_obj, "r", encoding="utf-8") as stream:
    config_dict = safe_load(stream)
# 3. 解析配置文件字典
print(config_dict)



