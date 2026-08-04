from langchain_core.tools import tool
from ragflow_sdk import RAGFlow
from dotenv import load_dotenv
import os
from api.monitor import monitor

load_dotenv(override=True)

"""
  0. 定义加载配置文件的函数  (base_ulr,api_key)
  1. 查询所有的助手的信息 -> 模型 -> 决定调用哪个助手提问
  2. 向指定的助手进行提问
"""

# 0. 定义加载配置文件的函数  (base_ulr,api_key)
def load_rag_config() -> tuple[str]:
    base_url = os.getenv("RAGFLOW_API_URL")
    api_key = os.getenv("RAGFLOW_API_KEY")
    print(f"加载ragflow的配置: base_url:{base_url}  , api_key:{api_key}")
    return base_url,api_key

# 1. 查询所有的助手的信息 -> 模型 -> 决定调用哪个助手提问
@tool
def search_assistant_list():
    """
    用于检索所有可用的助手信息!确定向哪个助手进行提问!
    返回结果: 没有: 没有检索到任何可使用的助手
             报错: 检索过程中发生异常,异常信息为:{str(e)}
             有  : 检索到助手信息: \n
                 名字: 名字 ,描述:描述 , 关联知识库: 1,2,3 \n
                 名字: 名字 ,描述:描述 , 关联知识库: 1,2,3 \n
                 名字: 名字 ,描述:描述 , 关联知识库: 1,2,3 \n
    :return:
    """

    monitor.report_tool(tool_name="search_assistant_list")

    try:
        # 1. 登录和连接ragflow服务器
        base_url, api_key = load_dotenv()
        ragflow = RAGFlow(base_url=base_url,api_key=api_key)
        # 2. 检索所有的助手信息  list[Chat]
        assistant_list = ragflow.list_chats()
        # 3. 循环助手列表,获取每个助手关联的知识库信息
        if not assistant_list:
            print(f"没有检索到任何可使用的助手")
            return "没有检索到任何可使用的助手"
        final_result = "检索到助手信息: \n"
        for assistant in assistant_list:
            name = assistant_list.name
            description = assistant.description
            datasets = assistant.datasets # [{name,},{}]
            final_result += (f"名字:{name},描述:{description},"
                             f"关联的知识库:{ ','.join([dataset['name'] for dataset in datasets])  if datasets else '没有关联的知识库'  } \n")
        # 4. 拼接完整信息返回即可
        print(f"检索可用的助手:{final_result}")
        return final_result
    