# 1. 安装依赖
# 目标: 创建知识库 / 上传文件
from ragflow_sdk import RAGFlow
from pathlib import Path


# 创建知识库  黄焖鸡做法大全知识库  黄焖鸡的做法相关技术

def create_dataset():
    # 创建知识库 -> 去哪创建???????????????????? ragflow ->> 哪个? -> 自己搭建'
    # ragflow -> 服务器 -> 我们服务器ragflow -> 创建知识库
    # 1. 申请api_key 和 赋值 base_url地址!  /个人头像/api
    ragflow =  RAGFlow(base_url="http://118.195.252.100",api_key="ragflow-kwOTFmZWQwOGVkYzExZjFhNzM3NGVlZD")
    dataset =  ragflow.create_dataset(
        name="黄焖鸡做法大全知识库",
        description="黄焖鸡的做法相关技术",
        embedding_model="text-embedding-v3@Tongyi-Qianwen"  # 千问
    )
    print(dataset)


def upload_file():
    # 1. ragflow
    ragflow = RAGFlow(base_url="http://118.195.252.100", api_key="ragflow-kwOTFmZWQwOGVkYzExZjFhNzM3NGVlZD")
    # 2. dataset
    current_dataset = ragflow.list_datasets(id="bd4549f08edc11f1b91c4eed9b4fc066")[0]
    # 3. dataset.upload_documents([{}])
    document_list = []
    upload_file_path:Path = Path(__file__).parent / "1020企业面试真题.xlsx"
    with open(upload_file_path, "rb") as f:
        blob = f.read()  # 读取文件二进制流
        document_list.append({
            # Path .name -> 1020企业面试真题.xlsx 文件名带有后缀 .stem  1020企业面试真题 没有后缀的名字 有什么区别?
            "display_name": upload_file_path.name,  # 展示名称
            "name": upload_file_path.name,  # 文件名
            "blob": blob  # 文件二进制内容
        })
    doc_list = current_dataset.upload_documents(
        document_list
    )
    print(f"文件上传成功:{doc_list}")

    documents = current_dataset.list_documents(keywords="1020")
    ids = []
    for document in documents:
        ids.append(document.id)
    current_dataset.async_parse_documents(ids)
    print(f"文档已经开始解析了")


upload_file()
# bd4549f08edc11f1b91c4eed9b4fc066
# create_dataset()
