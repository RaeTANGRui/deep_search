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
"""
   def  search_assistant_list(): -> [助手的信息 名字_描述_关联的知识库:1,2,3,助手的信息]
       return   1. 没有: 没有检索到任何可使用的助手
                2. 报错: 检索过程中发生异常,异常信息为:{str(e)}
                3. 有  : 检索到助手信息: \n
                         名字: 名字 ,描述:描述 , 关联知识库: 1,2,3 \n
                         名字: 名字 ,描述:描述 , 关联知识库: 1,2,3 \n
                         名字: 名字 ,描述:描述 , 关联知识库: 1,2,3 \n  
"""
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
        base_url,api_key = load_rag_config()
        ragflow = RAGFlow(base_url=base_url,api_key=api_key)
        # 2. 检索所有的助手信息
        # list[Chat]
        assistant_list = ragflow.list_chats()
        # 3. 循环助手列表,获取每个助手关联的知识库信息
        if not assistant_list:
            # 为空 没有助手信息
            print(f"没有检索到任何可使用的助手")
            return "没有检索到任何可使用的助手"
        final_result = "检索到助手信息: \n" #Python 是 动态类型语言 ， 不写类型注解也能直接用 ，变量的类型由 第一次赋的值 决定。→ str
        for assistant in assistant_list:
            # name description datasets
            name = assistant.name
            description = assistant.description
            datasets = assistant.datasets # 表示这个助手关联了哪些知识库，datasets=[{"name": "药品说明书库", "id": "ds-001", ...},]
            final_result += (f"名字:{name},描述:{description},"
                             f"关联的知识库:{ ','.join([dataset['name'] for dataset in datasets])  if datasets else '没有关联的知识库'  } \n")
                            #  遍历 datasets 这个 list， 把每个 dict 的 'name' 字段取出来 ，组成新 list。
                            # ['药品说明书库', '政策法规库'] -> '药品说明书库,政策法规库'
        # 4. 拼接完整信息返回即可
        print(f"检索可用的助手:{final_result}")
        return final_result
    except Exception as e:
        # 5. 异常处理
        print(f"检索过程中发生异常,异常信息为:{str(e)}")
        return f"检索过程中发生异常,异常信息为:{str(e)}"

# 2. 向指定的助手进行提问
"""
  def  chat_session_ask(assistant_name:str,query:str) -> str
"""
@tool
def  chat_session_ask(assistant_name:str,query:str) -> str:
    """
      向指定助手进行提问,助手的名字通过: search_assistant_list进行确认!
      assistant_name助手的名字 query提问的问题
    :param assistant_name: 助手的名字
    :param query: 提问的问题
    :return: 直接返回提问的结果
    """
    monitor.report_tool(tool_name="chat_session_ask",args={"assistant_name":assistant_name,"query":query})
    try:
        # 1. ragflow的连接
        base_url,api_key = load_rag_config()
        ragflow = RAGFlow(base_url=base_url,api_key=api_key)
        # 2. 查找特定的助手
        chat_list =  ragflow.list_chats(name=assistant_name)
        if not chat_list:
            # 为空 -> 没有name对应的助手
            print(f"没有查找到:{assistant_name}对应第助手,请检查!")
            return f"没有查找到:{assistant_name}对应第助手,请检查!"
        chat  = chat_list[0]
        # 3. 创建会话
        chat_session = chat.create_session(name="temp")
        # 4. 会话提问
        """
           stream = True  for -> yield -> Message . content  for 
           stream = False     -> yield -> Message . content  next()
        
        """
        stream =  chat_session.ask(question=query,stream=False)
        # 5. 解析结果
        message = next(stream)
        content = message.content
        # 6. 关闭会话
        chat.delete_sessions(ids=[chat_session.id])
        # 7. 返回结果
        print(f"向:{assistant_name}提问,获取结果为:{content}")
        return content
    except Exception as e:
        # 5. 异常处理
        print(f"向:{assistant_name}提问的过程中发生异常,异常信息为:{str(e)}")
        return f"向:{assistant_name}提问的过程中发生异常,异常信息为:{str(e)}"